# The API reader for PATHfinder round 2

This folder sends the round-2 reads to the Anthropic Message Batches API. It implements `../API_READ_AMENDMENT.md`, amendment 1 to ruling 5 as the owner ruled it on 2026-10-29, sections 3 to 9, with the rulings of `../API_REVIEW1_ADJUDICATION.md` to `../API_REVIEW5_ADJUDICATION.md`. Build 7 adds the reads of T4, the reader change of `../t4/T4_CONTRACT.md`, section 3.7, with the parser of its section 3.5. The prompts are the frozen texts of `../READ_PROMPT.md` for T1 and of `../t4/T4_READ_PROMPT.md` for T4. Build 8 adds the evidence reads of round 3, the reader change of `../../round3/reader_recall/R3_CONTRACT.md`, section 4. It has two set-ups that send T4's request with the item's evidence between the image and the prompt, one request builder for the plan, the step and the free check, one token count per distinct evidence request, and `check_api.py --items`. The briefs of this version are `../FIX_API_BRIEF.md`, `../FIX2_API_BRIEF.md`, `../FIX3_API_BRIEF.md`, `../FIX4_API_BRIEF.md`, `../FIX5_API_BRIEF.md`, `../t4/T4_READER_BRIEF.md` and `../../round3/reader_recall/R3_READER_BRIEF.md`. Build 9 adds the seven set-ups of round 3's second experiment, the reader change of `../../round3/stronger_reader/R4_CONTRACT.md`, section 6. Each set-up now runs at its own effort, `medium` or `high`. A second prompt file, `../../round3/stronger_reader/free/R4_READ_PROMPT.md`, holds the two-field prompt, which its own parser reads. `R4_nine_896` sends an 896 by 896 field image, and the free check tests the model at each effort of the set-ups under check. Build 10 adds one set-up, `R5_nine_ref24`, for the 24-reference read of `../../model_ladder/REFS24_BRIEF.md`. It has the fields of `R3_nine_ref`, and its evidence files hold 24 reference tiles, twelve ranked by CONCH and twelve by MUSK similarity, with no score block. `BUILD7_CHANGES.md` lists the changes of build 7, `BUILD8_CHANGES.md` those of build 8, `BUILD9_CHANGES.md` those of build 9, and `BUILD10_CHANGES.md` those of build 10.

| File | What it is |
|---|---|
| `reader_api.py` | The reader. It builds the requests, submits the batches, records every call, keeps the cap, and has the commands `run`, `status`, `reopen` and `resolve`. |
| `check_api.py` | The free check of the key, the model and the token counts, and with `--items` the counts of an items file. |
| `store_api_key.ps1` | Stores the API key for the reader. |
| `tests/` | The offline tests. They block the network and never read the real key file. |
| `tools/request_sha_check.py` | The request rebuild of the R4 contract, section 6.10. It rebuilds T4's 2,549 requests and R3's 7,647 with no key and no network and compares each request SHA-256 with the one its step recorded. |

The commands below write `python` for the venv's Python, `<WORK>\venv\Scripts\python.exe`.

## The one rule

The journal is the step's one record, and the API is the only other source. The journal is `journal.jsonl` in the step's run folder. The reader writes each fact to the journal when it learns it, and a restart decides everything from the journal and the API alone. Every other file is either an input, which is needed only to send something new, or an output derived from the journal. `calls.jsonl` holds the API's answer to each call of the journal's submissions. A call it lacks is therefore in flight, with its worst case reserved, and the next run collects it again from the API while the API keeps the batch's results.

The journal's first line records the step. It holds four things: the folder's namespace, the step's cap, its identity and its reads. The journal is born with that line, which is written and flushed to disk before any other state of the step. Nothing else holds that state. Every command refuses a run folder with exit status 2, and writes nothing, in two cases.

- The folder holds a file of a step, such as `calls.jsonl`, `reads.jsonl`, `tokens.json` or `ledger.json`, but no `journal.jsonl`.
- The journal's first line is not the record of a step, for example a line cut short.

The step goes on only once its journal is back. Losing the whole run folder is outside this guarantee. The guard outside it is the workspace spend limit of amendment section 6.5, which the owner sets on the key's workspace in the Anthropic Console (see "Store the key").

A restart collects without its inputs. It takes the run folder's lock and loads the journal before it reads any input, and it collects and records every answered call from the journal and the API alone. It reads the items file, the prompts and the images only to build a new request, and checks them against the step's identity then. A missing or changed input stops the step before that submission, with a stop text that names the input, and it never stops collection. A first run still checks every input before it touches the run folder.

## The set-ups

There are fourteen set-ups, fixed in the code. All of them use `claude-sonnet-5-5`. `R4_sonnet_high_nine` and `R4_sonnet_high_thirteen` run at effort `high`, and the other twelve at effort `medium`.

