"""Local diagnostics for the PT-BR voice prototype.

Checks NVIDIA visibility, system memory, CTranslate2 CUDA visibility and local
Ollama inventory. It does not download models, record audio or contact remote services.
"""
import ctypes
import importlib
import json
import os
import subprocess
import sys
import urllib.request

OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"
DEFAULT_MODEL = "qwen2.5:3b"


def _read_system_memory():
    """Return physical memory in bytes without adding a third-party dependency."""
    if os.name == "nt":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            raise OSError("GlobalMemoryStatusEx failed")
        return {"total_bytes": status.ullTotalPhys, "available_bytes": status.ullAvailPhys}

    page_size = os.sysconf("SC_PAGE_SIZE")
    total_pages = os.sysconf("SC_PHYS_PAGES")
    available_pages = os.sysconf("SC_AVPHYS_PAGES")
    return {
        "total_bytes": page_size * total_pages,
        "available_bytes": page_size * available_pages,
    }


def detect_system_memory(read_status=_read_system_memory):
    """Report physical RAM; this is inventory, not an inference-performance test."""
    try:
        status = read_status()
        total = status.get("total_bytes") if isinstance(status, dict) else None
        available = status.get("available_bytes") if isinstance(status, dict) else None
        if type(total) is not int or type(available) is not int:
            raise ValueError("invalid memory values")
        if total <= 0 or available < 0 or available > total:
            raise ValueError("out-of-range memory values")
    except (AttributeError, OSError, TypeError, ValueError):
        return {"available": False}
    return {
        "available": True,
        "total_bytes": total,
        "available_bytes": available,
        "total_gib": round(total / (1024 ** 3), 2),
        "available_gib": round(available / (1024 ** 3), 2),
    }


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
    output = getattr(result, "stdout", None)
    if not isinstance(output, str):
        return {"available": False, "reason": "resposta nvidia-smi inválida"}
    line = next((item.strip() for item in output.splitlines() if item.strip()), "")
    parts = [part.strip() for part in line.split(",")]
    if len(parts) != 3:
        return {"available": False, "reason": "resposta nvidia-smi inválida"}
    try:
        total_mb, free_mb = int(parts[1]), int(parts[2])
    except ValueError:
        return {"available": False, "reason": "memória da GPU inválida"}
    if total_mb <= 0 or free_mb < 0 or free_mb > total_mb:
        return {"available": False, "reason": "valores de memória da GPU fora do intervalo"}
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


def check_faster_whisper_cuda(import_module=importlib.import_module):
    """Report CTranslate2 CUDA visibility; this is not an audio benchmark."""
    try:
        import_module("faster_whisper")
        ctranslate2 = import_module("ctranslate2")
        count = ctranslate2.get_cuda_device_count()
    except (ImportError, AttributeError, OSError, RuntimeError):
        return {"available": False, "cuda_device_count": 0}
    valid_count = type(count) is int and count >= 0
    return {
        "available": valid_count and count > 0,
        "cuda_device_count": count if valid_count else 0,
    }


def build_report(run=subprocess.run, opener=urllib.request.urlopen,
                 import_module=importlib.import_module,
                 memory_reader=_read_system_memory):
    return {
        "gpu": detect_nvidia_gpu(run),
        "system_memory": detect_system_memory(memory_reader),
        "faster_whisper_cuda": check_faster_whisper_cuda(import_module),
        "ollama": check_ollama(opener=opener),
        "notes": [
            "Diagnóstico local; nenhum áudio foi gravado.",
            "A disponibilidade da GPU não comprova que o Faster-Whisper usa CUDA.",
            "A contagem CUDA do CTranslate2 não substitui um benchmark de transcrição real.",
            "A RAM física disponível não comprova desempenho ou qualidade de resposta.",
            "A presença do modelo não comprova desempenho ou qualidade de resposta.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(build_report(), ensure_ascii=False, indent=2))
