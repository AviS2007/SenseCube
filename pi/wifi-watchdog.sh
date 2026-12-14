#!/bin/sh
# SenseCube Wi-Fi watchdog. Run once a minute by wifi-watchdog.timer (as root).
#
# The Pi Zero 2 W's Wi-Fi chip can lock up (seen twice on 2026-12-08) and never
# rejoin, while the Pi itself keeps running. This brings it back without anyone
# pulling the plug:
#   fail 3, then every 10 : reconnect to the best known network in range
#   fail 6, then every 30 : reload the Wi-Fi driver
#   fail 10+              : clean reboot, at most once an hour, and only if the
#                           chip sees no networks at all (a dead chip)
# If other networks are visible but none of ours is, ours are simply out of
# range or off (hotspot laptop away): do nothing and keep logging.
#
# 2026-12-14: knows two networks now. UofT (WPA2-Enterprise) is preferred,
# the OT2-Uplink hotspot is the fallback. Each entry is "connection:SSID",
# best first.

KNOWN="UofT:UofT OT2-Uplink:OT2-Uplink"
STATE=/run/wifi-watchdog.fails
STAMP=/var/lib/wifi-watchdog.lastreboot
log() { logger -t wifi-watchdog "$*"; }

GW=$(ip route | awk '/^default/ {print $3; exit}')
# The Windows hotspot does not answer ping, so ask for an ARP reply instead:
# any live Wi-Fi link answers that, on the hotspot and on UofT.
if [ -n "$GW" ] && arping -q -c 2 -w 4 -I wlan0 "$GW" >/dev/null 2>&1; then
    [ -s "$STATE" ] && log "link is back after $(cat "$STATE") failed checks ($(nmcli -t -f NAME con show --active | grep -vxE 'lo|tailscale0' | head -1))"
    rm -f "$STATE"
    exit 0
fi

N=$(( $(cat "$STATE" 2>/dev/null || echo 0) + 1 ))
echo "$N" > "$STATE"

SSIDS=$(nmcli -t -f SSID dev wifi list --rescan yes 2>/dev/null)
SEEN=$(printf '%s\n' "$SSIDS" | grep -c .)
INRANGE=""
for k in $KNOWN; do
    printf '%s\n' "$SSIDS" | grep -qxF "${k#*:}" && INRANGE="$INRANGE ${k%%:*}"
done
log "no reply from ${GW:-gateway} (check $N): $SEEN networks visible, ours in range:${INRANGE:- none}"

if [ "$SEEN" -gt 0 ] && [ -z "$INRANGE" ]; then
    exit 0                      # none of our networks around; the chip is fine
fi

if [ "$N" -eq 3 ] || { [ "$N" -gt 3 ] && [ $(( (N - 3) % 10 )) -eq 0 ]; }; then
    for c in $INRANGE; do
        log "reconnecting to $c"
        nmcli con up "$c" >/dev/null 2>&1 && break
    done
fi
if [ "$N" -eq 6 ] || { [ "$N" -gt 6 ] && [ $(( (N - 6) % 30 )) -eq 0 ]; }; then
    log "reloading the Wi-Fi driver"
    modprobe -r brcmfmac_wcc brcmfmac 2>/dev/null
    sleep 2
    modprobe brcmfmac
fi

if [ "$N" -ge 10 ] && [ "$SEEN" -eq 0 ]; then
    NOW=$(date +%s)
    LAST=$(cat "$STAMP" 2>/dev/null || echo 0)
    if [ $(( NOW - LAST )) -gt 3600 ]; then
        echo "$NOW" > "$STAMP"
        log "Wi-Fi chip sees nothing after $N checks: clean reboot"
        systemctl stop sensecube-logger
        sync
        systemctl reboot
    fi
fi
exit 0
