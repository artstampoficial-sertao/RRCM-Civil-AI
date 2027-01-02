"""Testes offline para metadados de idioma SAPI, incluindo LCID binário."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from voice_output_windows import select_portuguese_voice, speak_text


class WindowsVoiceOutputTests(unittest.TestCase):
    def test_prefers_brazilian_portuguese_lcid_over_portugal(self):
        pt_pt = SimpleNamespace(id="pt-PT", name="Portuguese", languages=[b"\x16\x08\x00\x00"])
        pt_br = SimpleNamespace(id="voice-br", name="Microsoft Voice", languages=[b"\x16\x04\x00\x00"])
        voice, _ = select_portuguese_voice([pt_pt, pt_br])
        self.assertIs(voice, pt_br)

    def test_recognizes_portugal_lcid_as_fallback(self):
        voice = SimpleNamespace(id="voice-pt", name="Voice", languages=[b"\x16\x08\x00\x00"])
        selected, _ = select_portuguese_voice([voice])
        self.assertIs(selected, voice)

    def test_recognizes_pt_br_text_and_hex_lcid(self):
        for language in ([b"pt-BR"], ["0416"], [0x0416]):
            with self.subTest(language=language):
                voice = SimpleNamespace(id="voice", name="Voice", languages=language)
                selected, _ = select_portuguese_voice([voice])
                self.assertIs(selected, voice)

    def test_explicit_non_portuguese_lcid_overrides_generic_name(self):
        voice = SimpleNamespace(id="voice-en", name="Portuguese voice", languages=[b"\\x09\\x04\\x00\\x00"])
        self.assertEqual(select_portuguese_voice([voice]), (None, None))

    def test_recognizes_pt_br_in_voice_id(self):
        voice = SimpleNamespace(id="Microsoft-pt_BR", name="Voice", languages=[])
        self.assertIs(select_portuguese_voice([voice])[0], voice)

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
        with patch("voice_output_windows.sys.platform", "linux"):
            result = speak_text("Teste")
        self.assertFalse(result["ok"])
        self.assertFalse(result["spoken"])
        self.assertIn("somente no Windows", result["reason"])


if __name__ == "__main__":
    unittest.main()
