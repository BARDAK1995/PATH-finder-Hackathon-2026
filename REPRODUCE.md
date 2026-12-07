# How to recompute and rerun

There are three levels. Level 1 recomputes every number of the results tables in the README from the records. Level 2 redraws the five figures. Level 3 repeats the reads with your own API key and your own copies of the tiles.

Levels 1 and 2 need no key, no network, no GPU, and no image. [`requirements.txt`](requirements.txt) lists the packages. Run every command from the top folder of the repository.

## Level 1: recompute the results

    python results/analyse.py

The script needs Python and numpy. It takes no argument and reads only the files in `results/records/`. It prints one JSON object:

    {"nct_routing": {"n": 7142, "agreed_flag": 762, "hard": 312, "safety_net": 607, "agreed_nonflag": 5461, "read": 919},
     "nct_first": {"caught": 999, "tumour": 1021, "false_alarms": 72, "non_tumour": 6121, "caught_without_net": 953, "false_alarms_without_net": 28, "by_route": {"agreed_flag": {"caught": 754, "tumour": 754, "false_alarms": 8, "non_tumour": 8}, "hard": {"caught": 199, "tumour": 210, "false_alarms": 20, "non_tumour": 102}, "safety_net": {"caught": 46, "tumour": 56, "false_alarms": 44, "non_tumour": 551}, "agreed_nonflag": {"caught": 0, "tumour": 1, "false_alarms": 0, "non_tumour": 5460}}},
     "nct_repeat": {"caught": 1002, "tumour": 1021, "false_alarms": 66, "non_tumour": 6121, "agree": 890, "read": 919, "hard": {"caught": 202, "tumour": 210, "false_alarms": 18, "non_tumour": 102}},
     "nct_no_classifier": {"caught": 949, "tumour": 1021, "false_alarms": 33, "non_tumour": 6121, "read": 312, "hard": {"caught": 195, "tumour": 210, "false_alarms": 25, "non_tumour": 102}},
     "nct_single_model": {"conch": {"caught": 775, "tumour": 1021, "false_alarms": 14, "non_tumour": 6121, "hard": {"caught": 21, "tumour": 210, "false_alarms": 6, "non_tumour": 102}}, "musk": {"caught": 943, "tumour": 1021, "false_alarms": 104, "non_tumour": 6121, "hard": {"caught": 189, "tumour": 210, "false_alarms": 96, "non_tumour": 102}}},
     "raw_colour": {"caught": 189, "tumour": 209, "false_alarms": 16, "non_tumour": 101, "first_read_same_tiles": {"caught": 198, "tumour": 209, "false_alarms": 20, "non_tumour": 101}},
     "lc25000": {"caught": 4751, "tumour": 5000, "false_alarms": 0, "non_tumour": 5000, "caught_without_net": 4704, "originals": 504, "bootstrap": {"point": 0.9502, "low": 0.9219, "high": 0.9742}, "bootstrap_false_alarms": {"point": 0.0, "low": 0.0, "high": 0.0}},
     "cost_usd": {"first_read": 2.4712, "repeat_read": 2.5033, "no_classifier": 0.6874, "raw_colour": 0.8552, "lc25000": 2.6707}}

These are the values of the results in [README.md](README.md). The README also gives an MHIST result, which the script cannot recompute because this repository holds no MHIST record. [INDEX.md](INDEX.md) maps each key to its record files.

How the script counts:

- A tile is flagged as tumor if its route is `agreed_flag`, or if its route is `hard` or `safety_net` and the class of its read is `TUM`. A tile on the route `agreed_nonflag` is never flagged.
- `caught` counts flagged tiles whose true class is tumor. `false_alarms` counts flagged tiles of any other class.
- `nct_repeat.agree` counts tiles for which the first read and the repeat read return the same class.
- `caught_without_net` counts `agreed_flag` tiles and the `hard` tiles that the reader calls tumor. It leaves out the safety net. `false_alarms_without_net` counts the false alarms of the same flags.
- `nct_first.by_route` splits the first read by route. Each of its objects counts the tiles of one route alone, so the denominators of `by_route.hard` are the 312 `hard` tiles. `raw_colour` has hard-tile denominators too. Its object `first_read_same_tiles` is the first read of the same 310 tiles, with stain normalization. `raw_colour/twin_map.csv` leads from each raw-color item to its NCT-100K tile.
- `nct_no_classifier` is the pipeline without the trained classifier. A tile is flagged if its route is `agreed_flag`, or if its route is `hard` and read 1 of it in `no_score_block/reads.jsonl` returns `TUM`. The request of those reads holds no score block, and the routes `agreed_flag` and `hard` do not use the trained classifier. This pipeline has no safety net, because the trained classifier ranks the safety net. Round R3 read each routed tile three times, and it fixed read 1 as its single read before the run. `read` counts the 312 hard tiles that this pipeline reads, and `hard` counts the hard tiles alone.
- `nct_single_model` is each zero-shot model alone on the same tiles. A tile is flagged when the model calls it tumor, that is, when its column `conch_flag` or `musk_flag` in the routing table is 1. Its objects `hard`, and the object `hard` of `nct_repeat`, count the 312 hard tiles alone.
- `cost_usd` sums the cost of each read as the records hold it. The first-read records hold the NCT-100K reads only, so the first-read cost is the sum over those reads. `no_classifier` sums read 1 of the 312 hard tiles only, because `nct_no_classifier` uses no other read.

The LC25000 interval resamples groups of images, because each LC25000 image is derived from one of a few hundred originals. `results/records/lc25000/originals.csv` gives the groups, which were found by image registration, and each group holds the augmented versions that registration links to one original image. The script draws 2,000 resamples with `numpy.random.default_rng(0)`. In each resample it draws the tumor groups with replacement, then the benign groups, and every image of a drawn group enters. The flag rate of the tumor draw is the caught rate, and the flag rate of the benign draw is the false-alarm rate. Each interval runs from the 2.5 to the 97.5 percentile of its rate. `requirements.txt` pins the numpy version with which the values above were reproduced.

The ends of the interval carry a Monte Carlo error. If `SEED` in `results/analyse.py` is set to each of 1 to 100 in turn, the lower end of the caught-rate interval has a standard deviation of 0.0009 over these seeds, and the upper end has one of 0.0007. The fourth decimal is therefore not stable.

The groups in `originals.csv` were found by image registration of the LC25000 colon images. There are 250 cancer groups and 254 benign groups. The dataset paper states that each colon class was built from 250 originals by augmentation. The four extra benign groups are three single images that the registration could not link and one further split.

The raw-color tiles are the versions without stain normalization of 310 of the 312 hard NCT-100K tiles. The raw-color release names its files differently, so each raw-color version was found by image content. Two hard tiles, one tumor tile and one muscle tile, did not pass the matching rule and are left out. [`results/records/raw_colour/twin_map.csv`](results/records/raw_colour/twin_map.csv) lists the best match for each of the 312 tiles.

You can check the truth table of NCT-100K against the public dataset. In `results/records/first_read/truth_nct.csv` the column `tile` is the base file name of the tile in the public dataset, and `true_class` equals both the class folder of the tile and the prefix of its file name.

## Level 2: redraw the figures

    python figures/make_pipeline.py
    python figures/make_one_read.py
    python figures/make_contribution.py
    python figures/make_tradeoff.py
    python figures/make_results.py

The scripts need numpy and matplotlib. Each one writes the PNG of its name in `figures/`. Four of them take every number they draw from `results/analyse.py`. `make_one_read.py` draws no count, and it takes its labels, such as the nine class codes and the three score lines, from the files in `pipeline/`. The scripts hold no data values.

## Level 3: repeat the reads

Level 3 sends tiles to Claude Sonnet 5.5 through the Anthropic Message Batches API. It costs money. The `cost_usd` values above show what the reads in this repository cost.

The reader imports the packages `anthropic` and `httpx2`. Every step of level 3 needs them, the dry run included. `httpx2` is a dependency of `anthropic` and is installed with it. The reader also imports `anthropic._decoders.jsonl`, an internal module of the SDK, and `anthropic.types.messages` ([`pipeline/reader/reader_api.py`](pipeline/reader/reader_api.py) lines 202 to 207). An internal module can change between SDK versions. The journals of the runs, which are not in this repository, record `anthropic` 2.3.0 for the reads. If a later version fails at import, use that one.

You need four things that this repository does not hold.