| Set-up | Task | Effort | Content | Prompt file, block | Parsed fields | Check PNG |
|---|---|---|---|---|---|---|
| `S_sonnet` | T1 | `medium` | the field, then its context | `../READ_PROMPT.md`, block 0 | `p_lesion`, `location`, `reason` | two of 896 by 896 |
| `S_sonnet_field` | T1 | `medium` | the field alone | `../READ_PROMPT.md`, block 1 | `p_lesion`, `location`, `reason` | one of 896 by 896 |
| `T4_nine` | T4 | `medium` | the image alone | `../t4/T4_READ_PROMPT.md`, block 0 | `class`, `reason` | one of 224 by 224 |
| `T4_thirteen` | T4 | `medium` | the image alone | `../t4/T4_READ_PROMPT.md`, block 1 | `class`, `reason` | one of 224 by 224 |
| `R3_nine_ref` | R3 | `medium` | the image, then the item's evidence | `../t4/T4_READ_PROMPT.md`, block 0 | `class`, `reason` | none, counted with `--items` |
| `R3_thirteen_ref` | R3 | `medium` | the image, then the item's evidence | `../t4/T4_READ_PROMPT.md`, block 1 | `class`, `reason` | none, counted with `--items` |
| `R4_sonnet_high_nine` | R4, arm A1 | `high` | the image, then the item's evidence | `../t4/T4_READ_PROMPT.md`, block 0 | `class`, `reason` | none, counted with `--items` |
| `R4_sonnet_high_thirteen` | R4, arm A1 | `high` | the image, then the item's evidence | `../t4/T4_READ_PROMPT.md`, block 1 | `class`, `reason` | none, counted with `--items` |
| `R4_scores_nine` | R4, arm A3 | `medium` | the image, then the item's evidence, which ends with the score block | `../t4/T4_READ_PROMPT.md`, block 0 | `class`, `reason` | none, counted with `--items` |
| `R4_scores_thirteen` | R4, arm A3 | `medium` | the image, then the item's evidence, which ends with the score block | `../t4/T4_READ_PROMPT.md`, block 1 | `class`, `reason` | none, counted with `--items` |
| `R4_scores_noref_nine` | R4, cell P5 | `medium` | the image, then an evidence file that holds the score block alone | `../t4/T4_READ_PROMPT.md`, block 0 | `class`, `reason` | none, counted with `--items` |
| `R4_nine_896` | R4, cell P2 | `medium` | the image alone, sent as its file holds it, 896 by 896 in cell P2 | `../t4/T4_READ_PROMPT.md`, block 0 | `class`, `reason` | one of 896 by 896 |
| `R4_twofield_thirteen` | R4, cell P6 | `medium` | the image, then the item's evidence | `../../round3/stronger_reader/free/R4_READ_PROMPT.md`, block 0 | `tissue`, `lesion`, `reason` | none, counted with `--items` |
| `R5_nine_ref24` | round5_refs24 | `medium` | the image, then the item's evidence, which holds 24 reference tiles and no score block | `../t4/T4_READ_PROMPT.md`, block 0 | `class`, `reason` | none, counted with `--items` |

`R4_scores_nine`, `R4_scores_noref_nine`, `R5_nine_ref24` and `R3_nine_ref` have equal fields, and so do other pairs of rows. They are distinct entries, so that the dry run, the free count, `status` and the step's identity name each request on its own (R4 contract, section 6.2). The set-ups with evidence are the R3 set-ups, every R4 set-up but `R4_nine_896`, and `R5_nine_ref24`.

No command takes a model or an effort. The request builder takes both from the set-up, so no other request can be built. Each request is amendment section 4. It has one user message with the images as base64 PNG, then the evidence blocks for a set-up with evidence, and then the prompt text, `max_tokens` 16,000 and `output_config.effort` of its set-up, and nothing else. The field image is sent as its file holds it, at any size. There is no system prompt, no tool, no thinking parameter, no sampling parameter, no stop sequence, no metadata and no fallback. With no thinking parameter the model thinks adaptively, and a thinking block arrives with its text omitted.

