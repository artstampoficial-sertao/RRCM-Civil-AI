"""Contrato experimental de confirmação; não conecta ao CAD."""
import json
import secrets
import time

class WriteGate:
    def __init__(self, version, clock=time.monotonic):
        if version not in (2026, 2027):
            raise ValueError("Versão não suportada")
        self.version = version
        self.clock = clock
        self.pending = {}

    def propose(self, document, operation, arguments):
        if not document or not operation:
            raise ValueError("Documento e operação obrigatórios")
        now = self.clock()
        self.pending = {key: item for key, item in self.pending.items()
                        if item[0] > now}
        payload = json.dumps([self.version, document, operation, arguments],
                             sort_keys=True, allow_nan=False)
        token = secrets.token_urlsafe(24)
        self.pending[token] = (now + 60, payload)
        return token

    def consume(self, token, document, operation, arguments):
        item = self.pending.pop(token, None)
        if item is None or self.clock() >= item[0]:
            return False
        return item[1] == json.dumps(
            [self.version, document, operation, arguments],
            sort_keys=True, allow_nan=False)

if __name__ == "__main__":
    import unittest

    class GateTests(unittest.TestCase):
        def test_single_use(self):
            gate = WriteGate(2026)
            token = gate.propose("demo", "create_point", {"x": 1})
            self.assertTrue(gate.consume(token, "demo", "create_point", {"x": 1}))
            self.assertFalse(gate.consume(token, "demo", "create_point", {"x": 1}))

        def test_changed_arguments(self):
            gate = WriteGate(2027)
            token = gate.propose("demo", "create_point", {"x": 1})
            self.assertFalse(gate.consume(token, "demo", "create_point", {"x": 2}))

        def test_expired(self):
            now = [0]
            gate = WriteGate(2027, lambda: now[0])
            token = gate.propose("demo", "create_point", {})
            now[0] = 60
            self.assertFalse(gate.consume(token, "demo", "create_point", {}))

        def test_separate_versions(self):
            a, b = WriteGate(2026), WriteGate(2027)
            token = a.propose("demo", "create_point", {})
            self.assertFalse(b.consume(token, "demo", "create_point", {}))

        def test_expired_entries_pruned(self):
            now = [0]
            gate = WriteGate(2026, lambda: now[0])
            old = gate.propose('demo', 'create_point', {})
            now[0] = 60
            new = gate.propose('demo', 'create_point', {})
            self.assertNotIn(old, gate.pending)
            self.assertTrue(gate.consume(new, 'demo', 'create_point', {}))

    unittest.main()
