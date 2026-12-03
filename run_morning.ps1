# Weekday 09:00 job: update the three IPTV screens one after another, in this order:
#   1) job postings (run_weekly.ps1)  2) notices + alumni interviews (run_notices.ps1)
#   3) programs / info sessions (run_programs.ps1)
# The daily summary mail (mail_report/Code.gs, Google Apps Script) goes out at 09:30, after these finish.
# Registered in Task Scheduler by setup_scheduler.ps1 (task "IPTV Morning Update").
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot
New-Item -ItemType Directory -Force -Path "logs" | Out-Null
$log = Join-Path "logs" ("morning_" + (Get-Date -Format "yyyyMMdd_HHmm") + ".log")

foreach ($step in @("run_weekly.ps1", "run_notices.ps1", "run_programs.ps1")) {
    $start = Get-Date
    "$(Get-Date -Format 'HH:mm:ss') start $step" | Add-Content -Path $log -Encoding utf8
    # Each step runs in its own PowerShell so one failing (or calling exit) does not stop the others.
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File (Join-Path $PSScriptRoot $step)
    $secs = [int]((Get-Date) - $start).TotalSeconds
    "$(Get-Date -Format 'HH:mm:ss') end   $step (exit $LASTEXITCODE, $secs s)" | Add-Content -Path $log -Encoding utf8
}
exit 0