`READ_PROMPT.md` and `T4_READ_PROMPT.md` each hold two blocks, and `R4_READ_PROMPT.md` holds one. Blocks are counted from 0 in file order. A block is the lines strictly between a `----- BEGIN -----` line and a `----- END -----` line. Every set-up registered on a prompt file names one of its blocks, and every block is the block of at least one set-up registered on the file, so several set-ups may share a block. The reader reads a prompt file as bytes. It refuses a copy with Windows line ends, a file that lacks the block of a set-up registered on it, and a file with a block that no such set-up uses. `READ_PROMPT.md` has headings that still name the arms of ruling 5, so its blocks map by role, as amendment section 3.1 states. The first block, the context prompt, is the prompt of `S_sonnet`. The second, the field-only prompt, is the prompt of `S_sonnet_field`. In `T4_READ_PROMPT.md` the first block is the prompt of `T4_nine`, `R3_nine_ref`, `R4_sonnet_high_nine`, `R4_scores_nine`, `R4_scores_noref_nine`, `R4_nine_896` and `R5_nine_ref24`, and the second the prompt of `T4_thirteen`, `R3_thirteen_ref`, `R4_sonnet_high_thirteen` and `R4_scores_thirteen` (T4 contract, section 3.4, R3 contract, section 4.2, and R4 contract, section 6.2). No copy of the file exists. The one block of `R4_READ_PROMPT.md` is the prompt of `R4_twofield_thirteen` (R4 contract, section 5.5). The step's identity records, for each active set-up, the SHA-256 of its block, whichever file holds it.

The set-ups that a step's items file names are its active set-ups. The reader reads the prompt files of the active set-ups only, so a T4 or R3 step never reads `READ_PROMPT.md`, a T1 step never reads `T4_READ_PROMPT.md`, and only a step with `R4_twofield_thirteen` reads `R4_READ_PROMPT.md`. The step's identity and its templates hold the active set-ups only.

A T1 answer is valid when it parses as `READ_PROMPT.md` states, with one `p_lesion` from 0 to 1. A T4 or R3 answer is valid under the deployed parser of the T4 contract, section 3.5. Every code fence token is deleted from the answer. Among the balanced `{...}` substrings that load as a JSON object whose `class` is one of the set-up's codes, the one that ends last counts. `T4_nine` and `R3_nine_ref` take the nine codes `ADI`, `BACK`, `DEB`, `LYM`, `MUC`, `MUS`, `NORM`, `STR` and `TUM`. `T4_thirteen` and `R3_thirteen_ref` take these and `HP`, `SSL`, `LGA` and `HGD`. A T4 or R3 read records its `class` and its `reason`. The R4 set-ups but `R4_twofield_thirteen` use the same parser, the nine-class ones with the nine codes and the thirteen-class ones with the thirteen. An `R4_twofield_thirteen` answer is valid under the two-field parser of the R4 contract, section 6.3, which has the same structure. Among the objects whose `tissue` is one of the nine codes and whose `lesion` is one of `NONE`, `HP`, `SSL`, `LGA`, `HGD` and `TUM`, the one that ends last counts. An object with one field valid and the other missing or invalid does not count. Such a read records its `tissue`, its `lesion` and its `reason`. The answer is the text of the text blocks alone, so a thinking block before the text block is skipped, and an answer with no text block is a failed attempt.

## Store the key

Run this once in an ordinary Windows PowerShell 5.1 terminal, from this folder:

    powershell -NoProfile -ExecutionPolicy Bypass -File .\store_api_key.ps1

Paste the key when it asks. The input stays hidden. The script refuses input that does not start with `sk-ant-`, and it asks before it replaces an existing key. It writes `%USERPROFILE%\.pathfinder\anthropic_api_key` as plain bytes, with no byte-order mark and no newline. It prints only the path and the key's length.

The key never goes into `ANTHROPIC_API_KEY`, because other tools on the same machine may read that variable and bill their own calls to the key. The owner may set a workspace spend limit on the key's workspace in the Anthropic Console as an extra guard, and it is the only guard if a whole run folder is lost. It is not a hard bound, because Anthropic notes that batches can exceed a workspace spend limit (amendment section 6.5). Keep that workspace for PATHfinder alone. The reader lists its batches to find those of its unresolved creations, and a workspace of its own keeps that list short.

## Run the free check

    python check_api.py
    python check_api.py --items ITEMS.jsonl

It takes no model and no effort, and its one option is `--items`. The set-ups under check are every set-up without `--items`, and the set-ups the items file names with it. The check reads their inputs first. It prints the key's length and lists the models. It states whether `claude-sonnet-5-5`, the model of every set-up, is available, which means listed, not retired, and reported by the Models API with batches, image input, effort, each effort level of the set-ups under check, adaptive thinking and a `max_tokens` of at least 16,000. Without `--items` the efforts are `medium` and `high`. With `--items` they are those of the set-ups the file names, so a step at effort `medium` alone is not checked at `high`. A capability the API does not report fails the check. Without `--items` it then counts the input tokens of the exact request of each set-up without evidence on synthetic PNGs of the set-up's size (the column "Check PNG" of the table above), and prints the input cost and the worst case per read at batch prices. It reads every prompt file, so `../t4/T4_READ_PROMPT.md` and `../../round3/stronger_reader/free/R4_READ_PROMPT.md` must exist. The request of a set-up with evidence differs by item, so the check does not count it and says that its count needs an items file.

