"""Figure 1: the PATH-finder pipeline, with the routing counts of the NCT-100K test tiles.

    python figures/make_pipeline.py

Every number in the figure comes from the output of results/analyse.py, key nct_routing. This script holds no
count. It writes pipeline.png beside itself.
"""
from pathlib import Path

import style as S

HERE = Path(__file__).resolve().parent


def build():
    r = S.numbers()["nct_routing"]
    # The safety net is the top share of the tiles that neither model calls tumor, ranked by the tumor score.
    share = r["safety_net"] / (r["safety_net"] + r["agreed_nonflag"])
    routes = [  # route in the routing record, route name, its rule, row height, edge color, fill color
        ("agreed_flag", "Both say tumor", "flagged, no read", 0.8, S.FLAG, S.FLAG_BG),
        ("hard", "Hard", "only one says tumor,\nto the reader", 1.06, S.READER, S.READER_BG),
        ("safety_net", "Safety net", f"neither says tumor, top {100 * share:.0f} %\nby tumor score, to the reader",
         1.06, S.READER, S.READER_BG),
        ("agreed_nonflag", "Low priority", "neither says tumor, the rest,\nno read", 1.06, S.MODEL, S.LOW_BG),
    ]

    # The rows of the router are stacked up from the bottom. The router and the header sit above them.
    gap, bottom = 0.1, 1.35
    rows_top = bottom + sum(h for *_, h, _, _ in routes) + gap * (len(routes) - 1)
    router_top = rows_top + 1.2
    fig, ax = S.canvas(router_top + 1.2)
    S.header(ax, "PATH-finder pipeline", f"Routing of the {r['n']:,} NCT-100K test tiles. "
             f"The reader reads {r['read']:,} of them ({100 * r['read'] / r['n']:.1f} %).")

    # Router: one box that holds the four routes, each headed by its name, with its rule under it.
    rx, rw, inset = 2.86, 3.66, 0.11
    S.box(ax, rx, bottom - 0.2, rw, router_top - bottom + 0.2, "white", S.MUTED, "Router",
          "a fixed rule on the two calls\nand the tumor score")
    row_x, row_w, y = rx + inset, rw - 2 * inset, rows_top
    centre = {}
    for route, head, body, row_h, edge, fill in routes:
        y -= row_h
        S.box(ax, row_x, y, row_w, row_h, fill, edge, head, body)
        ax.text(row_x + row_w - 0.16, y + row_h - 0.16, f"{r[route]:,}", ha="right", va="top",
                fontsize=S.LABEL, weight="bold")
        centre[route] = y + row_h / 2
        y -= gap

    # Left column, stacked up from the trained classifier. Its tumor score sets the safety net. The two models above
    # it classify every tile.
    ax0, aw, model_h = S.MARGIN, 2.3, 0.9
    cy, ch = centre["safety_net"] - 0.6, 1.15
    S.box(ax, ax0, cy, aw, ch, S.MODEL_BG, S.MODEL, "Trained classifier", "gives each tile\na tumor score")
    S.arrow(ax, (ax0 + aw, centre["safety_net"]), (row_x, centre["safety_net"]))
    top = cy + ch
    for name in ("MUSK", "CONCH"):
        top += 0.4 + model_h
        S.box(ax, ax0, top - model_h, aw, model_h, S.MODEL_BG, S.MODEL, name, "classifies every tile")
        S.arrow(ax, (ax0 + aw, top - model_h / 2), (rx, top - model_h / 2))

    # Reader: it gets the hard tiles and the safety net, and its class decides the flag. Its one output leaves the
    # middle of the box and forks to the two outcomes, so neither outcome belongs to one route.
    qx, qw, qh = 6.79, 2.1, 1.95
    qy = (centre["hard"] + centre["safety_net"] - qh) / 2
    S.box(ax, qx, qy, qw, qh, S.READER_BG, S.READER, "Reader",
          f"Claude Sonnet 5.5\nreads {r['read']:,} of {r['n']:,}\ntiles, one read\nper tile")
    for route in ("hard", "safety_net"):
        S.arrow(ax, (row_x + row_w, centre[route]), (qx, centre[route]), colour=S.READER)
    mid, fork, spread = qy + qh / 2, qx + qw + 0.1, 0.78
    ox, ow, oh = 9.82, 1.0, 0.8
    ax.plot([qx + qw, fork], [mid, mid], color=S.READER, lw=1.8, solid_capstyle="butt")
    ax.plot([fork, fork], [mid - spread, mid + spread], color=S.READER, lw=1.8, solid_capstyle="projecting")
    for y, label, name, colour, fill in ((mid + spread, "TUM", "flagged", S.FLAG, S.FLAG_BG),
                                         (mid - spread, "other", "not\nflagged", S.MODEL, S.LOW_BG)):
        S.arrow(ax, (fork, y), (ox, y), colour=colour)
        ax.text((fork + ox) / 2, y + 0.08, label, ha="center", va="bottom", weight="bold", color=colour)
        S.box(ax, ox, y - oh / 2, ow, oh, fill, colour)
        ax.text(ox + ow / 2, y, name, ha="center", va="center", weight="bold", linespacing=1.15)

    # The classifier's second job: its scores are one line of the score block in the reader's evidence.
    S.arrow(ax, (ax0 + aw / 2, cy), (ax0 + aw / 2, 0.75), (qx + qw / 2, 0.75), (qx + qw / 2, qy))
    ax.text((ax0 + aw / 2 + qx + qw / 2) / 2, 0.83, "one line of the score block that the reader sees",
            ha="center", va="bottom", color=S.MUTED)
    ax.text(S.MARGIN, 0.3, "A tile is flagged if both models say tumor, or if the reader's class is TUM.",
            color=S.MUTED, va="center")
    S.save(fig, HERE / "pipeline.png")


if __name__ == "__main__":
    build()
