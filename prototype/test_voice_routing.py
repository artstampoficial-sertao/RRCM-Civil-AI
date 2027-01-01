"""Voice command routing regression tests; no microphone, Ollama or CAD host needed."""
import unittest

from voice import normalize_command, route, whisper_settings


class FakeBridge:
    def __init__(self):
        self.calls = []

    def read(self, operation):
        self.calls.append(operation)
        return [{"synthetic": True}]


class VoiceRoutingTests(unittest.TestCase):
    def test_accents_and_spacing_are_normalized(self):
        self.assertEqual(
            normalize_command("  INFORMAÇÕES   do desenho?! "),
            "informacoes do desenho",
        )

    def test_non_string_command_is_rejected_without_fallback(self):
        calls = []
        answer = route(None, fallback=lambda prompt: calls.append(prompt) or "unsafe")
        self.assertIn("Comando inválido", answer)
        self.assertEqual(calls, [])

    def test_read_intent_calls_only_allowlisted_read(self):
        bridge = FakeBridge()
        answer = route("listar pontos COGO", bridge=bridge)
        self.assertIn('"synthetic": true', answer)
        self.assertEqual(bridge.calls, ["list_points"])

    def test_write_intents_fail_closed_before_bridge_and_fallback(self):
        blocked = (
            "crie um ponto COGO",
            "apague o ponto 17",
            "modifique a superfície EG",
            "gere um perfil longitudinal",
            "salve o desenho",
            "listar pontos e depois alterar o ponto 17",
        )
        for command in blocked:
            with self.subTest(command=command):
                bridge = FakeBridge()
                fallback_calls = []
                answer = route(
                    command,
                    bridge=bridge,
                    fallback=lambda prompt: fallback_calls.append(prompt) or "fallback",
                )
                self.assertIn("bloqueada", answer)
                self.assertEqual(bridge.calls, [])
                self.assertEqual(fallback_calls, [])

    def test_unknown_non_write_question_uses_conversation_fallback(self):
        calls = []
        answer = route(
            "Explique o que é uma superfície TIN",
            fallback=lambda prompt: calls.append(prompt) or "Explicação local",
        )
        self.assertEqual(answer, "Explicação local")
        self.assertEqual(calls, ["Explique o que é uma superfície TIN"])

    def test_read_without_bridge_does_not_fall_back_to_model(self):
        calls = []
        answer = route(
            "listar superfícies",
            fallback=lambda prompt: calls.append(prompt) or "não deveria",
        )
        self.assertIn("Conexão CAD não habilitada", answer)
        self.assertEqual(calls, [])

    def test_whisper_defaults_match_cpu_and_cuda_targets(self):
        self.assertEqual(whisper_settings("cpu"), ("cpu", "int8"))
        self.assertEqual(whisper_settings("cuda"), ("cuda", "float16"))
        self.assertEqual(whisper_settings("cuda", "int8_float16"), ("cuda", "int8_float16"))
        self.assertEqual(whisper_settings("cuda", "int8"), ("cuda", "int8"))

    def test_whisper_rejects_unsupported_device_and_precision(self):
        for device, precision in (
            ("directml", None),
            ("cpu", "float16"),
        ):
            with self.subTest(device=device, precision=precision):
                with self.assertRaises(ValueError):
                    whisper_settings(device, precision)


if __name__ == "__main__":
    unittest.main()
