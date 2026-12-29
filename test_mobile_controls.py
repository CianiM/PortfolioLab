"""Regression coverage for compact configuration, active benchmarks and money sliders."""
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from test_ui import fake_prices, click, select_count
from test_cashflows import example, enter, select, run_enabled
from cashflows import MAX_EUR, numeric_text

def panels(a):
    return [e for e in a.expander if e.label.startswith(("Portafoglio 1 ·","Portafoglio 2 ·","Portafoglio 3 ·","Portafoglio 4 ·","Portafoglio 5 ·","Benchmark ·"))]

def selector(a):
    return next(s for s in a.selectbox if s.label=="Scegli un modello")

def slider(a,label,index=0):
    return [x for x in a.slider if x.label==label+" · regolazione rapida"][index]

def field(a,label,index=0):
    return [x for x in a.text_input if x.label==label][index]

class MobileControlTests(unittest.TestCase):
    def assert_clean(self,a):
        self.assertFalse(a.exception)
        self.assertFalse(a.error)

    def test_completion_collapses_and_preserves_editors_and_export(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            a=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(a,1)
            self.assertEqual(len(panels(a)),2)
            self.assertTrue(all(x.proto.expanded for x in panels(a)))
            self.assertIsNone(selector(a).value)
            click(a,"Rimuovi benchmark")
            selector(a).set_value("buffett").run()
            click(a,"Aggiungi benchmark")
            self.assertIsNone(selector(a).value)
            self.assertIn("Buffett 90/10",panels(a)[1].label)
            # Merely previewing a different model must never activate it.
            selector(a).set_value("world").run()
            self.assertEqual([x["name"] for x in a.session_state["lab_workspace"]["benchmarks"]],["Buffett 90/10"])
            epoch=a.session_state["editor_epoch"]
            click(a,"Esegui backtest")
            self.assert_clean(a)
            self.assertEqual(a.session_state["editor_epoch"],epoch+1)
            self.assertTrue(a.session_state["editor_compact"])
            self.assertTrue(all(not x.proto.expanded for x in panels(a)))
            self.assertIsNone(selector(a).value)
            self.assertEqual(list(a.session_state["run"]["benchmarks"]),["Buffett 90/10"])
            self.assertIn("Buffett 90/10",panels(a)[1].label)
            self.assertTrue(any(x.label=="Aggiungi strumento" for x in a.button))
            run_id=a.session_state["run"]["run_id"]
            click(a,"Genera JSON per ChatGPT")
            self.assertEqual(a.session_state["run"]["run_id"],run_id)
            self.assertEqual(a.session_state["editor_epoch"],epoch+1)
            self.assertIn("json_export",a.session_state)
            # Editing a collapsed panel is still possible after opening it;
            # changing weights invalidates cached results and exports.
            enter(a,"Peso (%)","70")
            self.assertNotIn("run",a.session_state)
            self.assertNotIn("json_export",a.session_state)
            self.assertFalse(run_enabled(a))
            enter(a,"Peso (%)","80")
            click(a,"Esegui backtest")
            self.assert_clean(a)
            self.assertEqual(a.session_state["editor_epoch"],epoch+2)
            self.assertTrue(all(not x.proto.expanded for x in panels(a)))
            select_count(a,2)
            self.assertFalse(a.session_state["editor_compact"])
            self.assertTrue(all(x.proto.expanded for x in panels(a)))

    def test_failed_calculation_does_not_collapse(self):
        # Distinct dates to avoid a cached price response from other tests.
        with patch("data_source.yahoo_prices",side_effect=ValueError("test: storico non disponibile")):
            a=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(a,1)
            from datetime import date
            next(x for x in a.date_input if x.label=="Data iniziale").set_value(date(2019,2,1)).run()
            old=a.session_state["editor_epoch"]
            click(a,"Esegui backtest")
            self.assertFalse(a.exception)
            self.assertTrue(any("storico non disponibile" in x.value for x in a.error))
            self.assertNotIn("run",a.session_state)
            self.assertEqual(a.session_state["editor_epoch"],old)
            self.assertTrue(all(x.proto.expanded for x in panels(a)))

    def test_shared_slider_sync_boundaries_and_result_invalidation(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            a=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(a,1)
            click(a,"Esegui backtest")
            click(a,"Genera JSON per ChatGPT")
            for label,key,base in [("Capitale iniziale (€)","initial",50000.),("Rata mensile (€)","payment",2000.)]:
                self.assertEqual(slider(a,label).min,0.)
                self.assertEqual(slider(a,label).max,base)
                for v in (0.,base,123.45):
                    slider(a,label).set_value(v).run()
                    self.assert_clean(a)
                    self.assertEqual(a.session_state["lab_settings"][key],v)
                    self.assertEqual(field(a,label).value,numeric_text(v))
                self.assertNotIn("run",a.session_state)
                self.assertNotIn("json_export",a.session_state)
                enter(a,label,str(base+0.12))
                self.assertEqual(slider(a,label).value,base+0.12)
                self.assertGreaterEqual(slider(a,label).max,base+0.12)
                enter(a,label,str(MAX_EUR))
                self.assertEqual(slider(a,label).value,float(MAX_EUR))
                self.assertEqual(slider(a,label).max,float(MAX_EUR))
                for bad in ("-1",str(MAX_EUR+1),"abc","NaN"):
                    enter(a,label,bad)
                    self.assertFalse(a.exception)
                    self.assertFalse(run_enabled(a))
                    self.assertEqual(a.session_state["lab_settings"][key],float(MAX_EUR))
                    self.assertEqual(slider(a,label).value,float(MAX_EUR))
                # Moving the slider is a valid way to recover from invalid text.
                slider(a,label).set_value(250.).run()
                self.assertEqual(field(a,label).value,"250,00")
                self.assertEqual(a.session_state["lab_settings"][key],250.)
            self.assertTrue(run_enabled(a))
            click(a,"Esegui backtest")
            self.assert_clean(a)
            self.assertTrue(all(f["initial"]==250. and f["payment"]==250. for group in a.session_state["run"]["params"]["funding"].values() for f in group.values()))

    def test_independent_pac_pic_and_euro_fields(self):
        a=example(AppTest.from_file("app.py",default_timeout=45).run())
        select_count(a,1)
        select(a,"Budget dei confronti","Indipendente")
        for label,v in [("Capitale iniziale portafoglio (€)",500.75),("Rata mensile portafoglio (€)",150.25),("Capitale iniziale benchmark (€)",700.),("Rata mensile benchmark (€)",300.)]:
            slider(a,label).set_value(v).run()
            self.assert_clean(a)
            self.assertEqual(field(a,label).value,numeric_text(v))
        w=a.session_state["lab_workspace"]
        self.assertEqual(w["slots"][0]["funding"]["payment"],150.25)
        self.assertEqual(w["benchmarks"][0]["funding"]["payment"],300.)
        select(a,"Tipo investimento","PIC")
        slider(a,"Versamento unico (€)").set_value(12000.).run()
        self.assertEqual(w["slots"][0]["funding"]["initial"],12000.)
        self.assertEqual(field(a,"Versamento unico (€)").value,"12000,00")
        select(a,"Tipo investimento","PAC")
        self.assertEqual(slider(a,"Capitale iniziale portafoglio (€)").value,12000.)
        select(a,"Composizione per","Euro")
        self.assertFalse(any(x.label=="Rata mensile portafoglio (€) · regolazione rapida" for x in a.slider))
        self.assertTrue(any(x.label=="Capitale iniziale portafoglio (€) · regolazione rapida" for x in a.slider))

if __name__=="__main__":
    unittest.main()
