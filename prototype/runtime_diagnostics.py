"""Diagnóstico local do runtime de voz; nunca contata serviços externos."""
from __future__ import annotations

import json
import platform
import subprocess
import sys
import urllib.error
import urllib.request


def check_python() -> dict:
    return {
        "ok": sys.version_info >= (3, 11),
        "version": platform.python_version(),
        "minimum": "3.11",
    }


def check_ollama(model: str = "qwen2.5:3b", timeout: float = 1.5) -> dict:
    if not isinstance(model, str) or not model.strip():
        raise ValueError("Informe um nome de modelo Ollama")
    # Deliberately fixed to loopback: no configurable remote endpoint.
    request = urllib.request.Request("http://127.0.0.1:11434/api/tags", method="GET")
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(262145)
        if len(raw) > 262144:
            return {"reachable": False, "model_available": False,
                    "detail": "response_too_large"}
        payload = json.loads(raw)
    except Exception as exc:
        return {"reachable": False, "model_available": False,
                "detail": type(exc).__name__}
    models = payload.get("models", []) if isinstance(payload, dict) else []
    names = {item.get("name") for item in models if isinstance(item, dict)}
    available = model in names or any(name and name.startswith(model + ":") for name in names)
    return {"reachable": True, "model_available": available,
            "model": model, "detail": "local Ollama"}


def check_nvidia_smi(timeout: float = 2.0) -> dict:
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=timeout, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "detail": type(exc).__name__}
    if result.returncode != 0:
        return {"available": False, "detail": "nvidia-smi retornou erro"}
    return {"available": bool(result.stdout.strip()),
            "devices": [line.strip() for line in result.stdout.splitlines() if line.strip()]}


def diagnose(model: str = "qwen2.5:3b") -> dict:
    windows = sys.platform == "win32"
    return {
        "python": check_python(),
        "ollama": check_ollama(model),
        "nvidia": check_nvidia_smi(),
        "speech": {"platform": sys.platform, "sapi_supported": windows,
                   "note": "A presença de voz PT-BR deve ser confirmada no Windows."},
        "cad": {"enabled": False, "note": "Diagnóstico não conecta nem altera desenhos CAD."},
    }


if __name__ == "__main__":
    print(json.dumps(diagnose(), ensure_ascii=False, indent=2))
