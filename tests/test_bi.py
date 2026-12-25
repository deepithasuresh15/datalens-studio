import unittest
from bi import overview, records
from engine import dashboard, QueryError

class BITests(unittest.TestCase):
    def test_full_year_and_metric_reconciliation(self):
        d=overview({})
        self.assertEqual(len(d["cards"]),6)
        self.assertEqual(len(d["matrix"]),16)
        self.assertEqual(len(d["monthly"]),12)
        self.assertEqual(d["quality"]["rows"],960)
        self.assertIsNone(d["previous_range"])
        for k,i in (("revenue",0),("profit",1),("orders",2),("units",3)):
            self.assertEqual(d["totals"][k],dashboard()["cards"][i]["value"])
            for grouping in ("month","region","category"):
                group="monthly" if grouping=="month" else grouping
                self.assertEqual(sum(r[k] for r in d[group]),d["totals"][k])
        self.assertEqual(sum(x["revenue"] for x in d["matrix"]),d["totals"]["revenue"])
    def test_date_compare(self):
        d=overview({"start":"2025-10-01","end":"2025-12-31"})
        self.assertEqual(d["previous_range"],["2025-07-01","2025-09-30"])
        prev=overview({"start":"2025-07-01","end":"2025-09-30"})
        c=d["cards"][0]
        self.assertEqual(c["previous"],prev["cards"][0]["value"])
        self.assertEqual(c["change"],round((c["value"]-c["previous"])/c["previous"]*100,2))
        self.assertEqual(d["cards"][4]["change_type"],"percentage points")
    def test_custom_day_and_filter_consistency(self):
        args={"start":"2025-04-02","end":"2025-06-19","region":"Mumbai","category":"Home"}
        d=overview(args)
        rr=records({**args,"status":"completed","size":1000})["rows"]
        self.assertEqual(len(d["matrix"]),1)
        self.assertEqual(d["totals"]["revenue"],sum(r["revenue"] for r in rr))
        self.assertEqual(d["totals"]["profit"],sum(r["profit"] for r in rr))
        self.assertTrue(all(r["region"]=="Mumbai" and r["category"]=="Home" for r in rr))
    def test_value_flow_and_margin(self):
        s=overview({})["totals"]
        self.assertEqual(s["gross"]-s["discount"]-s["returns"],s["revenue"])
        self.assertEqual(s["revenue"]-s["cost"],s["profit"])
        self.assertEqual(round(100*s["profit"]/s["revenue"],2),s["margin"])
        self.assertEqual(round(s["revenue"]/s["orders"],2),s["aov"])
    def test_pagination_and_quality(self):
        d=overview({})
        self.assertEqual(sum(d["status"].values()),960)
        self.assertEqual(d["quality"]["duplicates"],0)
        self.assertEqual(d["quality"]["missing"],0)
        a=records({"page":1,"size":15});b=records({"page":2,"size":15})
        self.assertEqual(a["total"],960)
        self.assertEqual(len(a["rows"]),15)
        self.assertFalse(set(r["id"] for r in a["rows"])&set(r["id"] for r in b["rows"]))
    def test_bad_filters(self):
        for data in [{"start":"2024-01-01"},{"end":"2026-01-01"},{"start":"2025-10-01","end":"2025-01-01"},{"region":"Delhi' OR 1=1"},{"category":"invalid"}]:
            with self.subTest(data=data),self.assertRaises(QueryError):overview(data)
        for data in [{"page":0},{"size":2000},{"status":"unknown"}]:
            with self.subTest(data=data),self.assertRaises(QueryError):records(data)
if __name__=="__main__": unittest.main()