With `--items ITEMS.jsonl` it builds the plan of the items file offline, as the dry run does. For each set-up the file names, it counts the request of that set-up's first read in file order, which it rebuilds with the step's own request builder and checks against the plan's request SHA-256. For each set-up it prints the item id, the request SHA-256, the counted input tokens, the input cost per read and the worst case. These counts serve the margin gate of the R3 contract, section 9, G7. The paid run counts its own requests before it submits them. The check writes no file and records no step.

Neither endpoint bills message usage. The check exits with 0 only if every check passes.

## Run a step

Start with a dry run. It needs no key and makes no network call:

    python reader_api.py run --items ITEMS.jsonl --run-dir DIR --cap-usd 50 --dry-run

Then run the step:

    python reader_api.py run --items ITEMS.jsonl --run-dir DIR --cap-usd 50

`--max-inflight N` limits the requests in flight at once, unresolved ones included, for example to run a pilot in small waves. The items file has one JSON object per line, for example:

    {"item_id": "TCGA-A6-0001_f0123_S_sonnet", "setup": "S_sonnet", "field_png": "fields/0123.png", "context_png": "context/0123.png"}
    {"item_id": "TCGA-A6-0001_f0123_S_sonnet_field", "setup": "S_sonnet_field", "field_png": "fields/0123.png", "context_png": null}

`item_id` is unique in the file. `setup` is one of the fourteen set-ups. `S_sonnet` has a `context_png`, and every other set-up has `"context_png": null`. An item of a set-up with evidence has one more key, `evidence`, the relative path of its evidence file, and an item of any other set-up has the four keys alone. A relative path is read against the folder of the items file. A first run checks every input before it touches the run folder, so a malformed file stops it there.

Give every step a run folder of its own. The first run records the step in the journal's first line, with a random namespace that begins every custom id of the folder. A dry run records no step, so a later run on its folder is a first run. The step polls its batches every minute and ends by itself. To resume after a crash or an interruption, run the same command again. The items file, its images and the cap must stay the same, and `--max-inflight` may change. A restart reads the inputs only when it sends something new.

The cap belongs to the step. The step's first run records it in the journal's first line, and a later run with another `--cap-usd` refuses to start and records nothing. Only a reopen changes the cap (see below). The exit status tells how a command ended.

| Exit status | Meaning |
|---|---|
| 0 | `run`: the step finished, and every read has a valid read, three failed attempts, or the reason `creation unresolved`. `reopen` and `resolve`: the reopen or the batch is recorded. |
| 1 | `reopen` or `resolve` recorded nothing, and its output says why, for example a step that is not stopped, a cap below the spend already committed, or a batch that is not the creation's. |
| 2 | The step is stopped, or the command refused to start (a malformed items file on a first run, a cap other than the step's, no key file, another runner on the folder, a run folder that holds a file of a step but no `journal.jsonl`, or a journal whose first line is not the step's record). |
| 3 | An unexpected error. Its traceback is printed, redacted of the key, and a restart resumes. |
| 130 | The command was interrupted, and a restart resumes. |

To see where a step stands, offline and while it runs:

    python reader_api.py status --run-dir DIR

### The T4 step

T4 makes its reads in one step, with one items file, one run folder and one cap (T4 contract, sections 3.1 and 3.8). Its items file is `../t4/free/items.jsonl`, which the free layer F5 writes, with one line per read, for example:

    {"item_id": "nine-nct-04023", "setup": "T4_nine", "field_png": "png/nct/04023.png", "context_png": null}
    {"item_id": "thirteen-nct-04023", "setup": "T4_thirteen", "field_png": "png/nct/04023.png", "context_png": null}

An image routed by both pipelines has two lines, one per set-up, that name the same PNG file. The prompts are the two blocks of `../t4/T4_READ_PROMPT.md`, which must exist before the dry run. Run the free check first, then the dry run and the step, from this folder:

    python check_api.py
    python reader_api.py run --items ../t4/free/items.jsonl --run-dir ../t4/reads --cap-usd 50 --dry-run
    python reader_api.py run --items ../t4/free/items.jsonl --run-dir ../t4/reads --cap-usd 50

The dry run writes `templates/T4_nine.json`, `templates/T4_thirteen.json` and `dry_run.json` into `../t4/reads` and records no step, so the paid run on that folder is a first run. A T4 step reads only `T4_READ_PROMPT.md`. Its identity, its templates and its status name `T4_nine` and `T4_thirteen` alone, and each line of its `reads.jsonl` carries `class` and `reason`.

### The R3 step

