"""Recompute every number of the PATH-finder results tables from the records in this folder.

    python results/analyse.py

It needs Python and numpy. It reads no key and uses no network. It prints one JSON object.

The pipeline flags a tile as tumor in two cases. In the first, both zero-shot models call it tumor (route
agreed_flag). In the second, the tile went to the reader (routes hard and safety_net) and the reader's class is
TUM. A tile of the route agreed_nonflag is never flagged. Every count below is a count of rows.

The keys "without_net" count the flags that remain when the safety net is taken away. A tile is then flagged on the
route agreed_flag or by the read of a hard tile. The object by_route of nct_first splits the first read by route.
Each of its objects counts the tiles of one route alone, so the denominators of its object hard are hard tiles, like
those of raw_colour. The object first_read_same_tiles of raw_colour is the first read of the same tiles, with stain
normalization. The LC25000 interval comes from one stratified bootstrap, and it gives the caught rate from the
tumor stratum and the false-alarm rate from the benign stratum.

The object nct_no_classifier is the pipeline without the trained classifier. A tile is flagged on the route
agreed_flag, or if it is a hard tile and read 1 of it in round R3 returns TUM. The request of those reads holds no
score block, and the routes agreed_flag and hard do not use the trained classifier. This pipeline has no safety net,
because the trained classifier ranks the safety net. Round R3 read each routed tile three times, and the round
fixed read 1 as its single read before the run. The key read counts the tiles that this pipeline reads, and the
object hard counts the hard tiles alone.

The object nct_single_model is each zero-shot model alone, CONCH and MUSK, on the same tiles: a tile is flagged when
the model calls it tumor. Its objects hard, and the object hard of nct_repeat, count the hard tiles alone.

Each cost is the sum over the reads that its result uses. For every result but nct_no_classifier, these are all the
reads of its files. The first-read records hold the NCT-CRC-HE-100K reads only.
"""
import csv, json
from collections import Counter
from decimal import Decimal
from pathlib import Path

import numpy as np

RECORDS = Path(__file__).resolve().parent / "records"
# The four routes. The routing records name the route of a tile in their column category.
CATEGORIES = ("agreed_flag", "hard", "safety_net", "agreed_nonflag")
READ = ("hard", "safety_net")              # the routes that go to the reader
WITHOUT_NET = ("hard",)                    # the routes that go to the reader when the safety net is off
RESAMPLES, SEED, INTERVAL = 2000, 0, (2.5, 97.5)


