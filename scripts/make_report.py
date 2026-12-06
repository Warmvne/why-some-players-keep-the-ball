"""Assemble the first draft of the write-up (HTML with videos, then PDF) from data/derived/report and data/derived/clips.

    uv run python scripts/make_report_figures.py
    uv run python scripts/make_clips.py ...            (trunk_pair, hips_pair, arms_pair; after build_viewer.py)
    uv run python scripts/make_report.py               (needs Google Chrome for the PDF)

Writes data/derived/report/draft.html and draft.pdf (never committed: they show SkillCorner data).
"""
from __future__ import annotations

import os
import shutil
import subprocess

OUT = "data/derived/report"
CLIPS = "data/derived/clips"
CHROME = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", "google-chrome", "chromium"]

CSS = """
:root { --ink:#16181d; --ink2:#5c5f66; --blue:#2a78d6; --line:#e6e4de; --bg:#ffffff; --soft:#f5f7fa; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 15px/1.6 "Segoe UI", system-ui, sans-serif; }
main { max-width: 920px; margin: 0 auto; padding: 40px 28px 80px; }
h1 { font-size: 32px; line-height: 1.2; margin: 0 0 6px; }
.sub { color: var(--ink2); margin: 0 0 22px; }
h2 { font-size: 21px; margin: 38px 0 8px; padding-top: 10px; border-top: 2px solid var(--line); }
h3 { font-size: 16px; margin: 22px 0 4px; }
p { margin: 8px 0; }
figure { margin: 18px 0; }
figure img, figure video { width: 100%; border: 1px solid var(--line); border-radius: 8px; background: #fff; }
figcaption { color: var(--ink2); font-size: 13px; margin-top: 4px; }
.tldr { background: var(--soft); border-left: 4px solid var(--blue); padding: 14px 18px; border-radius: 6px; }
.tldr li { margin: 3px 0; }
table { border-collapse: collapse; width: 100%; font-size: 13.5px; margin: 12px 0; }
th, td { border-bottom: 1px solid var(--line); padding: 7px 8px; text-align: left; vertical-align: top; }
th { background: var(--soft); }
.tag { display: inline-block; font-size: 11.5px; padding: 1px 8px; border-radius: 10px; color: #fff; }
.t1 { background: #2a78d6; } .t2 { background: #2e9e6a; } .t3 { background: #c98a1a; } .t4 { background: #7a5195; }
code, pre { font-family: Consolas, monospace; font-size: 13px; }
pre { background: var(--soft); padding: 12px 14px; border-radius: 6px; overflow-x: auto; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.note { color: var(--ink2); font-size: 13px; }
.draft { background: #fff7e6; border: 1px solid #f0d9a8; padding: 8px 12px; border-radius: 6px; font-size: 13px; color: #6b5200; }
@media print { .video-only { display: none; } h2 { break-before: auto; } figure { break-inside: avoid; } main { padding: 0 6px; } }
@media screen { .print-only { display: none; } }
@media (max-width: 700px) { .two { grid-template-columns: 1fr; } main { padding: 24px 16px; } }
"""


def fig(src, caption):
    return f'<figure><img src="{src}" alt=""><figcaption>{caption}</figcaption></figure>'


def clip(name, caption):
    return (f'<figure class="video-only"><video src="clips/{name}.mp4" controls loop muted playsinline></video>'
            f'<figcaption>{caption}</figcaption></figure>'
            f'<figure class="print-only"><img src="clips/{name}_still.png" alt=""><figcaption>{caption} '
            f'(video in the HTML version)</figcaption></figure>')


