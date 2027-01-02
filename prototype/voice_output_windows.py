"""Saída de voz PT-BR usando vozes instaladas via pyttsx3/SAPI no Windows.

Não instala vozes nem envia texto para serviços remotos. Falha explicitamente
se não houver voz portuguesa, em vez de falar silenciosamente em outro idioma.
"""
from __future__ import annotations
import re
import sys
from typing import Any


def _voice_metadata(voice: Any) -> tuple[str, str]:
    name = str(getattr(voice, "name", "") or "")
    voice_id = str(getattr(voice, "id", "") or "")
    languages = getattr(voice, "languages", ()) or ()
    if isinstance(languages, (str, bytes)):
        languages = (languages,)
    values = []
    for item in languages:
        if isinstance(item, bytes):
            values.extend((item.decode("utf-8", errors="ignore"),
                           item.decode("latin-1", errors="ignore")))
        else:
            values.append(str(item))
    return " ".join((name, voice_id, *values)), name or voice_id


def select_portuguese_voice(voices: list[Any]) -> tuple[Any | None, str | None]:
    """Prefer explicit pt-BR; accept Portuguese/pt-PT only as a fallback."""
    candidates = []
    for voice in voices:
        metadata, label = _voice_metadata(voice)
        normalized = metadata.lower().replace("_", "-")
        if re.search(r"pt\s*[-/]\s*br|ptbr|brazilian|brasil", normalized):
            candidates.append((0, voice, label))
        elif re.search(r"pt\s*[-/]\s*pt|portuguese|portugues", normalized):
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
        return {"ok": False, "reason": "Nenhuma voz portuguesa instalada no Windows",
                "spoken": False}
    engine.setProperty("voice", voice.id)
    engine.say(text.strip())
    engine.runAndWait()
    return {"ok": True, "spoken": True, "voice": label}
