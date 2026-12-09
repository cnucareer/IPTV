# Daily job (Mon-Fri 09:00): collect programs/info sessions -> build docs/programs -> push to GitHub Pages.
# Registered in Task Scheduler by setup_scheduler.ps1.
$ErrorActionPreference = "Continue"
Set-Location -Path $PSScriptRoot
New-Item -ItemType Directory -Force -Path "logs" | Out-Null
$log = Join-Path "logs" ("programs_" + (Get-Date -Format "yyyyMMdd_HHmm") + ".log")
$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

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

python build_programs.py *>&1 | Tee-Object -FilePath $log
$code = $LASTEXITCODE
$pushFailed = $false

$git = Get-Command git -ErrorAction SilentlyContinue
if ($null -eq $git -and (Test-Path "C:\Program Files\Git\cmd\git.exe")) {
    $env:Path = "C:\Program Files\Git\cmd;" + $env:Path
    $git = Get-Command git -ErrorAction SilentlyContinue
}
if ($null -eq $git) {
    "git not installed - skipped upload" | Tee-Object -FilePath $log -Append
    Show-Notice "IPTV programs" "git is not installed, page was built but not uploaded."
    exit 1
}

# -A: also records posters removed for programs that closed
git add -A docs/programs *>&1 | Tee-Object -FilePath $log -Append
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    git commit -m ("Daily program update " + (Get-Date -Format "yyyy-MM-dd")) *>&1 | Tee-Object -FilePath $log -Append
    git push *>&1 | Tee-Object -FilePath $log -Append
    if ($LASTEXITCODE -ne 0) {
        $pushFailed = $true
        Show-Notice "IPTV programs" "Upload (git push) failed. See $log" }
} else {
    "no changes" | Tee-Object -FilePath $log -Append
}

if ($code -eq 2) {
    Show-Notice "IPTV programs: school login needed" "School session expired. Run school_login_and_update.bat"
} elseif ($code -eq 1) {
    Show-Notice "IPTV programs" "No open programs found. See $log"
}
# Exit code for run_morning.ps1 (retries at 09:10 / 09:20): 0 = ok,
# 10 = failed (school login expired, nothing collected, or upload failed)
if ($code -eq 2 -or $pushFailed) { exit 10 }   # 1 = no open programs, which can be normal
exit 0
