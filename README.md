# cf31-hscroll

[![Release](https://img.shields.io/github/v/release/SudoAzzam/cf31-hscroll)](https://github.com/SudoAzzam/cf31-hscroll/releases/latest) [![License](https://img.shields.io/github/license/SudoAzzam/cf31-hscroll)](LICENSE) [![Downloads](https://img.shields.io/github/downloads/SudoAzzam/cf31-hscroll/total)](https://github.com/SudoAzzam/cf31-hscroll/releases) [![Platforms](https://img.shields.io/badge/platform-Linux%20%7C%20Windows-informational)](#linux) [![Toughbook](https://img.shields.io/badge/Toughbook-CF--31%20%7C%20CF--19-orange)](#toughbook-models) [![Last commit](https://img.shields.io/github/last-commit/SudoAzzam/cf31-hscroll)](https://github.com/SudoAzzam/cf31-hscroll/commits/main)

Horizontal scrolling for the **Interlink VersaPad touchpad** in **Panasonic Toughbook CF-31 and CF-19** laptops, on
**Linux** and **Windows**. See [Toughbook models](#toughbook-models).

![Right edge scrolls up and down; bottom edge scrolls sideways with cf31-hscroll](docs/demo.gif)

## The problem

The CF-31 touchpad (PNP id `IEI0001`, made by Interlink Electronics) has no Linux driver, and on Windows without
Panasonic's own driver it runs as a plain PS/2 wheel mouse. In both cases:

- the system sees a mouse, not a touchpad, so touchpad settings (two-finger scroll and so on) do nothing;
- the pad does its own **edge scrolling** in firmware and sends it as a mouse wheel;
- the wheel protocol it speaks (ImPS/2) has only a vertical wheel, so sliding along **either** edge scrolls up and
  down. Sideways scrolling is impossible out of the box.

On Linux, forcing the newer ImExPS/2 protocol (which has a horizontal wheel) does not help: the pad does not support
it and drops back to plain PS/2, losing the wheel completely.

## How this fixes it

Recording the raw events shows the two scroll edges are not identical:

| Where you slide | Linux event | Windows wheel delta | Step |
|---|---|---|---|
| Right edge, up/down | `REL_WHEEL` ±1 | ±120 | 1 notch |
| Bottom edge, left/right | `REL_WHEEL` ±2 | ±240 | 2 notches |

The step size depends on the edge, not on how fast you move. cf31-hscroll lets 1-notch steps through as vertical
scrolling and turns 2-notch steps into **horizontal** scrolling. Pointer movement and buttons are untouched.

Two-finger gestures are still not possible: the pad does not report a second finger at all.

## Linux

A small daemon (`linux/cf31-hscroll.py`) finds the pad by its firmware id, grabs it, and re-sends every event through
a virtual mouse (`uinput`), changing ±2 wheel steps into `REL_HWHEEL`. Works on X11 and Wayland.

Needs Python 3 with `python3-evdev`, and systemd.

```sh
# Fedora
sudo dnf install python3-evdev
# Debian / Ubuntu
sudo apt install python3-evdev

git clone https://github.com/SudoAzzam/cf31-hscroll.git
cd cf31-hscroll/linux
sudo ./install.sh
```

This installs `/usr/local/bin/cf31-hscroll` and `cf31-hscroll.service` (enabled, starts at boot).
Remove it with `sudo ./uninstall.sh`.

Try it first without installing (the pad goes back to normal when it stops):

```sh
sudo python3 -I ./cf31-hscroll.py --seconds 30
```

Options (add them to `ExecStart=` with `sudo systemctl edit --full cf31-hscroll`):

| Option | Meaning |
|---|---|
| `--flip` | Reverse the sideways direction |
| `--device /dev/input/eventN` | Use this event device instead of searching for `IEI0001` |
| `--threshold N` | Wheel steps of at least N become horizontal (default 2) |
| `--verbose` | Log every converted step (`journalctl -u cf31-hscroll -f`) |

Troubleshooting:

- **Nothing changed:** `systemctl status cf31-hscroll` and `journalctl -u cf31-hscroll`.
- **Pad dead or stuck:** `sudo systemctl stop cf31-hscroll` gives the pad back to the system immediately.
- **After suspend/resume** the daemon waits for the pad to come back and grabs it again by itself.

## Windows

> **Status: builds, not yet run on real hardware.** The Linux version is tested on a CF-31. The Windows version
> compiles cleanly at C# 5 (the level of the compiler built into Windows) and follows the same measurements, but has
> not been run on a CF-31 under Windows yet. Reports are welcome ([how to report](CONTRIBUTING.md)).

A tray program (`windows/cf31-hscroll.cs`) watches the mouse wheel with a low-level mouse hook. 2-notch steps (±240)
are swallowed and sent again as horizontal scrolling (`WM_MOUSEHWHEEL`). No admin rights and no extra software are
needed: it is built with the C# compiler that ships with Windows 10 and 11 (.NET Framework 4).

**Quick way (prebuilt):** download `cf31-hscroll.exe` from the
[latest release](https://github.com/SudoAzzam/cf31-hscroll/releases/latest) and run it. It sits in the tray.
To start it at every sign-in, put it in the repo's `windows` folder and run `install.cmd` (it uses the exe as is).
The exe is not code-signed, so Windows SmartScreen may warn: More info → Run anyway. Check it against the
SHA-256 in the release if you like.

**Build it yourself:**

1. Download the repo (Code → Download ZIP) and unzip it.
2. Open the `windows` folder and double-click **`install.cmd`**.
   It builds `cf31-hscroll.exe`, copies it to `%LOCALAPPDATA%\Programs\cf31-hscroll`, starts it, and sets it to start
   at sign-in.

Remove it with **`uninstall.cmd`**.

Tray menu: **Reverse sideways direction** (remembered), **Pause**, **Show wheel log**, **Exit**.
Command-line options: `--flip`, `--threshold N` (notches, default 2).

**Check your pad first:** open **Show wheel log** and slide along each edge. The right edge should show ±120 and the
bottom edge ±240. If both show the same value, this cannot tell them apart on your pad.

Notes:

- **Panasonic's touchpad driver:** this is meant for the standard Windows PS/2 mouse driver. If Panasonic's own
  touchpad utility is installed, it may already scroll sideways, or report differently; check the wheel log.
- **Other mice:** the program cannot tell which device a wheel step came from. A normal mouse wheel sends one notch
  (±120) per step and is not affected, but spinning one very fast can occasionally send a 2-notch step, which would
  scroll sideways. Use **Pause** or `--threshold 3` if that bothers you.
- **Admin windows:** Windows does not let a normal program change input going to a program running as administrator,
  so sideways scrolling does not work there unless cf31-hscroll also runs as administrator.

## Is my pad supported?

Linux:

```sh
grep IEI0001 /sys/bus/serio/devices/serio*/firmware_id
```

Windows: Device Manager → Mice and other pointing devices → the PS/2 mouse → Details → Hardware Ids shows
`ACPI\IEI0001`.

### Toughbook models

Interlink's touchpad is the **VersaPad** (hardware id `IEI0001`). Panasonic put it in the CF-31 first and later in the
CF-19. Other Toughbooks use different touchpads (mostly Synaptics), which have proper drivers and do not need this.

| Model | Touchpad | This program |
|---|---|---|
| **CF-31** (Toughbook 31, all marks) | Interlink VersaPad `IEI0001` | **Tested** on a CF-31-6 (Linux) |
| **CF-19** (Toughbook 19, later marks, about 2012 on) | Interlink VersaPad `IEI0001` | Same pad, expected to work; untested |
| CF-53 (Toughbook 53) | Synaptics (Panasonic driver v16.x) | Not needed |
| CF-54 (Toughbook 54) | Synaptics `SYN0505` | Not needed |
| CF-30 | Fujitsu Component touchpad (reported) | Not applicable |
| Others (CF-18, CF-29, CF-52, CF-C2, CF-20, CF-33, FZ-...) | Not confirmed | Run the check above; if it finds `IEI0001`, try it |

Sources: Interlink's press release on the VersaPad in the Toughbook 19 (it was already in the Toughbook 31)
([pr.com](https://www.pr.com/press-release/440712)); Panasonic's "Interlink TouchPad Driver" for the CF-31
([Panasonic support 73664](https://global-pc-support.connect.panasonic.com/dldocs/73664)); Panasonic's CF-53 touchpad
driver v16.3.9 ([Panasonic support 73293](https://global-pc-support.connect.panasonic.com/dldocs/73293)); driver
database entries that list `ACPI\IEI0001` for CF-31 and CF-19 units and `ACPI\SYN0505` for the CF-54. Older marks of
the CF-19 may have a different pad: the hardware-id check is what counts.

Tested on a **CF-31** (Fedora 45, kernel 7.3). To check what your pad sends on Linux, stop the service and record a
few strokes along each edge:

```sh
sudo systemctl stop cf31-hscroll
sudo python3 -I linux/tools/record-events.py
```

If the bottom and right edges send different wheel step sizes, this will work (adjust `--threshold` if needed).
Reports for other models are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) for what to check and how to send it.

## Credits

- **[SudoAzzam](https://github.com/SudoAzzam)**: idea, testing on a real CF-31, owner.
- **Claude** (Opus 5.5, Anthropic's AI model, working in Claude Code): diagnosed the touchpad (raw event recordings
  that found the 1-step vs 2-step edges), wrote the Linux daemon, the Windows tray program, the scripts and this
  README. Credited as co-author on every commit.

## License

MIT
