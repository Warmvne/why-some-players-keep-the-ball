# Prompt for Claude Design: the 1-minute video (V4 → L6)

*To paste into Claude Design with the files of `data/derived/video_kit/` attached
(`uv run python scripts/make_video_kit.py` builds them). Those files are rendered from SkillCorner data: upload them
to Claude Design only, never to the repository.*

---

## Prompt

You are designing the visuals of a **60-second explainer video** for a football analytics competition (Analytics Cup
2.0, SkillCorner × PySport, Research track). Title: **"Beyond the 38%: What Body Pose Reveals Under Pressure"**.
Audience: analysts and coaches. Tone: sober, precise, data journalism (think The Athletic / FT graphics), no hype.

**Format.** 16:9, 1920 × 1080, 25 fps, 60 s. One motion composition with 5 scenes, exportable as video. Voice-over
is recorded separately: leave room for it, keep on-screen text short (max 8 words per caption) and readable for
2 s at least. No music cues needed.

**Visual system.** White background, near-black ink (#0b0b0b), grey secondary text (#52514e). The attached clips
already use the colour code below; keep it everywhere:
- ball carrier: blue #2a78d6
- opponents: orange #eb6834
- teammates: grey #b4b2ac
- ball: black

One sans-serif typeface (Inter or similar), numbers in tabular figures. Thin rules, no gradients, no 3D effects of
your own, no stock football imagery or player photos: every football image comes from the attached files.
Small source line bottom right on data scenes: "SkillCorner open data, A-League 2024/25".

**Attached files** (`numbers.json` holds every number; do not invent or round differently):
- `f1_cies_38.png`: the CIES finding that context explains 38% of ball retention.
- `dots_to_skeleton.mp4` (6.5 s, 1920 × 1080): one real possession, players as dots, then the dots grow into skeletons.
- `trunk_pair.mp4`, `hips_pair.mp4`, `arms_pair.mp4` (1100 × 680): two real possessions side by side, aligned on the
  first touch, with the body measure plotted below. Titles are burnt in.
- `figure1.png`: under high pressure, balls kept minus what context expects, by third of trunk lean.
- `f3_factors_points.png`, `f4_trunk_dose_response.png`, `f8_scans.png`, `f6_trunk_skeletons.png`,
  `f7_hips_skeletons.png`, `table1.md`: supporting figures, use if a scene needs a still.

**Storyboard.**

1. **0–10 s · The 38%.** Open on a single big number "38%". Caption: "Context explains 38% of balls kept." Then a
   second line appears: "The rest? Look at the body." Use `f1_cies_38.png` as a brief backing still or rebuild it
   as a simple animated bar in the visual system.
2. **10–20 s · From dots to bodies.** Full-screen `dots_to_skeleton.mp4`. Its own captions are burnt in; add only
   a lower third at the end: "1,832 possessions · 2 matches · 23 joints per player".
3. **20–45 s · Three body factors** (about 8 s each). For each: the pair clip framed in the centre (scale up, keep
   the aspect ratio, white margins), a title card on the left, and the effect as a big number on the right.
   - Trunk: `trunk_pair.mp4`. Title "Trunk engaged under high pressure". Number "+6.8 pts" with the line
     "balls kept per SD, at equal context". Tag: "Main lead, exploratory".
   - Hips: `hips_pair.mp4`. Title "Hips open to goal". Number "+5.4 pts" with "forward passes per SD". Tag:
     "Solid association, not causal".
   - Arms: `arms_pair.mp4`. Title "Wide arms". Number "−2.5 pts" with "balls kept per SD". Tag: "Lead with a
     measurement caveat".
   End the section on `figure1.png` for 2 s with the caption "Same expected retention, different bodies."
4. **45–55 s · Scans.** Title "Scanning before the ball arrives". Number "+3.5 pts" with "per SD, n = 208". Tag
   "Hypothesis". Use `f8_scans.png` or animate a head icon turning; keep it honest: this one is not significant.
5. **55–60 s · Message.** Two lines on white: "Context is 38%. The body is part of the rest." Then the title, the
   team "Amine & Marwane" and "Analytics Cup 2.0 · SkillCorner × PySport".

**Rules.**
- Every effect is an association at equal context, never "causes" or "makes players keep the ball".
- Always show the evidence tag next to the number, same size as the caption.
- The clips show recorded possessions: never alter them, only frame, scale, crop margins and fade.
- Transitions: simple cuts or 300 ms cross-fades. No zoom-punches, no whooshes.
- Deliver the composition plus a still of each scene so we can review the layout before export.

---

## Notes for us (not for the prompt)

- The voice-over script is L5 (60 s storyboard in the "Livrables restants" doc); the scene timings above follow it.
- To change the possession of scene 2: `make_video_kit.py --clip <id>` (ids from the viewer).
- The pair clips are 1100 × 680. For sharper scaling, re-render them with a higher `dpi` in `make_clips.py`.
- Numbers come from `submission.ipynb` (Table 1). If the analysis changes, update `NUMBERS` in
  `scripts/make_video_kit.py` and this prompt together.