Round 3's evidence arm makes its reads in one step, with one items file, one run folder and one cap of 30 USD (R3 contract, sections 5 and 10). Its items file is `../../round3/reader_recall/free/items.jsonl`, which the free layer G4 writes. It has one line per read and three reads per T4 item, for example:

    {"item_id": "ref-nine-nct-04023-r1", "setup": "R3_nine_ref", "field_png": "png/nct/04023.png", "context_png": null, "evidence": "evidence/nct/04023.json"}

An evidence file is a UTF-8 JSON list of blocks in send order, each `{"text": <string>}` or `{"png": <path>}`. Here the blocks are the introduction and then the six reference lines, each followed by its reference tile. The PNG paths of an evidence file are read against the folder of the items file, as `field_png` is. The request is the field image, then the evidence blocks in file order, then T4's prompt block. Its SHA-256 covers the evidence, so a changed evidence file or reference PNG stops the step before its next submission, with a text that names the evidence file. The three reads of an item send the identical request. The step counts each distinct request once before it submits it, so the three reads share one count. From this folder, run the dry run, then the free count of the first read of each set-up, then the step:

    python reader_api.py run --items <WORK>/round3/reader_recall/free/items.jsonl --run-dir <WORK>/round3/reader_recall/reads --cap-usd 30 --dry-run
    python check_api.py --items <WORK>/round3/reader_recall/free/items.jsonl
    python reader_api.py run --items <WORK>/round3/reader_recall/free/items.jsonl --run-dir <WORK>/round3/reader_recall/reads --cap-usd 30

The dry run writes `templates/R3_nine_ref.json`, `templates/R3_thirteen_ref.json` and `dry_run.json`, and it records no step. Its identity records T4's prompt SHA-256 for each R3 set-up, because the R3 set-ups read T4's blocks. The paid run starts only after the margin gate of the R3 contract, section 9, G7, has passed.

### The R4 steps

Round 3's second experiment runs in stages and full folders, each with its own items file, run folder and cap, as the R4 contract, section 7, states. Each folder takes the three commands of that contract's section 7.5, the dry run, `check_api.py --items` and the paid run, in the order of its gates. An item of an evidence set-up names its evidence file. For `R4_scores_nine` and `R4_scores_thirteen` that file holds the 13 objects of the R3 evidence file and then the score block, so the request has 16 content blocks (R4 contract, section 2.3). For `R4_scores_noref_nine` it holds the score block alone, so the request has 3. An item of `R4_nine_896` names its 896 by 896 PNG as its `field_png`. The reader sends every image as its file holds it, so a re-sent base, a `T4_nine`, `R3_nine_ref` or `R3_thirteen_ref` read of a recorded item, has the recorded request and its SHA-256. The journal is per folder, so a hash equal to one in another folder's journal is no conflict.

## Stops and reopens

A step stops on any of these.

- A call that the API rejects, which is a harness or account error. An error type the reader does not know is a rejection, whatever the HTTP status.
- A read with 8 calls in a row that the API did not answer, counted since its last answered call.
- An answer billed above its counted input tokens or above 16,000 output tokens, or with cache tokens, because the cap's premise has failed.
- No open read fits under the cap, with nothing in flight.
- The spend after collection is above the cap, so the step never finishes above its cap.
- The wait for the batch of an unresolved creation ended, 25 hours after the creation was journalled (see below).
- The requests of unresolved creations whose wait has ended fill `--max-inflight`, with nothing else in flight.
- A batch create answered in a way the reader does not know.
- Control calls failing for 30 minutes, or a batch still running an hour after it expired.
- An input that is missing or changed when a new request is built, which the stop text names.

A stop lives in the record of what caused it, so it survives every restart. A call's stop is in its line of `calls.jsonl`. A creation's stop is in the one journal event that records the creation's outcome, so a crash right after that event keeps the stop. Every other stop is a stop event of `journal.jsonl`.

Every stop, whatever its cause, puts the step in collection only. It submits nothing new, and it polls and collects the batches in flight, the batches of unresolved creations included, and then writes `STOPPED.txt` and exits with 2. Only a failure of the collection itself ends the process before that, once the rest of its pass has run. Such a failure is a retrieve, results or list call that the API rejected or that kept failing for 30 minutes, results that do not match their batch, or a batch still running an hour after it expired. It is journalled as a stop the moment it is recognized, before the next call, so a crash later in the pass keeps it. The pass still collects the other batches, reads the list, adopts a matched batch and ends due waits, and the output then says that the run ended before it collected. The same command collects again. A restart of a stopped step only collects. The step submits again only after the owner reopens it with a reason:

    python reader_api.py reopen --run-dir DIR --reason "The owner raised the cap to 80 USD on 2026-11-02." --cap-usd 80

