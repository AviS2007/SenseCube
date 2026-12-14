# SenseCube: copy changed Pi code and config from this repo onto the Pi.
#
#   powershell -ExecutionPolicy Bypass -File pi\deploy_to_pi.ps1 -DryRun   # list what differs, change nothing
#   powershell -ExecutionPolicy Bypass -File pi\deploy_to_pi.ps1           # install the differences
#
# Only files whose contents differ are copied. Python files are compile-checked on
# the Pi before anything is installed; if one fails, nothing changes. Services
# whose files changed are restarted (the logger loses ~15 s of rows).

param([switch]$DryRun)

$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$key = Join-Path $HOME '.ssh\sensecube_ed25519'
$kh  = Join-Path $HOME '.ssh\known_hosts_sensecube'
$opts = @('-o', "UserKnownHostsFile=$kh", '-o', 'HostKeyAlias=sensecube', '-o', 'StrictHostKeyChecking=accept-new',
          '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
if (Test-Path $key) { $opts = @('-i', $key) + $opts }

# repo file -> place on the Pi, mode. ~ is /home/sensecube.
$map = [ordered]@{
    'sensecube_read.py'         = @('/home/sensecube/sensecube/sensecube_read.py', '644')
    'sensecube_photo.py'        = @('/home/sensecube/sensecube/sensecube_photo.py', '755')
    'sensecube_check.py'        = @('/home/sensecube/sensecube/sensecube_check.py', '755')
    'scale_cal.py'              = @('/home/sensecube/sensecube/scale_cal.py', '755')
    'set-uoft.sh'               = @('/home/sensecube/set-uoft.sh', '755')
    'sensecube-logger.service'  = @('/etc/systemd/system/sensecube-logger.service', '644')
    'sensecube-photo.service'   = @('/etc/systemd/system/sensecube-photo.service', '644')
    'sensecube-photo.timer'     = @('/etc/systemd/system/sensecube-photo.timer', '644')
    'sensecube-diag.service'    = @('/etc/systemd/system/sensecube-diag.service', '644')
    'sensecube-diag.timer'      = @('/etc/systemd/system/sensecube-diag.timer', '644')
    'sensecube-diag'            = @('/usr/local/bin/sensecube-diag', '755')
    'wifi-watchdog.service'     = @('/etc/systemd/system/wifi-watchdog.service', '644')
    'wifi-watchdog.timer'       = @('/etc/systemd/system/wifi-watchdog.timer', '644')
    'wifi-watchdog.sh'          = @('/usr/local/sbin/wifi-watchdog.sh', '755')
    'journald-sensecube.conf'   = @('/etc/systemd/journald.conf.d/sensecube.conf', '644')
}

function Invoke-Pi($script) {   # base64: PowerShell 5.1 mangles quotes in native arguments
    $b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(($script -replace "`r", '') + "`n"))
    & ssh.exe @opts sensecube@sensecube "echo $b64 | base64 -d | bash"
}

# 1. Compare checksums. Line endings are normalised to LF first (git on Windows may check out CRLF).
$md5 = [Security.Cryptography.MD5]::Create()
$local = @{}; $sum = @{}
foreach ($f in $map.Keys) {
    $bytes = [IO.File]::ReadAllBytes((Join-Path $here $f))
    $text = [Text.Encoding]::UTF8.GetString($bytes) -replace "`r`n", "`n"
    $local[$f] = [Text.Encoding]::UTF8.GetBytes($text)
    $sum[$f] = -join ($md5.ComputeHash($local[$f]) | ForEach-Object { $_.ToString('x2') })
}
$remoteSums = Invoke-Pi ("md5sum " + (($map.Values | ForEach-Object { $_[0] }) -join ' ') + " 2>/dev/null; true")
if ($LASTEXITCODE -ne 0) { Write-Host 'Pi not reachable.' -ForegroundColor Yellow; exit 1 }
$onPi = @{}; foreach ($l in $remoteSums) { $s, $p = $l -split '\s+', 2; $onPi[$p] = $s }

$changed = @($map.Keys | Where-Object { $onPi[$map[$_][0]] -ne $sum[$_] })
if (-not $changed.Count) { Write-Host 'The Pi already matches this repo.' -ForegroundColor Green; exit 0 }
Write-Host 'Different on the Pi:'; $changed | ForEach-Object { Write-Host "  $_  ->  $($map[$_][0])" }
if ($DryRun) { exit 0 }

# 2. Copy to a staging folder (LF line endings).
$stage = Join-Path $env:TEMP 'sensecube_deploy'
Remove-Item -Recurse -Force $stage -ErrorAction SilentlyContinue; New-Item -ItemType Directory $stage | Out-Null
foreach ($f in $changed) { [IO.File]::WriteAllBytes((Join-Path $stage $f), $local[$f]) }
Invoke-Pi 'rm -rf /tmp/sensecube_deploy; mkdir -p /tmp/sensecube_deploy' | Out-Null
& scp.exe @opts (Get-ChildItem $stage | ForEach-Object FullName) 'sensecube@sensecube:/tmp/sensecube_deploy/'
if ($LASTEXITCODE -ne 0) { Write-Host 'Copy failed; nothing installed.' -ForegroundColor Yellow; exit 1 }

# 3. Check, install, restart.
$lines = @('set -e', 'cd /tmp/sensecube_deploy')
$py = @($changed | Where-Object { $_ -like '*.py' })
if ($py.Count) { $lines += "/home/sensecube/sensecube/venv/bin/python -m py_compile $($py -join ' ') && echo 'compile check passed'" }
$lines += 'sudo mkdir -p /etc/systemd/journald.conf.d'
foreach ($f in $changed) {
    $dst, $mode = $map[$f]
    $owner = if ($dst -like '/home/*') { 'sensecube' } else { 'root' }
    $lines += "sudo install -o $owner -g $owner -m $mode $f $dst"
}
$units = @($changed | Where-Object { $_ -match '\.(service|timer)$' })
if ($units.Count) { $lines += 'sudo systemctl daemon-reload' }
if ($changed | Where-Object { $_ -in 'sensecube_read.py', 'sensecube-logger.service' }) { $lines += 'sudo systemctl restart sensecube-logger; echo restarted sensecube-logger' }
if ($changed | Where-Object { $_ -like 'sensecube-photo.*' }) { $lines += 'sudo systemctl restart sensecube-photo.timer' }
if ($changed | Where-Object { $_ -like 'wifi-watchdog.*' }) { $lines += 'sudo systemctl restart wifi-watchdog.timer' }
if ($changed -contains 'journald-sensecube.conf') { $lines += 'sudo systemctl restart systemd-journald' }
$lines += 'sleep 3; systemctl is-active sensecube-logger'
Invoke-Pi ($lines -join "`n")
if ($LASTEXITCODE -ne 0) { Write-Host 'Install stopped with an error (see above). Files not yet installed were left as they were.' -ForegroundColor Yellow; exit 1 }
Write-Host "Installed $($changed.Count) file(s)." -ForegroundColor Green
