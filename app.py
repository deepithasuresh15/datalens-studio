"""Local HTTP entry point. Run python app.py then open http://127.0.0.1:8000."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json, os
from urllib.parse import unquote
from workbooks import register, inspect_sheet, analyse_sheet, clear_session, MAX_BYTES
from engine import analyse, dashboard, QueryError
from bi import overview, records
ROOT=Path(__file__).resolve().parent
def load_env():
    file=ROOT/".env"
    if file.exists():
        for line in file.read_text(encoding="utf-8-sig").splitlines():
            if line.strip() and not line.lstrip().startswith("#") and "=" in line:
                key,value=line.split("=",1); os.environ.setdefault(key.strip(),value.strip().strip('"').strip("'"))
class Handler(BaseHTTPRequestHandler):
    def send_content(self,status,data,mime):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        self.wfile.write(data)
    def send_json(self,status,data): self.send_content(status,json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8")
    def do_GET(self):
        if self.path=="/": self.send_content(200,(ROOT/"index.html").read_bytes(),"text/html; charset=utf-8")
        elif self.path=="/style.css": self.send_content(200,(ROOT/"style.css").read_bytes(),"text/css; charset=utf-8")
        elif self.path=="/dashboard.js": self.send_content(200,(ROOT/"dashboard.js").read_bytes(),"text/javascript; charset=utf-8")
        elif self.path=="/upload.js": self.send_content(200,(ROOT/"upload.js").read_bytes(),"text/javascript; charset=utf-8")
        elif self.path=="/health": self.send_json(200,{"status":"ok","app":"DataLens","version":"4.0"})
        elif self.path=="/capabilities":
            self.send_json(200,{"offline":True,"llm_configured":bool(os.getenv("LLM_BASE_URL") and os.getenv("LLM_MODEL")),"embeddings_configured":bool((os.getenv("EMBEDDING_BASE_URL") or os.getenv("LLM_BASE_URL")) and os.getenv("EMBEDDING_MODEL")),"synthetic_data":True})
        elif self.path=="/glossary": self.send_content(200,(ROOT/"metrics.md").read_bytes(),"text/plain; charset=utf-8")
        else: self.send_json(404,{"error":"Not found"})
    def do_POST(self):
        if self.path not in ("/analyse","/dashboard","/bi","/records","/upload","/upload/inspect","/upload/analyse","/upload/clear"): return self.send_json(404,{"error":"Not found"})
        try:
            length=int(self.headers.get("Content-Length","0"))
            if self.path=="/upload":
                if not 0<length<=MAX_BYTES:raise QueryError("Upload file must be between 1 byte and 8 MB.")
                self.send_json(200,register(unquote(self.headers.get("X-Filename","")),self.rfile.read(length)))
                return
            if not 0<length<=16384: raise QueryError("Request size invalid.")
            data=json.loads(self.rfile.read(length))
            if not isinstance(data,dict): raise QueryError("Invalid request.")
            if self.path=="/dashboard":
                self.send_json(200,dashboard(data.get("period","all"),data.get("region"),data.get("category")))
            elif self.path=="/bi": self.send_json(200,overview(data))
            elif self.path=="/records": self.send_json(200,records(data))
            elif self.path=="/upload/inspect": self.send_json(200,inspect_sheet(data))
            elif self.path=="/upload/analyse": self.send_json(200,analyse_sheet(data))
            elif self.path=="/upload/clear": self.send_json(200,clear_session(data.get("token")))
            else: self.send_json(200,analyse(data.get("question"),data.get("mode","offline")))
        except (QueryError,ValueError,TypeError) as e: self.send_json(400,{"error":str(e)})
        except Exception: self.send_json(500,{"error":"Unexpected server error"})
def serve():
    load_env(); port=int(os.getenv("PORT","8000"))
    print(f"DataLens: http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
if __name__=="__main__": serve()
