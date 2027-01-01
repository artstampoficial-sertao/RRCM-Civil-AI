import unittest
from unittest.mock import Mock
from voice import route, READ_COMMANDS


class VoiceRouteTests(unittest.TestCase):
    def test_read_commands(self):
        for phrase, operation in READ_COMMANDS.items():
            with self.subTest(phrase=phrase):
                bridge = Mock()
                bridge.read.return_value = {"name": "Área fictícia"}
                fallback = Mock()
                answer = route(phrase.upper() + "?", bridge, fallback)
                bridge.read.assert_called_once_with(operation)
                fallback.assert_not_called()
                self.assertIn("Área fictícia", answer)

    def test_accented_command(self):
        bridge = Mock()
        bridge.read.return_value = []
        route("Listar superfícies.", bridge)
        bridge.read.assert_called_once_with("list_surfaces")

    def test_no_bridge(self):
        fallback = Mock()
        self.assertIn("não habilitada", route("listar lotes", fallback=fallback))
        fallback.assert_not_called()

    def test_bridge_failure(self):
        bridge = Mock()
        bridge.read.side_effect = OSError("offline")
        fallback = Mock()
        self.assertIn("Nenhuma alteração", route("listar pontos", bridge, fallback))
        fallback.assert_not_called()

    def test_write_request_not_sent_to_bridge(self):
        bridge = Mock()
        fallback = Mock(return_value="Somente leitura")
        answer = route("Excluir lote", bridge, fallback)
        self.assertIn("bloqueada", answer.lower())
        bridge.read.assert_not_called()
        fallback.assert_not_called()


if __name__ == "__main__":
    unittest.main()
