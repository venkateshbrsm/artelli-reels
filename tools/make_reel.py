#!/usr/bin/env python3
"""Make the next Artelli reel from calendar.json.

  python3 tools/make_reel.py --next          # render the next unposted idea, print JSON
  python3 tools/make_reel.py --id 7          # render a specific idea
  python3 tools/make_reel.py --stills 7      # contact sheet of key frames, no video

Output JSON: {"id", "file", "caption"}. Video goes to reels/. Marking an idea as posted is done
by the caller (it appends the id to posted.json).
"""
import argparse, json, math, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import brand
from brand import (W, H, FPS, BOLD, MED, REG, NAVY1, AMBER, WHITE, SOFT, ease, reveal, put_text, pill, glow,
                   background, text_layer, font)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INK = (14, 26, 48)
RED = (222, 52, 52)
HANDLE = "@artelli.digital"
GOLD_BAND = (255, 196, 70)
CARD = (24, 52, 94)
HALO = (90, 120, 255)

# One colour scheme per format. myths keeps the original amber and navy.
THEMES = {
    "vs": {"AMBER": (46, 190, 175), "GOLD_BAND": (92, 209, 196), "INK": (6, 44, 48), "WHITE": (255, 246, 224)},
    "tips": {"NAVY1": (28, 9, 54), "NAVY2": (68, 30, 116), "AMBER": (190, 242, 70), "SOFT": (216, 200, 242),
             "INK": (30, 12, 56), "CARD": (86, 46, 140)},
    "search": {"NAVY1": (214, 72, 66), "NAVY2": (160, 40, 62), "AMBER": (255, 232, 166), "SOFT": (255, 224, 218),
               "INK": (60, 16, 26), "HALO": (255, 190, 160)},
}


# ---- reading time (Venkatesh, 15 Dec 2026: every scene must give viewers time to read, and stay simple)
WPS = 2.5        # words per second a viewer can comfortably read on a phone
OUTRO_D = 0.0    # closing card removed (Venkatesh, 20 Dec 2026): reels end on the last scene, then the 1 s cover (handle only)
JARGON = {"roi", "kpi", "ctr", "cpc", "cpm", "funnel", "conversion", "conversions", "retargeting", "algorithm",
          "analytics", "omnichannel", "synergy", "optimisation", "optimization", "leverage"}


def words(*items):
    n = 0
    for it in items:
        if isinstance(it, (list, tuple)):
            n += words(*it)
        elif it:
            n += len(str(it).split())
    return n


def hold(*items, base=0.8, floor=1.8):
    """Seconds a block of text needs: a short settle time plus words at WPS."""
    return max(floor, base + words(*items) / WPS)


def seg(t, durs):
    acc = 0.0
    for i, dd in enumerate(durs):
        if t < acc + dd:
            return i, t - acc
        acc += dd
    return len(durs), t - acc


def simple_check(idea):
    """Warn (stderr) when on-screen text is long or jargon-heavy. Fix the idea wording, do not ship it as is."""
    d, tpl, bad = idea["data"], idea["template"], []
    lines = []
    if tpl == "myths":
        lines = [x for pr in d["pairs"] for x in pr]
    elif tpl == "vs":
        lines = [x for pr in d["rows"] for grp in pr for x in grp]
    elif tpl == "tips":
        lines = [x for it in d["items"] for x in (it if isinstance(it, list) else [it])]
    elif tpl == "chat":
        lines = [m[1] for m in d["msgs"]] + list(d["end"])
        used = 470 + sum(115 if m[0] == "note" else 190 for m in d["msgs"])
        if used > 1190:
            bad.append(f"chat too long for the safe area ({len(d['msgs'])} items): use 4 or fewer, notes count")
    elif tpl == "quiz":
        lines = [p[0] for k in ("a", "b") for p in d[k]["pts"]] + list(d["answer"])
    elif tpl == "makeover":
        lines = [x for fl in d["fields"] for x in fl] + list(d["end"])
    elif tpl == "types":
        lines = [x for r in d["rows"] for x in r] + list(d["end"])
        if len(d["rows"]) > 3:
            bad.append("types: use 3 rows so the reel stays under 15 s")
    elif tpl == "reveal":
        lines = list(d["before"]["items"]) + list(d["after"]["items"]) + list(d["end"])
    elif tpl == "demo":
        lines = list(d["steps"]) + list(d["result"]) + [d["title"]]
        if len(d["steps"]) > 3:
            bad.append("demo: use 3 steps or fewer")
    elif tpl == "confess":
        lines = [x for sc in d["scenes"] for x in sc]
    for ln in lines:
        if words(ln) > 6:
            bad.append(f"line over 6 words: {ln!r}")
        for w in re.findall(r"[a-z]+", ln.lower()):
            if w in JARGON:
                bad.append(f"jargon word {w!r} in {ln!r}")
    for b in bad:
        print("SIMPLE_CHECK:", b, file=sys.stderr)
    return not bad


# ---- colour schemes (Venkatesh, 15 Dec 2026: a different colour for every reel, and no more myths)
def _lighter(c, k=0.35):
    return tuple(int(v + (255 - v) * k) for v in c)


# light family (myths-style and vs): background colour, text ink, accent text
LIGHT = [
    {"AMBER": (46, 190, 175), "INK": (6, 44, 48), "WHITE": (255, 246, 224)},     # teal
    {"AMBER": (244, 112, 92), "INK": (58, 16, 14), "WHITE": (255, 248, 236)},    # coral
    {"AMBER": (86, 156, 240), "INK": (10, 28, 66), "WHITE": (255, 252, 240)},    # sky blue
    {"AMBER": (156, 118, 236), "INK": (34, 14, 70), "WHITE": (255, 250, 238)},   # violet
    {"AMBER": (54, 182, 112), "INK": (6, 44, 26), "WHITE": (255, 250, 232)},     # green
    {"AMBER": (255, 156, 56), "INK": (62, 28, 4), "WHITE": (255, 250, 236)},     # orange
    {"AMBER": (236, 96, 152), "INK": (66, 10, 38), "WHITE": (255, 248, 240)},    # pink
]
# dark family (tips and search): gradient pair, bright accent, soft text, card and glow colours
DARK = [
    {"NAVY1": (28, 9, 54), "NAVY2": (68, 30, 116), "AMBER": (190, 242, 70), "SOFT": (216, 200, 242),
     "INK": (30, 12, 56), "CARD": (86, 46, 140), "HALO": (160, 120, 255)},       # purple and lime
    {"NAVY1": (7, 20, 40), "NAVY2": (16, 42, 78), "AMBER": (255, 176, 32), "SOFT": (190, 205, 225),
     "INK": (14, 26, 48), "CARD": (24, 52, 94), "HALO": (90, 120, 255)},         # navy and amber
    {"NAVY1": (8, 38, 32), "NAVY2": (18, 86, 70), "AMBER": (255, 200, 150), "SOFT": (200, 235, 220),
     "INK": (8, 40, 34), "CARD": (30, 100, 82), "HALO": (90, 220, 170)},         # forest and peach
    {"NAVY1": (60, 10, 40), "NAVY2": (130, 24, 84), "AMBER": (255, 176, 204), "SOFT": (255, 218, 232),
     "INK": (60, 10, 40), "CARD": (150, 40, 100), "HALO": (255, 120, 170)},      # wine and pink
    {"NAVY1": (6, 30, 66), "NAVY2": (14, 90, 150), "AMBER": (255, 226, 90), "SOFT": (200, 228, 250),
     "INK": (6, 30, 66), "CARD": (24, 100, 160), "HALO": (90, 190, 255)},        # ocean and yellow
    {"NAVY1": (20, 24, 30), "NAVY2": (44, 52, 66), "AMBER": (90, 230, 230), "SOFT": (200, 215, 225),
     "INK": (14, 20, 26), "CARD": (52, 64, 82), "HALO": (90, 200, 220)},         # charcoal and cyan
    {"NAVY1": (214, 72, 66), "NAVY2": (160, 40, 62), "AMBER": (255, 232, 166), "SOFT": (255, 224, 218),
     "INK": (60, 16, 26), "CARD": (130, 30, 52), "HALO": (255, 190, 160)},       # red and cream
]
PALETTE_INDEX = 0   # set per reel in main(); counts reels already posted so each reel differs from the last


