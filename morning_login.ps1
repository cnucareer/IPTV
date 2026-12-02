# School login helper. Runs automatically on weekdays at 08:45 and whenever you sign in to Windows,
# and from the desktop icon "학교 로그인 (IPTV)".
# - Still logged in: does nothing, no window.
# - Expired: shows a notice and opens the school login window (login_once.py, waits 30 min).
#   If the window is missed or closed, it opens again 5 minutes later, until 17:00.
#   After you log in, it updates all three IPTV screens right away (jobs, programs, notices).
# -Force (desktop icon): always opens the login window once, even if still logged in.
# Registered in Task Scheduler by setup_scheduler.ps1.
param([switch]$Force)
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
if ($null -eq (Get-Command git -ErrorAction SilentlyContinue) -and (Test-Path "C:\Program Files\Git\cmd\git.exe")) {
    $env:Path = "C:\Program Files\Git\cmd;" + $env:Path
}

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

$stopAt = (Get-Date).Date.AddHours(17)
$loggedIn = $false
while ($Force -or (Get-Date) -lt $stopAt) {
    Show-Notice "IPTV: school login needed" "Log in to the school portal in the Chrome window that just opened."
    python login_once.py --minutes 30
    if ($LASTEXITCODE -eq 0) { $loggedIn = $true; break }
    if ($Force) { break }          # desktop icon: one try only
    Start-Sleep -Seconds 300       # missed or closed: open the window again in 5 minutes
}
if (-not $loggedIn) { exit 1 }

# Logged in -> refresh all three screens now (wait if a scheduled run is still going)
$updates = @(
    @("IPTV Jobs Weekly Update", "run_weekly.ps1"),
    @("IPTV Programs Daily Update", "run_programs.ps1"),
    @("IPTV Notices Daily Update", "run_notices.ps1")
)
foreach ($u in $updates) {
    while ((Get-ScheduledTask -TaskName $u[0] -ErrorAction SilentlyContinue).State -eq "Running") {
        Start-Sleep -Seconds 10
    }
    $script = Join-Path $PSScriptRoot $u[1]
    if (Test-Path $script) {
        powershell -NoProfile -ExecutionPolicy Bypass -File $script
    }
}
Show-Notice "IPTV: login done" "The IPTV screens were updated with today's postings."
exit 0
