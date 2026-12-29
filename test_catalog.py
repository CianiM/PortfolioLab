"""Identity and provider tests with mocked data; no network access."""
import unittest
from unittest.mock import patch
from etf_catalog import (STARTER,valid_isin,parse_query,profile_url,discover,figi_listings,
                         catalogue_search,registry_record,manual_listing)

class CatalogueTest(unittest.TestCase):
    def test_isin_validation_and_url(self):
        for i,_,_ in STARTER: self.assertTrue(valid_isin(i))
        self.assertFalse(valid_isin("IE00B4L5Y984"))
        mode,value=parse_query("https://www.justetf.com/it/etf-profile.html?isin=ie00b4l5y983")
        self.assertEqual((mode,value),("isin","IE00B4L5Y983"))
        self.assertEqual(parse_query("ie00 b4l5y983"),("isin","IE00B4L5Y983"))
        self.assertIn("IE00B4L5Y983",profile_url(value))
        with self.assertRaises(ValueError): parse_query("IE00B4L5Y984")
        with self.assertRaises(ValueError): parse_query("https://malicious.test/it/etf-profile.html?isin=IE00B4L5Y983")
        with self.assertRaises(ValueError): parse_query("https://www.justetf.com/it/etf-profile.html?isin=IE00B4L5Y983&isin=IE00BKM4GZ66")

    def test_catalogue(self):
        self.assertEqual(catalogue_search("IE00B4L5Y983")[0]["ticker"],"SWDA.MI")
        self.assertIn("IWMO.MI",[r["ticker"] for r in catalogue_search("world momentum")])
        self.assertEqual(catalogue_search("nonsense query"),[])

    def test_exact_isin_figi_mapping(self):
        jobs=[{"data":[{"ticker":"SSAC","securityType":"ETP","name":"ACWI"}]},
              {"data":[{"ticker":"IUSQ","securityType":"ETP","name":"ACWI"}]},
              {"warning":"No identifier found"}, {"data":[{"ticker":"ACWI","securityType":"Corporate Bond"}]},
              {"data":[{"ticker":"SSAC","securityType":"ETP"}]}, {"warning":"No identifier found"}]
        with patch("etf_catalog._openfigi_request",return_value=jobs) as req:
            rows=figi_listings("IE00B6R52259")
        self.assertEqual([r["ticker"] for r in rows],["SSAC.MI","IUSQ.DE","SSAC.L"])
        self.assertEqual(req.call_args.args[0][0]["idValue"],"IE00B6R52259")
        self.assertEqual(req.call_args.args[0][0]["exchCode"],"IM")

    def test_stock_and_index(self):
        with patch("etf_catalog.figi_listings",return_value=[]),patch("etf_catalog._yahoo_quotes",return_value=[
            {"symbol":"AAPL","quoteType":"EQUITY","isin":"US0378331005"},
            {"symbol":"BOND","quoteType":"BOND"},{"symbol":"^GSPC","quoteType":"INDEX"}]):
            rows,_,_=discover("US0378331005")
            self.assertEqual([r["ticker"] for r in rows],["AAPL"])
            self.assertEqual(rows[0]["justetf_url"],"")
            rows,_,_=discover("Apple")
            self.assertEqual({r["ticker"] for r in rows},{"AAPL","^GSPC"})

    def test_provider_failure_keeps_starter(self):
        with patch("etf_catalog._openfigi_request",side_effect=TimeoutError),patch("etf_catalog._yahoo_quotes",side_effect=TimeoutError):
            found,notes,isin=discover("IE00B4L5Y983")
        self.assertEqual(isin,"IE00B4L5Y983"); self.assertEqual(found[0]["ticker"],"SWDA.MI")
        self.assertEqual(len(notes),2)

    def test_yahoo_candidate_requires_confirmation(self):
        with patch("etf_catalog.figi_listings",return_value=[]),patch("etf_catalog._yahoo_quotes",
                return_value=[{"symbol":"SSAC.L","quoteType":"ETF","longname":"ACWI"},
                              {"symbol":"WRONG","quoteType":"ETF","isin":"IE00B4L5Y983"}]):
            rows,notes,isin=discover("IE00B6R52259")
        self.assertEqual([r["ticker"] for r in rows],["SSAC.L"])
        self.assertFalse(rows[0]["confirmed"])
        with self.assertRaises(ValueError): registry_record(rows[0])
        self.assertIn("utente",registry_record(rows[0],True)["identity_status"])

    def test_manual_identity_conflict(self):
        with self.assertRaises(ValueError): manual_listing("IE00BKM4GZ66","SWDA.MI")
        item=manual_listing("IE00B6R52259","SSAC.MI")
        self.assertFalse(item["confirmed"])
        self.assertEqual(registry_record(item,True)["isin"],"IE00B6R52259")

    def test_name_query_no_fabricated_isin(self):
        with patch("etf_catalog._yahoo_quotes",return_value=[{"symbol":"NEW.MI","quoteType":"ETF","longname":"Other"}]):
            found,notes,isin=discover("Other ETF")
        self.assertEqual(found[0]["isin"],"")
        self.assertFalse(found[0]["confirmed"])
        self.assertEqual(isin,"")

if __name__=="__main__": unittest.main()
