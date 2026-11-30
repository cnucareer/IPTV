# Registers the weekly task: every Friday 07:00, runs as soon as possible if the PC was off.
$script = Join-Path $PSScriptRoot "run_weekly.ps1"
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`"" `
    -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Friday -At 7:00am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName "IPTV Jobs Weekly Update" -Action $action -Trigger $trigger `
    -Settings $settings -Description "Collect job postings and update the IPTV page" -Force
Write-Host "Registered: IPTV Jobs Weekly Update (Fridays 07:00)"
