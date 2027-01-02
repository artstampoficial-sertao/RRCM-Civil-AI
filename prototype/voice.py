"""Protótipo de voz local. Nenhuma operação CAD é executada."""
import json
import urllib.request
import tempfile
import wave
import os
import argparse
import re
import unicodedata

from cad_read_contract import ReadBridge
from local_read_transport import transport

READ_COMMANDS = {
    "listar superficies": "list_surfaces",
    "listar lotes": "list_parcels",
    "listar pontos": "list_points",
    "listar pontos cogo": "list_points",
    "informacoes do desenho": "document_info",
}

# Fail closed before either a read or the conversational Ollama fallback.
WRITE_INTENT = re.compile(
    r"\b(criar|crie|cria|criei|criado|criada|"
    r"apagar|apague|apaga|apagado|excluir|exclua|exclui|excluido|"
    r"remover|remova|remove|removido|alterar|altere|altera|alterado|"
    r"editar|edite|edita|editado|modificar|modifique|modifica|modificado|"
    r"mover|mova|move|movido|deslocar|desloque|desloca|"
    r"inserir|insira|insere|inserido|importar|importe|importa|importado|"
    r"renomear|renomeie|renomeia|renomeado|explodir|exploda|"
    r"recortar|recorte|recorta|estender|estenda|estende|aparar|apare|"
    r"adicionar|adicione|adiciona|adicionado|acrescentar|acrescente|acrescenta|"
    r"incluir|inclua|inclui|incluido|incluida|copiar|copie|copia|"
    r"duplicar|duplique|duplica|atualizar|atualize|atualiza|atualizado|"
    r"corrigir|corrija|corrige|corrigido|ajustar|ajuste|ajusta|ajustado|"
    r"configurar|configure|configura|configurado|definir|defina|define|definido|"
    r"recalcular|recalcule|recalcula|reconstruir|reconstrua|reconstrui|"
    r"rotacionar|rotacione|rotaciona|espelhar|espelhe|espelha|"
    r"exportar|exporte|exporta|gerar|gere|gera|gerado|gerada|"
    r"desenhar|desenhe|desenha|faca|colocar|coloque|coloca|"
    r"tracar|trace|traca|gravar|grave|salvar|salve|salva|"
    r"write|create|delete|remove|update|modify|add|erase)\b"
)


def normalize_command(command):
    if not isinstance(command, str):
        return None
    normalized = "".join(
        c for c in unicodedata.normalize("NFD", command.lower())
        if not unicodedata.combining(c)
    )
    return " ".join(normalized.split()).rstrip(".?!;,: ")


def whisper_settings(device="cpu", compute_type=None):
    """Choose an explicit Faster-Whisper precision compatible with the target."""
    if device not in ("cpu", "cuda"):
        raise ValueError("Dispositivo Whisper deve ser cpu ou cuda")
    if compute_type is None:
        compute_type = "int8" if device == "cpu" else "float16"
    allowed = {"cpu": {"int8"}, "cuda": {"int8", "int8_float16", "float16"}}
    if compute_type not in allowed[device]:
        raise ValueError(f"Precisão {compute_type} não permitida para {device}")
    return device, compute_type


def route(command, bridge=None, fallback=None):
    normalized = normalize_command(command)
    if normalized is None:
        return "Comando inválido. Nenhuma operação foi executada."

    # Mixed read/write and ambiguous write-like requests are rejected before
    # both the CAD transport and Ollama. The model never authorizes a CAD write.
    if WRITE_INTENT.search(normalized):
        return ("Solicitação de alteração bloqueada neste protótipo. "
                "Nenhuma operação CAD foi executada.")

    operation = READ_COMMANDS.get(normalized)
    if operation:
        if bridge is None:
            return "Conexão CAD não habilitada."
        try:
            data = bridge.read(operation)
        except Exception:
            return "Não foi possível consultar a ponte CAD. Nenhuma alteração realizada."
        return "Resultado da consulta: " + json.dumps(data, ensure_ascii=False)
    return (fallback or ask)(command)


def ask(prompt, model="qwen2.5:3b"):
    """Ask the local Ollama instance without proxy routing or unbounded reads."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("A pergunta não pode estar vazia")
    if not isinstance(model, str) or not model.strip():
        raise ValueError("Informe um modelo Ollama")
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {"role": "system", "content": "Responda em português brasileiro. Você não está conectado ao Civil 3D. Não afirme ter alterado desenhos."},
            {"role": "user", "content": prompt},
        ],
    }
    request = urllib.request.Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=120) as response:
        raw = response.read(1_048_577)
    if len(raw) > 1_048_576:
        raise ValueError("Resposta Ollama excede o limite de 1 MiB")
    try:
        result = json.loads(raw)
        answer = result["message"]["content"]
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise RuntimeError("Resposta inválida do Ollama local") from exc
    if not isinstance(answer, str) or not answer.strip():
        raise RuntimeError("Ollama retornou uma resposta vazia")
    return answer.strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--civil", type=int, choices=(2026, 2027))
    parser.add_argument("--whisper-model", default="small",
                        choices=("tiny", "base", "small", "medium"))
    parser.add_argument("--whisper-device", choices=("cpu", "cuda"), default="cpu",
                        help="Use cuda para aceleração NVIDIA quando CUDA/cuDNN estiver instalado.")
    parser.add_argument("--whisper-compute-type",
                        choices=("int8", "int8_float16", "float16"),
                        help="Padrão: int8 em CPU e float16 em CUDA.")
    args = parser.parse_args()
    device, compute_type = whisper_settings(args.whisper_device, args.whisper_compute_type)
    bridge = ReadBridge(args.civil, transport) if args.civil else None
    print("CAD:", args.civil or "desativado", "| somente leitura")
    print("Whisper:", args.whisper_model, device, compute_type)
    print("Comandos:", ", ".join(READ_COMMANDS))
    import sounddevice as sd
    import pyttsx3
    from faster_whisper import WhisperModel
    whisper=WhisperModel(args.whisper_model, device=device, compute_type=compute_type)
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
            answer=route(command, bridge)
            print("IA:",answer)
            speaker.say(answer); speaker.runAndWait()
        except Exception as exc:
            print("Falha:",exc)


if __name__=="__main__":
    main()
