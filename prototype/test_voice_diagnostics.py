"""Offline tests for local voice diagnostics."""
import json
import subprocess
import unittest
from unittest.mock import Mock

from voice_diagnostics import (check_ollama, detect_nvidia_gpu, build_report,
                               check_faster_whisper_cuda, detect_system_memory)


class VoiceDiagnosticsTests(unittest.TestCase):
    def test_detects_32_gib_system_memory(self):
        result = detect_system_memory(lambda: {
            "total_bytes": 32 * 1024 ** 3,
            "available_bytes": 20 * 1024 ** 3,
        })
        self.assertTrue(result["available"])
        self.assertEqual(result["total_gib"], 32.0)
        self.assertEqual(result["available_gib"], 20.0)

    def test_rejects_invalid_system_memory(self):
        for status in (
            {"total_bytes": True, "available_bytes": 1},
            {"total_bytes": 100, "available_bytes": 101},
            {"total_bytes": -1, "available_bytes": 0},
            {},
        ):
            with self.subTest(status=status):
                self.assertFalse(detect_system_memory(lambda value=status: value)["available"])

    def test_negative_available_memory_is_rejected(self):
        result = detect_system_memory(lambda: {
            "total_bytes": 32 * 1024 ** 3,
            "available_bytes": -1,
        })
        self.assertFalse(result["available"])

    def test_unavailable_system_memory_is_nonfatal(self):
        result = detect_system_memory(lambda: (_ for _ in ()).throw(OSError("unavailable")))
        self.assertFalse(result["available"])

    def test_detects_rtx_3060_memory_without_assuming_model_performance(self):
        run = Mock(return_value=Mock(
            stdout="NVIDIA GeForce RTX 3060, 6144, 5120\n"
        ))
        result = detect_nvidia_gpu(run)
        self.assertEqual(result["name"], "NVIDIA GeForce RTX 3060")
        self.assertEqual(result["memory_total_mb"], 6144)
        self.assertEqual(result["memory_free_mb"], 5120)
        run.assert_called_once()
        self.assertEqual(run.call_args.kwargs["timeout"], 3)

    def test_missing_nvidia_smi_is_nonfatal(self):
        result = detect_nvidia_gpu(Mock(side_effect=FileNotFoundError()))
        self.assertFalse(result["available"])

    def test_invalid_gpu_output_is_rejected(self):
        result = detect_nvidia_gpu(Mock(return_value=Mock(stdout="unknown")))
        self.assertFalse(result["available"])

    def test_non_text_nvidia_output_is_rejected_without_crashing(self):
        for output in (None, 123, b"not decoded"):
            with self.subTest(output=output):
                result = detect_nvidia_gpu(
                    Mock(return_value=Mock(stdout=output))
                )
                self.assertFalse(result["available"])

    def test_invalid_gpu_memory_ranges_are_rejected(self):
        for output in (
            "NVIDIA GeForce RTX 3060, -1, 0\n",
            "NVIDIA GeForce RTX 3060, 6144, -1\n",
            "NVIDIA GeForce RTX 3060, 6144, 6145\n",
            "NVIDIA GeForce RTX 3060, 0, 0\n",
        ):
            with self.subTest(output=output):
                result = detect_nvidia_gpu(
                    Mock(return_value=Mock(stdout=output))
                )
                self.assertFalse(result["available"])

    def test_ollama_model_present(self):
        from io import BytesIO
        payload = {"models": [{"name": "qwen2.5:3b"}, {"name": "llama3.2:3b"}]}
        opener = Mock(return_value=BytesIO(json.dumps(payload).encode()))
        result = check_ollama(opener=opener)
        self.assertTrue(result["available"])
        self.assertTrue(result["model_installed"])
        self.assertEqual(opener.call_args.kwargs["timeout"], 2)

    def test_ollama_unavailable_is_nonfatal(self):
        result = check_ollama(opener=Mock(side_effect=OSError()))
        self.assertFalse(result["available"])
        self.assertFalse(result["model_installed"])

    def test_faster_whisper_cuda_runtime_is_detected(self):
        class CTranslate2:
            @staticmethod
            def get_cuda_device_count():
                return 1
        modules = {"faster_whisper": object(), "ctranslate2": CTranslate2}
        result = check_faster_whisper_cuda(lambda name: modules[name])
        self.assertTrue(result["available"])
        self.assertEqual(result["cuda_device_count"], 1)

    def test_missing_cuda_runtime_is_reported_without_crashing(self):
        result = check_faster_whisper_cuda(
            lambda name: (_ for _ in ()).throw(ImportError(name))
        )
        self.assertFalse(result["available"])
        self.assertEqual(result["cuda_device_count"], 0)

    def test_boolean_cuda_count_is_not_accepted_as_device_count(self):
        class CTranslate2:
            @staticmethod
            def get_cuda_device_count():
                return True
        modules = {"faster_whisper": object(), "ctranslate2": CTranslate2}
        result = check_faster_whisper_cuda(lambda name: modules[name])
        self.assertFalse(result["available"])
        self.assertEqual(result["cuda_device_count"], 0)

    def test_negative_cuda_count_is_rejected(self):
        class CTranslate2:
            @staticmethod
            def get_cuda_device_count():
                return -1
        modules = {"faster_whisper": object(), "ctranslate2": CTranslate2}
        result = check_faster_whisper_cuda(lambda name: modules[name])
        self.assertFalse(result["available"])
        self.assertEqual(result["cuda_device_count"], 0)

    def test_report_includes_memory_without_claiming_benchmark(self):
        run = Mock(side_effect=FileNotFoundError())
        opener = Mock(side_effect=OSError())
        report = build_report(
            run=run,
            opener=opener,
            import_module=lambda name: (_ for _ in ()).throw(ImportError(name)),
            memory_reader=lambda: {"total_bytes": 32 * 1024 ** 3,
                                   "available_bytes": 16 * 1024 ** 3},
        )
        self.assertEqual(report["system_memory"]["total_gib"], 32.0)
        self.assertEqual(len(report["notes"]), 5)
        self.assertTrue(any("benchmark" in note for note in report["notes"]))


if __name__ == "__main__":
    unittest.main()
