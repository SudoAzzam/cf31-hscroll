#!/usr/bin/python3 -I
"""Record raw events from a touchpad for a few seconds (to check what it sends).

Usage: sudo ./tools/record-events.py [device] [seconds]
Default device: the Interlink (IEI0001) pad. Stop cf31-hscroll first
(sudo systemctl stop cf31-hscroll), or it will hold the pad.

Each stroke is printed on one line. Edge scrolling shows up as REL_WHEEL;
compare the step size of each edge (CF-31: right = 1, bottom = 2).
"""
import glob
import os
import select
import sys
import time

import evdev
from evdev import ecodes as e


def find_pad():
    for serio in sorted(glob.glob("/sys/bus/serio/devices/serio*")):
        try:
            fw = open(os.path.join(serio, "firmware_id")).read()
        except OSError:
            continue
        if "IEI0001" in fw:
            ev = glob.glob(os.path.join(serio, "input", "input*", "event*"))
            if ev:
                return "/dev/input/" + os.path.basename(ev[0])
    return None


path = sys.argv[1] if len(sys.argv) > 1 else find_pad()
secs = float(sys.argv[2]) if len(sys.argv) > 2 else 10
if not path:
    sys.exit("no IEI0001 touchpad found; pass the event device")
dev = evdev.InputDevice(path)
print(f"recording {path} ({dev.name}) for {secs:g} s ...", flush=True)

start = last = time.monotonic()
stroke = []
while (left := secs - (time.monotonic() - start)) > 0:
    if not select.select([dev.fd], [], [], left)[0]:
        break
    ev = dev.read_one()
    if ev is None or ev.type not in (e.EV_REL, e.EV_KEY):
        continue
    now = time.monotonic()
    if stroke and now - last > 0.15:
        print(" ".join(stroke))
        stroke = []
    last = now
    name = e.bytype[ev.type].get(ev.code, ev.code)
    if isinstance(name, list):
        name = name[0]
    stroke.append(f"{name}={ev.value}")
if stroke:
    print(" ".join(stroke))
