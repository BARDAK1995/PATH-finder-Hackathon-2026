"""Figure 5: the tumor tiles caught and the false alarms of the PATH-finder pipeline on NCT-100K and LC25000.

    python figures/make_results.py

Every number in the figure comes from the output of results/analyse.py. This script holds no count and no rate.
It writes results.png beside itself.

Each row is the full pipeline on all tiles or images of one test set. Each set holds tumor and other items, so each
row has a caught rate and a false-alarm rate. The NCT-100K rows are the test tiles of that dataset, not the whole
dataset, and their labels say so. The two panels share the rows.
Each panel shows a part of the range from 0 to 100 %, and its heading says which part. Where the output holds an
interval for a rate, the panel draws it as a bar through the marker. A bar of zero width cannot be seen, so the
count text states its ends instead. The words "2.5 to 97.5 percentile" state INTERVAL of results/analyse.py, which
the output does not hold.
"""
from pathlib import Path

from matplotlib.ticker import FuncFormatter, MultipleLocator

import style as S

HERE = Path(__file__).resolve().parent
ROWS = [("nct_first", "NCT-100K test tiles, first read"), ("nct_repeat", "NCT-100K test tiles, repeat read"),
        ("lc25000", "LC25000 colon")]
PANELS = [  # heading, count, total, key of the interval, axis from, to and step as rates, side of the count text
    ("Tumor tiles caught", "caught", "tumour", "bootstrap", (0.80, 1.00, 0.05), -1),  # left of the points
    ("False alarms", "false_alarms", "non_tumour", "bootstrap_false_alarms", (0.0, 0.02, 0.005), 1),  # right
]
ROW_H, GAP = 0.8, 0.8  # inches: height of a row, gap between the panels


def percent(rate):
    return f"{100 * rate:g} %"


def build():
    out = S.numbers()
    height = 5.55
    fig, back = S.canvas(height)
    S.header(back, "PATH-finder results on NCT-100K and LC25000",
             "Each row is the full pipeline on all tiles or images of one test set.",
             f"LC25000 bar: 2.5 to 97.5 percentile, from resampling the {out['lc25000']['originals']:,} groups "
             "found by image registration.")

    # Row labels on the left, shared by the two panels. The panels fill the width that remains.
    bottom = 0.6
    centre = [bottom + (len(ROWS) - i - 0.5) * ROW_H for i in range(len(ROWS))]
    left = max(S.end_of(back, back.text(S.MARGIN, y, name, fontsize=S.LABEL, va="center"))
               for y, (_, name) in zip(centre, ROWS)) + 0.35
    width = (S.WIDTH - S.MARGIN - left - GAP) / len(PANELS)

    top = bottom + len(ROWS) * ROW_H
    for k, (head, part, whole, key, (low, high, step), side) in enumerate(PANELS):
        x0 = left + k * (width + GAP)
        back.text(x0, top + 0.7, head, fontsize=S.LABEL, weight="bold", va="center")
        back.text(x0, top + 0.36, f"axis from {100 * low:g} to {percent(high)}", color=S.MUTED, va="center")
        ax = S.plot_axes(fig, x0, bottom, width, top - bottom)
        ax.set(xlim=(low, high), ylim=(0, len(ROWS)), yticks=[])
        ax.spines["left"].set_visible(False)
        ax.xaxis.set_major_locator(MultipleLocator(step))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: percent(v)))
        ax.grid(axis="x", color=S.GRID, lw=0.8)
        ax.set_axisbelow(True)
        for i, (name, _) in enumerate(ROWS):
            r, y = out[name], len(ROWS) - i - 0.5
            rate, text = r[part] / r[whole], f"{r[part]:,} of {r[whole]:,}"
            span = (r[key]["low"], r[key]["high"]) if key in r else ()
            drawn = (rate,) + span
            assert low <= min(drawn) and max(drawn) <= high, f"{name} {part} lies outside the axis of {head}"
            if span and span[0] == span[1]:
                text += f", interval {100 * span[0]:g} to {percent(span[1])}"
            elif span:
                ax.plot(span, (y, y), color=S.INK, lw=2.0, solid_capstyle="butt", clip_on=False)
                ax.plot(span, (y, y), "|", ms=14, mew=2.0, color=S.INK, clip_on=False)
            ax.plot(rate, y, "o", ms=11, color=S.INK, zorder=5, clip_on=False)
            ax.annotate(text, (min(drawn) if side < 0 else max(drawn), y), xytext=(14 * side, 0),
                        textcoords="offset points", ha="right" if side < 0 else "left", va="center")
    S.save(fig, HERE / "results.png")


if __name__ == "__main__":
    build()
