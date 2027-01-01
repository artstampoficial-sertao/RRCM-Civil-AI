"""Regression tests for the interactive PT-BR voice router.

These tests use an in-memory bridge stub; no microphone, Ollama or CAD host.
Run with: python -m unittest discover -v
"""
import unittest
from unittest.mock import Mock

from voice import route, whisper_settings


class VoiceRouterTests(unittest.TestCase):
    def test_accent_case_whitespace_and_terminal_punctuation(self):
        bridge = Mock()
        bridge.read.return_value = {"points": 3}
        result = route("  LISTAR   PONTOS COGO?!  ", bridge)
        self.assertIn('"points": 3', result)
        bridge.read.assert_called_once_with("list_points")

    def test_surface_alias_normalizes_whitespace(self):
        bridge = Mock()
        bridge.read.return_value = []
        route("listar   superfícies.", bridge)
        bridge.read.assert_called_once_with("list_surfaces")

    def test_non_text_input_never_reaches_fallback_or_bridge(self):
        bridge = Mock()
        fallback = Mock(side_effect=AssertionError("fallback must not run"))
        for value in (None, 7, {"command": "listar pontos"}):
            with self.subTest(value=value):
                result = route(value, bridge, fallback)
                self.assertIn("inválido", result.lower())
        bridge.read.assert_not_called()
        fallback.assert_not_called()

    def test_unknown_text_uses_supplied_fallback(self):
        fallback = Mock(return_value="Resposta local")
        self.assertEqual(route("explique datum", fallback=fallback), "Resposta local")
        fallback.assert_called_once_with("explique datum")

    def test_write_intent_is_blocked_before_read_or_fallback(self):
        bridge = Mock()
        fallback = Mock(side_effect=AssertionError("fallback must not run"))
        commands = (
            "crie um ponto",
            "apague a superfície existente",
            "alterar alinhamento",
            "listar pontos e depois excluir um",
            "por favor, insira uma parcela",
            "renomeie o lote 12",
        )
        for command in commands:
            with self.subTest(command=command):
                result = route(command, bridge, fallback)
                self.assertIn("bloqueada", result.lower())
        bridge.read.assert_not_called()
        fallback.assert_not_called()

    def test_cad_failure_returns_safe_message(self):
        bridge = Mock()
        bridge.read.side_effect = RuntimeError("offline")
        result = route("listar lotes", bridge)
        self.assertIn("Nenhuma alteração realizada", result)
        bridge.read.assert_called_once_with("list_parcels")

    def test_cpu_defaults_to_int8(self):
        self.assertEqual(whisper_settings(), ("cpu", "int8"))

    def test_cuda_defaults_to_float16_for_supported_nvidia_gpu(self):
        self.assertEqual(whisper_settings("cuda"), ("cuda", "float16"))

    def test_cpu_rejects_float16(self):
        with self.assertRaises(ValueError):
            whisper_settings("cpu", "float16")

    def test_cuda_allows_int8_float16(self):
        self.assertEqual(whisper_settings("cuda", "int8_float16"), ("cuda", "int8_float16"))


if __name__ == "__main__":
    unittest.main()
