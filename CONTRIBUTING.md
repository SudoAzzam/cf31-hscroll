# Contributing

The most useful contribution is a **report from a Toughbook model that is not confirmed yet**: whether it has the
Interlink pad, what its scroll edges send, and whether cf31-hscroll works on it. Each report goes into the
[model table](README.md#toughbook-models). Windows reports from a CF-31 are wanted too: the Windows version has not
been run on real hardware yet.

Reports go in a [new issue](https://github.com/SudoAzzam/cf31-hscroll/issues/new) titled with your model, for example
`Model report: CF-19 mk8 (Linux)`.

## 1. Find your exact model

The mark (mk) matters: the CF-19 changed touchpads between marks.

- Linux: `cat /sys/class/dmi/id/product_name /sys/class/dmi/id/product_version`
- Windows (PowerShell): `Get-CimInstance Win32_ComputerSystemProduct | Select-Object Name, Version` (or the label under the laptop)

Leave out the serial number: it is not needed.

## 2. Check the touchpad's hardware id

- Linux: `grep . /sys/bus/serio/devices/serio*/firmware_id`
- Windows: Device Manager → Mice and other pointing devices → the PS/2 mouse or touchpad → Properties → Details →
  Hardware Ids

`IEI0001` means it is the Interlink VersaPad and this program is meant for it. Anything else (`SYN...` = Synaptics,
`ALP...` = Alps, `PANA...`, ...) means another touchpad: a report saying so still helps fill in the table.

## 3. Record what each edge sends

Only needed for `IEI0001` pads. Slide **one finger** slowly, then fast, along each edge, with a pause between strokes.

Linux (stop the service first if it is installed):

```sh
sudo systemctl stop cf31-hscroll
sudo python3 -I linux/tools/record-events.py      # 10 seconds; add a device and seconds to change
sudo systemctl start cf31-hscroll
```

Windows: run `cf31-hscroll.exe`, open **Show wheel log** from its tray icon, then slide along the edges.

Note the wheel step for each edge. On a CF-31 the right edge gives `1` (Windows `±120`) and the bottom edge `2`
(Windows `±240`), whatever the speed. Some pads may also scroll on the top or left edge: record those too.

## 4. Try the program

Install it as the README says (or run it for 30 seconds: `sudo python3 -I linux/cf31-hscroll.py --seconds 30`) and
check:

- bottom edge scrolls sideways, and in the right direction (if backwards, try `--flip` / *Reverse sideways direction*);
- right edge still scrolls up and down;
- pointer, clicks and tapping work as before;
- (Linux) it keeps working after suspend and resume.

## 5. Send the report

Copy this into the issue and fill it in:

```text
Model:            (e.g. CF-19 mk8, from step 1)
OS:               (e.g. Fedora 45 / Ubuntu 24.04 / Windows 11 23H2)
Hardware id:      (e.g. ACPI\IEI0001 or the firmware_id line)
Panasonic touchpad driver installed (Windows only)?  yes / no
Right edge step:  (e.g. 1 / ±120)
Bottom edge step: (e.g. 2 / ±240)
Other edges:      (top / left, if they scroll)
Does it depend on speed?  yes / no
cf31-hscroll result:      works / wrong direction / does not work
Notes:
```

Paste the recorder output or a few lines of the wheel log if anything looks odd.

## Code changes

Pull requests are welcome. Please keep to how the project is built:

- **Linux**: Python 3 standard library plus `python3-evdev` only. Test with `--seconds 30` before installing.
- **Windows**: must build with the C# compiler that ships with Windows (`windows/build.cmd`), which means
  **C# 5** (no string interpolation, `?.`, `=>` members, `nameof`, ...) and .NET Framework 4 only. A quick check
  without Windows: `mcs -langversion:5 -target:winexe -r:System.Windows.Forms.dll -r:System.Drawing.dll windows/cf31-hscroll.cs`
  (Mono).
- Keep the two versions doing the same thing: the same step-size rule and the same direction.
- **Model table**: mark a model *Tested* only with a real report, and link a source (an issue or a Panasonic page)
  for any other claim.
- The demo GIF and social preview are generated: change `docs/make-demo-gif.py` or `docs/make-social-preview.py`
  and run them, instead of editing the images.

By contributing you agree that your contribution is licensed under the [MIT License](LICENSE).
