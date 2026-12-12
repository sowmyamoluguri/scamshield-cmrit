$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$PythonExe = Join-Path $BackendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Backend virtual environment not found at $PythonExe. Run setup first."
}

Write-Host "Starting ScamShield Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$BackendProc = Start-Process -FilePath $PythonExe `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $BackendDir `
    -NoNewWindow `
    -PassThru

try {
    # Wait up to 20s for backend health endpoint before starting Vite
    $ready = $false
    for ($i = 0; $i -lt 40; $i++) {
        if ($BackendProc.HasExited) {
            throw "Backend process exited unexpectedly with code $($BackendProc.ExitCode)."
        }
        try {
            $resp = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -TimeoutSec 2
            if ($resp.status -eq "ok") {
                $ready = $true
                break
            }
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }

    if (-not $ready) {
        throw "Backend did not become ready on http://127.0.0.1:8000 within 20 seconds."
    }

    Write-Host "Backend ready! Starting ScamShield Frontend on http://127.0.0.1:5173 ..." -ForegroundColor Green
    Push-Location $FrontendDir
    & npm.cmd run dev -- --host 127.0.0.1 --port 5173
}
finally {
    Pop-Location -ErrorAction SilentlyContinue
    if ($BackendProc -and -not $BackendProc.HasExited) {
        Write-Host "Stopping ScamShield Backend..." -ForegroundColor Yellow
        Stop-Process -Id $BackendProc.Id -Force
    }
}
