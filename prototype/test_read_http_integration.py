"""Offline HTTP integration; no Autodesk installation required."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

from cad_read_contract import ReadBridge
import local_read_transport as local


def sample(operation):
    if operation == "document_info":
        return {"name": "synthetic.dwg"}
    return [{"name": "Synthetic terrain"}]


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append((self.path, request))
        result = {"version": self.server.version, "ok": True,
                  "data": sample(request["operation"])}
        body = json.dumps(result).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class HTTPIntegrationTests(unittest.TestCase):
    def test_two_versions_and_write_rejection(self):
        servers = {}
        for version in (2026, 2027):
            server = HTTPServer(("127.0.0.1", 0), Handler)
            server.version = version
            server.requests = []
            servers[version] = server
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(server.server_close)
            self.addCleanup(thread.join)
            self.addCleanup(server.shutdown)
        ports = {v: s.server_port for v, s in servers.items()}
        with patch.dict(local.PORTS, ports):
            for version, server in servers.items():
                bridge = ReadBridge(version, local.transport)
                for operation in ("document_info", "list_points", "list_surfaces", "list_parcels"):
                    self.assertEqual(bridge.read(operation), sample(operation))
                    self.assertEqual(server.requests[-1], ("/read", {
                        "version": version, "operation": operation}))
                with self.assertRaises(ValueError):
                    bridge.read("create_point")
                self.assertEqual(len(server.requests), 4)
            servers[2027].version = 2026
            with self.assertRaises(RuntimeError):
                ReadBridge(2027, local.transport).read("document_info")


if __name__ == "__main__":
    unittest.main()
