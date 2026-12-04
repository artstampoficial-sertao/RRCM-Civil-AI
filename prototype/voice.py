"""Protótipo de voz local. Nenhuma operação CAD é executada."""
import json
import urllib.request
import tempfile
import wave
import os

def ask(prompt, model="qwen2.5:3b"):
    data=json.dumps({"model":model,"stream":False,"messages":[{"role":"system","content":"Responda em português brasileiro. Você não está conectado ao Civil 3D. Não afirme ter alterado desenhos."},{"role":"user","content":prompt}]}).encode()
    req=urllib.request.Request("http://127.0.0.1:11434/api/chat",data=data,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=120) as response:
        return json.load(response)["message"]["content"]

def main():
    import sounddevice as sd
    import pyttsx3
    from faster_whisper import WhisperModel
    whisper=WhisperModel("small",device="cpu",compute_type="int8")
    speaker=pyttsx3.init()
    for voice in speaker.getProperty("voices"):
        if any(s in (voice.name+" "+voice.id).lower() for s in ("brazil","brasil","pt-br","pt_br","maria","daniel")):
            speaker.setProperty("voice",voice.id)
            break
    else:
        print("Aviso: voz PT-BR não localizada; instale uma voz portuguesa no Windows.")
    while True:
        command=input("Enter para gravar 8 segundos; digite texto ou /sair: ")
        if command=="/sair": break
        try:
            if not command:
                print("Gravando...")
                audio=sd.rec(8*16000,samplerate=16000,channels=1,dtype="int16")
                sd.wait()
                fd,path=tempfile.mkstemp(suffix=".wav")
                os.close(fd)
                try:
                    with wave.open(path,"wb") as f:
                        f.setnchannels(1); f.setsampwidth(2); f.setframerate(16000); f.writeframes(audio.tobytes())
                    segments,_=whisper.transcribe(path,language="pt",vad_filter=True)
                    command=" ".join(s.text.strip() for s in segments).strip()
                finally:
                    os.unlink(path)
            if not command: continue
            print("Você:",command)
            answer=ask(command)
            print("IA:",answer)
            speaker.say(answer); speaker.runAndWait()
        except Exception as exc:
            print("Falha:",exc)

if __name__=="__main__":
    main()
