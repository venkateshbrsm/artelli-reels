# SAY SkillUp reels (client account, kept separate from Artelli's)

Run from the repo root: `python3 say/tools/make_reel.py --id N` (video, music and cover; prints JSON) and `--stills N` (check frames).
Ideas: append an object to `say/calendar.json` by hand (id, title, template, caption, tags, data). Do NOT run tools/build_calendar.py for SAY.
Layouts to use: chat, quiz, makeover, tips. Argument shapes are the same as in the Artelli calendar.json. vs and search carry business wording; do not use them.
Optional data keys: chat `contact` (header subtitle), quiz `ask` and `outro`.
`say/config.json` holds the Instagram handle shown on covers and the closing screen.

## HOLD (16 Dec 2026)
Venkatesh asked for reels 1 to 6 to be posted immediately, all together, as soon as SAY's Instagram is connected (the chat session will do it). While ids 1 to 6 are not all in `say/posted.json`, the daily task must schedule nothing: stop and report "waiting for the launch batch". Remove this section after they are posted.
