"""Catalog shortcuts and native result navigation regression tests."""
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from test_ui import fake_prices, click, select_count
from test_cashflows import example, enter, select
from etf_catalog import starter_rows

WORLD="IE00B4L5Y983"
EM="IE00BKM4GZ66"
VWCE="IE00BK5BQT80"

def pick(a,isin):
    return next(s for s in a.selectbox if s.label=="ETF di esempio").set_value(isin).run()

def btn(a,label):
    return next(b for b in a.button if b.label==label)

class UsabilityTests(unittest.TestCase):
    def assert_clean(self,a):
        self.assertFalse(a.exception)
        self.assertFalse(a.error)

    def test_catalog_direct_add_no_network(self):
        with patch("etf_catalog.discover",side_effect=AssertionError("Unexpected search")) as live, patch("data_source.yahoo_prices",side_effect=AssertionError("Unexpected history")) as history:
            a=AppTest.from_file("app.py",default_timeout=45).run()
            click(a,"Aggiungi strumento")
            pick(a,WORLD)
            self.assert_clean(a)
            self.assertFalse(any(b.label in ("Usa ISIN dell'esempio","Cerca strumento") for b in a.button))
            self.assertFalse(btn(a,"Aggiungi al portafoglio").disabled)
            enter(a,"Peso da assegnare (%)","80")
            click(a,"Aggiungi al portafoglio")
            self.assert_clean(a)
            click(a,"Aggiungi strumento")
            pick(a,EM)
            self.assertEqual(next(x for x in a.text_input if x.label=="Peso da assegnare (%)").value,"20,00")
            click(a,"Aggiungi al portafoglio")
            slot=a.session_state["lab_workspace"]["slots"][0]
            self.assertEqual([(i["ticker"],i["weight"]) for i in slot["items"]],[("SWDA.MI",80),("EIMI.MI",20)])
            self.assertEqual(a.session_state["instrument_registry"]["SWDA.MI"]["isin"],WORLD)
            live.assert_not_called(); history.assert_not_called()

    def test_switch_catalog_then_live_no_stale_candidate(self):
        row=next(r for r in starter_rows() if r["isin"]==EM)
        with patch("etf_catalog.discover",return_value=([row],[],EM)) as live:
            a=AppTest.from_file("app.py",default_timeout=45).run()
            click(a,"Aggiungi strumento")
            pick(a,WORLD)
            enter(a,"Peso da assegnare (%)","abc")
            self.assertTrue(btn(a,"Aggiungi al portafoglio").disabled)
            pick(a,VWCE)
            self.assert_clean(a)
            self.assertEqual(a.session_state["search_hit"]["items"][0]["ticker"],"VWCE.MI")
            self.assertFalse(btn(a,"Aggiungi al portafoglio").disabled)
            click(a,"Cerca invece per ISIN, nome o ticker")
            self.assertNotIn("search_hit",a.session_state)
            self.assertFalse(any(b.label=="Aggiungi al portafoglio" for b in a.button))
            enter(a,"ISIN, nome, ticker o URL justETF",EM)
            click(a,"Cerca strumento")
            live.assert_called_once_with(EM)
            self.assert_clean(a)
            click(a,"Aggiungi al portafoglio")
            self.assertEqual(a.session_state["lab_workspace"]["slots"][0]["items"][0]["ticker"],"EIMI.MI")

    def test_catalog_euro_and_benchmark_duplicate_guard(self):
        with patch("etf_catalog.discover",side_effect=AssertionError("Unexpected search")) as live:
            a=AppTest.from_file("app.py",default_timeout=45).run()
            select(a,"Budget dei confronti","Indipendente")
            select(a,"Composizione per","Euro")
            click(a,"Aggiungi strumento")
            pick(a,WORLD)
            enter(a,"Importo da assegnare (€)","125.50")
            click(a,"Aggiungi al portafoglio")
            self.assert_clean(a)
            slot=a.session_state["lab_workspace"]["slots"][0]
            self.assertEqual(slot["items"][0]["amount"],125.5)
            click(a,"Aggiungi strumento")
            pick(a,WORLD)
            enter(a,"Importo da assegnare (€)","10")
            click(a,"Aggiungi al portafoglio")
            self.assertFalse(a.exception)
            self.assertTrue(any("già presente" in e.value for e in a.error))
            self.assertEqual(len(slot["items"]),1)
            click(a,"Aggiungi strumento")
            select(a,"Origine benchmark","Personalizzati")
            click(a,"Nuovo benchmark personalizzato")
            click(a,"Aggiungi strumento al benchmark")
            pick(a,EM)
            click(a,"Aggiungi al benchmark")
            self.assert_clean(a)
            self.assertEqual(a.session_state["lab_workspace"]["benchmarks"][0]["items"][0]["ticker"],"EIMI.MI")
            live.assert_not_called()

    def test_all_result_destinations(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            a=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(a,1)
            click(a,"Esegui backtest")
            self.assert_clean(a)
            self.assertEqual([x.label for x in a.tabs],["Sintesi","Rendimenti e rischio","Diversificazione","Robustezza","Dati ed export"])
            self.assertTrue(a.get("plotly_chart"))
            click(a,"Genera JSON per ChatGPT")
            self.assertIn("json_export",a.session_state)

if __name__=="__main__":
    unittest.main()
