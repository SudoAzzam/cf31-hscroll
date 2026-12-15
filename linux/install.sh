#!/bin/sh
# Install cf31-hscroll as a system service. Run as root: sudo ./install.sh
set -eu
cd "$(dirname "$0")"

if [ "$(id -u)" -ne 0 ]; then
    echo "run as root: sudo ./install.sh" >&2
    exit 1
fi

if ! python3 -c 'import evdev' 2>/dev/null; then
    echo "python3-evdev is missing. Install it first:" >&2
    echo "  Fedora: dnf install python3-evdev    Debian/Ubuntu: apt install python3-evdev" >&2
    exit 1
fi

if ! grep -qs IEI0001 /sys/bus/serio/devices/serio*/firmware_id; then
    echo "warning: no Interlink (IEI0001) touchpad found; installing anyway" >&2
fi

install -o root -g root -m 755 cf31-hscroll.py /usr/local/bin/cf31-hscroll
install -o root -g root -m 644 cf31-hscroll.service /etc/systemd/system/cf31-hscroll.service
command -v restorecon >/dev/null && restorecon /usr/local/bin/cf31-hscroll /etc/systemd/system/cf31-hscroll.service || true
systemctl daemon-reload
systemctl enable cf31-hscroll.service
systemctl restart cf31-hscroll.service
systemctl --no-pager --lines=3 status cf31-hscroll.service || true
echo "installed: slide along the bottom edge of the pad to scroll sideways"
