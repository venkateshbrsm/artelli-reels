# Stock-footage reels (SAY SkillUp and Artelli Digital, kept separate)

Real stock footage, captions, original music, brand end card and a separate cover, assembled with FFmpeg and Python,
then checked automatically (size, length, audio, black frames, reading time, safe zones).

- `engine/` shared code: `run.py` (entry), `fetch_mixkit.py` (default, no key), `fetch_stock.py` (Pexels/Pixabay if keys exist), `render.py`, `qc.py`, `music.py`.
- `brands/say/` and `brands/artelli/` each have their own `brand.json`, assets, reels (`reels/NNN-slug.json`), music folder and footage history. Nothing is shared between them.
- `requests/` drop a JSON file here to make GitHub Actions run the pipeline, for example
  `{"brand": "say", "reel": 1, "mode": "render"}` (or `"mode": "discover"` to list candidate clips first).
  Results are committed to `results/<brand>/<NNN-slug>/`: MP4, cover PNG/JPG, credits.json, qc.json, contact-sheet.png, caption.txt.

Footage rules: only Mixkit clips under the Mixkit Stock Video Free License (commercial use) are used, a few per reel,
never Restricted (personal use) clips; or Pexels/Pixabay when an API key secret is set. Stock footage is for illustration
only and never presented as real SAY SkillUp sessions. Optional music: put a licensed track in `brands/<brand>/music/`
and list it in `music.json` (`[{"file": "...mp3", "title": "...", "creator": "...", "page": "...", "licence": "..."}]`);
otherwise an original track is generated.

Local run: `python3 stockreels/engine/run.py --brand say --reel 1` (`--test` for stand-in clips; never publish a TEST render).
