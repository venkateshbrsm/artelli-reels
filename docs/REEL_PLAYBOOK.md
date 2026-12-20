# Artelli reel playbook (learned from the ChatGPT master prompt, 15 Dec 2026)

Baseline (Dec 2026 analytics, from Venkatesh): median about 8 views a reel, 19 of 20 reels under 20 views,
zero saves or shares, 3-second skip rate 60% to 87%. The hook and the first 3 seconds are the main problem.

## Content
- 80% useful (teach one thing a business owner can do today), 20% promotion of Artelli services.
- Every reel gives one clear takeaway. No generic motivation, no repeated sales pitch.
- Rotate topics: AI tools for business, practical marketing tips, website mistakes and fixes, automation demos,
  getting customers, common business mistakes, before and after, relatable business situations,
  industry-specific advice (one business type per reel, all-India).
- Never invent testimonials, results or statistics. Label examples "Illustration only".

## First 2 seconds (hook)
- Show something moving at frame 1 (a chat arriving, a website loading, a notification). No title card, no logo intro.
- Specific, curious, plain: "Losing WhatsApp enquiries?", "Would you buy from this website?",
  "Why aren't customers calling?", "Test your website in 5 seconds."
- No misleading clickbait.

## Look and pacing
- Explain with visuals: phone screens, WhatsApp chats, website mock-ups, before and after, dashboards, counters,
  cursor movement, notifications, progressive reveals. Not text slides.
- 3 to 7 words a scene, one idea per scene, simple everyday English, big text, strong contrast, keep text clear of
  the Instagram interface (safe band y 240 to 1680).
- Something should move every 1 to 2 seconds; no screen stays static for several seconds.
- Reading-time rule still applies (viewers must be able to finish reading each scene).
- Preferred length 18 to 24 seconds. Closing screen short (about 5 seconds, number readable).
- Each reel has its own look: change composition, graphics and animation, not just the colours. Check the last 7
  posted reels before choosing; do not repeat the same layout, opening or colours.

## Caption
- Strong first line, one practical takeaway, one natural call to action (Save this, Share this with a business
  owner, Which would you choose?, Comment if this happens to you). Do not ask for a purchase every time.
- 3 to 8 hashtags: #smallbusinessindia #digitalmarketingindia plus trade tags.

## Quality check before scheduling (fix, then re-check)
Hook works in 2 seconds; a non-technical owner understands it; visuals explain the idea; text readable and not
clipped; no spelling mistakes; contact details correct (+91 7760111184, artellidigital.com); cover readable and in
the video's colours; one real takeaway; no unsupported claims; MP4 H.264 + AAC, 1080x1920, with music; look at
actual frames.

## Improve from data
- Each run, look at the results of earlier reels (Buffer post metrics where available; Venkatesh's Instagram
  Insights screenshots when he sends them): views, reach, watch time, 3-second skips, saves, shares, comments.
- Compare at similar ages (24 hours and 72 hours). Change one big thing at a time. Do not repeat formats that did
  badly without a real change. Targets 100, 500, 1,000 views are experiments, not promises.
- Keep a short results log in docs/RESULTS.md (reel id, topic, layout, hook, views at 24h and 72h, notes).

## Universal vs trade-specific test (15 Dec 2026, Venkatesh)
- The pain points are the same for every business, so a reel can be universal ("Business owners:") with a trade used only as the example inside the story.
- For two weeks, alternate: universal titles and trade titles (about half each). Log which kind each reel is in docs/RESULTS.md (column "audience: universal or trade").
- After two weeks compare views, saves and shares at 24 h and 72 h, then keep the better one as the default.

## Hook and follow line (16 Dec 2026, approved by Venkatesh)
Go by the reel's scheduled date, not the day it is made.

Until 29 Dec 2026: no change, so the universal vs trade test stays clean.

From reels scheduled for 30 Dec 2026:
- First line names the problem as the owner feels it, not a label. Yes: "Customer refusing to pay the bill?" No: "No bill fights".
- Second line says what the viewer gets by watching: "Send these 3 WhatsApps first".
- A first-time viewer must know within the first few seconds what the reel is about, why it matters to them, and what they get if they keep watching.
- The opening still needs movement and the business type or "Business owners". The reading-time and line-length rules still apply; shorten the wording if it does not fit.

Later, as a separate test (do not start until Venkatesh says so or the hook test has been compared):
- A reason to follow at the end, e.g. "Follow for one free way to get more customers, every day." Kept separate so we know which change made the difference.

## New layouts (20 Dec 2026)
tools/make_reel.py now also has: `types` (three types of owners, slide-in cards), `reveal` (before/after with a sweeping bar), `demo` (phone screen, finger taps, last step is a switch),
`confess` (big accent-colour lines with moving background). Each opens on a real scene, stays inside y 250 to 1520, and runs 13 to 15 s with the 3 s closing card and the 1 s cover at the end.
Argument shapes: see the examples near the end of tools/build_calendar.py (ids 55 to 58). SIMPLE_CHECK warns when text is too long, a demo has over 3 steps, or types has over 3 rows.

## Posting times (confirmed by Venkatesh, 20 Dec 2026; overrides the 07:00 default)
Owner moments (POV chat, types of owners, confession): 20:30 IST. Quick fixes, demos, before/after, how-tos: 07:00 IST. One reel a day at most; the gap-day check is per day (skip a day that already has a reel scheduled or sent, whatever the time).
Closing card removed (20 Dec 2026): reels end on the last scene, then a 1 s cover in the last second (thumbnailOffset = duration minus 500 ms).
