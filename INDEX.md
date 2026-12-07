# Index

This file lists every entry of this repository, and it maps each number of the README results tables to the record files and the `analyse.py` key that give it.

## Entries

| Entry | What it is |
|---|---|
| `README.md` | What the project is, the pipeline, the results, and the limits. |
| `REPRODUCE.md` | Three levels of rerun and what each needs. |
| `INDEX.md` | This file. |
| `NOTICE.md` | Third-party datasets and models, what this repository holds of each, and the terms of the records. |
| `CITATION.cff` | How to cite the repository. |
| `LICENSE` | MIT License, for the code and the three configuration files. |
| `LICENSE-CC-BY-4.0.md` | CC BY 4.0, for the authored text, the five figures, and the team's records and prompts that are not code. It lists every file it covers. |
| `requirements.txt` | The packages for `analyse.py`, the figure scripts, and the reader. |
| `.gitattributes` | One line that keeps every record byte-exact on checkout. |
| `.gitignore` | Patterns for key files and Python caches. |
| `presentation/finals_deck.pdf` | 18 slides: 14 of the 23 slides of the finals deck (the problem, the design, the routing, and the team) and, as slides 10 to 13, four slides of the final results added for this release. Not licensed for reuse. |
| `presentation/demo.mp4` | An 11-second recording of the demo on the TCGA slide TCGA-AA-3846, without sound. Not licensed for reuse. |
| `presentation/team.jpg` | A photo of the team. Not licensed for reuse. |
| `results/analyse.py` | Prints every number of the README results tables as one JSON object, computed from the records. |
| `results/records/first_read/routing_nct.csv` | Router output for the 7,142 NCT-100K test tiles. |
| `results/records/first_read/truth_nct.csv` | True class and public file name of the 7,142 NCT-100K test tiles. |
| `results/records/first_read/reads_pilot.jsonl` | Pilot reads of the first read, round R4, 2026-10-31, on NCT-100K. |
| `results/records/first_read/reads_main.jsonl` | Main reads of the first read, round R4, 2026-10-31, on NCT-100K. |
| `results/records/repeat_read/reads.jsonl` | The 919 reads of the repeat read, run 4, 2026-11-04. |
| `results/records/no_score_block/reads.jsonl` | Three reads of each of the 919 routed NCT-100K test tiles, round R3, 2026-10-31, with no score block in the request. Read 1 of the hard tiles gives the pipeline without the trained classifier. |
| `results/records/raw_colour/manifest.json` | Items and truth of the 310 raw-color versions of hard tiles, run 2, 2026-11-04. It also holds the file paths, pixel hashes, and labels of the CRC-VAL-HE-7K reference tiles. |
| `results/records/raw_colour/reads.jsonl` | Reads of the raw-color tiles. |
| `results/records/raw_colour/twin_map.csv` | Map from each of the 312 hard NCT-100K tiles to its best raw-color match, with the two correlations of the matching rule. 310 matches pass the rule. |
| `results/records/lc25000/routing.csv` | Router output and truth for the LC25000 colon images, run 1, 2026-11-04. |
| `results/records/lc25000/originals.csv` | Map from each LC25000 image to its group. The 504 groups, 250 cancer and 254 benign, were found by image registration, and each group holds the augmented versions that registration links to one original image. |
| `results/records/lc25000/reads.jsonl` | Reads of the LC25000 hard and safety-net images. |
| `pipeline/common.py` | The router rule, the reference retrieval, the score block, and the evidence layout of the final setup. |
| `pipeline/frozen/` | The three prompt texts of the final setup. `common.py` checks the SHA-256 of each. |
| `pipeline/t4/T4_READ_PROMPT.md` | The reader prompt, at the path from which the reader loads it. It equals `pipeline/frozen/T4_READ_PROMPT.md`. |
| `pipeline/templates/R4_scores_nine.json` | The request of the final setup, with the image and the evidence left out. |
| `pipeline/reader/reader_api.py` | The reader. It builds the requests, submits the batches, records every call, and keeps the spending cap. |
| `pipeline/reader/check_api.py` | The free check of the key, the model, and the token counts. |
| `pipeline/reader/README.md` | The reader's own document. It is the working document, with its example changed to an NCT-100K item. |
| `figures/style.py` | The shared figure style, and the call to `results/analyse.py` that gives the figures their numbers. |
| `figures/make_pipeline.py`, `figures/pipeline.png` | The pipeline figure with the routing counts, and its script. |
| `figures/make_one_read.py`, `figures/one_read.png` | The figure of one request to the reader and its reply, and its script. |
| `figures/make_contribution.py`, `figures/contribution.png` | The figure of what each route adds on NCT-100K, and its script. |
| `figures/make_tradeoff.py`, `figures/tradeoff.png` | The figure of tumor tiles caught against false alarms, for each model alone and for the pipeline, and its script. |
| `figures/make_results.py`, `figures/results.png` | The results figure, and its script. |

