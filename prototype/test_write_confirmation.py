"""Regression tests for both confirmation contracts; no CAD connection."""
import unittest
from concurrent.futures import ThreadPoolExecutor

try:
    from .write_gate import WriteGate
    from .write_confirmation import WriteConfirmationGate
except ImportError:
    from write_gate import WriteGate
    from write_confirmation import WriteConfirmationGate


class ConfirmationTests(unittest.TestCase):
    def test_once(self):
        gate = WriteGate(2026)
        args = ("synthetic.dwg", "create_point", {"x": 1})
        token = gate.propose(*args)
        self.assertTrue(gate.consume(token, *args))
        self.assertFalse(gate.consume(token, *args))

    def test_version_isolation(self):
        a, b = WriteGate(2026), WriteGate(2027)
        args = ("a", "create_point", {})
        self.assertFalse(b.consume(a.propose(*args), *args))

    def test_expiry(self):
        now = [0]
        gate = WriteGate(2027, lambda: now[0])
        args = ("a", "create_point", {})
        token = gate.propose(*args)
        now[0] = 60
        self.assertFalse(gate.consume(token, *args))

    def test_parameter_change(self):
        gate = WriteGate(2027)
        params = {"x": 1}
        token = gate.propose("a", "create_point", params)
        params["x"] = 2
        self.assertFalse(gate.consume(token, "a", "create_point", params))

    def test_document_change(self):
        gate = WriteGate(2026)
        token = gate.propose("a", "create_point", {})
        self.assertFalse(gate.consume(token, "b", "create_point", {}))
        self.assertFalse(gate.consume(token, "a", "create_point", {}))

    def test_operation_change(self):
        gate = WriteGate(2027)
        token = gate.propose("a", "create_point", {})
        self.assertFalse(gate.consume(token, "a", "delete_point", {}))

    def test_invalid_version(self):
        with self.assertRaises(ValueError):
            WriteGate(2025)


class ExplicitConfirmationTests(unittest.TestCase):
    def test_exact_approval_is_single_use(self):
        gate = WriteConfirmationGate()
        pending = gate.propose("create_cogo_point", {"number": 17, "e": 10.0})
        phrase = "CONFIRMAR " + pending.challenge
        self.assertEqual(gate.confirm(pending.challenge, phrase).digest, pending.digest)
        with self.assertRaises(ValueError):
            gate.confirm(pending.challenge, phrase)

    def test_concurrent_confirmation_consumes_challenge_exactly_once(self):
        gate = WriteConfirmationGate()
        pending = gate.propose("create_cogo_point", {"number": 17})
        phrase = "CONFIRMAR " + pending.challenge

        def attempt(_):
            try:
                gate.confirm(pending.challenge, phrase)
                return "approved"
            except ValueError:
                return "rejected"

        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(attempt, range(32)))
        self.assertEqual(results.count("approved"), 1)
        self.assertEqual(results.count("rejected"), 31)

    def test_wrong_phrase_consumes_challenge(self):
        gate = WriteConfirmationGate()
        pending = gate.propose("create_cogo_point", {"number": 17})
        with self.assertRaises(ValueError):
            gate.confirm(pending.challenge, "sim")
        with self.assertRaises(ValueError):
            gate.confirm(pending.challenge, "CONFIRMAR " + pending.challenge)

    def test_expiry_is_enforced(self):
        now = [100.0]
        gate = WriteConfirmationGate(ttl_seconds=5, clock=lambda: now[0])
        pending = gate.propose("move_point", {"number": 3, "x": 1, "y": 2})
        now[0] = 105.1
        with self.assertRaisesRegex(ValueError, "expirada"):
            gate.confirm(pending.challenge, "CONFIRMAR " + pending.challenge)

    def test_exact_expiry_boundary_is_rejected(self):
        now = [10.0]
        gate = WriteConfirmationGate(ttl_seconds=3, clock=lambda: now[0])
        pending = gate.propose("update_surface", {"name": "EG"})
        now[0] = 13.0
        with self.assertRaisesRegex(ValueError, "expirada"):
            gate.confirm(pending.challenge, "CONFIRMAR " + pending.challenge)

    def test_proposal_is_immutable_after_creation(self):
        gate = WriteConfirmationGate()
        payload = {"point": {"number": 8, "northing": 20.0}}
        pending = gate.propose("update_point", payload)
        payload["point"]["northing"] = 999.0
        confirmed = gate.confirm(pending.challenge, "CONFIRMAR " + pending.challenge)
        self.assertIn('"northing":20.0', confirmed.payload_json)

    def test_discard_revokes_pending_approval(self):
        gate = WriteConfirmationGate()
        pending = gate.propose("delete_point", {"number": 9})
        self.assertTrue(gate.discard(pending.challenge))
        self.assertFalse(gate.discard(pending.challenge))
        with self.assertRaises(ValueError):
            gate.confirm(pending.challenge, "CONFIRMAR " + pending.challenge)

    def test_non_finite_json_is_rejected(self):
        gate = WriteConfirmationGate()
        with self.assertRaisesRegex(ValueError, "JSON válido"):
            gate.propose("create_point", {"elevation": float("nan")})

    def test_ttl_and_operation_are_validated(self):
        for ttl in (0, 0.5, 601):
            with self.subTest(ttl=ttl), self.assertRaises(ValueError):
                WriteConfirmationGate(ttl_seconds=ttl)
        with self.assertRaises(ValueError):
            WriteConfirmationGate().propose("  ", {"x": 1})

    def test_non_string_or_non_ascii_challenge_is_rejected(self):
        gate = WriteConfirmationGate()
        for challenge in (None, [], {}, "não-ascii-ç"):
            with self.subTest(challenge=challenge), self.assertRaises(ValueError):
                gate.confirm(challenge, "CONFIRMAR")

    def test_non_ascii_phrase_is_rejected_without_type_error(self):
        gate = WriteConfirmationGate()
        pending = gate.propose("create_point", {"x": 1})
        with self.assertRaisesRegex(ValueError, "não corresponde"):
            gate.confirm(pending.challenge, "CONFIRMAR ç")

    def test_pending_approvals_are_bounded_and_expired_entries_pruned(self):
        now = [0.0]
        gate = WriteConfirmationGate(ttl_seconds=1, clock=lambda: now[0])
        for index in range(gate.MAX_PENDING):
            gate.propose("create_point", {"index": index})
        with self.assertRaisesRegex(RuntimeError, "Limite"):
            gate.propose("create_point", {"overflow": True})
        now[0] = 1.0
        fresh = gate.propose("create_point", {"fresh": True})
        self.assertEqual(len(gate._pending), 1)
        self.assertIn(fresh.challenge, gate._pending)


if __name__ == "__main__":
    unittest.main()
