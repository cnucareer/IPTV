# Registers the scheduled tasks (runs as soon as possible if the PC was off at the scheduled time):
#   IPTV Morning Update        - Mon-Fri 09:00: job postings -> notices/interviews -> programs, in that order
#                                (run_morning.ps1); 09:10 and 09:20 retry only failed screens; wakes the PC.
#                                The summary mail (Apps Script) follows at 09:30.
#   IPTV Morning Login Check   - opens login window if expired (keeps reopening until 17:00),
#                                Mon-Fri 08:45 and at Windows sign-in (morning_login.ps1).
#                                Registered DISABLED: since 2026-12-03 the user logs in with the desktop
#                                shortcut instead of automatic popups. Enable it in Task Scheduler if wanted.
#   IPTV School Session Keep-Alive - every 30 min while the PC is awake  (keep_alive.py)
# The old separate tasks (Jobs Weekly / Programs Daily / Notices Daily) are removed.
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 1)

function Register-IptvTask([string]$name, [string]$file, $trigger, [string]$desc) {
    $script = Join-Path $PSScriptRoot $file
    $action = New-ScheduledTaskAction -Execute "powershell.exe" `
        -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`"" `
        -WorkingDirectory $PSScriptRoot
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger `
        -Settings $settings -Description $desc -Force | Out-Null
    Write-Host "Registered: $name"
}

foreach ($old in @("IPTV Jobs Weekly Update", "IPTV Programs Daily Update", "IPTV Notices Daily Update")) {
    if (Get-ScheduledTask -TaskName $old -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $old -Confirm:$false
        Write-Host "Removed old task: $old"
    }
}
# Three starts: 09:00, then 09:10 and 09:20 retry only the screens that failed (run_morning.ps1 keeps
# track). -WakeToRun wakes the PC from sleep for them (on 2026-12-11 the PC slept and nothing ran).
$mornSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -WakeToRun -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
$mornScript = Join-Path $PSScriptRoot "run_morning.ps1"
$mornAction = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$mornScript`"" `
    -WorkingDirectory $PSScriptRoot
$wd = @("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
$mornTriggers = @(
    (New-ScheduledTaskTrigger -Weekly -DaysOfWeek $wd -At 9:00am),
    (New-ScheduledTaskTrigger -Weekly -DaysOfWeek $wd -At 9:10am),
    (New-ScheduledTaskTrigger -Weekly -DaysOfWeek $wd -At 9:20am)
)
Register-ScheduledTask -TaskName "IPTV Morning Update" -Action $mornAction -Trigger $mornTriggers `
    -Settings $mornSettings -Description "Update the IPTV screens in order: job postings, notices/interviews, programs (retries 09:10, 09:20)" -Force | Out-Null
Write-Host "Registered: IPTV Morning Update (09:00, retries 09:10 and 09:20)"
# Morning login: waits for you to log in (reopening the window), so it needs a long time limit.
$mlScript = Join-Path $PSScriptRoot "morning_login.ps1"
$mlAction = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$mlScript`"" `
    -WorkingDirectory $PSScriptRoot
$mlTriggers = @(
    (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday -At 8:45am),
    (New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME")
)
$mlSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 9)
Register-ScheduledTask -TaskName "IPTV Morning Login Check" -Action $mlAction -Trigger $mlTriggers `
    -Settings $mlSettings -Description "Opens the school login window when the session expired, until you log in" -Force | Out-Null
Disable-ScheduledTask -TaskName "IPTV Morning Login Check" | Out-Null
Write-Host "Registered (disabled): IPTV Morning Login Check"

# IPTV School Session Keep-Alive - every 30 minutes while the PC is awake (does not wake it from sleep).
# Runs with pythonw so no console window flashes.
$py = (Get-Command python).Source
$pyw = Join-Path (Split-Path $py) "pythonw.exe"
if (-not (Test-Path $pyw)) { $pyw = $py }
$kaAction = New-ScheduledTaskAction -Execute $pyw -Argument "`"$(Join-Path $PSScriptRoot 'keep_alive.py')`"" `
    -WorkingDirectory $PSScriptRoot
$kaTrigger = New-ScheduledTaskTrigger -Daily -At 0:00
$kaTrigger.Repetition = (New-ScheduledTaskTrigger -Once -At 0:00 -RepetitionInterval (New-TimeSpan -Minutes 30) `
    -RepetitionDuration (New-TimeSpan -Hours 24)).Repetition
$kaSettings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName "IPTV School Session Keep-Alive" -Action $kaAction -Trigger $kaTrigger `
    -Settings $kaSettings -Description "Keeps the school portal login alive for the IPTV updates" -Force | Out-Null
Write-Host "Registered: IPTV School Session Keep-Alive (every 30 min while awake)"
