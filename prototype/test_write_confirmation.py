"""Regression tests for the production confirmation gate; no CAD connection."""
import unittest
try:
    from .write_gate import WriteGate
except ImportError:
    from write_gate import WriteGate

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

if __name__ == "__main__":
    unittest.main()
