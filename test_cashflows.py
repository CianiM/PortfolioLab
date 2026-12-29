"""Financial and UI validation regression tests. No network calls."""
import unittest
import json
from unittest.mock import patch
import pandas as pd
import numpy as np
from streamlit.testing.v1 import AppTest
from cashflows import *
from portfolio_state import *
from engine import *
from benchmark_library import model_slot, custom_slot
from test_ui import fake_prices, click, select_count

def select(app,label,choice,i=0,kind="radio"):
    return [x for x in getattr(app,kind) if x.label==label][i].set_value(choice).run()
def enter(app,label,value,i=0):
    return [x for x in app.text_input if x.label==label][i].set_value(str(value)).run()
def run_enabled(app):
    return not next(x for x in app.button if x.label=="Esegui backtest").disabled
def example(app):
    next(c for c in app.checkbox if c.label.startswith("Confermo di sostituire")).check().run()
    return click(app,"Carica esempi A/B/C")

class NumericTests(unittest.TestCase):
    def test_parser_boundaries_all_types(self):
        for kind,(lo,hi) in LIMITS.items():
            for value in (lo,hi,(lo+hi)/2):
                with self.subTest(kind=kind,value=value): self.assertEqual(parse_numeric(f"{value:.2f}",kind),value)
            for raw in (str(lo-.01),str(hi+.01),"abc","12a","", "NaN","inf","1e3","1.234","1,234","1.000,00","€ 1","1 2","--2","1.2.3","9"*40):
                with self.subTest(kind=kind,raw=raw):
                    with self.assertRaises(ValueError): parse_numeric(raw,kind)
        self.assertEqual(parse_numeric("12,34","money"),12.34)
        self.assertEqual(parse_numeric(" 12.34 ","money"),12.34)

    def test_exact_cents_and_mode_switch(self):
        w=new_workspace(); r=default_registry(); s=default_settings(); slot=w["slots"][0]
        for t in ("SWDA.MI","EIMI.MI","IWMO.MI"): add_item(slot,r[t],0,r)
        equalize(slot)
        s["payment"]=.01
        switch_mode(slot,"Euro",s)
        self.assertEqual(amount_total(slot),.01)
        self.assertEqual([i["amount"] for i in slot["items"]],[.01,0,0])
        self.assertEqual(materialize(w,r),{"Portafoglio A":{"SWDA.MI":1.}})
        self.assertEqual(sum(apportion(100000000000000,[1]*100)),100000000000000)
        s["budget_mode"]="Indipendente"
        for i,v in zip(slot["items"],[10,20,30]): i["amount"]=v
        sync_weights(slot)
        self.assertAlmostEqual(slot["items"][0]["weight"],100/6)
        self.assertEqual(terms(slot,s)["payment"],60)
        switch_mode(slot,"Percentuale",s)
        self.assertAlmostEqual(sum(i["weight"] for i in slot["items"]),100)
        self.assertEqual(terms(slot,s)["payment"],60)

    def test_aggregate_and_common_mismatch(self):
        slot={"name":"Test","allocation_mode":"Euro","items":[{"amount":MAX_EUR,"weight":50},{"amount":MAX_EUR,"weight":50}]}
        s=default_settings();s["budget_mode"]="Indipendente"
        with self.assertRaises(ValueError): terms(slot,s)
        s["budget_mode"]="Comune"
        with self.assertRaises(ValueError): terms(slot,s)
        slot["items"][0]["amount"]=100;slot["items"][1]["amount"]=100
        self.assertEqual(terms(slot,s)["payment"],200)

    def test_roundtrip_pic_and_euro(self):
        w=new_workspace();r=default_registry();s=default_settings()
        s["budget_mode"]="Indipendente";a=w["slots"][0]
        add_item(a,r["SWDA.MI"],70,r);add_item(a,r["EIMI.MI"],30,r)
        ensure_funding(a,s).update(strategy="PIC",initial=1234.56)
        switch_mode(a,"Euro",s)
        a["items"][0]["amount"]=111.11;a["items"][1]["amount"]=222.22;sync_weights(a)
        w["benchmarks"]=[model_slot("world")];ensure_funding(w["benchmarks"][0],s).update(strategy="PAC",initial=0,payment=140)
        payload=dump_config(w,r,s); new,reg,settings=load_config(payload)
        self.assertEqual(funding_maps(w,s),funding_maps(new,settings))
        self.assertEqual(materialize(w,r),materialize(new,reg))
        self.assertEqual(terms(new["slots"][0],settings)["initial"],333.33)
        for field in ("initial","payment","risk_free_pct"):
            for bad in ("12",True,-1000,MAX_EUR+1,float("nan"),.001):
                # negative payment etc; risk_free allows some negatives, these are all invalid
                obj=json.loads(payload);obj["settings"][field]=bad
                with self.subTest(field=field,bad=bad):
                    with self.assertRaises(ValueError): load_config(json.dumps(obj).encode())
        for bad in ("a",-1,MAX_EUR+1,True,0.001):
            obj=json.loads(payload);obj["workspace"]["slots"][0]["items"][0]["amount"]=bad
            with self.assertRaises(ValueError): load_config(json.dumps(obj).encode())

    def test_engine_accepted_extremes_and_legacy_v2(self):
        dates=pd.date_range("2020-01-31",periods=13,freq="ME")
        prices=pd.DataFrame({"A":100*1.01**np.arange(13)},index=dates)
        for initial,payment,rf in [(MAX_EUR,MAX_EUR,1),(MAX_EUR,0,-.99),(0,MAX_EUR,0)]:
            result=simulate(prices,{"A":1.},initial,payment,rf=rf)
            self.assertTrue(np.isfinite(result.metrics["final_value"]))
            self.assertEqual(result.metrics["contributed"],initial+len(prices)*payment)
        w=new_workspace();r=default_registry();s=default_settings()
        add_item(w["slots"][0],r["SWDA.MI"],100,r)
        raw=json.loads(dump_config(w,r,s)); raw["schema"]="portfolio_lab_config/v2"
        raw["settings"].pop("budget_mode")
        new,reg,settings=load_config(json.dumps(raw).encode())
        self.assertEqual(settings["budget_mode"],"Comune")
        self.assertEqual(terms(new["slots"][0],settings)["payment"],200)

    def test_engine_pic_vs_pac_equal_total(self):
        dates=pd.date_range("2020-01-31",periods=13,freq="ME")
        prices=pd.DataFrame({"A":100*1.01**np.arange(13)},index=dates)
        pac=simulate(prices,{"A":1},0,100)
        pic=simulate(prices,{"A":1},1300,0)
        self.assertEqual(pac.metrics["contributed"],1300)
        self.assertEqual(pic.metrics["contributed"],1300)
        self.assertEqual(pic.path.deposit.iloc[1:].sum(),0)
        self.assertAlmostEqual(pac.metrics["cagr"],pic.metrics["cagr"],places=10)
        self.assertGreater(pic.metrics["final_value"],pac.metrics["final_value"])
        d=relative_metrics(pac,pic)
        self.assertEqual(d["contribution_difference"],0)
        self.assertAlmostEqual(d["final_value_difference"],d["contribution_difference"]+d["profit_difference"])
        self.assertFalse(d["same_cashflows"])
        self.assertIn("Versamenti differenti",recap_many({"PAC":pac,"PIC":pic},{})["conclusion"])
        for bad in ("abc",float("inf"),-1,MAX_EUR+1,True):
            with self.assertRaises(ValueError): simulate(prices,{"A":1},bad,100)

