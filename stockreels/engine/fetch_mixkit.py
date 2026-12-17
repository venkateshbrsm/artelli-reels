"""Fetch the few stock clips one reel needs from Mixkit (no key, no sign-up).

Only clips whose own page says "Mixkit Stock Video Free License" (commercial use allowed) are used;
clips under the Restricted (personal use only) licence are skipped. Requests are few and spaced out:
one search per query, a handful of clip pages, and one download per scene (Mixkit's terms forbid bots
that mass-download the library).

  discover(): writes candidates.json + candidates.png (first frames) so a person can pin clips.
  fetch():    downloads the chosen clip for each scene (pinned id first, else the best Free-licence match).
"""
import html as htmlmod, json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from common import load_json, save_json, brand_dir

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
FREE = "Mixkit Stock Video Free License: commercial or personal use, no attribution required (https://mixkit.co/license/#videoFree)"
PAUSE = 2.0
_last = [0.0]
_cache = {}


def _get(url, binary=False, tries=3):
    if url in _cache and not binary:
        return _cache[url]
    for i in range(tries):
        wait = PAUSE - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
            if not binary:
                data = data.decode("utf-8", "replace")
                _cache[url] = data
            return data
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print(f"retry {url[:90]}: {e}", file=sys.stderr)
            time.sleep(3 + 4 * i)


def search(query, vertical=True):
    slug = re.sub(r"[^a-z0-9]+", "-", query.lower()).strip("-")
    urls = [f"https://mixkit.co/free-stock-video/{slug}/" + ("?orientation=vertical" if vertical else ""),
            f"https://mixkit.co/free-stock-video/discover/{slug}/" + ("?orientation=vertical" if vertical else "")]
    seen, out = set(), []
    for url in urls:
        try:
            page = _get(url)
        except Exception as e:  # noqa: BLE001
            print(f"search failed {url}: {e}", file=sys.stderr)
            continue
        for m in re.finditer(r'(?:https://mixkit\.co)?/free-stock-video/([a-z0-9-]+?)-(\d{2,7})/', page):
            cid = m.group(2)
            if cid in seen or m.group(1) in ("discover", "download"):
                continue
            seen.add(cid)
            out.append({"id": cid, "slug": m.group(1), "page": f"https://mixkit.co/free-stock-video/{m.group(1)}-{cid}/",
                        "title": m.group(1).replace("-", " ").capitalize(), "query": query, "vertical_search": vertical})
        if out:
            break
    return out


def clip_info(c):
    """Read a clip's page: licence, sizes, duration and every asset URL on it."""
    page = _get(c["page"])
    low = page.lower()
    restricted = "personal use only" in low or "restricted license" in low
    free = ("stock video free license" in low or "videofree" in low) and not restricted
    sizes = sorted({(int(a), int(b)) for a, b in re.findall(r"(\d{3,4})\s*[x×]\s*(\d{3,4})", page)
                    if 300 <= int(a) <= 4096 and 300 <= int(b) <= 4096}, key=lambda s: s[0] * s[1])
    dur = re.search(r"(\d+):(\d{2})\s*<", page) or re.search(r'"duration"\s*:\s*"?PT?(\d+)M?(\d+)?', page)
    seconds = None
    m = re.search(r"Duration[^0-9]{0,80}(\d+):(\d{2})", page, re.S)
    if m:
        seconds = int(m.group(1)) * 60 + int(m.group(2))
    title = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
    assets = sorted(set(htmlmod.unescape(u) for u in re.findall(r'https://assets\.mixkit\.co/[^"\'\s<>)\\]+', page)
                        if "/build/" not in u and not u.endswith((".svg", ".css", ".js", ".png", ".jpg", ".webp"))))
    dl = sorted(set(htmlmod.unescape(u) for u in re.findall(r'href="([^"]*download[^"]*)"', page)))
    c.update({"free_licence": free, "restricted": restricted, "sizes": [f"{a}x{b}" for a, b in sizes],
              "portrait": any(b > a for a, b in sizes), "duration": seconds, "assets": assets, "download_links": dl,
              "title": re.sub(r"<[^>]+>", "", title.group(1)).strip() if title else c["title"]})
    return c


def _probe(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height:format=duration", "-of", "json", path],
                             capture_output=True, text=True, check=True).stdout
        j = json.loads(out)
        s = j["streams"][0]
        return int(s["width"]), int(s["height"]), float(j["format"]["duration"])
    except Exception:  # noqa: BLE001
        return None


def download_best(c, dest):
    """Try the clip's own asset links and the usual Mixkit file names; keep the largest valid video."""
    cid = c["id"]
    tries = [u for u in c.get("assets", []) if not u.endswith((".jpg", ".png", ".webp", ".svg", ".css", ".js"))]
    tries += [f"https://assets.mixkit.co/videos/{cid}/{cid}-{r}.mp4" for r in ("2160", "1080", "720")]
    best = None
    for k, u in enumerate(tries[:8]):
        tmp = f"{dest}.try{k}"
        try:
            data = _get(u, binary=True, tries=1)
        except Exception:  # noqa: BLE001
            continue
        if len(data) < 50_000:
            continue
        with open(tmp, "wb") as f:
            f.write(data)
        p = _probe(tmp)
        if not p:
            os.remove(tmp)
            continue
        if not best or p[0] * p[1] > best[1][0] * best[1][1]:
            if best:
                os.remove(best[0])
            best = (tmp, p, u)
        else:
            os.remove(tmp)
        if best and min(best[1][:2]) >= 1080:
            break
    if not best:
        return None
    os.replace(best[0], dest)
    return {"file_url": best[2], "size": f"{best[1][0]}x{best[1][1]}", "duration": round(best[1][2], 2)}


