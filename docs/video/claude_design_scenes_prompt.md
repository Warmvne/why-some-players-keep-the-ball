# Prompt for Claude Design: animated scenes of the 3-minute video

*Second brief, after the graphic package (`claude_design_prompt.md`). This one asks Claude Design for the animated
scenes that run under our voice-over. Attach the style references from
`data/derived/video_kit/claude_design/references_scenes/` (the colours, the pitch and the opening are what we keep),
plus the clean renders `data/derived/video_kit/claude_design/plates/plate_*.mp4`, `figures/figure1.png` and
`figures/table1.png`. These files come from SkillCorner data: upload them to Claude
Design only, never to the repository.*

---

## Prompt

You are designing the **animated scenes of a 3-minute explainer video** for a football analytics competition
(Analytics Cup 2.0, SkillCorner × PySport). Title: **"Beyond the 38%: What Body Pose Reveals Under Pressure"**, by
Amine & Marwane. We measure the body of the player who receives the ball under pressure (trunk lean, hip orientation,
arm span, head turns) from SkillCorner's 3D skeletons, and ask what it adds to the context. Audience: analysts,
coaches, recruiters, open-source developers. Tone: sober, precise, editorial, like data journalism in a quality
newspaper. Confident, never hyped.

**Our own identity.** We want a distinctive look, not a copy of another explainer. Keep what the references show:
the warm off-white background, the sage pitch with white lines, the flat colours, the big numbers. Do not use:
- leader lines with a label at the end (a thin line from a body part to a pill of text);
- stopwatch rings, "−0.4 s" clocks, rubber stamps such as "ball lost";
- dark blue backgrounds, glow, gradients, shadows, 3D text, stock imagery, icons of balls or stadiums.

**How to annotate a body instead.** Make the measure part of the drawing: colour the body segment itself (the trunk
line turns green, the hip line blue, the wrists amber), draw the angle as a filled wedge or arc on the pitch or the
body, and put the value in a large number in a fixed side column, in the same colour. The eye links them by colour,
not by a line. One measure on screen at a time.

**Deliverables.** Eleven scenes, each 1920 × 1080, 25 fps, as video (MP4 H.264, or animated HTML we can record), no
sound. Each scene ends on a still of 2 s that we can extend in the edit. Also a contact sheet with three key frames
per scene, first, so we can review the direction before the full animation.

**Layout constraints.**
- Bottom-right rectangle x 1352–1872, y 740–1032 stays empty in every scene: our facecam goes there (except scene 1
  and the two filmed passages).
- The bottom 180 px stay free of text: subtitles go there.
- Use exactly the texts and numbers below. Do not add numbers or claims. Effects are associations at equal context:
  never write "causes", "makes" or "improves". Use the minus sign "−".

**Visual system.**
- background `#f4f4f1`, panels `#ffffff`, ink `#161616`, secondary `#55554f`, muted `#8a8a82`, rules `#d9d9d2`,
  accent `#1d4f91`;
- pitch `#cfdcc6` / `#c6d4bc` stripes, white lines;
- ball carrier `#161616`, teammates `#123f86`, opponents `#e0612e`;
- one colour per factor: trunk `#1c7a46`, hips `#1d63b8`, arms `#a5680a`, head and scans `#6c3391`; ball lost
  `#b5401a`, ball kept `#1c7a46`;
- Inter (bold for big numbers, tabular figures), IBM Plex Mono for commands and the URL.

**Skeletons.** Players are stick figures: 23 joints (nose, eyes, ears, neck, shoulders, elbows, wrists, mid-hip,
hips, knees, ankles, heels, big toes), lines of even width, round head, as in `ref_04_squelettes.png`. The attached
`plate_*.mp4` files are clean renders of the real actions (pitch and skeletons only, no text, real time): place them
in your layouts, crop, slow down or freeze them, and draw your annotations on top. In each one, the start of the
possession, the moment we measure, falls at 3.0 s.

### The scenes (times of the voice-over)

