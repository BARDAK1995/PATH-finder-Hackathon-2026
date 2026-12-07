"""The free checks before any paid call (API_READ_AMENDMENT.md, section 9).

Usage, with the Python 3.12 of <WORK>\\venv:
  python check_api.py [--items ITEMS.jsonl]

It takes no model and no effort, because the set-ups fix them. Every set-up is claude-sonnet-5-5. S_sonnet,
S_sonnet_field, T4_nine, T4_thirteen, R3_nine_ref, R3_thirteen_ref, R4_scores_nine, R4_scores_thirteen,
R4_scores_noref_nine, R4_nine_896, R4_twofield_thirteen and R5_nine_ref24 are at effort medium, and
R4_sonnet_high_nine and R4_sonnet_high_thirteen at effort high. The set-ups under check are every set-up without
--items, and the set-ups the items file names with it. The check reads their inputs before it calls the API. It loads
the key and prints only its length. It lists the models with the Models API and states, for the model of the set-ups under check, whether it is
available to this harness. That means listed, not retired, and reported by the Models API with every capability the
requests need, which are batches, image input, effort, each effort level of the set-ups under check, adaptive thinking
(the request sends no thinking parameter) and a max_tokens of at least 16,000. A capability the API does not report
fails the check. It then counts input tokens with the token-counting endpoint, and prints each count with the input
cost and the worst case per read at batch prices.

Without --items it counts the exact request of each set-up without evidence, built by reader_api.build_request() on
synthetic square PNGs of the set-up's image_px, a pair for S_sonnet and one for every other set-up (896 by 896 for the
T1 set-ups and R4_nine_896, 224 by 224 for the T4 set-ups). It reads the prompts of every set-up, so it needs
READ_PROMPT.md, t4/T4_READ_PROMPT.md and round3/stronger_reader/free/R4_READ_PROMPT.md. A set-up with evidence has a
request that differs by item, so it is not counted, and the check says that its count needs an items file.

With --items it builds the plan of the items file offline, as the dry run does (reader_api.read_inputs()), and counts,
for each set-up the file names, the request of that set-up's first read in file order, rebuilt by
reader_api.request_of() and checked against the plan's request_sha256. It prints the item id, the request_sha256, the
counted input tokens, the input cost per read and the worst case. These counts serve the margin gate of R3_CONTRACT.md
section 9, G7. The paid run counts its requests itself before it submits them. The check writes no file and records
no step.

Neither endpoint bills message usage. Transient failures are retried as reader_api.py retries its control calls.
check() redacts every line it passes to its say function, so a caller gets only lines redacted of the key, and the exit
status is 0 only if every check passes. Every function here is an entry point (reader_api.entry_point()), so every
exception it lets out carries only messages, arguments and notes redacted of the key, its chained causes and contexts
included.
"""
import struct
import sys
import time
import traceback
import zlib
from pathlib import Path

import reader_api as ra


@ra.entry_point
def capabilities(efforts):
    """The capabilities a model needs for set-ups at efforts, as (label, path) pairs: batches, image input, effort,
    each effort level of efforts in order, and adaptive thinking."""
    return (("batches", ("batch",)), ("image input", ("image_input",)), ("effort", ("effort",)),
            *((f"effort {e}", ("effort", e)) for e in efforts), ("adaptive thinking", ("thinking", "types", "adaptive")))


