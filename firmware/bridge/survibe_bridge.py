#!/usr/bin/env python3
"""SurVibe bridge: runs on your computer and connects your agents to the handheld.

    python survibe_bridge.py            starts it and prints the address and token to put in the firmware
    python survibe_bridge.py --demo     adds a few pretend agents so you can try the screen

Only needs Python 3.8+. Everything stays on your home network. Every request must carry the token,
because whoever can reach this can approve commands. Don't open this port to the internet.
"""
import argparse, json, secrets, socket, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TOKEN_FILE = Path.home() / ".survibe_token"
STATES = {"idle", "working", "waiting", "done", "error"}
lock = threading.Condition()
agents = {}      # id -> {id, name, task, state, ask, ask_id, seen}
answers = {}     # ask_id -> "allow" / "deny"


def token():
    if not TOKEN_FILE.exists():
        TOKEN_FILE.write_text(secrets.token_urlsafe(18))
        TOKEN_FILE.chmod(0o600)
    return TOKEN_FILE.read_text().strip()


def clip(v, n):
    v = " ".join(str(v or "").split())
    return v if len(v.encode()) < n else v.encode()[: n - 4].decode(errors="ignore") + "..."


def update(e):
    """an agent says what it is doing"""
    aid = clip(e.get("id"), 39)
    if not aid or e.get("state") not in STATES:
        return False
    with lock:
        a = agents.setdefault(aid, {"id": aid, "name": aid, "task": "", "ask": "", "ask_id": ""})
        if e.get("name"): a["name"] = clip(e["name"], 31)
        if e.get("task"): a["task"] = clip(e["task"], 127)
        a["state"] = e["state"]
        a["ask"] = clip(e.get("ask"), 199) if e["state"] == "waiting" else ""
        a["ask_id"] = str(e.get("ask_id") or "") if e["state"] == "waiting" else ""
        a["seen"] = time.time()
        lock.notify_all()
    return True


def action(aid, ask_id, what):
    """a button was pressed on the handheld"""
    with lock:
        a = agents.get(aid)
        if not a or a["state"] != "waiting" or a["ask_id"] != ask_id or what not in ("allow", "deny"):
            return False
        answers[a["ask_id"]] = what
        a.update(state="working" if what == "allow" else "idle", ask="", ask_id="")
        lock.notify_all()
    return True


def wait_answer(ask_id, seconds):
    end = time.time() + seconds
    with lock:
        while ask_id not in answers:
            left = end - time.time()
            if left <= 0:
                return ""
            lock.wait(left)
        return answers.pop(ask_id)


def snapshot():
    with lock:
        for k in [k for k, a in agents.items() if time.time() - a["seen"] > 6 * 3600]:
            del agents[k]
        rows = sorted(agents.values(), key=lambda a: -a["seen"])[:12]
        return {"clock": time.strftime("%H:%M"),
                "agents": [{k: a[k] for k in ("id", "name", "task", "state", "ask", "ask_id")} for a in rows]}


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        if secrets.compare_digest(self.headers.get("X-SurVibe-Token", ""), self.server.token):
            return True
        self.reply(401, {"error": "wrong token"})
        return False

    def do_GET(self):
        if self.allowed():
            self.reply(200, snapshot()) if self.path == "/agents" else self.reply(404, {"error": "not found"})

    def do_POST(self):
        if not self.allowed():
            return
        n = int(self.headers.get("Content-Length") or 0)
        try:
            e = json.loads(self.rfile.read(n)) if 0 < n <= 65536 else None
        except ValueError:
            e = None
        if not isinstance(e, dict):
            return self.reply(400, {"error": "bad request"})
        if self.path == "/event":
            ok = update(e)
        elif self.path == "/action":
            ok = action(str(e.get("id")), str(e.get("ask_id")), e.get("action"))
        elif self.path == "/wait":
            return self.reply(200, {"answer": wait_answer(str(e.get("ask_id")), min(float(e.get("seconds", 30)), 55))})
        else:
            return self.reply(404, {"error": "not found"})
        self.reply(200 if ok else 409, {"ok": ok})

    def log_message(self, *a):
        pass


def my_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))      # sends nothing, only finds which network card is used
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8787)
    p.add_argument("--demo", action="store_true")
    o = p.parse_args()
    if o.demo:
        update({"id": "demo1", "name": "Website", "task": "Fixing the login page", "state": "working"})
        update({"id": "demo2", "name": "Game mod", "task": "All tests passed", "state": "done"})
        update({"id": "demo3", "name": "Homework helper", "task": "Making flash cards", "state": "waiting",
                "ask": "git push origin main", "ask_id": "demo"})
    srv = ThreadingHTTPServer(("0.0.0.0", o.port), Handler)
    srv.token = token()
    print(f"Bridge address: http://{my_ip()}:{o.port}\nBridge token:   {srv.token}", flush=True)
    srv.serve_forever()
