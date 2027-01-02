"""Local diagnostics for the PT-BR voice prototype.

Checks NVIDIA visibility and the local Ollama model inventory only.
It does not download models, record audio, or contact external services.
"""
import json
import subprocess
import urllib.request

OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"
DEFAULT_MODEL = "qwen2.5:3b"


def detect_nvidia_gpu(run=subprocess.run):
    command = [
        "nvidia-smi",
        "--query-gpu=name,memory.total,memory.free",
        "--format=csv,noheader,nounits",
    ]
    try:
        result = run(command, capture_output=True, text=True, timeout=3, check=True)
    except (FileNotFoundError, subprocess.SubprocessError, OSError):
        return {"available": False, "reason": "nvidia-smi indisponível"}
    line = next((item.strip() for item in result.stdout.splitlines() if item.strip()), "")
    parts = [part.strip() for part in line.split(",")]
    if len(parts) != 3:
        return {"available": False, "reason": "resposta nvidia-smi inválida"}
    try:
        total_mb, free_mb = int(parts[1]), int(parts[2])
    except ValueError:
        return {"available": False, "reason": "memória da GPU inválida"}
    return {
        "available": True,
        "name": parts[0],
        "memory_total_mb": total_mb,
        "memory_free_mb": free_mb,
    }


def check_ollama(model=DEFAULT_MODEL, opener=urllib.request.urlopen):
    request = urllib.request.Request(OLLAMA_TAGS_URL, headers={"Accept": "application/json"})
    try:
        with opener(request, timeout=2) as response:
            payload = json.load(response)
    except (OSError, ValueError, TimeoutError):
        return {"available": False, "model_installed": False}
    models = payload.get("models", []) if isinstance(payload, dict) else []
    names = {
        item.get("name")
        for item in models
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    return {
        "available": True,
        "model_installed": model in names,
        "model": model,
        "installed_models": sorted(names),
    }


def build_report(run=subprocess.run, opener=urllib.request.urlopen):
    return {
        "gpu": detect_nvidia_gpu(run),
        "ollama": check_ollama(opener=opener),
        "notes": [
            "Diagnóstico local; nenhum áudio foi gravado.",
            "A disponibilidade da GPU não comprova que o Faster-Whisper usa CUDA.",
            "A presença do modelo não comprova desempenho ou qualidade de resposta.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(build_report(), ensure_ascii=False, indent=2))
