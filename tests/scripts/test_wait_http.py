import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from scripts.wait_http import wait_for


class _Ok(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


def test_returns_true_once_url_answers_200():
    server = HTTPServer(("127.0.0.1", 0), _Ok)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        assert wait_for(f"http://127.0.0.1:{server.server_port}/health", timeout_s=5)
    finally:
        server.shutdown()


def test_returns_false_after_timeout_when_nothing_listens():
    assert not wait_for("http://127.0.0.1:9/health", timeout_s=0.5, interval_s=0.1)
