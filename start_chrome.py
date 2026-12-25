"""Start DataLens if needed and open Google Chrome explicitly, never default browser."""
from pathlib import Path
import json, os, shutil, subprocess, sys, time, urllib.error, urllib.request
from app import load_env
ROOT=Path(__file__).resolve().parent

def chrome_path():
    candidates=[Path(os.environ[var])/"Google"/"Chrome"/"Application"/"chrome.exe"
                for var in ("ProgramFiles","ProgramFiles(x86)","LOCALAPPDATA") if os.getenv(var)]
    found=shutil.which("chrome")
    if found:candidates.append(Path(found))
    return next((p for p in candidates if p.is_file()),None)

def health(url):
    try:
        with urllib.request.urlopen(url+"/health",timeout=1.5) as r:
            return json.load(r)
    except Exception:
        return None

def main():
    load_env()
    url="http://127.0.0.1:"+os.getenv("PORT","8000")
    chrome=chrome_path()
    if not chrome:
        print("Google Chrome was not found. Install Chrome from its official site or open this URL manually:",url)
        return 1
    status=health(url)
    if status and (status.get("app")!="DataLens" or status.get("version")!="4.0"):
        print("Older or different server detected; trying a separate v4 port 8001. No existing process will be changed.")
        url="http://127.0.0.1:8001"
        status=health(url)
    if status:
        if status.get("app")!="DataLens" or status.get("version")!="4.0":
            print("Port 8001 is also occupied by a different server. Close your old DataLens terminal and try again.")
            return 1
        subprocess.Popen([str(chrome),"--new-window",url])
        print("Opened DataLens v4 in Google Chrome:",url)
        return 0
    # No verified DataLens server; start our own project in this console.
    port=url.rsplit(":",1)[1]
    child=subprocess.Popen([sys.executable,"-u",str(ROOT/"app.py")],cwd=str(ROOT),env={**os.environ,"PORT":port})
    try:
        for _ in range(50):
            if child.poll() is not None:
                print("The local server could not start. Check the message above.");return 1
            info=health(url)
            if info and info.get("version")=="4.0":
                subprocess.Popen([str(chrome),"--new-window",url])
                print("DataLens is ready in Chrome. Keep this window open. Press Ctrl+C to stop.")
                return child.wait()
            time.sleep(.2)
        print("Server did not respond; check terminal output.")
        return 1
    except KeyboardInterrupt:
        print("Stopping DataLens server.")
        return 0
    finally:
        if child.poll() is None:
            child.terminate()
            try:child.wait(timeout=5)
            except subprocess.TimeoutExpired:child.kill()
if __name__=="__main__": sys.exit(main())

