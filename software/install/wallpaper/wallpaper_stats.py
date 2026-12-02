#!/usr/bin/env python3
"""WireHound desktop wallpaper with a live system panel (CPU temp, RAM, CPU load, uptime).

Run every 30 s by wallpaper-stats.timer (systemd --user). Each run:
  - picks the base picture for this hour, rotating through the images in ~/Pictures/wirehound/
    (add your own; with none there it uses a plain dark background),
  - draws a cybertech HUD panel in the bottom-right corner,
  - writes it to ~/.cache/netprobe-wall/ and tells pcmanfm to show it.

    python3 wallpaper_stats.py            # update the desktop
    python3 wallpaper_stats.py --out x.png --fake   # just render a preview (any OS)
"""
import argparse
import json
import os
import re
import subprocess
import time

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HOME = os.path.expanduser("~")
PICS = os.path.join(HOME, "Pictures", "wirehound")     # your wallpaper images (jpg/png), any size
CACHE = os.path.join(HOME, ".cache", "netprobe-wall")
HIST = os.path.join(CACHE, "temp_history.json")
DESIGN_H = 1080              # drawn 1080 px tall at the screen's own aspect ratio, so pcmanfm never crops
WARN_C, HOT_C = 65, 75       # amber / red thresholds (NetProbe warns at 75)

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

# ------------------------------------------------------------------ readings


def cpu_temp():
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            return int(f.read()) / 1000
    except OSError:
        return None


def ram():
    info = {}
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":")
                info[k] = int(v.split()[0]) // 1024     # MB
    except OSError:
        return None
    total = info["MemTotal"]
    used = total - info.get("MemAvailable", info["MemFree"])
    return used, total


def cpu_load(interval=0.5):
    def snap():
        with open("/proc/stat") as f:
            v = [int(x) for x in f.readline().split()[1:]]
        return sum(v), v[3] + v[4]          # total, idle+iowait
    try:
        t1, i1 = snap()
        time.sleep(interval)
        t2, i2 = snap()
        return 100 * (1 - (i2 - i1) / max(t2 - t1, 1))
    except OSError:
        return None


def uptime():
    try:
        with open("/proc/uptime") as f:
            s = int(float(f.read().split()[0]))
    except OSError:
        return None
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    return (f"{d}d " if d else "") + f"{h:02d}:{s // 60:02d}"


def screen_size(env):
    """Current mode of the first enabled output (wlr-randr), e.g. (1920, 1280). Falls back to 16:9."""
    try:
        outs = json.loads(subprocess.run(["wlr-randr", "--json"], env=env, capture_output=True,
                                         text=True, timeout=5).stdout)
        for o in outs:
            if o.get("enabled"):
                m = next(m for m in o["modes"] if m.get("current"))
                w, h = m["width"], m["height"]
                if o.get("transform") in ("90", "270", "flipped-90", "flipped-270"):
                    w, h = h, w
                return w, h
    except Exception:
        pass
    return 1920, 1080


def wayland_env():
    env = dict(os.environ)
    if hasattr(os, "getuid"):                 # (previews on Windows skip this)
        env.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    env.setdefault("WAYLAND_DISPLAY", "wayland-0")
    return env


def history(temp, keep=60):
    """Last `keep` readings (30 min at 30 s) for the sparkline."""
    try:
        with open(HIST) as f:
            h = json.load(f)
    except (OSError, ValueError):
        h = []
    if temp is not None:
        h = (h + [round(temp, 1)])[-keep:]
        os.makedirs(CACHE, exist_ok=True)
        with open(HIST, "w") as f:
            json.dump(h, f)
    return h

# ------------------------------------------------------------------ drawing


CYAN = (0, 240, 255)
MAG = (255, 43, 214)
GREEN = (80, 255, 160)
AMBER = (255, 176, 32)
RED = (255, 48, 80)
TXT = (215, 250, 255)
DIM = (120, 200, 210)


def level_colour(pct_or_temp, warn, hot):
    return RED if pct_or_temp >= hot else AMBER if pct_or_temp >= warn else GREEN


def glow_line(layer, xy, colour, width):
    ImageDraw.Draw(layer).line(xy, fill=colour + (255,), width=width)


