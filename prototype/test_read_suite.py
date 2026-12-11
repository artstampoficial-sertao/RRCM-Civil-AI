"""Discover existing tests and verify the composed read-only bridge."""
import unittest
from unittest.mock import patch
from cad_read_contract import ReadBridge, ContractTests
from local_read_transport import transport, Tests

class IntegrationTests(unittest.TestCase):
    @patch("urllib.request.build_opener")
    def test_composed_bridge(self, build):
        response = build.return_value.open.return_value.__enter__.return_value
        for version in (2026, 2027):
            response.read.return_value = ('{"version":%d,"ok":true,"data":[1]}' % version).encode()
            self.assertEqual(ReadBridge(version, transport).read("list_points"), [1])
        with self.assertRaises(RuntimeError):
            ReadBridge(2026, transport).read("list_points")

if __name__ == "__main__":
    unittest.main()
