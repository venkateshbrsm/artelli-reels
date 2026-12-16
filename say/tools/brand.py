import sys, math, subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
FD = "/usr/share/fonts/truetype/google-fonts/"
BOLD, MED, REG = FD + "Poppins-Bold.ttf", FD + "Poppins-Medium.ttf", FD + "Poppins-Regular.ttf"
NAVY1, NAVY2 = (7, 20, 40), (16, 42, 78)
AMBER, WHITE, SOFT = (255, 176, 32), (255, 255, 255), (190, 205, 225)

_fc = {}
def font(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3

def clamp(x):
    return max(0.0, min(1.0, x))

_bg = None
def background():
    global _bg
    if _bg is None:
        im = Image.new("RGB", (W, H))
        px = ImageDraw.Draw(im)
        for y in range(H):
            f = y / H
            c = tuple(int(NAVY1[i] + (NAVY2[i] - NAVY1[i]) * f) for i in range(3))
            px.line([(0, y), (W, y)], fill=c)
        _bg = im
    return _bg.copy()

def glow(base, cx, cy, r, color, strength=1.0):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (int(150 * strength),))
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.55))
    base.paste(layer, (0, 0), layer)

def text_layer(txt, fnt, color):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bb = d.textbbox((0, 0), txt, font=fnt)
    w, h = bb[2] - bb[0] + 8, bb[3] - bb[1] + 24
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), txt, font=fnt, fill=color + (255,))
    return im

def put_text(base, txt, path, size, color, cy, alpha=1.0, dy=0, cx=W // 2):
    if alpha <= 0.01:
        return
    lay = text_layer(txt, font(path, size), color)
    if alpha < 1:
        a = lay.getchannel("A").point(lambda v: int(v * alpha))
        lay.putalpha(a)
    base.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2 + dy)), lay)

def reveal(t, start, dur=0.6):
    p = ease((t - start) / dur)
    return p, (1 - p) * 40

def pill(base, box, fill, alpha=1.0, radius=40, outline=None):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle(box, radius=radius, fill=fill + (int(255 * alpha),),
                                          outline=(outline + (int(255 * alpha),)) if outline else None, width=3)
    base.paste(lay, (0, 0), lay)

