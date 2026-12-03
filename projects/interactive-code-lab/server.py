import json
import os
import subprocess
import tempfile
import threading
import time
import uuid
from urllib.parse import parse_qs, urlparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SESSIONS = {}
SESSIONS_LOCK = threading.Lock()


def send_json(handler, status_code: int, payload: dict):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status_code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type")
    handler.end_headers()
    handler.wfile.write(body)


def _reader_thread(session):
    proc = session["proc"]
    try:
        while True:
            chunk = proc.stdout.read(1)
            if not chunk:
                break
            with session["lock"]:
                session["buffer"] += chunk
                session["last_data_time"] = time.time()
    except Exception as exc:
        with session["lock"]:
            session["buffer"] += f"\n[Read error: {exc}]\n"
            session["last_data_time"] = time.time()
    finally:
        proc.wait()
        with session["lock"]:
            session["done"] = True
            session["exit_code"] = proc.returncode


def _collect_output_briefly(session, max_wait: float = 1.2, settle_time: float = 0.12):
    deadline = time.time() + max_wait
    while time.time() < deadline:
        with session["lock"]:
            has_buf = len(session["buffer"]) > 0
            is_done = session["done"]
            quiet_enough = (time.time() - session["last_data_time"]) >= settle_time
        if is_done or (has_buf and quiet_enough):
            break
        time.sleep(0.03)

    with session["lock"]:
        out = session["buffer"]
        session["buffer"] = ""
        done = session["done"]
        exit_code = session["exit_code"]

    return {
        "ok": True,
        "sid": session["sid"],
        "sessionId": session["sid"],
        "output": out,
        "text": out,
        "done": done,
        "finished": done,
        "exitCode": exit_code,
    }


def start_cpp_session(code: str, track: str = "cpp"):
    tmp_dir = tempfile.mkdtemp(prefix="cpp_lab_")
    src_path = os.path.join(tmp_dir, "main.cpp")
    bin_path = os.path.join(tmp_dir, "main.out")

    with open(src_path, "w", encoding="utf-8") as f:
        f.write(code)

    try:
        compile_proc = subprocess.run(
            ["g++", "-O2", "-std=c++17", src_path, "-o", bin_path],
            capture_output=True,
            text=True,
            timeout=20,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "error": "Compilation timed out",
            "output": "Compilation timed out (exceeded 20s).\n",
            "text": "Compilation timed out (exceeded 20s).\n",
            "done": True,
            "finished": True,
        }

    if compile_proc.returncode != 0:
        err_out = compile_proc.stderr or "Compilation failed"
        return {
            "ok": False,
            "error": err_out,
            "output": err_out,
            "text": err_out,
            "done": True,
            "finished": True,
        }

    proc = subprocess.Popen(
        [bin_path],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=0,
        cwd=tmp_dir,
    )

    now = time.time()
    sid = str(uuid.uuid4())
    session = {
        "sid": sid,
        "track": track,
        "proc": proc,
        "tmp_dir": tmp_dir,
        "buffer": "",
        "done": False,
        "exit_code": None,
        "last_data_time": now,
        "lock": threading.Lock(),
    }

    with SESSIONS_LOCK:
        SESSIONS[sid] = session

    t = threading.Thread(target=_reader_thread, args=(session,), daemon=True)
    t.start()

    return _collect_output_briefly(session, max_wait=1.5, settle_time=0.12)


def read_session_output(sid: str):
    with SESSIONS_LOCK:
        session = SESSIONS.get(sid)
    if not session:
        return {
            "ok": False,
            "error": "Session not found",
            "output": "",
            "text": "",
            "done": True,
            "finished": True,
        }

    return _collect_output_briefly(session, max_wait=0.5, settle_time=0.05)


def send_session_input(sid: str, line: str):
    with SESSIONS_LOCK:
        session = SESSIONS.get(sid)
    if not session:
        return {
            "ok": False,
            "error": "Session not found",
            "output": "",
            "text": "",
            "done": True,
            "finished": True,
        }

    proc = session["proc"]
    if proc.poll() is not None:
        payload = _collect_output_briefly(session, max_wait=0.2, settle_time=0.02)
        payload["done"] = True
        payload["finished"] = True
        return payload

    try:
        proc.stdin.write(f"{line}\n")
        proc.stdin.flush()
    except Exception as exc:
        return {
            "ok": False,
            "error": str(exc),
            "output": "",
            "text": "",
            "done": True,
            "finished": True,
        }

    return _collect_output_briefly(session, max_wait=1.2, settle_time=0.1)


class LabHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/session/read":
            params = parse_qs(parsed.query)
            sid = params.get("sid", params.get("sessionId", [""]))[0]
            payload = read_session_output(sid)
            status = 200 if payload.get("ok") else 404
            send_json(self, status, payload)
            return

        if parsed.path in ("/", "/index.html"):
            index_path = os.path.join(BASE_DIR, "index.html")
            if os.path.exists(index_path):
                with open(index_path, "rb") as f:
                    content = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return

        send_json(self, 404, {"error": "Not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length) if length > 0 else b"{}"

        try:
            data = json.loads(raw_body.decode("utf-8"))
        except Exception:
            send_json(self, 400, {"error": "Invalid JSON body"})
            return

        if parsed.path == "/api/session/start":
            code = data.get("code", "")
            track = data.get("track", "cpp")
            if not code.strip():
                send_json(self, 400, {"error": "Code is required"})
                return
            try:
                result = start_cpp_session(code, track)
                send_json(self, 200 if result.get("ok") else 400, result)
            except Exception as exc:
                send_json(self, 500, {"error": str(exc)})
            return

        if parsed.path == "/api/session/input":
            sid = data.get("sid", data.get("sessionId", ""))
            line = str(data.get("line", data.get("input", "")))
            result = send_session_input(sid, line)
            send_json(self, 200 if result.get("ok") else 400, result)
            return

        send_json(self, 404, {"error": "Endpoint not found"})


def main():
    port = int(os.environ.get("PORT", "7860"))
    server = ThreadingHTTPServer(("0.0.0.0", port), LabHandler)
    print(f"Interactive Code Lab server running on port {port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
