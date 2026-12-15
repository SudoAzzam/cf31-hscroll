#!/usr/bin/python3 -I
"""Draw docs/demo.gif: a touchpad diagram showing edge scrolling.

Right edge (blue)  -> wheel +-1 -> the window scrolls up/down.
Bottom edge (orange) -> wheel +-2 -> cf31-hscroll turns it into sideways scrolling.

Usage: python3 docs/make-demo-gif.py [out.gif]   (needs Pillow)
"""
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 380          # output size
S = int(os.environ.get("DEMO_SCALE", "2"))  # supersampling factor
FPS = 25
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo.gif")

BG = (24, 27, 33)
PAD = (44, 49, 58)
PAD_EDGE = (78, 86, 100)
TEXT = (230, 233, 238)
MUTED = (150, 158, 170)
BLUE = (76, 141, 255)
ORANGE = (255, 159, 67)
PANEL = (245, 246, 248)
CHROME = (215, 219, 226)


def font(size, bold=False):
    names = ["Noto Sans:bold" if bold else "Noto Sans", "Liberation Sans:bold" if bold else "Liberation Sans",
             "DejaVu Sans:bold" if bold else "DejaVu Sans"]
    for n in names:
        try:
            path = subprocess.run(["fc-match", "-f", "%{file}", n], capture_output=True, text=True).stdout.strip()
            if path:
                f = ImageFont.truetype(path, size * S)
                if bold:
                    try:
                        f.set_variation_by_name("Bold")
                    except Exception:
                        pass
                return f
        except Exception:
            continue
    return ImageFont.load_default(size * S)


F_TITLE = font(22, bold=True)
F_LABEL = font(15, bold=True)
F_SMALL = font(13)
F_CAP = font(16, bold=True)


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


# ---- layout (in output pixels; scaled by S when drawing) ----
PX0, PY0, PX1, PY1 = 40, 70, 320, 290          # touchpad
STRIP = 30                                       # edge strip width
RX0, RX1 = PX1 - STRIP, PX1                      # right strip
BY0, BY1 = PY1 - STRIP, PY1                      # bottom strip
VX0, VY0, VX1, VY1 = 380, 70, 680, 290           # window viewport (incl. title bar)
TITLEBAR = 24
CW, CH = 600, 440                                # content size (bigger than the viewport)

# ---- timeline: (seconds, phase, finger from, finger to, scroll delta) ----
# finger positions are 0..1 along the strip; scroll is in content pixels.
SEG = [
    (0.6, "idle-v", None),
    (1.0, "v", (0.5, 0.82)),
    (1.6, "v", (0.82, 0.18)),
    (1.0, "v", (0.18, 0.5)),
    (0.8, "idle-h", None),
    (1.0, "h", (0.5, 0.82)),
    (1.6, "h", (0.82, 0.18)),
    (1.0, "h", (0.18, 0.5)),
    (0.6, "idle-end", None),
]
SCROLL_PER_UNIT = 230   # content pixels per full strip length


def content_tile():
    """The scrolling content: a wide, tall page of coloured blocks and text lines."""
    img = Image.new("RGB", (CW * S, CH * S), PANEL)
    d = ImageDraw.Draw(img)
    palette = [(255, 205, 150), (160, 200, 255), (180, 230, 190), (240, 180, 210), (210, 200, 250), (255, 230, 150)]
    k = 0
    for row in range(5):
        for col in range(6):
            x = 16 + col * 98
            y = 16 + row * 86
            c = palette[(row * 2 + col) % len(palette)]
            d.rounded_rectangle([x * S, y * S, (x + 84) * S, (y + 46) * S], radius=8 * S, fill=c)
            for i in range(2):
                w = 84 - 18 * ((k + i) % 3)
                d.rounded_rectangle([x * S, (y + 54 + i * 10) * S, (x + w) * S, (y + 59 + i * 10) * S],
                                    radius=3 * S, fill=(200, 205, 214))
            k += 1
    return img


CONTENT = content_tile()
VIEW_W = VX1 - VX0
VIEW_H = VY1 - VY0 - TITLEBAR
OX0 = (CW - VIEW_W) / 2      # start in the middle so it can scroll every way
OY0 = (CH - VIEW_H) / 2