def panel(img, t, mem, load, up, hist):
    W, H = img.size
    pw, ph = 560, 470
    # big HDMI monitors may overscan, so keep clear of their edges; the Waveshare shows every
    # pixel, so there the panel tucks into the bottom-right corner (~14 px from the edges on screen)
    big = W >= 1200
    mx, my = (110, 60) if big else (24, 24)
    x0, y0 = W - pw - mx, H - ph - my
    x1, y1 = x0 + pw, y0 + ph

    # frosted dark glass
    box = img.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(14))
    shade = Image.new("RGBA", box.size, (3, 6, 12, 185))
    img.paste(Image.alpha_composite(box.convert("RGBA"), shade), (x0, y0))

    # neon frame drawn on its own layer, then blurred underneath for glow
    neon = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(neon)
    d.rectangle((x0, y0, x1, y1), outline=CYAN + (150,), width=2)
    L = 34
    for (cx, cy, sx, sy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        d.line([(cx, cy + sy * L), (cx, cy), (cx + sx * L, cy)], fill=CYAN + (255,), width=5)
    d.line([(x0 + 24, y0 + 62), (x1 - 24, y0 + 62)], fill=MAG + (200,), width=2)
    glow = neon.filter(ImageFilter.GaussianBlur(7))
    img.alpha_composite(glow)
    img.alpha_composite(neon)

    d = ImageDraw.Draw(img)
    f_t = font(MONO_B, 26)
    f_k = font(MONO, 21)
    f_v = font(MONO_B, 30)
    f_s = font(MONO, 17)
    d.text((x0 + 26, y0 + 18), "SYSTEM // WIREHOUND", font=f_t, fill=MAG)
    d.text((x1 - 26, y0 + 22), time.strftime("%H:%M:%S"), font=f_s, fill=DIM, anchor="ra")

    def row(y, key, value, pct, colour):
        d.text((x0 + 26, y), key, font=f_k, fill=DIM)
        d.text((x1 - 26, y - 6), value, font=f_v, fill=colour, anchor="ra")
        bx0, bx1, by = x0 + 26, x1 - 26, y + 36
        d.rectangle((bx0, by, bx1, by + 10), fill=(20, 40, 48))
        segs = 40
        sw = (bx1 - bx0) / segs
        for i in range(int(round(segs * max(0, min(pct, 100)) / 100))):
            d.rectangle((bx0 + i * sw + 1, by + 1, bx0 + (i + 1) * sw - 2, by + 9), fill=colour)

    y = y0 + 84
    if t is not None:
        c = level_colour(t, WARN_C, HOT_C)
        row(y, "CPU TEMP", f"{t:.1f}°C", t / 85 * 100, c)
    else:
        row(y, "CPU TEMP", "n/a", 0, DIM)
    y += 74
    if mem:
        used, total = mem
        pct = 100 * used / total
        row(y, "RAM", f"{used / 1024:.2f} / {total / 1024:.1f} GB  {pct:.0f}%", pct, level_colour(pct, 70, 90))
    y += 74
    if load is not None:
        row(y, "CPU LOAD", f"{load:.0f}%", load, level_colour(load, 70, 90))
    y += 74

    # temperature sparkline (last 30 min)
    gx0, gx1, gy0, gy1 = x0 + 26, x1 - 26, y + 4, y1 - 40
    d.text((gx0, gy1 + 10), f"TEMP 30 MIN  {min(hist):.0f}-{max(hist):.0f}°C" if hist else "TEMP 30 MIN", font=f_s, fill=DIM)
    d.text((gx1, gy1 + 10), f"UP {up}" if up else "", font=f_s, fill=DIM, anchor="ra")
    for gy in (gy0, (gy0 + gy1) // 2, gy1):
        d.line([(gx0, gy), (gx1, gy)], fill=(30, 70, 80), width=1)
    if len(hist) >= 2:
        lo, hi = min(min(hist), 40), max(max(hist), 70)
        pts = [(gx0 + (gx1 - gx0) * i / (len(hist) - 1), gy1 - (gy1 - gy0) * (v - lo) / (hi - lo)) for i, v in enumerate(hist)]
        spark = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(spark).line(pts, fill=CYAN + (255,), width=3, joint="curve")
        img.alpha_composite(spark.filter(ImageFilter.GaussianBlur(4)))
        img.alpha_composite(spark)
        lx, ly = pts[-1]
        d.ellipse((lx - 5, ly - 5, lx + 5, ly + 5), fill=TXT)


HOUND_AMBER = (245, 176, 65)
HOUND_CYAN = (34, 211, 238)
HOUND_DARK = (11, 13, 18)


def hex_points(cx, cy, r):
    s = r * 0.866
    return [(cx, cy - r), (cx + s, cy - r / 2), (cx + s, cy + r / 2), (cx, cy + r), (cx - s, cy + r / 2), (cx - s, cy - r / 2)]


LOGO_SVG = "/opt/netprobe/netprobe/static/wirehound_logo.svg"   # the approved logo, as served to the kiosk
LOGO_PNG = os.path.join(CACHE, "logo_glass.png")
LOGO_TMP = os.path.join(CACHE, "logo_glass.svg")
# left out of the wallpaper copy: the card background + scanlines (frosted glass goes there
# instead, so the wallpaper shows through) and the "sys.online" / "v1.0" footer line
LOGO_DROP = ('<rect x="140" y="20" width="400" height="320"', '<text x="164" y="327"',
             '<rect x="234" y="318"', '<text x="516" y="327"')


def logo_png():
    """The approved logo, minus LOGO_DROP, rendered to a transparent PNG by Chromium (same fonts
    as the kiosk). Rendered once, and again whenever the SVG is newer. None if it can't be made."""
    try:
        if os.path.exists(LOGO_PNG) and os.path.getmtime(LOGO_PNG) >= os.path.getmtime(LOGO_SVG):
            return Image.open(LOGO_PNG).convert("RGBA")
        browser = next((b for b in ("/usr/bin/chromium", "/usr/bin/chromium-browser") if os.path.exists(b)), None)
        if not browser:
            return None
        os.makedirs(CACHE, exist_ok=True)
        with open(LOGO_SVG, encoding="utf-8") as f:
            svg = f.read()
        for tag in LOGO_DROP:                       # drop each element starting with tag: <x .../> or <x ...>…</x>
            svg = re.sub(re.escape(tag) + r'[^>]*?(?:/>|>.*?</\w+>)', "", svg, flags=re.S)
        with open(LOGO_TMP, "w", encoding="utf-8") as f:
            f.write(svg)
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--default-background-color=00000000", "--window-size=800,640",
                        f"--screenshot={LOGO_PNG}", "file://" + LOGO_TMP],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        return Image.open(LOGO_PNG).convert("RGBA")
    except Exception:
        return None


def brand(img):
    """The approved WireHound logo card in the top-right corner, below the taskbar
    (desktop icons sit top-left, the SYSTEM panel bottom-right)."""
    logo = logo_png()
    if logo is None:
        return brand_drawn(img)
    W, _ = img.size
    big = W >= 1200
    w = 400 if big else 380
    h = round(w * logo.height / logo.width)
    x0, y0 = W - w - (110 if big else 24), (60 if big else 70)
    logo = logo.resize((w, h), Image.LANCZOS)
    # frosted, see-through glass behind the logo (same idea as the SYSTEM panel, a bit lighter)
    x1, y1 = x0 + w, y0 + h
    glass = img.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(12))
    glass = Image.alpha_composite(glass, Image.new("RGBA", glass.size, (3, 6, 12, 120)))
    mask = Image.new("L", glass.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), round(w / 50), fill=255)
    img.paste(glass, (x0, y0), mask)
    img.alpha_composite(logo, (x0, y0))


