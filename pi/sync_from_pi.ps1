# SenseCube: copy the Pi's logs and photos onto this PC, over the network.
#
#   powershell -ExecutionPolicy Bypass -File pi\sync_from_pi.ps1
#   powershell -ExecutionPolicy Bypass -File pi\sync_from_pi.ps1 -Dest D:\SenseCubeData
#
# Pulls ~/sensecube/data/*.csv and ~/sensecube/photos/** from the Pi into
# <repo>\pi_data\ (or -Dest). It copies only what is new or has changed, so it
# is cheap to run often; setup_lab_pc.ps1 makes a scheduled task that runs it
# every 15 minutes. The SD card never has to leave the Pi.
#
# The Pi is found over Tailscale (name "sensecube"), wherever it is; if that
# fails it tries the old hotspot name. Login is Tailscale SSH (no key needed) or,
# if this PC has one, the key ~/.ssh/sensecube_ed25519.

param(
    [string]$Dest,
    [string[]]$PiHosts = @('sensecube', 'sensecube.mshome.net')
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
if (-not $Dest) { $Dest = Join-Path $repo 'pi_data' }
$key  = Join-Path $HOME '.ssh\sensecube_ed25519'
$kh   = Join-Path $HOME '.ssh\known_hosts_sensecube'
$log  = Join-Path $Dest 'sync_log.txt'
$sshOpts = @('-o', "UserKnownHostsFile=$kh", '-o', 'HostKeyAlias=sensecube',
             '-o', 'StrictHostKeyChecking=accept-new', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10')
if (Test-Path $key) { $sshOpts = @('-i', $key) + $sshOpts }

New-Item -ItemType Directory -Force -Path $Dest | Out-Null
New-Item -ItemType Directory -Force -Path (Split-Path $kh) | Out-Null
function Write-Log($msg) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $msg" | Out-File -Append -Encoding utf8 $log }

# 1. What the Pi has: relative path and size of every log and photo. First host that answers wins.
$remote = $null; $hostn = $null
$ErrorActionPreference = 'Continue'   # PowerShell 5.1 turns ssh's stderr into errors; a failed host is normal here
foreach ($h in $PiHosts) {
    $out = & ssh.exe @sshOpts "sensecube@$h" 'cd ~/sensecube && find data photos -type f -not -name .\* -exec stat -c%s:%n {} +' 2>$null  # no quotes: PowerShell 5.1 drops them
    if ($LASTEXITCODE -eq 0) { $remote = $out; $hostn = $h; break }
}
$ErrorActionPreference = 'Stop'
if (-not $hostn) { Write-Log "Pi not reachable (tried $($PiHosts -join ', '))"; Write-Output "Pi not reachable"; exit 1 }

# 2. Which of those are missing here or a different size (today's CSV keeps growing).
$need = @()
foreach ($line in $remote) {
    if (-not $line) { continue }
    $size, $p = $line -split ':', 2
    $local = Join-Path $Dest ($p -replace '/', '\')
    if (-not (Test-Path $local) -or (Get-Item $local).Length -ne [int64]$size) { $need += $p }
}
if ($need.Count -eq 0) { Write-Output "Up to date ($($remote.Count) files, via $hostn)"; exit 0 }

# 3. Fetch them in one tar stream. cmd.exe does the pipe so the binary data is not mangled.
$list = Join-Path $env:TEMP 'sensecube_sync_list.txt'
[IO.File]::WriteAllText($list, ($need -join "`n") + "`n")
& scp.exe @sshOpts $list "sensecube@${hostn}:/tmp/sensecube_sync_list.txt" | Out-Null
$sshCmd = 'ssh.exe ' + (($sshOpts | ForEach-Object { '"' + $_ + '"' }) -join ' ') +
          " sensecube@$hostn ""cd ~/sensecube && tar -cf - -T /tmp/sensecube_sync_list.txt"""
$tar = Join-Path $env:SystemRoot 'System32\tar.exe'   # Windows' tar, not Git's (Git Bash puts its own first on PATH)
cmd.exe /c "$sshCmd | ""$tar"" -xf - -C ""$Dest"""
$missing = @($need | Where-Object { -not (Test-Path (Join-Path $Dest ($_ -replace '/', '\'))) })
if ($LASTEXITCODE -ne 0 -or $missing.Count) { Write-Log "copy failed ($($missing.Count) missing)"; Write-Output "copy failed"; exit 1 }

Write-Log "copied $($need.Count) file(s) via $hostn"
Write-Output "Copied $($need.Count) file(s) into $Dest (via $hostn)"
