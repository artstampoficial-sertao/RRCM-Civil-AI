"""Offline registration tests; not a real MCP protocol or Civil 3D test."""
import sys
import types
import unittest
from unittest.mock import Mock, patch
from mcp_read_server import build_server


class FakeMCP:
    def __init__(self, name):
        self.name = name
        self.tools = {}

    def tool(self):
        def register(fn):
            self.tools[fn.__name__] = fn
            return fn
        return register


class MCPRegistrationTests(unittest.TestCase):
    def test_read_only_tools_and_versions(self):
        module = types.ModuleType("mcp.server.fastmcp")
        module.FastMCP = FakeMCP
        samples = {
            "document_info": {"name": "synthetic.dwg"},
            "list_points": [],
            "list_surfaces": [],
            "list_parcels": [],
        }
        with patch.dict(sys.modules, {"mcp.server.fastmcp": module}):
            for version in (2026, 2027):
                def send(request):
                    return {"version": request["version"], "ok": True,
                            "data": samples[request["operation"]]}
                send = Mock(side_effect=send)
                server = build_server(version, send)
                self.assertEqual(set(server.tools), set(samples))
                for name, fn in server.tools.items():
                    self.assertEqual(fn(), {"data": samples[name]})
                    send.assert_called_with({"version": version, "operation": name})
                send.side_effect = None
                send.return_value = {"version": 2025, "ok": True,
                                     "data": {"name": "wrong-version.dwg"}}
                with self.assertRaises(RuntimeError):
                    server.tools["document_info"]()


if __name__ == "__main__":
    unittest.main()
