"""Esegui python -m unittest -v test_engine. Dati sintetici, non performance reali."""
import io
import json
import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
from engine import *
from data_source import csv_prices, _currency_scale, yahoo_prices

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.dates=pd.date_range("2017-01-31",periods=121,freq="ME")
        self.flat=pd.DataFrame({"A":100.},index=self.dates)
        self.rising=pd.DataFrame({"A":100*1.01**np.arange(121)},index=self.dates)

    def test_flat_with_cashflows(self):
        r=simulate(self.flat,{"A":1.},3000,200)
        self.assertAlmostEqual(r.metrics["contributed"],3000+121*200)
        self.assertAlmostEqual(r.metrics["final_value"],r.metrics["contributed"])
        self.assertAlmostEqual(r.metrics["cagr"],0)
        self.assertAlmostEqual(r.metrics["max_drawdown"],0)
        self.assertAlmostEqual(r.metrics["xirr"],0,places=10)
        self.assertTrue(np.isnan(r.metrics["sharpe"]))

    def test_constant_returns_with_zero_initial(self):
        r=simulate(self.rising,{"A":1.},0,200)
        self.assertAlmostEqual(r.metrics["cagr"],1.01**12-1)
        self.assertAlmostEqual(r.metrics["final_value"],200*((1.01**121-1)/.01))
        self.assertAlmostEqual(r.path["index"].iloc[-1],100*1.01**120)
        self.assertAlmostEqual(r.metrics["xirr"],1.01**12-1,delta=.0005)
        self.assertEqual(r.metrics["months"],120)

    def test_lump_sum(self):
        r=simulate(self.rising,{"A":1.},3000,0)
        self.assertAlmostEqual(r.metrics["final_value"],3000*1.01**120)
        self.assertAlmostEqual(r.metrics["cagr"],1.01**12-1)
        self.assertEqual(r.rolling["120"]["windows"],1)

    def test_drawdown_independent_of_cashflow(self):
        p=pd.DataFrame({"A":[100,75,100,90]},index=self.dates[:4])
        r=simulate(p,{"A":1.},100,1000)
        self.assertAlmostEqual(r.metrics["max_drawdown"],-.25)
        self.assertAlmostEqual(r.metrics["longest_completed_recovery_months"],2)
        self.assertEqual(r.metrics["open_recovery_months"],1)
        self.assertGreater(r.path.value.iloc[1],r.path.value.iloc[0])

    def test_rebalance(self):
        p=pd.DataFrame({"A":[100,200,100],"B":[100,100,100]},index=pd.date_range("2018-11-30",periods=3,freq="ME"))
        r=simulate(p,{"A":.5,"B":.5},100,0,"Annuale")
        self.assertAlmostEqual(r.metrics["final_value"],112.5)
        no=simulate(p,{"A":.5,"B":.5},100,0,"Nessuno")
        self.assertAlmostEqual(no.metrics["final_value"],100)
        self.assertAlmostEqual(r.path.rebalance_turnover.iloc[1],1/6)

    def test_multi_asset_risk_contributions(self):
        rng=np.random.default_rng(42)
        p=pd.DataFrame(100*np.cumprod(1+rng.normal(.005,.04,(121,10)),axis=0),
                       index=self.dates,columns=[f"T{i}" for i in range(10)])
        r=simulate(p,{c:.1 for c in p},3000,200)
        self.assertEqual(r.diagnostics["etf_count"],10)
        self.assertAlmostEqual(r.diagnostics["effective_etfs"],10)
        self.assertAlmostEqual(sum(r.diagnostics["target_risk_contribution"].values()),1.)
        self.assertEqual(len(r.diagnostics["correlation"]),10)

    def test_pareto_and_benchmark(self):
        a=simulate(self.rising,{"A":1.},0,200)
        b=simulate(self.flat,{"A":1.},0,200)
        self.assertIn("A",pareto({"A":a,"B":b}))
        rel=relative_metrics(a,a)
        self.assertAlmostEqual(rel["cagr_difference"],0)
        self.assertAlmostEqual(rel["tracking_error"],0)
        self.assertTrue(np.isnan(rel["information_ratio"]))
        self.assertEqual(recap({"one":a})["portfolios"].keys(),{"one"})

    def test_rolling_and_years(self):
        r=simulate(self.rising,{"A":1.},0,200)
        self.assertEqual(r.rolling["36"]["windows"],85)
        self.assertAlmostEqual(r.rolling["36"]["min"],1.01**12-1)
        self.assertEqual(r.annual["2017"]["months"],11)
        self.assertFalse(r.annual["2017"]["complete"])
        self.assertTrue(r.annual["2018"]["complete"])

    def test_common_calendar(self):
        a=self.rising.A
        b=a.iloc[12:]*2
        p,coverage,warnings=align_monthly({"A":a,"B":b},"2017-01-01","2026-12-28")
        self.assertEqual(p.index[0],pd.Timestamp("2018-01-31"))
        self.assertEqual(p.index[-1],pd.Timestamp("2026-11-30"))
        self.assertTrue(warnings)
        with self.assertRaisesRegex(ValueError,"Mesi interni"):
            align_monthly({"A":a,"B":b.drop(b.index[4])},"2017-01-01","2026-12-28")

    def test_stale_last_month_and_internal(self):
        dates=pd.to_datetime(["2020-01-31","2020-02-28","2020-03-31","2020-04-04"])
        s=pd.Series([100,105,110,111],index=dates)
        p,*_=align_monthly({"A":s},"2020-01-01","2020-04-30")
        self.assertEqual(len(p),3)
        s.index=pd.to_datetime(["2020-01-31","2020-02-04","2020-03-31","2020-04-30"])
        with self.assertRaisesRegex(ValueError,"troppo lontana"):
            align_monthly({"A":s},"2020-01-01","2020-04-30")

    def test_validation(self):
        w=parse_portfolios(pd.DataFrame(DEFAULT_ROWS,columns=COLS))
        self.assertEqual(len(w),3); self.assertAlmostEqual(sum(w["A · Tradizionale"].values()),1.)
        with self.assertRaisesRegex(ValueError,"somma"):
            parse_portfolios(pd.DataFrame([["X","A",75]],columns=COLS))
        with self.assertRaisesRegex(ValueError,"duplicato"):
            parse_portfolios(pd.DataFrame([["X","A",50],["X","A",50]],columns=COLS))
        with self.assertRaises(ValueError): simulate(self.flat,{"A":1.},0,0)
        with self.assertRaises(ValueError): simulate(self.flat.drop(self.dates[5]),{"A":1.},0,200)

    def test_csv_and_json_and_excel(self):
        raw=self.rising.rename_axis("Date").to_csv().encode()
        series,meta=csv_prices(raw,["A"])
        prices,cov,warn=align_monthly(series,"2017-01-01","2027-01-31")
        a=simulate(prices,{"A":1.},0,200)
        params={"risk_free":0,"initial":0,"monthly_payment":200}
        payload=build_payload({"one":a},"A",a,params,prices,meta,cov,warn,True)
        data=json.loads(payload)
        self.assertEqual(data["schema"],"etf_portfolio_lab/v2")
        self.assertIsNone(data["portfolios"]["one"]["metrics"]["sharpe"])
        self.assertEqual(len(data["data"]["dates"]),len(data["portfolios"]["one"]["monthly_twr"]))
        self.assertIn("benchmark_comparison",data)
        workbook=export_excel({"one":a},"A",a,prices,meta,params,cov,warn)
        import openpyxl
        wb=openpyxl.load_workbook(io.BytesIO(workbook),read_only=True)
        self.assertIn("Metriche",wb.sheetnames)
        self.assertIn("Benchmark",wb.sheetnames)
        self.assertIn("Serie_2",wb.sheetnames)
        wb.close()

    def test_fx_conversion(self):
        class Fake:
            history_metadata={"currency":"GBp","longName":"Test"}
        i=pd.date_range("2020-01-01",periods=3)
        with patch("data_source._history",side_effect=[(Fake(),pd.Series([100,200,300],index=i)),(Fake(),pd.Series([1.2,1.3,1.4],index=i))]):
            series,meta=yahoo_prices(["T.L"],"2020-01-01","2020-01-31")
        np.testing.assert_allclose(series["T.L"],[1.2,2.6,4.2])
        self.assertEqual(meta["T.L"]["currency_conversion"],"GBPEUR=X")
        self.assertEqual(_currency_scale("GBP"),("GBP",1.))

if __name__=="__main__": unittest.main()
