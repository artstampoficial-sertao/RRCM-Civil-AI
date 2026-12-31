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

## Diagnóstico da ponte por versão
A fixture local é **sintética** e não representa uma conexão real ao Civil 3D. Em um terminal, execute:
```powershell
python cad_fixture.py --civil 2026
```
Em outro:
```powershell
python bridge_health.py 2026
```
Para 2027, use `--civil 2027` e `bridge_health.py 2027`. O diagnóstico verifica o endpoint local de saúde e rotula explicitamente a fixture como sintética; ele nunca declara que um processo Civil 3D foi validado. Testes: `python -m unittest discover -v`.
