# Weekly job: collect -> build -> push docs/ to GitHub Pages.
# Registered in Task Scheduler by setup_scheduler.ps1 (Fridays 07:00).
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot
New-Item -ItemType Directory -Force -Path "logs" | Out-Null
$log = Join-Path "logs" ("run_" + (Get-Date -Format "yyyyMMdd_HHmm") + ".log")
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8  # python output -> readable Korean in logs

function Show-Notice([string]$title, [string]$text) {
    # run_morning.ps1 sets IPTV_NO_NOTICE=1 for attempts that will be retried
    if ($env:IPTV_NO_NOTICE -eq "1") { return }
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $n = New-Object System.Windows.Forms.NotifyIcon
        $n.Icon = [System.Drawing.SystemIcons]::Information
        $n.Visible = $true
        $n.ShowBalloonTip(15000, $title, $text, "Info")
        Start-Sleep -Seconds 16
        $n.Dispose()
    } catch {}
}

python build.py *>&1 | Tee-Object -FilePath $log
$code = $LASTEXITCODE
$pushFailed = $false

if ($code -eq 1) {
    Show-Notice "IPTV jobs" "Build failed (0 jobs). See $log"
    exit 1
}

$git = Get-Command git -ErrorAction SilentlyContinue
if ($null -eq $git -and (Test-Path "C:\Program Files\Git\cmd\git.exe")) {
    $env:Path = "C:\Program Files\Git\cmd;" + $env:Path
    $git = Get-Command git -ErrorAction SilentlyContinue
}
if ($null -eq $git) {
    "git not installed - skipped upload" | Tee-Object -FilePath $log -Append
    Show-Notice "IPTV jobs" "git is not installed, page was built but not uploaded."
    exit 1
}

git add docs *>&1 | Tee-Object -FilePath $log -Append
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    git commit -m ("Weekly job update " + (Get-Date -Format "yyyy-MM-dd")) *>&1 | Tee-Object -FilePath $log -Append
    git push *>&1 | Tee-Object -FilePath $log -Append
    if ($LASTEXITCODE -ne 0) {
        $pushFailed = $true
        Show-Notice "IPTV jobs" "Upload (git push) failed. See $log" }
} else {
    "no changes" | Tee-Object -FilePath $log -Append
}

if ($code -eq 2) {
    Show-Notice "IPTV jobs: school login needed" "School session expired. Run school_login_and_update.bat"
} elseif ($code -eq 3) {
    Show-Notice "IPTV jobs" "Work24 API failed, last week's data used. See $log"
}
# Exit code for run_morning.ps1 (retries at 09:10 / 09:20): 0 = ok,
# 10 = failed (school login expired, nothing collected, or upload failed)
if ($code -eq 1 -or $code -eq 2 -or $pushFailed) { exit 10 }
exit 0
