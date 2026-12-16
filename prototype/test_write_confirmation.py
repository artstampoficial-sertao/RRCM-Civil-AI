"""Standalone confirmation gate; deliberately not wired to CAD or voice."""
import secrets
import time
import unittest

class ConfirmationGate:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.pending = None

    def propose(self, version, document, operation, parameters):
        import json
        if version not in (2026, 2027) or not document or not operation:
            raise ValueError("Invalid write context")
        payload = json.dumps([version, document, operation, parameters],
                             sort_keys=True, allow_nan=False)
        token = secrets.token_hex(16)
        self.pending = (token, payload, self.clock() + 60)
        return token

    def consume(self, token, version, document, operation, parameters):
        import json
        pending, self.pending = self.pending, None
        payload = json.dumps([version, document, operation, parameters],
                             sort_keys=True, allow_nan=False)
        return bool(pending and isinstance(token, str)
                    and secrets.compare_digest(token, pending[0])
                    and payload == pending[1] and self.clock() < pending[2])

class ConfirmationTests(unittest.TestCase):
    def test_once(self):
        gate = ConfirmationGate()
        args = (2026, "synthetic.dwg", "create_point", {"x": 1})
        token = gate.propose(*args)
        self.assertTrue(gate.consume(token, *args))
        self.assertFalse(gate.consume(token, *args))

    def test_context_change(self):
        gate = ConfirmationGate()
        token = gate.propose(2026, "a", "create_point", {"x": 1})
        self.assertFalse(gate.consume(token, 2027, "a", "create_point", {"x": 1}))

    def test_expiry(self):
        now = [0]
        gate = ConfirmationGate(lambda: now[0])
        args = (2027, "a", "create_point", {})
        token = gate.propose(*args)
        now[0] = 60
        self.assertFalse(gate.consume(token, *args))

    def test_parameter_change(self):
        gate = ConfirmationGate()
        params = {"x": 1}
        token = gate.propose(2027, "a", "create_point", params)
        params["x"] = 2
        self.assertFalse(gate.consume(token, 2027, "a", "create_point", params))

if __name__ == "__main__":
    unittest.main()
