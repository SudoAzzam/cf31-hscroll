# cf31-hscroll

Horizontal scrolling on Linux for the **Interlink touchpad** in the **Panasonic Toughbook CF-31**.

## The problem

The CF-31 touchpad (PNP id `IEI0001`, made by Interlink Electronics) has no Linux driver. The kernel falls back to
the generic PS/2 driver and shows it as an `ImPS/2 Generic Wheel Mouse`. Because of that:

- it is a mouse to Linux, not a touchpad, so desktop touchpad settings (two-finger scroll and so on) do nothing;
- the pad does its own **edge scrolling** in firmware and sends it as a mouse wheel;
- the ImPS/2 protocol has only a vertical wheel, so sliding along **either** edge scrolls up and down.
  Sideways scrolling is impossible out of the box.

Forcing the newer ImExPS/2 protocol (which has a horizontal wheel) does not help: the pad does not support it and
drops back to plain PS/2, losing the wheel completely.

## How this fixes it

Recording the raw events shows the two scroll edges are not identical:

| Where you slide | Event sent | Step size |
|---|---|---|
| Right edge, up/down | `REL_WHEEL` | ±1 |
| Bottom edge, left/right | `REL_WHEEL` | ±2 |

The step size depends on the edge, not on how fast you move. `cf31-hscroll` is a small daemon that:

1. finds the pad by its firmware id (`IEI0001`);
2. grabs it, so nothing else reads it directly;
3. re-sends every event through a virtual mouse (`uinput`), except wheel steps of ±2, which become
   horizontal scroll (`REL_HWHEEL`).

Result: the right edge scrolls up/down, the bottom edge scrolls left/right, and pointer movement and buttons work as
before. Two-finger gestures are still not possible: the pad does not report a second finger at all.

## Install

Needs Python 3 with `python3-evdev` and systemd.

```sh
# Fedora
sudo dnf install python3-evdev
# Debian / Ubuntu
sudo apt install python3-evdev

git clone https://github.com/SudoAzzam/cf31-hscroll.git
cd cf31-hscroll
sudo ./install.sh
```

This installs `/usr/local/bin/cf31-hscroll` and `cf31-hscroll.service` (enabled, starts at boot).

Remove it with `sudo ./uninstall.sh`.

## Try it before installing

```sh
sudo python3 -I ./cf31-hscroll.py --seconds 30
```

The pad goes back to normal when it stops.

## Options

Add them to `ExecStart=` in the service (`sudo systemctl edit --full cf31-hscroll`):

| Option | Meaning |
|---|---|
| `--flip` | Reverse the sideways direction |
| `--device /dev/input/eventN` | Use this event device instead of searching for `IEI0001` |
| `--threshold N` | Wheel steps of at least N become horizontal (default 2) |
| `--verbose` | Log every converted step (`journalctl -u cf31-hscroll -f`) |

## Is my pad supported?

```sh
grep IEI0001 /sys/bus/serio/devices/serio*/firmware_id
```

Tested on a **CF-31** (Fedora 45, kernel 7.3). Other Toughbooks with an Interlink pad (CF-19, CF-52, CF-53, ...)
may behave the same but are untested. To check what your pad sends, stop the service and record a few strokes along
each edge:

```sh
sudo systemctl stop cf31-hscroll
sudo python3 -I tools/record-events.py
```

If the bottom and right edges send different `REL_WHEEL` step sizes, this will work (adjust `--threshold` if needed).
Reports for other models are welcome.

## Troubleshooting

- **Nothing changed:** `systemctl status cf31-hscroll` and `journalctl -u cf31-hscroll`.
- **Pad dead or stuck:** `sudo systemctl stop cf31-hscroll` gives the pad back to the system immediately.
- **After suspend/resume** the daemon waits for the pad to come back and grabs it again by itself.

## License

MIT
