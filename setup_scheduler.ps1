# Registers the scheduled tasks (runs as soon as possible if the PC was off at the scheduled time):
#   IPTV Jobs Weekly Update    - job postings,            Mon-Fri 09:30   (run_weekly.ps1)
#   IPTV Programs Daily Update - programs/info sessions,  Mon-Fri 09:00   (run_programs.ps1)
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
Register-IptvTask "IPTV Programs Daily Update" "run_programs.ps1" `
    (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday -At 9:00am) `
    "Collect job programs / info sessions and update the IPTV programs page"
