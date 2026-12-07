"""Figure 4: caught rate against false-alarm rate, for the pipeline and for each zero-shot model alone.

    python figures/make_tradeoff.py

Every number in the figure comes from the output of results/analyse.py. This script holds no count and no rate.
It writes tradeoff.png beside itself.

Each point is one method on the same tiles. Up means more tumor tiles caught, and left means fewer false alarms. The
left panel shows all NCT-100K test tiles on an enlarged part of the range, and its heading says which part. The
right panel shows the hard tiles, on which exactly one of the two models calls a tile tumor, on the whole range
with the line of chance. The grey squares are CONCH and MUSK alone, which read nothing and use no trained classifier.
The orange points are the pipeline and its variants.
"""
from pathlib import Path

from matplotlib.ticker import FuncFormatter

import style as S

HERE = Path(__file__).resolve().parent

# Each point: label, key path in the output, kind, and where its label sits, in the data units of its panel, with
# the alignment of the label. A thin line leads from a label that sits away from its point.
ALL = [
    ("CONCH alone", ("nct_single_model", "conch"), "model", (0.0035, 0.759, "left")),
    ("MUSK alone", ("nct_single_model", "musk"), "model", (0.0195, 0.945, "right")),
    ("repeat read", ("nct_repeat",), "reader", (0.0098, 0.990, "right")),
    ("first read", ("nct_first",), "reader", (0.0128, 0.972, "left")),
    ("without the safety net", ("nct_first", "without_net"), "reader", (0.0003, 0.950, "left")),
    ("without the trained classifier", ("nct_no_classifier",), "reader", (0.0060, 0.900, "left")),
]
HARD = [
    ("CONCH alone", ("nct_single_model", "conch", "hard"), "model", (0.02, 0.45, "left")),
    ("MUSK alone", ("nct_single_model", "musk", "hard"), "model", (0.99, 0.64, "right")),
    ("reader, repeat read", ("nct_repeat", "hard"), "reader", (0.30, 0.99, "left")),
    ("reader, first read", ("nct_first", "by_route", "hard"), "reader", (0.30, 0.935, "left")),
    ("reader without the score block", ("nct_no_classifier", "hard"), "reader", (0.03, 0.80, "left")),
]
PANELS = [  # heading, note, points, x range, y range, tick step x, tick step y, chance line
    ("All {n:,} test tiles", "enlarged range", ALL,
     (0, 0.02), (0.70, 1.0), 0.005, 0.05, False),
    ("The {hard:,} hard tiles", "whole range, with the line of chance", HARD, (0, 1), (0, 1), 0.25, 0.25, True),
]


def rates(out, path):
    """Caught rate and false-alarm rate of the object at path. The pair without_net is two keys of nct_first."""
    if path[-1] == "without_net":
        r = out[path[0]]
        return r["false_alarms_without_net"] / r["non_tumour"], r["caught_without_net"] / r["tumour"]
    r = out
    for k in path:
        r = r[k]
    return r["false_alarms"] / r["non_tumour"], r["caught"] / r["tumour"]


def percent(v, _=None):
    return f"{100 * v:g} %"


def build():
    out = S.numbers()
    height = 7.6
    fig, back = S.canvas(height)
    S.header(back, "Tumor tiles caught against false alarms on NCT-100K",
             "Each point is one method on the same tiles. Up: more tumor tiles caught. Left: fewer false alarms.",
             "Grey squares: CONCH or MUSK alone, nothing read. Orange points: the PATH-finder pipeline and its variants.")
    bottom, top, gap, left = 0.95, height - 2.35, 1.25, 1.25
    width = (S.WIDTH - left - gap - S.MARGIN) / 2
    for k, (head, note, points, xr, yr, sx, sy, chance) in enumerate(PANELS):
        x0 = left + k * (width + gap)
        back.text(x0 - 0.9, top + 0.62, head.format(**out["nct_routing"]), fontsize=S.LABEL, weight="bold", va="center")
        back.text(x0 - 0.9, top + 0.3, note, color=S.MUTED, va="center")
        ax = S.plot_axes(fig, x0, bottom, width, top - bottom)
        ax.set(xlim=xr, ylim=yr)
        ax.set_xticks([xr[0] + i * sx for i in range(round((xr[1] - xr[0]) / sx) + 1)])
        ax.set_yticks([yr[0] + i * sy for i in range(round((yr[1] - yr[0]) / sy) + 1)])
        ax.xaxis.set_major_formatter(FuncFormatter(percent))
        ax.yaxis.set_major_formatter(FuncFormatter(percent))
        ax.set_xlabel("false alarms")
        ax.set_ylabel("tumor tiles caught")
        ax.grid(color=S.GRID, lw=0.8)
        ax.set_axisbelow(True)
        if chance:
            ax.plot(xr, yr, "--", color=S.MUTED, lw=1.2)
        for label, path, kind, (tx, ty, align) in points:
            x, y = rates(out, path)
            assert xr[0] <= x <= xr[1] and yr[0] <= y <= yr[1], f"{label} lies outside the axes of {head}"
            if kind == "model":
                ax.plot(x, y, "s", ms=11, color=S.MODEL, zorder=5, clip_on=False)
            else:
                ax.plot(x, y, "o", ms=11, color=S.READER, zorder=5, clip_on=False)
            ax.annotate(label, (x, y), xytext=(tx, ty), textcoords="data", va="center", ha=align, fontsize=S.TEXT,
                        arrowprops=dict(arrowstyle="-", color=S.MUTED, lw=0.8, shrinkA=4, shrinkB=7))
    S.save(fig, HERE / "tradeoff.png")


if __name__ == "__main__":
    build()