def brand_drawn(img):
    """Fallback drawn badge, only used if the logo PNG can't be rendered."""
    W, _ = img.size
    mx = 110 if W >= 1200 else 70
    r = 78
    cx, cy = W - mx - r, 60 + r

    neon = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(neon)
    outer = hex_points(cx, cy, r)
    d.polygon(outer, fill=HOUND_DARK + (215,))
    d.line(outer + [outer[0]], fill=HOUND_AMBER + (255,), width=6, joint="curve")
    inner = hex_points(cx, cy, r - 15)
    for a, b in zip(inner, inner[1:] + inner[:1]):           # dashed inner hex
        n = 7
        for i in range(0, n, 2):
            p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            q = (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n)
            d.line([p, q], fill=HOUND_AMBER + (220,), width=2)
    for (sx, sy), (ex, ey) in [((outer[1]), (outer[1][0] + 34, outer[1][1] - 20)),
                               ((outer[5]), (outer[5][0] - 26, outer[5][1] - 16))]:
        d.line([(sx, sy), (ex, ey)], fill=HOUND_AMBER + (220,), width=2)
        d.ellipse((ex - 5, ey - 5, ex + 5, ey + 5), outline=HOUND_AMBER + (255,), width=2)
    img.alpha_composite(neon.filter(ImageFilter.GaussianBlur(6)))
    img.alpha_composite(neon)

    d = ImageDraw.Draw(img)
    f_wh = font(MONO_B, 52)
    d.text((cx - 4, cy - 6), "WH", font=f_wh, fill=HOUND_CYAN + (200,), anchor="mm")
    d.text((cx + 2, cy - 6), "WH", font=f_wh, fill=HOUND_AMBER, anchor="mm")
    d.rectangle((cx - 40, cy - 20, cx - 6, cy - 17), fill=HOUND_DARK)    # glitch slices
    d.rectangle((cx + 12, cy - 4, cx + 38, cy - 2), fill=HOUND_DARK)
    d.text((cx, cy + 34), "LT-1", font=font(MONO, 15), fill=HOUND_AMBER, anchor="mm")

    tx = cx - r - 34                                          # right edge of the text block
    f_name = font(MONO_B, 46)
    d.text((tx, cy - 14), "WireHound", font=f_name, fill=(230, 237, 243), anchor="rs")
    nw = d.textlength("WireHound", font=f_name)
    d.rectangle((tx - nw, cy + 2, tx, cy + 5), fill=HOUND_CYAN)
    d.text((tx, cy + 34), "0x57 0x48 // garage built", font=font(MONO, 18), fill=(139, 148, 158), anchor="rs")
    d.rectangle((tx - 9, cy + 47, tx, cy + 62), fill=GREEN)
    d.text((tx - 18, cy + 62), "sys.online", font=font(MONO, 16), fill=GREEN, anchor="rs")