def state_at(t):
    """finger (mode, pos or None, alpha), scroll offset (ox, oy), active strip, caption."""
    ox, oy = OX0, OY0
    acc = 0.0
    mode, pos, alpha = None, None, 0.0
    for dur, phase, path in SEG:
        if t < acc + dur:
            u = (t - acc) / dur
            if phase == "idle-v":
                mode, pos, alpha = "v", 0.5, ease(u / 0.6)
            elif phase == "idle-h":
                # lift from the right strip, land on the bottom strip
                if u < 0.5:
                    mode, pos, alpha = "v", 0.5, 1 - ease(u * 2)
                else:
                    mode, pos, alpha = "h", 0.5, ease((u - 0.5) * 2)
            elif phase == "idle-end":
                mode, pos, alpha = "h", 0.5, 1 - ease(u)
            else:
                a, b = path
                p = lerp(a, b, ease(u))
                mode, pos, alpha = phase, p, 1.0
                if phase == "v":
                    oy += (p - a) * SCROLL_PER_UNIT
                else:
                    ox += (p - a) * SCROLL_PER_UNIT
            return mode, pos, alpha, ox, oy
        if path:
            a, b = path
            if phase == "v":
                oy += (b - a) * SCROLL_PER_UNIT
            else:
                ox += (b - a) * SCROLL_PER_UNIT
        acc += dur
    return "h", 0.5, 0.0, ox, oy


TOTAL = sum(s[0] for s in SEG)


def finger_xy(mode, pos):
    if mode == "v":
        # pos 0 = top, 1 = bottom of the right strip (stop above the corner)
        return (RX0 + RX1) / 2, lerp(PY0 + 22, BY0 - 8, pos)
    # pos 0 = left, 1 = right of the bottom strip (stop left of the corner)
    return lerp(PX0 + 22, RX0 - 8, pos), (BY0 + BY1) / 2


def r(*v):
    return [x * S for x in v]


def frame(t, prev_pos):
    return render(t).resize((W, H), Image.LANCZOS)


