"""Regression tests for the read adapter's operation-specific result shapes."""
import unittest

from cad_read_contract import ReadBridge


class ReadBridgeShapeTests(unittest.TestCase):
    def test_valid_shapes_for_both_versions(self):
        samples = {
            "document_info": {"name": "synthetic.dwg"},
            "list_points": [{"number": 1, "e": 10.0, "n": 20.0, "z": 3.0}],
            "list_surfaces": [{"name": "EG"}],
            "list_parcels": [{"name": "P-01"}],
        }
        for version in (2026, 2027):
            for operation, data in samples.items():
                bridge = ReadBridge(version, lambda request, value=data: {
                    "version": request["version"], "ok": True, "data": value
                })
                with self.subTest(version=version, operation=operation):
                    self.assertEqual(bridge.read(operation), data)

    def test_wrong_top_level_shapes_are_rejected(self):
        malformed = (
            ("document_info", []),
            ("list_points", {}),
            ("list_surfaces", {}),
            ("list_parcels", {}),
        )
        for operation, data in malformed:
            bridge = ReadBridge(2026, lambda request, value=data: {
                "version": 2026, "ok": True, "data": value
            })
            with self.subTest(operation=operation):
                with self.assertRaisesRegex(RuntimeError, "Formato de resultado inválido"):
                    bridge.read(operation)

    def test_missing_data_is_rejected_as_contract_error(self):
        bridge = ReadBridge(2027, lambda request: {
            "version": 2027, "ok": True
        })
        with self.assertRaisesRegex(RuntimeError, "Falha na leitura"):
            bridge.read("list_points")


if __name__ == "__main__":
    unittest.main()
