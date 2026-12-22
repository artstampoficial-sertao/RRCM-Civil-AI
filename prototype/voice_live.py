"""Synthetic CAD only. Python 3.11.
Install: python -m pip install faster-whisper sounddevice numpy
Start cad_fixture.py --civil 2026 (or 2027) separately.
Run: python prototype/voice_live.py --civil 2026
Tests: python prototype/voice_live.py --test
"""
import argparse
import base64
import json
import subprocess
import unittest
from unittest.mock import patch
from cad_read_contract import ReadBridge
from local_read_transport import transport
from voice_read_smoke import execute

def speak(text):
    # Pass data as base64, never interpolate raw drawing text into PowerShell.
    encoded = base64.b64encode(text.encode("utf-8")).decode("ascii")
    script = ("Add-Type -AssemblyName System.Speech; "
              "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              "$v=$s.GetInstalledVoices() | Where-Object {$_.VoiceInfo.Culture.Name -eq 'pt-BR' -and $_.Enabled} | Select-Object -First 1; "
              "if($v){$s.SelectVoice($v.VoiceInfo.Name)}; "
              "$s.Speak([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('" + encoded + "'))); $s.Dispose()")
    subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script], check=True, timeout=30)

def respond(text, bridge):
    result = execute(text, bridge)
    if isinstance(result, list):
        return f"Simulação: encontrados {len(result)} registros.", result
    return "Simulação: informações do desenho consultadas.", result

class Tests(unittest.TestCase):
    def test_versions(self):
        for version in (2026, 2027):
            bridge = ReadBridge(version, lambda req: {"version":version,"ok":True,"data":[1,2]})
            self.assertEqual(respond("Listar pontos", bridge)[0], "Simulação: encontrados 2 registros.")
    def test_reject(self):
        bridge = ReadBridge(2026, lambda req: self.fail("Unexpected transport"))
        with self.assertRaises(ValueError):
            respond("apagar pontos", bridge)
    @patch("subprocess.run")
    def test_speech_data_not_code(self, run):
        payload = "'; Write-Output unsafe"
        speak(payload)
        self.assertNotIn(payload, run.call_args.args[0][-1])
        self.assertIn(base64.b64encode(payload.encode()).decode(), run.call_args.args[0][-1])

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--civil", type=int, choices=(2026,2027), default=2026)
    p.add_argument("--seconds", type=int, choices=range(2,16), default=5)
    p.add_argument("--test", action="store_true")
    p.add_argument("--mute", action="store_true")
    args = p.parse_args()
    if args.test:
        unittest.main(argv=["voice_live"])
        return
    import sounddevice as sd
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8")
    bridge = ReadBridge(args.civil, transport)
    print("SIMULAÇÃO. Nenhum DWG conectado. Enter para gravar; q para sair.")
    while input("> ").strip().lower() != "q":
        try:
            print("Fale agora...")
            audio = sd.rec(args.seconds * 16000, samplerate=16000, channels=1, dtype="float32")
            sd.wait()
            segments, _ = model.transcribe(audio[:,0].copy(), language="pt", beam_size=3, vad_filter=True)
            text = " ".join(s.text.strip() for s in segments)
            print("Transcrição:", text)
            message, data = respond(text, bridge)
            print(message, json.dumps(data, ensure_ascii=False))
            if not args.mute:
                speak(message)
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
            print("Falha:", exc)

if __name__ == "__main__":
    main()
