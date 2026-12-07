"""Figure 2: what one request to the reader holds, and what comes back.

    python figures/make_one_read.py

The figure is a schematic. It draws no tile image, so each tile is a plain labeled square. It shows no score, and
the letters c, p and s stand for a class code, a class score and a cosine. Each fact in it comes from a file of the
pipeline in this repository. The parts of the request, the model and the effort are those of
pipeline/templates/R4_scores_nine.json. The request also holds the two short introduction texts of pipeline/frozen/,
which the figure leaves out, so it states no order. The reference lines and the score block are those of ref_line()
and score_block() in pipeline/common.py, which also holds the nine class codes. The question and the form of the
reply are block 0 of pipeline/t4/T4_READ_PROMPT.md, which asks for a reason of at most 40 words. The figure holds no
count, so this script reads no output of results/analyse.py. It writes one_read.png beside itself.
"""
from pathlib import Path

from matplotlib.patches import Rectangle

import style as S

HERE = Path(__file__).resolve().parent
CLASSES = ("ADI", "BACK", "DEB", "LYM", "MUC", "MUS", "NORM", "STR", "TUM")  # C9 of pipeline/common.py
SCORE_LINES = ("CONCH", "MUSK", "Supervised head")  # the line labels of score_block()


def square(ax, x, y, size, label, edge, lw):
    """A tile, drawn as a plain square with its label inside."""
    ax.add_patch(Rectangle((x, y), size, size, fc=S.LOW_BG, ec=edge, lw=lw))
    ax.text(x + size / 2, y + size / 2, label, ha="center", va="center", linespacing=1.3)


def build():
    fig, ax = S.canvas(8.68)
    S.header(ax, "PATH-finder reader: one request and its reply",
             "A read is one request for one tile, a hard tile or a safety-net tile.",
             "c stands for a class code, p for a class score with two decimals, and s for a cosine with three "
             "decimals.")

    # The reply box sets the height of the lower row. The request box sits above it, and its parts are placed from
    # its lower edge.
    left, right, inner = S.MARGIN, S.WIDTH - S.MARGIN, S.MARGIN + 0.3
    low, reply_h = 0.3, 1.93
    base = low + reply_h + 0.35
    S.box(ax, left, base, right - left, 4.55, "white", S.MUTED)
    S.heading(ax, left + 0.16, base + 4.27, "Request", "one user message, no system prompt, no tools")

    tile, ref, gap, top = 1.35, 0.95, 0.22, base + 3.55
    S.heading(ax, inner, base + 3.83, "The tile")
    square(ax, inner, top - tile, tile, "tile\n224 by 224\npixels", S.INK, 2.0)
    refs_x = inner + tile + 0.5
    S.heading(ax, refs_x, base + 3.83, "Six reference tiles", "the nearest CRC-VAL-HE-7K tiles by CONCH cosine")
    for i in range(6):  # N_REFS of pipeline/common.py
        square(ax, refs_x + i * (ref + gap), top - ref, ref, f"ref {i + 1}", S.MODEL, 1.4)
    ax.text(refs_x, top - ref - 0.25, 'Before each, a line with its expert label: {"ref": 1, "label": "c", '
            '"cosine": s}', va="center")

    score_top, score_bottom = base + 2.0, base + 0.57
    S.box(ax, inner, score_bottom, right - 0.3 - inner, score_top - score_bottom, S.MODEL_BG, S.MODEL)
    S.heading(ax, inner + 0.16, score_top - 0.28, "Score block",
              "one line each for CONCH, MUSK, and the trained classifier")
    for i, name in enumerate(SCORE_LINES):
        line = f"{name}: " + ", ".join(f"{c} p" for c in CLASSES) + " (top: c)"
        ax.text(inner + 0.16, score_top - 0.61 - 0.29 * i, line, va="center")

    S.heading(ax, inner, base + 0.28, "Question", "which one of the nine classes covers most of the image, and the "
              "form of the reply")

    # The reader and its reply: one class and a reason.
    high = low + reply_h
    S.arrow(ax, (left + 1.15, base), (left + 1.15, high), colour=S.READER)
    S.box(ax, left, low, 2.3, reply_h, S.READER_BG, S.READER, "Reader", "Claude Sonnet 5.5\neffort medium")
    rx = left + 2.8
    S.arrow(ax, (left + 2.3, low + reply_h / 2), (rx, low + reply_h / 2), colour=S.READER)
    S.box(ax, rx, low, right - rx, reply_h, S.READER_BG, S.READER)
    S.heading(ax, rx + 0.16, high - 0.28, "Reply", "ends with one JSON object")
    ax.text(rx + 0.16, high - 0.62, '{"class": "c", "reason": "..."}', va="center")
    ax.text(rx + 0.16, high - 0.94, "c is one of the nine codes.", va="center")
    ax.text(rx + 0.16, high - 1.26, "The prompt asks for a reason of at most 40 words.", va="center")
    ax.text(rx + 0.16, high - 1.62, "The class TUM flags the tile.", va="center", color=S.FLAG, weight="bold")
    S.save(fig, HERE / "one_read.png")


if __name__ == "__main__":
    build()
