# Prompt for Claude Design: visuals of the 3-minute video (V4 → L6)

> **Update 09/12.** The final script mixes filmed shots (cameo, voice-over) with data shots, so the video is edited
> in a video editor, not generated. `scripts/make_video_edit.py` builds the editing material from the script:
> cards, on-screen labels, English subtitles (`subtitles_en.srt`) and a 180 s rough cut (`animatic.mp4`). This prompt
> stays as an optional way to restyle the cards.

*Rules updated by the organisers: the video can last **3 minutes** and must cover what we did, why we chose this
problem, how we approached and solved it, and the project's implications and open-source potential. The README
(1,000 words, 2 figures or tables) must be aligned with the video.*

*The voice-over script is L5 (Marwane): paste the timed script into the prompt where marked before sending it.
Attach the files of `data/derived/video_kit/` (`uv run python scripts/make_video_kit.py` builds them) and the viewer
captures listed at the bottom. Those files are rendered from SkillCorner data: upload them to Claude Design only,
never to the repository.*

---

## Prompt

You are designing the visuals of a **3-minute explainer video** for a football analytics competition (Analytics Cup
2.0, SkillCorner × PySport, Research track). Title: **"Beyond the 38%: What Body Pose Reveals Under Pressure"**.
Audience: the review panel (analysts, coaches, recruiters, open-source developers). Tone: sober, precise, data
journalism, no hype. One of the two authors records the voice-over separately; the visuals follow the script below.
The video must answer, in this order: **what we did, why, how, and what it changes (implications and open-source
potential)**.

**Voice-over script (timed):** *[paste the L5 script here]*

**Format.** 16:9, 1920 × 1080, 25 fps, 180 s at most. One motion composition with 5 chapters, exportable as video.
A thin chapter marker top left ("1 What · 2 Why · 3 How · 4 Implications · 5 Open source") highlights the current
chapter. Keep on-screen text short (10 words at most per caption) and on screen for 2.5 s at least. No music cues.

