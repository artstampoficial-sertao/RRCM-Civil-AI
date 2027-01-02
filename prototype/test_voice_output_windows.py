"""Testes sem áudio, Windows ou vozes SAPI reais."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from voice_output_windows import select_portuguese_voice, speak_text


class WindowsVoiceOutputTests(unittest.TestCase):
    def test_prefers_brazilian_portuguese_over_portugal(self):
        pt_pt = SimpleNamespace(id="pt-PT", name="Portuguese", languages=[])
        pt_br = SimpleNamespace(id="br", name="Microsoft Maria", languages=[b"pt-BR"])
        voice, label = select_portuguese_voice([pt_pt, pt_br])
        self.assertIs(voice, pt_br)
        self.assertEqual(label, "Microsoft Maria")

    def test_recognizes_pt_br_in_voice_id(self):
        voice = SimpleNamespace(id="Microsoft-pt_BR", name="Voice", languages=[])
        selected, _ = select_portuguese_voice([voice])
        self.assertIs(selected, voice)

    def test_does_not_guess_from_english_name_only(self):
        voice = SimpleNamespace(id="en-US", name="Daniel", languages=[])
        self.assertEqual(select_portuguese_voice([voice]), (None, None))

    def test_speaks_using_selected_voice(self):
        voice = SimpleNamespace(id="pt-BR", name="Português Brasil", languages=[])
        engine = Mock()
        engine.getProperty.return_value = [voice]
        result = speak_text("  Olá, vamos consultar os pontos. ", engine)
        self.assertTrue(result["ok"])
        engine.setProperty.assert_called_once_with("voice", "pt-BR")
        engine.say.assert_called_once_with("Olá, vamos consultar os pontos.")
        engine.runAndWait.assert_called_once_with()

    def test_missing_portuguese_voice_fails_without_speaking(self):
        engine = Mock()
        engine.getProperty.return_value = [
            SimpleNamespace(id="en-US", name="Daniel", languages=[])
        ]
        result = speak_text("Teste", engine)
        self.assertFalse(result["ok"])
        self.assertFalse(result["spoken"])
        engine.say.assert_not_called()

    def test_empty_text_is_rejected(self):
        with self.assertRaises(ValueError):
            speak_text("  ", Mock())

    def test_default_engine_is_not_initialized_outside_windows(self):
        from unittest.mock import patch
        with patch("voice_output_windows.sys.platform", "linux"):
            result = speak_text("Teste")
        self.assertFalse(result["ok"])
        self.assertFalse(result["spoken"])
        self.assertIn("somente no Windows", result["reason"])


if __name__ == "__main__":
    unittest.main()
