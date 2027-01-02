"""Saída de voz PT-BR via vozes instaladas no Windows (SAPI/pyttsx3).

SAPI costuma expor idiomas como LCID binário, não como texto BCP-47.
Este módulo reconhece também os LCIDs portugueses 0x0416 (Brasil) e
0x0816 (Portugal). Não instala vozes nem envia texto a serviços remotos.
"""
from __future__ import annotations

import re
import sys
from typing import Any

_PORTUGUESE_LCIDS = {0x0416: "pt-BR", 0x0816: "pt-PT"}


def _language_tags(languages: Any) -> list[str]:
    if languages is None:
        return []
    if isinstance(languages, (str, bytes, bytearray, int)):
        languages = (languages,)
    tags: list[str] = []
    for item in languages:
        if isinstance(item, (bytes, bytearray)):
            raw = bytes(item)
            if len(raw) >= 4 and (b"\\x00" in raw or any(byte < 32 for byte in raw)):
                lcid = int.from_bytes(raw[:4], "little")
                tags.append(_PORTUGUESE_LCIDS.get(lcid, f"lcid:{lcid:04x}"))
            else:
                decoded = raw.decode("ascii", errors="ignore").strip("\x00 ")
                if decoded:
                    tags.append(decoded)
        elif isinstance(item, int) and not isinstance(item, bool):
            tag = _PORTUGUESE_LCIDS.get(item)
            if tag:
                tags.append(tag)
        else:
            value = str(item).strip()
            # Some wrappers expose LCIDs as hexadecimal strings.
            try:
                lcid = int(value, 16)
            except ValueError:
                lcid = -1
            tag = _PORTUGUESE_LCIDS.get(lcid)
            tags.append(tag or (f"lcid:{lcid:04x}" if lcid >= 0 else value))
    return tags


def _voice_metadata(voice: Any) -> tuple[str, str, list[str]]:
    name = str(getattr(voice, "name", "") or "")
    voice_id = str(getattr(voice, "id", "") or "")
    tags = _language_tags(getattr(voice, "languages", ()))
    return " ".join((name, voice_id, *tags)), name or voice_id, tags


def select_portuguese_voice(voices: list[Any]) -> tuple[Any | None, str | None]:
    """Prefer explicit pt-BR; accept pt-PT/Portuguese only as a fallback."""
    candidates = []
    for voice in voices:
        metadata, label, tags = _voice_metadata(voice)
        normalized = metadata.lower().replace("_", "-")
        if any(tag.lower() == "pt-br" for tag in tags) or re.search(
            r"pt\s*[-/]\s*br|ptbr|brazilian|brasil", normalized
        ):
            candidates.append((0, voice, label))
        elif (
            any(tag.lower() == "pt-pt" for tag in tags)
            or re.search(r"pt\s*[-/]\s*pt|portuguese|portugues", normalized)
        ):
            candidates.append((1, voice, label))
    if not candidates:
        return None, None
    _, voice, label = min(candidates, key=lambda item: item[0])
    return voice, label


def speak_text(text: str, engine: Any | None = None) -> dict:
    """Speak with an installed Portuguese voice; engine injection enables offline tests."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Texto para síntese não pode ficar vazio")
    if engine is None:
        if sys.platform != "win32":
            return {
                "ok": False,
                "reason": "A síntese SAPI está disponível somente no Windows",
                "spoken": False,
            }
        import pyttsx3
        engine = pyttsx3.init()
    voice, label = select_portuguese_voice(engine.getProperty("voices"))
    if voice is None:
        return {
            "ok": False,
            "reason": "Nenhuma voz portuguesa instalada no Windows",
            "spoken": False,
        }
    engine.setProperty("voice", voice.id)
    engine.say(text.strip())
    engine.runAndWait()
    return {"ok": True, "spoken": True, "voice": label}
