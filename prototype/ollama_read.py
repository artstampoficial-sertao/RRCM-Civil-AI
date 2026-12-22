"""Local Ollama classifier. Synthetic CAD only; no write capability."""
import argparse
import json
import urllib.request
import unittest
from unittest.mock import Mock
from cad_read_contract import ReadBridge, READ_OPERATIONS
from local_read_transport import transport
from voice_read_smoke import route

def classify(text):
    payload = {"model": "qwen2.5:3b", "stream": False, "format": "json",
               "options": {"temperature": 0},
               "messages": [{"role": "system", "content":
                   "Classifique pedidos de leitura em português. Retorne somente JSON com chave operation: document_info, list_surfaces, list_parcels, list_points ou reject. Rejeite qualquer pedido de alteração ou ambíguo."},
                   {"role": "user", "content": text}]}
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=60) as response:
        raw = response.read(65537)
    if len(raw) > 65536:
        raise ValueError("Resposta excessiva")
    return json.loads(json.loads(raw)["message"]["content"])

def execute(text, bridge, classifier=classify, approve=lambda op: False):
    op = route(text)
    if op is None:
        proposal = classifier(text)
        if not isinstance(proposal, dict) or set(proposal) != {"operation"}:
            raise ValueError("Proposta inválida")
        op = proposal["operation"]
        if not isinstance(op, str) or op not in READ_OPERATIONS:
            raise ValueError("Operação rejeitada")
        if not approve(op):
            raise ValueError("Leitura não confirmada")
    return bridge.read(op)

class Tests(unittest.TestCase):
    def test_exact(self):
        bridge = Mock()
        classifier = Mock()
        execute("listar pontos", bridge, classifier)
        classifier.assert_not_called()
        bridge.read.assert_called_once_with("list_points")
    def test_approval(self):
        bridge = Mock()
        with self.assertRaises(ValueError):
            execute("quantos lotes?", bridge, lambda _: {"operation":"list_parcels"})
        bridge.read.assert_not_called()
        execute("quantos lotes?", bridge, lambda _: {"operation":"list_parcels"}, lambda _: True)
        bridge.read.assert_called_once_with("list_parcels")
    def test_invalid(self):
        for proposal in ({"operation":"create_point"}, {"operation":[]}, {"operation":"list_points","args":{}}, None):
            bridge = Mock()
            with self.assertRaises(ValueError):
                execute("pedido", bridge, lambda _: proposal, lambda _: True)
            bridge.read.assert_not_called()

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--civil", type=int, choices=(2026,2027), default=2026)
    p.add_argument("--test", action="store_true")
    args = p.parse_args()
    if args.test:
        unittest.main(argv=["ollama_read"])
    else:
        bridge = ReadBridge(args.civil, transport)
        print("SIMULAÇÃO. Digite q para sair.")
        while True:
            text = input("Comando: ").strip()
            if text == "q":
                break
            try:
                data = execute(text, bridge, approve=lambda op: input(f"Confirmar leitura {op}? [s/N] ").lower() == "s")
                print(json.dumps(data, ensure_ascii=False))
            except (ValueError, RuntimeError, OSError, KeyError, TypeError) as exc:
                print("Falha:", exc)
