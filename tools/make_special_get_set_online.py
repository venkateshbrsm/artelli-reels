#!/usr/bin/env python3
"""One-off reel: Get. Set. Online."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import ImageDraw
from make_reel import (amber_bg, closing, fade_in, render_video, ROOT, HANDLE, INK)
from brand import *
from music import add_music

def scene(t, lines, gy=900, col=AMBER, strength=0.3):
    im = background()
    glow(im, W // 2, gy, 500, col, strength)
    for txt, path, size, color, y, start in lines:
        p, dy = reveal(t, start)
        put_text(im, txt, path, size, color, y, p, dy)
    return im

def step(t, num, word, a, b):
    im = background()
    glow(im, W // 2, 800, 520, AMBER, 0.2 + 0.1 * num)
    d = ImageDraw.Draw(im)
    for i in range(3):
        x = W // 2 - 150 + i * 150
        d.ellipse([x - 28, 392, x + 28, 448], fill=AMBER if i < num else (50, 75, 110))
    p, dy = reveal(t, 0.05, 0.35)
    put_text(im, word, BOLD, 290 if len(word) < 4 else 200, AMBER, 780, p, dy)
    p, dy = reveal(t, 0.5)
    put_text(im, a, BOLD, 62, WHITE, 1140, p, dy)
    p, dy = reveal(t, 0.9)
    put_text(im, b, REG, 50, SOFT, 1240, p, dy)
    return im

PARTS = [
    (4.2, lambda t: scene(t, [("You built it", BOLD, 100, WHITE, 720, 0.1),
                              ("with your own hands.", BOLD, 72, WHITE, 850, 0.5),
                              ("Late nights. Small savings.", REG, 52, SOFT, 1080, 1.5),
                              ("A big dream.", BOLD, 80, AMBER, 1210, 2.3)])),
    (4.2, lambda t: scene(t, [("And still you wonder...", MED, 58, SOFT, 700, 0.1),
                              ("\"Why don't more", BOLD, 82, WHITE, 890, 0.9),
                              ("people know", BOLD, 82, WHITE, 1000, 0.9),
                              ("about me?\"", BOLD, 82, WHITE, 1110, 0.9),
                              ("It's time.", BOLD, 90, AMBER, 1370, 2.5)], col=(90, 120, 255))),
    (3.0, lambda t: step(t, 1, "GET", "Get your own place.", "A website that is truly yours.")),
    (3.0, lambda t: step(t, 2, "SET", "Set up to be found.", "Google, photos, your story.")),
    (3.4, lambda t: step(t, 3, "ONLINE", "Open your doors to all.", "Let them find you and call you.")),
    (3.8, lambda t: scene(t, [("That first enquiry", BOLD, 82, WHITE, 760, 0.1),
                              ("from a stranger...", BOLD, 72, WHITE, 880, 0.5),
                              ("imagine that feeling.", MED, 58, SOFT, 1060, 1.4),
                              ("Your dream deserves", BOLD, 68, AMBER, 1300, 2.2),
                              ("to be seen.", BOLD, 68, AMBER, 1400, 2.2)], strength=0.45)),
]

def end(t):
    im = background()
    glow(im, W // 2, 420, 380, AMBER, 0.3)
    closing(im, t, y0=520)
    p, dy = reveal(t, 2.4)
    put_text(im, "Message us \"ONLINE\"", BOLD, 62, AMBER, 1480, p, dy)
    put_text(im, "for a free online audit", MED, 46, WHITE, 1570, p, dy)
    return im
PARTS.append((5.4, end))
DUR = sum(d for d, _ in PARTS)

def frame(t):
    for d, f in PARTS:
        if t < d:
            return fade_in(f(t), t, NAVY1, 0.25)
        t -= d
    return end(t)

def cover():
    im = amber_bg()
    put_text(im, "DREAMING OF GOING ONLINE?", BOLD, 48, INK, 400)
    put_text(im, "GET.", BOLD, 260, INK, 640)
    put_text(im, "SET.", BOLD, 260, INK, 930)
    put_text(im, "ONLINE.", BOLD, 220, WHITE, 1220)
    put_text(im, "Your dream deserves to be seen", MED, 46, INK, 1450)
    put_text(im, HANDLE, MED, 44, INK, 1590)
    return im

out = os.path.join(ROOT, "reels", "special-get-set-online.mp4")
c = cover()
c.save(os.path.join(ROOT, "covers", "special-get-set-online.png"))
render_video(frame, DUR, out, c)
add_music(out, 100)
from PIL import Image
pts = [2.8, 7.5, 9.8, 12.8, 16.0, 20.5, DUR - 1]
sheet = Image.new("RGB", (270 * 8, 480))
for i, im in enumerate([c] + [frame(x) for x in pts]):
    sheet.paste(im.resize((270, 480)), (270 * i, 0))
sheet.save(sys.argv[1])
print(DUR + 0.5)
