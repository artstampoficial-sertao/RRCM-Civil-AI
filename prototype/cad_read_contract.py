"""Read-only adapter contract. No live Civil 3D connection."""
import unittest

READ_OPERATIONS = frozenset(("document_info", "list_surfaces", "list_parcels", "list_points"))

class ReadBridge:
    def __init__(self, version, transport):
        if version not in (2026, 2027):
            raise ValueError("Versão não suportada")
        self.version = version
        self.transport = transport

    def read(self, operation):
        if operation not in READ_OPERATIONS:
            raise ValueError("Operação não autorizada")
        result = self.transport({"version": self.version, "operation": operation})
        if not isinstance(result, dict) or result.get("version") != self.version:
            raise RuntimeError("Resposta de versão incompatível")
        if result.get("ok") is not True:
            raise RuntimeError("Falha na leitura")
        return result["data"]

class ContractTests(unittest.TestCase):
    def test_versions(self):
        for version in (2026, 2027):
            bridge = ReadBridge(version, lambda req: {
                "version": req["version"], "ok": True, "data": ["Terreno"]})
            self.assertEqual(bridge.read("list_surfaces"), ["Terreno"])

    def test_write_rejected(self):
        bridge = ReadBridge(2026, lambda req: self.fail("transport called"))
        with self.assertRaises(ValueError):
            bridge.read("create_point")

    def test_wrong_version(self):
        bridge = ReadBridge(2027, lambda req: {"version": 2026, "ok": True})
        with self.assertRaises(RuntimeError):
            bridge.read("document_info")

    def test_failure(self):
        bridge = ReadBridge(2026, lambda req: {"version": 2026, "ok": False})
        with self.assertRaises(RuntimeError):
            bridge.read("list_parcels")

if __name__ == "__main__":
    unittest.main()
