import json, os, socket, ssl, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KEY = os.environ.get("FRONT_UUID", "")
LIST_URL = "https://www.vpngate.net/api/iphone/"

def is_private(host):
    h = host.lower()
    if h in ("localhost",) or h.endswith(".local") or h.endswith(".internal"):
        return True
    parts = h.split(".")
    if len(parts) == 4 and all(p.isdigit() for p in parts):
        a, b = int(parts[0]), int(parts[1])
        if a in (0, 10, 127) or (a == 172 and 16 <= b <= 31) or (a == 192 and b == 168) \
           or (a == 169 and b == 254) or (a == 100 and 64 <= b <= 127):
            return True
    return h == "::1" or h.startswith(("fe80:", "fc", "fd"))

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def _authed(self):
        return KEY and self.headers.get("x-front-key") == KEY
    def do_GET(self):
        if self.path == "/health":
            return self._json(200, {"ok": True})
        if self.path == "/list":
            if not self._authed():
                return self._json(403, {"ok": False, "error": "forbidden"})
            try:
                req = urllib.request.Request(LIST_URL, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", "Accept": "text/plain,*/*"})
                data = urllib.request.urlopen(req, timeout=20).read()
            except Exception as e:
                return self._json(502, {"ok": False, "error": str(e)})
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        return self._json(404, {"ok": False})
    def do_POST(self):
        if self.path != "/probe":
            return self._json(404, {"ok": False})
        if not self._authed():
            return self._json(403, {"ok": False, "error": "forbidden"})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            host, port = str(body["host"]), int(body["port"])
        except Exception:
            return self._json(400, {"ok": False, "error": "bad json"})
        if not host or not (1 <= port <= 65535) or is_private(host):
            return self._json(400, {"ok": False, "error": "bad target"})
        t0 = time.time(); stage = "connect"
        try:
            s = socket.create_connection((host, port), timeout=8)
            payload = bytearray(14); payload[0] = 0x38
            payload[1:9] = os.urandom(8)
            frame = bytes([0, 14]) + bytes(payload)
            stage = "write"; s.sendall(frame)
            stage = "read-hdr"
            hdr = b""
            while len(hdr) < 2:
                chunk = s.recv(2 - len(hdr))
                if not chunk: break
                hdr += chunk
            if len(hdr) < 2: raise IOError("no response")
            ln = (hdr[0] << 8) | hdr[1]
            if not (0 < ln <= 4096): raise IOError("bad frame")
            stage = "read-body"
            data = b""
            while len(data) < ln:
                chunk = s.recv(ln - len(data))
                if not chunk: break
                data += chunk
            s.close()
            opcode = data[0] >> 3
            return self._json(200, {"ok": opcode == 8, "ms": int((time.time()-t0)*1000), "opcode": opcode, "stage": "done"})
        except Exception as e:
            return self._json(200, {"ok": False, "ms": int((time.time()-t0)*1000), "stage": stage, "error": str(e)})

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 10087), H).serve_forever()
