$ErrorActionPreference = "Stop"
$resolvedAgentPath = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot "MrSphereAgent.exe"))
$agents = Get-CimInstance Win32_Process -Filter "Name = 'MrSphereAgent.exe'" |
    Where-Object { $_.ExecutablePath -eq $resolvedAgentPath }

if (-not $agents) {
    Write-Host "MrSphere Agent is not running from this folder."
    exit 0
}

foreach ($agent in $agents) {
    Stop-Process -Id $agent.ProcessId -Force
    Write-Host "Stopped MrSphere Agent (PID $($agent.ProcessId))."
}
