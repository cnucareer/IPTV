# Weekday 09:00 job: update the three IPTV screens one after another, in this order:
#   1) job postings (run_weekly.ps1)  2) notices + alumni interviews (run_notices.ps1)
#   3) programs / info sessions (run_programs.ps1)
# If any of them fails (school login expired, nothing collected, upload failed), only the
# failed ones are tried again at 09:10, and once more at 09:20 (same order).
# If the task starts late (PC was off at 09:00), each retry waits 10 minutes instead.
# The daily summary mail (mail_report/Code.gs, Google Apps Script) goes out at 09:30.
# Registered in Task Scheduler by setup_scheduler.ps1 (task "IPTV Morning Update").
# Parameters are only for testing; the scheduled task uses the defaults.
param(
    [int]$RetryGapMinutes = 10,
    [string[]]$Steps = @("run_weekly.ps1", "run_notices.ps1", "run_programs.ps1"),
    [string[]]$RetryAt = @("09:10", "09:20")     # clock times for attempt 2 and 3
)
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot
New-Item -ItemType Directory -Force -Path "logs" | Out-Null
$log = Join-Path "logs" ("morning_" + (Get-Date -Format "yyyyMMdd_HHmm") + ".log")
function Write-Log([string]$msg) { "$(Get-Date -Format 'HH:mm:ss') $msg" | Add-Content -Path $log -Encoding utf8 }

$steps = $Steps
$retryAt = $RetryAt
$attempts = $retryAt.Count + 1

for ($attempt = 1; $attempt -le $attempts; $attempt++) {
    if ($attempt -gt 1) {
        $target = [datetime]::ParseExact($retryAt[$attempt - 2], "HH:mm", [Globalization.CultureInfo]::InvariantCulture)
        $wait = ($target - (Get-Date)).TotalSeconds
        if ($wait -le 0) { $wait = $RetryGapMinutes * 60 }   # started late: just wait the gap
        Write-Log ("attempt $attempt in " + [int]$wait + " s for: " + ($steps -join ", "))
        Start-Sleep -Seconds ([int]$wait)
    }
    # Balloon popups only on the last try, so a problem that fixes itself on retry stays quiet
    if ($attempt -lt $attempts) { $env:IPTV_NO_NOTICE = "1" } else { Remove-Item Env:IPTV_NO_NOTICE -ErrorAction SilentlyContinue }

    $failed = @()
    foreach ($step in $steps) {
        $start = Get-Date
        Write-Log "start $step (attempt $attempt)"
        # Each step runs in its own PowerShell so one failing (or calling exit) does not stop the others.
        $file = if ([System.IO.Path]::IsPathRooted($step)) { $step } else { Join-Path $PSScriptRoot $step }
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File $file
        $rc = $LASTEXITCODE
        $secs = [int]((Get-Date) - $start).TotalSeconds
        Write-Log "end   $step (exit $rc, $secs s)"
        if ($rc -ne 0) { $failed += $step }
    }
    if ($failed.Count -eq 0) { Write-Log "all done (attempt $attempt)"; exit 0 }
    $steps = $failed
}
Write-Log ("still failing after $attempts attempts: " + ($steps -join ", "))
exit 1
