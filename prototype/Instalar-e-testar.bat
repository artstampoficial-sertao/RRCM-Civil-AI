@echo off
setlocal
cd /d "%~dp0"
py -3.11 --version || goto fail
where ollama >nul 2>&1 || goto fail
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
".venv\Scripts\python.exe" -m unittest -v || goto fail
".venv\Scripts\python.exe" -m unittest -v cad_read_contract local_read_transport || goto fail
ollama pull qwen2.5:3b || goto fail
echo Testes unitarios concluidos. Iniciando prototipo sem conexao CAD.
".venv\Scripts\python.exe" voice.py || goto fail
pause
exit /b 0
:fail
echo Falha. Verifique Python 3.11, Ollama aberto, internet e mensagens acima.
pause
exit /b 1
