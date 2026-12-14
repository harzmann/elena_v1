param([string]$RuntimeDirectory = (Join-Path $env:LOCALAPPDATA 'ELENA-Webzentrale'))
$ErrorActionPreference = 'Stop'
$statePath = Join-Path ([IO.Path]::GetFullPath($RuntimeDirectory)) 'processes.json'
if (-not (Test-Path -LiteralPath $statePath)) { Write-Output 'Keine verwaltete Entwicklungsumgebung gefunden.'; exit 0 }
$state = Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json
foreach ($entry in @(@{id=$state.api;path=$state.backend;marker='elena.api:app'},@{id=$state.ui;path=$state.frontend;marker='vite'})) {
    $processInfo = Get-CimInstance Win32_Process -Filter "ProcessId=$($entry.id)" -ErrorAction SilentlyContinue
    if ($processInfo -and $processInfo.CommandLine.Contains($entry.path) -and $processInfo.CommandLine.Contains($entry.marker)) {
        Stop-Process -Id $entry.id
    }
}
Remove-Item -LiteralPath $statePath
Write-Output 'Verwaltete ELENA-Entwicklungsdienste beendet.'
