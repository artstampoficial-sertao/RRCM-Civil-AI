## Teste Windows
Instale Python 3.11 e Ollama. No PowerShell, dentro da pasta prototype:
```powershell
ollama pull qwen2.5:3b
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe voice.py
```
Enter grava 8 segundos; também aceita texto. A primeira execução baixa Whisper small. A transcrição usa CPU para preservar VRAM. Instale voz PT-BR nas configurações do Windows. Não conecta ao CAD nem altera DWG. Teste unitário simula Ollama; microfone e voz precisam de validação Windows.
