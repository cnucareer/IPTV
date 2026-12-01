# Weekday 08:45: check the school login before the 09:00 / 09:30 updates.
# - Still logged in (or SSO re-login works): does nothing, no window.
# - Expired: shows a notice and opens the school login browser window (login_once.py, waits up to 10 min).
#   After you log in, it runs the program update right away if the 09:00 run already went by.
# Registered in Task Scheduler by setup_scheduler.ps1. Use -Force to always open the login window.
param([switch]$Force)
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot
$env:PYTHONIOENCODING = "utf-8"

function Show-Notice([string]$title, [string]$text) {
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $n = New-Object System.Windows.Forms.NotifyIcon
        $n.Icon = [System.Drawing.SystemIcons]::Information
        $n.Visible = $true
        $n.ShowBalloonTip(10000, $title, $text, "Info")
        Start-Sleep -Seconds 3
        $n.Dispose()
    } catch {}
}

if (-not $Force) {
    python keep_alive.py | Out-Null
    if ($LASTEXITCODE -eq 0) { exit 0 }
}

Show-Notice "IPTV: school login needed" "Log in to the school portal in the browser window that just opened."
python login_once.py
if ($LASTEXITCODE -ne 0) {
    Show-Notice "IPTV: login not finished" "Run school_login_and_update.bat when you have a moment."
    exit 1
}

# Logged in after the 09:00 program run -> update now (wait if that task is still running)
if ((Get-Date).TimeOfDay -ge [TimeSpan]"09:00:00") {
    while ((Get-ScheduledTask -TaskName "IPTV Programs Daily Update" -ErrorAction SilentlyContinue).State -eq "Running") {
        Start-Sleep -Seconds 10
    }
    powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "run_programs.ps1")
}
exit 0
