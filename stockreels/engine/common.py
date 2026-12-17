"""Shared helpers for the stock-footage reel pipeline (SAY SkillUp and Artelli Digital, kept separate)."""
import json, os, subprocess

ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
W, H, FPS = 1080, 1920, 30
# Instagram Reels UI covers the top ~220px, the bottom ~380px and a strip on the right for the buttons.
SAFE = {"x0": 60, "x1": 940, "y0": 250, "y1": 1540}
# Grid crop of the cover (4:5 centre crop). Key cover text must sit inside this box.
COVER_SAFE = {"x0": 70, "x1": 1010, "y0": 300, "y1": 1620}
FONTS = os.path.join(ENGINE, "fonts")
BOLD = os.path.join(FONTS, "Inter-Bold.otf")
XBOLD = os.path.join(FONTS, "Inter-ExtraBold.otf")
SEMI = os.path.join(FONTS, "Inter-SemiBold.otf")
MED = os.path.join(FONTS, "Inter-Medium.otf")
REG = os.path.join(FONTS, "Inter-Regular.otf")


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def brand_dir(brand):
    return os.path.join(ROOT, "brands", brand)


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_json(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def load_brand(brand):
    b = load_json(os.path.join(brand_dir(brand), "brand.json"))
    b["_dir"] = brand_dir(brand)
    return b


def load_reel(brand, reel_id):
    d = os.path.join(brand_dir(brand), "reels")
    for f in sorted(os.listdir(d)):
        if f.startswith(str(reel_id).zfill(3)) and f.endswith(".json"):
            r = load_json(os.path.join(d, f))
            r["_file"] = os.path.join(d, f)
            return r
    raise SystemExit(f"No reel {reel_id} for brand {brand} in {d}")


def palette(brand_cfg, reel):
    """Colours for this reel. A brand can rotate palettes (Artelli: new colours every reel)."""
    pals = brand_cfg["palettes"]
    if brand_cfg.get("rotate_palettes"):
        p = pals[(int(reel["id"]) - 1) % len(pals)]
    else:
        p = pals[0]
    return {k: hexrgb(v) for k, v in p.items()}


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def duration(path):
    return float(probe(path)["format"]["duration"])
