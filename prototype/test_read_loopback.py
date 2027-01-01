"""Offline integration test: real HTTP sockets, synthetic CAD data only."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from cad_read_contract import ReadBridge
from local_read_transport import transport


def sample(operation):
    if operation == "document_info":
        return {"name": "synthetic.dwg"}
    return [{"name": "Terreno fictício"}]


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.requests.append(req)
        body = json.dumps({'version': self.server.version, 'ok': True,
                           'data': sample(req["operation"])}).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class LoopbackTests(unittest.TestCase):
    def test_versions_and_write_rejection(self):
        for version in (2026, 2027):
            with self.subTest(version=version), ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
                server.version = version
                server.requests = []
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    with patch.dict('local_read_transport.PORTS', {version: server.server_port}):
                        bridge = ReadBridge(version, transport)
                        for operation in ('document_info', 'list_points', 'list_surfaces', 'list_parcels'):
                            self.assertEqual(bridge.read(operation), sample(operation))
                        with self.assertRaises(ValueError):
                            bridge.read('create_point')
                        self.assertEqual(len(server.requests), 4)
                        server.version = 2027 if version == 2026 else 2026
                        with self.assertRaises(RuntimeError):
                            bridge.read('document_info')
                finally:
                    server.shutdown()
                    thread.join()


if __name__ == '__main__':
    unittest.main()