def set_theme(template):
    if template in ("myths", "vs", "quiz"):
        t = dict(LIGHT[PALETTE_INDEX % len(LIGHT)])
        t["GOLD_BAND"] = _lighter(t["AMBER"])
    else:
        t = dict(DARK[PALETTE_INDEX % len(DARK)])
    g = globals()
    g.update(t)
    for k in ("NAVY1", "NAVY2"):
        if k in t:
            setattr(brand, k, t[k])
    brand._bg = None


def star(d, cx, cy, r, color):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color)


def closing(im, t, dark=True, y0=640, line2="Website  |  Software  |  Digital Marketing"):
    a, w, s = (AMBER, WHITE, SOFT) if dark else (INK, INK, (60, 50, 20))
    web_col = WHITE if not dark else w
    p, dy = reveal(t, 0.1)
    put_text(im, "ARTELLI", BOLD, 120, a, y0, p, dy)
    put_text(im, "DIGITAL CONSULTANTS", MED, 50, w, y0 + 110, p, dy)
    p, dy = reveal(t, 0.7)
    put_text(im, line2, REG, 34, s, y0 + 205, p, dy)
    p, dy = reveal(t, 0.9)
    put_text(im, "Serving businesses across India", MED, 44, w, y0 + 380, p, dy)
    p, dy = reveal(t, 1.1)
    put_text(im, "+91 7760111184", BOLD, 88, a, y0 + 530, p, dy)
    p, dy = reveal(t, 1.4)
    put_text(im, "artellidigital.com", MED, 54, web_col, y0 + 680, p, dy)
    put_text(im, HANDLE, REG, 46, s if dark else INK, y0 + 770, p, dy)


def amber_bg():
    im = Image.new("RGB", (W, H), AMBER)
    ImageDraw.Draw(im).polygon([(0, 0), (W, 0), (W, 260), (0, 420)], fill=GOLD_BAND)
    return im


def fade_in(im, t, base=None, d=0.25):
    base = base or NAVY1
    if t < d:
        return Image.blend(Image.new("RGB", (W, H), base), im, t / d)
    return im


