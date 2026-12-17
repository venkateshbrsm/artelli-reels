"""Assemble a 30-second 1080x1920 reel from stock clips with FFmpeg + Pillow, plus a separate cover image."""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from common import (W, H, FPS, SAFE, COVER_SAFE, BOLD, XBOLD, SEMI, MED, REG, run, duration, save_json, palette)
import music

_fc = {}


def font(path, size):
    k = (path, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]


# ---------------------------------------------------------------- timing
def timings(brand, reel):
    """Scene lengths so the visible (non-overlapping) part of every scene is 3-5 s and the total is exact."""
    T = reel.get("duration", brand.get("duration", 30.0))
    xf = brand.get("transition", 0.5)
    n = len(reel["scenes"])
    end_d = brand.get("end_duration", 5.4)
    n_f = sum(1 for s in reel["scenes"] if s.get("type") != "end")
    d_f = (T + (n - 1) * xf - end_d) / n_f
    durs = [end_d if s.get("type") == "end" else d_f for s in reel["scenes"]]
    starts, t = [], 0.0
    for i, d in enumerate(durs):
        starts.append(t)
        t += d - xf
    return T, xf, durs, starts


# ---------------------------------------------------------------- drawing helpers
def text_size(txt, f):
    bb = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), txt, font=f)
    return bb[2] - bb[0], bb[3] - bb[1], bb


def fit_font(lines, path, size, max_w):
    while size > 40 and max(text_size(l, font(path, size))[0] for l in lines) > max_w:
        size -= 2
    return font(path, size)


def draw_center(im, txt, f, color, cy, boxes, shadow=True, alpha=255):
    tw, th, bb = text_size(txt, f)
    x = (W - tw) // 2 - bb[0]
    y = int(cy - th / 2) - bb[1]
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((x + 3, y + 4), txt, font=f, fill=(0, 0, 0, 150))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).text((x, y), txt, font=f, fill=color + (alpha,))
    boxes.append([x + bb[0], y + bb[1], x + bb[2], y + bb[3], txt])


def vgradient(h, top_rgba, bot_rgba):
    g = Image.new("RGBA", (W, h))
    d = ImageDraw.Draw(g)
    for y in range(h):
        f = y / max(1, h - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(top_rgba[i] + (bot_rgba[i] - top_rgba[i]) * f) for i in range(4)))
    return g


def circle_photo(path, crop, size, ring_rgb, ring=8):
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(tuple(crop))
    im = ImageOps.fit(im, (size, size), Image.LANCZOS, centering=(0.5, 0.35))
    mask = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size * 4 - 1, size * 4 - 1], fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size + 2 * ring, size + 2 * ring), (0, 0, 0, 0))
    rm = Image.new("L", ((size + 2 * ring) * 4,) * 2, 0)
    ImageDraw.Draw(rm).ellipse([0, 0, (size + 2 * ring) * 4 - 1, (size + 2 * ring) * 4 - 1], fill=255)
    rm = rm.resize((size + 2 * ring,) * 2, Image.LANCZOS)
    out.paste(Image.new("RGBA", out.size, ring_rgb + (255,)), (0, 0), rm)
    out.paste(im, (ring, ring), mask)
    return out


