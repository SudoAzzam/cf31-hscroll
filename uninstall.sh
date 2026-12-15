#!/bin/sh
# Remove cf31-hscroll. Run as root: sudo ./uninstall.sh
set -eu

if [ "$(id -u)" -ne 0 ]; then
    echo "run as root: sudo ./uninstall.sh" >&2
    exit 1
fi

systemctl disable --now cf31-hscroll.service 2>/dev/null || true
rm -f /etc/systemd/system/cf31-hscroll.service /usr/local/bin/cf31-hscroll
systemctl daemon-reload
echo "removed: the touchpad is back to plain vertical edge scrolling"
