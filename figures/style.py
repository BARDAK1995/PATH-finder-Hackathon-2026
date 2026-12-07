"""Shared style of the five PATH-finder figures, and the numbers they draw.

Each figure is 11 in wide. GitHub shows a README image about 880 px wide, so one inch of a figure is 80 px on the
page, and text of 14 pt is about 16 px tall there, the size of the README text. Labels are 14 pt or more, ticks are
13 pt and titles are 20 pt. Every figure opens with the same header, a bold title and grey lines under it. The font
is DejaVu Sans, which matplotlib ships, so the same matplotlib version draws the same pixels on every machine.
"""
import json, subprocess, sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.path import Path as Line

WIDTH = 11.0  # inches, the same for every figure
DPI = 300
TITLE, LABEL, TEXT, TICK = 20, 15, 14, 13  # font sizes in pt
MARGIN = 0.3  # inches from the left edge to the header and the first box

# Colors: red for a flag, orange for the reader, grey for the models and for tiles that are not flagged.
INK, MUTED, GRID = "#1f2933", "#52606d", "#d9dee3"
FLAG, FLAG_BG = "#c0392b", "#fbe9e7"
READER, READER_LIGHT, READER_BG = "#c2550a", "#f0a560", "#fdf0e3"
MODEL, MODEL_BG, LOW_BG = "#7b8794", "#eef2f6", "#f4f5f7"
NOT_FLAGGED = "#c3cad2"


def numbers():
    """The JSON object that results/analyse.py prints."""
    script = Path(__file__).resolve().parent.parent / "results" / "analyse.py"
    run = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, check=True)
    return json.loads(run.stdout)


def setup():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": TEXT, "text.color": INK,
        "axes.labelsize": LABEL, "axes.labelcolor": INK, "axes.edgecolor": MUTED,
        "xtick.labelsize": TICK, "ytick.labelsize": TICK, "xtick.color": INK, "ytick.color": INK,
        "axes.spines.top": False, "axes.spines.right": False,
    })


def canvas(height):
    """A figure WIDTH wide and height tall, and one axes that spans it, in inches."""
    setup()
    fig = plt.figure(figsize=(WIDTH, height))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, WIDTH), ylim=(0, height))
    ax.axis("off")
    return fig, ax


def header(ax, title, *lines):
    """The bold title and the grey lines under it, at the same place in every figure."""
    top = ax.get_ylim()[1]
    ax.text(MARGIN, top - 0.42, title, fontsize=TITLE, weight="bold", va="center")
    for i, line in enumerate(lines):
        ax.text(MARGIN, top - 0.86 - 0.34 * i, line, color=MUTED, va="center")


def end_of(ax, text):
    """The right end of a text artist, in the data units of ax."""
    extent = text.get_window_extent(ax.figure.canvas.get_renderer())
    return ax.transData.inverted().transform(extent)[1, 0]


def heading(ax, x, y, head, note=""):
    """A bold heading, and a grey note on the same line after it."""
    t = ax.text(x, y, head, fontsize=LABEL, weight="bold", va="center")
    ax.text(end_of(ax, t) + 0.2, y, note, color=MUTED, va="center")


def plot_axes(fig, x, y, w, h):
    """An axes for data, placed in inches from the lower left corner of the figure."""
    width, height = fig.get_size_inches()
    return fig.add_axes([x / width, y / height, w / width, h / height])


def save(fig, path):
    """Write the PNG at a fixed size, without the software line, so two runs give the same file."""
    fig.savefig(path, dpi=DPI, metadata={"Software": None})


def box(ax, x, y, w, h, fill, edge, head="", body="", colour=INK, pad=0.16):
    """A rounded box with a bold first line and plain text under it."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.09", fc=fill, ec=edge, lw=1.6))
    ax.text(x + pad, y + h - pad, head, ha="left", va="top", fontsize=LABEL, weight="bold", color=colour)
    ax.text(x + pad, y + h - pad - 0.36, body, ha="left", va="top", fontsize=TEXT, color=colour, linespacing=1.3)


def arrow(ax, *points, colour=MUTED):
    """A line through the points with an arrow head at the last one."""
    ax.add_patch(FancyArrowPatch(path=Line(points), arrowstyle="-|>", mutation_scale=16, color=colour, lw=1.8,
                                 joinstyle="miter", capstyle="butt"))
