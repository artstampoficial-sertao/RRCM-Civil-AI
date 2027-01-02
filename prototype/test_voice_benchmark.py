"""Offline tests for the reproducible voice benchmark."""
import json
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock, patch

from voice_benchmark import benchmark_ollama, transcribe_file


class VoiceBenchmarkTests(unittest.TestCase):
    def test_transcribes_supplied_file_in_portuguese(self):
        with tempfile.NamedTemporaryFile(suffix=".wav") as audio:
            fake = ModuleType("faster_whisper")
            model = Mock()
            model.transcribe.return_value = (
                iter([SimpleNamespace(text="  conferir pontos "), SimpleNamespace(text="do levantamento")]),
                SimpleNamespace(language="pt"),
            )
            fake.WhisperModel = Mock(return_value=model)
            with patch.dict("sys.modules", {"faster_whisper": fake}):
                result = transcribe_file(audio.name, "small", "cpu")
            self.assertTrue(result["ok"])
            self.assertEqual(result["language"], "pt")
            self.assertEqual(result["text"], "conferir pontos do levantamento")
            fake.WhisperModel.assert_called_once_with(
                "small", device="cpu", compute_type="int8"
            )
            model.transcribe.assert_called_once_with(
                audio.name, language="pt", vad_filter=True
            )

    def test_missing_audio_file_fails_before_loading_model(self):
        with self.assertRaises(FileNotFoundError):
            transcribe_file("arquivo-que-nao-existe-rrcm.wav")

    def test_invalid_device_is_rejected(self):
        with tempfile.NamedTemporaryFile(suffix=".wav") as audio:
            with self.assertRaises(ValueError):
                transcribe_file(audio.name, device="metal")

    def test_ollama_local_chat_returns_response_and_uses_timeout(self):
        body = {"message": {"content": "Encontrei 12 pontos."}}
        opener = Mock(return_value=BytesIO(json.dumps(body).encode()))
        result = benchmark_ollama("Liste os pontos", opener=opener)
        self.assertTrue(result["ok"])
        self.assertEqual(result["response"], "Encontrei 12 pontos.")
        self.assertEqual(opener.call_args.kwargs["timeout"], 90)
        request = opener.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
        self.assertEqual(json.loads(request.data)["stream"], False)

    def test_ollama_failure_is_reported_without_crashing(self):
        result = benchmark_ollama("teste", opener=Mock(side_effect=OSError()))
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "OSError")

    def test_empty_prompt_is_rejected(self):
        with self.assertRaises(ValueError):
            benchmark_ollama("  ")


if __name__ == "__main__":
    unittest.main()