| # | Time | Scene | Voice (English subtitles) | What to show | Texts and numbers |
|---|---|---|---|---|---|
| 1 | 0:00–0:09 | Opening | "He's losing it. The defender is already on him. Wait, look at the other one. He's under pressure too, and he keeps it." | Keep the idea of `ref_01` and `ref_02`: a wide 3D view of the pitch, one receiver closed down and losing the ball, then a second receiver under the same pressure who keeps it. The defender's distance can shrink live. | "Same pressure. Different outcome." |
| 2 | 0:20–0:36 | The CIES | "Across 7,050 matches, the CIES explains 38% of the differences in ball retention between players with their position and the pressure their team faces. What remains is what happens in the movement itself." | A bar of the differences between players: 38% fills, the 62% left is what remains. | "7,050 matches", "38%", "explained by position and the team's exposure to pressure", "62%", "what remains: technique, orientation, perception". Source: "CIES Football Observatory, Monthly Report 93". |
| 3 | 0:36–0:50 | What the data sees | "With tracking, every player is a dot. With SkillCorner's skeletons, we see how he leans, where his hips point and when his head turns." | Top view, one dot per player (`ref_03`), the camera tilts to 3D and the dots rise into skeletons (`ref_04`). Then trunk, hips, head light up one by one on the receiver. | "1 dot per player", "29 joints, 25 times per second", "how he leans", "where his hips point", "when his head turns" |
| 4 | 0:50–1:10 | Method | "We build a reference on 18 matches without body capture, with the pressure, the position and the passing options at the start. Then we add the skeleton measures on two other matches: 1,832 possessions." | 18 matches feed a context model, which predicts the chance of keeping the ball; it is then applied to 2 matches it never saw, where we have the bodies. | "18 matches, tracking and events", "context model: expected chance of keeping the ball", "pressure", "position", "passing options", "2 matches with body pose", "1,832 possessions", "observed − expected" |
| 5 | 1:10–1:25 | Trunk | "Here, under high pressure, a more inclined trunk at the start of the possession goes with almost seven more points of retention. It's a lead we find in both matches." | Two receivers side by side, seen from the side, under high pressure. Upright trunk 6°, ball lost; engaged trunk 25°, ball kept. | "Upright trunk 6°", "Engaged trunk 25°", "+6.8 pts", "balls kept per SD of trunk lean, under high pressure", "found in both matches", tag "Main lead, exploratory" |
| 6 | 1:25–1:38 | Hips | "Hips more open to the opponent's goal go with five more points of forward passes. The result is about the direction of the pass." | Top view. Hips at 167° from the goal direction, pass backward; hips at 17°, pass forward. Show the goal direction and the hip direction, then the pass. | "Hips closed 167°", "Hips open 17°", "+5.4 pts", "forward passes per SD of hip opening", tag "Solid association, not causal" |
| 7 | 1:38–1:49 | Arms | "Wider arms go with two and a half points less retention. The estimate weakens when the wrists are measured better." | Front view. Span between the wrists, as a share of the leg length: 1.26 × leg, ball lost; 0.75 × leg, ball kept. | "Wide arms 1.26 × leg", "Arms close 0.75 × leg", "−2.5 pts", "balls kept per SD of arm span", tag "Lead with a measurement caveat", "weakens when the wrists are measured better" |
| 8 | 1:49–2:00 | Scans, then the four factors | "We started from scans, those head turns before the reception. Their link with retention remains uncertain. Here are the four factors we studied." | The receiver turns his head away from the ball 4 times in the 3 s before the reception; then the four factors (Table 1) build line by line. | "4 scans in 3 s", "uncertain: the interval crosses no effect". Table: Trunk lean +6.8 pts (Main lead, exploratory) · Hips open to goal +5.4 pts (Solid association, not causal) · Wider arm span −2.5 pts (Lead with a measurement caveat) · Scans before reception +3.5 pts (Hypothesis). Odds ratios and intervals: 1.39 [1.11–1.75], 1.33 [1.19–1.50], 0.80 [0.70–0.92], 1.21 [0.89–1.64]. |
| 9 | 2:00–2:13 | Out of 10 | "Under high pressure, the context predicts about 70% retention. We observe 61% with an upright trunk, and 77% with a leaning trunk." | Figure 1 as pictograms: out of 10 balls under high pressure, how many are kept. | "Context predicts ≈ 70%", "Upright trunk (8° at the start) 61%", "Engaged trunk (20° at the start) 77%", "6 in 10 vs 8 in 10" |
| 10 | 2:30–2:51 | Open source | "The code is under the MIT licence. We provide a Python package, a notebook and a 3D viewer. Four commands are enough to install the project, download the data, extract the measures and open the viewer. The notebook reproduces the analysis." | The three pieces, then the four commands typed in a terminal, then the viewer. | "MIT licence", "Python package", "Notebook: reproduces every number", "3D viewer: 1,832 possessions to replay", commands: `uv sync --frozen`, `uv run --frozen python scripts/download_data.py --no-tracking`, `uv run --frozen python scripts/run_extraction.py`, `uv run --frozen python scripts/build_viewer.py --serve` |
| 11 | 2:51–3:00 | End | "Your turn to review the play. The link is right here." | The link, typed. | "Your turn to review the play.", "github.com/Warmvne/Analytics_Cup_2_0", "Amine & Marwane · MIT licence · Analytics Cup 2.0" |

Between 0:09–0:20 and 2:13–2:30 we are on camera; you only make, for 2:13–2:30, three panels to lay over our
footage on the left: "Coach: sequences to review with the player, situations to replay in training", "Recruiter: a
complement to the player's profile", "Exploratory: two matches, associations, not causes".

---

## Notes for us (not for the prompt)

- Keep from the current version (`data/derived/video_kit/motion/`): the colours, the pitch, the opening. Drop the
  leader-line labels, the clock rings and the stamps.
- Clean plates to attach: `data/derived/video_kit/claude_design/plates/` (11 videos, index in `LISEZMOI.md`).
  Rendered with `motion/source/plates.js`.
- Numbers come from `data/derived/video_kit/numbers.json` and the README. If the analysis changes, update them here.