def stamp(im, txt, cx, cy, size, color, angle, alpha):
    if alpha <= 0.02:
        return
    lay = text_layer(txt, font(BOLD, size), color)
    pad = 36
    box = Image.new("RGBA", (lay.width + pad * 2, lay.height + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(box).rounded_rectangle([6, 6, box.width - 6, box.height - 6], radius=24, outline=color + (255,), width=12)
    box.paste(lay, (pad, pad), lay)
    box = box.rotate(angle, expand=True, resample=Image.BICUBIC)
    box.putalpha(box.getchannel("A").point(lambda v: int(v * alpha)))
    im.paste(box, (int(cx - box.width / 2), int(cy - box.height / 2)), box)


def outro_amber(tt, l1, l2):
    im = amber_bg()
    p, dy = reveal(tt, 0.1)
    put_text(im, l1, BOLD, 92, INK, 420, p, dy)
    p, dy = reveal(tt, 0.6)
    put_text(im, l2, BOLD, 92, WHITE, 540, p, dy)
    p, dy = reveal(tt, 1.0)
    put_text(im, "ARTELLI", BOLD, 110, INK, 830, p, dy)
    put_text(im, "DIGITAL CONSULTANTS", MED, 46, INK, 930, p, dy)
    p, dy = reveal(tt, 1.5)
    put_text(im, "Website  |  Software  |  Digital Marketing", REG, 34, (60, 50, 20), 1015, p, dy)
    p, dy = reveal(tt, 1.3)
    put_text(im, "Serving businesses across India", MED, 42, INK, 1130, p, dy)
    p, dy = reveal(tt, 1.5)
    put_text(im, "+91 7760111184", BOLD, 90, INK, 1260, p, dy)
    p, dy = reveal(tt, 1.8)
    put_text(im, "artellidigital.com", MED, 54, WHITE, 1380, p, dy)
    put_text(im, HANDLE, REG, 44, INK, 1465, p, dy)
    return im


# ---------------------------------------------------------------- template: myths
def myths(d):
    pairs = d["pairs"]
    n = len(pairs)
    l1, l2 = d.get("outro", ["Stop guessing.", "Start getting found."])
    title, sub = d.get("title", "Business myths"), d.get("sub", "we hear every week")
    intro = max(2.6, hold(title, sub, "Let's bust them."))
    stamps = [0.3 + hold(a1, a2) for a1, a2, b1, b2 in pairs]          # myth read, then BUSTED
    truths = [st + 1.0 for st in stamps]                                  # then the truth card
    durs = [tr + hold(p[2], p[3]) + 0.2 for tr, p in zip(truths, pairs)]  # truth read time
    dur = intro + sum(durs) + OUTRO_D

    def f(t):
        if t < intro:
            im = amber_bg()
            p, dy = reveal(t, 0.1)
            put_text(im, title, BOLD, 100, INK, 780, p, dy)
            p, dy = reveal(t, 0.7)
            put_text(im, sub, MED, 56, INK, 910, p, dy)
            p, dy = reveal(t, 1.2)
            put_text(im, "Let's bust them.", BOLD, 66, WHITE, 1080, p, dy)
        elif t < intro + sum(durs):
            i, tt = seg(t - intro, durs)
            a1, a2, b1, b2 = pairs[i]
            im = amber_bg()
            put_text(im, f"MYTH {i + 1}", BOLD, 62, INK, 360, ease(tt / 0.4))
            p, dy = reveal(tt, 0.3)
            put_text(im, f'"{a1}', BOLD, 76, INK, 700, p, dy)
            put_text(im, f'{a2}"', BOLD, 76, INK, 800, p, dy)
            sp = ease((tt - stamps[i]) / 0.25)
            if sp > 0:
                stamp(im, "BUSTED", W // 2, 925, int(96 * (1.5 - 0.5 * sp)), RED, 8, sp)
            fp, fdy = reveal(tt, truths[i])
            pill(im, (70, 1050, 1010, 1520), INK, alpha=fp, radius=48)
            put_text(im, "THE TRUTH", BOLD, 48, AMBER, 1130, fp, fdy)
            put_text(im, b1, MED, 58, WHITE, 1260, fp, fdy)
            put_text(im, b2, BOLD, 58, WHITE, 1345, fp, fdy)
        else:
            im = outro_amber(t - intro - sum(durs), l1, l2)
        return fade_in(im, t, INK, 0.2)
    return f, dur


# ---------------------------------------------------------------- template: vs (owner thinks / reality)
def vs(d):
    rows = d["rows"]  # [thought, reality]
    n = len(rows)
    l1, l2 = d.get("outro", ["Be the one", "they find."])
    title, sub = d.get("title", "What owners think"), d.get("sub", "what customers do")
    intro = max(2.6, hold(title, "vs", sub))
    reals = [0.2 + hold(a) for a, b in rows]                 # owner card read, then the customer card
    durs = [r + hold(b) + 0.3 for r, (a, b) in zip(reals, rows)]
    dur = intro + sum(durs) + OUTRO_D

    def f(t):
        if t < intro:
            im = amber_bg()
            p, dy = reveal(t, 0.1)
            put_text(im, title, BOLD, 96, INK, 740, p, dy)
            p, dy = reveal(t, 0.6)
            put_text(im, "vs", BOLD, 80, WHITE, 880, p, dy)
            p, dy = reveal(t, 1.0)
            put_text(im, sub, BOLD, 96, INK, 1020, p, dy)
        elif t < intro + sum(durs):
            i, tt = seg(t - intro, durs)
            a, b = rows[i]
            im = amber_bg()
            put_text(im, f"{i + 1} of {n}", BOLD, 50, INK, 360, ease(tt / 0.4))
            p, dy = reveal(tt, 0.2)
            pill(im, (70, 480, 1010, 900), (255, 244, 215), alpha=p, radius=48, outline=INK)
            put_text(im, "THE OWNER THINKS", BOLD, 40, (120, 90, 20), 560, p, dy)
            put_text(im, a[0], BOLD, 60, INK, 690, p, dy)
            put_text(im, a[1], BOLD, 60, INK, 775, p, dy)
            p, dy = reveal(tt, reals[i])
            pill(im, (70, 980, 1010, 1440), INK, alpha=p, radius=48)
            put_text(im, "THE CUSTOMER DOES", BOLD, 40, AMBER, 1065, p, dy)
            put_text(im, b[0], MED, 58, WHITE, 1200, p, dy)
            put_text(im, b[1], BOLD, 58, WHITE, 1285, p, dy)
        else:
            im = outro_amber(t - intro - sum(durs), l1, l2)
        return fade_in(im, t, INK, 0.2)
    return f, dur


# ---------------------------------------------------------------- template: tips (navy cards)
def tips(d):
    items = d["items"]
    n = len(items)
    intro = max(2.6, hold(d["title"], d.get("sub", "Quick and practical.")))
    appear = [0.6]                       # each tip appears after the previous one has had its read time
    for it in items[:-1]:
        appear.append(appear[-1] + hold(it))
    listd = appear[-1] + hold(items[-1]) + 1.5   # last tip gets its read time, then the whole list lingers
    dur = intro + listd + OUTRO_D

    def f(t):
        if t < intro:
            im = background()
            glow(im, W // 2, 900, 460, AMBER, 0.3)
            p, dy = reveal(t, 0.2)
            put_text(im, d["title"][0], MED, 70, WHITE, 800, p, dy)
            p, dy = reveal(t, 0.8)
            put_text(im, d["title"][1], BOLD, 130, AMBER, 960, p, dy)
            p, dy = reveal(t, 1.4)
            put_text(im, d.get("sub", "Quick and practical."), REG, 46, SOFT, 1110, p, dy)
        elif t < intro + listd:
            tt = t - intro
            im = background()
            put_text(im, d["title"][1], BOLD, 62, AMBER, 300, ease(tt / 0.5))
            for i, txt in enumerate(items):
                p = ease((tt - appear[i]) / 0.5)
                if p <= 0:
                    continue
                y = 460 + i * 250
                pill(im, (70 + int((1 - p) * 700), y, 1010 + int((1 - p) * 700), y + 200), CARD, alpha=p, radius=36)
                dd = ImageDraw.Draw(im)
                x0 = int((1 - p) * 700)
                dd.ellipse([110 + x0, y + 50, 210 + x0, y + 150], fill=AMBER)
                put_text(im, str(i + 1), BOLD, 56, INK, y + 100, p, 0, cx=160 + x0)
                lines = txt if isinstance(txt, list) else [txt]
                for k, ln in enumerate(lines):
                    put_text(im, ln, MED if len(lines) > 1 else MED, 40, WHITE, y + 100 + (k - (len(lines) - 1) / 2) * 56, p, 0, cx=640 + x0)
        else:
            im = background()
            glow(im, W // 2, 420, 380, AMBER, 0.3)
            closing(im, t - intro - listd)
            p, dy = reveal(t - intro - listd, 2.6)
            put_text(im, "Follow for a new tip every day", BOLD, 44, AMBER, 1580, p, dy)
        return fade_in(im, t)
    return f, dur


# ---------------------------------------------------------------- template: search (11 PM concept)
def search(d):
    q = d["query"]
    comps = d.get("competitors", [["Competitor A", "4.8", "230 reviews"], ["Competitor B", "4.7", "180 reviews"], ["Competitor C", "4.6", "95 reviews"]])
    dur = 14.2 + OUTRO_D

    def f(t):
        if t < 2.4:
            im = background()
            glow(im, W // 2, 900, 460, HALO, 0.35)
            p, dy = reveal(t, 0.2)
            put_text(im, d.get("time", "11 PM."), BOLD, 200, AMBER, 820, p, dy)
            p, dy = reveal(t, 0.9)
            put_text(im, "A customer is searching.", MED, 58, WHITE, 1010, p, dy)
        elif t < 14.2:
            im = background()
            tt = t - 2.4
            nn = int(max(0, min(len(q), (tt - 0.3) * 14)))
            pill(im, (60, 330, 1020, 480), (245, 247, 252), radius=75)
            dd = ImageDraw.Draw(im)
            dd.ellipse([110, 378, 158, 426], outline=(120, 130, 150), width=7)
            dd.line([(152, 422), (176, 446)], fill=(120, 130, 150), width=7)
            lay = text_layer(q[:nn] + ("|" if int(tt * 2) % 2 == 0 and nn < len(q) else ""), font(MED, 40), (30, 40, 65))
            im.paste(lay, (210, 405), lay)
            for i, (nm, rt, rv) in enumerate(comps):
                pr = ease((tt - 2.6 - i * 0.7) / 0.5)
                if pr <= 0:
                    continue
                y = 580 + i * 220 + int((1 - pr) * 60)
                pill(im, (60, y, 1020, y + 190), (240, 244, 250), alpha=pr, radius=30)
                dd = ImageDraw.Draw(im)
                put_text(im, nm, BOLD, 44, (20, 30, 55), y + 62, pr, 0, cx=330)
                for s in range(5):
                    star(dd, 135 + s * 48, y + 130, 19, (255, 176, 32))
                put_text(im, f"{rt}  ({rv})", REG, 34, (80, 90, 115), y + 130, pr, 0, cx=640)
            hp = ease((tt - 5.0) / 0.5)
            fp = ease((tt - 9.2) / 0.6)
            y = 580 + 3 * 220
            if hp > 0 and fp < 1:
                lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                dd = ImageDraw.Draw(lay)
                x0, y0, x1, y1 = 60, y, 1020, y + 190
                col = (255, 255, 255, int(160 * hp))
                for xx in range(x0, x1, 40):
                    dd.line([(xx, y0), (min(xx + 20, x1), y0)], fill=col, width=4)
                    dd.line([(xx, y1), (min(xx + 20, x1), y1)], fill=col, width=4)
                for yy in range(y0, y1, 40):
                    dd.line([(x0, yy), (x0, min(yy + 20, y1))], fill=col, width=4)
                    dd.line([(x1, yy), (x1, min(yy + 20, y1))], fill=col, width=4)
                im.paste(lay, (0, 0), lay)
                put_text(im, "Your business?", MED, 48, WHITE, y + 95, hp * (1 - fp))
            if fp > 0:
                pill(im, (60, y, 1020, y + 190), AMBER, alpha=fp, radius=30)
                dd = ImageDraw.Draw(im)
                put_text(im, "Your business", BOLD, 44, INK, y + 62, fp, 0, cx=330)
                for s in range(5):
                    star(dd, 135 + s * 48, y + 130, 19, INK)
                put_text(im, "4.9  (found first)", REG, 34, INK, y + 130, fp, 0, cx=700)
            p, dy = reveal(tt, 6.0)
            put_text(im, "Customers pick whoever they find.", MED, 44, SOFT, 1560, p * (1 - ease((tt - 9.2) / 0.4)), dy)
            p, dy = reveal(tt, 9.8)
            put_text(im, "Be the one they find.", BOLD, 66, AMBER, 1620, p, dy)
            p, dy = reveal(tt, 10.2, 0.4)
            put_text(im, "Illustration only", REG, 28, SOFT, 1840, p)
        else:
            im = background()
            glow(im, W // 2, 420, 380, AMBER, 0.3)
            closing(im, t - 14.2, line2="Local search  |  Ads  |  Social media  |  Websites")
        return fade_in(im, t)
    return f, dur



# ---------------------------------------------------------------- new layouts (15 Dec 2026): chat, quiz, makeover
def fit(txt, base, maxw=900):
    """Largest font size (up to base) that keeps the line within maxw pixels (Poppins bold is about 0.62 em a letter)."""
    return min(base, int(maxw / (0.62 * max(1, len(txt)))))


def _tick(dd, cx, cy, col, w=9):
    dd.line([(cx - 20, cy), (cx - 6, cy + 15), (cx + 22, cy - 16)], fill=col, width=w, joint="curve")


def _cross(dd, cx, cy, col, w=9):
    dd.line([(cx - 16, cy - 16), (cx + 16, cy + 16)], fill=col, width=w)
    dd.line([(cx + 16, cy - 16), (cx - 16, cy + 16)], fill=col, width=w)


def _dark_outro(tt, extra="Follow for a new tip every day"):
    im = background()
    glow(im, W // 2, 420, 380, AMBER, 0.3)
    closing(im, tt)
    p, dy = reveal(tt, 2.6)
    put_text(im, extra, BOLD, 44, AMBER, 1580, p, dy)
    return im


def chat(d):
    """A customer chat: messages arrive, the owner's slow (or fast) reply decides the sale."""
    msgs = d["msgs"]                       # [who, text, time]; who: them / me / note
    title = d["title"]
    end = d["end"]
    intro = 0.0   # no title card: the chat is on screen from the first frame
    appear = [0.3]
    for m in msgs[:-1]:
        appear.append(appear[-1] + hold(m[1], base=0.7, floor=1.6))
    chat_d = appear[-1] + hold(msgs[-1][1], base=0.7, floor=1.6) + 0.4
    end_d = hold(end) + 1.2
    dur = intro + chat_d + end_d + OUTRO_D

    def f(t):
        if t < intro:
            im = background()
            glow(im, W // 2, 900, 460, HALO, 0.35)
            p, dy = reveal(t, 0.2)
            put_text(im, title[0], MED, 70, WHITE, 800, p, dy)
            p, dy = reveal(t, 0.8)
            put_text(im, title[1], BOLD, fit(title[1], 118), AMBER, 960, p, dy)
            p, dy = reveal(t, 1.4)
            put_text(im, d.get("sub", "A chat you may know."), REG, 46, SOFT, 1110, p, dy)
        elif t < intro + chat_d + end_d:
            tt = t - intro
            im = background()
            glow(im, W // 2 + int(120 * math.sin(tt * 0.9)), 1000, 520, HALO, 0.25)
            pill(im, (0, 250, W, 400), CARD, radius=0)
            dd = ImageDraw.Draw(im)
            dd.ellipse([70, 285, 150, 365], fill=AMBER)
            hook = title[0] + " " + title[1]
            put_text(im, hook, BOLD, fit(hook, 56, 860), WHITE, 310, 1.0, 0, cx=590)
            put_text(im, "WhatsApp enquiry  |  " + d.get("contact", "New customer"), REG, 30, SOFT, 360, 1.0, 0, cx=590)
            y = 470
            for i, (who, txt, tm) in enumerate(msgs):
                p = ease((tt - appear[i]) / 0.4)
                if who == "them" and p <= 0 and tt > appear[i] - 0.9:
                    for k_ in range(3):
                        r_ = 9 + 4 * math.sin(tt * 9 + k_ * 1.2)
                        ImageDraw.Draw(im).ellipse([100 + k_ * 36 - r_, y + 60 - r_, 100 + k_ * 36 + r_, y + 60 + r_], fill=(240, 244, 250))
                if who == "note":
                    if p > 0:
                        lay = text_layer(txt, font(MED, 36), SOFT)
                        pill(im, (W // 2 - lay.width // 2 - 40, y, W // 2 + lay.width // 2 + 40, y + 84), CARD, alpha=p, radius=42)
                        put_text(im, txt, MED, 36, SOFT, y + 42, p)
                    y += 115
                    continue
                lay = text_layer(txt, font(MED, 44), INK)
                bw = lay.width + 90
                mine = who == "me"
                x1 = W - 60 if mine else 60 + bw
                x0 = x1 - bw
                if p > 0:
                    off = int((1 - p) * 60) * (1 if mine else -1)
                    pill(im, (x0 + off, y, x1 + off, y + 120), AMBER if mine else (240, 244, 250), alpha=p, radius=44)
                    put_text(im, txt, MED, 44, INK, y + 60, p, 0, cx=(x0 + x1) // 2 + off)
                    put_text(im, tm, REG, 28, SOFT, y + 146, p, 0, cx=(x1 - 60 if mine else x0 + 60) + off)
                y += 190
            ep = ease((tt - chat_d) / 0.6)
            if ep > 0:
                pill(im, (70, 1190, 1010, 1490), (0, 0, 0), alpha=0.35 * ep, radius=48)
                put_text(im, end[0], BOLD, 72, AMBER, 1270, ep, (1 - ep) * 30)
                put_text(im, end[1], BOLD, 72, WHITE, 1365, ep, (1 - ep) * 30)
                put_text(im, "Illustration only", REG, 28, SOFT, 1455, ep)
        else:
            im = _dark_outro(t - intro - chat_d - end_d)
        return im
    return f, dur


def quiz(d):
    """Two businesses side by side; viewers guess who gets the call, then the answer appears."""
    q = d["q"]
    cards = [d["a"], d["b"]]
    win = 0 if d.get("win", "a") == "a" else 1
    l1, l2 = d.get("outro", ["Be the one", "they choose."])
    intro = 0.0   # no title card: the question and first card are on screen straight away
    ra = 0.5 + hold([p[0] for p in cards[0]["pts"]], base=0.8)
    rb = hold([p[0] for p in cards[1]["pts"]], base=0.8)
    think = 1.8
    reveal_d = hold(d["answer"]) + 1.0
    body = ra + rb + think + reveal_d
    dur = intro + body + OUTRO_D
    ys = [420, 960]

    def card(im, k, tt, start, dim=0.0):
        c = cards[k]
        p, dy = reveal(tt, start)
        if p <= 0:
            return
        y0 = ys[k]
        fill = (255, 244, 215) if k == 0 else INK
        txt = INK if k == 0 else WHITE
        pill(im, (70, y0, 1010, y0 + 470), fill, alpha=p, radius=48, outline=INK)
        put_text(im, c["name"], BOLD, 54, txt if k else INK, y0 + 70, p, dy)
        dd = ImageDraw.Draw(im)
        for i, (line, ok) in enumerate(c["pts"]):
            pp = ease((tt - start - 0.5 - i * 0.55) / 0.4)
            if pp <= 0:
                continue
            yy = y0 + 180 + i * 100
            col = (46, 170, 96) if ok else (222, 60, 60)
            (_tick if ok else _cross)(dd, 140, yy, col)
            put_text(im, line, MED, 42, txt, yy, pp, 0, cx=540 + 90 - 90)
        if dim > 0:
            ov = Image.new("RGB", (W, 470), (0, 0, 0))
            reg = im.crop((70, y0, 1010, y0 + 470))
            im.paste(Image.blend(reg, ov.crop((0, 0, 940, 470)), dim), (70, y0))

    def f(t):
        if t < intro:
            im = amber_bg()
            p, dy = reveal(t, 0.1)
            put_text(im, q[0], BOLD, 70, INK, 740, p, dy)
            p, dy = reveal(t, 0.7)
            put_text(im, q[1], BOLD, fit(q[1], 108), WHITE, 900, p, dy)
        elif t < intro + body:
            tt = t - intro
            im = amber_bg()
            put_text(im, q[0], BOLD, 46, INK, 275, 1.0)
            put_text(im, q[1], BOLD, fit(q[1], 70, 880), WHITE, 345, 1.0)
            card(im, 0, tt, 0.1)
            card(im, 1, tt, ra)
            tq = ra + rb
            if tt > tq:
                pq = ease((tt - tq) / 0.4)
                if tt < tq + think:
                    secs = int(tq + think - tt) + 1
                    put_text(im, "Who gets the call?", BOLD, 60, INK, 1540, pq)
                    put_text(im, str(min(3, secs)), BOLD, 90, WHITE, 1640, pq)
            if tt > tq + think:
                ta = tt - tq - think
                pa = ease(ta / 0.5)
                loser = 1 - win
                reg = im.crop((70, ys[loser], 1010, ys[loser] + 470))
                im.paste(Image.blend(reg, Image.new("RGB", reg.size, (0, 0, 0)), 0.45 * pa), (70, ys[loser]))
                cx = 540
                dd = ImageDraw.Draw(im)
                gx0, gy0, gx1, gy1 = 70, ys[win], 1010, ys[win] + 470
                for k_ in range(int(14 * pa)):
                    dd.rounded_rectangle([gx0 - k_, gy0 - k_, gx1 + k_, gy1 + k_], radius=48, outline=(46, 170, 96), width=2)
                dd.ellipse([gx1 - 110, gy0 - 40, gx1 + 10, gy0 + 80], fill=(46, 170, 96), outline=WHITE, width=6)
                _tick(dd, gx1 - 50, gy0 + 20, WHITE, 10)
                put_text(im, d["answer"][0], BOLD, 56, INK, 1530, pa, (1 - pa) * 30)
                put_text(im, d["answer"][1], BOLD, 56, WHITE, 1610, pa, (1 - pa) * 30)
                put_text(im, "Illustration only", REG, 28, SOFT if False else INK, 1690, pa)
        else:
            im = outro_amber(t - intro - body, l1, l2)
        return fade_in(im, t, INK, 0.2)
    return f, dur


def makeover(d):
    """A business profile card that fills in field by field, each one ticked."""
    fields = d["fields"]               # [label, value]
    title, end = d["title"], d["end"]
    intro = 0.0   # no title card: the profile card is on screen from the first frame
    ap = [1.4]
    for lab, val in fields[:-1]:
        ap.append(ap[-1] + hold(lab, val, base=0.9))
    mk = ap[-1] + hold(fields[-1][0], fields[-1][1], base=0.9) + hold(end) + 0.8
    dur = intro + mk + OUTRO_D

    def f(t):
        if t < intro:
            im = background()
            glow(im, W // 2, 900, 460, AMBER, 0.3)
            p, dy = reveal(t, 0.2)
            put_text(im, title[0], MED, 70, WHITE, 800, p, dy)
            p, dy = reveal(t, 0.8)
            put_text(im, title[1], BOLD, fit(title[1], 118), AMBER, 960, p, dy)
            p, dy = reveal(t, 1.4)
            put_text(im, d.get("sub", "Fix it in one afternoon."), REG, 46, SOFT, 1110, p, dy)
        elif t < intro + mk:
            tt = t - intro
            im = background()
            glow(im, W // 2 + int(120 * math.sin(tt * 0.9)), 900, 500, AMBER, 0.18)
            put_text(im, title[0], MED, 48, WHITE, 275, 1.0)
            put_text(im, title[1], BOLD, fit(title[1], 76, 880), AMBER, 350, 1.0)
            pill(im, (60, 430, 1020, 1430), CARD, radius=56)
            dd = ImageDraw.Draw(im)
            put_text(im, d["biz"], BOLD, 50, WHITE, 505, 1.0)
            for s in range(5):
                star(dd, 380 + s * 78, 570, 26, AMBER)
            for i, (lab, val) in enumerate(fields):
                y = 640 + i * 190
                done = ease((tt - ap[i]) / 0.5)
                pill(im, (100, y, 980, y + 165), NAVY1, radius=36, outline=SOFT if done < 0.5 else None)
                put_text(im, lab, MED, 34, SOFT, y + 48, 1.0, 0, cx=330)
                if done < 0.5:
                    put_text(im, "Missing", MED, 44, (230, 110, 110), y + 108, 1.0 - done * 2, 0, cx=330)
                    dd.ellipse([860, y + 48, 930, y + 118], outline=(230, 110, 110), width=6)
                if done > 0:
                    put_text(im, val, BOLD, 44, WHITE, y + 108, done, (1 - done) * 20, cx=480)
                    dd.ellipse([860, y + 48, 930, y + 118], fill=(46, 170, 96))
                    _tick(dd, 895, y + 84, WHITE, 8)
            ep = ease((tt - ap[-1] - hold(fields[-1][0], fields[-1][1], base=0.9)) / 0.6)
            if ep > 0:
                put_text(im, end[0], BOLD, 62, AMBER, 1510, ep, (1 - ep) * 30)
                put_text(im, end[1], BOLD, 62, WHITE, 1595, ep, (1 - ep) * 30)
                put_text(im, "Illustration only", REG, 28, SOFT, 1700, ep)
        else:
            im = _dark_outro(t - intro - mk)
        return fade_in(im, t)
    return f, dur



# ---------------------------------------------------------------- 20 Dec 2026 layouts: types, reveal, demo, confess
# All four open on a real scene (no title card), keep text inside y 250 to 1520, and give 10 to 15 s with the closing card and cover.
def _hook_band(im, title, tt=0.0):
    pill(im, (0, 250, W, 420), CARD, radius=0)
    hook = title[0] + " " + title[1]
    put_text(im, hook, BOLD, fit(hook, 58, 940), WHITE, 335, 1.0)


def _end_box(im, end, ep, y0=1290):
    if ep <= 0:
        return
    pill(im, (70, y0, 1010, y0 + 190), (0, 0, 0), alpha=0.35 * ep, radius=48)
    put_text(im, end[0], BOLD, 62, AMBER, y0 + 62, ep, (1 - ep) * 30)
    put_text(im, end[1], BOLD, 62, WHITE, y0 + 138, ep, (1 - ep) * 30)
    put_text(im, "Illustration only", REG, 26, SOFT, y0 + 218, ep)


def types(d):
    """Types of owners: three cards slide in one by one, then a closing question."""
    rows, title, end = d["rows"], d["title"], d["end"]       # rows: [name, line]
    ap = [0.3]
    for nm, ln in rows[:-1]:
        ap.append(ap[-1] + hold(nm, ln, base=0.5, floor=1.8))
    t_end = ap[-1] + hold(rows[-1][0], rows[-1][1], base=0.5, floor=1.8)
    body = t_end + hold(end, base=0.4, floor=1.6) + 0.4
    dur = body + OUTRO_D

    def f(t):
        if t < body:
            im = background()
            glow(im, W // 2 + int(140 * math.sin(t * 0.9)), 900, 520, HALO, 0.25)
            _hook_band(im, title)
            dd = ImageDraw.Draw(im)
            for i, (nm, ln) in enumerate(rows):
                p = ease((t - ap[i]) / 0.45)
                if p <= 0:
                    continue
                y = 480 + i * 250
                off = int((1 - p) * 140)
                pill(im, (60 + off, y, 1020 + off, y + 215), CARD, alpha=p, radius=44)
                dd.ellipse([100 + off, y + 55, 205 + off, y + 160], fill=AMBER)
                put_text(im, str(i + 1), BOLD, 64, INK, y + 107, p, 0, cx=152 + off)
                put_text(im, nm, BOLD, fit(nm, 54, 700), AMBER, y + 72, p, 0, cx=620 + off)
                put_text(im, ln, MED, fit(ln, 42, 700), WHITE, y + 148, p, 0, cx=620 + off)
            _end_box(im, end, ease((t - t_end) / 0.5), 1290)
        else:
            im = _dark_outro(t - body)
        return im
    return f, dur


def reveal_ba(d):
    """Before and after: a bar sweeps across and the weak page turns into the strong one."""
    title, end = d["title"], d["end"]
    bef, aft = d["before"], d["after"]                        # {"label", "items": [..]}
    t_b = hold(*bef["items"], base=0.8, floor=2.4)
    tw = 0.3 + t_b
    t_a = hold(*aft["items"], base=0.8, floor=2.4)
    t_end = tw + 0.6 + t_a
    body = t_end + hold(end, base=0.4, floor=1.6) + 0.4
    dur = body + OUTRO_D
    GREEN, REDC = (46, 170, 96), (214, 70, 70)

    def panel(t, kind, tt):
        im = background()
        glow(im, W // 2 + int(140 * math.sin(t * 0.9)), 900, 520, HALO, 0.22)
        _hook_band(im, title)
        spec = bef if kind == "b" else aft
        col = REDC if kind == "b" else GREEN
        pill(im, (60, 470, 1020, 1190), CARD, radius=56, outline=col)
        _chip(im, spec["label"].upper(), 560, col, WHITE, 46)
        dd = ImageDraw.Draw(im)
        for i, it in enumerate(spec["items"]):
            p = ease((tt - 0.02 - i * 0.5) / 0.3)
            if p <= 0:
                continue
            y = 700 + i * 220
            pill(im, (110, y, 970, y + 170), NAVY1, alpha=p, radius=36)
            dd.ellipse([140, y + 40, 230, y + 130], fill=col)
            if kind == "b":
                _cross(dd, 185, y + 85, WHITE, 9)
            else:
                _tick(dd, 185, y + 85, WHITE, 9)
            put_text(im, it, BOLD, fit(it, 48, 680), WHITE, y + 85, p, 0, cx=600)
        return im

    def f(t):
        if t < body:
            if t < tw:
                im = panel(t, "b", t)
            elif t < tw + 0.6:
                x = int(60 + (960) * ease((t - tw) / 0.6))
                im = panel(t, "b", t)
                a = panel(t, "a", 99)
                im.paste(a.crop((0, 0, x, H)), (0, 0))
                ImageDraw.Draw(im).rectangle([x - 8, 470, x + 8, 1190], fill=AMBER)
            else:
                im = panel(t, "a", t - tw - 0.6 + 0.3)
            _end_box(im, end, ease((t - t_end) / 0.5), 1290)
        else:
            im = _dark_outro(t - body)
        return im
    return f, dur


def demo(d):
    """A phone screen shows one setting being switched on, step by step, with a moving finger."""
    title, steps, res = d["title"], d["steps"], d["result"]
    ap = [0.3]
    for st in steps[:-1]:
        ap.append(ap[-1] + hold(st, base=0.8, floor=2.0))
    t_res = ap[-1] + hold(steps[-1], base=0.8, floor=2.0)
    body = t_res + hold(res, base=0.4, floor=1.8) + 0.4
    dur = body + OUTRO_D
    GREEN = (46, 170, 96)
    tog = [(790, 600 + i * 210) for i in range(len(steps))]

    def f(t):
        if t < body:
            im = background()
            glow(im, W // 2 + int(140 * math.sin(t * 0.9)), 900, 520, HALO, 0.22)
            put_text(im, title, BOLD, fit(title, 60, 940), WHITE, 315, 1.0)
            pill(im, (170, 400, 910, 1470), (16, 22, 34), radius=90, outline=SOFT)
            pill(im, (195, 430, 885, 1440), (245, 247, 252), radius=70)
            pill(im, (195, 430, 885, 540), AMBER, radius=70)
            put_text(im, d["app"], BOLD, 44, INK, 485, 1.0)
            dd = ImageDraw.Draw(im)
            for i, st in enumerate(steps):
                y = 600 + i * 210
                pill(im, (225, y - 70, 855, y + 70), (228, 232, 240), radius=36)
                put_text(im, st, MED, fit(st, 38, 400), (30, 40, 65), y, 1.0, 0, cx=470)
                on = ease((t - ap[i]) / 0.3)
                col = tuple(int(150 + (GREEN[k] - 150) * on) for k in range(3))
                if i < len(steps) - 1:      # earlier steps are taps: a circle that fills with a tick
                    dd.ellipse([745, y - 36, 817, y + 36], fill=col if on > 0 else (200, 206, 216))
                    if on > 0.5:
                        _tick(dd, 781, y, WHITE, 8)
                else:                       # the last step is the switch
                    dd.rounded_rectangle([730, y - 32, 830, y + 32], radius=32, fill=col)
                    kx = 762 + int(36 * on)
                    dd.ellipse([kx - 26, y - 26, kx + 26, y + 26], fill=(255, 255, 255))
            # finger: glides to each switch, taps, then rests
            pts = [(700, 1300)] + tog
            k = 0
            for i in range(len(steps)):
                if t >= ap[i] - 0.6:
                    k = i + 1
            a0, a1 = pts[k - 1] if k > 0 else pts[0], pts[k] if k > 0 else pts[0]
            st0 = (ap[k - 1] - 0.6) if k > 0 else 0
            q = ease((t - st0) / 0.55) if k > 0 else 0
            fx, fy = a0[0] + (a1[0] - a0[0]) * q, a0[1] + (a1[1] - a0[1]) * q
            if k > 0 and 0 <= t - ap[k - 1] < 0.4:
                r_ = 30 + int(60 * (t - ap[k - 1]) / 0.4)
                dd.ellipse([fx - r_, fy - r_, fx + r_, fy + r_], outline=AMBER, width=8)
            fl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(fl).ellipse([fx - 34, fy - 34, fx + 34, fy + 34], fill=(30, 40, 65, 150), outline=(255, 255, 255, 230), width=5)
            im.paste(fl, (0, 0), fl)
            rp = ease((t - t_res) / 0.5)
            if rp > 0:
                pill(im, (235, 1230, 845, 1390), GREEN, alpha=rp, radius=50)
                put_text(im, res[0], BOLD, 50, WHITE, 1285, rp, (1 - rp) * 20)
                put_text(im, res[1], BOLD, 50, WHITE, 1345, rp, (1 - rp) * 20)
            if t > t_res:
                put_text(im, "Illustration only", REG, 26, SOFT, 1500, ease((t - t_res) / 0.5))
        else:
            im = _dark_outro(t - body)
        return im
    return f, dur


def confess(d):
    """Big yellow confession lines, one thought at a time, with something always moving."""
    scenes = d["scenes"]                                     # [[l1, l2], ...]
    durs = [hold(a, b, base=0.7, floor=2.2) for a, b in scenes]
    body = sum(durs)
    dur = body + OUTRO_D

    def f(t):
        if t < body:
            i, tt = seg(t, durs)
            a, b = scenes[i]
            im = background()
            for k in range(5):
                x = int((t * 140 + k * 260) % (W + 400)) - 200
                ImageDraw.Draw(im).polygon([(x, H), (x + 70, H), (x + 470, 0), (x + 400, 0)], fill=tuple(min(255, c + 10) for c in NAVY2))
            glow(im, W // 2 + int(160 * math.sin(t * 1.1)), 940, 560, HALO, 0.28)
            p, dy = reveal(tt, 0.0, 0.4)
            out = 1.0 - ease((tt - (durs[i] - 0.25)) / 0.25)
            put_text(im, a, BOLD, fit(a, 92, 940), AMBER, 740, p * out, dy)
            p, dy = reveal(tt, 0.35, 0.4)
            put_text(im, b, BOLD, fit(b, 92, 940), WHITE, 880, p * out, dy)
            frac = tt / durs[i]
            ImageDraw.Draw(im).rounded_rectangle([140, 1380, 140 + int(800 * frac), 1394], radius=7, fill=AMBER)
            put_text(im, "Illustration only", REG, 26, SOFT, 1490, 1.0)
        else:
            im = _dark_outro(t - body)
        return im
    return f, dur


# ---------------------------------------------------------------- cover frame (shown first, used as Reel cover)
COVER_D = 1.0  # seconds the cover is held at the END of the video (audit rule 2: frame one is a real scene)
# Instagram grid crops to the centre 3:4 (y 240..1680), so keep everything in that band.


def _chip(im, txt, cy, fill, color, size=44):
    lay = text_layer(txt, font(BOLD, size), color)
    w, h = lay.width + 90, lay.height + 30
    pill(im, (W // 2 - w // 2, cy - h // 2, W // 2 + w // 2, cy + h // 2), fill, radius=h // 2)
    put_text(im, txt, BOLD, size, color, cy)


def _handle(im, dark):
    put_text(im, HANDLE, MED, 44, SOFT if dark else INK, 1590)


def cover_image(idea):
    d, tpl = idea["data"], idea["template"]
    set_theme(tpl)
    if tpl == "myths":
        topic = re.sub(r"\s*myths?$", "", d.get("title", idea["title"]), flags=re.I).strip()
        im = amber_bg()
        _chip(im, "BELIEVE THESE?", 330, INK, AMBER, 46)
        put_text(im, str(len(d["pairs"])), BOLD, 520, INK, 700)
        put_text(im, "MYTHS", BOLD, 210, INK, 1000)
        put_text(im, "about " + topic.lower(), BOLD, 70, WHITE, 1160)
        stamp(im, "BUSTED", 660, 1360, 100, RED, 8, 1.0)
        put_text(im, "that cost you customers", MED, 46, INK, 1530)
        _handle(im, False)
    elif tpl == "vs":
        im = amber_bg()
        _chip(im, d.get("topic", idea["title"]).upper(), 330, INK, AMBER, 44)
        pill(im, (70, 430, 1010, 800), (255, 244, 215), radius=48, outline=INK)
        put_text(im, "THE OWNER", MED, 48, (120, 90, 20), 520)
        put_text(im, "THINKS", BOLD, 140, INK, 660)
        ImageDraw.Draw(im).ellipse([440, 810, 640, 1010], fill=WHITE, outline=INK, width=8)
        put_text(im, "VS", BOLD, 90, INK, 910)
        pill(im, (70, 1020, 1010, 1390), INK, radius=48)
        put_text(im, "THE CUSTOMER", MED, 48, AMBER, 1110)
        put_text(im, "DOES", BOLD, 140, WHITE, 1250)
        put_text(im, "Spot the gap", BOLD, 50, INK, 1500)
        _handle(im, False)
    elif tpl == "tips":
        a, b = d["title"]
        im = background()
        glow(im, W // 2, 880, 520, AMBER, 0.35)
        _chip(im, "SAVE THIS", 330, AMBER, INK, 46)
        put_text(im, a, MED, 84, WHITE, 640)
        put_text(im, b.upper(), BOLD, 150 if len(b) < 11 else 120, AMBER, 820)
        dd = ImageDraw.Draw(im)
        for i, it in enumerate(d["items"][:4]):
            y = 1050 + i * 120
            dd.ellipse([180, y - 36, 252, y + 36], fill=AMBER)
            put_text(im, str(i + 1), BOLD, 40, INK, y, cx=216)
            lay = text_layer(" ".join(it) if isinstance(it, list) else it, font(MED, 40), WHITE)
            im.paste(lay, (310, int(y - lay.height / 2)), lay)
        _handle(im, True)
    elif tpl == "chat":
        im = background()
        glow(im, W // 2, 880, 520, HALO, 0.35)
        _chip(im, d.get("topic", "REPLY FAST").upper(), 330, AMBER, INK, 46)
        put_text(im, d["title"][0], MED, 70, WHITE, 560)
        put_text(im, d["title"][1], BOLD, fit(d["title"][1], 110), AMBER, 700)
        pill(im, (60, 860, 760, 1000), (240, 244, 250), radius=44)
        put_text(im, d["msgs"][0][1], MED, 40, INK, 930, cx=410)
        pill(im, (300, 1060, 1020, 1200), AMBER, radius=44)
        put_text(im, "...", BOLD, 70, INK, 1130, cx=660)
        put_text(im, d["end"][0], BOLD, fit(d["end"][0], 58, 900), AMBER, 1400)
        put_text(im, d["end"][1], BOLD, fit(d["end"][1], 58, 900), WHITE, 1475)
        _handle(im, True)
    elif tpl == "quiz":
        im = amber_bg()
        _chip(im, "QUICK QUIZ", 330, INK, AMBER, 46)
        put_text(im, d["q"][0], BOLD, 70, INK, 560)
        put_text(im, d["q"][1], BOLD, fit(d["q"][1], 100), WHITE, 700)
        pill(im, (70, 850, 520, 1330), (255, 244, 215), radius=48, outline=INK)
        put_text(im, d["a"]["name"], BOLD, 50, INK, 960, cx=295)
        put_text(im, "A", BOLD, 200, INK, 1170, cx=295)
        pill(im, (560, 850, 1010, 1330), INK, radius=48)
        put_text(im, d["b"]["name"], BOLD, 50, WHITE, 960, cx=785)
        put_text(im, "B", BOLD, 200, AMBER, 1170, cx=785)
        put_text(im, "Guess before the end", BOLD, 50, INK, 1500)
        _handle(im, False)
    elif tpl == "makeover":
        im = background()
        glow(im, W // 2, 880, 520, AMBER, 0.35)
        _chip(im, "FIX THIS TODAY", 330, AMBER, INK, 46)
        put_text(im, d["title"][0], MED, 70, WHITE, 560)
        put_text(im, d["title"][1], BOLD, fit(d["title"][1], 100), AMBER, 700)
        dd = ImageDraw.Draw(im)
        for i, (lab, val) in enumerate(d["fields"][:4]):
            y = 900 + i * 150
            pill(im, (120, y, 960, y + 120), CARD, radius=36)
            put_text(im, lab, MED, 40, WHITE, y + 60, cx=380)
            dd.ellipse([820, y + 25, 890, y + 95], fill=(46, 170, 96))
            _tick(dd, 855, y + 60, WHITE, 8)
        _handle(im, True)
    elif tpl in ("types", "reveal", "demo", "confess"):
        im = background()
        glow(im, W // 2, 880, 520, HALO, 0.35)
        chip = {"types": "WHICH ARE YOU?", "reveal": "BEFORE AND AFTER", "demo": "DO THIS TODAY", "confess": "ADMIT IT"}[tpl]
        _chip(im, chip, 330, AMBER, INK, 46)
        if tpl == "confess":
            a, b = d["scenes"][0]
            put_text(im, a, BOLD, fit(a, 86, 920), AMBER, 700)
            put_text(im, b, BOLD, fit(b, 86, 920), WHITE, 820)
            put_text(im, "Send this to an owner who...", MED, 46, SOFT, 1150)
        else:
            t0, t1 = d["title"][0], d["title"][1] if "title" in d and isinstance(d["title"], list) else (d["title"], "")
            put_text(im, t0, MED, 70, WHITE, 560)
            put_text(im, t1, BOLD, fit(t1 or t0, 100), AMBER, 700)
            if tpl == "types":
                for i, (nm, ln) in enumerate(d["rows"][:3]):
                    y = 860 + i * 190
                    pill(im, (120, y, 960, y + 150), CARD, radius=40)
                    ImageDraw.Draw(im).ellipse([150, y + 30, 240, y + 120], fill=AMBER)
                    put_text(im, str(i + 1), BOLD, 52, INK, y + 75, cx=195)
                    put_text(im, nm, BOLD, fit(nm, 46, 600), WHITE, y + 75, cx=600)
            elif tpl == "reveal":
                pill(im, (100, 880, 520, 1280), CARD, radius=44, outline=RED)
                put_text(im, d["before"]["label"], BOLD, 50, WHITE, 960, cx=310)
                put_text(im, "X", BOLD, 170, RED, 1130, cx=310)
                pill(im, (560, 880, 980, 1280), CARD, radius=44, outline=(46, 170, 96))
                put_text(im, d["after"]["label"], BOLD, 50, WHITE, 960, cx=770)
                put_text(im, "OK", BOLD, 130, (46, 170, 96), 1130, cx=770)
            else:
                pill(im, (300, 840, 780, 1400), (245, 247, 252), radius=60)
                dd = ImageDraw.Draw(im)
                for i in range(3):
                    y = 960 + i * 130
                    pill(im, (330, y - 40, 750, y + 40), (228, 232, 240), radius=24)
                    dd.rounded_rectangle([660, y - 24, 730, y + 24], radius=24, fill=(46, 170, 96))
        _handle(im, True)
    elif tpl == "search":
        im = background()
        glow(im, W // 2, 760, 520, HALO, 0.4)
        put_text(im, d.get("time", "11 PM."), BOLD, 330, AMBER, 560)
        put_text(im, "A customer is searching", MED, 58, WHITE, 800)
        pill(im, (80, 920, 1000, 1070), (245, 247, 252), radius=75)
        dd = ImageDraw.Draw(im)
        dd.ellipse([125, 967, 173, 1015], outline=(120, 130, 150), width=7)
        dd.line([(167, 1011), (191, 1035)], fill=(120, 130, 150), width=7)
        q = d["query"]
        put_text(im, q, MED, 40 if len(q) < 24 else 34, (30, 40, 65), 995, cx=600)
        put_text(im, "Will they find YOU?", BOLD, 84, AMBER, 1260)
        for s_ in range(5):
            star(dd, 330 + s_ * 105, 1420, 36, AMBER)
        _handle(im, True)
    return im


TEMPLATES = {"types": types, "reveal": reveal_ba, "demo": demo, "confess": confess, "myths": myths, "vs": vs, "tips": tips, "search": search, "chat": chat, "quiz": quiz, "makeover": makeover}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]


def load():
    cal = json.load(open(os.path.join(ROOT, "calendar.json"), encoding="utf-8"))
    posted_p = os.path.join(ROOT, "posted.json")
    posted = json.load(open(posted_p)) if os.path.exists(posted_p) else []
    return cal, posted


def render_video(fn, dur, out, cover=None):
    tmp = out[:-4] + ".part.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-an", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cb = cover.tobytes() if cover is not None else None
    for i in range(int(dur * FPS)):
        pr.stdin.write(fn(i / FPS).tobytes())
    for _ in range(int(COVER_D * FPS) if cb else 0):
        pr.stdin.write(cb)
    pr.stdin.close()
    if pr.wait() != 0:
        sys.exit("ffmpeg failed")
    os.rename(tmp, out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--next", action="store_true")
    ap.add_argument("--id", type=int)
    ap.add_argument("--stills", type=int)
    ap.add_argument("--cover", action="store_true", help="with --id: write cover PNG only")
    a = ap.parse_args()
    cal, posted = load()
    idea = None
    if a.id or a.stills:
        want = a.id or a.stills
        idea = next(x for x in cal if x["id"] == want)
    else:
        # no more myths; never the same format twice in a row
        last_tpl = next((x["template"] for x in cal if posted and x["id"] == posted[-1]), None)
        pool = [x for x in cal if x["id"] not in posted and x["template"] != "myths"]
        idea = next((x for x in pool if x["template"] != last_tpl), None) or next(iter(pool), None)
        if not idea:
            sys.exit("NO_IDEAS_LEFT: add more ideas to calendar.json")
    simple_check(idea)
    global PALETTE_INDEX
    PALETTE_INDEX = posted.index(idea["id"]) if idea["id"] in posted else len(posted)
    set_theme(idea["template"])
    fn, dur = TEMPLATES[idea["template"]](idea["data"])
    if a.cover:
        os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
        p = os.path.join(ROOT, "out", f"cover_{idea['id']}.png")
        cover_image(idea).save(p)
        print(p)
        return
    if a.stills:
        pts = [1.0, dur * 0.3, dur * 0.55, dur - 3.0]
        ims = [fn(t).resize((360, 640)) for t in pts]
        sheet = Image.new("RGB", (360 * len(ims), 640))
        for i, im in enumerate(ims):
            sheet.paste(im, (360 * i, 0))
        os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
        p = os.path.join(ROOT, "out", f"stills_{idea['id']}.png")
        sheet.save(p)
        print(p)
        return
    os.makedirs(os.path.join(ROOT, "reels"), exist_ok=True)
    name = f"reel-{idea['id']:03d}-{slug(idea['title'])}.mp4"
    out_path = os.path.join(ROOT, "reels", name)
    cov = cover_image(idea)
    os.makedirs(os.path.join(ROOT, "covers"), exist_ok=True)
    cov.save(os.path.join(ROOT, "covers", name[:-4] + ".png"))
    render_video(fn, dur, out_path, cov)
    dur += COVER_D
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from music import add_music
    add_music(out_path, idea["id"])
    caption = idea["caption"].strip() + "\n\n" + " ".join(idea["tags"])
    print(json.dumps({"id": idea["id"], "file": f"reels/{name}", "caption": caption, "duration": dur}))


if __name__ == "__main__":
    main()