class CashflowUITests(unittest.TestCase):
    def assert_clean(self,a):
        self.assertFalse(a.exception,str(a.exception))
        self.assertFalse(a.error,str(a.error))

    def test_real_widget_boundaries(self):
        # Exercise every distinct free-form numeric label in its view.
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            app=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(app,1)
            click(app,"Duplica come personalizzato")
            def boundary(label,kind,idx=0,blocks=True):
                lo,hi=LIMITS[kind]
                original=[x for x in app.text_input if x.label==label][idx].value
                for value in (lo,hi,lo-.01,hi+.01,"abc"):
                    valid= isinstance(value,(int,float)) and lo<=value<=hi
                    enter(app,label,str(value),idx)
                    self.assert_clean(app)
                    bad=[w.value for w in app.warning if w.value.startswith(label+":")]
                    self.assertEqual(bool(bad),not valid,(label,value,bad))
                    if not valid and blocks: self.assertFalse(run_enabled(app))
                enter(app,label,original,idx); self.assert_clean(app)
            for label,kind in [("Capitale iniziale (€)","money"),("Rata mensile (€)","money"),("Tasso privo di rischio annuo (%)","risk_free"),("Peso (%)","weight"),("Peso benchmark (%)","weight")]:
                boundary(label,kind)
            select(app,"Budget dei confronti","Indipendente")
            for label in ["Capitale iniziale portafoglio (€)","Rata mensile portafoglio (€)","Capitale iniziale benchmark (€)","Rata mensile benchmark (€)"]:
                boundary(label,"money")
            select(app,"Tipo investimento","PIC")
            boundary("Versamento unico (€)","money")
            select(app,"Tipo investimento","PAC")
            select(app,"Composizione per","Euro")
            boundary("Importo (€)","money")
            select(app,"Composizione per","Euro",1)
            boundary("Importo benchmark (€)","money")
            self.assertTrue(run_enabled(app))
            click(app,"Esegui backtest");self.assert_clean(app)
            enter(app,"Importo (€)","abc")
            self.assertNotIn("run",app.session_state)
            self.assertNotIn("json_export",app.session_state)
            self.assertFalse(run_enabled(app))
            enter(app,"Importo (€)","160")
            self.assertTrue(run_enabled(app))
            click(app,"Esegui backtest");self.assert_clean(app)

    def test_independent_pac_pic_and_export(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            app=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(app,2);select(app,"Budget dei confronti","Indipendente")
            select(app,"Composizione per","Euro")
            enter(app,"Importo (€)","100",0);enter(app,"Importo (€)","50",1)
            enter(app,"Capitale iniziale portafoglio (€)","0")
            select(app,"Tipo investimento","PIC",1)
            enter(app,"Versamento unico (€)","12000")
            select(app,"Tipo investimento","PIC",2)
            enter(app,"Versamento unico (€)","15000",1)
            self.assertTrue(run_enabled(app));click(app,"Esegui backtest");self.assert_clean(app)
            run=app.session_state["run"];a,b=run["results"].values();c=next(iter(run["benchmarks"].values()))
            self.assertEqual(a.metrics["contributed"],150*len(run["prices"]))
            self.assertEqual(b.metrics["contributed"],12000)
            self.assertEqual(c.metrics["contributed"],15000)
            self.assertEqual(b.path.deposit.iloc[1:].sum(),0)
            self.assertAlmostEqual(a.weights["SWDA.MI"],2/3)
            self.assertEqual(len([x for x in app.expander if x.label.startswith("Dettagli e metodologia")]),6)
            click(app,"Genera JSON per ChatGPT")
            p=json.loads(app.session_state["json_export"]["payload"])
            self.assertEqual(p["schema"],"etf_portfolio_lab/v4")
            self.assertEqual(p["portfolios"]["A · Tradizionale"]["funding"]["payment"],150)
            self.assertEqual(p["portfolios"]["B · Momentum"]["funding"]["strategy"],"PIC")
            self.assertIn("Versamenti differenti",p["recap"]["conclusion"])
            self.assertTrue(all(not v["same_cashflows"] for d in p["benchmark_comparison"].values() for v in d.values()))

    def test_search_amount_and_weight_boundaries(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            app=AppTest.from_file("app.py",default_timeout=45).run()
            click(app,"Aggiungi strumento")
            enter(app,"Ticker Yahoo","TEST")
            click(app,"Aggiungi candidato manuale")
            for label,kind in [("Peso da assegnare (%)","weight"),("Importo da assegnare (€)","money")]:
                for v in [0,LIMITS[kind][1],-.01,LIMITS[kind][1]+.01,"xyz"]:
                    enter(app,label,v); self.assert_clean(app)
                    add=next(b for b in app.button if b.label=="Aggiungi al portafoglio")
                    valid=isinstance(v,(int,float)) and 0<=v<=LIMITS[kind][1]
                    self.assertEqual(add.disabled,not valid)
                    self.assertEqual(any(w.value.startswith(label+":") for w in app.warning),not valid)
                if kind=="weight":
                    select(app,"Composizione per","Euro");click(app,"Aggiungi strumento");enter(app,"Ticker Yahoo","TEST");click(app,"Aggiungi candidato manuale")

    def test_benchmark_search_boundaries(self):
        app=AppTest.from_file("app.py",default_timeout=45).run()
        select(app,"Origine benchmark","Personalizzati");click(app,"Nuovo benchmark personalizzato")
        for label,kind in [("Peso da assegnare (%)","weight"),("Importo da assegnare (€)","money")]:
            click(app,"Aggiungi strumento al benchmark");enter(app,"Ticker Yahoo","TEST");click(app,"Aggiungi candidato manuale")
            for v in [0,LIMITS[kind][1],-.01,LIMITS[kind][1]+.01,"xyz"]:
                enter(app,label,v); self.assert_clean(app)
                add=next(b for b in app.button if b.label=="Aggiungi al benchmark")
                valid=isinstance(v,(int,float)) and 0<=v<=LIMITS[kind][1]
                self.assertEqual(add.disabled,not valid)
                self.assertEqual(any(w.value.startswith(label+":") for w in app.warning),not valid)
            if kind=="weight": select(app,"Composizione per","Euro",1)

    def test_aggregate_overflow_and_action_safety(self):
        app=example(AppTest.from_file("app.py",default_timeout=45).run())
        select_count(app,1);select(app,"Budget dei confronti","Indipendente")
        select(app,"Composizione per","Euro")
        enter(app,"Importo (€)",MAX_EUR,0);enter(app,"Importo (€)",MAX_EUR,1)
        self.assert_clean(app);self.assertFalse(run_enabled(app))
        click(app,"Equipondera");self.assert_clean(app);self.assertFalse(run_enabled(app))
        enter(app,"Importo (€)","60",0);enter(app,"Importo (€)","40",1)
        self.assertTrue(run_enabled(app))
        select(app,"Composizione per","Percentuale")
        self.assertTrue(run_enabled(app))
        self.assertEqual(app.session_state["lab_workspace"]["slots"][0]["funding"]["payment"],100)

    def test_zero_flows_rejected_then_pic(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            app=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(app,1)
            enter(app,"Capitale iniziale (€)","0");enter(app,"Rata mensile (€)","0")
            self.assertFalse(run_enabled(app));self.assert_clean(app)
            enter(app,"Capitale iniziale (€)","10000")
            self.assertTrue(run_enabled(app));click(app,"Esegui backtest");self.assert_clean(app)
            r=next(iter(app.session_state["run"]["results"].values()))
            self.assertEqual(r.metrics["contributed"],10000)
            self.assertEqual(r.path.deposit.iloc[1:].sum(),0)

    def test_common_euros_mismatch_and_fix(self):
        app=example(AppTest.from_file("app.py",default_timeout=45).run())
        select_count(app,1);select(app,"Composizione per","Euro")
        enter(app,"Importo (€)","100",0)
        self.assertFalse(run_enabled(app))
        self.assertTrue(any("Somma importi diversa" in w.value for w in app.warning))
        click(app,"Usa totale come budget comune")
        self.assertTrue(run_enabled(app))
        self.assertEqual(app.session_state["lab_settings"]["payment"],140)
        select(app,"Composizione per","Percentuale")
        self.assertTrue(run_enabled(app))
        self.assertAlmostEqual(sum(x["weight"] for x in app.session_state["lab_workspace"]["slots"][0]["items"]),100)

if __name__=="__main__": unittest.main()
