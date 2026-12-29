import unittest
import json
from portfolio_state import *
from etf_catalog import manual_listing

class StateTests(unittest.TestCase):
    def setUp(self):
        self.w=new_workspace()
        self.reg={r["ticker"]:r for r in starter_rows()}
        self.slot=self.w["slots"][0]
    def test_weights_and_duplicate(self):
        for t in ("SWDA.MI","EIMI.MI","IWMO.MI"): add_item(self.slot,self.reg[t],0,self.reg)
        with self.assertRaises(ValueError): materialize(self.w,self.reg)
        equalize(self.slot)
        self.assertAlmostEqual(sum(x["weight"] for x in self.slot["items"]),100)
        self.assertEqual(len(materialize(self.w,self.reg)),1)
        duplicate(self.w,self.slot["id"])
        self.assertEqual(self.w["count"],2)
        self.assertNotEqual(self.w["slots"][1]["items"][0]["id"],self.slot["items"][0]["id"])
        self.w["count"]=1
        self.assertEqual(len(materialize(self.w,self.reg)),1)
        self.w["count"]=2
        self.assertEqual(len(materialize(self.w,self.reg)),2)
    def test_config_roundtrip_and_reject_invalid(self):
        add_item(self.slot,self.reg["SWDA.MI"],100,self.reg)
        self.w["benchmarks"]=[custom_slot("EIMI.MI",[{"ticker":"EIMI.MI","weight":100}])]
        duplicate(self.w,self.slot["id"])
        self.w["count"]=1
        s=default_settings()
        raw=dump_config(self.w,self.reg,s)
        w,r,s2=load_config(raw)
        self.assertEqual(s,s2)
        self.assertEqual(w["count"],1)
        self.assertEqual(materialize_benchmarks(w,r),{"EIMI.MI":{"EIMI.MI":1.}})
        self.assertEqual(w["slots"][1]["items"][0]["ticker"],"SWDA.MI")
        self.assertEqual(materialize(w,r),materialize(self.w,self.reg))
        obj=json.loads(raw); obj["workspace"]["count"]=6
        with self.assertRaises(ValueError): load_config(json.dumps(obj).encode())
        with self.assertRaises(ValueError): load_config(b'{"portfolios":[]}')
    def test_stock_bond_and_duplicates(self):
        stock=manual_listing("US0378331005","AAPL","STOCK")
        add_item(self.slot,stock,100,self.reg); self.reg["AAPL"]=stock
        self.assertEqual(materialize(self.w,self.reg),{"Portafoglio A":{"AAPL":1.}})
        with self.assertRaises(ValueError): add_item(self.slot,stock,0,self.reg)
        with self.assertRaises(ValueError): add_item(self.slot,{"ticker":"BOND","type":"BOND"},0,self.reg)
        idx=manual_listing("","^GSPC","INDEX")
        with self.assertRaises(ValueError): add_item(self.slot,idx,0,self.reg)
        self.reg["^GSPC"]=idx; self.w["benchmarks"]=[custom_slot("Indice",[{"ticker":"^GSPC","weight":100}])]
        self.assertEqual(len(materialize(self.w,self.reg)),1)