@ra.entry_point
def png(width, height, seed=0):
    """An RGB PNG of width by height pixels in a fixed pattern, built with the standard library."""
    rows = b"".join(b"\x00" + bytes(v for x in range(width) for v in ((x + seed) & 255, (y * 3) & 255, (x ^ y) & 255))
                    for y in range(height))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return (ra.PNG_SIGNATURE + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


@ra.entry_point
def supported(obj, *names):
    """True or False from a capability path such as ("batch",), or None when the API does not report it."""
    for name in names:
        obj = getattr(obj, name, None)
        if obj is None:
            return None
    return getattr(obj, "supported", None)


@ra.entry_point
def model_check(info, efforts):
    """(passes, notes) for the model of set-ups at efforts, from its ModelInfo or None when it is not listed."""
    if info is None:
        return False, ["not listed"]
    if info.lifecycle == "retired":
        return False, ["retired"]
    notes, ok, caps = [info.lifecycle], True, getattr(info, "capabilities", None)
    for label, path in capabilities(efforts):
        s = None if caps is None else supported(caps, *path)
        notes.append(f"{label} {'not reported' if s is None else 'yes' if s else 'no'}")
        ok = ok and s is True
    max_tokens = getattr(info, "max_tokens", None)
    notes.append(f"max_tokens {max_tokens if max_tokens is not None else 'not reported'}")
    return ok and max_tokens is not None and max_tokens >= ra.MAX_TOKENS, notes


@ra.entry_point
def check(say, items=None):
    """Run the free checks and pass every line to say. The set-ups under check are every set-up, or, with items, an
    items file, the set-ups the file names. Each model of them is checked at each effort they use. The counts are of
    the set-ups without evidence on synthetic PNGs, or, with items, of the first read of each set-up the file names.
    Each line is redacted here, at this function's own output boundary, because a model id or an error message comes
    from the server."""
    say = ra.redacting(say)
    try:
        key = ra.load_key()
    except ra.KeyFileError as e:
        say(str(e))
        return 1
    say(f"The API key loaded, {len(key)} characters.")
    client = ra.make_client(key)
    del key
    try:
        if items is None:
            prompts, plan = ra.load_prompts(ra.SETUPS), None
            active = list(ra.SETUPS)
        else:
            prompts, plan = ra.read_inputs(items)
            active = ra.active_setups(plan["reads"])
        models = ra.control("models list", lambda: list(client.models.list(limit=1000)), time.time, time.sleep, say)
        say(f"The Models API lists {len(models)} models: {', '.join(m.id for m in models)}.")
        ok = True
        for model in dict.fromkeys(ra.SETUPS[name].model for name in active):
            efforts = tuple(dict.fromkeys(ra.SETUPS[name].effort for name in active if ra.SETUPS[name].model == model))
            passes, notes = model_check(next((m for m in models if m.id == model), None), efforts)
            say(f"{model} is {'available' if passes else 'NOT available'} ({', '.join(notes)}).")
            ok = ok and passes
        if items is None:
            cases = []
            for name, spec in ra.SETUPS.items():
                if spec.evidence:
                    say(f"{name} has evidence, so its requests differ by item, and its count needs an items file "
                        f"(check_api.py --items ITEMS.jsonl).")
                    continue
                px = spec.image_px
                field, context = png(px, px, 0), png(px, px, 7) if spec.context else None
                images = f"two {px} by {px} PNGs" if spec.context else f"one {px} by {px} PNG"
                cases.append((name, ra.build_request(name, prompts[name], field, context), f"on {images},"))
        else:
            cases = []
            for name in active:
                r = next(r for r in plan["reads"] if r["setup"] == name)
                req = ra.request_of(r, prompts, Path(plan["items_file"]).parent)
                if ra.sha256(ra.request_json(req)) != r["request_sha256"]:
                    raise ra.InputError(f"The request of item {r['item_id']} differs from the one its plan holds, so "
                                        f"its inputs changed while the check ran.")
                cases.append((name, req, f"on the request of its first read, item {r['item_id']}, request_sha256 "
                                         f"{r['request_sha256']},"))
        for name, req, what in cases:
            spec = ra.SETUPS[name]
            n = ra.control("token count", lambda: client.messages.count_tokens(**ra.count_params(req)).input_tokens,
                           time.time, time.sleep, say)
            say(f"{name} ({spec.model}, effort {spec.effort}) has {n} input tokens {what} so its input costs "
                f"{ra.usd(ra.call_cost(spec.model, n, 0), 6)} USD per read at batch prices, and its worst case is "
                f"{ra.usd(ra.worst_case(spec.model, n), 4)} USD.")
    except ra.StepStop as e:
        say(str(e).replace("The step stopped", "The check stopped"))
        return 1
    say("Every check passed." if ok else "A check failed.")
    return 0 if ok else 1


@ra.entry_point
def main(argv=None):
    p = ra.Parser(prog="check_api.py", allow_abbrev=False, description=(
        "Free checks of the key, the model and the token counts before any paid call. Without --items it counts every "
        "set-up without evidence on synthetic PNGs. With --items it counts the request of the first read of each "
        "set-up the items file names, the set-ups with evidence included, built as the step builds it. It checks the "
        "model of the set-ups under check at each of their efforts, medium and high. It takes no model and no effort, "
        "writes no file, and neither endpoint bills message usage."))
    p.add_argument("--items", type=Path, default=None,
                   help="an items file whose first read of each set-up is counted, built offline as the dry run does")
    a = p.parse_args(argv)
    try:
        return check(ra.redacting(ra.print_line), a.items)
    except ra.ReaderError as e:
        print(e, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("The check was interrupted.", file=sys.stderr)
        return 130
    except Exception:
        print(ra.redact(traceback.format_exc()), file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