BODY = f"""
<main>
<p class="draft">First draft, 30 November 2026. Numbers come from notebooks 09 and 10 and <code>src/analytics_cup/analysis.py</code>. The final README keeps about 1,000 words and two figures; this version shows every visual we could use.</p>

<h1>Beyond the 38%: What Body Pose Reveals Under Pressure</h1>
<p class="sub">Analytics Cup 2.0 · SkillCorner × PySport · A-League 2024/25 open data with body pose · Amine & Marwane</p>

<div class="tldr"><b>In short.</b> The CIES Football Observatory found that context explains 38% of how well players keep the ball under high pressure, and attributed the rest to technique, orientation and perception, which position data cannot see. With SkillCorner's new body pose data we measure them on 1,832 possessions:
<ul>
<li><span class="tag t1">Technique</span> An <b>engaged trunk</b> at the reception goes with <b>+6.8 points</b> of retention per standard deviation under high pressure, and the effect only appears when the opponent is close.</li>
<li><span class="tag t2">Orientation</span> <b>Hips open to the opponent goal</b> go with <b>+5.4 points</b> of forward passes, and with more forward passes that arrive.</li>
<li><span class="tag t3">Technique</span> <b>Wide arms</b> cost about <b>2.5 points</b> per standard deviation, mostly on one-touch play.</li>
<li><span class="tag t4">Perception</span> <b>Scans</b> before the reception go with <b>fewer failed passes</b>: a lead, not yet proof on two matches.</li>
</ul></div>

<h2>1. Introduction</h2>
<p>In Monthly Report 93, the CIES used SkillCorner pressure data on 7,050 matches to study ball retention under high pressure. Team exposure to pressure and position explain <b>38%</b> of the differences between 6,444 players. The remaining 62% is individual talent, described as technique, orientation in space and perception of the game: exactly what tracking dots cannot show.</p>
{fig("f1_cies_38.png", "Figure A. The CIES finding we start from, and the three talents the body pose lets us measure.")}
<p>The Analytics Cup 2.0 released body pose for two A-League matches: 29 joints in 3D, 25 times per second, for every player. Our question: <b>at equal context, what does the ball carrier's body do when he keeps the ball under pressure?</b> With two matches this is an exploratory study: we report leads with their level of evidence, and every test we ran.</p>

<h2>2. Methods</h2>
<h3>Speaking the language of the CIES</h3>
<p>A possession is kept when the team still has the ball afterwards (a completed pass, a carry, or the same team possession going on), or when it ends with a shot or a foul won. Pressure is SkillCorner's <code>overall_pressure_start</code>, high or very high. On the 20 open matches we find 9.1 high-pressure situations per 90 minutes per outfield player (9.2 for CIES), and retention by position within 2.1 points of the published values.</p>
{fig("f2_pitch_high_pressure.png", "Figure B. The 419 high-pressure possessions of the two pose matches: 70% are kept, from 64% in the defensive third to 77% in the attacking third.")}
<h3>The residual, possession by possession</h3>
<p>Like the CIES model, a context model explains what can be explained without the body: pressure, position, pitch third, start type, reception difficulty, space, time to impact, passing options and opponents ahead. It is fitted on the <b>18 matches without pose</b> and applied to the two pose matches as an offset, so a body signal is judged only on what context leaves unexplained. Each signal adds a team effect, with errors clustered by player.</p>
<h3>From 29 joints to football signals</h3>
<p>35 signals before, at and after the reception: trunk lean (angle of the hip-to-neck segment with the vertical), arm span (wrist to wrist over leg length), hip orientation to the opponent goal, scans (head turned more than 60° away from the ball for at least 0.12 s in the 3 s before the reception), and more. Joints with a reported error above 15 cm are discarded.</p>
<h3>Guard rails for two matches</h3>
<p>A lead must hold in both matches, for the same player (conditional logit), without each of the four teams, and in a permutation test. We correct for multiple testing over all 150 tests of the exploration and report the 105-test catalogue in an appendix. Four new questions (notebook 10) were fixed before being run.</p>

<h2>3. Results</h2>
{fig("f3_factors_points.png", "Figure C (candidate Figure 1). Change for one standard deviation more of each signal, at equal context, with 95% intervals.")}
<table>
<tr><th>Talent</th><th>Factor</th><th>Effect at equal context</th><th>Robustness</th><th>Evidence</th></tr>
<tr><td>Technique</td><td>Trunk engaged, high pressure (411)</td><td>OR 1.39 [1.11; 1.75], +6.8 pts</td><td>Both matches, same player 1.37, 1.27 to 1.48 without each team, grows with pressure</td><td>Main lead (q = 0.10 over 150 tests)</td></tr>
<tr><td>Orientation</td><td>Hips open to goal (1,599 passes)</td><td>+5.4 pts of forward passes, OR 1.34</td><td>Both matches, every team, q &lt; 0.001; +3.8 pts of <i>completed</i> forward passes</td><td>Solid association</td></tr>
<tr><td>Technique</td><td>Arm span (1,819)</td><td>OR 0.80, −2.5 pts</td><td>Same player 0.82; weaker with well-measured wrists (0.84, p = 0.15)</td><td>Lead, measurement caveat</td></tr>
<tr><td>Perception</td><td>Scans, high pressure (208)</td><td>+3.5 pts [−2.5; +9.1]</td><td>Above 1 in 17 of 18 definitions; fewer failed passes (OR 0.70, p = 0.005)</td><td>Hypothesis</td></tr>
</table>

<h3>Technique: the trunk only matters when the opponent is close</h3>
{fig("f4_trunk_dose_response.png", "Figure D. Trunk lean has no effect without or with low pressure and a clear one under high pressure: the effect grows by ×1.15 per pressure level (p = 0.02).")}
<p>A posture that only pays off when an opponent is close is what a real mechanism looks like; noise would not follow the pressure gradient. Upright trunks lose the ball more by dispossession (18% against 11% for engaged trunks). Both the forward and the sideways components of the lean count.</p>
{fig("f6_trunk_skeletons.png", "Figure E. Two recorded receptions under high pressure with the same expected retention (75% and 70%), at the estimated contact.")}
{clip("trunk_pair", "Video 1. The same two receptions, half speed, aligned on the contact. Below, the trunk lean read from the skeleton.")}

<h3>Orientation: open hips play forward, and the pass arrives</h3>
{fig("f5_hips_passes.png", "Figure F. Every pass of the two matches played with the hips open to the opponent goal (left) or facing their own goal (right). Green: forward.")}
<p>One standard deviation more opening (about 48°) goes with 5.4 more points of forward passes, under high pressure as well (+5.7), and with 3.8 more points of forward passes that are completed. The value created (EPV) does not change: open hips move the ball forward, not necessarily into more dangerous zones.</p>
<div class="two">{fig("f7_hips_skeletons.png", "Figure G. Seen from above at the reception: hips facing the goal, then a forward pass; hips closed, then a back pass.")}</div>
{clip("hips_pair", "Video 2. Hips closed against hips open, with the hip angle to the goal below.")}

<h3>Technique: arms close to the body on one-touch play</h3>
<p>Wide arms go with failed passes (12% against 5% with close arms), mostly on one-touch play (OR 0.64). Wrists are the least precise joints (median error 18 cm): with well-measured wrists the effect keeps its sign but loses significance.</p>
{clip("arms_pair", "Video 3. Wide arms against arms close to the body, with the arm span below.")}

<h3>Perception: scans, a lead for more matches</h3>
{fig("f8_scans.png", "Figure H. Head angle to the ball in the 3 s before two receptions: no scan, and two scans.")}
<p>Each scan goes with 3 more points of retention under high pressure, but the interval includes zero and one match carries the effect. Over all pressures, scans go with fewer failed passes (OR 0.70). Two matches can only detect an odds ratio of about 1.55; eight matches would bring it to about 1.25.</p>

<h3>What the body adds to context</h3>
<p>From one match to the other, the four factors do not improve the prediction of retention (AUC 0.746 to 0.743) but improve forward passes (0.611 to 0.641). At player level, no body profile correlates with the CIES residual over 42 players: two matches show how the body works possession by possession, not yet who is better.</p>

<h2>4. Conclusion</h2>
<p><b>For the coach.</b> Under pressure, engage the trunk at the moment of contact; open the hips towards the opponent goal to play forward; keep the arms close on one-touch play; scan before receiving to make the next pass. These are leads to test in training, not rules.</p>
<p><b>For the recruiter.</b> The CIES residual says who keeps the ball better than context predicts. Body pose starts to say how: a trunk that engages under pressure, hips that open. On more matches, the same pipeline gives each player a body profile next to his residual.</p>
<p><b>Limits.</b> Two matches and four teams; posture measured around the possession start, about 0.2 s before contact; the ball comes from broadcast tracking, about half a metre off the feet; 150 exploratory tests plus 30 fixed ones. The receiving foot, a classic coaching cue, does not hold once the foot is read at contact.</p>

<h2>5. How to run</h2>
<pre>uv sync --frozen
uv run python scripts/download_data.py --no-tracking   # open data + body pose, streamed
uv run python scripts/run_extraction.py                # pose signals per possession
# then run submission.ipynb: the four factors, end to end
uv run python scripts/build_viewer.py --serve         # 3D viewer of every possession</pre>
<p class="note">Analysis code: <code>src/analytics_cup/analysis.py</code>. Detailed notebooks: <code>notebooks/</code>. Appendix of every signal: <code>docs/annexe_m4e.md</code>.</p>

<h2>References</h2>
<p class="note">Poli, Ravenel, Besson. Playing under high pressure and ball retention. CIES Football Observatory Monthly Report 93 (2024). · SkillCorner open data and body pose (2026). · Aksum et al. (2021), scanning in elite football. · US Soccer Federation, visual exploratory behaviour. · Analytics Cup projects: Pahuja (pressure and possession loss), Inghilterra (active support), DaniLopez23 (scans at reception).</p>
</main>
"""


def main():
    os.makedirs(os.path.join(OUT, "clips"), exist_ok=True)
    for name in ["trunk_pair", "hips_pair", "arms_pair"]:
        src = os.path.join(CLIPS, f"{name}.mp4")
        if os.path.exists(src):
            shutil.copy(src, os.path.join(OUT, "clips", f"{name}.mp4"))
            still = os.path.join(OUT, "clips", f"{name}_still.png")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-sseof", "-3.4", "-i", src, "-frames:v", "1", still], check=False)
    html = f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>" \
           f"<title>Beyond the 38%</title><style>{CSS}</style></head><body>{BODY}</body></html>"
    path = os.path.join(OUT, "draft.html")
    open(path, "w", encoding="utf-8").write(html)
    chrome = next((c for c in CHROME if shutil.which(c) or os.path.exists(c)), None)
    if chrome:
        pdf = os.path.abspath(os.path.join(OUT, "draft.pdf"))
        subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}",
                        "file:///" + os.path.abspath(path).replace("\\", "/")], check=False, capture_output=True)
        print("PDF:", pdf, os.path.exists(pdf))
    print("HTML:", os.path.abspath(path))


if __name__ == "__main__":
    main()