def logo_card(brand, width, pal, pad=40, radius=36):
    """The brand's original logo, untouched, on a card of its own background colour (or None if the brand has no logo file)."""
    p = brand.get("assets", {}).get("logo")
    if not p:
        return None
    lg = Image.open(os.path.join(brand["_dir"], p)).convert("RGBA")
    if brand["assets"].get("logo_trim"):
        lg = lg.crop(tuple(brand["assets"]["logo_trim"]))
    lw = width - 2 * pad
    lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
    bg = tuple(brand["assets"].get("logo_bg", [255, 255, 255]))
    card = Image.new("RGBA", (width, lg.height + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle([0, 0, card.width - 1, card.height - 1], radius=radius, fill=bg + (255,),
                                           outline=pal["accent"] + (255,), width=3)
    card.alpha_composite(lg, (pad, pad))
    return card


def logo_badge(brand, size, pal):
    """Small corner badge: the logo's own icon (cropped from the original file) on its own background colour."""
    a = brand.get("assets", {})
    if not a.get("logo") or not a.get("icon_crop"):
        return None
    ic = Image.open(os.path.join(brand["_dir"], a["logo"])).convert("RGBA").crop(tuple(a["icon_crop"]))
    s = int(size * 0.66)
    ic = ImageOps.contain(ic, (s, s), Image.LANCZOS)
    bg = tuple(a.get("logo_bg", [255, 255, 255]))
    b = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).ellipse([0, 0, size * 4 - 1, size * 4 - 1], fill=255)
    m = m.resize((size, size), Image.LANCZOS)
    b.paste(Image.new("RGBA", (size, size), pal["accent"] + (255,)), (0, 0), m)
    inner = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    m2 = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m2).ellipse([12, 12, size * 4 - 13, size * 4 - 13], fill=255)
    inner.paste(Image.new("RGBA", (size, size), bg + (255,)), (0, 0), m2.resize((size, size), Image.LANCZOS))
    b.alpha_composite(inner)
    b.alpha_composite(ic, ((size - ic.width) // 2, (size - ic.height) // 2))
    return b


# ---------------------------------------------------------------- overlays
def scene_overlays(brand, reel, pal, i, sc, work):
    """Two PNGs per footage scene: a static frame layer (shading, badge, disclaimer) and the caption layer."""
    boxes = []
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    navy = pal["bg"]
    base.alpha_composite(vgradient(420, navy + (150,), navy + (0,)), (0, 0))
    base.alpha_composite(vgradient(1000, navy + (0,), navy + (235,)), (0, H - 1000))
    badge = logo_badge(brand, 112, pal)
    if badge:
        base.alpha_composite(badge, (SAFE["x0"], SAFE["y0"] + 10))
        boxes.append([SAFE["x0"], SAFE["y0"] + 10, SAFE["x0"] + 112, SAFE["y0"] + 122, "logo badge"])
    else:
        draw_left = brand["name"]
        f = font(BOLD, 40)
        ImageDraw.Draw(base).text((SAFE["x0"], SAFE["y0"] + 30), draw_left, font=f, fill=pal["accent"] + (255,))
        tw, th, bb = text_size(draw_left, f)
        boxes.append([SAFE["x0"], SAFE["y0"] + 30, SAFE["x0"] + tw, SAFE["y0"] + 30 + th + bb[1], draw_left])
    disc = brand.get("disclaimer")
    if disc:
        draw_center(base, disc, font(MED, 30), pal["text"], SAFE["y1"] - 30, boxes, shadow=True, alpha=200)
    cap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lines = sc["lines"]
    f1 = fit_font(lines, XBOLD, sc.get("size", 88), SAFE["x1"] - SAFE["x0"] - 40)
    lh = f1.size * 1.22
    y_end = SAFE["y1"] - 120
    y0 = y_end - lh * len(lines)
    # navy panel behind the caption so it stays readable over any footage, with a gold rule on top
    tw = max(text_size(l, f1)[0] for l in lines)
    px0, px1 = max(SAFE["x0"], (W - tw) // 2 - 48), min(SAFE["x1"], (W + tw) // 2 + 48)
    if px1 - px0 < tw + 40:  # keep the panel centred on the frame when the text is wide
        px0, px1 = (W - tw) // 2 - 24, (W + tw) // 2 + 24
    py0, py1 = int(y0 - 44), int(y_end + 30)
    panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(panel).rounded_rectangle([px0, py0, px1, py1], radius=34, fill=pal["bg"] + (205,))
    cap.alpha_composite(panel)
    ImageDraw.Draw(cap).rounded_rectangle([W // 2 - 60, py0 + 14, W // 2 + 60, py0 + 22], radius=4, fill=pal["accent"] + (255,))
    boxes.append([px0, py0, px1, py1, "caption panel"])
    for k, ln in enumerate(lines):
        col = pal["accent"] if k == len(lines) - 1 and len(lines) > 1 else pal["text"]
        draw_center(cap, ln, f1, col, int(y0 + 6 + lh * k + lh / 2), boxes, shadow=False)
    if sc.get("kicker"):
        draw_center(cap, sc["kicker"], font(SEMI, 40), pal["text"], int(y0 - 100), boxes, alpha=230)
    p1, p2 = os.path.join(work, f"ov_{i}_base.png"), os.path.join(work, f"ov_{i}_cap.png")
    base.save(p1)
    cap.save(p2)
    return p1, p2, boxes


def render_footage_scene(brand, pal, i, sc, d, clip, work):
    p1, p2, boxes = scene_overlays(brand, None, pal, i, sc, work)
    out = os.path.join(work, f"scene_{i}.mp4")
    start = sc.get("start", 0.6)
    try:
        cd = duration(clip)
        start = max(0.0, min(start, cd - d - 0.1))
    except Exception:  # noqa: BLE001
        pass
    zoom = sc.get("zoom", 0.06) * (1 if i % 2 == 0 else -1)
    z0 = 1.0 if zoom > 0 else 1.0 + abs(zoom)
    cx, cy = sc.get("crop_x", 0.5), sc.get("crop_y", 0.5)
    vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:x='(iw-ow)*{cx}':y='(ih-oh)*{cy}',setsar=1,fps={FPS},"
          f"scale=w='trunc({W}*({z0}+{zoom}*t/{d:.3f})/2)*2':h=-2:eval=frame,crop={W}:{H},"
          f"eq=brightness=-0.02:saturation=1.06:contrast=1.03,format=rgba[v];"
          f"[1:v]format=rgba[b];[2:v]format=rgba,fade=t=in:st=0.25:d=0.55:alpha=1[c];"
          f"[v][b]overlay=0:0[vb];[vb][c]overlay=x=0:y='if(lt(t,0.25),40,max(0,40-40*(t-0.25)/0.55))':eval=frame,"
          f"format=yuv420p[o]")
    run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.2f}", "-t", f"{d:.3f}", "-i", clip,
         "-loop", "1", "-t", f"{d:.3f}", "-i", p1, "-loop", "1", "-t", f"{d:.3f}", "-i", p2,
         "-filter_complex", vf, "-map", "[o]", "-r", str(FPS), "-an", "-c:v", "libx264", "-preset", "medium",
         "-crf", "16", "-t", f"{d:.3f}", out])
    return out, boxes


def end_frames(brand, pal, sc, d, work):
    """Closing scene drawn frame by frame in Pillow: photo, name, original logo, offer line and contact."""
    boxes_all = []
    bg = vgradient(H, pal["bg"] + (255,), pal["bg2"] + (255,))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W // 2 - 420, 300, W // 2 + 420, 1140], fill=pal["accent"] + (70,))
    bg.alpha_composite(glow.filter(ImageFilter.GaussianBlur(160)))
    person = brand.get("person")
    items = []  # (image, x, y, appear_time)
    y = SAFE["y0"] + 30
    if person and brand.get("assets", {}).get("photo"):
        ph = circle_photo(os.path.join(brand["_dir"], brand["assets"]["photo"]), brand["assets"].get("photo_crop"), 340, pal["accent"])
        items.append((ph, (W - ph.width) // 2, y, 0.15))
        y += ph.height + 30
        nm = Image.new("RGBA", (W, 170), (0, 0, 0, 0))
        b = []
        draw_center(nm, person["name"], font(BOLD, 56), pal["text"], 45, b, shadow=False)
        draw_center(nm, person["role"], font(MED, 38), pal["accent"], 120, b, shadow=False)
        items.append((nm, 0, y, 0.45))
        boxes_all += [[x0, y0 + y, x1, y1 + y, t] for x0, y0, x1, y1, t in b]
        y += 180
    card = logo_card(brand, 480, pal)
    if card:
        items.append((card, (W - card.width) // 2, y, 0.8))
        boxes_all.append([(W - card.width) // 2, y, (W + card.width) // 2, y + card.height, "logo"])
        y += card.height + 40
    tl = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    b = []
    ef = fit_font(sc["lines"], SEMI, 44, 860)
    for k, ln in enumerate(sc["lines"]):
        draw_center(tl, ln, ef, pal["text"], 32 + k * 58, b, shadow=False)
    contact = sc.get("contact") or brand["contact"]["primary"]
    cy = 32 + len(sc["lines"]) * 58 + 50
    cf = fit_font([contact], BOLD, 54, 860)
    tw, th, bb = text_size(contact, cf)
    pill = [(W - tw) // 2 - 34, cy - th // 2 - 26, (W + tw) // 2 + 34, cy + th // 2 + 30]
    ImageDraw.Draw(tl).rounded_rectangle(pill, radius=40, fill=pal["accent"] + (255,))
    b.append(pill + ["contact pill"])
    draw_center(tl, contact, cf, pal["bg"], cy, b, shadow=False)
    items.append((tl, 0, y, 1.15))
    boxes_all += [[x0, y0 + y, x1, y1 + y, t] for x0, y0, x1, y1, t in b]
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                             "-pix_fmt", "yuv420p", os.path.join(work, "scene_end.mp4")], stdin=subprocess.PIPE)
    n = int(round(d * FPS))
    for fi in range(n):
        t = fi / FPS
        fr = bg.copy()
        for im, x, yy, t0 in items:
            p = max(0.0, min(1.0, (t - t0) / 0.5))
            if p <= 0:
                continue
            e = 1 - (1 - p) ** 3
            lay = im
            if p < 1:
                lay = im.copy()
                lay.putalpha(lay.getchannel("A").point(lambda v, e=e: int(v * e)))
            fr.alpha_composite(lay, (x, int(yy + (1 - e) * 36)))
        proc.stdin.write(fr.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()
    # keep a still of the finished end card for checking
    fr.convert("RGB").save(os.path.join(work, "end_card.png"))
    return os.path.join(work, "scene_end.mp4"), boxes_all


def concat(scenes, durs, xf, transitions, out):
    args = ["ffmpeg", "-y", "-loglevel", "error"]
    for s in scenes:
        args += ["-i", s]
    fc, prev, off = [], "[0:v]", 0.0
    for k in range(1, len(scenes)):
        off += durs[k - 1] - xf
        tr = transitions[(k - 1) % len(transitions)]
        lab = f"[x{k}]"
        fc.append(f"{prev}[{k}:v]xfade=transition={tr}:duration={xf}:offset={off:.3f}{lab}")
        prev = lab
    args += ["-filter_complex", ";".join(fc), "-map", prev, "-c:v", "libx264", "-preset", "slow", "-crf", "20",
             "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", "-r", str(FPS), out]
    run(args)


def make_cover(brand, reel, pal, clips, work, out_png):
    cv = reel["cover"]
    k = cv.get("from_scene", 0)
    frame = os.path.join(work, "cover_src.png")
    run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(cv.get("at", 1.5)), "-i", clips[k], "-frames:v", "1", frame])
    im = ImageOps.fit(Image.open(frame).convert("RGB"), (W, H), Image.LANCZOS).convert("RGBA")
    im.alpha_composite(Image.new("RGBA", (W, H), pal["bg"] + (110,)))
    im.alpha_composite(vgradient(H, pal["bg"] + (120,), pal["bg"] + (235,)))
    boxes = []
    card = logo_card(brand, 400, pal, pad=30, radius=30)
    y = COVER_SAFE["y0"] + 20
    if card:
        im.alpha_composite(card, ((W - card.width) // 2, y))
        y += card.height + 70
    else:
        draw_center(im, brand["name"], font(BOLD, 52), pal["accent"], y + 40, boxes)
        y += 140
    hl = cv["headline"]
    f = fit_font(hl, XBOLD, 128, COVER_SAFE["x1"] - COVER_SAFE["x0"] - 40)
    for j, ln in enumerate(hl):
        draw_center(im, ln, f, pal["accent"] if j == len(hl) - 1 else pal["text"], int(y + f.size * 0.6), boxes)
        y += int(f.size * 1.18)
    ImageDraw.Draw(im).rounded_rectangle([W // 2 - 80, y + 20, W // 2 + 80, y + 32], radius=6, fill=pal["accent"] + (255,))
    y += 90
    if cv.get("sub"):
        for ln in cv["sub"]:
            draw_center(im, ln, font(SEMI, 54), pal["text"], y, boxes)
            y += 70
    person = brand.get("person")
    if person and brand.get("assets", {}).get("photo") and cv.get("show_person", True):
        ph = circle_photo(os.path.join(brand["_dir"], brand["assets"]["photo"]), brand["assets"].get("photo_crop"), 190, pal["accent"], 6)
        py = COVER_SAFE["y1"] - ph.height - 20
        tx = font(BOLD, 40)
        tw, _, _ = text_size(person["name"], tx)
        tw2, _, _ = text_size(person["role"], font(MED, 32))
        total = ph.width + 30 + max(tw, tw2)
        x0 = (W - total) // 2
        im.alpha_composite(ph, (x0, py))
        d = ImageDraw.Draw(im)
        d.text((x0 + ph.width + 30, py + 45), person["name"], font=tx, fill=pal["text"] + (255,))
        d.text((x0 + ph.width + 30, py + 105), person["role"], font=font(MED, 32), fill=pal["accent"] + (255,))
        boxes.append([x0, py, x0 + total, py + ph.height, "person"])
    im.convert("RGB").save(out_png)
    im.convert("RGB").save(out_png[:-4] + ".jpg", quality=92)
    return boxes


def pick_music(brand, reel, T, wav):
    """A licensed track a person added to brands/<brand>/music/ (listed in music.json), rotated by reel id;
    otherwise an original track synthesized here, which the brand owns outright."""
    mdir = os.path.join(brand["_dir"], "music")
    lst = os.path.join(mdir, "music.json")
    if os.path.exists(lst):
        with open(lst, encoding="utf-8") as f:
            tracks = [t for t in json.load(f) if os.path.exists(os.path.join(mdir, t["file"]))]
        if tracks:
            t = tracks[(int(reel["id"]) - 1) % len(tracks)]
            src = os.path.join(mdir, t["file"])
            start = float(t.get("start", 0))
            run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(start), "-stream_loop", "-1", "-i", src, "-t", f"{T:.3f}",
                 "-af", f"loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:st=0:d=0.4,afade=t=out:st={T - 2.2:.3f}:d=2.2",
                 "-ar", "48000", "-ac", "2", wav])
            return {k: t.get(k) for k in ("file", "title", "creator", "page", "source", "licence")}
    music.make_track(T, int(reel["id"]) * 7919 + brand.get("music_seed", 1), wav, brand.get("music_mood", "calm"))
    return {"title": f"Original track for {brand['name']} reel {reel['id']}", "source": "Synthesized by the reel pipeline",
            "licence": "Original music made for this reel; owned by the brand, no third-party licence needed"}


def render(brand, reel, clips, work, out_dir):
    pal = palette(brand, reel)
    T, xf, durs, starts = timings(brand, reel)
    scenes, manifest = [], {"duration": T, "transition": xf, "scenes": []}
    for i, sc in enumerate(reel["scenes"]):
        if sc.get("type") == "end":
            path, boxes = end_frames(brand, pal, sc, durs[i], work)
        else:
            path, boxes = render_footage_scene(brand, pal, i, sc, durs[i], clips[i], work)
        scenes.append(path)
        vis0 = starts[i] + (xf / 2 if i else 0)
        vis1 = starts[i] + durs[i] - (xf / 2 if i < len(reel["scenes"]) - 1 else 0)
        words = sum(len(l.split()) for l in sc["lines"])
        manifest["scenes"].append({"i": i, "type": sc.get("type", "footage"), "start": round(starts[i], 3), "len": round(durs[i], 3),
                                   "visible": [round(vis0, 3), round(vis1, 3)], "words": words, "boxes": boxes,
                                   "lines": sc["lines"]})
    silent = os.path.join(work, "silent.mp4")
    concat(scenes, durs, xf, brand.get("transitions", ["fade", "smoothleft", "fade", "smoothup"]), silent)
    wav = os.path.join(work, "music.wav")
    manifest["music"] = pick_music(brand, reel, T, wav)
    os.makedirs(out_dir, exist_ok=True)
    slug = f"{brand['key']}-{str(reel['id']).zfill(3)}-{reel['slug']}"
    mp4 = os.path.join(out_dir, slug + ".mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-t", f"{T:.3f}", "-movflags", "+faststart", mp4])
    cover = os.path.join(out_dir, slug + "-cover.png")
    clip_list = [clips.get(i) for i in range(len(reel["scenes"]))]
    manifest["cover_boxes"] = make_cover(brand, reel, pal, clip_list, work, cover)
    save_json(os.path.join(out_dir, slug + "-manifest.json"), manifest)
    return mp4, cover, manifest
