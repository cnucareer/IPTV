# Registers the scheduled tasks (runs as soon as possible if the PC was off at the scheduled time):
#   IPTV Jobs Weekly Update    - job postings,            Mon-Fri 09:30   (run_weekly.ps1)
#   IPTV Morning Login Check   - opens login window if expired, Mon-Fri 08:45 (morning_login.ps1)
#   IPTV Programs Daily Update - programs/info sessions,  Mon-Fri 09:00   (run_programs.ps1)
#   IPTV School Session Keep-Alive - every 30 min while the PC is awake  (keep_alive.py)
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

Register-IptvTask "IPTV Jobs Weekly Update" "run_weekly.ps1" `
    (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday -At 9:30am) `
    "Collect job postings and update the IPTV page"
Register-IptvTask "IPTV Morning Login Check" "morning_login.ps1" `
    (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday -At 8:45am) `
    "Opens the school login window at 08:45 if the session expired overnight"
Register-IptvTask "IPTV Programs Daily Update" "run_programs.ps1" `
    (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday -At 9:00am) `
    "Collect job programs / info sessions and update the IPTV programs page"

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