The reopen is recorded in `journal.jsonl` as its own event, with the reason, the stops it clears and the step's cap from then on. Without `--cap-usd X` the cap stays as it is. A cap below the spend already committed is refused, and nothing is recorded. The spend already committed is the spend so far plus the worst case reserved for the requests in flight, those of unresolved creations included. The reopen needs the run folder's lock, so no runner may be running. Then run the step again with the step's cap, the new one if the reopen changed it. A read that had 8 unanswered calls in a row gets one more call after a reopen, and each further unanswered call stops the step again.

A reopen without a raised cap after the spend went above the cap, which only an answer billed above its counted input tokens can cause, lets the next run stop again at once, because a step whose spend after collection is above its cap ends with a stop.

## Unresolved batch creations

Each batch create is journalled before it is sent, and its outcome is one more journal event. A creation made no batch only in two cases.

- The API refused it with an answer that `shared/error-codes.md` lists, a rate limit or a rejection. The error type decides, and the status only when the answer has no type.
- Its connection was never established. The SDK then raises its connection error from `httpx2.ConnectError` or `httpx2.ConnectTimeout`, and no byte of the request left the machine.

Its submission is then closed. After a rate limit or a connection never made, its reads go again under a new submission after a wait, and a rejection stops the step. Every other lost answer, a server error, an overload, a timeout or a connection lost after it was made, an answer the reader does not know, or a crash, leaves the creation unresolved, because the batch may exist. A `ReadTimeout`, `WriteTimeout`, `ReadError`, `WriteError` or `RemoteProtocolError` can follow a complete upload, so each of them leaves the creation unresolved.

The reader's client follows no redirect. The SDK's default client follows them, and then one create could send its request to a second address, whose failed connection would read as a connection never established although the first request was sent. With no redirect followed, a create is one request, and a connection error belongs to that request. A redirect answer is a status error with no error type, which the reader does not know. A create answered with one stays unresolved, keeps its reserve, stops the step and is never sent again, and any other call answered with one is a rejection.

No API answer proves that a batch does not exist, and no listing does either. An unresolved creation is therefore never released and never sent again, by the reader or by any command. Its reads stay in flight, and their worst case stays reserved against the cap and counted against `--max-inflight`.

The reader looks for the creation's batch in the workspace's batch list on every poll. It reads the list newest first, one page per control call, with the API's paging. The first page has no cursor, and each later page asks for the batches `after_id` the `last_id` of the page before, while that page has `has_more`. Due waits end before each page. The batches of a page are looked at before the next page is read, so a batch matched on a page already read is adopted even when a later page fails. A failed page ends the reading for that pass. A listed batch that has ended is adopted only when every custom id of its results carries the run folder's namespace and they are exactly the creation's custom ids. The namespace keeps another run's batch from being adopted, even one made from the same items file. A batch that has not ended cannot be matched yet, because its custom ids are in its results.

The wait for a creation's batch ends 25 hours after the creation was journalled, because a batch that exists ends within 24 hours. Each creation has its own wait, and no other batch in the account extends it. The other reads of the step go on meanwhile. Each wait ends on its own clock. The reader ends every due wait before every call it makes to the API, and so before any collection work of a pass, and again at the end of each pass. No call delays a wait by more than the call in progress, however slow the collection of other batches is. A failure to collect one batch, a batch still running an hour after it expired included, does not keep the pass from collecting the other batches, reading the list, adopting a matched batch and ending the due waits. The pass then ends with that failure as its stop. The end of the wait asserts nothing about whether the batch exists. It is one journal event, and it does three things.

1. It stops the step and names the creation in `STOPPED.txt`, with its number, its time, its request count, its first and last custom ids, and the command that records a batch the owner finds.
2. It ends the creation's reads without a valid read, with the reason `creation unresolved`. Ruling 5 section 2.12 governs them, as it governs a read with three failed attempts. Their lines in `reads.jsonl` have the status `failed` and the failure `creation unresolved`.
3. It leaves their worst case reserved. A reopen can raise the cap, but no reopen and no other command releases the reserve.

A later run of the step still lists the batches, and it adopts the creation's batch if the list shows it while the API keeps results. The batch's answers then become the reads' answers, under the usual rules of attempts, and `reads.jsonl` is written again from the records. The owner may also point the reader at a batch found in the Batches list of the Anthropic Console, created at the creation's time with its number of requests:

    python reader_api.py resolve --run-dir DIR --submission N --batch ID --reason TEXT

The reader retrieves that batch. It records it only when the batch has ended and the custom ids of its results are exactly the creation's, all in the run folder's namespace, and it refuses any other batch and records nothing. The record is its own event in `journal.jsonl`, with the reason, under the run folder's lock, and the next run collects the batch. `resolve` takes only `--batch ID`. There is no way to record that a creation made no batch.

