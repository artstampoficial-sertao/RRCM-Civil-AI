"""Diagnóstico local sem modificar desenhos; python diagnostico.py."""
import argparse
import json
import urllib.request
import unittest
from unittest.mock import patch
from cad_read_contract import ReadBridge
from local_read_transport import transport

def check(version, send=transport):
    try:
        data = ReadBridge(version, send).read("document_info")
        return {"version": version, "status": "resposta_recebida", "data": data}
    except Exception as exc:
        return {"version": version, "status": "indisponivel", "erro": type(exc).__name__}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("version", type=int, choices=(2026, 2027))
    args = parser.parse_args()
    result = check(args.version)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "resposta_recebida" else 1

class DiagnosticTests(unittest.TestCase):
    def test_read_only(self):
        def send(req):
            self.assertEqual(req, {"version": 2026, "operation": "document_info"})
            return {"version": 2026, "ok": True, "data": {"name": "demo"}}
        self.assertEqual(check(2026, send)["status"], "resposta_recebida")

    def test_wrong_version(self):
        self.assertEqual(check(2027, lambda req: {"version": 2026, "ok": True})["status"], "indisponivel")

    def test_offline(self):
        def send(req):
            raise TimeoutError()
        self.assertEqual(check(2027, send)["status"], "indisponivel")

if __name__ == "__main__":
    raise SystemExit(main())
