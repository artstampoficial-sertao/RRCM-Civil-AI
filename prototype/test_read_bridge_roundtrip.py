"""HTTP integration smoke test; synthetic data only, not Civil 3D."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch
from cad_read_contract import ReadBridge
import local_read_transport as http


def sample(operation):
    if operation == "document_info":
        return {"name": "synthetic.dwg"}
    return [{"name": "SYNTHETIC"}]


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append((self.path, req))
        body = json.dumps({"version": self.server.version, "ok": True,
                           "data": sample(req["operation"])}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class RoundtripTests(unittest.TestCase):
    def test_versions_and_write_block(self):
        for version in (2026, 2027):
            with self.subTest(version=version):
                with HTTPServer(("127.0.0.1", 0), Handler) as server:
                    server.version = version
                    server.requests = []
                    thread = threading.Thread(target=server.serve_forever, daemon=True)
                    thread.start()
                    try:
                        with patch.dict(http.PORTS, {version: server.server_port}):
                            bridge = ReadBridge(version, http.transport)
                            for op in ("document_info", "list_surfaces",
                                       "list_parcels", "list_points"):
                                self.assertEqual(bridge.read(op), sample(op))
                            with self.assertRaises(ValueError):
                                bridge.read("create_point")
                            self.assertEqual(len(server.requests), 4)
                            self.assertTrue(all(path == "/read" and req["version"] == version
                                                for path, req in server.requests))
                            server.version = 2027 if version == 2026 else 2026
                            with self.assertRaises(RuntimeError):
                                bridge.read("document_info")
                    finally:
                        server.shutdown()
                        thread.join()
