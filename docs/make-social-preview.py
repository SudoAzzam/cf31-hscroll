#!/usr/bin/python3 -I
"""Draw docs/social-preview.png (1280x640), the GitHub social preview image.

Reuses the touchpad diagram from make-demo-gif.py (one frame, finger on the
bottom edge, rendered at high resolution).
Usage: python3 docs/make-social-preview.py [out.png]   (needs Pillow)
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["DEMO_SCALE"] = "4"
spec = importlib.util.spec_from_file_location("demo", os.path.join(HERE, "make-demo-gif.py"))
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)
Image, ImageDraw = demo.Image, demo.ImageDraw

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "social-preview.png")
W, H = 1280, 640
SS = 2  # supersampling for this canvas's own text


def font(size, bold=False):
    f = demo.font(1, bold)  # resolves the font file
    return demo.ImageFont.truetype(f.path, size * SS) if hasattr(f, "path") else f


def main():
    canvas = Image.new("RGB", (W * SS, H * SS), demo.BG)
    d = ImageDraw.Draw(canvas)

    title = font(68, bold=True)
    try:
        title.set_variation_by_name("Bold")
    except Exception:
        pass
    sub = font(28)
    small = font(22)

    d.text((W * SS // 2, 78 * SS), "cf31-hscroll", fill=demo.TEXT, font=title, anchor="mm")
    d.text((W * SS // 2, 142 * SS), "Sideways scrolling for the Interlink touchpad in Panasonic Toughbooks",
           fill=demo.MUTED, font=sub, anchor="mm")

    # diagram: one frame with the finger on the bottom edge, cropped to the pad + window
    t = 0.6 + 1.0 + 1.6 + 1.0 + 0.8 + 1.0 + 0.55
    big = demo.render(t)
    s = demo.S
    crop = big.crop((20 * s, 60 * s, 700 * s, 300 * s))
    target_w = 940
    target_h = round(crop.size[1] * target_w / crop.size[0])
    crop = crop.resize((target_w * SS, target_h * SS), Image.LANCZOS)
    canvas.paste(crop, ((W - target_w) // 2 * SS, 178 * SS))

    y = 178 + target_h + 42
    tag = font(30, bold=True)
    d.text(((W // 2 - 24) * SS, y * SS), "Right edge: up / down", fill=demo.BLUE, font=tag, anchor="rm")
    d.text(((W // 2 + 24) * SS, y * SS), "Bottom edge: left / right", fill=demo.ORANGE, font=tag, anchor="lm")
    d.text((W * SS // 2, (H - 34) * SS), "CF-31 · CF-19  ·  Linux + Windows  ·  github.com/SudoAzzam/cf31-hscroll",
           fill=demo.MUTED, font=small, anchor="mm")

    canvas.resize((W, H), Image.LANCZOS).save(OUT, optimize=True)
    print(f"wrote {OUT}: {W}x{H}, {os.path.getsize(OUT) // 1024} KB")


if __name__ == "__main__":
    main()
