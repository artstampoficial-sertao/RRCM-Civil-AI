"""Testes offline do diagnóstico local; sem Ollama, GPU ou Windows reais."""
import unittest
from unittest.mock import MagicMock, patch

import runtime_diagnostics as rd


class RuntimeDiagnosticsTests(unittest.TestCase):
    def test_python_minimum_is_reported(self):
        with patch.object(rd.sys, "version_info", (3, 11, 0)):
            self.assertTrue(rd.check_python()["ok"])
        with patch.object(rd.sys, "version_info", (3, 10, 9)):
            self.assertFalse(rd.check_python()["ok"])

    def test_ollama_is_pinned_to_loopback_and_proxy_is_disabled(self):
        response = MagicMock()
        response.read.return_value = b'{"models":[{"name":"qwen2.5:3b"}]}'
        opener = MagicMock()
        opener.open.return_value = response
        with patch.object(rd.urllib.request, "build_opener", return_value=opener) as build:
            result = rd.check_ollama()
        self.assertTrue(result["model_available"])
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/tags")
        self.assertEqual(build.call_args.args[0].proxies, {})

    def test_ollama_unavailable_is_nonfatal(self):
        with patch.object(rd.urllib.request, "build_opener", side_effect=OSError):
            result = rd.check_ollama()
        self.assertFalse(result["reachable"])
        self.assertFalse(result["model_available"])

    def test_empty_model_is_rejected(self):
        with self.assertRaises(ValueError):
            rd.check_ollama(" ")

    def test_nvidia_missing_is_nonfatal(self):
        with patch.object(rd.subprocess, "run", side_effect=FileNotFoundError):
            self.assertFalse(rd.check_nvidia_smi()["available"])

    def test_diagnostic_never_enables_cad(self):
        with patch.object(rd, "check_ollama", return_value={"reachable": False}), \
             patch.object(rd, "check_nvidia_smi", return_value={"available": False}):
            result = rd.diagnose()
        self.assertFalse(result["cad"]["enabled"])


if __name__ == "__main__":
    unittest.main()
