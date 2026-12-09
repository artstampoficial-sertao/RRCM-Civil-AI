"""Local HTTP transport for ReadBridge; no CAD plugin included."""
import json
import urllib.request
import unittest
from unittest.mock import patch, MagicMock

PORTS = {2026: 18726, 2027: 18727}
OPERATIONS = {"document_info", "list_surfaces", "list_parcels", "list_points"}

def transport(request):
    version = request.get("version")
    if version not in PORTS or request.get("operation") not in OPERATIONS:
        raise ValueError("Unsupported request")
    if set(request) != {"version", "operation"}:
        raise ValueError("Unexpected fields")
    url = f"http://127.0.0.1:{PORTS[version]}/read"
    req = urllib.request.Request(url, data=json.dumps(request).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    # Ignore system proxy settings for local CAD traffic.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=5) as response:
        raw = response.read(1048577)
    if len(raw) > 1048576:
        raise ValueError("Response too large")
    return json.loads(raw)

class Tests(unittest.TestCase):
    @patch("urllib.request.build_opener")
    def test_ports(self, build):
        opener = build.return_value
        response = opener.open.return_value.__enter__.return_value
        response.read.return_value = b'{"ok":true}'
        for version, port in PORTS.items():
            self.assertEqual(transport({"version":version,"operation":"list_points"}), {"ok":True})
            self.assertEqual(opener.open.call_args.args[0].full_url, f"http://127.0.0.1:{port}/read")
    @patch("urllib.request.build_opener")
    def test_reject(self, build):
        for req in ({"version":2025,"operation":"list_points"}, {"version":2026,"operation":"create_point"}):
            with self.assertRaises(ValueError):
                transport(req)
        build.assert_not_called()

if __name__ == "__main__":
    unittest.main()
