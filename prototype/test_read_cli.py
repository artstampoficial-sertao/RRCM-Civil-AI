"""CLI de leitura explícita; não executa comandos gerados pela IA."""
import argparse
import json
import unittest
from unittest.mock import Mock
from cad_read_contract import ReadBridge, READ_OPERATIONS
from local_read_transport import transport

def main(argv=None, send=transport):
    parser = argparse.ArgumentParser(description="RRCM: leitura local do Civil 3D")
    parser.add_argument("version", type=int, choices=(2026, 2027))
    parser.add_argument("operation", choices=sorted(READ_OPERATIONS))
    args = parser.parse_args(argv)
    try:
        data = ReadBridge(args.version, send).read(args.operation)
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print("Leitura indisponível:", exc)
        return 1
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0

class ReadCliTests(unittest.TestCase):
    def test_versions(self):
        for version in (2026, 2027):
            send = Mock(return_value={"version": version, "ok": True, "data": []})
            self.assertEqual(main([str(version), "list_points"], send), 0)
            send.assert_called_once_with({"version": version, "operation": "list_points"})

    def test_write_blocked(self):
        send = Mock()
        with self.assertRaises(SystemExit):
            main(["2026", "create_point"], send)
        send.assert_not_called()

    def test_offline(self):
        self.assertEqual(main(["2027", "document_info"], Mock(side_effect=ConnectionError("offline"))), 1)

if __name__ == "__main__":
    raise SystemExit(main())
