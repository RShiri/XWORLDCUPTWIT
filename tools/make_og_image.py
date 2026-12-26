"""Draw wc2026_dashboard/og.png, the picture that link previews show: the shot map of the final.

    python tools/make_og_image.py [match id]

Reads the match's generated detail file, so the picture always agrees with the site.
Needs matplotlib and Pillow (both are already pipeline requirements).
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, Rectangle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DASH = os.path.join(ROOT, "wc2026_dashboard")
FINAL = "2026_07_19_Winner_SF_1_vs_Winner_SF_2"
BG, LINE, INK, MUTED = "#050b14", "#2b5563", "#e8f8ff", "#a9c6d3"


def load(match_id: str) -> dict:
    with open(os.path.join(DASH, "matches_detail", match_id + ".js"), encoding="utf-8") as fh:
        text = fh.read()
    return json.loads(text.split("=", 1)[1].strip().rstrip(";"))


def pitch(ax) -> None:
    """A full pitch on a 105 x 68 grid."""
    kw = dict(fill=False, ec=LINE, lw=1.6)
    ax.add_patch(Rectangle((0, 0), 105, 68, **kw))
    ax.plot([52.5, 52.5], [0, 68], color=LINE, lw=1.6)
    ax.add_patch(Circle((52.5, 34), 9.15, **kw))
    for x, d in ((0, 1), (105, -1)):
        for w, h in ((16.5, 40.3), (5.5, 18.3)):
            ax.add_patch(Rectangle((x if d > 0 else x - w, 34 - h / 2), w, h, **kw))
        ax.add_patch(Rectangle((x - 1.6 if d > 0 else x, 34 - 3.66), 1.6, 7.32, **kw))
        t = (308, 52) if d > 0 else (128, 232)
        ax.add_patch(Arc((x + d * 11, 34), 18.3, 18.3, theta1=t[0], theta2=t[1], ec=LINE, lw=1.6))


def main() -> None:
    match_id = sys.argv[1] if len(sys.argv) > 1 else FINAL
    d = load(match_id)
    fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor=BG)
    ax = fig.add_axes((0.30, 0.05, 0.68, 0.78))
    pitch(ax)
    ax.set_xlim(-3, 108)
    ax.set_ylim(-2, 70)
    ax.set_aspect("equal")
    ax.axis("off")
    total = {"home": 0.0, "away": 0.0}
    for s in d["shots"]:
        total[s["team"]] += s["xg"]
        x, y = s["x"] * 1.05, s["y"] * 0.68
        if s["team"] == "away":                     # each side attacks its own way
            x, y = 105 - x, 68 - y
        col = d[s["team"]]["color"]
        ax.scatter(x, y, s=70 + s["xg"] * 1500, color=col, alpha=1 if s["goal"] else 0.6,
                   edgecolors="white" if s["goal"] else col, linewidths=3 if s["goal"] else 1, zorder=3)
    h, a = d["home"], d["away"]
    fig.text(0.035, 0.88, "World Cup 2026: match centre and xG lab", color=INK, fontsize=25, fontweight="bold", va="center")
    fig.text(0.035, 0.66, d["stage"], color=MUTED, fontsize=17)
    for y, side in ((0.54, "home"), (0.42, "away")):
        t = d[side]
        fig.text(0.035, y, t["name"], color=INK, fontsize=24, fontweight="bold")
        fig.text(0.265, y, str(t["score"]), color=INK, fontsize=24, fontweight="bold", ha="right")
        fig.text(0.035, y - 0.045, f"{total[side]:.2f} xG", color=MUTED, fontsize=15)
    fig.text(0.035, 0.20, "Every shot, sized by xG.\nWhite ring: the goal.", color=MUTED, fontsize=15, va="center", linespacing=1.5)
    out = os.path.join(DASH, "og.png")
    fig.savefig(out, facecolor=BG)
    from PIL import Image
    Image.open(out).convert("RGB").quantize(128).save(out, optimize=True)
    print(f"{h['name']} {h['score']}-{a['score']} {a['name']} -> {out} ({os.path.getsize(out) // 1024} KB)")


if __name__ == "__main__":
    main()