def render(t):
    """One frame at S times the output size (used by make-social-preview.py)."""
    mode, pos, alpha, ox, oy = state_at(t)
    img = Image.new("RGB", (W * S, H * S), BG)
    d = ImageDraw.Draw(img)

    d.text((W * S // 2, 34 * S), "cf31-hscroll: edge scrolling on the Interlink touchpad", fill=TEXT,
           font=F_TITLE, anchor="mm")

    # touchpad body
    d.rounded_rectangle(r(PX0, PY0, PX1, PY1), radius=18 * S, fill=PAD, outline=PAD_EDGE, width=2 * S)
    v_on = mode == "v" and alpha > 0.05
    h_on = mode == "h" and alpha > 0.05
    vcol = mix(mix(PAD, BLUE, 0.35), BLUE, alpha if v_on else 0.0)
    hcol = mix(mix(PAD, ORANGE, 0.35), ORANGE, alpha if h_on else 0.0)
    d.rounded_rectangle(r(RX0 + 4, PY0 + 10, RX1 - 6, BY0 - 2), radius=10 * S, fill=vcol)
    d.rounded_rectangle(r(PX0 + 10, BY0 + 4, RX0 - 2, BY1 - 6), radius=10 * S, fill=hcol)
    # arrows in the strips
    cx = (RX0 + RX1 - 2) / 2
    for y, sgn in ((PY0 + 30, -1), (BY0 - 22, 1)):
        d.polygon([(cx * S, (y + 8 * sgn) * S), ((cx - 6) * S, (y - 2 * sgn) * S), ((cx + 6) * S, (y - 2 * sgn) * S)],
                  fill=TEXT if v_on else MUTED)
    cy = (BY0 + BY1 - 2) / 2
    for x, sgn in ((PX0 + 30, -1), (RX0 - 22, 1)):
        d.polygon([((x + 8 * sgn) * S, cy * S), ((x - 2 * sgn) * S, (cy - 6) * S), ((x - 2 * sgn) * S, (cy + 6) * S)],
                  fill=TEXT if h_on else MUTED)
    d.text(((PX0 + RX0) / 2 * S, (PY0 + BY0) / 2 * S - 12 * S), "touchpad", fill=MUTED, font=F_LABEL, anchor="mm")
    d.text(((PX0 + RX0) / 2 * S, (PY0 + BY0) / 2 * S + 10 * S), "middle = pointer", fill=MUTED, font=F_SMALL,
           anchor="mm")

    # finger (soft shadow + dot), drawn on its own layer for alpha
    if alpha > 0.01 and pos is not None:
        fx, fy = finger_xy(mode, pos)
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.ellipse(r(fx - 17, fy - 14, fx + 17, fy + 20), fill=(0, 0, 0, int(110 * alpha)))
        layer = layer.filter(ImageFilter.GaussianBlur(6 * S))
        ld = ImageDraw.Draw(layer)
        ld.ellipse(r(fx - 15, fy - 15, fx + 15, fy + 15), fill=(255, 255, 255, int(235 * alpha)))
        ld.ellipse(r(fx - 15, fy - 15, fx + 15, fy + 15), outline=(200, 205, 214, int(255 * alpha)), width=2 * S)
        img.paste(layer, (0, 0), layer)
        d = ImageDraw.Draw(img)

    # window
    d.rounded_rectangle(r(VX0, VY0, VX1, VY1), radius=10 * S, fill=PANEL, outline=PAD_EDGE, width=2 * S)
    d.rounded_rectangle(r(VX0, VY0, VX1, VY0 + TITLEBAR), radius=10 * S, fill=CHROME)
    d.rectangle(r(VX0, VY0 + TITLEBAR - 10, VX1, VY0 + TITLEBAR), fill=CHROME)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse(r(VX0 + 12 + i * 16, VY0 + 7, VX0 + 22 + i * 16, VY0 + 17), fill=c)
    crop = CONTENT.crop((int(ox * S), int(oy * S), int((ox + VIEW_W) * S), int((oy + VIEW_H) * S)))
    mask = Image.new("L", crop.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, crop.size[0] - 1, crop.size[1] - 1], radius=8 * S, fill=255)
    ImageDraw.Draw(mask).rectangle([0, 0, crop.size[0], 10 * S], fill=255)
    img.paste(crop, (VX0 * S, (VY0 + TITLEBAR) * S), mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(r(VX0, VY0, VX1, VY1), radius=10 * S, outline=PAD_EDGE, width=2 * S)
    # scrollbars
    sb = 6
    vy0 = VY0 + TITLEBAR + 4
    vlen = VIEW_H - 14
    th = vlen * VIEW_H / CH
    ty = vy0 + (vlen - th) * (oy / (CH - VIEW_H))
    d.rounded_rectangle(r(VX1 - sb - 4, ty, VX1 - 4, ty + th), radius=3 * S, fill=BLUE if v_on else (170, 176, 186))
    hx0 = VX0 + 4
    hlen = VIEW_W - 14
    tw = hlen * VIEW_W / CW
    tx = hx0 + (hlen - tw) * (ox / (CW - VIEW_W))
    d.rounded_rectangle(r(tx, VY1 - sb - 4, tx + tw, VY1 - 4), radius=3 * S, fill=ORANGE if h_on else (170, 176, 186))

    # caption
    if mode == "v":
        cap, col = "Right edge sends wheel ±1:  scrolls up / down", BLUE
    else:
        cap, col = "Bottom edge sends wheel ±2:  cf31-hscroll scrolls left / right", ORANGE
    capc = mix(BG, col, max(alpha, 0.0))
    d.text((W * S // 2, 330 * S), cap, fill=capc, font=F_CAP, anchor="mm")
    d.text((W * S // 2, 356 * S), "Panasonic Toughbook CF-31 / CF-19  ·  Linux + Windows", fill=MUTED,
           font=F_SMALL, anchor="mm")
    return img


def main():
    n = int(TOTAL * FPS)
    frames = [frame(i / FPS, None) for i in range(n)]
    # one shared palette for every frame (no colour flicker between frames)
    sample = Image.new("RGB", (W, H * 4))
    for k, i in enumerate((0, n // 4, n // 2, 3 * n // 4)):
        sample.paste(frames[i], (0, H * k))
    pal = sample.quantize(colors=96, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(OUT, save_all=True, append_images=q[1:], duration=int(1000 / FPS), loop=0, optimize=True,
              disposal=1)
    print(f"wrote {OUT}: {n} frames, {os.path.getsize(OUT) // 1024} KB")


if __name__ == "__main__":
    main()
