"""Regression tests for a partial update of the Streamlit deployment."""
import unittest
import json
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
import engine
from test_ui import fake_prices, click, select_count
from test_cashflows import example

class DeploymentTests(unittest.TestCase):
    def assert_guard(self,attribute,value,fragment):
        with patch(attribute,value):
            a=AppTest.from_file("app.py",default_timeout=45)
            a.session_state["run"]={"old":True}
            a.session_state["json_export"]={"old":True}
            a.run()
            self.assertEqual(len(a.exception),0)
            self.assertTrue(any(fragment in e.value for e in a.error))
            self.assertFalse(any(b.label=="Esegui backtest" for b in a.button))
            self.assertNotIn("run",a.session_state)
            self.assertNotIn("json_export",a.session_state)

    def test_old_engine(self):
        self.assert_guard("engine.VERSION","2.0.0","engine.py: versione caricata 2.0.0; attesa 4.1.0")

    def test_old_state(self):
        self.assert_guard("portfolio_state.SCHEMA","portfolio_lab_config/v2","portfolio_state.py: schema caricato portfolio_lab_config/v2")

    def test_missing_fields_and_recovery(self):
        original=engine.comparisons
        def incomplete(*args):
            rows=original(*args)
            for row in rows:
                for key in ("same_cashflows","contribution_difference","profit_difference","xirr_difference"):
                    row.pop(key)
            return rows
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            a=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(a,1)
            click(a,"Esegui backtest")
            self.assertFalse(a.exception)
            click(a,"Genera JSON per ChatGPT")
            self.assertIn("json_export",a.session_state)
            with patch("engine.comparisons",side_effect=incomplete):
                click(a,"Esegui backtest")
                self.assertFalse(a.exception)
                self.assertTrue(any("campi mancanti" in e.value and "same_cashflows" in e.value for e in a.error))
                self.assertNotIn("run",a.session_state)
                self.assertNotIn("json_export",a.session_state)
            click(a,"Esegui backtest")
            self.assertFalse(a.exception)
            self.assertFalse(a.error)
            self.assertEqual(len(a.session_state["run"]["comparison_rows"]),1)

    def test_buffett_comparison_and_no_benchmark(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            a=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(a,1)
            click(a,"Rimuovi benchmark")
            next(s for s in a.selectbox if s.label=="Scegli un modello").set_value("buffett").run()
            click(a,"Aggiungi benchmark")
            click(a,"Esegui backtest")
            self.assertFalse(a.exception)
            self.assertFalse(a.error)
            rows=a.session_state["run"]["comparison_rows"]
            self.assertEqual(len(rows),1)
            r=rows[0]
            self.assertEqual(r["Benchmark"],"Buffett 90/10")
            self.assertTrue(r["same_cashflows"])
            self.assertAlmostEqual(r["final_value_difference"],r["contribution_difference"]+r["profit_difference"])
            click(a,"Genera JSON per ChatGPT")
            exported=json.loads(a.session_state["json_export"]["payload"])
            self.assertEqual(set(exported["benchmarks"]),{"Buffett 90/10"})
            click(a,"Rimuovi benchmark")
            click(a,"Esegui backtest")
            self.assertFalse(a.exception)
            self.assertFalse(a.error)
            self.assertEqual(a.session_state["run"]["comparison_rows"],[])

if __name__=="__main__":
    unittest.main()
