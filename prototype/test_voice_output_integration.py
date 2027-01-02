"""Integration checks for Portuguese SAPI output selection in the voice loop."""
import unittest
from unittest.mock import patch

from voice import speak_answer


class VoiceOutputIntegrationTests(unittest.TestCase):
    @patch("voice_output_windows.speak_text")
    def test_voice_loop_uses_portuguese_selector(self, speak_text):
        speak_text.return_value = {"ok": True, "spoken": True, "voice": "pt-BR"}
        result = speak_answer("Consulta concluída")
        speak_text.assert_called_once_with("Consulta concluída")
        self.assertTrue(result["spoken"])

    @patch("voice_output_windows.speak_text")
    def test_missing_portuguese_voice_is_reported_without_fallback(self, speak_text):
        speak_text.return_value = {
            "ok": False,
            "spoken": False,
            "reason": "Nenhuma voz portuguesa instalada no Windows",
        }
        result = speak_answer("Consulta concluída")
        speak_text.assert_called_once_with("Consulta concluída")
        self.assertFalse(result["spoken"])


if __name__ == "__main__":
    unittest.main()
