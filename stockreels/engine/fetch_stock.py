"""Find and download one portrait stock clip per scene from Pexels (first choice) or Pixabay (fallback).

Needs PEXELS_API_KEY (free Pexels account) and optionally PIXABAY_API_KEY in the environment.
Writes clips/<n>.mp4 and credits.json (clip, source page, creator, licence) in the reel's work folder.
Never reuses a clip already used by the same brand (brands/<brand>/used_footage.json).
"""
import json, os, sys, time, urllib.parse, urllib.request
from common import load_json, save_json, brand_dir

UA = "Mozilla/5.0 (reel-pipeline)"
PEXELS_LICENCE = "Pexels License: free for commercial use, no attribution required (https://www.pexels.com/license/)"
PIXABAY_LICENCE = "Pixabay Content License: free for commercial use, no attribution required (https://pixabay.com/service/license-summary/)"


def _get(url, headers=None, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print(f"retry {url[:80]}: {e}", file=sys.stderr)
            time.sleep(2 + 3 * i)


def _pexels(query, need, used):
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key:
        return None
    q = urllib.parse.urlencode({"query": query, "orientation": "portrait", "per_page": 30, "size": "medium"})
    data = json.loads(_get(f"https://api.pexels.com/videos/search?{q}", {"Authorization": key}))
    for v in data.get("videos", []):
        vid = f"pexels:{v['id']}"
        if vid in used or v.get("duration", 0) < need:
            continue
        files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("height") and f.get("width")]
        port = [f for f in files if f["height"] > f["width"] and f["height"] >= 1280]
        if not port:
            continue
        # smallest file that is still at least 1920 tall, else the tallest
        tall = [f for f in port if f["height"] >= 1920]
        best = min(tall, key=lambda f: f["height"]) if tall else max(port, key=lambda f: f["height"])
        return {"id": vid, "download": best["link"], "page": v.get("url"), "creator": (v.get("user") or {}).get("name"),
                "creator_page": (v.get("user") or {}).get("url"), "source": "Pexels", "licence": PEXELS_LICENCE,
                "size": f"{best['width']}x{best['height']}", "duration": v.get("duration")}
    return None


def _pixabay(query, need, used):
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key:
        return None
    q = urllib.parse.urlencode({"key": key, "q": query, "per_page": 30, "safesearch": "true"})
    data = json.loads(_get(f"https://pixabay.com/api/videos/?{q}"))
    for v in data.get("hits", []):
        vid = f"pixabay:{v['id']}"
        if vid in used or v.get("duration", 0) < need:
            continue
        vs = [x for x in (v.get("videos") or {}).values() if x.get("url") and x.get("height")]
        port = [x for x in vs if x["height"] > x["width"] and x["height"] >= 1280]
        if not port:
            continue
        best = max(port, key=lambda x: x["height"])
        return {"id": vid, "download": best["url"], "page": v.get("pageURL"), "creator": v.get("user"),
                "creator_page": f"https://pixabay.com/users/{v.get('user')}-{v.get('user_id')}/", "source": "Pixabay",
                "licence": PIXABAY_LICENCE, "size": f"{best['width']}x{best['height']}", "duration": v.get("duration")}
    return None


def sources():
    return [n for n, k in (("Pexels", "PEXELS_API_KEY"), ("Pixabay", "PIXABAY_API_KEY")) if os.environ.get(k, "").strip()]


def fetch(brand, reel, work, scene_durs):
    if not sources():
        raise SystemExit("NO_KEY: neither PEXELS_API_KEY nor PIXABAY_API_KEY is set")
    used_path = os.path.join(brand_dir(brand), "used_footage.json")
    used = set(load_json(used_path)) if os.path.exists(used_path) else set()
    os.makedirs(os.path.join(work, "clips"), exist_ok=True)
    credits, missing = [], []
    for i, sc in enumerate(reel["scenes"]):
        if sc.get("type") == "end":
            continue
        need = scene_durs[i] + 1.0
        pick = None
        pinned = sc.get("pin")  # e.g. {"source": "Pexels", "id": "pexels:12345"} chosen by a person
        queries = sc["queries"] + [q + " india" for q in sc["queries"] if "india" not in q.lower()]
        for q in queries:
            # Ask every source whose key is present; when both answer, take the better-fitting clip
            # (at least 1920 tall first), and on a tie the source used less so far in this reel.
            cands = []
            for fn in (_pexels, _pixabay):
                try:
                    c = fn(q, need, used)
                except Exception as e:  # noqa: BLE001
                    print(f"search failed ({fn.__name__}, {q}): {e}", file=sys.stderr)
                    c = None
                if c and (not pinned or c["id"] == pinned.get("id")):
                    cands.append(c)
            if cands:
                count = {s: sum(1 for x in credits if x["source"] == s) for s in ("Pexels", "Pixabay")}
                def score(c):
                    h = int(c["size"].split("x")[1])
                    return (0 if h >= 1920 else 1, count.get(c["source"], 0), 0 if c["source"] == "Pexels" else 1)
                pick = min(cands, key=score)
                pick["query"] = q
                break
        if not pick:
            missing.append(i)
            continue
        dest = os.path.join(work, "clips", f"{i}.mp4")
        with open(dest, "wb") as f:
            f.write(_get(pick["download"]))
        used.add(pick["id"])
        pick["scene"] = i
        pick.pop("download", None)
        credits.append(pick)
        print(f"scene {i}: {pick['source']} {pick['id']} ({pick['query']})")
    save_json(os.path.join(work, "credits.json"), credits)
    if missing:
        raise SystemExit(f"No licensed clip found for scenes {missing}. Add more queries or a pin to the reel file.")
    save_json(used_path, sorted(used))
    return credits
