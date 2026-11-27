$ErrorActionPreference = "Stop"
$agentPath = Join-Path $PSScriptRoot "MrSphereAgent.exe"
$configurationPath = Join-Path $PSScriptRoot ".env"

if (-not (Test-Path -LiteralPath $configurationPath)) {
    throw "Copy .env.example to .env and set the Sentinel URL and enrollment key first."
}
if (-not (Test-Path -LiteralPath $agentPath)) {
    throw "MrSphereAgent.exe is missing from this folder."
}

$resolvedAgentPath = [System.IO.Path]::GetFullPath($agentPath)
$alreadyRunning = Get-CimInstance Win32_Process -Filter "Name = 'MrSphereAgent.exe'" |
    Where-Object { $_.ExecutablePath -eq $resolvedAgentPath }
if ($alreadyRunning) {
    Write-Host "MrSphere Agent is already running (PID $($alreadyRunning.ProcessId))."
    exit 0
}

$process = Start-Process -FilePath $resolvedAgentPath -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru
Write-Host "MrSphere Agent started in the background (PID $($process.Id))."
Write-Host "Log: $env:LOCALAPPDATA\MrSphere\Agent\agent.log"
