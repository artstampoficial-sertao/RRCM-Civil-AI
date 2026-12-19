"""Teste textual sem microfone, Whisper ou sintetizador.
Execute: python prototype/text_smoke.py --civil 2026 --mock
Sem --mock, consulta somente a ponte local da versão selecionada.
"""
import argparse
import unittest
from voice import route
from cad_read_contract import ReadBridge
from local_read_transport import transport

def fixture(request):
    return {"version": request["version"], "ok": True,
            "data": {"simulado": True, "operation": request["operation"]}}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--civil", type=int, choices=(2026, 2027), required=True)
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--command", default="Listar superfícies")
    args = parser.parse_args()
    bridge = ReadBridge(args.civil, fixture if args.mock else transport)
    print("SIMULADO" if args.mock else "PONTE LOCAL (somente leitura)")
    print(route(args.command, bridge, fallback=lambda _: "Comando não autorizado neste teste."))

class Tests(unittest.TestCase):
    def test_both_versions(self):
        for year in (2026, 2027):
            self.assertIn("list_surfaces", route("Listar superfícies", ReadBridge(year, fixture)))
    def test_no_write(self):
        def forbidden(_):
            self.fail("Transporte chamado")
        self.assertEqual(route("Criar ponto", ReadBridge(2026, forbidden),
                               fallback=lambda _: "Bloqueado"), "Bloqueado")
    def test_wrong_version(self):
        bridge = ReadBridge(2027, lambda _: {"version": 2026, "ok": True, "data": []})
        self.assertIn("Nenhuma alteração", route("Listar lotes", bridge))

if __name__ == "__main__":
    main()