def canvas_size(screen):
    """Drawing size with the screen's own shape (so pcmanfm only scales, never crops).
    The panel is a fixed 560x470 on this canvas, so a smaller canvas = a bigger panel on screen:
    1080 tall on big monitors, 720 tall on small ones (Waveshare 800x480 -> panel text ~14 px),
    and always at least 820 wide so the panel fits a portrait screen."""
    aspect = screen[0] / screen[1]
    h = DESIGN_H if screen[1] >= 900 else 720
    w = h * aspect
    if w < 820:
        w, h = 820, 820 / aspect
    return round(w), round(h)


def base_image(base_dir):
    """This hour's picture from base_dir, or a plain dark gradient if there are none."""
    try:
        names = sorted(f for f in os.listdir(base_dir) if f.lower().endswith((".jpg", ".jpeg", ".png")))
    except OSError:
        names = []
    if names:
        return Image.open(os.path.join(base_dir, names[int(time.time() // 3600) % len(names)])).convert("RGB")
    img = Image.new("RGB", (1920, 1080), (11, 13, 18))
    d = ImageDraw.Draw(img)
    for y in range(1080):                              # faint teal glow towards the bottom
        k = y / 1079
        d.line([(0, y), (1919, y)], fill=(11, round(13 + 18 * k * k), round(18 + 22 * k * k)))
    return img


def render(fake=False, base_dir=PICS, screen=(1920, 1080)):
    img = base_image(base_dir)
    size = canvas_size(screen)
    s = max(size[0] / img.width, size[1] / img.height)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    l, t = (img.width - size[0]) // 2, (img.height - size[1]) // 2
    img = img.crop((l, t, l + size[0], t + size[1])).convert("RGBA")
    if fake:
        temp, mem, load, up = 54.2, (512, 3795), 7.0, "2d 03:41"
        hist = [50 + 4 * ((i * 7) % 11) / 10 + i / 15 for i in range(60)]
    else:
        temp, mem, load, up = cpu_temp(), ram(), cpu_load(), uptime()
        hist = history(temp)
    brand(img)
    panel(img, temp, mem, load, up, hist)
    return img.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="write here and don't touch the desktop")
    ap.add_argument("--fake", action="store_true", help="made-up readings (preview on another machine)")
    ap.add_argument("--pics", default=PICS)
    ap.add_argument("--screen", help="WxH, instead of asking wlr-randr")
    a = ap.parse_args()
    env = wayland_env()
    screen = tuple(int(v) for v in a.screen.split("x")) if a.screen else screen_size(env)
    img = render(a.fake, a.pics, screen)
    if a.out:
        img.save(a.out)
        return
    os.makedirs(CACHE, exist_ok=True)
    # alternate between two files so pcmanfm sees a new path and reloads it
    cur = os.path.join(CACHE, "current")
    nxt = "b" if (open(cur).read().strip() if os.path.exists(cur) else "b") == "a" else "a"
    out = os.path.join(CACHE, f"wall_{nxt}.jpg")
    img.save(out, quality=92)
    with open(cur, "w") as f:
        f.write(nxt)
    subprocess.run(["pcmanfm", f"--set-wallpaper={out}", "--wallpaper-mode=crop"],
                   env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)


if __name__ == "__main__":
    main()
