"""Focused tests for the immutable, one-time approval API.

These tests exercise only the approval gate; no CAD host or drawing is touched.
Run: python -m unittest -v test_write_confirmation_gate
"""
import unittest

from write_confirmation import WriteConfirmationGate


class WriteConfirmationGateTests(unittest.TestCase):
    def test_valid_confirmation_returns_exact_snapshot(self):
        gate = WriteConfirmationGate()
        payload = {"x": 12.5, "y": 8, "description": "Marco A"}
        pending = gate.propose("create_cogo_point", payload)
        approved = gate.confirm(
            pending.challenge, "CONFIRMAR " + pending.challenge
        )
        self.assertEqual(approved.operation, "create_cogo_point")
        self.assertEqual(approved.payload_json,
                         '{"description":"Marco A","x":12.5,"y":8}')

    def test_confirmation_is_single_use(self):
        gate = WriteConfirmationGate()
        pending = gate.propose("create_cogo_point", {"x": 1})
        phrase = "CONFIRMAR " + pending.challenge
        gate.confirm(pending.challenge, phrase)
        with self.assertRaisesRegex(ValueError, "inexistente"):
            gate.confirm(pending.challenge, phrase)

    def test_wrong_phrase_consumes_challenge(self):
        gate = WriteConfirmationGate()
        pending = gate.propose("create_cogo_point", {"x": 1})
        with self.assertRaisesRegex(ValueError, "não corresponde"):
            gate.confirm(pending.challenge, "sim")
        with self.assertRaisesRegex(ValueError, "inexistente"):
            gate.confirm(pending.challenge, "CONFIRMAR " + pending.challenge)

    def test_expired_challenge_is_rejected(self):
        now = [10.0]
        gate = WriteConfirmationGate(ttl_seconds=5, clock=lambda: now[0])
        pending = gate.propose("create_cogo_point", {"x": 1})
        now[0] = 15.01
        with self.assertRaisesRegex(ValueError, "expirada"):
            gate.confirm(pending.challenge, "CONFIRMAR " + pending.challenge)

    def test_nan_and_non_json_payloads_are_rejected(self):
        gate = WriteConfirmationGate()
        for payload in ({"x": float("nan")}, {"x": object()}):
            with self.subTest(payload=type(payload["x"]).__name__):
                with self.assertRaises(ValueError):
                    gate.propose("create_cogo_point", payload)

    def test_invalid_operation_is_rejected(self):
        gate = WriteConfirmationGate()
        for operation in ("", "   ", None):
            with self.subTest(operation=operation):
                with self.assertRaises(ValueError):
                    gate.propose(operation, {})

    def test_ttl_bounds_are_enforced(self):
        for ttl in (0, 0.5, 601):
            with self.subTest(ttl=ttl):
                with self.assertRaises(ValueError):
                    WriteConfirmationGate(ttl_seconds=ttl)

    def test_cancel_removes_pending_challenge(self):
        gate = WriteConfirmationGate()
        pending = gate.propose("create_cogo_point", {"x": 1})
        self.assertTrue(gate.discard(pending.challenge))
        self.assertFalse(gate.discard(pending.challenge))
        with self.assertRaisesRegex(ValueError, "inexistente"):
            gate.confirm(pending.challenge, "CONFIRMAR " + pending.challenge)


if __name__ == "__main__":
    unittest.main()
