# PATH-finder

PATH-finder is a triage pipeline that sorts tiles of colorectal tissue stained with hematoxylin and eosin (H&E), so that a pathologist can look at the likely tumor tiles first.

Two pathology foundation models classify every tile.
The reader, the vision-language model Claude Sonnet 5.5, reads only the tiles that exactly one of them calls tumor, plus a safety net of the tiles that a trained classifier ranks most tumor-like among the rest.
On 7,142 test tiles of the dataset NCT-CRC-HE-100K (NCT-100K below), the reader reads 919 (12.9 %).
The pipeline catches 999 of the 1,021 tumor tiles, with 72 false alarms among the 6,121 other tiles.
These 919 reads cost 2.4712 USD.
These counts are descriptive and not a clean test, because the team made setup choices after a look at the expert labels of these tiles.
No pathologist has used the tool in a study (see [Limits](#limits)).
PATH-finder was an entry in the 2026 Ashby Prize hackathon, and this repository holds its research code and the records behind the results below.
PATH-finder is not a medical device or a diagnostic tool.

## The idea

PATH-finder uses its costly reader only on the tiles where two cheap models disagree, plus a safety net.
CONCH and MUSK, two pathology foundation models, classify every tile without any fitting on labeled data.
The reader is a vision-language model, Claude Sonnet 5.5, and every read costs money.
It reads a tile together with context, namely reference tiles with their expert labels and the class scores of CONCH, MUSK, and a trained classifier.
The safety net consists of the tiles that neither model calls tumor but that the trained classifier ranks as most tumor-like.

## How it works

CONCH and MUSK each give a tile one of nine tissue classes, and this class is the model's call.
The router assigns each tile one of four routes.
It uses the two calls and, for the safety net, the tumor score that a trained classifier gives the tile.

- "Both say tumor": both models call the tile tumor. The reader does not read the tile.
- "Hard": exactly one model calls the tile tumor. The reader reads the tile.
- "Safety net": neither model calls the tile tumor, and the tile is in the 10 % of such tiles with the highest tumor score. The reader reads the tile.
- "Low priority": neither model calls the tile tumor, and the tile is not in the safety net. The reader does not read the tile.

![Diagram of the PATH-finder pipeline. CONCH and MUSK classify every tile, the router assigns each tile one of four routes from the two calls and the tumor score, and the reader reads the hard tiles and the safety-net tiles.](figures/pipeline.png)

*Figure 1. The PATH-finder pipeline, with the number of the 7,142 NCT-100K test tiles on each route.*

The trained classifier is a logistic regression on the CONCH and MUSK image features, fitted on the 7,180 expert-labeled tiles of CRC-VAL-HE-7K.
It gives each tile a class score for each of the nine classes.
Its class score for the tumor class is the tile's tumor score, which the router uses for the safety net.
The trained classifier also fills one line of the score block, which is three lines of class scores in each request to the reader, one line each for CONCH, MUSK, and the trained classifier.

The pipeline flags a tile when both models call it tumor or when the reader returns the tumor class, TUM.
The routes are in `route_t4()` of [`pipeline/common.py`](pipeline/common.py), and the flag rule is in `flags()` of [`results/analyse.py`](results/analyse.py).

A 13-class variant of the pipeline exists, but it is not validated, and no number here uses it.

## What the reader sees

The reader is Claude Sonnet 5.5 at effort medium.
In the pipeline, it reads each hard tile and each safety-net tile once, through the Anthropic Message Batches API, with no system prompt and no tools.
Each request gives the reader three things:

- The tile.
- Six reference tiles, each with its expert label. They are the nearest CRC-VAL-HE-7K tiles by CONCH cosine similarity. A CRC-VAL-HE-7K tile is skipped when it is a near-duplicate of the tile being read, that is, when its CONCH cosine similarity to that tile is above 0.999 or when it has the same pixels.
- The score block.

The reader returns one of the nine classes and a reason.
The prompt asks for a reason of at most 40 words.
The reader code is in [`pipeline/reader/`](pipeline/reader/README.md).

![One request to the reader and its reply. The request shows the tile, six reference tiles with their expert labels and cosine similarities, the score block, and the question. The reply ends with a class and a reason.](figures/one_read.png)

*Figure 2. One request to the reader and its reply. The request holds the tile, six reference tiles with their expert labels and cosine similarities, the score block, and the question, and the reply ends with a class and a reason. "Supervised head" is the name of the trained classifier in the request, and TUM is the code of the tumor class.*

## Results on the NCT-100K test tiles

This section answers how many tumor tiles the pipeline catches on the NCT-100K test tiles, and at what cost in reads and false alarms.

The NCT-100K test tiles are the 7,142 tiles at every 14th position of NCT-CRC-HE-100K in sorted path order, from position 0 to position 99,974.
They were not used to fit the trained classifier, and they were not used as reference tiles.
A tumor tile has the expert label tumor, and the other tiles have a non-tumor expert label.
"Caught" counts the tumor tiles that the pipeline flags.
"False alarms" counts the other tiles that the pipeline flags.

<!-- results -->
The router puts 762 tiles on the "both say tumor" route.
It sends 312 hard tiles and 607 safety-net tiles to the reader, and it leaves 5,461 tiles as low priority.
The reader therefore reads 919 of 7,142 tiles (12.9 %).

A "read" is one request for one tile.
With the final reader setup, each of the 919 tiles was read twice, in two separate runs, and the two reads of a tile are its "first read" and its "repeat read".
The pipeline's result uses one read per tile.
The counts below use the first reads, except where the repeat reads are named.

Without the reader, the "both say tumor" route alone catches 754 of 1,021 tumor tiles (73.8 %).
The reader catches 199 more tumor tiles among the hard tiles and 46 more in the safety net, so the pipeline catches 999 of 1,021 tumor tiles (97.8 %).
Of the 22 tumor tiles that are not flagged, 11 are hard tiles, 10 are safety-net tiles, and 1 is low priority.
A stronger baseline than the "both say tumor" route is the trained classifier alone, and [Limits](#limits) gives what is known about it.

![Stacked bars for the first reads of the NCT-100K test tiles, by route. The upper bar splits the 1,021 tumor tiles into 754 on the both-say-tumor route, 199 caught among the hard tiles, 46 caught in the safety net, and 22 not flagged. The lower part splits the 72 false alarms into 8 on the both-say-tumor route, 20 among the hard tiles, and 44 in the safety net, at the same scale as the upper bar and again enlarged.](figures/contribution.png)

*Figure 3. The 1,021 tumor tiles (upper bar) and the 72 false alarms (lower part) of the NCT-100K test tiles with the first reads, by route. The upper bar also holds the tumor tiles that are not flagged, and the false alarms are drawn at the same scale as the upper bar and again enlarged.*

The 72 false alarms are 1.2 % of the 6,121 other tiles.
The "both say tumor" route gives 8 of them (0.1 % of the other tiles), the hard tiles give 20, and the safety net gives 44.
The safety net therefore adds 46 tumor tiles caught and 44 false alarms.
Table 1 gives the counts by route.

*Table 1. The NCT-100K test tiles by route, with the first reads.*

| Route | Tiles | Tumor tiles | Tumor tiles caught | Other tiles | False alarms |
|---|---|---|---|---|---|
| Both say tumor | 762 | 754 | 754 | 8 | 8 |
| Hard | 312 | 210 | 199 | 102 | 20 |
| Safety net | 607 | 56 | 46 | 551 | 44 |
| Low priority | 5,461 | 1 | 0 | 5,460 | 0 |
| All tiles | 7,142 | 1,021 | 999 | 6,121 | 72 |

When the repeat reads replace the first reads, the pipeline catches 1,002 of 1,021 tumor tiles (98.1 %), with 66 false alarms among the 6,121 other tiles (1.1 %).
The two reads of a tile return the same class for 890 of 919 tiles.
Table 2 sets the first reads, the first reads without the safety net, and the repeat reads side by side.

*Table 2. The NCT-100K test tiles with the first reads and with the repeat reads.*

| Read | Tumor tiles caught | False alarms | Tiles read | Cost of the reads (USD) |
|---|---|---|---|---|
| First read | 999 of 1,021 | 72 of 6,121 | 919 | 2.4712 |
| First read, without the safety net | 953 of 1,021 | 28 of 6,121 | 312 | part of the row above |
| Repeat read | 1,002 of 1,021 | 66 of 6,121 | 919 | 2.5033 |

The row without the safety net counts the same reads, with the reads of the safety-net tiles left out.

Figure 4 sets the pipeline beside each of the two models alone, which flags a tile when it calls the tile tumor.
On the 7,142 test tiles, CONCH alone catches 775 of 1,021 tumor tiles with 14 false alarms, and MUSK alone catches 943 with 104 false alarms.
On the 312 hard tiles, CONCH alone catches 21 of 210 tumor tiles with 6 of 102 false alarms, and MUSK alone catches 189 with 96 false alarms.
The first reads catch 199 of these 210 tumor tiles with 20 false alarms, and the repeat reads catch 202 with 18.

![Two scatter plots of tumor tiles caught against false alarms. On all 7,142 NCT-100K test tiles, CONCH alone sits low and left, MUSK alone high and right, and the pipeline and its variants high and left. On the 312 hard tiles, CONCH alone and MUSK alone sit near the line of chance, and the reader sits far above it.](figures/tradeoff.png)

*Figure 4. Tumor tiles caught against false alarms on the NCT-100K test tiles, for each model alone and for the pipeline and its variants. The left panel shows all tiles on an enlarged range, and the right panel shows the hard tiles on the whole range.*

## Other data and checks

This section holds four checks beyond the results above: a second dataset, raw color, the pipeline without the trained classifier, and MHIST.

On LC25000 colon, the second dataset, the pipeline catches 4,751 of 5,000 tumor images (95.0 %) and flags 0 of 5,000 other images.
The reads of the full pipeline cost 2.6707 USD.
Without the safety net, the pipeline catches 4,704 of 5,000 tumor images.
The LC25000 colon images form 504 groups, which were found by image registration, and each group holds the augmented versions that registration links to one original image.
The caught rate is 0.9502, and resampling over the 504 groups gives an interval from 0.9219 to 0.9742 (2.5th to 97.5th percentile).
The false-alarm rate is 0.0, and the same resampling gives an interval from 0.0 to 0.0.
None of the other images is flagged, so resampling cannot give another value.

![Two panels with three rows each. The rows are the NCT-100K test tiles with the first reads, the same tiles with the repeat reads, and LC25000 colon. One panel shows the caught rate of the full pipeline and the other shows its false-alarm rate. The LC25000 row carries a bar for its resampling interval.](figures/results.png)

*Figure 5. Caught rate and false-alarm rate of the full pipeline. The rows are the NCT-100K test tiles with the first reads, the same tiles with the repeat reads, and LC25000 colon. Each row is the full pipeline on all tiles or images of its set. The bar on the LC25000 row is its resampling interval.*

The raw-color reads test whether the reader's result on the hard tiles depends on stain normalization.
"Raw color" means a tile without stain normalization, and the reader read the raw-color versions of the hard tiles.
Of the 312 hard tiles, 310 have a raw-color version, and the other 2 are left out.
These 310 tiles hold 209 tumor tiles and 101 other tiles.
All 310 raw-color versions are read, and a tile is flagged when the reader returns the tumor class.
In raw color, the reader returns the tumor class for 189 of 209 tumor tiles and for 16 of 101 other tiles.
In the first reads of the same 310 tiles with stain normalization, it returns the tumor class for 198 of 209 tumor tiles and for 20 of 101 other tiles.
Table 3 sets the two side by side.

*Table 3. The 310 hard tiles that have a raw-color version, with stain normalization and in raw color.*

| Tiles | Tumor tiles caught | False alarms | Tiles read | Cost of the reads (USD) |
|---|---|---|---|---|
| First read, with stain normalization | 198 of 209 | 20 of 101 | 310 | part of the first row of Table 2 |
| Raw color | 189 of 209 | 16 of 101 | 310 | 0.8552 |

The third check asks whether the result on the NCT-100K test tiles depends on the trained classifier.
The trained classifier is the only part of the pipeline that is fitted on expert-labeled tiles, and it enters the pipeline twice, through the safety net and through one line of the score block.
The pipeline without the trained classifier keeps the "both say tumor" route and the "hard" route, which use only the calls of CONCH and MUSK.
It has no safety net, because the safety net is ranked by the trained classifier's tumor score.
One read of each hard tile comes from an earlier reader setup, which has the same model and effort as the final reader setup.
A request of the earlier reader setup holds the tile and the six reference tiles with their expert labels, without the score block.
The records hold three such reads, numbered 1 to 3, of each of the 919 tiles that the router sends to the reader.
For each hard tile, this check uses read 1 of the earlier reader setup.
Read 1 was fixed before the run as the read to use.
With read 2 or with read 3 in place of read 1, the reader returns the tumor class for one more tumor tile and for two fewer other tiles among the hard tiles.
The reads without the score block are in [`results/records/no_score_block/`](results/records/no_score_block/).

The pipeline without the trained classifier catches 949 of 1,021 tumor tiles (92.9 %), with 33 false alarms among the 6,121 other tiles (0.5 %).
The reader reads the 312 hard tiles, and these reads cost 0.6874 USD.
The row of Table 2 without the safety net uses the same two routes with the final reader setup, whose request holds the score block.
In that row, the pipeline catches 953 of 1,021 tumor tiles, with 28 false alarms among the 6,121 other tiles, and the reader reads the same 312 tiles.
On the hard tiles alone, the reads without the score block return the tumor class for 195 of 210 tumor tiles and for 25 of 102 other tiles.
The first reads, with the score block, return the tumor class for 199 of 210 tumor tiles and for 20 of 102 other tiles.
The score block also holds the class scores of CONCH and MUSK, so the two sets of reads differ in the whole score block.
No read exists with the CONCH and MUSK lines and without the trained classifier's line.

The six reference tiles come from CRC-VAL-HE-7K, the set of expert-labeled tiles on which the trained classifier was fitted, so expert-labeled tiles of that set still enter each request.
No read exists for a safety net that is ranked without the trained classifier.

<!-- /results -->

On MHIST, the pipeline flagged 198 of the 3,152 images (6.3 %), and the reader read 461 of the images.
MHIST holds colon polyp images and has no cancer class, so each flag is a false alarm.
Because of the data terms of MHIST, this repository does not hold the MHIST records, so `results/analyse.py` cannot recompute this result and it is not in the tables.

The first reads and the reads without the score block are dated 2026-10-31.
The repeat reads, the raw-color reads, and the LC25000 colon reads are dated 2026-11-04.
Each cost is the sum of the per-read costs in the records, at batch prices.
The cost of the first reads, 2.4712 USD, covers the reads of the NCT-100K test tiles only, because the MHIST reads are not in this repository.
The cost of the reads without the score block, 0.6874 USD, covers the 312 reads that the pipeline without the trained classifier uses.

## Limits

- The NCT-100K counts are descriptive, not a clean test. The team chose the safety-net rule, that is, the trained classifier's tumor score and the 10 % share, after a descriptive look at the expert labels of the 7,142 test tiles, and it also chose between reader setups on results from these tiles. A reader setup is the choice of model, effort, request content, and number of reads per tile.
- The trained classifier alone was compared with the pipeline in an earlier analysis on the NCT-100K test tiles. With its threshold set on the expert labels of the test tiles, it caught about as many tumor tiles as the pipeline at the same number of false alarms, and the difference could not be told from zero. The comparison used an earlier reader setup. [Other data and checks](#other-data-and-checks) gives the result of the pipeline without the trained classifier.
- The score block shows the reader the class scores and the top class of each of the two models and of the trained classifier, so a read is not independent of the router.
- The pipeline's result rests on one read per tile, with no vote over several reads. The repeat read of a tile returns a different class from its first read for 29 of 919 tiles.
- No pathologist has used the tool in a study. The time it saves is not measured.
- Some of the project's tests were specified in advance, and others were not. The test of whether the score block improves the reader was specified in advance. It asked whether the reader catches more tumor tiles and raises fewer false alarms with the score block than the same reader without it. It used NCT-CRC-HE-100K tiles that no earlier experiment had used, with a criterion fixed before any read, and it confirmed the score block. Its records are not in this repository.
- An earlier test, also specified in advance, asked whether the false alarms that the safety net adds stay under one percentage point of the other tiles. It passed for the recorded random seed of its resampling and for most but not all other seeds.
- The dated records of these two tests and of the choice of read 1 for the check without the trained classifier are in the team's private archive and are available on request.
- On one external set of tiles cut from TCGA colorectal slides, read with an earlier reader setup, the reader caught a smaller share of the tumor tiles and returned the tumor class for a larger share of the other tiles than on the NCT-100K hard tiles. Its record is not in this repository, so no number is given.
- The MHIST result rests on one read per image, with no repeat reads. MHIST could not be part of the test of whether the score block improves the reader, because that test needed images that no earlier experiment had used and every MHIST image had been read.
- The public demo shows stored results and does not run this pipeline. The pipeline was tested offline on tiles.
- The steps before the router are not shipped: the embedding of the tiles, the CONCH and MUSK calls, and the fit of the trained classifier. [REPRODUCE.md](REPRODUCE.md) gives the reasons.

## Reproduce

A rerun has three levels.

1. Recompute the numbers from the records.
2. Redraw the figures.
3. Repeat the reads with your own API key and your own copies of the tiles.

For level 1, run this command.

```
python results/analyse.py
```

Level 1 needs Python and numpy, and it needs no key, network, GPU, or image.
[REPRODUCE.md](REPRODUCE.md) gives the expected output and the other two levels.
The steps before the router are not shipped, so the pipeline cannot be rerun from the source images to the routing tables from this repository alone.

## What is in this repository

The table lists the entries of this repository and what each holds.

| Entry | Content |
|---|---|
| [`results/analyse.py`](results/analyse.py) | Recomputes the counts, rates, and costs of the results from the records, and holds no result value of its own. |
| [`results/records/`](results/records/) | Routing tables, tables of expert labels, and reads of the three test sets: the NCT-100K test tiles, the raw-color versions of their hard tiles, and LC25000 colon. The reads of the NCT-100K test tiles without the score block, of which the pipeline without the trained classifier uses read 1 of each hard tile. The map from each LC25000 colon image to its group, and the map from each hard tile to its raw-color version. |
| [`pipeline/`](pipeline/) | The router rule, the score block, the prompt texts, the request template, and the reader. |
| [`figures/`](figures/) | The five figures and the scripts that draw them. |
| [`presentation/`](presentation/) | The finals deck without its earlier results slides and with four slides of the final results, a recording of the demo, and a photo of the team. |
| [`requirements.txt`](requirements.txt) | The Python packages. |
| [REPRODUCE.md](REPRODUCE.md) | The three levels of a rerun and what each needs. |
| [INDEX.md](INDEX.md) | One line per entry, and a map from each number to its record files. |
| [NOTICE.md](NOTICE.md) | Third-party datasets and models, and what this repository holds of each. |
| [CITATION.cff](CITATION.cff) | How to cite this repository. |

The records use short codes, and [INDEX.md](INDEX.md) maps them to the names used here.

## Demo

A demo is at [bardak1995.github.io/pathfinder-demo](https://bardak1995.github.io/pathfinder-demo/).
It shows stored results, and it is in a separate repository.
A recording of the demo is in [`presentation/demo.mp4`](presentation/demo.mp4).

## Licenses

- The code is under the MIT License. See [LICENSE](LICENSE).
- The authored text, the five figures, and the team's own material in [`results/records/`](results/records/) and [`pipeline/`](pipeline/) that is not code are under Creative Commons Attribution 4.0 (CC BY 4.0). [LICENSE-CC-BY-4.0.md](LICENSE-CC-BY-4.0.md) lists every file it covers.
- The two folders also hold or name third-party material. [NOTICE.md](NOTICE.md) gives its terms, which apply in addition.
- The files in [`presentation/`](presentation/), the finals deck, the demo recording, and the team photo, are not licensed for reuse.

## Finals presentation

The team presented the project at the finals of the 2026 Ashby Prize hackathon under its earlier name, PATHFinder.
The folder [`presentation/`](presentation/) holds three files from the finals.

- [`finals_deck.pdf`](presentation/finals_deck.pdf) holds 18 slides. Fourteen are slides of the finals deck: the problem, the design, the routing of the 7,142 NCT-100K test tiles, and the team. Four, slides 10 to 13, were added for this release from the figures and tables of this README. The other 9 slides of the finals deck showed results, some of them from earlier readers, and the demo recording, and they are left out.
- [`demo.mp4`](presentation/demo.mp4) is an 11-second recording of the demo, without sound. It shows the demo on the TCGA slide TCGA-AA-3846.
- [`team.jpg`](presentation/team.jpg) is a photo of the team.

The deck states what the team expected the tool to do for a pathologist. These effects were not measured (see [Limits](#limits)).
The three files are not licensed for reuse (see [Licenses](#licenses)).

## Credits

PATH-finder was built for the 2026 Ashby Prize hackathon by four PhD students:

- Asif Ali, Crop Sciences
- Emine Senkardesler, Informatics
- Kavya Puranam, Informatics
- Mert Senkardesler, Aerospace Engineering

![The four members of the PATH-finder team in front of a whiteboard.](presentation/team.jpg)

*The PATH-finder team at the 2026 Ashby Prize hackathon.*

It uses CONCH, MUSK, and Claude, and the datasets NCT-CRC-HE-100K, CRC-VAL-HE-7K, MHIST, and LC25000. The demo recording shows a slide of TCGA.
[NOTICE.md](NOTICE.md) credits each source, and [CITATION.cff](CITATION.cff) says how to cite this repository.

## Name

The project was named PATHfinder during the hackathon.
It was renamed PATH-finder because PathFinder is the multi-agent system for histopathology diagnosis of Ghezloo et al. (2025), [arXiv:2502.08916](https://arxiv.org/abs/2502.08916).
The two projects are not related.
The code and documents in `pipeline/` keep the earlier name.
The reader code reads its API key from a folder named `.pathfinder`.
