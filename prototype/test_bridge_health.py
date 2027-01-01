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


# Write-approval gate tests (the gate never executes CAD operations).
from write_confirmation import WriteConfirmationGate


class FakeClock:
    def __init__(self):
        self.now = 10.0
    def __call__(self):
        return self.now


class WriteConfirmationGateTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.gate = WriteConfirmationGate(ttl_seconds=30, clock=self.clock)

    def test_confirmation_is_single_use_and_returns_exact_snapshot(self):
        p = self.gate.propose("create_point", {"x": 10, "y": 20})
        approved = self.gate.confirm(p.challenge, "CONFIRMAR " + p.challenge)
        self.assertEqual(approved.operation, "create_point")
        self.assertEqual(json.loads(approved.payload_json), {"x": 10, "y": 20})
        with self.assertRaisesRegex(ValueError, "inexistente"):
            self.gate.confirm(p.challenge, "CONFIRMAR " + p.challenge)

    def test_wrong_phrase_consumes_challenge(self):
        p = self.gate.propose("move_point", {"number": 7, "x": 1})
        with self.assertRaisesRegex(ValueError, "não corresponde"):
            self.gate.confirm(p.challenge, "sim")
        with self.assertRaisesRegex(ValueError, "inexistente"):
            self.gate.confirm(p.challenge, "CONFIRMAR " + p.challenge)

    def test_expired_confirmation_is_rejected(self):
        p = self.gate.propose("delete_surface", {"name": "S-1"})
        self.clock.now += 31
        with self.assertRaisesRegex(ValueError, "expirada"):
            self.gate.confirm(p.challenge, "CONFIRMAR " + p.challenge)

    def test_invalid_payload_and_operation_are_rejected(self):
        with self.assertRaises(ValueError):
            self.gate.propose("", {})
        with self.assertRaises(ValueError):
            self.gate.propose("create_point", {"bad": object()})
        with self.assertRaises(ValueError):
            self.gate.propose("create_point", {"z": float("nan")})

    def test_ttl_is_bounded(self):
        for ttl in (0, 601):
            with self.assertRaises(ValueError):
                WriteConfirmationGate(ttl_seconds=ttl)

    def test_discard(self):
        p = self.gate.propose("create_point", {"x": 0})
        self.assertTrue(self.gate.discard(p.challenge))
        self.assertFalse(self.gate.discard(p.challenge))


if __name__ == "__main__":
    unittest.main()