**Visual system.** White background, near-black ink (#0b0b0b), grey secondary text (#52514e). The attached clips
already use this colour code; keep it everywhere:
- ball carrier: blue #2a78d6
- opponents: orange #eb6834
- teammates: grey #b4b2ac
- ball: black

One sans-serif typeface (Inter or similar), tabular figures for numbers, a monospace face for code and commands only.
Thin rules, no gradients, no 3D effects of your own, no stock football imagery or player photos: every football image
comes from the attached files. Small source line bottom right on data scenes: "SkillCorner open data, A-League
2024/25".

**Attached files** (`numbers.json` holds every number; do not invent or round differently):
- `f1_cies_38.png`: the CIES finding.
- `dots_to_skeleton.mp4` (6.5 s, 1920 × 1080): one real possession under very high pressure, players as dots, then
  the dots grow into skeletons. Captions burnt in.
- Viewer captures (screen recordings of our open-source 3D viewer): `viewer_overview.mp4`, `viewer_trunk.mp4`,
  `viewer_hips.mp4`, `viewer_arms.mp4`. Fallback for the three factors: `trunk_pair.mp4`, `hips_pair.mp4`,
  `arms_pair.mp4` (1100 × 680, two real possessions side by side, aligned on the first touch, measure plotted below).
- `table1.png`: the four factors by CIES talent (effects with intervals, robustness, evidence level).
- `figure1.png`: under high pressure, balls kept minus what the context expects, by third of trunk lean.
- `f4_trunk_dose_response.png`, `f8_scans.png`, `f6_trunk_skeletons.png`, `f7_hips_skeletons.png`: supporting stills.
- `terminal_run.mp4`: the four commands that reproduce everything, run in a clean environment.

**Storyboard** (adapt the timings to the script).

1. **0:00–0:20 · What we did.** Open on `viewer_overview.mp4` playing one possession under pressure. Caption: "We
   measured what the body does when a player keeps the ball under pressure." Then three counters appear: "20 matches ·
   1,832 possessions with body pose · 35 body signals".
2. **0:20–0:50 · Why this problem.**
   - A big "38%". Caption: "Context explains 38% of how well players keep the ball under pressure" (CIES Monthly
     Report 93, 7,050 matches, SkillCorner data). Use `f1_cies_38.png` or rebuild it as a simple animated bar.
   - Second beat: "The rest: technique, orientation, perception. Invisible in position data."
   - Third beat: `dots_to_skeleton.mp4` full screen: "Body pose, new this year, makes them visible."
   - The 38% compares players, never possessions: do not put any of our numbers next to it.
3. **0:50–2:00 · How we approached and solved it.**
   - *0:50–1:05 · Method in three steps*, as three simple cards appearing in sequence: "1. Same definitions as the
     CIES" · "2. A context model learned on 18 matches without pose" · "3. Body signals judged on what context does not
     explain". A thin line under the cards: "2 matches only: every lead checked by match, by player, team by team".
   - *1:05–1:45 · The factors, in the viewer* (about 12 s each). The viewer capture framed in the centre (scale up,
     keep the aspect ratio, white margins), a title card on the left, the effect as a big number on the right, the
     evidence tag under it.
     - Trunk: "Trunk engaged under high pressure". "+6.8 pts" with "balls kept per SD, at equal context". Tag:
       "Exploratory lead". Then 2 s on `f4_trunk_dose_response.png`: "and the effect grows with pressure".
     - Hips: "Hips open to goal". "+5.4 pts" with "forward passes per SD". Tag: "Directional association".
     - Arms: "Wide arms". "−2.5 pts" with "balls kept per SD". Tag: "Measurement-sensitive lead".
   - *1:45–1:55 · Scans, honestly.* "Scanning before the ball arrives": "Fewer failed passes (OR 0.70)", then "On
     keeping the ball: not proven on 2 matches". Tag "Hypothesis". `f8_scans.png` or a head icon turning.
   - *1:55–2:00 · Table 1.* `table1.png`, slow push-in: "Four factors, each with its level of evidence." One line under
     it: "Receiving foot: tested, not supported."
4. **2:00–2:30 · Implications.**
   - `figure1.png` for 5 s: "Same expected retention, different bodies."
   - Two cards: "Coach: trunk engaged, arms close, hips open to go forward." · "Recruiter: read the CIES residual with
     a body profile."
   - One honest line: "Body pose explains how the ball goes forward more than whether it is kept." Then: "Next: confirm
     trunk and scans on more matches."
5. **2:30–3:00 · Open-source potential.**
   - Split screen: left, `terminal_run.mp4` (the four commands, monospace); right, three items appearing: "A Python
     package: SkillCorner body pose → 35 football signals" · "A CIES-style context model, reusable" · "A 3D viewer of
     every possession".
   - Last 8 s: the title, "Amine & Marwane", the repo link *[GitHub URL]*, "MIT licence", and "Analytics Cup 2.0 ·
     SkillCorner × PySport".

**Rules.**
- Every effect is an association at equal context: never "causes" or "makes players keep the ball".
- The evidence tag always sits next to its number, same size as the caption.
- Recorded possessions and viewer captures are never altered: only frame, scale, crop margins and fade.
- Transitions: simple cuts or 300 ms cross-fades. No zoom-punches, no whooshes.
- Deliver the composition plus a still of each chapter so we can review the layout before export.

---

## Notes for us (not for the prompt)

**Captures to record** (1920 × 1080, any screen recorder). Viewer: `uv run python scripts/build_viewer.py
--skip-build --serve`, then open a possession with `http://localhost:8000/#/p/<id>`.

| File | Content | What to show |
|---|---|---|
| `viewer_overview.mp4` | the possession list | filter high pressure, sort by trunk lean, open `1925299-8_188`, 3D replay (15 to 20 s) |
| `viewer_trunk.mp4` | `1925299-8_391` (upright, ball lost), then `1925299-8_188` (engaged, ball kept) | side view, trunk lean curve |
| `viewer_hips.mp4` | `1996435-8_455` (hips closed, back pass), then `1996435-8_20` (hips open, forward pass) | view from behind, hips to goal |
| `viewer_arms.mp4` | `1996435-8_8` (wide arms), then `1925299-8_400` (arms close) | front view, arm span |
| `terminal_run.mp4` | `uv sync --frozen`, `download_data.py`, `run_extraction.py`, `build_viewer.py --serve` | cut the waiting, keep each command readable |

The factor pairs are those of `scripts/make_clips.py`, kept as fallback clips. The back foot / front foot pair of the
first storyboard is dropped: the receiving foot is in the appendix (not supported).

- The L5 script has the final say on timings. The README must follow the same order (what, why, how, implications,
  open source) and the same numbers.
- To change the possession of the dots-to-skeleton shot: `make_video_kit.py --clip <id>`.
- Numbers come from `submission.ipynb`. If the analysis changes, update `NUMBERS` in `scripts/make_video_kit.py`
  and this prompt together.
- Open question for the README and the video: one unit per factor. The subject sheet gave "about 5 points" for the
  arms and "+3.1 points per scan"; the analysis module gives points per SD (−2.5 and +3.5).
