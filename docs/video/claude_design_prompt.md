# Prompt for Claude Design: graphic package of the 3-minute video (L6)

*The video is shot and edited by us (cameo, voice-over, screen captures) in DaVinci Resolve or CapCut, following
Marwane's L5 script. Claude Design only makes the **graphic package**: four full-screen cards and the on-screen labels.
Attach `figure1.png`, `table1.png` and one still of the viewer (`viewer_still.png`, any frame of
`data/derived/video_kit/elements/viewer_trunk_engaged_kept.mp4`) as style references. These files come from
SkillCorner data: upload them to Claude Design only, never to the repository.*

---

## Prompt

You are designing the **graphic package of a 3-minute explainer video** for a football analytics competition
(Analytics Cup 2.0, SkillCorner × PySport). Title: **"Beyond the 38%: What Body Pose Reveals Under Pressure"**, by
Amine & Marwane. The video mixes a filmed cameo, a voice-over in French with English subtitles, and screen recordings
of our open-source 3D viewer of football players' skeletons. Audience: a jury of analysts, coaches, recruiters and
open-source developers. Tone: sober, precise, editorial (think data journalism in a quality newspaper), confident but
never hyped.

**What to deliver.** 13 separate elements, each a 1920 × 1080 frame:
- the 4 cards are full-screen, opaque;
- the 9 labels sit on a **transparent** background, so we can lay them over the footage.
Export every element as PNG. If you can animate, also give each a short build-in (0.6 s, text and rules sliding or
fading in) and build-out (0.3 s) as video. No sound.

**Layout constraints.**
- The bottom 180 px of every frame stay empty: the subtitles go there.
- Labels live in the **top-left corner** (within 80 px of the left and top edges, at most 900 px wide). The viewer
  footage underneath has its own UI, so the labels need a solid, quiet panel behind them, not floating text.
- On-screen text stays short; use exactly the texts below, with the same numbers. Do not add numbers, claims or
  icons of footballs, players or stadiums.

**Visual system** (taken from our viewer, so that cards, labels and footage read as one piece):
- background `#f4f4f1` (warm off-white), panels `#ffffff`, ink `#161616`, secondary text `#55554f`, muted `#8b8a84`,
  rules `#dddcd6`, accent `#1d4f91` (deep blue);
- players: ball carrier `#123f86`, teammates `#7fb2e5`, opponents `#e0612e`;
- one colour per body factor, as in the viewer's side panel: trunk `#1c7a46`, hips `#1d63b8`, arms `#a5680a`,
  head and scans `#6c3391`. Use it as a thin vertical bar or rule on the matching label, nothing more;
- one sans-serif family (Inter or similar), bold for the big numbers, tabular figures; monospace only for the URL;
- flat: no gradients, shadows, 3D, glow or stock imagery. Generous white space, strong typographic hierarchy, thin
  rules. The big numbers carry the design.

### The four cards

1. **`title_card`** (0:15–0:20, after the cameo). Main title "Beyond the 38%", subtitle "What Body Pose Reveals Under
   Pressure", then "Amine & Marwane" and, small, "Analytics Cup 2.0 · SkillCorner × PySport".
2. **`cies_card`** (0:20–0:36). A very large "38%". Under it: "of the differences between players in keeping the ball
   under pressure", then "explained by their position and their team's exposure to pressure". Source line, small:
   "CIES Football Observatory, Monthly Report 93 · 7,050 matches · SkillCorner data". If animated, a second beat adds
   one line: "What does the body add?" Never put any other number on this card: the 38% compares players, our
   results compare possessions.
3. **`method_18_plus_2`** (0:50–1:10). Two blocks linked by an arrow labelled "expected retention":
   - left, neutral grey: "18 matches", "context only", then four short lines: "pressure at the start", "position,
     pitch third, start type", "passing options, space, time", "opponents ahead";
   - right, accent blue: "2 matches", "with body pose", then "1,832 possessions", "35 body signals", "judged on what the
     context does not explain".
   - One line under both: "An exploration, checked match by match, player by player, team by team."
