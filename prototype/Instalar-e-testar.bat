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
echo Testes unitarios concluidos.
echo 1 - Assistente independente
echo 2 - Civil 3D 2026 (ponte local experimental)
echo 3 - Civil 3D 2027 (ponte local experimental)
choice /c 123 /n /m "Selecione o modo: "
if errorlevel 4 goto fail
if errorlevel 3 goto cad2027
if errorlevel 2 goto cad2026
if errorlevel 1 goto standalone
goto fail
:cad2027
echo Requer ponte RRCM ativa na porta 18727. Somente leitura.
".venv\Scripts\python.exe" voice.py --civil 2027 || goto fail
goto done
:cad2026
echo Requer ponte RRCM ativa na porta 18726. Somente leitura.
".venv\Scripts\python.exe" voice.py --civil 2026 || goto fail
goto done
:standalone
".venv\Scripts\python.exe" voice.py || goto fail
:done
pause
exit /b 0
:fail
echo Falha. Verifique Python 3.11, Ollama aberto, internet e mensagens acima.
pause
exit /b 1
