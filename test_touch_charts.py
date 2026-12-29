"""Regression tests for the client-side presentation adapter, no network/AI."""
import json
import unittest
from unittest.mock import patch
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from streamlit.testing.v1 import AppTest
from test_ui import fake_prices, click, select_count
from test_cashflows import example, select
import touch_charts as tc

def components(a):
    rows={}
    for item in a.get("component_instance"):
        args=json.loads(item.proto.json_args)
        if "payload" in args:
            p=args["payload"]
            rows[p["chart_id"].split("_touch_",1)[1]]=(item.proto.id,p)
    return rows

def chart_series(p):
    return {s["name"]:s for s in p["series"]}

def finite_points(s):
    return [(v["time"],v.get("value")) for v in s["points"]]

class TouchTests(unittest.TestCase):
    def assert_clean(self,a):
        self.assertFalse(a.exception)
        self.assertFalse(a.error)

    def test_adapter_exact_dates_values_and_gaps(self):
        dates=pd.date_range("2020-01-31",periods=5,freq="ME")
        fig=go.Figure()
        fig.add_scatter(x=dates,y=[np.nan,-2.123456,0,1.005,np.inf],name="P <script>",line=dict(color="#38BDF8",dash="dashdot"))
        p=tc.make_payload(fig,"monthly_returns","run_1")
        self.assertEqual(p["unit"],"%")
        self.assertTrue(p["zero_line"])
        self.assertEqual(p["series"][0]["name"],"P <script>")
        self.assertEqual(p["series"][0]["style"],4)
        self.assertEqual(finite_points(p["series"][0]),[(d.date().isoformat(),v) for d,v in zip(dates,[None,-2.123456,0,1.005,None])])
        self.assertNotIn("NaN",json.dumps(p,allow_nan=False))
        self.assertNotIn("value",p["series"][0]["points"][0])
        with self.assertRaises(ValueError): tc.make_payload(fig,"allocation","run_1")
        with self.assertRaises(ValueError): tc.make_payload(go.Figure(go.Scatter(x=[dates[0],dates[0]],y=[1,2])),"twr_index","run_1")
        self.assertTrue(tc.available())
        self.assertEqual(tc.SCHEMA,"portfolio_lab_touch/v1")

    def test_actual_payloads_match_all_periods_and_funding(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            a=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(a,1)
            click(a,"Esegui backtest")
            self.assert_clean(a)
            run=a.session_state["run"]; p=components(a)
            expected={"capital_pac","twr_index","drawdown","monthly_returns","rolling_36"}
            self.assertEqual(set(p),expected)
            self.assertEqual(len(a.get("plotly_chart")),3)
            r=next(iter(run["results"].values()))
            n=next(iter(run["results"]))
            bname,b=next(iter(run["benchmarks"].items()))
            bench="Benchmark · "+bname
            for key,field,scale in [("capital_pac","value",1),("twr_index","index",1),("drawdown","drawdown",100),("monthly_returns","twr",100)]:
                payload=p[key][1]
                for label,result in [(n,r),(bench,b)]:
                    points=finite_points(chart_series(payload)[label])
                    expected_values=[(d.date().isoformat(),float(v)*scale if np.isfinite(v) else None) for d,v in result.path[field].items()]
                    self.assertEqual(points,expected_values)
            self.assertEqual(finite_points(chart_series(p["capital_pac"][1])["Capitale versato"]),[(d.date().isoformat(),float(v)) for d,v in r.path.contributed.items()])
            self.assertEqual(finite_points(chart_series(p["rolling_36"][1])[n]),[(d.date().isoformat(),float(v)*100) for d,v in r.rolling_series[36].items()])
            # Same run and same graph identity after a normal export interaction.
            click(a,"Genera JSON per ChatGPT")
            self.assertEqual(components(a),p)
            self.assertEqual(a.session_state["run"]["run_id"],run["run_id"])
            # New run is a new component identity and no stale series.
            select_count(a,2)
            self.assertEqual(components(a),{})
            click(a,"Esegui backtest")
            self.assert_clean(a)
            p2=components(a)
            self.assertTrue(set(x[0] for x in p.values()).isdisjoint(x[0] for x in p2.values()))
            self.assertEqual(len(chart_series(p2["capital_pac"][1])),4)
            self.assertNotIn("json_export",a.session_state)

    def test_classic_preference_and_missing_bundle_fallback(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            a=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(a,1);click(a,"Esegui backtest")
            run_id=a.session_state["run"]["run_id"]
            select(a,"Grafici temporali","Plotly classico")
            self.assert_clean(a)
            self.assertEqual(components(a),{})
            self.assertEqual(len(a.get("plotly_chart")),8)
            self.assertEqual(a.session_state["run"]["run_id"],run_id)
            select(a,"Grafici temporali","Touch")
            self.assertEqual(len(components(a)),5)
            with patch("touch_charts.available",return_value=False):
                a.run()
                self.assert_clean(a)
                self.assertTrue(any("Componente Touch non disponibile" in x.value for x in a.warning))
                self.assertEqual(len(a.get("plotly_chart")),8)
                self.assertEqual(components(a),{})
                self.assertEqual(a.session_state["run"]["run_id"],run_id)

    def test_distinct_flows_have_distinct_contribution_paths(self):
        with patch("data_source.yahoo_prices",side_effect=fake_prices):
            a=example(AppTest.from_file("app.py",default_timeout=45).run())
            select_count(a,2)
            select(a,"Budget dei confronti","Indipendente")
            select(a,"Tipo investimento","PIC",1)
            from test_cashflows import enter
            enter(a,"Versamento unico (€)","12000")
            click(a,"Esegui backtest")
            self.assert_clean(a)
            run=a.session_state["run"]
            s=chart_series(components(a)["capital_pac"][1])
            names=list(run["results"])
            # Benchmark shares the first portfolio's cashflows and is grouped with it.
            self.assertIn("Versato · "+names[0],s)
            self.assertIn("Versato · "+names[1],s)
            for n in names:
                self.assertEqual(finite_points(s["Versato · "+n]),[(d.date().isoformat(),float(v)) for d,v in run["results"][n].path.contributed.items()])

if __name__=="__main__":
    unittest.main()
