"""Offline regression tests; no microphone, Ollama or Autodesk required."""
import unittest
from unittest.mock import Mock
from cad_read_contract import ReadBridge
from voice import route


def sample(operation):
    if operation == "document_info":
        return {"name": "synthetic.dwg"}
    return [{"name": "Terreno fictício"}]


class VoiceReadTests(unittest.TestCase):
    def test_portuguese_commands(self):
        for version in (2026, 2027):
            for phrase, operation in (
                ("Listar superfícies!", "list_surfaces"),
                ("Listar pontos COGO", "list_points"),
                ("Listar lotes.", "list_parcels"),
                ("Informações do desenho?", "document_info"),
            ):
                with self.subTest(version=version, phrase=phrase):
                    send = Mock(return_value={"version": version, "ok": True,
                                              "data": sample(operation)})
                    fallback = Mock()
                    answer = route(phrase, ReadBridge(version, send), fallback)
                    send.assert_called_once_with({"version": version, "operation": operation})
                    fallback.assert_not_called()
                    self.assertIn("synthetic.dwg" if operation == "document_info"
                                  else "Terreno fictício", answer)

    def test_disconnected(self):
        fallback = Mock()
        self.assertIn("não habilitada", route("listar pontos", None, fallback))
        fallback.assert_not_called()

    def test_wrong_version(self):
        fallback = Mock()
        bridge = ReadBridge(2027, Mock(return_value={"version": 2026, "ok": True,
                                                      "data": {"name": "wrong.dwg"}}))
        self.assertIn("Nenhuma alteração", route("listar lotes", bridge, fallback))
        fallback.assert_not_called()

    def test_write_phrase_never_reaches_cad(self):
        send = Mock()
        fallback = Mock(return_value="Operação indisponível")
        answer = route("criar ponto", ReadBridge(2026, send), fallback)
        self.assertIn("bloqueada", answer.lower())
        send.assert_not_called()
        fallback.assert_not_called()


if __name__ == "__main__":
    unittest.main()
