"""Local HTTP transport for the read-only Civil 3D bridge.

Only loopback endpoints and a fixed operation allowlist are accepted.
The transport validates the response envelope before returning data.
"""
import json
import urllib.request
import unittest
from unittest.mock import patch


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    """A local CAD endpoint must never redirect bridge traffic elsewhere."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

PORTS = {2026: 18726, 2027: 18727}
OPERATIONS = {"document_info", "list_surfaces", "list_parcels", "list_points"}
MAX_RESPONSE_BYTES = 1_048_576
REQUEST_TIMEOUT_SECONDS = 5


def transport(request):
    if not isinstance(request, dict):
        raise ValueError("Request must be an object")
    version = request.get("version")
    operation = request.get("operation")
    if version not in PORTS or operation not in OPERATIONS:
        raise ValueError("Unsupported request")
    if set(request) != {"version", "operation"}:
        raise ValueError("Unexpected fields")

    url = f"http://127.0.0.1:{PORTS[version]}/read"
    req = urllib.request.Request(
        url,
        data=json.dumps(request).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    # Ignore system proxy settings for local CAD traffic.
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), _RejectRedirects()
    )
    with opener.open(req, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        raw = response.read(MAX_RESPONSE_BYTES + 1)

    if len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError("Response too large")
    try:
        envelope = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid JSON response from CAD bridge") from exc
    if not isinstance(envelope, dict):
        raise ValueError("Invalid response envelope from CAD bridge")
    if envelope.get("version") != version:
        raise RuntimeError("CAD bridge version mismatch")
    if envelope.get("ok") is not True or "data" not in envelope:
        raise RuntimeError("CAD bridge read failed")
    return envelope


class Tests(unittest.TestCase):
    def _mock_response(self, body):
        patcher = patch("urllib.request.build_opener")
        build = patcher.start()
        self.addCleanup(patcher.stop)
        response = build.return_value.open.return_value.__enter__.return_value
        response.read.return_value = body
        return build, response

    def test_ports_and_valid_envelope(self):
        for version, port in PORTS.items():
            with self.subTest(version=version):
                build, _ = self._mock_response(
                    json.dumps({"version": version, "ok": True, "data": []}).encode()
                )
                self.assertEqual(
                    transport({"version": version, "operation": "list_points"}),
                    {"version": version, "ok": True, "data": []},
                )
                args, kwargs = build.return_value.open.call_args
                self.assertEqual(args[0].full_url, f"http://127.0.0.1:{port}/read")
                self.assertEqual(kwargs["timeout"], REQUEST_TIMEOUT_SECONDS)

    @patch("urllib.request.build_opener")
    def test_reject_request_without_network(self, build):
        requests = (
            {"version": 2025, "operation": "list_points"},
            {"version": 2026, "operation": "create_point"},
            {"version": 2026, "operation": "list_points", "payload": {}},
            [],
        )
        for request in requests:
            with self.subTest(request=request), self.assertRaises(ValueError):
                transport(request)
        build.assert_not_called()

    def test_response_size_is_bounded(self):
        self._mock_response(b"x" * (MAX_RESPONSE_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "too large"):
            transport({"version": 2026, "operation": "list_points"})

    def test_invalid_json_is_rejected(self):
        self._mock_response(b"{not-json")
        with self.assertRaisesRegex(ValueError, "Invalid JSON"):
            transport({"version": 2026, "operation": "list_points"})

    def test_non_object_response_is_rejected(self):
        self._mock_response(b"[]")
        with self.assertRaisesRegex(ValueError, "envelope"):
            transport({"version": 2026, "operation": "list_points"})

    def test_wrong_version_response_is_rejected(self):
        self._mock_response(b'{"version":2027,"ok":true,"data":[]}')
        with self.assertRaisesRegex(RuntimeError, "version mismatch"):
            transport({"version": 2026, "operation": "list_points"})

    def test_failed_or_incomplete_response_is_rejected(self):
        for body in (b'{"version":2026,"ok":false}', b'{"version":2026,"ok":true}'):
            with self.subTest(body=body):
                self._mock_response(body)
                with self.assertRaisesRegex(RuntimeError, "read failed"):
                    transport({"version": 2026, "operation": "list_points"})


if __name__ == "__main__":
    unittest.main()
