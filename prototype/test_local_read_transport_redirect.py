"""Regression tests: local CAD bridge traffic must never follow redirects."""
import unittest
from email.message import Message
from urllib.request import Request

from local_read_transport import _RejectRedirects


class RedirectPolicyTests(unittest.TestCase):
    def test_external_redirects_are_refused(self):
        handler = _RejectRedirects()
        request = Request("http://127.0.0.1:18726/read")
        headers = Message()
        for status in (301, 302, 303, 307, 308):
            with self.subTest(status=status):
                redirected = handler.redirect_request(
                    request,
                    fp=None,
                    code=status,
                    msg="redirect",
                    headers=headers,
                    newurl="http://example.invalid/collect",
                )
                self.assertIsNone(redirected)


if __name__ == "__main__":
    unittest.main()
