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


## Aprovação de escritas (preparação, ainda sem executor CAD)
`write_confirmation.py` fornece uma barreira de aprovação de uso único: vincula a confirmação a uma operação e ao snapshot JSON canônico do payload, expira em até 10 minutos e rejeita repetição ou frase incorreta. Para testar:
```powershell
python -m unittest -v test_bridge_health
```
**Limite importante:** confirmar aqui apenas libera o snapshot aprovado para uma camada futura. Este módulo não chama Civil 3D, não altera DWG e não substitui validação de parâmetros, transação CAD, permissões ou releitura pós-escrita. Escritas continuam desabilitadas até existir plugin real e executor transacional.


## Servidor MCP somente leitura (2026/2027)
O ponto de entrada MCP agora publica quatro ferramentas somente leitura: `drawing_info`, `list_cogo_points`, `list_surfaces` e `list_parcels`. Cada processo atende uma única versão Civil 3D e usa exclusivamente loopback.

Em dois terminais separados, configure e execute a versão desejada:

```powershell
$env:RRCM_CIVIL_VERSION = "2026"
python mcp_server.py
```

Para Civil 3D 2027, use `RRCM_CIVIL_VERSION = "2027"`. Configure o cliente MCP para iniciar um processo por versão. As portas permanecem 18726 (2026) e 18727 (2027).

Antes de existir o plugin Autodesk, pode-se testar o protocolo com a fixture sintética:
```powershell
python cad_fixture.py --civil 2026
# Em outro terminal:
$env:RRCM_CIVIL_VERSION = "2026"
python mcp_server.py
```

A fixture retorna dados fictícios e **não representa Civil 3D real**. O MCP não expõe ferramentas de escrita. Confirmações de escrita continuam isoladas e não são conectadas a nenhum executor CAD.

Testes:
```powershell
python -m unittest -v test_mcp_server
python -m unittest discover -v
```
