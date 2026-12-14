#!/bin/bash
# Stores your UTORid and password in the UofT Wi-Fi profile. Nothing is echoed or logged.
set -e
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
read -r -p "UTORid: " u
read -r -s -p "UTORid password: " p; echo
read -r -s -p "Password again: " p2; echo
[ "$p" = "$p2" ] || { echo "Passwords differ, nothing saved."; exit 1; }
nmcli con mod UofT 802-1x.identity "$u" 802-1x.password "$p" 802-1x.password-flags 0
unset p p2
echo "Saved for UTORid $u. Run "sudo nmcli con up UofT" to switch now, or reboot."
