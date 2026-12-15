# SenseCube: set up a Windows PC to reach the Pi and collect its data.
# Safe to run again; it only adds what is missing. No admin needed.
#
#   powershell -ExecutionPolicy Bypass -File setup_lab_pc.ps1
#   powershell -ExecutionPolicy Bypass -File setup_lab_pc.ps1 -Dest D:\SenseCubeData   # keep data outside the repo
#   powershell -ExecutionPolicy Bypass -File setup_lab_pc.ps1 -NoTask                  # no 15-minute sync task
#
# What it does:
#   1. checks the OpenSSH client and Tailscale are installed and Tailscale is logged in
#   2. checks this PC can log in to the Pi (Tailscale SSH, or a key it makes for you)
#   3. adds "Host sensecube" to ~/.ssh/config, so `ssh sensecube` just works
#   4. copies the Pi's data here once, then makes the scheduled task "SenseCube Pi sync" (every 15 min)

param([string]$Dest, [switch]$NoTask)

$ErrorActionPreference = 'Stop'
$repo = $PSScriptRoot
$sync = Join-Path $repo 'pi\sync_from_pi.ps1'
$sshDir = Join-Path $HOME '.ssh'
$key = Join-Path $sshDir 'sensecube_ed25519'
$kh  = Join-Path $sshDir 'known_hosts_sensecube'
function Ok($m)   { Write-Host "  OK    $m" -ForegroundColor Green }
function Todo($m) { Write-Host "  TODO  $m" -ForegroundColor Yellow }
function Step($m) { Write-Host "`n$m" -ForegroundColor Cyan }

# 1. Tools ---------------------------------------------------------------------
Step '1. Tools'
if (-not (Get-Command ssh.exe -ErrorAction SilentlyContinue)) {
    Todo 'The OpenSSH client is missing. Settings > System > Optional features > Add "OpenSSH Client", then run this again.'
    exit 1
}
Ok 'OpenSSH client'

$ts = Get-Command tailscale.exe -ErrorAction SilentlyContinue
if (-not $ts) { $p = Join-Path $env:ProgramFiles 'Tailscale\tailscale.exe'; if (Test-Path $p) { $ts = $p } } else { $ts = $ts.Source }
if (-not $ts) {
    Todo 'Tailscale is not installed. Install it (https://tailscale.com/download/windows, or: winget install Tailscale.Tailscale),'
    Todo 'sign in to the lab tailnet (the one "sensecube" is in), then run this again.'
    exit 1
}
$state = (& $ts status --json | ConvertFrom-Json).BackendState
if ($state -ne 'Running') {
    Todo "Tailscale is installed but not connected (state: $state). Open Tailscale and sign in to the lab tailnet, then run this again."
    exit 1
}
Ok 'Tailscale connected'

# 2. Login to the Pi -----------------------------------------------------------
Step '2. Login to the Pi'
New-Item -ItemType Directory -Force -Path $sshDir | Out-Null
$opts = @('-o', "UserKnownHostsFile=$kh", '-o', 'HostKeyAlias=sensecube', '-o', 'StrictHostKeyChecking=accept-new',
          '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
if (Test-Path $key) { $opts = @('-i', $key) + $opts }
$ErrorActionPreference = 'Continue'
$who = & ssh.exe @opts sensecube@sensecube 'hostname' 2>&1
$okLogin = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = 'Stop'
if (-not $okLogin) {
    if (-not (Test-Path $key)) {
        & ssh-keygen.exe -q -t ed25519 -N '""' -C "sensecube-$env:COMPUTERNAME" -f $key | Out-Null
    }
    Todo 'This PC could not log in to the Pi:'
    Write-Host "        $($who | Select-Object -Last 1)"
    Todo 'Either let it use Tailscale SSH (tailnet admin console > Access controls), or authorise this key.'
    Todo 'On a PC that can already reach the Pi, run (one line):'
    Write-Host ""
    Write-Host "    ssh sensecube@sensecube `"echo '$((Get-Content "$key.pub").Trim())' >> ~/.ssh/authorized_keys`""
    Write-Host ""
    Todo 'Then run this script again.'
    exit 1
}
Ok "Logged in to the Pi ($($who | Select-Object -Last 1))"

# 3. ssh config ----------------------------------------------------------------
Step '3. ssh shortcut'
$cfg = Join-Path $sshDir 'config'
$have = (Test-Path $cfg) -and (Select-String -Path $cfg -Pattern '^\s*Host\s+sensecube\s*$' -Quiet)
if ($have) { Ok '"Host sensecube" is already in ~/.ssh/config' }
else {
    $block = @("", "Host sensecube", "    HostName sensecube", "    User sensecube",
               "    UserKnownHostsFile ~/.ssh/known_hosts_sensecube", "    HostKeyAlias sensecube")
    if (Test-Path $key) { $block += "    IdentityFile ~/.ssh/sensecube_ed25519" }
    Add-Content -Path $cfg -Value $block -Encoding ascii
    Ok 'Added "Host sensecube" to ~/.ssh/config. Now `ssh sensecube` logs in.'
}

# 4. Data ----------------------------------------------------------------------
Step '4. Data'
$syncArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $sync)
if ($Dest) { $syncArgs += @('-Dest', $Dest) }
Write-Host '  Copying the Pi''s data here (the first time can take a while: photos are ~1 GB)...'
& powershell.exe @syncArgs
if ($LASTEXITCODE -ne 0) { Todo 'The first copy failed; see sync_log.txt in the data folder.'; exit 1 }
Ok 'Data copied'

if ($NoTask) { Ok 'Skipped the scheduled task (-NoTask)' }
else {
    $taskArgs = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$sync`""
    if ($Dest) { $taskArgs += " -Dest `"$Dest`"" }
    $action  = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $taskArgs
    $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15)
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries `
                -ExecutionTimeLimit (New-TimeSpan -Hours 2) -MultipleInstances IgnoreNew
    Register-ScheduledTask -TaskName 'SenseCube Pi sync' -Action $action -Trigger $trigger -Settings $settings `
        -Description 'Copies new SenseCube logs and photos from the Pi every 15 minutes.' -Force | Out-Null
    Ok 'Scheduled task "SenseCube Pi sync" runs every 15 min (only while you are logged in).'
}

Step 'Done.'
Write-Host '  Check the cube any time:  powershell -ExecutionPolicy Bypass -File pi\pi_status.ps1'
Write-Host '  Log in:                   ssh sensecube'
