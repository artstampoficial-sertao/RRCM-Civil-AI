"""Read-only adapter contract. No live Civil 3D connection."""
import unittest

READ_OPERATIONS = frozenset(("document_info", "list_surfaces", "list_parcels", "list_points"))
RESULT_TYPES = {
    "document_info": dict,
    "list_surfaces": list,
    "list_parcels": list,
    "list_points": list,
}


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
        if result.get("ok") is not True or "data" not in result:
            raise RuntimeError("Falha na leitura")
        expected = RESULT_TYPES[operation]
        if not isinstance(result["data"], expected):
            raise RuntimeError(
                f"Formato de resultado inválido para {operation}: "
                f"esperado {expected.__name__}"
            )
        return result["data"]


class ContractTests(unittest.TestCase):
    def test_versions(self):
        for version in (2026, 2027):
            bridge = ReadBridge(version, lambda req: {
                "version": req["version"], "ok": True, "data": ["Terreno"]})
            self.assertEqual(bridge.read("list_surfaces"), ["Terreno"])

    def test_document_info_requires_object(self):
        bridge = ReadBridge(2026, lambda req: {
            "version": 2026, "ok": True, "data": {"name": "synthetic.dwg"}})
        self.assertEqual(bridge.read("document_info")["name"], "synthetic.dwg")

    def test_write_rejected_before_transport(self):
        bridge = ReadBridge(2026, lambda req: self.fail("transport called"))
        with self.assertRaises(ValueError):
            bridge.read("create_point")

    def test_wrong_version(self):
        bridge = ReadBridge(2027, lambda req: {"version": 2026, "ok": True, "data": {}})
        with self.assertRaisesRegex(RuntimeError, "versão"):
            bridge.read("document_info")

    def test_failure_or_missing_data(self):
        responses = (
            {"version": 2026, "ok": False},
            {"version": 2026, "ok": True},
        )
        for response in responses:
            bridge = ReadBridge(2026, lambda req, value=response: value)
            with self.subTest(response=response), self.assertRaises(RuntimeError):
                bridge.read("list_parcels")

    def test_wrong_result_shapes_are_rejected(self):
        malformed = (
            ("document_info", []),
            ("list_points", {}),
            ("list_surfaces", {}),
            ("list_parcels", {}),
        )
        for operation, data in malformed:
            bridge = ReadBridge(2026, lambda req, value=data: {
                "version": 2026, "ok": True, "data": value})
            with self.subTest(operation=operation), self.assertRaisesRegex(
                RuntimeError, "Formato de resultado inválido"
            ):
                bridge.read(operation)


if __name__ == "__main__":
    unittest.main()