def table(path):
    with open(RECORDS / path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def tile_id(item_id):
    """An item id is "<run tag>-<pipeline>-<set>-<tile>", and the item id of a tile read three times ends in "-r<k>"
    with the read index k. The pipeline, the set and the tile name the tile."""
    return "-".join(item_id.split("-")[1:4])


def reads(*paths, k=None):
    """The rows of reads files, one per tile, keyed by tile id. With k, only read k of each tile is kept."""
    rows = [json.loads(line) for p in paths for line in (RECORDS / p).read_text(encoding="utf-8").splitlines()]
    if k is not None:
        rows = [r for r in rows if r["item_id"].split("-")[4:] == [f"r{k}"]]
    by_tile = {tile_id(r["item_id"]): r for r in rows}
    assert len(by_tile) == len(rows), f"a tile has two reads in {paths}"
    return by_tile


def routing_counts(routing):
    count = Counter(r["category"] for r in routing)
    assert set(count) <= set(CATEGORIES), f"unknown category in {set(count)}"
    return {"n": len(routing), **{c: count[c] for c in CATEGORIES}, "read": sum(count[c] for c in READ)}


def flags(routing, read, categories=READ):
    """The pipeline's tumor flag of each routing row. A tile that should have a read and has none is an error."""
    return np.array([r["category"] == "agreed_flag"
                     or (r["category"] in categories and read[r["item_id"]]["class"] == "TUM") for r in routing])


def confusion(tumour, flag):
    return {"caught": int((tumour & flag).sum()), "tumour": int(tumour.sum()),
            "false_alarms": int((~tumour & flag).sum()), "non_tumour": int((~tumour).sum())}


def interval(point, rates):
    """A rate and its bootstrap percentile interval, each rounded to four decimals."""
    low, high = np.percentile(rates, INTERVAL)
    return {"point": round(float(point), 4), "low": round(float(low), 4), "high": round(float(high), 4)}


def cost(read):
    """The summed cost of the reads in USD. The records hold it as a decimal string, so the sum is exact."""
    return float(round(sum(Decimal(r["cost_usd"]) for r in read.values()), 4))


out = {}

# NCT-CRC-HE-100K, 7,142 test tiles. First read (round R4, 2026-10-31) and repeat read (2026-11-04).
nct = table("first_read/routing_nct.csv")
truth = {r["item_id"]: r["true_class"] for r in table("first_read/truth_nct.csv")}
tumour = np.array([truth[r["item_id"]] == "TUM" for r in nct])
category = np.array([r["category"] for r in nct])
first = reads("first_read/reads_pilot.jsonl", "first_read/reads_main.jsonl")
repeat = reads("repeat_read/reads.jsonl")
flag, without_net = flags(nct, first), flags(nct, first, WITHOUT_NET)
out["nct_routing"] = routing_counts(nct)
out["nct_first"] = {**confusion(tumour, flag), "caught_without_net": int((tumour & without_net).sum()),
                    "false_alarms_without_net": int((~tumour & without_net).sum()),
                    "by_route": {c: confusion(tumour[category == c], flag[category == c]) for c in CATEGORIES}}
out["nct_repeat"] = {**confusion(tumour, flags(nct, repeat)),
                     "agree": sum(first[t]["class"] == r["class"] for t, r in repeat.items()), "read": len(repeat)}

# The pipeline without the trained classifier reads the hard tiles only. It uses read 1 of round R3 (2026-10-31),
# whose request holds no score block.
no_score = reads("no_score_block/reads.jsonl", k=1)
no_classifier = flags(nct, no_score, WITHOUT_NET)
hard = category == "hard"
used = {r["item_id"]: no_score[r["item_id"]] for r in nct if r["category"] == "hard"}
out["nct_no_classifier"] = {**confusion(tumour, no_classifier), "read": len(used),
                            "hard": confusion(tumour[hard], no_classifier[hard])}
out["nct_repeat"]["hard"] = confusion(tumour[hard], flags(nct, repeat)[hard])

# Each zero-shot model alone flags a tile when it calls the tile tumor (columns conch_flag and musk_flag). It reads
# nothing and uses no trained classifier.
single = {m: np.array([r[f"{m}_flag"] == "1" for r in nct]) for m in ("conch", "musk")}
out["nct_single_model"] = {m: {**confusion(tumour, f), "hard": confusion(tumour[hard], f[hard])}
                           for m, f in single.items()}

# NCT tiles in raw colour. All of them are read, so the flag is the reader's class. The file twin_map.csv leads from
# the home_id of each item to the file name of its NCT-100K tile. The first read of those tiles is the comparison.
items = json.loads((RECORDS / "raw_colour/manifest.json").read_text(encoding="utf-8"))["items"]
raw = reads("raw_colour/reads.jsonl")
tile = {r["id"]: r["norm_source"].rsplit("/", 1)[1] for r in table("raw_colour/twin_map.csv")}
item = {r["tile"]: r["item_id"] for r in table("first_read/truth_nct.csv")}
row = {r["item_id"]: i for i, r in enumerate(nct)}
same = np.array([row[item[tile[i["home_id"]]]] for i in items])
out["raw_colour"] = {**confusion(np.array([i["truth"] == "tumour" for i in items]),
                                 np.array([raw[tile_id(i["item_id"])]["class"] == "TUM" for i in items])),
                     "first_read_same_tiles": confusion(tumour[same], flag[same])}

# LC25000 colon, all 10,000 images, with and without the safety net.
lc = table("lc25000/routing.csv")
for r in lc:
    r["item_id"] = f"nine-lc-{int(r['row']):05d}"
lc_reads = reads("lc25000/reads.jsonl")
tumour = np.array([r["truth"] == "tumour" for r in lc])
flag, without_net = flags(lc, lc_reads), flags(lc, lc_reads, WITHOUT_NET)

# LC25000 is a set of augmented copies of a few hundred original images. The interval therefore resamples
# originals, not images. Per resample and per truth stratum (tumor first), the sorted originals are drawn with
# replacement, and every image of a drawn original enters. The flag rate of the tumor draw is the caught rate.
# The flag rate of the benign draw is the false-alarm rate.
original = {r["key"]: r["original"] for r in table("lc25000/originals.csv")}
group = np.array([original[r["key"]] for r in lc])
rng, strata = np.random.default_rng(SEED), []
for stratum in (tumour, ~tumour):
    images = {}
    for i in np.flatnonzero(stratum):
        images.setdefault(group[i], []).append(i)
    strata.append([np.array(images[g]) for g in sorted(images)])
rates = np.array([[flag[np.concatenate([s[j] for j in rng.choice(len(s), len(s))])].mean() for s in strata]
                  for _ in range(RESAMPLES)])
out["lc25000"] = {**confusion(tumour, flag), "caught_without_net": int((tumour & without_net).sum()),
                  "originals": sum(len(s) for s in strata),
                  "bootstrap": interval(flag[tumour].mean(), rates[:, 0]),
                  "bootstrap_false_alarms": interval(flag[~tumour].mean(), rates[:, 1])}

out["cost_usd"] = {"first_read": cost(first), "repeat_read": cost(repeat), "no_classifier": cost(used),
                   "raw_colour": cost(raw), "lc25000": cost(lc_reads)}

print("{" + ",\n ".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in out.items()) + "}")