4. **`endcard_github`** (2:55–3:00). "Beyond the 38%", "What Body Pose Reveals Under Pressure", the link
   "github.com/Warmvne/Analytics_Cup_2_0" (monospace, the most visible element after the title), "Amine & Marwane ·
   MIT licence", "Analytics Cup 2.0 · SkillCorner × PySport".

### The nine labels (top-left, transparent background)

Each has a big line, a small line and, for the factors, an evidence tag. The tag is part of the result: it must be as
readable as the small line, never a footnote.

| File | Big line | Small line | Tag | Colour bar |
|---|---|---|---|---|
| `label_same_play` | Same play, two readings | dots: tracking · skeletons: body pose | | accent |
| `label_trunk` | +6.8 pts | balls kept under high pressure, per SD of trunk lean | Exploratory lead | trunk |
| `label_hips` | +5.4 pts | forward passes, per SD of hip opening to goal | Directional association | hips |
| `label_arms` | −2.5 pts | balls kept, per SD of arm span | Measurement-sensitive lead | arms |
| `label_scans` | Scans | our starting hypothesis · +3.5 pts per SD, interval 0.89 to 1.64 (odds ratio) | Hypothesis | head |
| `label_table` | Four factors | each with its level of evidence · about 250 exploratory tests | | accent |
| `label_figure1` | Expected ≈ 70% | observed: 61% with an upright trunk · 77% with an engaged trunk | | trunk |
| `label_implications` | Coach: review the reception · Recruiter: complete the profile | 2 matches · 4 teams · exploratory results | | accent |
| `label_commands` | Four commands | install, download, extract, open the viewer · the waits are cut | | accent |

**Rules.**
- Every effect is an association at equal context: never write "causes", "makes" or "improves".
- Use the minus sign "−" (not a hyphen) and the thin "≈" as given.
- Deliver a contact sheet of all 13 elements first so we can review them together, then the exports.

---

## Notes for us (not for the prompt)

**Already made** (`data/derived/video_kit/`, git-ignored because rendered from SkillCorner data):
- `elements/`: the real viewer, recorded frame by frame in Chrome, 1920 × 1080, 25 fps, 0.5x, about 12 s each:

  | File | Possession | Shot |
  |---|---|---|
  | `viewer_trunk_upright_lost.mp4` | `1925299-8_391` | 1:10–1:25 |
  | `viewer_trunk_engaged_kept.mp4` | `1925299-8_188` | 1:10–1:25, and 2:13–2:30 |
  | `viewer_hips_closed.mp4` | `1996435-8_455` (back pass) | 1:25–1:38 |
  | `viewer_hips_open.mp4` | `1996435-8_20` (forward pass) | 1:25–1:38 |
  | `viewer_arms_wide.mp4` | `1996435-8_8` | 1:38–1:49 |
  | `viewer_arms_narrow.mp4` | `1925299-8_400` | 1:38–1:49 |

  The recorder is not in the repository (a one-off script with Playwright).
- `dots_to_skeleton.mp4` (0:36–0:50), `f8_scans.png` (1:49–1:55), and `figures/table1.png`, `figures/figure1.png` in
  the repository.
- `docs/video/subtitles_en.srt`: English subtitles of the L5 script, timed on its timings.
- The cards and the rough cut of `scripts/make_video_edit.py` are placeholders only: replaced by this package.

**To record ourselves** (Win+Alt+R or OBS, 1920 × 1080):
- the viewer navigation (2:30–2:51): `uv run python scripts/build_viewer.py --skip-build --serve`, filter high
  pressure, sort by trunk lean, open a possession, press Play;
- the terminal: the four commands of the README, waits cut.

**Numbers** come from `submission.ipynb` (`NUMBERS` in `scripts/make_video_kit.py`). If the analysis changes, update
them here and in the subtitles.