1. An Anthropic API key. The reader takes it only from the file `.pathfinder/anthropic_api_key` in your home folder, written as plain bytes with no newline. It never reads the environment variable `ANTHROPIC_API_KEY`. The script that the reader's README names for storing the key is not in this repository.
2. The tile images, as PNG files. NCT-CRC-HE-100K, CRC-VAL-HE-7K, and LC25000 are public.
3. An evidence file for each tile. It holds the introduction text, then six reference lines, each followed by its reference tile, and then the score block. `a3_evidence()` in `pipeline/common.py` builds this list of 14 blocks. `retrieve()` picks the six references, and `score_block()` writes the three score lines.
4. The inputs of those functions. These are the CONCH and MUSK embeddings of each tile, the CONCH embeddings of the CRC-VAL-HE-7K reference tiles, and the class scores of CONCH, MUSK, and the trained classifier. The trained classifier is a standard scaler and a nine-class logistic regression on the joined CONCH and MUSK embeddings of a tile, fitted on the 7,180 expert-labeled tiles of CRC-VAL-HE-7K. Its regularization strength was chosen by five-fold cross-validation on the same tiles. You must compute these inputs yourself. The section "What is not shipped, and why" below says why.

The items file has one JSON object per line, for example:

    {"item_id": "nine-nct-00042", "setup": "R4_scores_nine", "field_png": "png/nct/00042.png", "context_png": null, "evidence": "evidence/nct/00042.json"}

Paths in the items file and in the evidence files are read against the folder of the items file.

Start with a dry run. It needs no key and makes no network call. It builds every request and writes the request template and a batch plan into the run folder:

    python pipeline/reader/reader_api.py run --items ITEMS.jsonl --run-dir DIR --cap-usd 4 --dry-run

The template that the dry run writes, `DIR/templates/R4_scores_nine.json`, should equal `pipeline/templates/R4_scores_nine.json`. Then run the free check of the key, the model, and the token counts, and run the step:

    python pipeline/reader/check_api.py --items ITEMS.jsonl
    python pipeline/reader/reader_api.py run --items ITEMS.jsonl --run-dir DIR --cap-usd 4

`--cap-usd` is the spending cap of the step. The reader creates a batch only if the spend so far, plus the worst case of every request in flight, stays within the cap. The reads arrive in `DIR/reads.jsonl`. The reads files in `results/records/` have this format, without the two keys that hold image paths.

Level 3 covers the final setup `R4_scores_nine` only. The reads of `results/records/no_score_block/reads.jsonl` used the earlier setup `R3_nine_ref`, whose request is that of the final setup without the score block. Its evidence file holds the first 13 blocks of the list that `a3_evidence()` in `pipeline/common.py` builds, and the 14th block is the score block, as the docstring of `common.py` states. The request template of the final setup, `pipeline/templates/R4_scores_nine.json`, also describes a request of the earlier setup, because the template leaves the evidence out and the two setups differ only in their evidence. The reader loads its prompt from `pipeline/t4/T4_READ_PROMPT.md`. [`pipeline/reader/README.md`](pipeline/reader/README.md) describes the reader in full. It is the working document with its example changed to an NCT-100K item, so it also names other setups and files that are not in this repository.

The reader's tests are not in this repository. They read files of the private archive that are not shipped, so they cannot pass here.

A repeat of the reads will not give exactly the counts of the records. The first read and the repeat read of the same 919 tiles agree on the class of 890.

## What is not shipped, and why

| Not shipped | Reason |
|---|---|
| CONCH and MUSK weights | Both are gated and under CC BY-NC-ND 4.0. That license forbids sharing the weights. |
| Tile images | Apart from a few example tiles on the slides of the finals deck in `presentation/`, this repository holds no image of any test set. The datasets are available from their own sources, which [NOTICE.md](NOTICE.md) lists. |
| Embeddings of the tiles | They are large arrays of CONCH and MUSK outputs. No published number needs them, because the routing tables hold the calls of the two models. |
| The fit of the trained classifier | It exists as a pickle file, fitted on the CONCH and MUSK embeddings of CRC-VAL-HE-7K. A public repository should not ask readers to load a pickle. |
| The scripts for embedding, zero-shot scoring, and routing | They read the weights, the embeddings, and the pickle above, so they cannot run in this repository. `route_t4()` in `pipeline/common.py` states the router rule. |
| Logs of the API calls | They hold account identifiers. No published number needs them. |

The records therefore start at the routing tables. A rerun from raw images to the routing tables is not possible from this repository alone.
