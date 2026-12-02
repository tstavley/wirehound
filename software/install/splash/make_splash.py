#!/usr/bin/env python3
"""Draw the WireHound boot splash for Plymouth.

The Waveshare DSI panel is natively 800x480 landscape; the desktop turns it to portrait with
kanshi `transform 270`, but Plymouth draws on the raw panel. So the logo is laid out portrait
(480x800) and then turned to match, giving splash.png at the panel's native 800x480.

    python3 make_splash.py splash.png                 # for the theme
    python3 make_splash.py preview.png --portrait     # upright, to look at
    python3 make_splash.py splash.png --turn 90       # if it shows upside down
(--turn 270 is right for this Pi: checked on the screen 2026-11-29; 90 came out upside down.)
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 480, 800
BG = (11, 13, 18)
AMBER = (245, 176, 65)
CYAN = (34, 211, 238)
GREEN = (74, 222, 128)
GREY = (139, 148, 158)
WHITE = (230, 237, 243)

FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "C:/Windows/Fonts"]


def font(names, size):
    for d in FONT_DIRS:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default()


MONO = ["DejaVuSansMono.ttf", "consola.ttf"]
MONO_B = ["DejaVuSansMono-Bold.ttf", "consolab.ttf"]


def hex_points(cx, cy, r):
    s = r * 0.866
    return [(cx, cy - r), (cx + s, cy - r / 2), (cx + s, cy + r / 2), (cx, cy + r), (cx - s, cy + r / 2), (cx - s, cy - r / 2)]


def draw():
    img = Image.new("RGBA", (W, H), BG + (255,))
    scan = Image.new("RGBA", img.size, (0, 0, 0, 0))          # faint scanlines (own layer, so they blend)
    s = ImageDraw.Draw(scan)
    for y in range(0, H, 4):
        s.line([(0, y), (W, y)], fill=(255, 255, 255, 9))
    img.alpha_composite(scan)
    d = ImageDraw.Draw(img)

    m, L = 18, 30                                              # HUD corner brackets
    for (cx, cy, sx, sy) in [(m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)]:
        d.line([(cx, cy + sy * L), (cx, cy), (cx + sx * L, cy)], fill=CYAN, width=3)

    cx, cy, r = W // 2, 300, 120
    outer = hex_points(cx, cy, r)

    neon = Image.new("RGBA", img.size, (0, 0, 0, 0))
    n = ImageDraw.Draw(neon)
    # circuit traces from the corners, each ending in a via
    traces = [
        [outer[1], (outer[1][0] + 40, outer[1][1] - 24), (W - 50, outer[1][1] - 24)],
        [outer[2], (outer[2][0] + 40, outer[2][1] + 24), (W - 66, outer[2][1] + 24)],
        [outer[5], (outer[5][0] - 40, outer[5][1] - 24), (50, outer[5][1] - 24)],
        [outer[4], (outer[4][0] - 40, outer[4][1] + 24), (66, outer[4][1] + 24)],
        [outer[0], (cx, outer[0][1] - 34), (cx + 60, outer[0][1] - 34)],
        [outer[3], (cx, outer[3][1] + 30)],
    ]
    for t in traces:
        n.line(t, fill=AMBER + (220,), width=2)
    n.polygon(outer, fill=BG + (255,))
    n.line(outer + [outer[0]], fill=AMBER + (255,), width=7, joint="curve")
    inner = hex_points(cx, cy, r - 22)
    for a, b in zip(inner, inner[1:] + inner[:1]):             # dashed inner hex
        k = 9
        for i in range(0, k, 2):
            p = (a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k)
            q = (a[0] + (b[0] - a[0]) * (i + 1) / k, a[1] + (b[1] - a[1]) * (i + 1) / k)
            n.line([p, q], fill=AMBER + (230,), width=2)
    img.alpha_composite(neon.filter(ImageFilter.GaussianBlur(7)))
    img.alpha_composite(neon)

    d = ImageDraw.Draw(img)
    for t in traces:
        x, y = t[-1]
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=BG, outline=AMBER, width=2)
    f_s = font(MONO, 15)
    d.text((traces[0][1][0] + 6, traces[0][1][1] - 8), "eth0", font=f_s, fill=CYAN, anchor="ls")
    d.text((traces[3][2][0], traces[3][2][1] - 8), "0x1F", font=f_s, fill=CYAN, anchor="ls")

    f_wh = font(MONO_B, 84)
    d.text((cx - 6, cy - 10), "WH", font=f_wh, fill=CYAN + (205,), anchor="mm")
    d.text((cx + 2, cy - 10), "WH", font=f_wh, fill=AMBER, anchor="mm")
    d.rectangle((cx - 62, cy - 32, cx - 10, cy - 27), fill=BG)     # glitch slices
    d.rectangle((cx + 18, cy - 8, cx + 58, cy - 5), fill=BG)
    d.text((cx, cy + 56), "LT-1", font=font(MONO, 20), fill=AMBER, anchor="mm")

    f_name = font(MONO_B, 46)
    d.text((cx, 520), "WireHound", font=f_name, fill=WHITE, anchor="ms")
    nw = d.textlength("WireHound", font=f_name)
    d.rectangle((cx - nw / 2, 534, cx + nw / 2, 537), fill=CYAN)
    d.text((cx, 572), "0x57 0x48 // garage built", font=font(MONO, 18), fill=GREY, anchor="ms")

    f_b = font(MONO, 16)
    d.text((44, H - 44), "sys.boot", font=f_b, fill=GREEN, anchor="ls")
    bw = d.textlength("sys.boot ", font=f_b)
    d.rectangle((44 + bw, H - 58, 44 + bw + 9, H - 42), fill=GREEN)
    d.text((W - 44, H - 44), "v1.0", font=f_b, fill=GREY, anchor="rs")
    return img.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--portrait", action="store_true", help="upright preview, not turned for the panel")
    ap.add_argument("--turn", type=int, default=270, help="degrees anticlockwise to turn for the panel (90 or 270)")
    a = ap.parse_args()
    img = draw()
    if not a.portrait:
        img = img.rotate(a.turn, expand=True)
    img.save(a.out)


if __name__ == "__main__":
    main()
