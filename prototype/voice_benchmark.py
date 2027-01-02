"""Reproducible local voice benchmark; never records audio or downloads models.

Usage:
  python prototype/voice_benchmark.py sample.wav --ollama-model qwen2.5:3b
The audio file must be supplied by the operator. Results are local diagnostics,
not a claim of real-time performance or Civil 3D integration.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request
from pathlib import Path


OLLAMA_CHAT_URL = "http://127.0.0.1:11434/api/chat"


def transcribe_file(audio_path: str, model_size: str = "small",
                    device: str = "auto") -> dict:
    path = Path(audio_path)
    if not path.is_file():
        raise FileNotFoundError(str(path))
    from faster_whisper import WhisperModel

    if device not in {"auto", "cuda", "cpu"}:
        raise ValueError("device deve ser auto, cuda ou cpu")
    selected_device = device
    if device == "auto":
        try:
            import ctranslate2
            selected_device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
        except (ImportError, AttributeError, RuntimeError):
            selected_device = "cpu"
    compute_type = "int8_float16" if selected_device == "cuda" else "int8"
    model = WhisperModel(model_size, device=selected_device, compute_type=compute_type)
    started = time.perf_counter()
    segments, info = model.transcribe(str(path), language="pt", vad_filter=True)
    text = " ".join(segment.text.strip() for segment in segments).strip()
    elapsed = time.perf_counter() - started
    return {
        "ok": True,
        "language": "pt",
        "detected_language": getattr(info, "language", None),
        "device": selected_device,
        "compute_type": compute_type,
        "model": model_size,
        "elapsed_seconds": round(elapsed, 3),
        "text": text,
    }


def benchmark_ollama(prompt: str, model: str = "qwen2.5:3b",
                     opener=urllib.request.urlopen) -> dict:
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt não pode ficar vazio")
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
    }).encode("utf-8")
    request = urllib.request.Request(
        OLLAMA_CHAT_URL, data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    try:
        with opener(request, timeout=90) as response:
            result = json.load(response)
    except (OSError, ValueError, TimeoutError) as exc:
        return {"ok": False, "model": model, "error": type(exc).__name__}
    elapsed = time.perf_counter() - started
    message = result.get("message", {}) if isinstance(result, dict) else {}
    answer = message.get("content") if isinstance(message, dict) else None
    if not isinstance(answer, str):
        return {"ok": False, "model": model, "error": "resposta Ollama inválida"}
    return {"ok": True, "model": model, "elapsed_seconds": round(elapsed, 3),
            "response": answer}


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark local PT-BR sem captura de microfone")
    parser.add_argument("audio", help="arquivo WAV/MP3 fornecido pelo usuário")
    parser.add_argument("--model-size", default="small")
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    parser.add_argument("--ollama-model", default="qwen2.5:3b")
    args = parser.parse_args()
    try:
        transcription = transcribe_file(args.audio, args.model_size, args.device)
    except Exception as exc:
        transcription = {"ok": False, "stage": "faster-whisper",
                         "error": type(exc).__name__, "detail": str(exc)}
    result = {"transcription": transcription}
    if transcription.get("ok"):
        result["ollama"] = benchmark_ollama(
            "Responda em português brasileiro de forma breve: " + transcription["text"],
            args.ollama_model,
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if transcription.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
