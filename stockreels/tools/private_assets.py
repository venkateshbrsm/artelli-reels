"""Fetch the stock clips and music that one private video needs, and return them encrypted.

The job (search words and a key) arrives only in the workflow_dispatch event (input "payload", base64 JSON)
and is never printed or committed: this repository is public. The clips are packed, encrypted with the key
(openssl aes-256-cbc, pbkdf2) and pushed to a temporary orphan branch as pieces under 90 MB, so no Mixkit
file is redistributed in the clear. Mixkit Free-licence items only (checked on each item's own page),
few requests, spaced out.
"""
import base64, json, os, re, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engine"))
import fetch_mixkit as mk  # noqa: E402

OUT = "/tmp/pa/out"


def log(msg):
    print(msg, flush=True)


def payload():
    ev = json.load(open(os.environ["GITHUB_EVENT_PATH"]))
    return json.loads(base64.b64decode(ev["inputs"]["payload"]))


def clips(scenes):
    os.makedirs(f"{OUT}/clips", exist_ok=True)
    credits, used = [], set()
    for sc in scenes:
        got = 0
        cands = []
        for url in sc.get("pages", []):  # named clip pages first, each still checked for the Free licence
            m = re.search(r"/free-stock-video/([a-z0-9-]+?)-(\d{2,7})/", url)
            if not m:
                continue
            c = {"id": m.group(2), "slug": m.group(1), "page": f"https://mixkit.co/free-stock-video/{m.group(1)}-{m.group(2)}/",
                 "title": m.group(1).replace("-", " ").capitalize(), "query": "named page"}
            try:
                mk.clip_info(c)
            except Exception:  # noqa: BLE001
                continue
            if c["free_licence"] and f"mixkit:{c['id']}" not in used:
                cands.append(c)
        if sc.get("queries"):
            cands += mk.candidates_for({"queries": sc["queries"]}, sc.get("min_dur", 5), used,
                                       limit=sc.get("limit", sc.get("n", 2) + 2))
        for c in cands:
            if got >= sc.get("n", 2):
                break
            raw = f"/tmp/pa/raw_{c['id']}.mp4"
            info = mk.download_best(c, raw)
            if not info:
                continue
            dst = f"{OUT}/clips/{sc['name']}_{got}_{c['id']}.mp4"
            w, h = [int(v) for v in info["size"].split("x")]
            vf = "scale=-2:1920" if h > w else "scale=-2:1080"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-t", str(sc.get("max_dur", 9)), "-an",
                            "-vf", vf + ",fps=30", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
                            "-pix_fmt", "yuv420p", dst], check=True)
            os.remove(raw)
            used.add(f"mixkit:{c['id']}")
            credits.append({"file": os.path.basename(dst), "id": c["id"], "title": c["title"], "page": c["page"],
                            "size": info["size"], "source": "Mixkit", "licence": mk.FREE})
            got += 1
        log(f"scene {sc['name']}: {got}")
    json.dump(credits, open(f"{OUT}/clips/credits.json", "w"), indent=1)


COMMONS_API = "https://commons.wikimedia.org/w/api.php"
OK_LICENCES = ("cc0", "public domain", "pd", "cc by ", "cc by-sa ", "cc-by", "cc-by-sa")


COMMONS_UA = "StockReelsBot/1.1 (open-source short-video assembly tool; Python urllib)"


def _wm(url, binary=False):
    """Wikimedia request with an honest bot User-Agent, as its robot policy asks, spaced out."""
    import time, urllib.request
    for i in range(3):
        time.sleep(1.5 + 4 * i)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": COMMONS_UA, "Api-User-Agent": COMMONS_UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read() if binary else r.read().decode()
        except Exception as e:  # noqa: BLE001
            log(f"retry commons: {type(e).__name__} {getattr(e, 'code', '')}")
    raise RuntimeError("commons fetch failed")