# ---------------- scenes ----------------
def s1(t):  # 5s hook
    im = background()
    rise = ease(t / 2.2)
    glow(im, W // 2, int(H * 0.86 - rise * 300), 420, AMBER, 0.55 + 0.4 * rise)
    d = ImageDraw.Draw(im)
    cy = int(H * 0.86 - rise * 300)
    d.ellipse([W // 2 - 150, cy - 150, W // 2 + 150, cy + 150], fill=AMBER)
    d.rectangle([0, int(H * 0.86), W, H], fill=(5, 12, 26))
    p, dy = reveal(t, 0.5)
    put_text(im, "A solar rule changes on", MED, 54, SOFT, 640, p, dy)
    p, dy = reveal(t, 1.1)
    put_text(im, "1 JANUARY", BOLD, 150, AMBER, 790, p, dy)
    p, dy = reveal(t, 2.4)
    put_text(im, "What it means for solar installers", REG, 44, WHITE, 960, p, dy)
    return im

def s2(t):  # 7s calendar
    im = background()
    glow(im, W // 2, 500, 380, AMBER, 0.25)
    p, dy = reveal(t, 0.2)
    put_text(im, "Homeowners are deciding now", BOLD, 56, WHITE, 330, p, dy)
    # calendar tile
    sw = ease((t - 2.2) / 0.5)
    x0, y0, x1, y1 = 240, 480, 840, 1100
    pill(im, (x0, y0, x1, y1), (245, 247, 252), alpha=ease(t / 0.5), radius=48)
    pill(im, (x0, y0, x1, y0 + 150), (214, 48, 49), alpha=ease(t / 0.5), radius=48)
    d = ImageDraw.Draw(im)
    d.rectangle([x0, y0 + 100, x1, y0 + 150], fill=(214, 48, 49))
    if t < 2.4:
        put_text(im, "DECEMBER", BOLD, 58, WHITE, y0 + 78, ease(t / 0.5))
        put_text(im, "31", BOLD, 330, (20, 30, 55), y0 + 400, ease(t / 0.5))
        put_text(im, "Last day to commission", MED, 40, (90, 100, 125), y0 + 565, ease((t - 0.6) / 0.5))
    else:
        put_text(im, "JANUARY", BOLD, 58, WHITE, y0 + 78)
        put_text(im, "1", BOLD, 330, (20, 30, 55), y0 + 400, sw, (1 - sw) * 30)
        put_text(im, "New cell rules apply", MED, 40, (90, 100, 125), y0 + 565, sw)
    p, dy = reveal(t, 3.4)
    put_text(im, "From 1 Jan, net-metering projects", REG, 46, SOFT, 1260, p, dy)
    put_text(im, "need domestic-cell panels", REG, 46, SOFT, 1325, p, dy)
    p, dy = reveal(t, 4.6)
    put_text(im, "Panel prices may change.", BOLD, 58, AMBER, 1470, p, dy)
    p, dy = reveal(t, 5.6, 0.5)
    put_text(im, "Source: MNRE ALMM List-II notification, 18 Jul 2026", REG, 30, (130, 150, 180), 1790, p)
    return im

def s3(t):  # 8s enquiries
    im = background()
    glow(im, W // 2, 1100, 460, AMBER, 0.18)
    p, dy = reveal(t, 0.2)
    put_text(im, "Who gets the enquiries?", BOLD, 72, WHITE, 300, p, dy)
    cards = [("Meta lead form", "New enquiry: rooftop solar", AMBER),
             ("WhatsApp", "Hi, I want a quote for 5 kW", (46, 204, 113)),
             ("Google search", "Solar installer near me", (66, 133, 244))]
    for i, (a, b, col) in enumerate(cards):
        st = 1.0 + i * 1.1
        pr = ease((t - st) / 0.7)
        if pr <= 0:
            continue
        x_off = int((1 - pr) * 900)
        y = 520 + i * 250
        pill(im, (90 + x_off, y, 990 + x_off, y + 200), (24, 52, 94), alpha=pr, radius=36, outline=col)
        d = ImageDraw.Draw(im)
        d.ellipse([130 + x_off, y + 60, 210 + x_off, y + 140], fill=col)
        lay1 = text_layer(a, font(BOLD, 40), col)
        lay2 = text_layer(b, font(REG, 38), WHITE)
        im.paste(lay1, (250 + x_off, y + 42), lay1)
        im.paste(lay2, (250 + x_off, y + 108), lay2)
    p, dy = reveal(t, 4.8)
    put_text(im, "Installers running ads this month", MED, 52, WHITE, 1400, p, dy)
    put_text(im, "will win the rush.", BOLD, 64, AMBER, 1485, p, dy)
    p, dy = reveal(t, 6.2)
    put_text(im, "Is it you, or your competitor?", REG, 48, SOFT, 1640, p, dy)
    return im

def s4(t):  # 6s offer
    im = background()
    glow(im, W // 2, 900, 520, AMBER, 0.35)
    p, dy = reveal(t, 0.3)
    put_text(im, "FREE", BOLD, 210, AMBER, 560, p, dy)
    p, dy = reveal(t, 0.8)
    put_text(im, "marketing audit", BOLD, 100, WHITE, 740, p, dy)
    p, dy = reveal(t, 1.3)
    put_text(im, "for Bangalore solar companies", MED, 50, SOFT, 860, p, dy)
    p = ease((t - 2.2) / 0.6)
    pill(im, (150, 1020, 930, 1250), AMBER, alpha=p, radius=60)
    put_text(im, "Book before", MED, 52, (20, 25, 45), 1100, p)
    put_text(im, "31 December", BOLD, 84, (20, 25, 45), 1185, p)
    p, dy = reveal(t, 3.6)
    put_text(im, "See where you stand online", REG, 46, WHITE, 1420, p, dy)
    put_text(im, "and where leads are slipping away.", REG, 46, WHITE, 1485, p, dy)
    return im

def s5(t):  # 6s closing card
    im = background()
    glow(im, W // 2, 420, 380, AMBER, 0.35)
    d = ImageDraw.Draw(im)
    p, dy = reveal(t, 0.2)
    put_text(im, "ARTELLI", BOLD, 130, AMBER, 520, p, dy)
    put_text(im, "DIGITAL CONSULTANTS", MED, 56, WHITE, 640, p, dy)
    d.rectangle([340, 740, 740, 744], fill=AMBER)
    p, dy = reveal(t, 0.9)
    put_text(im, "Website  |  Software  |  Digital Marketing", REG, 40, SOFT, 830, p, dy)
    p, dy = reveal(t, 1.6)
    put_text(im, "Hampinagar, Bangalore", MED, 46, WHITE, 1010, p, dy)
    p, dy = reveal(t, 2.2)
    put_text(im, "+91 7760111184", BOLD, 90, AMBER, 1180, p, dy)
    p, dy = reveal(t, 2.8)
    put_text(im, "artellidigital.com", MED, 58, WHITE, 1340, p, dy)
    put_text(im, "info@artellidigital.com", REG, 42, SOFT, 1430, p, dy)
    return im

SCENES = [("s1", s1, 5.0), ("s2", s2, 7.0), ("s3", s3, 8.0), ("s4", s4, 6.0), ("s5", s5, 6.0)]
OUT = "/home/claude/vid/scenes"

def render_scene(name, fn, dur):
    final = f"{OUT}/{name}.mp4"
    tmp = f"{OUT}/{name}.part.mp4"
    n = int(dur * FPS)
    fade_in = name != "s1"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
           "-pix_fmt", "yuv420p", "-r", str(FPS), tmp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        fr = fn(t)
        if fade_in and t < 0.25:
            dark = Image.new("RGB", (W, H), NAVY1)
            fr = Image.blend(dark, fr, t / 0.25)
        pr.stdin.write(fr.tobytes())
    pr.stdin.close()
    if pr.wait() == 0:
        os.rename(tmp, final)
    else:
        raise SystemExit(f"ffmpeg failed for {name}")

if __name__ == "__main__":
    if sys.argv[1] == "stills":
        pts = [("s2", s2, 5.2), ("s3", s3, 6.8), ("s4", s4, 4.5), ("s5", s5, 5.5)]
        for name, fn, t in pts:
            fn(t).save(f"/home/claude/vid/out/still_{name}.png")
    else:
        for name, fn, dur in SCENES:
            render_scene(name, fn, dur)
