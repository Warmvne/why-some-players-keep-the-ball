"""Editing kit of the 3-minute video, from the L5 script: cards, on-screen labels, English subtitles and a rough cut.

    uv run python scripts/make_video_kit.py       (first: shot, clips and figures in data/derived/video_kit/)
    uv run python scripts/make_video_edit.py      (then: everything below, in data/derived/video_kit/edit/)

Writes:
- cards/: title_card.png, cies_card.png, method_18_plus_2.png, endcard_github.png (1920 x 1080);
- labels/: the on-screen texts of the storyboard as transparent PNGs, to lay over the footage in the editor;
- subtitles_en.srt: English subtitles of the French voice-over (also copied to docs/video/, it holds no data);
- animatic.mp4: the 180 s timeline with every shot at its time, the subtitles burnt in, and a grey card for each
  shot still to film or record (cameo, viewer and terminal captures). Drop it in the editor as a guide track and
  replace the grey cards with the real takes.

Numbers come from NUMBERS in make_video_kit.py (submission.ipynb). Requires ffmpeg on the PATH.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

INK, INK2, GREY, BLUE, ORANGE, LINE = "#0b0b0b", "#52514e", "#b4b2ac", "#2a78d6", "#eb6834", "#d9d8d3"
from matplotlib import font_manager

_FONTS = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams["font.family"] = [f for f in ("Inter", "Segoe UI", "DejaVu Sans") if f in _FONTS][:1] or ["DejaVu Sans"]
W, H, DPI = 16, 9, 120                      # 1920 x 1080
REPO_URL = "github.com/Warmvne/Analytics_Cup_2_0"
SOURCE = "SkillCorner open data · A-League 2024/25"

# The L5 script (Notion, Marwane): start, end, speaker, English subtitle of the French line.
SCRIPT = [
    (0, 4, "Marwane", "He's losing it. The defender is already on him."),
    (4, 9, "Amine", "Wait, look at the other one. He's under pressure too, and he keeps it."),
    (9, 20, "Marwane", "Is it the pressure, or the way he receives the ball? That's what we set out to understand, "
                       "by studying the players' posture."),
    (20, 36, "Amine", "Across 7,050 matches, the CIES explains 38% of the differences in ball retention between "
                      "players with their position and the pressure their team faces. What remains is what happens "
                      "in the movement itself."),
    (36, 50, "Marwane", "With tracking, every player is a dot. With SkillCorner's skeletons, we see how he leans, "
                        "where his hips point and when his head turns."),
    (50, 70, "Amine", "We build a reference on 18 matches without body capture, with the pressure, the position and "
                      "the passing options at the start. Then we add the skeleton measures on two other matches: "
                      "1,832 possessions."),
    (70, 85, "Marwane", "Here, under high pressure, a more inclined trunk at the start of the possession goes with "
                        "almost seven more points of retention. It's a lead we find in both matches."),
    (85, 98, "Amine", "Hips more open to the opponent's goal go with five more points of forward passes. "
                      "The result is about the direction of the pass."),
    (98, 109, "Marwane", "Wider arms go with two and a half points less retention. The estimate weakens when the "
                         "wrists are measured better."),
    (109, 120, "Amine", "We started from scans, those head turns before the reception. Their link with retention "
                        "remains uncertain. Here are the four factors we studied."),
    (120, 133, "Marwane", "Under high pressure, the context predicts about 70% retention. We observe 61% with an "
                          "upright trunk, and 77% with a leaning trunk."),
    (133, 150, "Amine", "For a coach, these are sequences to review with the player and situations to replay in "
                        "training. For a recruiter, it's a complement to the player's profile. On two matches, "
                        "these associations remain exploratory."),
    (150, 171, "Marwane", "The code is under the MIT licence. We provide a Python package, a notebook and a 3D "
                          "viewer. Four commands are enough to install the project, download the data, extract the "
                          "measures and open the viewer. The notebook reproduces the analysis."),
    (171, 173, "Amine", "Your turn to review the play."),
    (173, 175, "Marwane", "The link is right here."),
]

# The storyboard: start, end, source in the kit (or "film:<file>" for a shot to film or record), label PNG or None.
TIMELINE = [
    (0, 4, "film:cameo_01_duo.mp4|Two-shot, eyes on the TV off frame. Marwane reacts to a loss.", None),
    (4, 9, "film:cameo_02_replique_amine.mp4|Reverse shot on Amine, who asks to go back to the play.", None),
    (9, 15, "film:cameo_03_face_camera.mp4|Marwane turns to the camera.", None),
    (15, 20, "cards/title_card.png", None),
    (20, 36, "cards/cies_card.png", None),
    (36, 50, "dots_to_skeleton.mp4", "label_same_play"),
    (50, 70, "cards/method_18_plus_2.png", None),
    (70, 85, "trunk_pair.mp4|viewer_trunk.mp4", "label_trunk"),
    (85, 98, "hips_pair.mp4|viewer_hips.mp4", "label_hips"),
    (98, 109, "arms_pair.mp4|viewer_arms.mp4", "label_arms"),
    (109, 114, "f8_scans.png", "label_scans"),
    (114, 120, "table1.png", "label_table"),
    (120, 133, "figure1.png", "label_figure1"),
    (133, 150, "film:cameo_04_implications.mp4|Back to the duo, Amine shows the slow motion. "
               "Cut briefly to viewer_trunk.mp4.", "label_implications"),
    (150, 171, "film:terminal_4_commandes.mp4 + viewer_navigation.mp4|Terminal with the four commands already "
               "typed, then the possessions explorer, then the notebook.", "label_commands"),
    (171, 175, "film:cameo_05_outro.mp4|Back to the camera for the last two lines.", None),
    (175, 180, "cards/endcard_github.png", None),
]

# On-screen texts (storyboard of L5), in English like the subtitles.
LABELS = {
    "label_same_play": ("Same play, two readings", None, None),
    "label_trunk": ("+6.8 pts", "retention under high pressure, per SD of trunk lean", "Exploratory lead"),
    "label_hips": ("+5.4 pts", "forward passes, per SD of hip opening", "Association"),
    "label_arms": ("−2.5 pts", "retention, per SD of arm span", "Sensitive to wrist measurement"),
    "label_scans": ("Scans", "the starting hypothesis · +3.5 pts per SD, OR CI 0.89 to 1.64", "Hypothesis"),
    "label_table": ("Four factors", "about 250 exploratory tests, each factor with its level of evidence", None),
    "label_figure1": ("Expected ≈ 70%", "observed: 61% upright trunk · 77% engaged trunk", None),
    "label_implications": ("Coach: review the reception · Recruiter: complete the profile",
                           "2 matches · 4 teams · exploratory results", None),
    "label_commands": ("Four commands", "download and extraction run off screen", None),
}

COMMANDS = ["uv sync --frozen",
            "uv run python scripts/download_data.py --no-tracking",
            "uv run python scripts/run_extraction.py",
            "uv run python scripts/build_viewer.py --serve"]


def _fig(bg="white"):
    fig = plt.figure(figsize=(W, H), dpi=DPI, facecolor=bg)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1920); ax.set_ylim(1080, 0); ax.axis("off")
    return fig, ax


def _save(fig, path, transparent=False):
    fig.savefig(path, dpi=DPI, transparent=transparent)
    plt.close(fig)
    return path


def title_card(path):
    fig, ax = _fig()
    ax.text(160, 440, "Beyond the 38%", fontsize=88, fontweight="bold", color=INK, va="baseline")
    ax.text(164, 540, "What Body Pose Reveals Under Pressure", fontsize=40, color=INK2, va="baseline")
    ax.plot([164, 560], [600, 600], color=BLUE, lw=6, solid_capstyle="butt")
    ax.text(164, 690, "Amine & Marwane", fontsize=30, color=INK, va="baseline")
    ax.text(164, 745, "Analytics Cup 2.0 · SkillCorner × PySport", fontsize=22, color=INK2, va="baseline")
    return _save(fig, path)


def cies_card(path):
    fig, ax = _fig()
    ax.text(160, 520, "38%", fontsize=210, fontweight="bold", color=INK, va="baseline")
    ax.text(170, 620, "of the differences in ball retention under high pressure", fontsize=34, color=INK,
            va="baseline")
    ax.text(170, 675, "between players", fontsize=34, color=INK, fontweight="bold", va="baseline")
    ax.text(170, 760, "explained by position + the team's exposure to pressure", fontsize=26, color=INK2,
            va="baseline")
    ax.text(170, 870, "CIES Football Observatory, Monthly Report 93 (March 2024) · 7,050 matches · SkillCorner data",
            fontsize=17, color=INK2, va="baseline")
    return _save(fig, path)


def method_card(path, n_pose=1832):
    fig, ax = _fig()
    boxes = [(140, "18 matches", "context only",
              ["pressure at the start", "position, pitch third, start type", "passing options, space, time",
               "opponents ahead"], GREY),
             (1040, "2 matches", "with body pose",
              [f"{n_pose:,} possessions", "35 body signals", "judged on what the context", "does not explain"], BLUE)]
    for x, head, sub, lines, col in boxes:
        ax.add_patch(FancyBboxPatch((x, 230), 740, 560, boxstyle="round,pad=0,rounding_size=18",
                                    facecolor="white", edgecolor=col, lw=4))
        ax.text(x + 50, 330, head, fontsize=46, fontweight="bold", color=INK, va="baseline")
        ax.text(x + 52, 390, sub, fontsize=26, color=col if col == BLUE else INK2, va="baseline")
        for k, line in enumerate(lines):
            ax.text(x + 52, 490 + 62 * k, line, fontsize=24, color=INK, va="baseline")
    ax.add_patch(FancyArrowPatch((900, 510), (1020, 510), arrowstyle="-|>", mutation_scale=40, lw=4, color=INK))
    ax.text(960, 470, "expected\nretention", fontsize=17, color=INK2, ha="center", va="bottom")
    ax.text(140, 850, "A context model learned without pose, then body signals tested on the two pose matches.",
            fontsize=19, color=INK2, va="baseline")
    ax.text(140, 885, "An exploration, checked match by match, player by player and team by team.", fontsize=19,
            color=INK2, va="baseline")
    return _save(fig, path)


def endcard(path):
    fig, ax = _fig()
    ax.text(960, 400, "Beyond the 38%", fontsize=72, fontweight="bold", color=INK, ha="center", va="baseline")
    ax.text(960, 480, "What Body Pose Reveals Under Pressure", fontsize=32, color=INK2, ha="center", va="baseline")
    ax.text(960, 600, REPO_URL, fontsize=40, color=BLUE, ha="center", va="baseline", family="monospace")
    ax.text(960, 700, "Amine & Marwane · MIT licence", fontsize=26, color=INK, ha="center", va="baseline")
    ax.text(960, 750, "Analytics Cup 2.0 · SkillCorner × PySport", fontsize=20, color=INK2, ha="center",
            va="baseline")
    return _save(fig, path)


def label_png(path, big, small=None, tag=None):
    """Top-left label on a transparent 1920 x 1080 frame, so it never meets the subtitles at the bottom."""
    fig, ax = _fig(bg="none")
    lines = 1 + (small is not None) + (tag is not None)
    ax.add_patch(FancyBboxPatch((50, 30), 1100, 70 + 60 * lines, boxstyle="round,pad=0,rounding_size=14",
                                facecolor="white", edgecolor=LINE, lw=2, alpha=0.94))
    ax.text(85, 120, big, fontsize=40, fontweight="bold", color=INK, va="baseline")
    y = 120
    if small:
        y += 58
        ax.text(87, y, small, fontsize=22, color=INK2, va="baseline")
    if tag:
        y += 58
        ax.text(87, y, tag, fontsize=20, color=ORANGE, fontweight="bold", va="baseline")
    return _save(fig, path, transparent=True)


def placeholder(path, name, what):
    fig, ax = _fig(bg="#e9e8e4")
    ax.text(960, 430, "TO FILM / RECORD", fontsize=30, color=INK2, ha="center", va="baseline", fontweight="bold")
    ax.text(960, 520, name, fontsize=34, color=INK, ha="center", va="baseline", family="monospace")
    ax.text(960, 600, what, fontsize=22, color=INK2, ha="center", va="baseline", wrap=True)
    return _save(fig, path)


def commands_card(path):
    fig, ax = _fig(bg="#111111")
    for k, c in enumerate(COMMANDS):
        ax.text(200, 380 + 90 * k, "$ " + c, fontsize=30, color="#f0efe9", family="monospace", va="baseline")
    ax.text(200, 860, "placeholder for terminal_4_commandes.mp4", fontsize=18, color="#8a8984", va="baseline")
    return _save(fig, path)


def _ts(s):
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def _wrap(text, width=46):
    """Lines of at most `width` characters, balanced so that no word is left alone on a line."""
    n = -(-len(text) // width)
    width = min(width, -(-len(text) // n) + 6)
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur]


def subtitles(path):
    """One cue per two lines of at most 46 characters, timed in proportion to their length within each line."""
    cues = []
    for start, end, _, text in SCRIPT:
        lines = _wrap(text)
        chunks = ["\n".join(lines[i:i + 2]) for i in range(0, len(lines), 2)]
        total = sum(len(c) for c in chunks)
        t = start
        for c in chunks:
            d = (end - start) * len(c) / total
            cues.append((t, t + d - 0.04, c))
            t += d
    with open(path, "w", encoding="utf-8") as f:
        for k, (a, b, c) in enumerate(cues, 1):
            f.write(f"{k}\n{_ts(a)} --> {_ts(b)}\n{c}\n\n")
    return path


def _ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def segment(src, dur, label, out):
    """One timeline piece, 1920 x 1080 at 25 fps: a still held, or a clip looped to the length, label on top."""
    # with a label, the footage goes under a 230 px band so the label never hides its own title
    box, top = ("1920:850", "230") if label else ("1920:1080", "(oh-ih)/2")
    fit = (f"scale={box}:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:{top}:white,"
           "setsar=1,fps=25")
    inputs = ["-loop", "1", "-i", src] if src.endswith(".png") else ["-stream_loop", "-1", "-i", src]
    if label:
        inputs += ["-i", label]
        vf = f"[0:v]{fit}[b];[b][1:v]overlay=0:0,format=yuv420p[v]"
    else:
        vf = f"[0:v]{fit},format=yuv420p[v]"
    _ff(*inputs, "-filter_complex", vf, "-map", "[v]", "-t", str(dur), "-an", "-c:v", "libx264", "-preset", "fast",
        "-crf", "20", out)


def animatic(kit, edit):
    tmp = os.path.join(edit, "_segments")
    os.makedirs(tmp, exist_ok=True)
    parts = []
    for k, (start, end, src, label) in enumerate(TIMELINE):
        if src.startswith("film:"):
            name, what = src[5:].split("|")
            src_path = os.path.join(tmp, f"todo_{k:02}.png")
            if "terminal" in name:
                commands_card(src_path)
            else:
                placeholder(src_path, name, what)
        else:
            name = src.split("|")[0]
            src_path = (os.path.join(edit, name) if name.startswith("cards/") else
                        os.path.join("figures", name) if os.path.exists(os.path.join("figures", name)) else
                        os.path.join(kit, name))          # Figure 1 and Table 1 straight from figures/, never stale
            if not os.path.exists(src_path):
                src_path = os.path.join(tmp, f"todo_{k:02}.png")
                placeholder(src_path, name, "missing: run make_video_kit.py and its scripts first")
        lab = os.path.join(edit, "labels", label + ".png") if label else None
        out = os.path.join(tmp, f"seg_{k:02}.mp4")
        segment(src_path, end - start, lab, out)
        parts.append(out)
    with open(os.path.join(tmp, "list.txt"), "w", encoding="utf-8") as f:
        f.writelines(f"file '{os.path.basename(p)}'\n" for p in parts)
    _ff("-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "list.txt"), "-c", "copy",
        os.path.join(tmp, "joined.mp4"))
    style = ("FontName=Segoe UI,FontSize=13,PrimaryColour=&H00FFFFFF,BackColour=&H99000000,BorderStyle=4,"
             "Outline=0,Shadow=0,MarginV=22")
    cwd = os.getcwd()
    os.chdir(edit)                      # the subtitles filter is happier with a bare relative path on Windows
    try:
        _ff("-i", os.path.join("_segments", "joined.mp4"), "-vf", f"subtitles=subtitles_en.srt:force_style='{style}'",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "animatic.mp4")
    finally:
        os.chdir(cwd)
    shutil.rmtree(tmp)
    return os.path.join(edit, "animatic.mp4")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kit", default="data/derived/video_kit")
    ap.add_argument("--no-animatic", action="store_true", help="cards, labels and subtitles only")
    a = ap.parse_args()
    edit = os.path.join(a.kit, "edit")
    for d in ("cards", "labels"):
        os.makedirs(os.path.join(edit, d), exist_ok=True)
    title_card(os.path.join(edit, "cards", "title_card.png"))
    cies_card(os.path.join(edit, "cards", "cies_card.png"))
    method_card(os.path.join(edit, "cards", "method_18_plus_2.png"))
    endcard(os.path.join(edit, "cards", "endcard_github.png"))
    for name, (big, small, tag) in LABELS.items():
        label_png(os.path.join(edit, "labels", name + ".png"), big, small, tag)
    srt = subtitles(os.path.join(edit, "subtitles_en.srt"))
    os.makedirs("docs/video", exist_ok=True)
    shutil.copy2(srt, "docs/video/subtitles_en.srt")
    print("Written: cards, labels, subtitles in", edit, "(subtitles also in docs/video/)")
    if not a.no_animatic:
        print("Written:", animatic(a.kit, edit))


if __name__ == "__main__":
    main()
