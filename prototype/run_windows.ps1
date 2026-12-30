param([ValidateSet(2026,2027)][int]$Civil=2026,[ValidateSet('Test','Text','Voice')][string]$Mode='Test')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (!(Test-Path '.venv/Scripts/python.exe')) {
    py -3.11 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 required' }
}
$python = (Resolve-Path '.venv/Scripts/python.exe').Path
if ($Mode -eq 'Test') {
    foreach ($file in @('cad_read_contract.py','local_read_transport.py','cad_fixture.py','voice_read_smoke.py','voice_live.py','ollama_read.py')) {
        if ($file -in @('cad_read_contract.py','local_read_transport.py')) { & $python $file } else { & $python $file --test }
        if ($LASTEXITCODE -ne 0) { throw "Test failed: $file" }
    }
    exit 0
}
if ($Mode -eq 'Voice') {
    & $python -m pip install faster-whisper sounddevice numpy
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
}
$port = if ($Civil -eq 2026) {18726} else {18727}
if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) { throw 'Simulation port already occupied' }
$fixture = Start-Process -FilePath $python -ArgumentList @('cad_fixture.py','--civil',"$Civil") -PassThru -NoNewWindow
try {
    Start-Sleep -Seconds 2
    if ($fixture.HasExited) { throw 'Fixture failed to start' }
    Write-Host 'SIMULACAO: nenhum DWG conectado.'
    if ($Mode -eq 'Voice') { & $python voice_live.py --civil $Civil } else { & $python ollama_read.py --civil $Civil }
    if ($LASTEXITCODE -ne 0) { throw 'Prototype failed' }
} finally {
    if (!$fixture.HasExited) { Stop-Process -Id $fixture.Id }
}
