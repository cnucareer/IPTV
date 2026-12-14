# Weekday morning job: update the three IPTV screens one after another, in this order:
#   1) job postings (run_weekly.ps1)  2) notices + alumni interviews (run_notices.ps1)
#   3) programs / info sessions (run_programs.ps1)
# Task Scheduler starts this at 09:00, 09:10 and 09:20 (task "IPTV Morning Update", setup_scheduler.ps1).
# Each start is one attempt: screens that already succeeded today (logs/morning_done_YYYYMMDD.txt)
# are skipped, so 09:10 / 09:20 only retry what failed. Each start is its own task run, so nothing
# has to stay asleep waiting for the retry (that is what broke on 2026-12-14).
# Balloon popups appear only from 09:20 on, so a problem fixed by a retry stays quiet.
# The daily summary mail (mail_report/Code.gs, Google Apps Script) goes out at 09:30.
param(
    # Only for testing; the scheduled task uses the defaults.
    [string[]]$Steps = @("run_weekly.ps1", "run_notices.ps1", "run_programs.ps1"),
    [string]$DoneFile = ""
)
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot
New-Item -ItemType Directory -Force -Path "logs" | Out-Null
$today = Get-Date -Format "yyyyMMdd"
$log = Join-Path "logs" ("morning_" + $today + ".log")       # one log per day, attempts appended
if ($DoneFile -eq "") { $DoneFile = Join-Path "logs" ("morning_done_" + $today + ".txt") }
function Write-Log([string]$msg) { "$(Get-Date -Format 'HH:mm:ss') $msg" | Add-Content -Path $log -Encoding utf8 }

$done = @()
if (Test-Path $DoneFile) { $done = @(Get-Content $DoneFile) }
$todo = @($Steps | Where-Object { $done -notcontains (Split-Path $_ -Leaf) })
if ($todo.Count -eq 0) { Write-Log "nothing to do, all screens already updated today"; exit 0 }

$final = (Get-Date) -ge (Get-Date -Hour 9 -Minute 20 -Second 0)
if ($final) { Remove-Item Env:IPTV_NO_NOTICE -ErrorAction SilentlyContinue } else { $env:IPTV_NO_NOTICE = "1" }
Write-Log ("attempt for: " + (($todo | ForEach-Object { Split-Path $_ -Leaf }) -join ", "))

$failed = @()
foreach ($step in $todo) {
    $name = Split-Path $step -Leaf
    $file = if ([System.IO.Path]::IsPathRooted($step)) { $step } else { Join-Path $PSScriptRoot $step }
    $start = Get-Date
    Write-Log "start $name"
    # Each step runs in its own PowerShell so one failing (or calling exit) does not stop the others.
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File $file
    $rc = $LASTEXITCODE
    Write-Log ("end   $name (exit $rc, " + [int]((Get-Date) - $start).TotalSeconds + " s)")
    if ($rc -eq 0) { Add-Content -Path $DoneFile -Value $name -Encoding utf8 } else { $failed += $name }
}
if ($failed.Count -eq 0) { Write-Log "all done"; exit 0 }
if ($final) { Write-Log ("still failing: " + ($failed -join ", ")) }
else { Write-Log ("failed, will retry at the next start (09:10 / 09:20): " + ($failed -join ", ")) }
exit 1
