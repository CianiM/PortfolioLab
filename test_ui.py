"""Integration tests of Streamlit session state using synthetic data."""
import unittest
import json
from unittest.mock import patch
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
from etf_catalog import starter_rows

def fake_prices(tickers,start,end):
    dates=pd.date_range(pd.Timestamp(start)+pd.offsets.MonthEnd(0),end,freq="ME")
    rng=np.random.default_rng(42)
    series={t:pd.Series(100*np.cumprod(1+rng.normal(.006,.035,len(dates))),index=dates) for t in tickers}
    meta={t:{"source":"TEST SINTETICO","ticker":t,"quote_currency":"EUR","price_type":"synthetic"} for t in tickers}
    return series,meta

def click(app,label):
    return next(b for b in app.button if b.label==label).click().run(timeout=45)

def select_count(app,n):
    next(s for s in app.selectbox if s.label=="Numero di portafogli da confrontare").set_value(n).run()

class UITest(unittest.TestCase):
    def test_example_to_one_and_export(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            app=AppTest.from_file("app.py",default_timeout=45).run()
            self.assertFalse(app.exception,str(app.exception))
            self.assertTrue(next(b for b in app.button if b.label=="Esegui backtest").disabled)
            select_count(app,5)
            self.assertEqual(len([x for x in app.text_input if x.label=="Nome portafoglio"]),5)
            select_count(app,2)
            self.assertEqual(len([x for x in app.text_input if x.label=="Nome portafoglio"]),2)
            next(c for c in app.checkbox if c.label.startswith("Confermo di sostituire")).check().run()
            click(app,"Carica esempi A/B/C")
            self.assertFalse(app.exception,str(app.exception))
            click(app,"Esegui backtest")
            self.assertFalse(app.exception,str(app.exception))
            self.assertFalse(app.error,str(app.error))
            self.assertEqual(len(app.session_state["run"]["results"]),3)
            old_ids={g.proto.id for g in app.get("plotly_chart")}
            click(app,"Genera JSON per ChatGPT")
            self.assertIn("json_export",app.session_state)
            select_count(app,1)
            self.assertNotIn("run",app.session_state)
            self.assertNotIn("json_export",app.session_state)
            self.assertEqual(len(app.get("plotly_chart")),0)
            click(app,"Esegui backtest")
            self.assertFalse(app.exception,str(app.exception))
            self.assertFalse(app.error,str(app.error))
            run=app.session_state["run"]
            self.assertEqual(list(run["results"]),["A · Tradizionale"])
            self.assertEqual(set(run["prices"].columns),{"SWDA.MI","EIMI.MI"})
            self.assertEqual(len(run["benchmarks"]),1)
            for g in app.get("plotly_chart"):
                self.assertNotIn(g.proto.id,old_ids)
                fig=json.loads(g.proto.spec)
                self.assertEqual(fig["layout"]["paper_bgcolor"],"#0D1420")
                self.assertFalse(any(t.get("name") in ["B · Momentum","C · Multifattoriale"] for t in fig["data"]))
            self.assertNotIn("json_export",app.session_state)
            click(app,"Genera JSON per ChatGPT")
            exported=json.loads(app.session_state["json_export"]["payload"])
            self.assertEqual(set(exported["portfolios"]),{"A · Tradizionale"})
            select_count(app,3)
            self.assertEqual(len(app.session_state["lab_workspace"]["slots"][2]["items"]),4)

    def test_add_and_duplicate(self):
        row=next(r for r in starter_rows() if r["isin"]=="IE00BK5BQT80")
        with patch("etf_catalog.discover",return_value=([row],[],"IE00BK5BQT80")),patch("data_source.yahoo_prices",side_effect=fake_prices):
            app=AppTest.from_file("app.py",default_timeout=45).run()
            click(app,"Aggiungi strumento")
            next(x for x in app.text_input if x.label=="ISIN, nome, ticker o URL justETF").set_value(row["isin"]).run()
            click(app,"Cerca strumento")
            self.assertFalse(app.exception,str(app.exception))
            click(app,"Aggiungi al portafoglio")
            self.assertFalse(app.exception,str(app.exception))
            w=app.session_state["lab_workspace"]
            self.assertEqual(w["slots"][0]["items"][0]["ticker"],"VWCE.MI")
            self.assertEqual(w["slots"][0]["items"][0]["weight"],100.)
            next(x for x in app.number_input if x.label=="Peso (%)").set_value(80.).run()
            self.assertTrue(next(b for b in app.button if b.label=="Esegui backtest").disabled)
            click(app,"Equipondera")
            self.assertEqual(app.session_state["lab_workspace"]["slots"][0]["items"][0]["weight"],100)
            click(app,"Duplica")
            self.assertEqual(app.session_state["lab_workspace"]["count"],2)
            next(r for r in app.radio if r.label=="Origine benchmark").set_value("Personalizzati").run()
            click(app,"Nuovo benchmark personalizzato")
            click(app,"Aggiungi strumento al benchmark")
            next(x for x in app.text_input if x.label=="ISIN, nome, ticker o URL justETF").set_value(row["isin"]).run()
            click(app,"Cerca strumento")
            click(app,"Aggiungi al benchmark")
            self.assertEqual(app.session_state["lab_workspace"]["benchmarks"][0]["items"][0]["ticker"],"VWCE.MI")
            self.assertFalse(app.exception,str(app.exception))
            click(app,"Esegui backtest")
            self.assertFalse(app.error,str(app.error))
            self.assertFalse(app.exception,str(app.exception))
            self.assertEqual(len(app.session_state["run"]["results"]),2)
