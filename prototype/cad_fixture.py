"""Local synthetic CAD fixture, never opens or modifies a DWG.
Run: python prototype/cad_fixture.py --civil 2026
Tests: python prototype/cad_fixture.py --test
"""
import argparse
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from cad_read_contract import ReadBridge
from local_read_transport import PORTS, transport

DATA = {
    "document_info": {"name": "SYNTHETIC.dwg", "synthetic": True},
    "list_surfaces": ["Terreno fictício"],
    "list_parcels": ["Lote fictício"],
    "list_points": [{"number": 1, "easting": 100, "northing": 200, "elevation": 10}],
}

def handler(version):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/health":
                self.send_error(404); return
            raw = json.dumps({"service": "rrcm-civil-bridge", "version": version,
                              "mode": "synthetic"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers(); self.wfile.write(raw)

        def do_POST(self):
            result = {"version": version, "ok": False}
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if self.path != "/read" or not 0 < n <= 4096:
                    raise ValueError()
                req = json.loads(self.rfile.read(n))
                if set(req) != {"version", "operation"} or req["version"] != version:
                    raise ValueError()
                result.update(ok=True, data=DATA[req["operation"]])
            except (ValueError, TypeError, KeyError):
                pass
            raw = json.dumps(result).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        def log_message(self, *args): pass
    return Handler

class Tests(unittest.TestCase):
    def test_http_roundtrip(self):
        for version in PORTS:
            with HTTPServer(("127.0.0.1", PORTS[version]), handler(version)) as server:
                worker = threading.Thread(target=server.serve_forever, daemon=True)
                worker.start()
                try:
                    bridge = ReadBridge(version, transport)
                    for op, expected in DATA.items():
                        self.assertEqual(bridge.read(op), expected)
                    with self.assertRaises(ValueError): bridge.read("create_point")
                finally:
                    server.shutdown(); worker.join()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--civil", type=int, choices=PORTS, default=2026)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test: unittest.main(argv=["cad_fixture"])
    else:
        print("SIMULAÇÃO: dados fictícios, nenhum Civil 3D conectado.")
        with HTTPServer(("127.0.0.1", PORTS[args.civil]), handler(args.civil)) as server:
            server.serve_forever()