The reader's tests are not in this repository. They read files of the private archive that are not shipped.

## From each number to its records

Record paths are relative to `results/records/`. The key is the key of the JSON object that `python results/analyse.py` prints.

| Number in the README | `analyse.py` key | Record files |
|---|---|---|
| Routing counts 762, 312, 607, and 5,461, and 919 read of 7,142 | `nct_routing` | `first_read/routing_nct.csv` |
| First read, 999 of 1,021 caught and 72 of 6,121 false alarms, and 953 and 28 without the safety net | `nct_first` | `first_read/routing_nct.csv`, `first_read/truth_nct.csv`, `first_read/reads_pilot.jsonl`, `first_read/reads_main.jsonl` |
| First read by route, 754, 199, 46, and 0 caught and 8, 20, 44, and 0 false alarms, with 199 of 210 caught and 20 of 102 false alarms on the hard tiles | `nct_first.by_route` | `first_read/routing_nct.csv`, `first_read/truth_nct.csv`, `first_read/reads_pilot.jsonl`, `first_read/reads_main.jsonl` |
| Each model alone, CONCH 775 and MUSK 943 of 1,021 caught with 14 and 104 false alarms, and on the hard tiles 21 and 189 of 210 caught with 6 and 96 of 102 false alarms | `nct_single_model` | `first_read/routing_nct.csv`, `first_read/truth_nct.csv` |
| Repeat read on the hard tiles, 202 of 210 caught and 18 of 102 false alarms | `nct_repeat.hard` | The four files of the first read, and `repeat_read/reads.jsonl` |
| Repeat read, 1,002 of 1,021 caught, 66 of 6,121 false alarms, agreement on 890 of 919 | `nct_repeat` | The four files of the first read, and `repeat_read/reads.jsonl` |
| Without the trained classifier, 949 of 1,021 caught and 33 of 6,121 false alarms, with 195 of 210 caught and 25 of 102 false alarms on the 312 hard tiles | `nct_no_classifier` | `first_read/routing_nct.csv`, `first_read/truth_nct.csv`, `no_score_block/reads.jsonl` |
| Raw color, 189 of 209 caught and 16 of 101 false alarms | `raw_colour` | `raw_colour/manifest.json`, `raw_colour/reads.jsonl` |
| First read of the same 310 tiles, 198 of 209 caught and 20 of 101 false alarms | `raw_colour.first_read_same_tiles` | `raw_colour/manifest.json`, `raw_colour/twin_map.csv`, and the four files of the first read |
| LC25000, 4,751 of 5,000 caught, 0 of 5,000 false alarms, 4,704 without the safety net | `lc25000` | `lc25000/routing.csv`, `lc25000/reads.jsonl` |
| LC25000 interval over 504 groups, 0.9502 with 0.9219 to 0.9742 | `lc25000.bootstrap` | `lc25000/routing.csv`, `lc25000/reads.jsonl`, `lc25000/originals.csv` |
| LC25000 false-alarm interval, 0.0 with 0.0 to 0.0 | `lc25000.bootstrap_false_alarms` | `lc25000/routing.csv`, `lc25000/reads.jsonl`, `lc25000/originals.csv` |
| Costs 2.4712, 2.5033, 0.6874, 0.8552, and 2.6707 USD | `cost_usd` | The `cost_usd` field of each row in the reads files. For `no_classifier` only the rows of read 1 of the hard tiles in `no_score_block/reads.jsonl` count. |

## Notes for reading the files

