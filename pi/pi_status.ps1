# SenseCube: one-screen health check of the Pi.
#
#   powershell -ExecutionPolicy Bypass -File pi\pi_status.ps1
#
# Shows network, services, power, disk, and the newest CSV row with the number of
# empty sensor columns, so a sensor that stopped answering stands out.

$key = Join-Path $HOME '.ssh\sensecube_ed25519'
$kh  = Join-Path $HOME '.ssh\known_hosts_sensecube'
$opts = @('-o', "UserKnownHostsFile=$kh", '-o', 'HostKeyAlias=sensecube', '-o', 'StrictHostKeyChecking=accept-new',
          '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15')
if (Test-Path $key) { $opts = @('-i', $key) + $opts }

$remote = @'
echo "time      $(date '+%F %T %Z')   up $(uptime -p | sed 's/^up //')"
echo "network   $(nmcli -t -f NAME,DEVICE con show --active | grep wlan0 | cut -d: -f1)  $(ip -4 -br addr show wlan0 | awk '{print $3}')  signal $(nmcli -t -f IN-USE,SIGNAL dev wifi | awk -F: '$1=="*"{print $2"%"}')"
echo "tailscale $(tailscale ip -4 2>/dev/null)"
for s in sensecube-logger sensecube-photo.timer wifi-watchdog.timer tailscaled; do printf 'service   %-22s %s\n' $s "$(systemctl is-active $s)"; done
echo "power     $(vcgencmd get_throttled)   (0x0 = never under-voltage)"
echo "disk      $(df -h / | awk 'NR==2{print $3" used of "$2" ("$5")"}')"
f=$(ls -1 ~/sensecube/data/*.csv | grep -v -- -old- | tail -1)
echo "csv       $f   $(($(wc -l < "$f") - 1)) rows"
python3 - "$f" <<'PY'
import csv, sys
rows = list(csv.reader(open(sys.argv[1])))
head, last = rows[0], rows[-1]
empty = [h for h, v in zip(head, last) if v == ""]
print("last row  " + last[0])
print("empty     %d of %d columns: %s" % (len(empty), len(head), " ".join(empty) or "-"))
PY
'@
# Sent base64-encoded: PowerShell 5.1 mangles quotes in native arguments and adds a BOM when piping.
$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(($remote -replace "`r", '') + "`n"))
& ssh.exe @opts sensecube@sensecube "echo $b64 | base64 -d | bash"
if ($LASTEXITCODE -ne 0) { Write-Host 'Pi not reachable. Is Tailscale connected on this PC? Try: tailscale ping sensecube' -ForegroundColor Yellow }
