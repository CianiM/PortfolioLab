import io
import json
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from streamlit.testing.v1 import AppTest
from benchmark_library import *
from portfolio_state import *
from etf_catalog import manual_listing
from engine import *
from test_ui import fake_prices, click, select_count

class BenchmarkTests(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(MODELS),26)
        w=new_workspace(); reg=default_registry()
        for mid,m in MODELS.items():
            w["benchmarks"]=[model_slot(mid)]
            weights=materialize_benchmarks(w,reg)[m["name"]]
            self.assertAlmostEqual(sum(weights.values()),1)
            self.assertTrue(all(reg[t].get("history_first") for t in weights))
        self.assertEqual(len([m for m in MODELS.values() if m["category"]==CATEGORIES[0]]),16)

    def test_saved_roundtrip_and_v1(self):
        reg=default_registry(); w=new_workspace()
        add_item(w["slots"][0],reg["SWDA.MI"],100,reg)
        w["benchmarks"]=[model_slot("global_60_40"),model_slot("permanent")]
        cloned=clone_custom(w["benchmarks"][0],w["benchmarks"]); w["saved_benchmarks"].append(cloned)
        cloned["items"][0]["weight"]=70.; cloned["items"][1]["weight"]=30.
        raw=dump_config(w,reg,default_settings())
        x,r,_=load_config(raw)
        self.assertEqual(materialize_benchmarks(w,reg),materialize_benchmarks(x,r))
        self.assertEqual(x["saved_benchmarks"][0]["derived_from"],"global_60_40")
        self.assertEqual(x["benchmarks"][0]["model_id"],"global_60_40")
        self.assertEqual(len(materialize_benchmarks(x,r)),2)
        x["benchmarks"][0]["items"][0]["weight"]=70.
        with self.assertRaises(ValueError): materialize_benchmarks(x,r)
        old=json.loads(raw);old["schema"]="portfolio_lab_config/v1";old["workspace"].pop("benchmarks");old["workspace"].pop("saved_benchmarks");old["workspace"]["benchmark"]="SWDA.MI"
        x,r,_=load_config(json.dumps(old).encode())
        self.assertEqual(materialize_benchmarks(x,r),{"SWDA.MI":{"SWDA.MI":1.}})

    def test_index_guard(self):
        reg=default_registry()
        idx=manual_listing("","^GSPC","INDEX");reg["^GSPC"]=idx
        b=custom_slot()
        add_item(b,idx,100,reg,True)
        with self.assertRaises(ValueError): add_item(b,reg["SWDA.MI"],0,reg,True)

    def test_export_multiple(self):
        series,meta=fake_prices(("SWDA.MI","EIMI.MI","VTI"),"2017-01-01","2025-12-31")
        prices,cov,warn=align_monthly(series,"2017-01-01","2025-12-31")
        orig=simulate(prices,{"SWDA.MI":1.},3000,200)
        b=simulate(prices,{"SWDA.MI":.8,"EIMI.MI":.2},3000,200)
        r={"P1":orig,"P2":b}; benches={"B1":orig,"B2":b,"B3":orig}
        params={"risk_free":0.,"app_version":"4.0.0"}
        payload=json.loads(build_payload_many(r,benches,params,prices,meta,cov,warn,True))
        self.assertEqual(len(payload["benchmark_comparison"]),3)
        self.assertEqual(len(comparisons(r,benches,0)),6)
        self.assertEqual(payload["benchmark_comparison"]["B1"]["P1"]["cagr_difference"],0)
        self.assertEqual(set(payload["benchmarks"]),set(benches))
        frames={n:f for n,f,i in export_frames(r,benches,prices,meta,params,cov,warn)}
        self.assertEqual(len(frames["Metriche"]),5)
        self.assertEqual(len(frames["Benchmark"]),6)
        self.assertEqual(set(frames["Pesi"].role),{"portfolio","benchmark"})
        with ZipFile(io.BytesIO(export_excel_many(r,benches,prices,meta,params,cov,warn))) as z:
            self.assertIsNone(z.testzip())

    def test_custom_clone_save_reload_ui(self):
        app=AppTest.from_file("app.py",default_timeout=45).run()
        next(s for s in app.selectbox if s.label=="Scegli un modello").set_value("global_60_40").run()
        click(app,"Aggiungi benchmark")
        click(app,"Duplica come personalizzato")
        next(x for x in app.text_input if x.label=="Nome benchmark").set_value("Mio bilanciato").run()
        weights=[x for x in app.number_input if x.label=="Peso benchmark (%)"]
        weights[0].set_value(70.).run()
        weights=[x for x in app.number_input if x.label=="Peso benchmark (%)"]
        weights[1].set_value(30.).run()
        click(app,"Salva / aggiorna")
        w=app.session_state["lab_workspace"]
        self.assertEqual(len(w["saved_benchmarks"]),1)
        self.assertEqual(w["saved_benchmarks"][0]["items"][0]["weight"],70.)
        self.assertEqual(w["benchmarks"][0]["items"][0]["weight"],60.)
        [b for b in app.button if b.label=="Rimuovi benchmark"][-1].click().run()
        next(r for r in app.radio if r.label=="Origine benchmark").set_value("Personalizzati").run()
        click(app,"Carica benchmark salvato")
        self.assertFalse(app.exception,str(app.exception))
        self.assertEqual(app.session_state["lab_workspace"]["benchmarks"][-1]["name"],"Mio bilanciato")
        self.assertEqual(app.session_state["lab_workspace"]["benchmarks"][-1]["items"][1]["weight"],30.)

    def test_remove_multiple_ui(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            app=AppTest.from_file("app.py",default_timeout=45).run()
            next(c for c in app.checkbox if c.label.startswith("Confermo di sostituire")).check().run()
            click(app,"Carica esempi A/B/C")
            next(s for s in app.selectbox if s.label=="Scegli un modello").set_value("global_60_40").run()
            click(app,"Aggiungi benchmark")
            next(r for r in app.radio if r.label=="Origine benchmark").set_value("Modelli esterni").run()
            next(s for s in app.selectbox if s.label=="Scegli un modello").set_value("golden_butterfly").run()
            click(app,"Aggiungi benchmark")
            self.assertEqual(len(app.session_state["lab_workspace"]["benchmarks"]),3)
            click(app,"Esegui backtest")
            self.assertFalse(app.error,str(app.error));self.assertFalse(app.exception,str(app.exception))
            self.assertEqual(len(app.session_state["run"]["benchmarks"]),3)
            click(app,"Genera JSON per ChatGPT")
            p=json.loads(app.session_state["json_export"]["payload"])
            self.assertEqual(sum(len(x) for x in p["benchmark_comparison"].values()),9)
            # Remove two benchmark cards and hide two portfolios.
            [b for b in app.button if b.label=="Rimuovi benchmark"][-1].click().run()
            self.assertNotIn("run",app.session_state);self.assertNotIn("json_export",app.session_state)
            [b for b in app.button if b.label=="Rimuovi benchmark"][-1].click().run()
            select_count(app,1)
            click(app,"Esegui backtest")
            self.assertFalse(app.error,str(app.error)); self.assertFalse(app.exception,str(app.exception))
            self.assertEqual(set(app.session_state["run"]["prices"].columns),{"SWDA.MI","EIMI.MI"})
            self.assertEqual(len(app.session_state["run"]["benchmarks"]),1)
            for g in app.get("plotly_chart"):
                self.assertFalse(any("Golden Butterfly" in str(t.get("name")) or "Globale 60/40" in str(t.get("name")) for t in json.loads(g.proto.spec)["data"]))
            click(app,"Genera JSON per ChatGPT")
            p=json.loads(app.session_state["json_export"]["payload"]);self.assertEqual(len(p["benchmarks"]),1)
            self.assertEqual(len(p["portfolios"]),1)

if __name__=="__main__": unittest.main()