- **Trained classifier.** `pipeline/common.py` and the score blocks call the trained classifier "Supervised head". `lc25000/routing.csv` holds its tumor score in the column `head_p_tum`. The code `h7k` in `common.py` names the same classifier.
- **The alias `AW/...`.** In `raw_colour/manifest.json` the field `pc_field_png` starts with `AW/`, and the docstring of `pipeline/common.py` uses the same alias. `AW` stands for a work folder outside the repository that held the tile images and the deployed code. The images are not in this repository, and no number needs the field.
- **The fields `home_id` and `query_id`.** Each item of `raw_colour/manifest.json` has both. They are 8-digit hexadecimal IDs from earlier private item sets, and no number needs them. `query_id` names the raw-color image, and the `item_id` ends with it. `home_id` names the hard NCT-100K tile, with stain normalization, of which the item is the raw-color version.
- **From a raw-color item to its NCT-100K tile.** The `home_id` of an item equals the field `id` of one row of `raw_colour/twin_map.csv`. The field `norm_source` of that row ends with the NCT-100K file name, which is the field `tile` of `first_read/truth_nct.csv`. The field `nonorm_file` names the raw-color file. In `norm_source` the placeholder `<CLUSTER_PROJECT>` stands for a project folder on the cluster that held the datasets.
- **The matching rule of the twin map.** The raw-color versions were matched by the Pearson correlation of 28 by 28 gray optical-density maps within the class folder. A match passes if its best correlation `best_corr` is at least 0.90 and exceeds the second best `second_corr` by at least 0.10. The two rows that fail are one tumor tile and one muscle tile.
- **Reader setups.** `pipeline/reader/README.md` names other setups as well. Level 3 of `REPRODUCE.md` covers the final setup `R4_scores_nine` only. Every reads file holds rows of one setup only. The file `no_score_block/reads.jsonl` holds rows of the earlier setup `R3_nine_ref`, and every other reads file holds rows of `R4_scores_nine`. The request of `R3_nine_ref` is that of the final setup without the score block. The function `a3_evidence()` of `pipeline/common.py` builds the evidence of the final setup as the evidence of round R3 followed by the score block, as the docstring of `common.py` states. The request template of the final setup, `pipeline/templates/R4_scores_nine.json`, also describes a request of the earlier setup, because the template leaves the evidence out and the two setups differ only in their evidence.
- **Files the reader README cites.** The two scripts in `pipeline/reader/` are copied unchanged, and the README is the working document with its example changed to an NCT-100K item. File names that its README cites outside its folder are in the private archive. The same holds for the change notes, the tests, the key-storing script, and the `tools/` folder that the README names.
- **Item IDs of round R3.** An item ID of `no_score_block/reads.jsonl` has five fields, such as `ref-nine-nct-00012-r1`. The last field is the read index, 1 to 3. The item IDs of the other reads files have four fields.
- **Run numbers.** The runs of 2026-11-04 are numbered 1 (LC25000), 2 (raw color), and 4 (repeat read). Run 3, a planned read with a different reader model, was not made.
- **Spelling in the records.** Keys and file names such as `raw_colour` and `tumour` keep the spelling of the records.

## Earlier surfaces

The numbers in this repository are the values of the final reader. Two earlier surfaces of the project differ in some numbers, and neither is in this repository in full.

- The abstract submitted on 2026-10-22 describes an earlier reader, which read each tile three times with tools and took the majority. Its numbers come from that reader.
- The finals deck of 2026-11-02 showed on its results slides some rows and points from earlier readers, beside rows of the final reader. Its sentence on the GPU hours used is not verified. `presentation/finals_deck.pdf` holds its slides without the results slides that show earlier readers and without the slide of the demo recording. The numbers on its two workflow slides and its routing slide are those of the final reader, and its slides 10 to 13 were added for this release from the README figures and tables.

## Names in the records

The records use short codes. This table gives the public name of each.

| Public name | Code used in the records |
|---|---|
| NCT-100K test tiles | `nct` |
| LC25000 colon | `lc` |
| Raw color | `raw`, `raw_colour` |
| Tumor class | `TUM` in the column `true_class` of the NCT-100K truth table, and `tumour` as the value of the field `truth` in the LC25000 and raw-color records |
| Both say tumor | `agreed_flag` |
| Hard | `hard` |
| Safety net | `safety_net` |
| Low priority | `agreed_nonflag` |
| Trained classifier | `Supervised head`, `head_p_tum`, `h7k` |
| Final setup of the reader | `R4_scores_nine` |
| Earlier setup without the score block, round R3 | `R3_nine_ref` |
| First read, round R4 | item IDs that start with `A3-` |
| Reads without the score block, round R3 | item IDs that start with `ref-` |
| LC25000 read, raw-color read, repeat read | runs 1, 2, and 4, with item IDs that start with `U1-`, `U2-`, and `U4-` |
