"""Testes adicionais sem microfone, GPU ou CAD."""
import io
import json
import unittest
from unittest.mock import patch
from voice import ask

class VoiceContractTests(unittest.TestCase):
    @patch("voice.urllib.request.urlopen")
    def test_portuguese_and_no_cad_claim(self, url):
        url.return_value.__enter__.return_value = io.BytesIO(
            json.dumps({"message": {"content": "Olá"}}).encode())
        self.assertEqual(ask("Qual a área?", model="qwen2.5:3b"), "Olá")
        request = url.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(payload["messages"][0]["role"], "system")
        self.assertIn("português brasileiro", payload["messages"][0]["content"])
        self.assertIn("não está conectado", payload["messages"][0]["content"])
        self.assertEqual(payload["messages"][-1]["content"], "Qual a área?")
        self.assertEqual(url.call_args.kwargs["timeout"], 120)

    @patch("voice.urllib.request.urlopen", side_effect=TimeoutError("offline"))
    def test_offline_propagates(self, url):
        with self.assertRaises(TimeoutError):
            ask("teste")

if __name__ == "__main__":
    unittest.main()
