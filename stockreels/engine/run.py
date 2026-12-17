"""Make one stock-footage reel end to end.

  python3 engine/run.py --brand say --reel 1           # fetch footage (needs PEXELS_API_KEY and/or PIXABAY_API_KEY), render, check
  python3 engine/run.py --brand say --reel 1 --test    # internal dry run with generated stand-in clips; never publish this

Output: out/<brand>/<NNN>-<slug>/ with the MP4, the cover (PNG and JPG), credits.json, qc.json, contact-sheet.png and caption.txt.
SAY SkillUp and Artelli Digital use separate brand folders, assets, palettes, music and footage history.
"""
import argparse, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, W, H, load_brand, load_reel, save_json, run
from render import render, timings
from qc import check


def stand_in_clips(reel, durs, work):
    os.makedirs(os.path.join(work, "clips"), exist_ok=True)
    clips = {}
    srcs = ["mandelbrot", "life=ratio=0.3:mold=10:r=30:s=270x480", "cellauto=rule=110:s=270x480", "testsrc2=s=270x480"]
    for i, sc in enumerate(reel["scenes"]):
        if sc.get("type") == "end":
            continue
        p = os.path.join(work, "clips", f"{i}.mp4")
        src = srcs[i % len(srcs)]
        if src == "mandelbrot":
            src = "mandelbrot=s=270x480:r=30"
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", src, "-t", f"{durs[i] + 2:.2f}",
             "-vf", f"scale={W}:{H},hue=h={i * 50}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", p])
        clips[i] = p
    return clips


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", required=True, choices=sorted(os.listdir(os.path.join(ROOT, "brands"))))
    ap.add_argument("--reel", required=True, type=int)
    ap.add_argument("--test", action="store_true", help="stand-in clips, for checking the engine only")
    ap.add_argument("--out", default=os.path.join(ROOT, "out"))
    ap.add_argument("--source", choices=["mixkit", "pexels-pixabay"], default="mixkit",
                    help="mixkit: no key needed (Free-licence clips only); pexels-pixabay: needs PEXELS_API_KEY and/or PIXABAY_API_KEY")
    ap.add_argument("--discover", action="store_true", help="only list licensed candidate clips per scene, with a picture sheet")
    ap.add_argument("--scenes", default="", help="with --discover: comma-separated scene numbers to search again")
    a = ap.parse_args()
    brand, reel = load_brand(a.brand), load_reel(a.brand, a.reel)
    for k in brand.get("assets", {}).get("required", []):
        f = brand["assets"].get(k)
        if not f or not os.path.exists(os.path.join(brand["_dir"], f)):
            raise SystemExit(f"Missing required original {k} for {brand['name']}. Add it; never substitute it.")
    slug = f"{str(reel['id']).zfill(3)}-{reel['slug']}" + ("-TEST" if a.test else "")
    out_dir = os.path.join(a.out, brand["key"], slug)
    work = os.path.join(out_dir, "_work")
    os.makedirs(work, exist_ok=True)
    T, xf, durs, starts = timings(brand, reel)
    if a.discover:
        from fetch_mixkit import discover
        if a.scenes:
            reel["_only_scenes"] = [int(x) for x in a.scenes.split(",")]
        d = os.path.join(a.out, brand["key"], f"{str(reel['id']).zfill(3)}-{reel['slug']}-candidates")
        os.makedirs(d, exist_ok=True)
        discover(brand["key"], reel, d, durs)
        for f in os.listdir(d):
            if f.startswith("prev_"):
                os.remove(os.path.join(d, f))
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(out_dir, ignore_errors=True)
        print("CANDIDATES", d)
        return
    if a.test:
        clips = stand_in_clips(reel, durs, work)
        credits = [{"scene": i, "source": "TEST stand-in (generated)", "licence": "not for publication"} for i in clips]
        save_json(os.path.join(work, "credits.json"), credits)
    else:
        if a.source == "mixkit":
            from fetch_mixkit import fetch
        else:
            from fetch_stock import fetch
        credits = fetch(brand["key"], reel, work, durs)
        clips = {c["scene"]: os.path.join(work, "clips", f"{c['scene']}.mp4") for c in credits}
    mp4, cover, man = render(brand, reel, clips, work, out_dir)
    credits_all = {"reel": f"{brand['name']} reel {reel['id']}: {reel['topic']}", "footage": credits, "music": man["music"],
                   "brand_assets": "Original logo and photo supplied by the client, used unaltered apart from cropping",
                   "note": "Stock footage is for illustration only and does not show SAY SkillUp sessions" if brand["key"] == "say"
                   else "Stock footage is for illustration only"}
    save_json(os.path.join(out_dir, "credits.json"), credits_all)
    with open(os.path.join(out_dir, "caption.txt"), "w", encoding="utf-8") as f:
        f.write(reel.get("instagram_caption", ""))
    rep = check(mp4, cover, man, out_dir, T)
    for c in rep["checks"]:
        print(("PASS " if c["pass"] else "FAIL ") + c["check"] + ": " + str(c["detail"]))
    shutil.rmtree(work, ignore_errors=True)
    print("OUTPUT", out_dir, "QC", "PASS" if rep["pass"] else "FAIL")
    sys.exit(0 if rep["pass"] else 1)


if __name__ == "__main__":
    main()
