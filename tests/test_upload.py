import unittest,io,zipfile,json,os
from unittest.mock import patch
from workbooks import register, inspect_sheet, analyse_sheet, clear_session, parse_xlsx
from engine import QueryError
from workbook_fixture import fixture

class UploadTests(unittest.TestCase):
    def setUp(self):self.u=register("sample.xlsx",fixture())
    def tearDown(self):clear_session(self.u["token"])
    def args(self,sheet="Retail Sales",**kw):return {"token":self.u["token"],"sheet":sheet,**kw}
    def test_sheet_and_header_inference(self):
        self.assertEqual([x["name"] for x in self.u["sheets"]],["Retail Sales","Inventory"])
        info=inspect_sheet(self.args())
        self.assertEqual(info["quality"]["rows"],8)
        self.assertEqual(info["headers"],["Date","Region","Revenue","Cost","Profit"])
        self.assertEqual([p["type"] for p in info["profiles"]],["date","category","number","number","number"])
        self.assertEqual(info["preview"][0]["row"],2)
    def test_dynamic_profit_and_negative_values(self):
        d=analyse_sheet(self.args(purpose="Find profit and losses"))
        self.assertEqual(d["metric_name"],"Profit")
        self.assertEqual(d["metric"],4)
        self.assertEqual(sum(x["value"] for x in d["grouped"]),2750)
        self.assertTrue(any("worksheet row 5" in i["text"] for i in d["insights"]))
        self.assertTrue(any("-950" in i["text"] for i in d["insights"]))
        self.assertNotIn("donut",d["charts"])
        other=analyse_sheet(self.args("Inventory",purpose="stock"))
        self.assertEqual(other["metric_name"],"Stock")
        self.assertEqual(sum(x["value"] for x in other["grouped"]),64)
    def test_derived_loss_and_charts(self):
        d=analyse_sheet(self.args(metric=2,subtract=3,group=1,date=0,charts=["bar","line","kpi","donut"]))
        self.assertEqual(d["metric_name"],"Revenue - Cost")
        self.assertEqual(sum(x["value"] for x in d["trend"]),2750)
        self.assertIn("bar",d["charts"]);self.assertIn("line",d["charts"]);self.assertIn("kpi",d["charts"])
        self.assertIn("donut",d["unavailable"])
    def test_revenue_pie_and_average(self):
        d=analyse_sheet(self.args(metric=2,group=1,date=0,charts=["auto"]))
        self.assertIn("donut",d["charts"])
        self.assertAlmostEqual(sum(x["value"] for x in d["donut"]),15000)
        d=analyse_sheet(self.args(metric=2,group=1,aggregation="mean"))
        self.assertNotIn("donut",d["recommendations"])
    def test_csv_and_schema_quality(self):
        u=register("example.csv",b"region,amount,amount\nA,10,12\nA,,13\nA,10,12\nB,abc,1")
        try:
            d=inspect_sheet({"token":u["token"],"sheet":"CSV"})
            self.assertEqual(d["headers"],["region","amount","amount (2)"])
            self.assertEqual(d["quality"]["duplicates"],1)
            self.assertEqual(d["quality"]["missing"],1)
        finally:clear_session(u["token"])
    def test_invalid_inputs_and_clear(self):
        for opt in ({"metric":999},{"charts":["bogus"]},{"metric":2,"subtract":2},{"aggregation":"unknown"}):
            with self.subTest(opt=opt),self.assertRaises(QueryError):analyse_sheet(self.args(**opt))
        clear_session(self.u["token"])
        with self.assertRaises(QueryError):inspect_sheet(self.args())
    def test_suspicious_workbook_path(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:z.writestr("../outside","fake")
        with self.assertRaises(QueryError):parse_xlsx(b.getvalue())
    def test_schema_only_ai_permission(self):
        with patch("urllib.request.urlopen") as wire:
            with self.assertRaises(QueryError):analyse_sheet(self.args(use_ai=True))
            wire.assert_not_called()
    def test_configured_schema_model_contract(self):
        class Reply:
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def read(self,*args):return json.dumps({"choices":[{"message":{"content":json.dumps({"metric":4,"group":1,"date":0,"subtract":3})}}]}).encode()
        sent=[]
        def fake(req,**kwargs):
            sent.append(json.loads(req.data));return Reply()
        with patch.dict(os.environ,{"LLM_BASE_URL":"https://example.invalid/v1","LLM_MODEL":"fixture-model"}),patch("urllib.request.urlopen",side_effect=fake):
            result=analyse_sheet(self.args(use_ai=True,consent_schema=True,purpose="profit"))
        self.assertEqual(result["planner"],"configured model, schema only")
        self.assertEqual(result["metric_name"],"Profit")
        self.assertIsNone(result["subtract"])
        payload=json.loads(sent[0]["messages"][1]["content"])
        self.assertEqual(set(payload),{"purpose","schema"})
        self.assertEqual(set(payload["schema"][0]),{"id","name","type"})
        self.assertNotIn("Bengaluru",json.dumps(payload))
        self.assertNotIn("1700",json.dumps(payload))
    def test_custom_filters(self):
        out=analyse_sheet(self.args(metric=4,group=1,date=0,filter_column=1,filter_value="Bengaluru",start_date="2025-02-01",end_date="2025-04-30"))
        self.assertEqual(sum(r["value"] for r in out["grouped"]),-250)
        self.assertEqual(out["kpis"][0]["value"],2)
        self.assertIn("Bengaluru",out["source"])
    def test_extension_rejected(self):
        with self.assertRaises(QueryError):register("x.xlsm",b"x")
if __name__=="__main__":unittest.main()

