# Prompt for Claude Design: visuals of the 1-minute video (V4 → L6)

*The voice-over script is L5 (Marwane): paste the timed script into the prompt where marked before sending it.
Attach the files of `data/derived/video_kit/` (`uv run python scripts/make_video_kit.py` builds them) and the viewer
captures listed at the bottom. Those files are rendered from SkillCorner data: upload them to Claude Design only,
never to the repository.*

---

## Prompt

You are designing the visuals of a **60-second explainer video** for a football analytics competition (Analytics Cup
2.0, SkillCorner × PySport, Research track). Title: **"Beyond the 38%: What Body Pose Reveals Under Pressure"**.
Audience: analysts, coaches and recruiters. Tone: sober, precise, data journalism, no hype. One of the two authors
records the voice-over separately; the visuals follow the script below.

**Voice-over script (timed):** *[paste the L5 script here]*

**Format.** 16:9, 1920 × 1080, 25 fps, 60 s. One motion composition with 5 scenes, exportable as video. Keep
on-screen text short (8 words at most per caption) and on screen for 2 s at least. No music cues.

**Visual system.** White background, near-black ink (#0b0b0b), grey secondary text (#52514e). The attached clips
already use this colour code; keep it everywhere:
- ball carrier: blue #2a78d6
- opponents: orange #eb6834
- teammates: grey #b4b2ac
- ball: black

One sans-serif typeface (Inter or similar), tabular figures for numbers. Thin rules, no gradients, no 3D effects of
your own, no stock football imagery or player photos: every football image comes from the attached files. Small
source line bottom right on data scenes: "SkillCorner open data, A-League 2024/25".

**Attached files** (`numbers.json` holds every number; do not invent or round differently):
- `f1_cies_38.png`: the CIES finding.
- `dots_to_skeleton.mp4` (6.5 s, 1920 × 1080): one real possession under very high pressure, players as dots, then
  the dots grow into skeletons. Captions burnt in.
- Viewer captures `viewer_trunk.mp4`, `viewer_hips.mp4`, `viewer_arms.mp4`: screen recordings of our open-source 3D
  viewer, one per factor. Fallback if missing: `trunk_pair.mp4`, `hips_pair.mp4`, `arms_pair.mp4` (1100 × 680, two
  real possessions side by side, aligned on the first touch, body measure plotted below).
- `table1.png`: the four factors by CIES talent (effects with intervals, robustness, evidence level).
- `figure1.png`: under high pressure, balls kept minus what the context expects, by third of trunk lean.
- `f8_scans.png`, `f6_trunk_skeletons.png`, `f7_hips_skeletons.png`: supporting stills.

**Storyboard** (timings of the subject sheet; adapt to the script).

1. **0–10 s · The CIES finding.** A big "38%". Caption: "Context explains 38% of how well players keep the ball
   under pressure." Second line: "The rest: technique, orientation, perception." Use `f1_cies_38.png` or rebuild it
   as a simple animated bar in the visual system. The 38% compares players, never possessions: do not put any of our
   numbers next to it.
2. **10–20 s · What positions cannot see.** Full-screen `dots_to_skeleton.mp4`. Lower third at the end:
   "1,832 possessions · 2 matches · 29 joints per player".
3. **20–45 s · The viewer, factor by factor** (about 8 s each). The viewer capture framed in the centre (scale up,
   keep the aspect ratio, white margins), a title card on the left, the effect as a big number on the right, and the
   evidence tag under it.
   - Trunk: "Trunk engaged under high pressure". "+6.8 pts" with "balls kept per SD, at equal context". Tag:
     "Exploratory lead". Optional 1 s: "and the effect grows with pressure".
   - Hips: "Hips open to goal". "+5.4 pts" with "forward passes per SD". Tag: "Directional association".
   - Arms: "Wide arms". "−2.5 pts" with "balls kept per SD". Tag: "Measurement-sensitive lead".
   End the section on `table1.png` for 2 to 3 s, slow push-in, caption "Four factors, each with its evidence".
4. **45–55 s · Scans: what we cannot prove yet.** Title "Scanning before the ball arrives". Two facts, one after the
   other: "Fewer failed passes (OR 0.70)" then "On keeping the ball: not proven on 2 matches". Tag "Hypothesis".
   Use `f8_scans.png` or animate a head icon turning.
5. **55–60 s · For the coach and the recruiter.** Two short lines: "Coach: trunk engaged, arms close, hips open to go
   forward." "Recruiter: read the CIES residual with a body profile." Then the title, "Amine & Marwane", the repo
   link *[GitHub URL]* and "Analytics Cup 2.0 · SkillCorner × PySport".

**Rules.**
- Every effect is an association at equal context: never "causes" or "makes players keep the ball".
- The evidence tag always sits next to its number, same size as the caption.
- Recorded possessions and viewer captures are never altered: only frame, scale, crop margins and fade.
- Transitions: simple cuts or 300 ms cross-fades. No zoom-punches, no whooshes.
- Deliver the composition plus a still of each scene so we can review the layout before export.

---

## Notes for us (not for the prompt)

**Viewer captures to record** (`uv run python scripts/build_viewer.py --skip-build --serve`, then open each
possession with `http://localhost:8000/#/p/<id>`; record 6 to 8 s of the 3D replay with the carrier's measures,
1920 × 1080, with any screen recorder):

| File | Possessions | What to show |
|---|---|---|
| `viewer_trunk.mp4` | `1925299-8_391` (upright, ball lost), then `1925299-8_188` (engaged, ball kept) | side view, trunk lean curve |
| `viewer_hips.mp4` | `1996435-8_455` (hips closed, back pass), then `1996435-8_20` (hips open, forward pass) | view from behind, hips to goal |
| `viewer_arms.mp4` | `1996435-8_8` (wide arms), then `1925299-8_400` (arms close) | front view, arm span |

These are the pairs of `scripts/make_clips.py`, kept as the fallback clips. The back foot / front foot pair of the
first storyboard is dropped: the receiving foot is now in the appendix (not supported).

- Scene timings follow section 5 of the subject sheet; the L5 script has the final say.
- To change the possession of scene 2: `make_video_kit.py --clip <id>`.
- Numbers come from `submission.ipynb`. If the analysis changes, update `NUMBERS` in `scripts/make_video_kit.py`
  and this prompt together.
- Open question for the README and the video: one unit per factor. The subject sheet gave "about 5 points" for the
  arms and "+3.1 points per scan"; the analysis module gives points per SD (−2.5 and +3.5).
