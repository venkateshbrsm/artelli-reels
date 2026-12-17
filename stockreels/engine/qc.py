"""Automatic quality checks for a finished reel and its cover. Writes qc.json and a contact sheet; exits 1 on failure."""
import json, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
from common import W, H, FPS, SAFE, COVER_SAFE, probe, MED

MAX_WPS = 2.5


def check(mp4, cover, manifest, out_dir, expect=30.0):
    res, ok = [], True

    def add(name, passed, detail):
        nonlocal ok
        ok = ok and passed
        res.append({"check": name, "pass": bool(passed), "detail": detail})

    p = probe(mp4)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    a = [s for s in p["streams"] if s["codec_type"] == "audio"]
    dur = float(p["format"]["duration"])
    fr = eval(v["r_frame_rate"])  # e.g. "30/1"
    add("size 1080x1920", v["width"] == W and v["height"] == H, f"{v['width']}x{v['height']}")
    add("H.264 yuv420p", v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p", f"{v['codec_name']} {v['pix_fmt']}")
    add("30 fps", abs(fr - FPS) < 0.01, f"{fr:.2f}")
    add("length 29.8-30.2 s", abs(dur - expect) <= 0.2, f"{dur:.2f} s")
    add("audio present (AAC)", bool(a) and a[0]["codec_name"] == "aac", a[0]["codec_name"] if a else "none")
    add("file under 100 MB", os.path.getsize(mp4) < 100e6, f"{os.path.getsize(mp4) / 1e6:.1f} MB")

    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", mp4, "-vf", "blackdetect=d=0.2:pix_th=0.08", "-af", "volumedetect",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)
    add("no black frames (0.2 s+)", not blacks, blacks or "none")
    mean = re.search(r"mean_volume: (-?[\d.]+) dB", err)
    peak = re.search(r"max_volume: (-?[\d.]+) dB", err)
    mean = float(mean.group(1)) if mean else -99
    peak = float(peak.group(1)) if peak else -99
    add("music audible, not clipping", mean > -40 and peak < -0.3, f"mean {mean} dB, peak {peak} dB")

    frz = subprocess.run(["ffmpeg", "-hide_banner", "-i", mp4, "-vf", "freezedetect=n=0.001:d=2.5", "-an", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    frozen = re.findall(r"freeze_start: ([\d.]+)", frz)
    add("no frozen picture over 2.5 s on footage", all(float(t) >= dur - 6.0 for t in frozen), frozen or "none")

    for sc in manifest["scenes"]:
        vis = sc["visible"][1] - sc["visible"][0]
        add(f"scene {sc['i'] + 1} on screen 3-5 s", 3.0 <= vis <= 5.0, f"{vis:.2f} s")
        if sc["type"] != "end":
            wps = sc["words"] / max(0.1, vis - 0.8)  # caption fades in over the first 0.8 s
            add(f"scene {sc['i'] + 1} readable (<= {MAX_WPS} words/s)", wps <= MAX_WPS, f"{sc['words']} words, {wps:.2f}/s")
        bad = [b[4] for b in sc["boxes"] if b[0] < SAFE["x0"] or b[2] > SAFE["x1"] or b[1] < SAFE["y0"] or b[3] > SAFE["y1"]]
        add(f"scene {sc['i'] + 1} text inside safe zone", not bad, bad or "all inside")
    bad = [b[4] for b in manifest.get("cover_boxes", []) if b[0] < COVER_SAFE["x0"] or b[2] > COVER_SAFE["x1"]
           or b[1] < COVER_SAFE["y0"] or b[3] > COVER_SAFE["y1"]]
    add("cover text inside grid-crop safe zone", not bad, bad or "all inside")
    cv = Image.open(cover)
    add("cover 1080x1920", cv.size == (W, H), f"{cv.size[0]}x{cv.size[1]}")

    # contact sheet: the middle of every scene + cover, with safe-zone guides
    thumbs = []
    for sc in manifest["scenes"]:
        t = (sc["visible"][0] + sc["visible"][1]) / 2 + (1.0 if sc["type"] == "end" else 0.6)
        t = min(t, dur - 0.1)
        fp = os.path.join(out_dir, f"_qc_{sc['i']}.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", mp4, "-frames:v", "1", fp], check=True)
        thumbs.append((f"{sc['i'] + 1}  @{t:.1f}s", Image.open(fp).convert("RGB")))
        os.remove(fp)
    thumbs.append(("cover", cv.convert("RGB")))
    tw, th = 270, 480
    cols = 4
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (tw + 20) + 20, rows * (th + 60) + 20), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(MED, 22)
    for k, (lab, im) in enumerate(thumbs):
        x, y = 20 + (k % cols) * (tw + 20), 20 + (k // cols) * (th + 60)
        sheet.paste(im.resize((tw, th)), (x, y + 34))
        sz = COVER_SAFE if lab == "cover" else SAFE
        s = tw / W
        d.rectangle([x + sz["x0"] * s, y + 34 + sz["y0"] * s, x + sz["x1"] * s, y + 34 + sz["y1"] * s], outline=(255, 60, 60))
        d.text((x, y + 4), lab, font=f, fill=(235, 235, 235))
    sheet_path = os.path.join(out_dir, "contact-sheet.png")
    sheet.save(sheet_path)
    report = {"pass": ok, "duration": dur, "checks": res, "contact_sheet": os.path.basename(sheet_path)}
    with open(os.path.join(out_dir, "qc.json"), "w") as fh:
        json.dump(report, fh, indent=2)
    return report


if __name__ == "__main__":
    mp4, cover, man, out = sys.argv[1:5]
    r = check(mp4, cover, json.load(open(man)), out)
    for c in r["checks"]:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"] + ": " + str(c["detail"]))
    sys.exit(0 if r["pass"] else 1)
