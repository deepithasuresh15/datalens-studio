"""Evaluation of retrieval ranking, safety, and the HTTP provider contract.
The fake vectors here are fixtures, not output from a real embedding model.
"""
import json, os, unittest
from unittest.mock import patch
from embeddings import cosine, dense_retrieve, embed, EmbeddingError
from engine import METRICS, analyse, QueryError

class FakeResponse:
    def __init__(self, data): self.data=data
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def read(self, *args): return json.dumps(self.data).encode()

class DenseTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{"LLM_BASE_URL":"https://example.invalid/v1",
            "LLM_MODEL":"fixture-chat","EMBEDDING_BASE_URL":"https://example.invalid/v1",
            "EMBEDDING_MODEL":"fixture-embeddings"})
        self.env.start()
        self.addCleanup(self.env.stop)
    def test_cosine(self):
        self.assertAlmostEqual(cosine([1,0],[1,0]),1)
        self.assertEqual(cosine([1,0],[0,1]),0)
    def test_rank(self):
        with patch("embeddings.embed",return_value=[[1,0],[1,0],[0,1],[.1,.9],[0,1]]):
            docs=dense_retrieve("income from sales",METRICS)
        self.assertEqual(docs[0]["metric"],"net_revenue")
    def test_missing_model(self):
        with patch.dict(os.environ,{"EMBEDDING_MODEL":""}):
            with self.assertRaises(EmbeddingError):
                embed(["query"])
    def test_reject_bad_vectors(self):
        bad=[{"data":[]},{"data":[{"index":0,"embedding":[0,0]}]},
             {"data":[{"index":0,"embedding":[1,float("nan")]}]},
             {"data":[{"index":1,"embedding":[1]}]}]
        for item in bad:
            with self.subTest(item=item),patch("urllib.request.urlopen",return_value=FakeResponse(item)):
                with self.assertRaises(EmbeddingError): embed(["query"])
    def test_reject_remote_plain_http(self):
        with patch.dict(os.environ,{"EMBEDDING_BASE_URL":"http://example.invalid/v1"}):
            with self.assertRaises(EmbeddingError): embed(["query"])
    def test_rag_pipeline(self):
        calls=[]
        def reply(req,**kwargs):
            calls.append((req.full_url,json.loads(req.data)))
            if req.full_url.endswith("/embeddings"):
                values=[[1,0],[1,0],[0,.8],[.1,.9],[0,1]]
                # Returned array deliberately out of order; index is authoritative.
                return FakeResponse({"data":[{"index":i,"embedding":v} for i,v in reversed(list(enumerate(values)))]})
            answer={"metric":"net_revenue","dimension":"region","period":"q4","limit":2}
            return FakeResponse({"choices":[{"message":{"content":json.dumps(answer)}}]})
        with patch("urllib.request.urlopen",side_effect=reply):
            result=analyse("Top 2 regions by revenue in Q4","rag")
        self.assertEqual(len(calls),2)
        self.assertTrue(calls[0][0].endswith("/embeddings"))
        self.assertTrue(calls[1][0].endswith("/chat/completions"))
        self.assertEqual(result["retrieval_method"],"dense_cosine")
        self.assertEqual(result["citation"]["source"],"metrics.md#net-revenue")
        self.assertEqual(result["rows"],analyse("Top 2 regions by revenue in Q4")["rows"])
        self.assertNotIn("gross - discount",str(calls[1][1]))
    def test_rag_blocks_injection_before_provider_call(self):
        with patch("urllib.request.urlopen") as network:
            with self.assertRaises(QueryError):
                analyse("revenue; DROP TABLE orders","rag")
            network.assert_not_called()
    def test_unretrieved_metric_refused(self):
        docs=[{"metric":"net_revenue","title":"Net revenue","source":"metrics.md#net-revenue","definition":"Sales"}]
        with patch("engine.dense_retrieve",return_value=docs),patch("engine.llm_plan",return_value=__import__("engine").Plan("gross_profit")):
            with self.assertRaises(QueryError):
                analyse("revenue","rag")

if __name__=="__main__": unittest.main()

