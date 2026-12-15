# Artelli reels

Videos for @artelli.digital, hosted here so Buffer can fetch them by public link.

- `tools/make_reel.py` renders the next unposted idea from `calendar.json` (4 templates: myths, vs, tips, search)
- `tools/build_calendar.py` rebuilds `calendar.json`; add new ideas there
- `posted.json` lists idea ids already used
- `reels/` holds the finished videos (raw URL: https://raw.githubusercontent.com/venkateshbrsm/artelli-reels/main/reels/<file>)

Needs Python 3, Pillow, ffmpeg, and the Poppins font.

## Reading time and simple wording (rule from Venkatesh, 15 Dec 2026)

- Every scene stays on screen long enough to read: a short settle time plus the words at 2.5 words per second (`hold()` in `tools/make_reel.py`). The contact scene lasts 6.8 seconds, so the phone number is readable.
- Videos are therefore longer (about 20 to 35 seconds). Music follows the video length.
- Keep wording simple: plain everyday words, one idea per scene, at most 6 words a line, no jargon (ROI, KPI, CTR, funnel, conversion and similar). `make_reel.py` prints `SIMPLE_CHECK:` warnings on stderr; fix the idea wording in `build_calendar.py` when it does.

## Colours and formats (rule from Venkatesh, 15 Dec 2026)
- Every reel uses a different colour scheme (palette picked by how many reels are already posted).
- No more myths reels. `--next` skips myths and avoids repeating the last format.

## Fresh formats (rule from Venkatesh, 15 Dec 2026)
Every reel must feel new, not the same layout with new words. Layouts: chat (WhatsApp enquiry), quiz (two businesses, guess who gets the call), makeover (profile fills in, tick by tick), plus vs, tips, search. Each idea names one business type and is written fresh. New layouts live in tools/make_reel.py; ideas in tools/build_calendar.py.
