"""Local Live2D demo: serve guide-service/ and forward the guide API to a local guide backend.

Dev only (binds localhost). The browser talks to one origin, so no CORS setup is needed on the backend.
  python tools/live2d/demo_proxy.py [--port 8912] [--api http://localhost:8897]
Then open http://localhost:8912/widget/live2d-demo.html
"""
import argparse
import functools
import http.server
import pathlib
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2] / "guide-service"
FORWARD = ("/api/chat", "/v1/", "/openapi.json", "/health")


class Handler(http.server.SimpleHTTPRequestHandler):
    api = "http://localhost:8897"

    def _forward(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) or None
        keep = {k: v for k, v in self.headers.items() if k.lower() in ("content-type", "accept")}
        req = urllib.request.Request(self.api + self.path, data=body, headers=keep, method=self.command)
        try:
            resp = urllib.request.urlopen(req, timeout=120)
        except urllib.error.HTTPError as e:
            resp = e
        self.send_response(resp.status)
        for k, v in resp.headers.items():
            if k.lower() not in ("transfer-encoding", "connection", "content-length", "date", "server"):
                self.send_header(k, v)
        self.send_header("Connection", "close")
        self.end_headers()
        while chunk := resp.read1(16384) if hasattr(resp, "read1") else resp.read(16384):
            self.wfile.write(chunk)
            self.wfile.flush()
        self.close_connection = True

    def _route(self, fallback):
        if self.path.startswith(FORWARD):
            return self._forward()
        return fallback()

    def do_GET(self):
        self._route(super().do_GET)

    def do_POST(self):
        self._route(lambda: self.send_error(404))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8912)
    ap.add_argument("--api", default="http://localhost:8897")
    a = ap.parse_args()
    Handler.api = a.api.rstrip("/")
    srv = http.server.ThreadingHTTPServer(("localhost", a.port), functools.partial(Handler, directory=str(ROOT)))
    print(f"http://localhost:{a.port}/widget/live2d-demo.html -> API {Handler.api}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
