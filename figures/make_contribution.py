"""Figure 3: what each route of the PATH-finder pipeline adds on NCT-100K, first read.

    python figures/make_contribution.py

Every number in the figure comes from the output of results/analyse.py, keys nct_routing and nct_first, whose
object by_route splits the first read by route. This script holds no count. It writes contribution.png beside
itself.

The upper bar is the tumor tiles, split by the route on which they are flagged, with the tiles that are not flagged
at the end. The false alarms are split the same way. They are drawn twice. The first bar has the scale of the tumor
bar, so its length compares with it. The second bar is the same one enlarged, so its segments can carry their counts.
"""
import math
from pathlib import Path

from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter, MultipleLocator

import style as S

HERE = Path(__file__).resolve().parent
LEFT, SPAN, BAR = 0.6, 9.9, 0.5  # inches: left end and length of each axis, bar height
ROUTES = [  # route in the routing record, legend text, fill color, color of the count
    ("agreed_flag", "both say tumor", S.FLAG, "white"),
    ("hard", "hard", S.READER, "white"),
    ("safety_net", "safety net", S.READER_LIGHT, S.INK),
]


def bar(fig, y, segments, scale, step, counts=True):
    """A stacked bar on an axes of its own, with its lower edge at height y. segments are (count, fill, color of the
    count). A count that does not fit in its segment goes above the segment's end."""
    ax = S.plot_axes(fig, LEFT, y, SPAN, BAR)
    ax.set(xlim=(0, scale), ylim=(0, 1), yticks=[], facecolor="none")  # clear, so text behind it shows
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_locator(MultipleLocator(step))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    inch = SPAN / scale  # inches per tile
    start = 0
    for count, fill, ink in segments:
        ax.barh(0, count, left=start, height=1, align="edge", color=fill, ec="white", lw=1.2)
        if counts:
            label = ax.text(start + count / 2, 0.5, f"{count:,}", ha="center", va="center", weight="bold",
                            color=ink)
            if label.get_window_extent(fig.canvas.get_renderer()).width / fig.dpi + 0.12 > count * inch:
                label.set(x=start + count, y=1 + 0.17 / BAR, ha="right", color=S.INK, clip_on=False)
        start += count
    return inch


def brackets(back, y, inch, items):
    """Brackets over the bar whose lower edge is at height y. items are (count, text), drawn from count 0, the
    lowest first."""
    for level, (count, text) in enumerate(items):
        h = y + BAR + 0.32 + 0.5 * level
        x1 = LEFT + count * inch
        back.plot([LEFT, LEFT, x1, x1], [h - 0.1, h, h, h - 0.1], color=S.INK, lw=1.2)
        back.text(LEFT, h + 0.17, text, va="center")


def build():
    out = S.numbers()
    first, n = out["nct_first"], out["nct_routing"]
    route = first["by_route"]
    tumour, other = first["tumour"], first["non_tumour"]
    both = route["agreed_flag"]

    height = 8.3
    fig, back = S.canvas(height)
    S.header(back, "PATH-finder routes: what each adds on NCT-100K",
             f"First read of the {n['n']:,} NCT-100K test tiles. Each segment is a number of tiles.",
             f"The reader reads {n['read']:,} of them, the {n['hard']:,} hard tiles and the "
             f"{n['safety_net']:,} safety-net tiles.")

    # Legend: one swatch per route on which a tile is flagged, and grey for the tiles that are not flagged.
    x, y = S.MARGIN, height - 1.72
    t = back.text(x, y, "Flagged on the route", color=S.MUTED, va="center")
    x = S.end_of(back, t) + 0.3
    for text, fill in [(text, fill) for _, text, fill, _ in ROUTES] + [("not flagged", S.NOT_FLAGGED)]:
        x += 0.35 if fill == S.NOT_FLAGGED else 0  # the grey swatch is not a route, so it stands apart
        back.add_patch(Rectangle((x, y - 0.12), 0.3, 0.24, fc=fill, ec="none"))
        t = back.text(x + 0.4, y, text, va="center")
        x = S.end_of(back, t) + 0.45

    # Tumor tiles, with the two brackets that show what the "both say tumor" route alone catches and what the reads
    # add.
    top = height - 2.3
    S.heading(back, S.MARGIN, top, "Tumor tiles caught", f"of the {tumour:,} tumor tiles")
    caught = [route[c]["caught"] for c, *_ in ROUTES]
    y = top - 1.85
    inch = bar(fig, y, [(k, fill, ink) for k, (_, _, fill, ink) in zip(caught, ROUTES)]
               + [(tumour - sum(caught), S.NOT_FLAGGED, S.INK)], tumour, 200)
    brackets(back, y, inch, [
        (both["caught"], f'{both["caught"]:,} caught by the "both say tumor" route alone '
                         f'({100 * both["caught"] / tumour:.1f} %)'),
        (sum(caught), f"{sum(caught):,} caught with the reader's {n['read']:,} reads "
                      f"({100 * sum(caught) / tumour:.1f} %)")])

    # False alarms at the scale of the tumor bar, then the same bar enlarged.
    alarms = [route[c]["false_alarms"] for c, *_ in ROUTES]
    segments = [(k, fill, ink) for k, (_, _, fill, ink) in zip(alarms, ROUTES)]
    top = height - 5.05
    S.heading(back, S.MARGIN, top, "False alarms", f"of the {other:,} other tiles, at the scale of the tumor bar")
    y = top - 0.85
    inch = bar(fig, y, segments, tumour, 200, counts=False)
    back.text(LEFT + sum(alarms) * inch + 0.15, y + 0.08,  # two lines, set clear of the axis under the bar
              f"{sum(alarms):,} false alarms with the reader's {n['read']:,} reads "
              f"({100 * sum(alarms) / other:.1f} %),\n"
              f'{both["false_alarms"]:,} by the "both say tumor" route alone '
              f'({100 * both["false_alarms"] / other:.1f} %)', va="bottom", linespacing=1.3)

    step = 20
    scale = math.ceil(sum(alarms) / step) * step
    top = height - 6.75
    S.heading(back, S.MARGIN, top, "False alarms, enlarged", f"the same bar on an axis from 0 to {scale:,} tiles")
    bar(fig, top - 0.85, segments, scale, step)
    S.save(fig, HERE / "contribution.png")


if __name__ == "__main__":
    build()