The API keeps a batch's results for 29 days after the batch is created. A batch that is adopted later than that has no results to collect, and the answered calls of a batch the reader has not adopted are lost, although they were billed. Leave the run folder as it is, and never edit or delete its records. A stopped step submits again only after a reopen, and a recorded batch does not reopen it.

## One runner at a time

A runner takes an exclusive operating-system lock on `runner.lock` in the run folder before it reads any state, and holds it until it exits. A second runner, a dry run, a reopen or a resolve on the same folder then refuses to start with a plain message. The operating system releases the lock when the process dies, so no stale lock can block a restart. `status` reads without the lock.

## Records

Everything goes into the run folder. Every record is ASCII-escaped JSON, so every string, a lone surrogate included, is written and read back unchanged.

Every file the reader writes in the run folder is flushed to disk before any record that relies on it. The journal is born with its first line, written to a temporary file, flushed (fsync) and renamed into place before any other file of the step exists. Each later line of `journal.jsonl` and each line of `calls.jsonl` is flushed (fsync) before the next action. Every other file is written to a temporary file, flushed (fsync) and only then renamed into place. On POSIX the folder is flushed after each rename too. Windows cannot open a folder to flush it, so there the renames rest on the file system.

| File | What it holds |
|---|---|
| `runner.lock` | The file that carries the runner's lock. It holds no data. |
| `journal.jsonl` | The step's record. Its first line records the step. It holds the folder's namespace, which is 32 random hexadecimal digits, the cap of the step's first run, the step's identity and every read. The identity is the items file's SHA-256, max_tokens, and each active set-up's model, effort and prompt SHA-256. Each read has its image paths and sizes, its evidence path if it has evidence, its request size and its request SHA-256, which covers the evidence. The later lines are process starts, submissions with the counted input tokens of each read, on which its reserve rests, the outcome of each creation with the stop it caused, if any, the end of the wait for each unresolved creation with its stop, the batches the owner found, stops, reopens with the cap after each, and the end. The reserve of a request in flight and the check of its answer take its count from its submission, so a finished batch is recorded from the journal and its results alone. |
| `templates/<set-up>.json` | The request of each active set-up with the image bytes left out, and for an R3 set-up one text block in place of the item's evidence blocks. It is written when a run reads and checks the prompts. |
| `tokens.json` | The input tokens counted per set-up and image size, or for an R3 set-up per request SHA-256, on the request of an open read, before a submission. A count missing from it is counted again before the next submission, and never when an answered call is recorded. |
| `calls.jsonl` | One line per call, with the custom id, item, set-up, call and attempt number, batch id, reopen count, model, effort, outcome, stop reason, raw usage, counted input tokens, cost, answer text, parsed fields, and the stop the call caused, if any. |
| `reads.jsonl` | One line per read that has ended, in the order of the items file: the valid read, the failed read with its three attempts, or the read of an unresolved creation whose wait has ended. It carries the parsed fields of its set-up, `p_lesion`, `location` and `reason` for a T1 read and `class` and `reason` for a T4 or R3 read, null when the read has no valid read. Its `failure` says why a read has no valid read. It is derived from `calls.jsonl` and `journal.jsonl` and written whole. |
| `ledger.json` | The step's ledger, with the counts and tokens per set-up, the spend, the worst case in flight, the cap, the unresolved creations with the end of each wait, the stops in force and the reopens. Amounts are exact decimals. |
| `STOPPED.txt` | Why the step stopped, the unresolved creations with the command that records a batch the owner finds, and the way back. |
| `DONE.txt` | One sentence on a step that its last run found finished. |
| `dry_run.json` | The batch plan of a dry run, with sizes and the output part of the worst cases. |

A custom id looks like `5d0c2f9e7a3b41e8a6f1c09b2d4e7f13-s00012-i00345`. The first part is the run folder's namespace, then comes the submission number, then the read's line in the items file. It meets the Batches API rule `^[a-zA-Z0-9_-]{1,64}$`, and the reader refuses to build one that would not.

## What the reader holds to

