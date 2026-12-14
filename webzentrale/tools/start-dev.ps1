param([string]$RuntimeDirectory = (Join-Path $env:LOCALAPPDATA 'ELENA-Webzentrale'))
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$runtimeRoot = [IO.Path]::GetFullPath($RuntimeDirectory)
$backendRoot = Join-Path $projectRoot 'backend'
$frontendRoot = Join-Path $runtimeRoot 'frontend'
$venvRoot = Join-Path $runtimeRoot 'venv'
$pythonExe = Join-Path $venvRoot 'Scripts/python.exe'
$statePath = Join-Path $runtimeRoot 'processes.json'
foreach ($port in @(8000,5173)) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        throw "Port $port ist bereits belegt. Eine laufende Entwicklungsumgebung zuerst mit stop-dev.ps1 beenden."
    }
}
New-Item -ItemType Directory -Force -Path $runtimeRoot,$frontendRoot | Out-Null
if (-not (Test-Path -LiteralPath $pythonExe)) {
    python -m venv $venvRoot
    if ($LASTEXITCODE -ne 0) { throw 'Python-Umgebung konnte nicht erstellt werden.' }
}
& $pythonExe -m pip install -e "$backendRoot[test,edge]"
if ($LASTEXITCODE -ne 0) { throw 'Python-Abhängigkeiten konnten nicht installiert werden.' }
$configPath = Join-Path $runtimeRoot 'dev.env'
if (-not (Test-Path -LiteralPath $configPath)) {
    $localPassword = [guid]::NewGuid().ToString('N')
    $localSigningKey = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
    $localPepper = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
    @("ELENA_ENVIRONMENT=development", "ELENA_DATABASE_URL=sqlite:///$(($runtimeRoot -replace '\\','/'))/pilot.db",
      "ELENA_DEV_PASSWORD=$localPassword", "ELENA_DEV_SIGNING_KEY=$localSigningKey", "ELENA_TELEMETRY_PEPPER=$localPepper",
      'ELENA_PUBLIC_URL=http://127.0.0.1:5173', "ELENA_DISK_PATH=$runtimeRoot") | Set-Content -LiteralPath $configPath -Encoding utf8
}
foreach ($line in Get-Content -LiteralPath $configPath) {
    $pair = $line -split '=',2
    if ($pair.Count -eq 2) { [Environment]::SetEnvironmentVariable($pair[0],$pair[1],'Process') }
}
$newDatabase = -not (Test-Path -LiteralPath (Join-Path $runtimeRoot 'pilot.db'))
Push-Location $backendRoot
try {
    & $pythonExe -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw 'Datenbankmigration fehlgeschlagen.' }
    if ($newDatabase) {
        & $pythonExe -m elena.cli seed-demo
        if ($LASTEXITCODE -ne 0) { throw 'Demo-Daten konnten nicht angelegt werden.' }
    }
} finally { Pop-Location }
foreach ($name in @('package.json','package-lock.json','index.html','tsconfig.json','vite.config.ts','playwright.config.ts')) {
    Copy-Item -LiteralPath (Join-Path $projectRoot "frontend/$name") -Destination $frontendRoot -Force
}
node (Join-Path $projectRoot 'frontend/tools/sync-legal-notices.mjs')
if ($LASTEXITCODE -ne 0) { throw 'Copyright- und Lizenztexte konnten nicht übernommen werden.' }
Copy-Item -LiteralPath (Join-Path $projectRoot 'frontend/src') -Destination $frontendRoot -Recurse -Force
Copy-Item -LiteralPath (Join-Path $projectRoot 'frontend/tools') -Destination $frontendRoot -Recurse -Force
Copy-Item -LiteralPath (Join-Path $projectRoot 'frontend/public') -Destination $frontendRoot -Recurse -Force
Copy-Item -LiteralPath (Join-Path $projectRoot 'frontend/tests') -Destination $frontendRoot -Recurse -Force
Push-Location $frontendRoot
try {
    npm ci --prefer-offline --no-fund --no-audit
    if ($LASTEXITCODE -ne 0) { throw 'Frontend-Abhängigkeiten konnten nicht installiert werden.' }
} finally { Pop-Location }
$nodeExe = (Get-Command node.exe).Source
$apiProcess = Start-Process -FilePath $pythonExe -ArgumentList @('-m','uvicorn','elena.api:app','--app-dir',"`"$backendRoot`"",'--host','127.0.0.1','--port','8000','--no-access-log') -WorkingDirectory $backendRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtimeRoot 'api.log') -RedirectStandardError (Join-Path $runtimeRoot 'api-error.log')
try {
    $uiProcess = Start-Process -FilePath $nodeExe -ArgumentList @("`"$(Join-Path $frontendRoot 'node_modules/vite/bin/vite.js')`"",'--host','127.0.0.1','--port','5173','--strictPort') -WorkingDirectory $frontendRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtimeRoot 'ui.log') -RedirectStandardError (Join-Path $runtimeRoot 'ui-error.log')
    @{api=$apiProcess.Id;ui=$uiProcess.Id;backend=$backendRoot;frontend=$frontendRoot} | ConvertTo-Json | Set-Content -LiteralPath $statePath
} catch { Stop-Process -Id $apiProcess.Id -ErrorAction SilentlyContinue; throw }
Write-Output 'ELENA startet unter http://127.0.0.1:5173'
Write-Output "Lokales Entwicklungspasswort und Einstellungen: $configPath"
Write-Output "Protokolle: $runtimeRoot"
