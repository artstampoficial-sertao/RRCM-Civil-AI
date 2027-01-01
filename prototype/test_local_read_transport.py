"""Regression tests for the local read transport redirect policy."""
import unittest
from urllib.request import Request

from local_read_transport import _RejectRedirects


class RedirectPolicyTests(unittest.TestCase):
    def test_redirects_are_not_followed(self):
        handler = _RejectRedirects()
        request = Request("http://127.0.0.1:18726/read")
        result = handler.redirect_request(
            request, None, 302, "Found", {}, "http://example.invalid/collect"
        )
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