- A call is answered when its batch result is `succeeded`. It is a valid read only when the stop reason is `end_turn` and the answer parses under its set-up's parser, as `READ_PROMPT.md` states for T1, as the T4 contract, section 3.5, states for T4, R3 and the class set-ups of R4, and as the R4 contract, section 6.3, states for `R4_twofield_thirteen` (see "The set-ups"). A `max_tokens` stop is a failed attempt, whatever its text. A call line records the call's whole `usage`, so its thinking tokens are in `output_tokens_details.thinking_tokens`, and its cost is its `output_tokens`, thinking included, at the output price. In a T1 answer, numbers are read as decimals and range-checked exactly, so `1.0000000000000001` and `-1e-4000` fail. A read has at most three answered calls.
- A result that expired, was canceled, or errored with `rate_limit_error`, `overloaded_error`, `api_error` or `timeout_error` is not answered. It is no attempt, and the read is sent again after a wait of 60 s that doubles up to 30 min. Any other error type, a type the reader does not know included, is a rejection.
- An API error answer is classified by its error type. Only an answer with no type is classified by its HTTP status. Then 408, 409, 429 and 500 to 599 are transient, and every other status rejects, a redirect and a status above 599 included.
- The SDK's own retries are off (`max_retries=0`), because the Batches API takes no idempotency key. The client follows no redirect, and every HTTP request the step makes is its own control call. A create, a retrieve and a token count are one request each in the SDK. The SDK's `results()` retrieves the batch again before it streams the results, so the reader streams the `results_url` of the batch it has already retrieved or listed, in one request. Iterating the SDK's `list()` reads every page in one call, so the reader reads one page per control call. A control call that fails transiently is retried here for up to 30 minutes.
- A batch is created only if the spend so far, plus the worst case of every request in flight (unresolved ones included), plus the new batch's worst case stays within the cap. A request's worst case is its counted input tokens plus 16,000 output tokens at batch prices, 1 and 5 USD per million tokens. The cap therefore holds as long as the API bills no more input tokens than it counts. The reader checks this on every answer and stops at the first that breaks it, so an overshoot is at most the excess input tokens of the requests in flight, at 1 USD per million.
- The cap is the step's. Its first run records it, a later run with another `--cap-usd` refuses to start, only `reopen --cap-usd X` changes it, and a cap below the spend already committed is refused. A step whose spend after collection is above its cap ends with a stop, never with exit status 0.
- A batch holds at most 200,000,000 bytes of request JSON. The API's limit is 256 MB.
- Every text the reader prints, records or raises is redacted of the key. Every public function that takes a `say` function redacts every line at its own boundary, `check_api.check(say)` and the control-call wrapper included, and `Step` redacts its `say` when it is built, so a direct `Step(...).run()` passes no key to `say`. Every public entry point, the commands, the step's run, the control-call wrapper and the functions of `check_api.py` included, lets out an exception only with its messages, arguments and notes redacted, through every chained cause and context, whatever their types. An exception of the reader, an interrupt (`KeyboardInterrupt`) and an exit (`SystemExit`) keep their type, so an interrupt and an exit keep their exit semantics, and their arguments, notes and exit code are redacted in place. Every other exception leaves as a `reader_api.Redacted` that carries the original's type, message and notes, redacted. The SDK and HTTP loggers are silenced when the reader starts, so a handler configured elsewhere cannot print a transport error that holds the key.
- The redaction of exceptions covers what the reader raises and every exception the reader chains to it. It does not cover an exception that the caller is handling when it calls an entry point. Python makes that exception the context of any exception raised while it is handled, and the reader neither made it nor can detach it. A caller that calls the reader inside an `except` block owns what that block handles (review 4, ruling F3).

## Tests

From this folder:

    "<WORK>/venv/Scripts/python.exe" -m unittest discover -s tests -v

The tests make no network call and never read the real key file. The lock tests start real runner processes, and one test runs `store_api_key.ps1` in Windows PowerShell 5.1, each against a temporary profile folder.

The T1 tests read the real `../READ_PROMPT.md`. The T4 set-ups read `tests/fixtures/T4_READ_PROMPT.md` for the whole run, because `../t4/T4_READ_PROMPT.md` may not exist yet. The fixture's two blocks are the blocks that the T4 contract quotes in section 3.4. One test reads `../pilot/items.jsonl` and the first line of `../pilot/run/journal.jsonl`, to check that a T1 items file still gives the identity the pilot recorded. The R3 set-ups read the same fixture as the T4 set-ups, since all four are registered on one prompt file. The R3 tests write their evidence files and PNGs into a temporary folder under `tests/`. One of them reads `../t4/free/items.jsonl` and the first line of `../t4/reads/journal.jsonl`, to check that T4's items file still gives the identity T4 recorded. The six R4 set-ups registered on `T4_READ_PROMPT.md` read the same fixture. `R4_twofield_thirteen` reads `tests/fixtures/R4_READ_PROMPT.md`, whose one block is the block that the R4 contract quotes in section 5.5, because `../../round3/stronger_reader/free/R4_READ_PROMPT.md` may not exist yet.

The request rebuild runs apart from the tests, with no key and no network:

    python tools/request_sha_check.py

It rebuilds T4's 2,549 requests from `../t4/free/items.jsonl` and `../t4/free/png/`, and R3's 7,647 from `../../round3/reader_recall/free/items.jsonl`, its PNGs and its evidence files. It compares each request SHA-256 with the step's `reads/reads.jsonl`, and the plan's identity and reads with the first line of the step's journal. It writes its result to `tools/request_sha_check.json`.