def commons(groups):
    """Free-licence photos from Wikimedia Commons (CC0, public domain, CC BY, CC BY-SA), with credits."""
    import urllib.parse
    os.makedirs(f"{OUT}/photos", exist_ok=True)
    credits = []
    q = lambda **kw: json.loads(_wm(COMMONS_API + "?" + urllib.parse.urlencode(dict(kw, format="json", maxlag=5))))
    ii_args = dict(prop="imageinfo", iiprop="url|size|extmetadata", iiurlwidth=2400)
    for g in groups:
        infos = []
        titles = ["File:" + t for t in g.get("titles", [])]
        try:
            if titles:
                r = q(action="query", titles="|".join(titles[:40]), **ii_args)
                infos += [p for p in r.get("query", {}).get("pages", {}).values() if "imageinfo" in p]
        except Exception as e:  # noqa: BLE001
            log(f"titles failed: {type(e).__name__}")
        for cat in g.get("categories", []):
            try:
                r = q(action="query", generator="categorymembers", gcmtitle="Category:" + cat, gcmtype="file",
                      gcmlimit=g.get("per_cat", 15), **ii_args)
                infos += [p for p in r.get("query", {}).get("pages", {}).values() if "imageinfo" in p]
            except Exception as e:  # noqa: BLE001
                log(f"category failed: {type(e).__name__}")
        got = 0
        for p in infos:
            if got >= g.get("n", 4):
                break
            t = p.get("title", "")
            ii = p["imageinfo"][0]
            if not t.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            md = ii.get("extmetadata", {})
            lic = re.sub(r"<[^>]+>", "", md.get("LicenseShortName", {}).get("value", "")).strip()
            if not lic.lower().startswith(OK_LICENCES) or "nc" in lic.lower().split() or "nd" in lic.lower():
                continue
            if min(ii.get("width", 0), ii.get("height", 0)) < 1000:
                continue
            try:
                data = _wm(ii.get("thumburl") or ii["url"], binary=True)
            except Exception:  # noqa: BLE001
                continue
            fn = f"{g['name']}_{got}.jpg"
            open(f"{OUT}/photos/{fn}", "wb").write(data)
            credits.append({"file": fn, "title": t, "page": ii.get("descriptionurl"), "licence": lic,
                            "licence_url": md.get("LicenseUrl", {}).get("value"),
                            "artist": re.sub(r"<[^>]+>", "", md.get("Artist", {}).get("value", "")).strip(),
                            "size": f"{ii.get('width')}x{ii.get('height')}"})
            got += 1
        log(f"photos {g['name']}: {got}")
    json.dump(credits, open(f"{OUT}/photos/credits.json", "w"), indent=1)


def music(cfg):
    os.makedirs(f"{OUT}/music", exist_ok=True)
    tracks, seen = [], set()
    for url in cfg["pages"]:
        try:
            page = mk._get(url)
        except Exception as e:  # noqa: BLE001
            log(f"music list failed: {type(e).__name__}")
            continue
        for m in re.finditer(r'/free-stock-music/([a-z0-9-]+?)-(\d{2,6})/', page):
            if m.group(2) not in seen and m.group(1) not in ("tag", "discover"):
                seen.add(m.group(2))
                tracks.append((m.group(1), m.group(2)))
    got = []
    for slug, tid in tracks[: cfg.get("check", 12)]:
        if len(got) >= cfg.get("n", 4):
            break
        page_url = f"https://mixkit.co/free-stock-music/{slug}-{tid}/"
        try:
            page = mk._get(page_url)
        except Exception:  # noqa: BLE001
            continue
        low = page.lower()
        if "personal use only" in low or "restricted license" in low or "music free license" not in low:
            continue
        mp3s = sorted(set(re.findall(r'https://assets\.mixkit\.co/[^"\'\s<>)\\]+\.mp3', page)))
        mp3s += [f"https://assets.mixkit.co/music/{tid}/{tid}.mp3"]
        for u in mp3s:
            try:
                data = mk._get(u, binary=True, tries=1)
            except Exception:  # noqa: BLE001
                continue
            if len(data) > 200_000:
                open(f"{OUT}/music/{slug}-{tid}.mp3", "wb").write(data)
                got.append({"file": f"{slug}-{tid}.mp3", "page": page_url,
                            "licence": "Mixkit Stock Music Free License (https://mixkit.co/license/#musicFree)"})
                break
    json.dump(got, open(f"{OUT}/music/credits.json", "w"), indent=1)
    log(f"music: {len(got)}")


def main():
    p = payload()
    os.makedirs(OUT, exist_ok=True)
    os.makedirs("/tmp/pa/enc", exist_ok=True)
    for step, fn in (("music", lambda: music(p["music"])), ("scenes", lambda: clips(p["scenes"])),
                     ("commons", lambda: commons(p["commons"]))):
        if step in p:
            try:
                fn()
            except Exception as e:  # noqa: BLE001
                log(f"{step} failed: {type(e).__name__}")
    env = dict(os.environ, K=p["key"])
    subprocess.run("cd /tmp/pa && tar -cf - out | openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -salt -pass env:K "
                   "| split -b 90m -d - /tmp/pa/enc/part_", shell=True, check=True, env=env)
    log("packed")


if __name__ == "__main__":
    main()
