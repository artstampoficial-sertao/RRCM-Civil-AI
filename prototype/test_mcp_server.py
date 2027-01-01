"""Tests for the read-only MCP dispatch layer; no MCP client or CAD host needed."""
import unittest

from mcp_server import configured_version, dispatch_read


class MCPReadDispatchTests(unittest.TestCase):
    def test_versions_are_explicit_and_separate(self):
        for version in (2026, 2027):
            with self.subTest(version=version):
                seen = []
                result = dispatch_read(
                    version, "list_points",
                    lambda request: seen.append(request) or {
                        "version": version, "ok": True, "data": [{"number": 1}]
                    },
                )
                self.assertEqual(result, [{"number": 1}])
                self.assertEqual(seen, [{"version": version, "operation": "list_points"}])

    def test_invalid_version_is_rejected_before_reader(self):
        called = []
        with self.assertRaises(ValueError):
            dispatch_read(2025, "list_points", lambda request: called.append(request))
        self.assertEqual(called, [])

    def test_write_operation_is_rejected_before_reader(self):
        called = []
        with self.assertRaises(ValueError):
            dispatch_read(2026, "create_point", lambda request: called.append(request))
        self.assertEqual(called, [])

    def test_wrong_host_version_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "version mismatch"):
            dispatch_read(2026, "list_points", lambda request: {
                "version": 2027, "ok": True, "data": []
            })

    def test_failed_or_incomplete_envelope_is_rejected(self):
        for envelope in (
            {"version": 2026, "ok": False},
            {"version": 2026, "ok": True},
            [],
        ):
            with self.subTest(envelope=envelope), self.assertRaises(RuntimeError):
                dispatch_read(2026, "document_info", lambda request: envelope)

    def test_configured_version_requires_explicit_value(self):
        self.assertEqual(configured_version("2026"), 2026)
        self.assertEqual(configured_version("2027"), 2027)
        with self.assertRaises(RuntimeError):
            configured_version("2025")

    def test_list_operations_reject_non_list_data(self):
        for operation in ("list_points", "list_surfaces", "list_parcels"):
            with self.subTest(operation=operation), self.assertRaisesRegex(
                RuntimeError, "invalid data"
            ):
                dispatch_read(2026, operation, lambda request: {
                    "version": 2026, "ok": True, "data": {"unexpected": "object"}
                })

    def test_document_info_rejects_non_object_data(self):
        with self.assertRaisesRegex(RuntimeError, "invalid data"):
            dispatch_read(2027, "document_info", lambda request: {
                "version": 2027, "ok": True, "data": []
            })


if __name__ == "__main__":
    unittest.main()
