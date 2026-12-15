#!/usr/bin/python3 -I
"""cf31-hscroll: horizontal scrolling for Interlink (IEI0001) touchpads.

Panasonic Toughbook CF-31 touchpads (PNP id IEI0001) have no Linux driver.
The kernel runs them as an "ImPS/2 Generic Wheel Mouse", and the pad does
single-finger edge scrolling in its own firmware. Both scroll edges arrive as
the same vertical wheel (REL_WHEEL), so sideways scrolling is lost.

They differ in step size, though:
    right edge  -> REL_WHEEL +-1   (vertical scroll)
    bottom edge -> REL_WHEEL +-2   (meant to be horizontal)

This daemon grabs the pad, re-sends every event through a virtual mouse
(uinput), and turns +-2 wheel steps into horizontal scroll (REL_HWHEEL).

Needs root (the pad's event device and /dev/uinput) and python3-evdev.
"""
import argparse
import glob
import os
import select
import sys
import time

import evdev
from evdev import ecodes as e

FIRMWARE_IDS = ("IEI0001",)
NAME = "Interlink Touchpad (cf31-hscroll)"


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--device", help="event device of the pad (default: find the IEI0001 pad)")
    ap.add_argument("--flip", action="store_true", help="reverse the horizontal direction")
    ap.add_argument("--threshold", type=int, default=2,
                    help="wheel steps of at least this size become horizontal (default 2)")
    ap.add_argument("--seconds", type=float, default=0, help="stop after N seconds (testing)")
    ap.add_argument("--verbose", action="store_true", help="log every converted step")
    return ap.parse_args()


def find_pad():
    """Event device of the first PS/2 port whose firmware id is an Interlink pad."""
    for serio in sorted(glob.glob("/sys/bus/serio/devices/serio*")):
        try:
            with open(os.path.join(serio, "firmware_id")) as f:
                fw = f.read()
        except OSError:
            continue
        if any(i in fw for i in FIRMWARE_IDS):
            events = glob.glob(os.path.join(serio, "input", "input*", "event*"))
            if events:
                return "/dev/input/" + os.path.basename(events[0])
    return None


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def main():
    args = parse_args()
    # Finger moving left along the bottom edge sends +2. Finger moving up the
    # right edge sends +1 (= wheel up), so "left" should be scroll left, which
    # is a negative REL_HWHEEL.
    hsign = 1 if args.flip else -1
    deadline = time.monotonic() + args.seconds if args.seconds else None

    def time_left():
        return None if deadline is None else deadline - time.monotonic()

    def run_once():
        path = args.device or find_pad()
        if not path:
            raise FileNotFoundError("no Interlink (IEI0001) touchpad found")
        pad = evdev.InputDevice(path)
        caps = {
            e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT, e.BTN_MIDDLE],
            e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL, e.REL_HWHEEL],
        }
        ui = evdev.UInput(caps, name=NAME, bustype=e.BUS_I8042,
                          vendor=pad.info.vendor, product=pad.info.product)
        pad.grab()
        log(f"grabbed {path} ({pad.name}) -> {NAME}")
        try:
            while True:
                t = time_left()
                if t is not None and t <= 0:
                    return True
                r, _, _ = select.select([pad.fd], [], [], t)
                if not r:
                    continue
                for ev in pad.read():
                    if (ev.type == e.EV_REL and ev.code == e.REL_WHEEL
                            and abs(ev.value) >= args.threshold):
                        step = hsign * (1 if ev.value > 0 else -1)
                        ui.write(e.EV_REL, e.REL_HWHEEL, step)
                        if args.verbose:
                            log(f"wheel {ev.value:+d} -> hwheel {step:+d}")
                    elif ev.type in (e.EV_KEY, e.EV_REL, e.EV_SYN):
                        ui.write(ev.type, ev.code, ev.value)
        finally:
            try:
                pad.ungrab()
            except OSError:
                pass
            ui.close()
            pad.close()

    while True:
        try:
            if run_once():
                return 0
        except OSError as err:
            # Pad gone (suspend/resume, psmouse protocol change): wait for it.
            log(f"pad unavailable: {err}; retrying in 2 s")
            t = time_left()
            if t is not None and t <= 0:
                return 0
            time.sleep(2)


if __name__ == "__main__":
    sys.exit(main())