def candidates_for(sc, need, used, limit=6):
    found, seen = [], set()
    for vertical in (True, False):
        for q in sc["queries"]:
            for c in search(q, vertical):
                if c["id"] in seen or f"mixkit:{c['id']}" in used:
                    continue
                seen.add(c["id"])
                found.append(c)
        if len(found) >= limit:
            break
    good = []
    for c in found[: limit + 8]:
        try:
            clip_info(c)
        except Exception as e:  # noqa: BLE001
            print(f"page failed {c['page']}: {e}", file=sys.stderr)
            continue
        if c["free_licence"] and (c["duration"] is None or c["duration"] >= need):
            good.append(c)
        if len(good) >= limit:
            break
    good.sort(key=lambda c: (0 if c["portrait"] else 1, -max([int(s.split("x")[1]) for s in c["sizes"]] or [0])))
    return good


def discover(brand, reel, work, scene_durs):
    """List licensed candidates per scene, with a first-frame sheet, for a person to pin."""
    from PIL import Image, ImageDraw
    used_path = os.path.join(brand_dir(brand), "used_footage.json")
    used = set(load_json(used_path)) if os.path.exists(used_path) else set()
    allc = {}
    for i, sc in enumerate(reel["scenes"]):
        if sc.get("type") == "end":
            continue
        allc[i] = candidates_for(sc, scene_durs[i] + 0.5, used, limit=8)
    if reel.get("people_queries"):
        allc["people"] = candidates_for({"queries": reel["people_queries"]}, 5, used, limit=8)
    save_json(os.path.join(work, "candidates.json"), allc)
    rows = []
    for i, cs in allc.items():
        row = []
        for c in cs:
            png = os.path.join(work, f"prev_{c['id']}.png")
            srcs = [f"https://assets.mixkit.co/videos/{c['id']}/{c['id']}-360.mp4"] + c.get("assets", [])
            im = None
            for src in srcs[:4]:
                time.sleep(PAUSE)
                r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-user_agent", UA, "-ss", "1.5", "-i", src,
                                    "-frames:v", "1", "-vf", "scale=-2:360", png], capture_output=True)
                if r.returncode == 0 and os.path.exists(png):
                    im = Image.open(png).convert("RGB")
                    break
            row.append((c, im))
        rows.append((i, row))
    tw, th = 200, 300
    sheet = Image.new("RGB", (40 + 8 * (tw + 10), 20 + len(rows) * (th + 50)), (25, 25, 25))
    d = ImageDraw.Draw(sheet)
    for r, (i, row) in enumerate(rows):
        y = 10 + r * (th + 50)
        d.text((5, y + th // 2), str(i + 1) if isinstance(i, int) else "P", fill=(255, 255, 255))
        for k, (c, im) in enumerate(row):
            x = 30 + k * (tw + 10)
            if im:
                im.thumbnail((tw, th))
                sheet.paste(im, (x, y))
            d.text((x, y + th + 4), f"{c['id']} {'P' if c['portrait'] else 'L'} {(c['sizes'] or ['?'])[-1]}", fill=(230, 230, 230))
            d.text((x, y + th + 20), c["title"][:34], fill=(170, 170, 170))
    sheet.save(os.path.join(work, "candidates.png"))
    return allc


def fetch(brand, reel, work, scene_durs):
    used_path = os.path.join(brand_dir(brand), "used_footage.json")
    used = set(load_json(used_path)) if os.path.exists(used_path) else set()
    os.makedirs(os.path.join(work, "clips"), exist_ok=True)
    credits, missing = [], []
    for i, sc in enumerate(reel["scenes"]):
        if sc.get("type") == "end":
            continue
        need = scene_durs[i] + 0.5
        pins = [str(p) for p in (sc.get("pin_mixkit") or [])]
        cands = []
        for pid in pins:
            c = {"id": pid, "slug": "", "page": f"https://mixkit.co/free-stock-video/clip-{pid}/", "title": "", "query": "pinned"}
            if sc.get("pin_pages", {}).get(pid):
                c["page"] = sc["pin_pages"][pid]
            try:
                clip_info(c)
                if c["free_licence"]:
                    cands.append(c)
                else:
                    print(f"pinned {pid} is not under the Free License; skipped", file=sys.stderr)
            except Exception as e:  # noqa: BLE001
                print(f"pinned {pid} failed: {e}", file=sys.stderr)
        if not cands:
            cands = candidates_for(sc, need, used, limit=4)
        pick = None
        dest = os.path.join(work, "clips", f"{i}.mp4")
        for c in cands:
            got = download_best(c, dest)
            if got and got["duration"] >= need and min(int(v) for v in got["size"].split("x")) >= 540:
                pick = {"id": f"mixkit:{c['id']}", "title": c["title"], "page": c["page"], "source": "Mixkit",
                        "licence": FREE, "query": c["query"], **got}
                break
        if not pick:
            missing.append(i)
            continue
        used.add(pick["id"])
        pick["scene"] = i
        credits.append(pick)
        print(f"scene {i + 1}: Mixkit {pick['id']} {pick['size']} {pick['duration']}s {pick['title']}")
    save_json(os.path.join(work, "credits.json"), credits)
    if missing:
        raise SystemExit(f"No Free-licence Mixkit clip found for scenes {[m + 1 for m in missing]}.")
    save_json(used_path, sorted(used))
    return credits
