import unittest
from unittest.mock import patch, MagicMock
import io
import json
from voice import ask

class VoiceTests(unittest.TestCase):
    @patch("voice.urllib.request.build_opener")
    def test_local_request(self, build):
        response = MagicMock()
        response.read.return_value = b'{"message":{"content":"OK"}}'
        build.return_value.open.return_value.__enter__.return_value = response
        self.assertEqual(ask("teste"), "OK")
        request = build.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
        payload=json.loads(request.data)
        self.assertEqual(payload["model"],"qwen2.5:3b")
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["messages"][-1]["content"],"teste")

    @patch("voice.urllib.request.build_opener")
    def test_proxy_is_disabled_for_local_ollama(self, build):
        response = MagicMock()
        response.read.return_value = b'{"message":{"content":"Ol\u00e1"}}'
        build.return_value.open.return_value.__enter__.return_value = response
        self.assertEqual(ask("teste"), "Olá")
        self.assertEqual(build.call_args.args[0].proxies, {})
        self.assertEqual(build.return_value.open.call_args.kwargs["timeout"], 120)

    def test_empty_prompt_is_rejected_before_network(self):
        with patch("voice.urllib.request.build_opener") as build:
            with self.assertRaises(ValueError):
                ask(" ")
        build.assert_not_called()

    @patch("voice.urllib.request.build_opener")
    def test_oversized_response_is_rejected(self, build):
        response = MagicMock()
        response.read.return_value = b"x" * 1_048_577
        build.return_value.open.return_value.__enter__.return_value = response
        with self.assertRaisesRegex(ValueError, "1 MiB"):
            ask("teste")

    @patch("voice.urllib.request.build_opener")
    def test_malformed_response_is_rejected(self, build):
        response = MagicMock()
        response.read.return_value = b'{"unexpected":true}'
        build.return_value.open.return_value.__enter__.return_value = response
        with self.assertRaisesRegex(RuntimeError, "Resposta inv\u00e1lida"):
            ask("teste")

if __name__=="__main__":
    unittest.main()
