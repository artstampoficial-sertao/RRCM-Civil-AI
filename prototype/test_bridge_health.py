import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch
import bridge_health


class HealthTests(unittest.TestCase):
    def serve_payload(self, payload):
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        # unittest executa cleanups em LIFO: parar, aguardar a thread e fechar o socket.
        self.addCleanup(server.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(server.shutdown)
        return server.server_port

    def test_versions_are_isolated(self):
        self.assertEqual(bridge_health.PORTS[2026], 18726)
        self.assertEqual(bridge_health.PORTS[2027], 18727)

    def test_rejects_unknown_version(self):
        with self.assertRaises(ValueError):
            bridge_health.check(2025)

    def test_connection_failure_is_not_validated(self):
        with patch("urllib.request.build_opener", side_effect=OSError("offline")):
            result = bridge_health.check(2026)
        self.assertFalse(result["reachable"])
        self.assertFalse(result["validated_host"])

    def test_fixture_response_is_never_claimed_as_real_cad(self):
        port = self.serve_payload({
            "service": "rrcm-civil-bridge", "version": 2027, "mode": "synthetic"
        })
        with patch.dict(bridge_health.PORTS, {2027: port}):
            result = bridge_health.check(2027)
        self.assertTrue(result["reachable"])
        self.assertTrue(result["synthetic_fixture"])
        self.assertFalse(result["validated_host"])

    def test_wrong_version_response_is_not_accepted_as_fixture(self):
        port = self.serve_payload({
            "service": "rrcm-civil-bridge", "version": 2026, "mode": "synthetic"
        })
        with patch.dict(bridge_health.PORTS, {2027: port}):
            result = bridge_health.check(2027)
        self.assertTrue(result["reachable"])
        self.assertFalse(result["synthetic_fixture"])
        self.assertFalse(result["validated_host"])

    def test_malformed_json_is_not_accepted_as_fixture(self):
        port = self.serve_payload(b"not-json")
        with patch.dict(bridge_health.PORTS, {2026: port}):
            result = bridge_health.check(2026)
        self.assertTrue(result["reachable"])
        self.assertFalse(result["synthetic_fixture"])
        self.assertFalse(result["validated_host"])


if __name__ == "__main__":
    unittest.main()
