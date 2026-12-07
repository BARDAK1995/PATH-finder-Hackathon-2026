"""Send the PATHfinder round-2 reads through the Anthropic Message Batches API (API_READ_AMENDMENT.md, sections 3 to 9).

Usage, with the Python 3.12 of <WORK>\\venv:
  python reader_api.py run --items ITEMS.jsonl --run-dir DIR --cap-usd X [--max-inflight N] [--dry-run]
  python reader_api.py status --run-dir DIR
  python reader_api.py reopen --run-dir DIR --reason TEXT [--cap-usd X]
  python reader_api.py resolve --run-dir DIR --submission N --batch ID --reason TEXT

The free check before a paid step is check_api.py. With --items ITEMS.jsonl it counts the request of the first read of
each set-up of an items file, built as the step builds it, which is the count a set-up with evidence needs, since its
requests differ by item (R3_CONTRACT.md section 4.1.8).

Set-ups (section 3, T4_CONTRACT.md section 3.7, round3/reader_recall/R3_CONTRACT.md section 4, and
round3/stronger_reader/R4_CONTRACT.md section 6, and model_ladder/REFS24_BRIEF.md). SETUPS holds fourteen set-ups, all
claude-sonnet-5-5, each with its
own effort. S_sonnet (the field and its context) and S_sonnet_field (the field alone) are the two the owner ruled for
T1, and their prompts are the two blocks of READ_PROMPT.md, which map by role (section 3.1). The first block, the
context prompt, belongs to S_sonnet, and the second, the field-only prompt, to S_sonnet_field. T4_nine and T4_thirteen
(one image each) are the reads of T4, and their prompts are the two blocks of t4/T4_READ_PROMPT.md, the first for
T4_nine and the second for T4_thirteen. R3_nine_ref and R3_thirteen_ref are the reads of round 3's evidence arm, T4's
request with the item's evidence between the image and the prompt, and they share T4's blocks, R3_nine_ref block 0
with T4_nine and R3_thirteen_ref block 1 with T4_thirteen. These six are at effort medium. The seven set-ups of R4
follow. R4_sonnet_high_nine and R4_sonnet_high_thirteen are R3_nine_ref and R3_thirteen_ref at effort high.
R4_scores_nine and R4_scores_thirteen, at effort medium, have the fields of R3_nine_ref and R3_thirteen_ref, and their
evidence files end with the score block. R4_scores_noref_nine, at effort medium, has an evidence file that holds the
score block alone. R4_nine_896, at effort medium, is T4_nine with no evidence, on an 896 by 896 field image. These six
use T4's blocks, block 0 for the nine-class set-ups and block 1 for the thirteen-class ones. R4_twofield_thirteen, at
effort medium and with evidence, has the one block of round3/stronger_reader/free/R4_READ_PROMPT.md and the parser
parse_two_field(), and its reads record tissue, lesion and reason. R5_nine_ref24, the set-up of build 10, has the
fields of R3_nine_ref, and its evidence files hold 24 reference tiles, twelve ranked by CONCH and twelve by MUSK
similarity, with no score block. Set-ups with equal fields are distinct entries, so
that the dry run, the count, status and the step's identity name each one. No command takes a model or an effort.
build_request() takes both from the set-up, so no other request can be built. Each set-up names its model and effort,
whether it shows a context image and whether it has evidence, its prompt file, the index of its block in that file, its
parser, the parsed fields its reads record, and the side of the synthetic PNG on which check_api.py counts its tokens. A
block's text is the lines strictly between its BEGIN and END lines, joined by line feeds. A prompt file is read as
bytes, and a copy that holds a carriage return is refused. Every set-up registered on a prompt file must name one of
its blocks, and every block must be the block of at least one of them. The items file names the active set-ups of a
step, and only their prompt files are read (load_prompts()).

Items. One JSON object per line with exactly the keys item_id, setup, field_png and context_png, and for a set-up with
evidence also the key evidence. item_id is a unique non-empty string and setup a key of SETUPS. S_sonnet needs a
context_png, and every other set-up has null. evidence is the relative path of the evidence file, a UTF-8 JSON list of
blocks in send order, each {"text": <string>} or {"png": <path>} (read_evidence()). A relative path, in the items file
and in an evidence file alike, is read against the folder of the items file, and every image must be a PNG. A first
run checks every input before it touches the run folder, so a malformed file stops it there. --dry-run builds every
request and writes the templates of the active set-ups and a batch plan (dry_run.json), with no key and no network.

Request (section 4). One user message holds the field image, then the context image (S_sonnet only), then the
evidence blocks in file order (the set-ups with evidence only), then the set-up's prompt text. Images are base64
without line breaks, media type image/png, and the field image is sent as its file holds it, at any size. The request
sets model, max_tokens (16,000), messages and output_config.effort, the model and the effort of its set-up, and nothing
else, so it has no thinking field. Every call of a read sends the identical request. Every request is built by one
function, request_of(), from the read's files. Its SHA-256, which covers the evidence, is recorded when the step begins
and checked whenever the request is rebuilt.

The one rule. The journal is the step's one record, and the API is the only other source. The reader writes each fact
to the journal when it learns it, and a restart decides everything from the journal and the API alone. Every other
file is an input, needed only to send something new, or an output derived from the journal. calls.jsonl holds the
API's answer to each call of the journal's submissions, so a call it lacks is in flight, with its worst case reserved,
and is collected again from the API. A restart takes the run folder's lock and loads the journal before it reads any
input. It collects and records without its inputs, and it reads the items file, the prompts and the images only to
build a new request (Step.prompts(), Step.request()). A missing or changed input stops the step with a text that names
it, and collection goes on.

Outcomes (section 5). A call is answered when its batch result is succeeded. An answered call is a valid read when its
stop reason is end_turn and its answer, the text of its text blocks joined in order, parses under its set-up's parser,
parse_answer() for the T1 set-ups as READ_PROMPT.md states, parse_class() for the T4 and R3 set-ups and the R4
set-ups that answer a class as T4_CONTRACT.md section 3.5 states, and parse_two_field() for R4_twofield_thirteen as
R4_CONTRACT.md section 6.3 states. Thinking and redacted thinking blocks are not text, so they are not part of the
answer. parse_answer() parses numbers as decimals and range-checks them exactly before they become floats. Any other
answered call is a failed attempt. A read ends with its first valid read or its third failed
attempt. A result that errored with rate_limit_error, overloaded_error, api_error or timeout_error, or that expired or
was canceled, is not answered. It is no attempt, and the read is sent again after a wait of 60 s that doubles up to
30 min. A read with 8 calls in a row not answered, counted since its last answered call, stops the step. Any other
errored result, an error type the reader does not know included, is a rejection, a harness or account error, and it
stops the step.

Control calls. Batch create, retrieve, results and list, token counting and the Models API run with the SDK's own
retries off (max_retries=0), because the Batches API takes no idempotency key and an internal retry of a create could
make a second batch. The client follows no redirect (make_client()), and every HTTP request the step makes is its own
control call. Create, retrieve and token counting are one request each. The SDK's results() retrieves the batch before
it streams the results, so the reader streams the results_url of the batch it has already retrieved or listed, in one
request (results()). Iterating the SDK's list() reads every page of the account in one call, so the reader reads one
page per control call, with the API's after_id, has_more and last_id (Step.reconcile()). classify_exception()
decides by the error type, and a non-null type the reader does not know is a rejection. Only an answer with no type is
classified by its status, where 408, 409, 429 and 500 to 599 are transient and every other status rejects, a redirect
included. A control call that fails transiently is tried again after 2 s, doubling up to 60 s, for up to 30 minutes in
all (Retry). A rejected one, or one that kept failing, stops the step.

Creations (section 5.6). Each batch create is its own submission, journalled before it is sent. Its outcome is one
more event of the journal, which also holds the stop the outcome causes, if any. A creation made no batch
(made_no_batch()) only after a refusal that shared/error-codes.md lists, a rate limit or a rejection, or after a
connection that was never established, which the SDK raises from httpx2.ConnectError or httpx2.ConnectTimeout, since
then no byte of the request left the machine. Its submission is closed. After a rate limit or a connection never made,
its reads go again under a new submission after a wait, within the budget of a control call, and a rejection stops
the step. Any other failure, a server error, an overload, a timeout, a connection lost after it was made, an answer
the reader does not know or a crash, leaves the creation unresolved, and an answer the reader does not know also stops
the step. No API answer proves that a batch does not exist, so an unresolved creation is never released and never
sent again. Its reads stay in flight, and their worst case stays reserved, until a batch is matched to it.
reconcile() matches a listed batch that has ended when every custom id of its results carries the run folder's
namespace and they are exactly the creation's (matches()). The reader waits for that batch until UNRESOLVED_WAIT_S,
25 hours, after the creation was journalled, because a batch that exists ends within 24 hours, and no other batch
extends the wait. Then one journal event ends the wait and stops the step, naming the creation. Its reads end without
a valid read, with the reason creation unresolved, so ruling 5 section 2.12 governs them, and their worst case stays
reserved. The end of the wait asserts nothing about the batch. Each wait ends on its own clock. end_due_waits() runs
before every call the step makes to the API, each page of the list included, and so before any collection work of a
pass, and at the end of each pass, so no call delays a wait by more than the call in progress. A failure to collect
one batch is journalled as a stop when it is recognized, before the next call, and keeps none of the pass's other work
from running, the other batches, the list, an adoption and the end of a due wait included. A batch matched on a page
already read is adopted even when a later page fails. Every later run still lists the batches and
adopts the batch if it is listed, and its answers then become the reads' answers. The resolve command records a batch
that the owner found in the Anthropic Console, which the reader retrieves and adopts under the same rule.

Stops (section 5.7). A stop lives in the record of what caused it, the line of a call in calls.jsonl, the outcome of
a creation in journal.jsonl, or a stop event in journal.jsonl, and the step's stops are derived from these records. A
stop survives every restart. Every stop puts the step in collection only. It submits nothing, polls and collects the
batches in flight, the batches of unresolved creations included, and then exits. Only a failure of the collection
itself ends the process earlier, at the end of its pass, and it is a stop with its reason, journalled when it is
recognized. A restart collects again.
Only the reopen command, which records the owner's reason as its own event in the journal, lets the step submit
again, and stops count from the last reopen.

Cost and cap (section 6). A call costs its reported input and output tokens at PRICES, halved for batches, in exact
decimals. A read's worst case is its counted input tokens plus 16,000 output tokens at batch prices. Input tokens are
counted once per token key (token_key()), with the token-counting endpoint, on the request of an open read, before a
submission needs them, and kept in tokens.json. The key is the set-up and the image sizes, or for a set-up with
evidence the request SHA-256, so each distinct evidence request is counted once and the reads that repeat it share
the count. Each submit event records the count of each of its reads, the count its worst case rests on. The
reserve of a request in flight and the check of its answer take that count from the journal, never from tokens.json,
so a count missing from tokens.json is counted again before the next submission only. A batch is
created only if the spend so far, plus the worst case of every request in flight (unresolved ones included), plus the
worst case of the new batch stays within the cap. The cap therefore holds as long as the API bills no more input tokens
than it counts. Every answer is checked against its worst case and for cache tokens, and the first that breaks the
check stops the step, so an overshoot is at most the excess input tokens of the requests in flight. When no open read
fits and nothing is in flight, the step stops. The cap belongs to the step (step_cap()). The journal's first line
records the cap of the step's first run, and a later run with another --cap-usd refuses to start. Only a reopen
changes it. The reopen
event records the cap in force after it, and a cap below the spend already committed, the spend so far plus the
worst case still reserved, is refused. A step whose spend after collection is above its cap stops, so it never
finishes with exit status 0. A batch holds at most 200,000,000 bytes of request JSON as the SDK serializes it, under
the API's limit of 256 MB.

Credentials (section 7). load_key() reads only %USERPROFILE%\\.pathfinder\\anthropic_api_key. make_client() removes
ANTHROPIC_AUTH_TOKEN, ANTHROPIC_LOG and ANTHROPIC_CUSTOM_HEADERS from the environment and passes the key, the base URL
and an HTTP client that follows no redirect explicitly. ANTHROPIC_LOG is also removed before the SDK is imported, and
the SDK and HTTP loggers are silenced when this module is imported. Every text the reader prints, writes or raises
passes through redact(), which removes every sk-ant- key and the body of every key this process loaded. Every public
function that takes a say function redacts it at its own boundary, and Step redacts its say when it is built. Every
exception that a public entry point lets out (entry_point()) carries only messages, arguments and notes redacted so,
through all its chained causes and contexts, whatever their types (scrubbed()). An interrupt and an exit keep their
type and their exit semantics. The guarantee covers every exception the reader raises and every exception the reader
chains to one. It does not cover an exception that a caller is handling when it calls an entry point. Python makes
that exception the context of whatever is raised while it is handled, and the reader neither made it nor can detach it.

Records (section 8), in the run folder. runner.lock carries the runner's exclusive operating-system lock, taken before
any state is read and released by the system when the process ends. journal.jsonl is the step's record. Its first line
records the step, which is its namespace (32 random hexadecimal digits that begin every custom id of the folder), its
cap, its identity (items file SHA-256, max_tokens, and each active set-up's model, effort and prompt SHA-256) and
every read with its image paths and sizes, its evidence path if it has evidence, request size and request SHA-256.
The journal is born with that line, written and flushed to disk before any other state of the step (begin_step()).
After it the journal logs process starts, submissions with the counted input tokens of each read, the outcome of each
creation, the end of the wait for each unresolved creation, the owner's resolutions, stops and reopens. Every command
refuses with exit status 2, before it writes anything, a run folder that holds a file of a step (STEP_FILES) but no
journal, and a journal whose first line is not that record (load_journal()). Losing the whole run folder is outside
this guarantee, and the workspace spend limit of amendment section 6.5 is the guard outside it.
templates/<set-up>.json holds each active set-up's request with the image data and the evidence blocks left out.
tokens.json holds the input tokens counted before a submission, by token key. calls.jsonl has one line per call.
reads.jsonl has one line per read that has ended, with the parsed fields of its set-up, derived from calls.jsonl and
journal.jsonl and written whole, so a read that ended as creation unresolved takes the answers of its batch once the
batch is adopted. ledger.json is the step's ledger. STOPPED.txt states why a stopped step stopped, and
DONE.txt marks a step that its last run found finished. Records are ASCII-escaped JSON, so every string, a lone
surrogate included, is written and read back unchanged. A custom id is <namespace>-s<submission>-i<read index>, for
example 5d0c2f9e7a3b41e8a6f1c09b2d4e7f13-s00012-i00345, which meets the Batches API rule ^[a-zA-Z0-9_-]{1,64}$.
Every line of journal.jsonl and calls.jsonl after the journal's first is flushed to disk before the next action, a line
cut short by a crash is dropped on restart, and a result is recorded once, by custom id. Every other file the reader
writes in the run folder goes to a temporary file that is flushed to disk before it is renamed into place
(write_bytes()), and so before any record that relies on it. On POSIX the folder is flushed too, which Windows cannot
do. The API keeps a batch's results for 29 days after its creation, so a step must be collected within that time.
"""
import argparse
import base64
import contextlib
import dataclasses
import errno
import functools
import hashlib
import json
import logging
import os
import re
import secrets
import sys
import time
import traceback
import types
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

os.environ.pop("ANTHROPIC_LOG", None)     # the SDK reads it once, when it is imported
import anthropic
# The decoder the SDK's results() casts a results stream to, for the one request of results()
from anthropic._decoders.jsonl import JSONLDecoder
from anthropic.types.messages import MessageBatchIndividualResponse
# httpx2 is the SDK's own HTTP layer. Its errors reach the caller unwrapped while batch results stream.
import httpx2

if os.name == "nt":
    import msvcrt
else:
    import fcntl

HERE = Path(__file__).resolve().parent
KEY_PATH = Path.home() / ".pathfinder" / "anthropic_api_key"
BASE_URL = "https://api.anthropic.com"
SCRUBBED_ENV = ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_LOG", "ANTHROPIC_CUSTOM_HEADERS")
SDK_MAX_RETRIES = 0
MODEL, EFFORT, MAX_TOKENS = "claude-sonnet-5-5", "medium", 16_000
ATTEMPTS, UNANSWERED_STOP = 3, 8
WAIT_S, WAIT_MAX_S = 60, 1800
CONTROL_BUDGET_S, CONTROL_WAIT_S, CONTROL_WAIT_MAX_S = 1800, 2, 60
POLL_S, EXPIRY_SLACK_S = 60, 3600
# The wait for the batch of an unresolved creation, from the creation's journal time. A batch that exists ends within
# 24 hours of its creation (amendment section 5.6).
UNRESOLVED_WAIT_S = 25 * 3600
RESULTS_KEPT_S = 29 * 86400     # how long the API keeps a batch's results after its creation
BATCH_BYTES_MAX, BATCH_REQUESTS_MAX, LIST_PAGE = 200_000_000, 100_000, 1000
BODY_OVERHEAD, ENTRY_OVERHEAD = len('{"requests":[]}'), len('{"custom_id":"","params":}')
BEGIN, END = "----- BEGIN -----", "----- END -----"
CUSTOM_ID_RULE = re.compile(r"[a-zA-Z0-9_-]{1,64}")
KEY_RULE = re.compile(rb"sk-ant-[A-Za-z0-9_-]{1,500}")
KEY_PATTERN = re.compile(r"sk-ant-[A-Za-z0-9_-]*")
REDACTED, SECRET_MIN = "<redacted key>", 16
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
ITEM_KEYS = ("item_id", "setup", "field_png", "context_png")
EVIDENCE_LEFT_OUT = "<the blocks of the item's evidence file, in file order, left out>"     # in a template
LOCK_FILE, JOURNAL = "runner.lock", "journal.jsonl"
# The files of a step besides its journal, each written only after the journal's first line
STEP_FILES = ("calls.jsonl", "reads.jsonl", "tokens.json", "ledger.json", "STOPPED.txt", "DONE.txt")
STEP_KEYS = {"event", "namespace", "cap_usd", "identity", "items_file", "reads", "t"}     # the journal's first line
NAMESPACE_RULE = re.compile(r"[0-9a-f]{32}")
QUIET_LOGGERS = ("anthropic", "httpx2", "httpcore2")


@dataclasses.dataclass(frozen=True)
class Setup:
    model: str
    effort: str
    context: bool       # the read shows the context image after the field
    evidence: bool      # the read shows the blocks of its item's evidence file before the prompt
    prompt_file: Path   # the file that holds its prompt
    block: int          # the index of its prompt block in that file, counted from 0 in file order
    parse: object       # turns an answer text into the parsed fields, else raises ParseError
    fields: tuple       # the names of the parsed fields that reads.jsonl records
    image_px: int       # the side of the synthetic square PNG on which check_api.py counts its input tokens


# The table of set-ups, SETUPS, follows the parsers it names (set-ups).
# USD per million tokens (input, output), Anthropic model table cached 2026-10-06 (amendment section 6.1)
PRICES = types.MappingProxyType({MODEL: (Decimal("2"), Decimal("10"))})
BATCH_DISCOUNT = Decimal("0.5")

ANSWERED, UNANSWERED, REJECTED = "answered", "unanswered", "rejected"
VALID, FAILED = "valid", "failed"
# Why a read ended without a valid read
THREE_FAILED, CREATION_UNRESOLVED = "three failed attempts", "creation unresolved"
CREATED, NOT_CREATED, UNRESOLVED = "created", "not_created", "unresolved"
UNANSWERED_TYPES = frozenset({"rate_limit_error", "overloaded_error", "api_error", "timeout_error"})
# The refusals of shared/error-codes.md (lines 7 to 15), the answers that make no batch
REFUSAL_TYPES = frozenset({"invalid_request_error", "authentication_error", "billing_error", "permission_error",
                           "not_found_error", "request_too_large", "rate_limit_error"})
REFUSAL_STATUSES = frozenset({400, 401, 402, 403, 404, 413, 429})
# The statuses that make an answer with no error type transient: a timeout, a conflict, a rate limit and the server
# errors. Every other status rejects.
TRANSIENT_STATUSES = frozenset({408, 409, 429, *range(500, 600)})
# The transport errors that httpx2 raises before a connection exists, so before any byte of a request is sent
NEVER_CONNECTED = (httpx2.ConnectError, httpx2.ConnectTimeout)


# ----- redaction and logging -------------------------------------------------------------------------------------

_secrets = set()        # the bodies of the keys this process loaded


def redact(text):
    """text as a string, with every sk-ant- key and the body of every key this process loaded replaced by REDACTED."""
    text = KEY_PATTERN.sub(REDACTED, str(text))
    for secret in _secrets:
        text = text.replace(secret, REDACTED)
    return text


def redacting(say):
    """say, with every line redacted of the key."""
    return lambda text: say(redact(text))


def silence_loggers():
    """Silence the SDK's and the HTTP layer's loggers and all their child loggers, so that no handler configured
    elsewhere prints a request or a transport error. A child logger made later takes its level from its parent."""
    names = {n for n in list(logging.root.manager.loggerDict) if n.split(".")[0] in QUIET_LOGGERS}
    for name in names | set(QUIET_LOGGERS):
        logger = logging.getLogger(name)
        logger.disabled, logger.propagate = True, False
    for name in QUIET_LOGGERS:
        logging.getLogger(name).setLevel(logging.CRITICAL + 1)


silence_loggers()


class ReaderError(Exception):
    """An error of the reader. Its message is plain sentences, redacted of the key."""

    def __init__(self, message=""):
        super().__init__(redact(message))


class InputError(ReaderError):
    """A malformed items file, image, prompt file or run folder, found before any network call."""


class KeyFileError(ReaderError):
    """The key file is missing or malformed. The message never holds the key."""


class LockError(ReaderError):
    """Another process holds the run folder's lock."""


class StepStop(ReaderError):
    """Stops the step. The message is the reason."""


class IncompleteResults(ReaderError):
    """Batch results that arrived incomplete. They are fetched again."""


class ParseError(ValueError):
    """An answer that is not a valid read under its set-up's parser."""


class Redacted(Exception):
    """An exception from outside the reader, let out of an entry point in its place. Its message is the original's
    type, message and notes, redacted of the key."""


# The exceptions an entry point lets out as themselves. They are the reader's own, an interrupt and an exit, so an
# interrupt and an exit keep their type and their exit semantics.
KEPT_EXCEPTIONS = (ReaderError, Redacted, KeyboardInterrupt, SystemExit)


def _redacted_arg(arg):
    """An argument of an exception that keeps its type, redacted of the key. A number or None stays, because it holds
    no key and an exit code keeps its value, and anything else becomes its text, redacted."""
    return arg if arg is None or isinstance(arg, (int, float)) else redact(arg)


def scrubbed(exc, done=None):
    """exc as an entry point lets it out, with every message, argument and note redacted of the key. An exception of
    KEPT_EXCEPTIONS stays itself, and its arguments, its notes and the code of an exit are redacted in place. Any other
    exception, of any type, becomes a Redacted whose message is the original's type, message and notes, redacted, with
    the original's traceback. Every exception chained to it, as its cause or its context, is made so in turn, so no
    unredacted text stays reachable from what is let out."""
    done = {} if done is None else done
    if exc is None:
        return None
    if id(exc) in done:
        return done[id(exc)]
    if isinstance(exc, KEPT_EXCEPTIONS):
        out = exc
        out.args = tuple(_redacted_arg(a) for a in exc.args)
        if isinstance(exc, SystemExit):
            out.code = _redacted_arg(exc.code)      # the exit status, or the text Python prints before it exits 1
        notes = getattr(exc, "__notes__", None)
        if notes is not None:
            out.__notes__ = [redact(n) for n in notes] if isinstance(notes, list) else [redact(notes)]
    else:
        out = Redacted(redact("".join(traceback.format_exception_only(exc)).strip()))
        out.__traceback__ = exc.__traceback__
    done[id(exc)] = out
    suppress = exc.__suppress_context__     # setting __cause__ sets it, so it is kept and put back
    out.__cause__, out.__context__ = scrubbed(exc.__cause__, done), scrubbed(exc.__context__, done)
    out.__suppress_context__ = suppress
    return out


def entry_point(fn):
    """fn as a public entry point. Every exception it lets out, and every exception chained to it, carries only
    messages, arguments and notes redacted of the key (scrubbed())."""
    @functools.wraps(fn)
    def entry(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except BaseException as exc:
            out = scrubbed(exc)
        raise out       # outside the handler, so that Python chains no unredacted exception to it as its context
    return entry


# ----- prompts, images, requests ---------------------------------------------------------------------------------

def read_input(path, what):
    """The bytes of an input file, else InputError that names it."""
    try:
        return Path(path).read_bytes()
    except OSError as e:
        raise InputError(f"The {what} {path} cannot be read ({type(e).__name__}).") from None


def load_prompts(active):
    """The prompt text of each set-up named in active, as {name: text} in SETUPS order. Each distinct prompt file of
    those set-ups is read once, as bytes, and split into its blocks. Every set-up of SETUPS registered on the file must
    name a block of it, and every block must be the block of at least one of them, so several set-ups may share a
    block. A set-up's prompt is the block of its index. No other prompt file is read."""
    prompts = {}
    for path in dict.fromkeys(SETUPS[name].prompt_file for name in active):
        data = read_input(path, "prompt file")      # the bytes as frozen, since text mode would translate line ends
        if b"\r" in data:
            raise InputError(f"{path.name} holds a carriage return, so it is not the frozen file.")
        lines, blocks, i = data.decode("utf-8").split("\n"), [], 0
        while i < len(lines):
            if lines[i] == END:
                raise InputError(f"{path.name} has an END line at line {i + 1} with no BEGIN line before it.")
            if lines[i] == BEGIN:
                j = next((k for k in range(i + 1, len(lines)) if lines[k] in (BEGIN, END)), None)
                if j is None or lines[j] != END:
                    raise InputError(f"{path.name} has a BEGIN line at line {i + 1} with no END line after it.")
                blocks.append("\n".join(lines[i + 1:j]))
                i = j
            i += 1
        registered = [name for name, spec in SETUPS.items() if spec.prompt_file == path]
        for name in registered:
            if not 0 <= SETUPS[name].block < len(blocks):
                raise InputError(f"{path.name} holds {len(blocks)} prompt blocks, and set-up {name} needs block "
                                 f"{SETUPS[name].block}.")
        for k in range(len(blocks)):
            if not any(SETUPS[name].block == k for name in registered):
                raise InputError(f"{path.name} holds {len(blocks)} prompt blocks, and block {k} is the block of no "
                                 f"set-up registered on it.")
        prompts.update({name: blocks[SETUPS[name].block] for name in registered})
    return {name: prompts[name] for name in SETUPS if name in active}


def png_size(data):
    """(width, height) of PNG bytes, from the IHDR chunk. ValueError for anything that is not a PNG."""
    if len(data) < 24 or data[:8] != PNG_SIGNATURE or data[12:16] != b"IHDR":
        raise ValueError("not a PNG file")
    w, h = int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    if not (w and h):
        raise ValueError("a PNG with no pixels")
    return w, h


def image_block(png):
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                        "data": base64.b64encode(png).decode("ascii")}}


def build_request(setup, prompt, field_png, context_png=None, evidence=None):
    """The request of amendment section 4 for one read of a set-up, from the PNG bytes. It has exactly the keys model,
    max_tokens, messages and output_config. The model and the effort come from SETUPS alone. The content is the field
    image, the context image if the set-up shows one, the evidence blocks in their order if the set-up has evidence,
    a text as a text block and a (PNG bytes, size) pair as an image block, and then the prompt text."""
    if setup not in SETUPS:
        raise ValueError(f"there is no set-up {setup!r}")
    spec = SETUPS[setup]
    if spec.context != (context_png is not None):
        raise ValueError(f"set-up {setup} takes {'a' if spec.context else 'no'} context image")
    if spec.evidence != (evidence is not None):
        raise ValueError(f"set-up {setup} takes {'an' if spec.evidence else 'no'} evidence list")
    content = [image_block(field_png)] + ([image_block(context_png)] if spec.context else [])
    content += [{"type": "text", "text": b} if isinstance(b, str) else image_block(b[0]) for b in evidence or ()]
    content.append({"type": "text", "text": prompt})
    return {"model": spec.model, "max_tokens": MAX_TOKENS, "messages": [{"role": "user", "content": content}],
            "output_config": {"effort": spec.effort}}


def count_params(request):
    """The arguments of the token count for a request, which is the request without max_tokens."""
    return {k: v for k, v in request.items() if k != "max_tokens"}


def request_json(obj):
    """The JSON bytes of obj exactly as the SDK sends a request body (compact, UTF-8, no NaN)."""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def template(setup, prompt):
    """A set-up's request with the image data left out. For a set-up with evidence, one text block between the images
    and the prompt stands for the blocks of the item's evidence file."""
    spec = SETUPS[setup]
    req = build_request(setup, prompt, b"", b"" if spec.context else None,
                        [EVIDENCE_LEFT_OUT] if spec.evidence else None)
    names = ["field_png"] + (["context_png"] if spec.context else [])
    for block, name in zip(req["messages"][0]["content"], names):
        block["source"]["data"] = f"<base64 of the {name} file, left out>"
    return req


def write_templates(run_dir, prompts):
    """Write templates/<set-up>.json, the request of each set-up of prompts with the image data left out, from prompts
    that were read and checked. prompts holds the active set-ups of a step."""
    (Path(run_dir) / "templates").mkdir(exist_ok=True)
    for name, prompt in prompts.items():
        write_json(Path(run_dir) / "templates" / f"{name}.json", template(name, prompt))


# ----- answers and outcomes --------------------------------------------------------------------------------------

FENCE = re.compile(r"```[A-Za-z0-9_+.-]*[ \t]*\r?\n(.*)```", re.DOTALL)


def _no_constant(name):
    raise ParseError(f"the answer holds {name}, which is not a JSON number")


def _plain(value):
    """A parsed location or reason as it is recorded. A string or null stays, and any other value becomes its JSON."""
    return value if value is None or isinstance(value, str) else json.dumps(value, default=str, ensure_ascii=False)


def parse_answer(text):
    """{"p_lesion", "location", "reason"} from an answer that is valid under READ_PROMPT.md, else ParseError. The answer
    is parsed as JSON after stripping surrounding whitespace and a single enclosing code fence. It must be one object
    whose p_lesion appears once and is a number from 0 to 1. Its digits are read as a decimal and range-checked
    exactly, and only then made a float. A boolean, NaN or Infinity is not a number."""
    s = text.strip()
    m = FENCE.fullmatch(s)
    if m:
        s = m.group(1)
    objects = []

    def keep(pairs):
        objects.append(pairs)
        return dict(pairs)

    try:
        obj = json.loads(s, object_pairs_hook=keep, parse_float=Decimal, parse_constant=_no_constant)
    except ParseError:
        raise
    except (ValueError, ArithmeticError, RecursionError):      # ArithmeticError for an exponent no decimal can hold
        raise ParseError("the answer is not one JSON value") from None
    if not isinstance(obj, dict):
        raise ParseError("the answer is not a JSON object")
    names = [k for k, _ in objects[-1]]
    if names.count("p_lesion") != 1:
        raise ParseError("the answer has no p_lesion" if "p_lesion" not in names else "the answer repeats p_lesion")
    p = obj["p_lesion"]
    if isinstance(p, bool) or not isinstance(p, (int, Decimal)):
        raise ParseError("p_lesion is not a number")
    if not 0 <= p <= 1:
        raise ParseError("p_lesion is not between 0 and 1")
    return {"p_lesion": float(p), "location": _plain(obj.get("location")), "reason": _plain(obj.get("reason"))}


def json_objects(t):
    """Every balanced {...} substring of t, ignoring braces inside JSON strings, as (start, end, text). It is
    json_objects() of the deployed parser, AW/tool_arm_sonnet_r2/parse.py lines 15 to 36, unchanged
    (T4_CONTRACT.md section 3.5.4)."""
    out = []
    for i, ch in enumerate(t):
        if ch != "{":
            continue
        depth, ins, esc = 0, False, False
        for j in range(i, len(t)):
            c = t[j]
            if ins:
                esc, ins = (not esc and c == "\\"), (ins if (esc or c != '"') else False)
                continue
            if c == '"':
                ins = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    out.append((i, j, t[i:j + 1]))
                    break
    return out


def parse_class(codes):
    """The parser of a T4 set-up whose classes are codes (T4_CONTRACT.md section 3.5). It is parse() of the deployed
    parser, AW/tool_arm_sonnet_r2/parse.py lines 39 to 53, with the condition on p_tumour removed and codes in place of
    its nine codes. Every code fence token is deleted from the text. Among the balanced {...} substrings that parse as
    a JSON object whose class is a string equal to one of codes, the one with the greatest end position counts, and
    with equal end positions the outermost. The parser returns {"class", "reason"} of that object, else ParseError.
    A substring that json.loads cannot load, a number past Python's digit limit or a nesting past its recursion limit
    included, is not a JSON object and does not count."""
    codes = tuple(codes)

    def parse(text):
        t = re.sub(r"```(?:json)?", "", text)
        best = None
        for i, j, s in json_objects(t):
            try:
                o = json.loads(s)
            except (ValueError, RecursionError):
                continue
            if isinstance(o, dict) and isinstance(o.get("class"), str) and o["class"] in codes:
                if best is None or j > best[0] or (j == best[0] and i < best[1]):
                    best = (j, i, o)
        if best is None:
            raise ParseError("no JSON object whose class is one of the codes")
        return {"class": best[2]["class"], "reason": _plain(best[2].get("reason"))}

    return parse


def parse_two_field(tissue_codes, lesion_codes):
    """The parser of the two-field set-up (R4_CONTRACT.md section 6.3), with the structure of parse_class(). Every code
    fence token is deleted from the text. Among the balanced {...} substrings that parse as a JSON object whose tissue
    is a string equal to one of tissue_codes and whose lesion is a string equal to one of lesion_codes, the one with the
    greatest end position counts, and with equal end positions the outermost. An object with one field valid and the
    other missing or invalid is not a candidate. The parser returns {"tissue", "lesion", "reason"} of that object, else
    ParseError."""
    tissue_codes, lesion_codes = tuple(tissue_codes), tuple(lesion_codes)

    def parse(text):
        t = re.sub(r"```(?:json)?", "", text)
        best = None
        for i, j, s in json_objects(t):
            try:
                o = json.loads(s)
            except (ValueError, RecursionError):
                continue
            if (isinstance(o, dict) and isinstance(o.get("tissue"), str) and o["tissue"] in tissue_codes
                    and isinstance(o.get("lesion"), str) and o["lesion"] in lesion_codes):
                if best is None or j > best[0] or (j == best[0] and i < best[1]):
                    best = (j, i, o)
        if best is None:
            raise ParseError("no JSON object whose tissue and lesion are each one of their codes")
        return {"tissue": best[2]["tissue"], "lesion": best[2]["lesion"], "reason": _plain(best[2].get("reason"))}

    return parse


def answer_text(message):
    """The answer of an answered call, the text of its text blocks joined in order. Thinking blocks are not text."""
    return "".join(b.text for b in message.content if b.type == "text")


def judge(message, setup):
    """(outcome, parsed fields or None, why it failed or None) of an answered call of a set-up, parsed by the set-up's
    parser."""
    if message.stop_reason != "end_turn":
        return FAILED, None, f"stop_reason {message.stop_reason}"
    try:
        return VALID, SETUPS[setup].parse(answer_text(message)), None
    except ParseError as e:
        return FAILED, None, str(e)


def transient_type(error_type):
    """Whether an error type is one of the transient types the reader knows. A type that is not a string is not."""
    return isinstance(error_type, str) and error_type in UNANSWERED_TYPES


def classify_exception(exc):
    """UNANSWERED or REJECTED for an error of the API or the network, None for any other exception. A non-null error
    type decides, and a type the reader does not know rejects. Only an answer with no type is classified by its
    status, where TRANSIENT_STATUSES are transient and every other status rejects, a redirect and a status above 599
    included."""
    if isinstance(exc, anthropic.APIStatusError):
        if exc.type is not None:
            return UNANSWERED if transient_type(exc.type) else REJECTED
        return UNANSWERED if exc.status_code in TRANSIENT_STATUSES else REJECTED
    if isinstance(exc, (anthropic.APIConnectionError, httpx2.RequestError)):
        return UNANSWERED
    return None


def made_no_batch(exc):
    """Whether a failed batch create made no batch. That holds after a refusal of shared/error-codes.md, a rate limit
    or a rejection, which the error type decides, or the status when the answer has no type. It also holds after a
    connection that was never established, which the SDK raises as APIConnectionError, or its subclass
    APITimeoutError, from httpx2.ConnectError or httpx2.ConnectTimeout, since then no byte of the request left the
    machine. Any other failure may have made the batch."""
    if isinstance(exc, anthropic.APIStatusError):
        if exc.type is not None:
            return isinstance(exc.type, str) and exc.type in REFUSAL_TYPES
        return exc.status_code in REFUSAL_STATUSES
    return isinstance(exc, anthropic.APIConnectionError) and isinstance(exc.__cause__, NEVER_CONNECTED)


def result_error(result):
    """(error type, message) of an errored batch result, else (None, None)."""
    err = getattr(getattr(result, "error", None), "error", None)
    return getattr(err, "type", None), getattr(err, "message", None)


def classify_result(result):
    """ANSWERED, UNANSWERED or REJECTED for one batch result. An errored result is classified by its error type, and
    a type the reader does not know or an unknown result type rejects, so the step stops rather than guess."""
    if result.type == "succeeded":
        return ANSWERED
    if result.type in ("canceled", "expired"):
        return UNANSWERED
    if result.type == "errored" and transient_type(result_error(result)[0]):
        return UNANSWERED
    return REJECTED


def _cut(text, n=300):
    """text redacted of the key, then cut, so that no part of a key survives the cut."""
    return redact(text)[:n]


def describe(exc):
    """A short description of an API or network error, redacted of the key."""
    if isinstance(exc, anthropic.APIStatusError):
        body = exc.body if isinstance(exc.body, dict) else {}
        error = body.get("error") if isinstance(body.get("error"), dict) else {}
        message = error.get("message")
        return f"HTTP {exc.status_code} {exc.type or 'with no error type'}" + (f" ({_cut(message)})" if message else "")
    if isinstance(exc, IncompleteResults):
        return "results that arrived incomplete"
    cause = exc.__cause__ if isinstance(exc, anthropic.APIConnectionError) else None
    detail = f"{type(cause).__name__}, {cause}" if cause is not None else str(exc)
    return type(exc).__name__ + (f" ({_cut(detail)})" if detail else "")


# ----- set-ups ---------------------------------------------------------------------------------------------------

# The classes of the T4 reads, in the order of the class files (T4_CONTRACT.md sections 1.1 and 1.2)
CODES_NINE = ("ADI", "BACK", "DEB", "LYM", "MUC", "MUS", "NORM", "STR", "TUM")
CODES_THIRTEEN = CODES_NINE + ("HP", "SSL", "LGA", "HGD")
# The lesion field of the two-field answer (R4_CONTRACT.md sections 5.3.5 and 6.2), TUM meaning carcinoma
CODES_LESION = ("NONE", "HP", "SSL", "LGA", "HGD", "TUM")
T4_PROMPT = HERE.parent / "t4" / "T4_READ_PROMPT.md"
R4_PROMPT = HERE.parent.parent / "round3" / "stronger_reader" / "free" / "R4_READ_PROMPT.md"
SETUPS = types.MappingProxyType({
    "S_sonnet": Setup(MODEL, EFFORT, True, False, HERE.parent / "READ_PROMPT.md", 0, parse_answer,
                      ("p_lesion", "location", "reason"), 896),
    "S_sonnet_field": Setup(MODEL, EFFORT, False, False, HERE.parent / "READ_PROMPT.md", 1, parse_answer,
                            ("p_lesion", "location", "reason"), 896),
    "T4_nine": Setup(MODEL, EFFORT, False, False, HERE.parent / "t4" / "T4_READ_PROMPT.md", 0,
                     parse_class(CODES_NINE), ("class", "reason"), 224),
    "T4_thirteen": Setup(MODEL, EFFORT, False, False, HERE.parent / "t4" / "T4_READ_PROMPT.md", 1,
                         parse_class(CODES_THIRTEEN), ("class", "reason"), 224),
    "R3_nine_ref": Setup(MODEL, EFFORT, False, True, HERE.parent / "t4" / "T4_READ_PROMPT.md", 0,
                         parse_class(CODES_NINE), ("class", "reason"), 224),
    "R3_thirteen_ref": Setup(MODEL, EFFORT, False, True, HERE.parent / "t4" / "T4_READ_PROMPT.md", 1,
                             parse_class(CODES_THIRTEEN), ("class", "reason"), 224),
    # The set-ups of R4_CONTRACT.md section 6.2, its table in order
    "R4_sonnet_high_nine": Setup(MODEL, "high", False, True, T4_PROMPT, 0, parse_class(CODES_NINE),
                                 ("class", "reason"), 224),
    "R4_sonnet_high_thirteen": Setup(MODEL, "high", False, True, T4_PROMPT, 1, parse_class(CODES_THIRTEEN),
                                     ("class", "reason"), 224),
    "R4_scores_nine": Setup(MODEL, EFFORT, False, True, T4_PROMPT, 0, parse_class(CODES_NINE), ("class", "reason"), 224),
    "R4_scores_thirteen": Setup(MODEL, EFFORT, False, True, T4_PROMPT, 1, parse_class(CODES_THIRTEEN),
                                ("class", "reason"), 224),
    "R4_scores_noref_nine": Setup(MODEL, EFFORT, False, True, T4_PROMPT, 0, parse_class(CODES_NINE),
                                  ("class", "reason"), 224),
    "R4_nine_896": Setup(MODEL, EFFORT, False, False, T4_PROMPT, 0, parse_class(CODES_NINE), ("class", "reason"), 896),
    "R4_twofield_thirteen": Setup(MODEL, EFFORT, False, True, R4_PROMPT, 0, parse_two_field(CODES_NINE, CODES_LESION),
                                  ("tissue", "lesion", "reason"), 224),
    # The set-up of model_ladder/REFS24_BRIEF.md: R3_nine_ref's fields, whose evidence files hold 24 references
    "R5_nine_ref24": Setup(MODEL, EFFORT, False, True, T4_PROMPT, 0, parse_class(CODES_NINE), ("class", "reason"), 224)})


# ----- cost ------------------------------------------------------------------------------------------------------

def call_cost(model, input_tokens, output_tokens, batch=True):
    """Cost in USD (Decimal) of a call's input and output tokens at PRICES, halved for a batch."""
    p_in, p_out = PRICES[model]
    cost = (Decimal(input_tokens) * p_in + Decimal(output_tokens) * p_out) / Decimal(1_000_000)
    return cost * BATCH_DISCOUNT if batch else cost


def worst_case(model, counted_input_tokens):
    """A batch request's worst case, its counted input tokens plus max_tokens output tokens."""
    return call_cost(model, counted_input_tokens, MAX_TOKENS, batch=True)


def usage_within(usage, counted_input_tokens):
    """Whether an answered call's usage lies inside the worst case reserved for it, with no cache tokens."""
    return (usage.get("input_tokens", 0) <= counted_input_tokens and usage.get("output_tokens", 0) <= MAX_TOKENS
            and not usage.get("cache_creation_input_tokens") and not usage.get("cache_read_input_tokens"))


def money(x):
    """An exact decimal amount as a string, for the records."""
    return format(x, "f")


def usd(x, places=2):
    return "unknown" if x is None else f"{x:.{places}f}"


# ----- credentials -----------------------------------------------------------------------------------------------

@entry_point
def load_key(path=None):
    """The API key from the key file (KEY_PATH unless a path is given). Nothing else is read. The key's body is
    registered with redact()."""
    path = Path(path or KEY_PATH)
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        raise KeyFileError(f"There is no API key file at {path}. Run store_api_key.ps1 to store the key.") from None
    except OSError:
        raise KeyFileError(f"The API key file at {path} cannot be read. Run store_api_key.ps1 to store the key again.") from None
    if not KEY_RULE.fullmatch(data):
        raise KeyFileError(f"The API key file at {path} is malformed. Run store_api_key.ps1 to store the key again.")
    key = data.decode("ascii")
    if len(key) - len("sk-ant-") >= SECRET_MIN:
        _secrets.add(key[len("sk-ant-"):])
    return key


def make_client(key):
    """An SDK client for the key, with the base URL explicit, the SDK's retries off and no redirect followed. The SDK's
    default HTTP client follows redirects, so one call could send its request to a second address. This client keeps
    the SDK's other defaults and follows none, so a call is one request, and a connection that failed belongs to that
    request (amendment section 5.6). A redirect answer is a status error with no error type, which rejects, and a
    creation answered with one stays unresolved."""
    for name in SCRUBBED_ENV:
        os.environ.pop(name, None)
    return anthropic.Anthropic(api_key=key, base_url=BASE_URL, max_retries=SDK_MAX_RETRIES,
                               http_client=anthropic.DefaultHttpxClient(follow_redirects=False))


# ----- files, the lock and the namespace -------------------------------------------------------------------------

def sync_folder(folder):
    """Flush a folder's entries to disk, so that a file renamed or made in it survives a power loss. Windows cannot
    open a folder to flush it, so there the entries rest on the file system (review 3, divergence 4)."""
    if os.name != "nt":
        fd = os.open(folder, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def write_bytes(path, data):
    """Replace a file with data, durably. The data goes to a temporary file that is flushed to disk before it is
    renamed into place, and the folder is flushed after the rename, so that no record written afterwards outlives the
    file it relies on."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    sync_folder(path.parent)


def write_text(path, text):
    """Replace a file with text, redacted of the key, durably (write_bytes()). A lone surrogate is written as its
    escape, so that no text fails to be written."""
    write_bytes(path, redact(text).encode("utf-8", errors="backslashreplace"))


def write_json(path, obj):
    """Replace a file with obj as ASCII-escaped JSON."""
    write_text(path, json.dumps(obj, indent=1) + "\n")


def read_json(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def append_jsonl(path, rows):
    """Append rows, one ASCII-escaped JSON line each, redacted of the key, and flush them to disk, with the folder when
    the append made the file. JSON escapes every character outside ASCII, a lone surrogate included, so every string
    is written and read back unchanged."""
    if rows:
        made = not path.exists()
        with open(path, "a", encoding="ascii", newline="\n") as f:
            for row in rows:
                f.write(redact(json.dumps(row)) + "\n")
            f.flush()
            os.fsync(f.fileno())
        if made:
            sync_folder(path.parent)


def load_jsonl(path, repair=False):
    """The complete lines of a JSONL file. A last line cut short by a crash is ignored, and cut off when repair is set."""
    if not path.exists():
        return []
    data = path.read_bytes()
    end = data.rfind(b"\n") + 1
    if repair and end < len(data):
        with open(path, "r+b") as f:
            f.truncate(end)
    return [json.loads(line) for line in data[:end].decode("utf-8").split("\n") if line]


@contextlib.contextmanager
def run_dir_lock(run_dir, refused):
    """Hold the run folder's exclusive lock, a lock on the first byte of runner.lock, until the block ends. Another
    process that holds it raises LockError, whose message ends with refused. The operating system releases the lock
    when the process dies, so no stale lock can block a restart."""
    fd = os.open(Path(run_dir) / LOCK_FILE, os.O_RDWR | os.O_CREAT)
    try:
        try:
            if os.name == "nt":
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            if e.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                raise LockError(f"Another runner holds the run folder {run_dir}, so {refused}.") from None
            raise
        try:
            yield
        finally:
            if os.name == "nt":
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    finally:
        os.close(fd)


def begin_step(run_dir, plan, cap, now):
    """Record the step as the first line of its journal, with a namespace of 128 random bits as 32 hexadecimal digits,
    the cap, and the identity and reads of plan. The journal is born with that line, which is written and flushed to
    disk before any other state of the step (write_bytes()), so no state of the step outlives the record it rests on."""
    write_text(Path(run_dir) / JOURNAL, json.dumps({"event": "step", "namespace": secrets.token_hex(16),
                                                    "cap_usd": money(cap), **plan, "t": round(now(), 3)}) + "\n")


def load_journal(run_dir, repair=False):
    """The step's journal, whose first line records the step, or [] when no step has started in the run folder. A
    folder that holds a file of a step but no journal has lost the step's record, and a journal whose first line is
    not that record is not a step's, so each is refused with InputError before anything is written. With repair, a
    last line cut short by a crash is cut off, once the first line has passed."""
    run_dir = Path(run_dir)
    path = run_dir / JOURNAL
    if not path.exists():
        held = [name for name in STEP_FILES if (run_dir / name).exists()]
        if held:
            raise InputError(f"The run folder {run_dir} holds {', '.join(held)} of a step but no {JOURNAL}, so the "
                             f"step's record is lost. Nothing was written, and the step goes on only once its journal "
                             f"is back.")
        return []
    with open(path, "rb") as f:
        head = f.readline()
    try:
        first = json.loads(head) if head.endswith(b"\n") else None
    except ValueError:
        first = None
    if not (isinstance(first, dict) and first.keys() == STEP_KEYS and first["event"] == "step"
            and isinstance(first["namespace"], str) and NAMESPACE_RULE.fullmatch(first["namespace"])):
        raise InputError(f"The first line of {path} is not the record of a step, so the step's cap and identity are "
                         f"lost. Nothing was written, and the step goes on only once its journal is back.")
    return load_jsonl(path, repair)


# ----- items and plan --------------------------------------------------------------------------------------------

def _unique_pairs(pairs):
    names = [k for k, _ in pairs]
    if len(names) != len(set(names)):
        raise ValueError("a repeated key")
    return dict(pairs)


def load_items(path):
    """The items of an items file, validated, with their image and evidence paths resolved against the file's folder.
    An item of a set-up with evidence has the key evidence besides ITEM_KEYS, and any other item has ITEM_KEYS alone."""
    path = Path(path)
    try:
        lines = path.read_text(encoding="utf-8").split("\n")
    except (OSError, UnicodeDecodeError) as e:
        raise InputError(f"The items file {path} cannot be read as UTF-8 text ({type(e).__name__}).") from None
    if lines[-1] == "":
        lines.pop()
    if not lines:
        raise InputError(f"The items file {path} holds no items.")
    items, seen = [], set()
    for n, line in enumerate(lines, 1):
        where = f"Line {n} of the items file"
        try:
            obj = json.loads(line, object_pairs_hook=_unique_pairs)
        except ValueError:
            raise InputError(f"{where} is not one JSON object with distinct keys.") from None
        spec = SETUPS.get(obj.get("setup")) if isinstance(obj, dict) and isinstance(obj.get("setup"), str) else None
        keys = ITEM_KEYS + (("evidence",) if spec is not None and spec.evidence else ())
        if not isinstance(obj, dict) or set(obj) != set(keys):
            raise InputError(f"{where} must have exactly the keys {', '.join(keys)}.")
        item_id, setup, field, context = (obj[k] for k in ITEM_KEYS)
        if not isinstance(item_id, str) or not item_id:
            raise InputError(f"{where} has an item_id that is not a non-empty string.")
        if item_id in seen:
            raise InputError(f"{where} repeats the item_id {item_id!r}.")
        if not isinstance(setup, str) or setup not in SETUPS:
            raise InputError(f"{where} has the set-up {setup!r}, which is not one of {', '.join(SETUPS)}.")
        if not isinstance(field, str) or not field:
            raise InputError(f"{where} has a field_png that is not a path.")
        if SETUPS[setup].context and (not isinstance(context, str) or not context):
            raise InputError(f"{where} needs a context_png path, because set-up {setup} shows the context.")
        if not SETUPS[setup].context and context is not None:
            raise InputError(f"{where} must have a null context_png, because set-up {setup} shows the field alone.")
        if SETUPS[setup].evidence and (not isinstance(obj["evidence"], str) or not obj["evidence"]
                                       or Path(obj["evidence"]).anchor):
            raise InputError(f"{where} has an evidence that is not a relative path.")
        seen.add(item_id)
        resolve_path = lambda p: str((path.parent / p).resolve())
        items.append({"index": n - 1, "item_id": item_id, "setup": setup, "field_png": resolve_path(field),
                      "context_png": resolve_path(context) if context is not None else None,
                      **({"evidence": resolve_path(obj["evidence"])} if SETUPS[setup].evidence else {})})
    return items


def read_png(path):
    try:
        data = Path(path).read_bytes()
        return data, png_size(data)
    except (OSError, ValueError) as e:
        raise InputError(f"The image {path} cannot be used ({e}).") from None


def read_evidence(path, base):
    """The blocks of an evidence file in file order, each a text string or the (PNG bytes, (width, height)) of an
    image. The file is UTF-8 JSON, a list of one or more objects, each with exactly one key, text with a non-empty
    string or png with a non-empty path, which is read against base, the folder of the items file, through
    read_png(). Anything else raises InputError that names the file and, for a block, its index. Each object is parsed
    as the tuple of its key-value pairs, so a repeated key counts as a second key of its block."""
    try:
        blocks = json.loads(read_input(path, "evidence file").decode("utf-8"), object_pairs_hook=tuple)
    except (UnicodeDecodeError, ValueError):
        raise InputError(f"The evidence file {path} is not UTF-8 JSON.") from None
    if not isinstance(blocks, list) or not blocks:
        raise InputError(f"The evidence file {path} is not a list of one or more blocks.")
    out = []
    for n, block in enumerate(blocks):
        where = f"Block {n} of the evidence file {path}"
        if not isinstance(block, tuple) or len(block) != 1 or block[0][0] not in ("text", "png"):
            raise InputError(f"{where} is not an object with exactly one key, text or png.")
        (kind, value), = block
        if not isinstance(value, str) or not value:
            raise InputError(f"{where} has a {kind} that is not a non-empty string.")
        if kind == "text":
            out.append(value)
            continue
        try:
            out.append(read_png(Path(base) / value))
        except InputError as e:
            raise InputError(f"{where} names a png that cannot be used. {e}") from None
    return out


def request_of(read, prompts, base):
    """The request of a read, or of an item, built from its files: the field PNG, the context PNG if any, and the
    blocks of its evidence file if its set-up has evidence, read against base, the folder of the items file. Every
    request is built here, the plan's, the step's and the one check_api.py counts."""
    field = read_png(read["field_png"])[0]
    context = read_png(read["context_png"])[0] if read["context_png"] else None
    evidence = read_evidence(read["evidence"], base) if SETUPS[read["setup"]].evidence else None
    return build_request(read["setup"], prompts[read["setup"]], field, context, evidence)


def token_key(read):
    """The token count a read shares. For a set-up with evidence it is the read's request SHA-256, so each distinct
    request is counted once and the reads that repeat it share the count. For any other set-up it is shared with every
    read of the set-up and image sizes."""
    if SETUPS[read["setup"]].evidence:
        return read["request_sha256"]
    ctx = "x".join(map(str, read["context_size"])) if read["context_size"] else "none"
    return f"{read['setup']} field {'x'.join(map(str, read['field_size']))} context {ctx}"


def custom_id(ns, seq, index):
    """The custom id of the read with this index in submission seq of the run folder whose namespace is ns."""
    cid = f"{ns}-s{seq:05d}-i{index:05d}"
    if not CUSTOM_ID_RULE.fullmatch(cid):
        raise ValueError(f"the custom id {cid} breaks the Batches API rule")
    return cid


def index_of(cid):
    return int(cid.rsplit("-i", 1)[1])


def matches(ids, sub, ns):
    """None when a batch whose results hold the custom ids ids is the batch of submission sub, else why it is not.
    Every id must carry the run folder's namespace ns, and the ids must be exactly the submission's."""
    if not all(isinstance(cid, str) and cid.startswith(ns + "-") for cid in ids):
        return "its custom ids are not all in this run folder's namespace"
    if set(ids) != set(sub.custom_ids):
        return f"its custom ids are not exactly those of creation {sub.seq}"
    return None


def identity(items_path, prompts):
    """The step's identity, which is the items file's SHA-256, max_tokens, and the model, effort and prompt SHA-256 of
    each set-up of prompts, the active set-ups, in SETUPS order."""
    return {"items_sha256": sha256(read_input(items_path, "items file")), "max_tokens": MAX_TOKENS,
            "setups": {name: {"model": spec.model, "effort": spec.effort, "context": spec.context,
                              "prompt_sha256": sha256(prompts[name].encode("utf-8"))}
                       for name, spec in SETUPS.items() if name in prompts}}


def active_setups(items):
    """The active set-ups of a step, the set-ups that its items or reads name, in SETUPS order."""
    named = {it["setup"] for it in items}
    return [name for name in SETUPS if name in named]


def read_inputs(items_path):
    """The prompts and the plan of an items file, with every input read and checked. The items come first, because
    they name the active set-ups, and only the prompts of those are read."""
    prompts = load_prompts(active_setups(load_items(items_path)))
    return prompts, build_plan(items_path, prompts)


def build_plan(items_path, prompts):
    """The step's identity and its reads, each with image sizes, request size and request SHA-256, which covers the
    evidence of a read that has it. Every request is built once here (request_of()) and dropped, so no network and no
    key are needed."""
    items_path = Path(items_path).resolve()
    items = load_items(items_path)
    reads = []
    for it in items:
        field_size = read_png(it["field_png"])[1]
        context_size = read_png(it["context_png"])[1] if it["context_png"] else None
        body = request_json(request_of(it, prompts, items_path.parent))
        if BODY_OVERHEAD + ENTRY_OVERHEAD + 64 + len(body) > BATCH_BYTES_MAX:     # 64, the longest custom id
            raise InputError(f"The request of item {it['item_id']} is larger than a batch may be ({len(body)} bytes).")
        reads.append({**it, "field_size": list(field_size), "context_size": list(context_size) if context_size else None,
                      "request_bytes": len(body), "request_sha256": sha256(body)})
    return {"identity": identity(items_path, prompts), "items_file": str(items_path), "reads": reads}


def pack(reads, ns, seq):
    """The longest prefix of reads that fits in one batch numbered seq, and its body size in bytes."""
    size, taken = BODY_OVERHEAD, []
    for r in reads:
        entry = ENTRY_OVERHEAD + len(custom_id(ns, seq, r["index"])) + r["request_bytes"] + (1 if taken else 0)
        if size + entry > BATCH_BYTES_MAX or len(taken) == BATCH_REQUESTS_MAX:
            break
        taken.append(r)
        size += entry
    return taken, size


# ----- the step's state, derived from its records ----------------------------------------------------------------

@dataclasses.dataclass
class Submission:
    seq: int
    custom_ids: list
    counts: dict                # the counted input tokens each read's worst case rests on, by custom id
    t: float                    # when the creation was journalled
    batch_id: str = None
    closed: bool = False        # the API's answer to its create shows that it made no batch
    adopted: bool = False       # its batch was matched to it, from the Batches list or by the owner's finding
    resolved: bool = False      # the owner recorded its batch with resolve
    error: str = None           # how the answer of an unresolved creation was lost
    wait_ended: float = None    # when the wait for the batch of an unresolved creation ended


@dataclasses.dataclass
class ReadView:
    calls: int = 0
    attempts: int = 0
    run: int = 0                # calls not answered in a row since the last answered call
    last_t: float = 0.0         # when the last call that was not answered was recorded
    status: str = None          # VALID or FAILED once the read has ended
    failure: str = None         # THREE_FAILED or CREATION_UNRESOLVED once the read has ended FAILED
    ended_t: float = None       # when the record that ended the read was written
    in_flight: bool = False


@dataclasses.dataclass
class State:
    subs: dict
    views: list
    recorded: set
    spent: Decimal
    reserved: Decimal           # worst case of every request in flight, from the counts of its submission
    n_in_flight: int
    next_seq: int
    epoch: int                  # the number of reopens
    stops: list                 # the reasons of the stops since the last reopen
    known: list                 # created batches with results still to record
    unresolved: list            # creations whose answer was lost and whose batch is not found yet

    @property
    def stopped(self):
        return bool(self.stops)

    @property
    def waiting(self):
        """The unresolved creations whose wait for their batch has not ended."""
        return [s for s in self.unresolved if s.wait_ended is None]


def submissions(journal):
    subs = {}
    for ev in journal:
        kind, seq = ev.get("event"), ev.get("seq")
        if kind == "submit":
            subs[seq] = Submission(seq, ev["custom_ids"], dict(zip(ev["custom_ids"], ev["input_tokens"])), ev["t"])
        elif kind == "created":
            subs[seq].batch_id, subs[seq].adopted = ev["batch_id"], bool(ev.get("adopted"))
        elif kind == "not_created":
            subs[seq].closed = True
        elif kind == "unresolved":
            subs[seq].error = ev.get("error")
        elif kind == "wait_ended":
            subs[seq].wait_ended = ev["t"]
        elif kind == "resolve":
            s = subs[seq]
            s.batch_id, s.adopted, s.resolved = ev["batch_id"], True, True
    return subs


def step_cap(journal):
    """The step's cap. The journal's first line records the cap of the step's first run, and each reopen records the
    cap in force after it."""
    caps = [ev["cap_usd"] for ev in journal if ev.get("event") == "reopen"]
    return Decimal(caps[-1] if caps else journal[0]["cap_usd"])


def worst_cases(reads, tokens):
    """Each read's worst case for a new submission, from tokens.json, None where its token count is missing."""
    out = []
    for r in reads:
        t = tokens.get(token_key(r))
        out.append(worst_case(SETUPS[r["setup"]].model, t["input_tokens"]) if t else None)
    return out


def call_spend(c):
    return call_cost(c["model"], c["usage"]["input_tokens"], c["usage"]["output_tokens"]) if c["usage"] else Decimal(0)


def derive(journal, calls):
    """The step's state from its records alone. A stop comes from a call line or a journal event that holds one in
    the current epoch, which counts the reopens. The worst case reserved for a request in flight rests on the count
    that its submit event records. The reads of an unresolved creation whose wait has ended have ended FAILED with
    the reason CREATION_UNRESOLVED, and they stay in flight, so their worst case stays reserved. Once the creation's
    batch is adopted, its results decide them as they decide any read."""
    reads, subs = journal[0]["reads"], submissions(journal)
    epoch = sum(ev.get("event") == "reopen" for ev in journal)
    views = [ReadView() for _ in reads]
    spent, stops = Decimal(0), []
    for c in calls:
        v = views[c["index"]]
        v.calls += 1
        if c["outcome"] in (VALID, FAILED):
            v.attempts, v.run = v.attempts + 1, 0
            spent += call_spend(c)
            if c["outcome"] == VALID:
                v.status, v.failure, v.ended_t = VALID, None, c["t"]
            elif v.attempts >= ATTEMPTS and v.status is None:
                v.status, v.failure, v.ended_t = FAILED, THREE_FAILED, c["t"]
        elif c["outcome"] == UNANSWERED:
            v.run, v.last_t = v.run + 1, c["t"]
        if c["stop"] and c["epoch"] == epoch:
            stops.append(c["stop"])
    stops += [ev["stop"] for ev in journal if ev.get("stop") and ev.get("epoch") == epoch]
    recorded = {c["custom_id"] for c in calls}
    reserved, n = Decimal(0), 0
    for s in subs.values():
        for cid in ([] if s.closed else s.custom_ids):
            if cid not in recorded:
                i = index_of(cid)
                views[i].in_flight, n = True, n + 1
                reserved += worst_case(SETUPS[reads[i]["setup"]].model, s.counts[cid])
    known = [s for s in subs.values() if s.batch_id and any(c not in recorded for c in s.custom_ids)]
    unresolved = [s for s in subs.values() if s.batch_id is None and not s.closed]
    for s in unresolved:
        if s.wait_ended is not None:
            for cid in s.custom_ids:
                v = views[index_of(cid)]
                v.status, v.failure, v.ended_t = FAILED, CREATION_UNRESOLVED, s.wait_ended
    return State(subs, views, recorded, spent, reserved, n, max(subs, default=-1) + 1, epoch, stops, known, unresolved)


def wait_s(run):
    """The wait before a read is sent again after run calls in a row that were not answered."""
    return min(WAIT_S * 2 ** (run - 1), WAIT_MAX_S)


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="seconds")


def summarize(journal, calls, cap=None):
    """The step's ledger, from its records alone. Amounts are exact decimals written as strings."""
    st, reads = derive(journal, calls), journal[0]["reads"]
    names = ("reads", "valid", "failed", "open", "in_flight", "calls", "answered", "unanswered", "rejected",
             "input_tokens", "output_tokens")
    per = {name: {**dict.fromkeys(names, 0), "spent_usd": Decimal(0)}
           for name in SETUPS if any(r["setup"] == name for r in reads)}
    for r, v in zip(reads, st.views):
        x = per[r["setup"]]
        x["reads"] += 1
        x[v.status or "open"] += 1
        x["in_flight"] += v.in_flight
    for c in calls:
        x = per[c["setup"]]
        x["calls"] += 1
        x[ANSWERED if c["outcome"] in (VALID, FAILED) else c["outcome"]] += 1
        if c["usage"]:
            x["input_tokens"] += c["usage"]["input_tokens"]
            x["output_tokens"] += c["usage"]["output_tokens"]
            x["spent_usd"] += call_spend(c)
    for x in per.values():
        x["spent_usd"] = money(x["spent_usd"])
    subs = list(st.subs.values())
    total = {k: sum(x[k] for x in per.values()) for k in ("reads", "valid", "failed", "open", "in_flight")}
    total["creation_unresolved"] = sum(v.failure == CREATION_UNRESOLVED for v in st.views)
    return {"cap_usd": None if cap is None else money(cap), "spent_usd": money(st.spent),
            "in_flight_worst_usd": money(st.reserved), "reads": total, "setups": per,
            "batches": {"submitted": len(subs), "created": sum(bool(s.batch_id) for s in subs),
                        "adopted": sum(s.adopted for s in subs), "not_created": sum(s.closed for s in subs),
                        "resolved": sum(s.resolved for s in subs), "unresolved": len(st.unresolved),
                        "in_flight": len(st.known)},
            "unresolved": [{"seq": s.seq, "requests": len(s.custom_ids), "submitted": iso(s.t), "error": s.error,
                            "wait_ends": iso(s.t + UNRESOLVED_WAIT_S), "wait_ended": s.wait_ended is not None}
                           for s in st.unresolved],
            "stops": st.stops, "reopens": st.epoch}


def wait_end_stop(s):
    """The stop sentence when the wait for the batch of unresolved creation s ends."""
    return (f"The step stopped because no listed batch was matched to creation {s.seq} within 25 hours of its journal "
            f"time, {iso(s.t)}. Its reads end without a valid read, with the reason {CREATION_UNRESOLVED}, and their "
            f"worst case stays reserved.")


def stop_lines(st, run_dir):
    """The sentences of STOPPED.txt, which are the stops in force, the unresolved creations with the command that
    records the batch the owner finds for each, and the way back."""
    lines = list(dict.fromkeys(st.stops))
    for s in st.unresolved:
        n = len(s.custom_ids)
        if s.wait_ended is None:
            state = (f"Its reads wait, with their worst case reserved, for a listed batch that has ended and holds "
                     f"exactly these custom ids, until {iso(s.t + UNRESOLVED_WAIT_S)}, 25 hours after the creation "
                     f"was journalled.")
        else:
            state = (f"The wait for its batch ended at {iso(s.t + UNRESOLVED_WAIT_S)}, 25 hours after the creation "
                     f"was journalled, so its reads ended without a valid read, with the reason "
                     f"{CREATION_UNRESOLVED}, and their worst case stays reserved. Every later run of the step still "
                     f"lists the batches and adopts this one if it is listed, and the API keeps its results until at "
                     f"least {iso(s.t + RESULTS_KEPT_S)}.")
        lines.append(
            f"Creation {s.seq} is unresolved. It was submitted at {iso(s.t)} with {n} requests, custom ids "
            f"{s.custom_ids[0]} to {s.custom_ids[-1]}, and its answer was lost ({s.error or 'the process ended before it'}). "
            f"{state} If the Batches list in the Anthropic Console shows a batch created then with {n} requests, the "
            f"owner records it with reader_api.py resolve --run-dir {run_dir} --submission {s.seq} --batch ID "
            f"--reason TEXT, and the reader adopts it only if it has ended and its custom ids are these.")
    lines.append(f"The step submits again only after the owner runs reader_api.py reopen --run-dir {run_dir} "
                 f"--reason TEXT, with --cap-usd X to change its cap.")
    return lines


# ----- control calls ---------------------------------------------------------------------------------------------

class Retry:
    """The budget of one control call that fails transiently. It is tried again after 2 s, a wait that doubles up to
    60 s, for up to 30 minutes in all."""

    def __init__(self, now):
        self.now, self.start, self.wait = now, now(), CONTROL_WAIT_S

    def stop(self, what, exc, kind):
        """The stop sentence when a failed call of kind UNANSWERED or REJECTED may not be tried again, else None."""
        if kind == REJECTED:
            return (f"The step stopped because the API rejected a {what} call with {describe(exc)}, which is a "
                    f"harness or account error.")
        if self.now() - self.start + self.wait > CONTROL_BUDGET_S:
            return (f"The step stopped because {what} calls kept failing for 30 minutes (the last failure was "
                    f"{describe(exc)}).")
        return None

    def next(self):
        """The wait before the next try, which doubles the wait after it."""
        wait, self.wait = self.wait, min(self.wait * 2, CONTROL_WAIT_MAX_S)
        return wait


@entry_point
def control(what, fn, now, sleep, say):
    """fn(), tried again while it fails transiently, within a Retry budget. A rejection, or a failure past the
    budget, raises StepStop with the stop sentence. Every line passed to say is redacted here."""
    say, retry = redacting(say), Retry(now)
    while True:
        try:
            return fn()
        except Exception as exc:
            kind = UNANSWERED if isinstance(exc, IncompleteResults) else classify_exception(exc)
            if kind is None:
                raise
            stop = retry.stop(what, exc, kind)
            if stop is not None:
                raise StepStop(stop) from None
            wait = retry.next()
            say(f"A {what} call failed ({describe(exc)}). It is retried in {wait} s.")
            sleep(wait)


def batch_total(b):
    n = b.request_counts
    return n.processing + n.succeeded + n.errored + n.canceled + n.expired


def results(client, batch):
    """All results of an ended batch, streamed from its results_url in one request, as the SDK's results() streams
    them after it retrieves the batch again. Results cut off or malformed are IncompleteResults, fetched again."""
    if not batch.results_url:
        raise IncompleteResults()
    try:
        return list(client.get(batch.results_url, cast_to=JSONLDecoder[MessageBatchIndividualResponse], stream=True,
                               options={"headers": {"Accept": "application/binary"}}))
    except json.JSONDecodeError:
        raise IncompleteResults() from None


def fetch_results(client, batch, expected):
    """All results of a known batch. They must be exactly its custom ids, or the step stops."""
    rows = results(client, batch)
    ids = [row.custom_id for row in rows]
    if len(ids) != len(set(ids)) or not set(ids) <= expected:
        raise StepStop(f"The step stopped because the results of batch {batch.id} do not match the requests submitted in it.")
    if set(ids) != expected:
        raise IncompleteResults()
    return rows


def fetch_all_results(client, batch):
    """All results of an ended batch whose requests are unknown, checked against its request count."""
    rows = results(client, batch)
    if len(rows) != batch_total(batch) or len({row.custom_id for row in rows}) != len(rows):
        raise IncompleteResults()
    return rows


# ----- the step --------------------------------------------------------------------------------------------------

class Step:
    """One step's batch loop. Its state lives in its journal and the API's answers, and everything else is derived from
    them. Its inputs, the items file, the prompts and the images, are read only to build a new request. Every line it
    passes to say is redacted, since say is wrapped when the step is built."""

    def __init__(self, run_dir, items, cap, max_inflight, client, now, sleep, say):
        self.dir, self.items, self.cap = Path(run_dir), Path(items), cap
        self.max_inflight, self.client, self.now, self.sleep = max_inflight, client, now, sleep
        self.say = redacting(say)
        self.p_journal = self.dir / JOURNAL
        self.p_calls, self.p_reads, self.p_tokens, self.p_ledger, self.p_stopped, self.p_done = (
            self.dir / name for name in STEP_FILES)
        self.journal = load_journal(self.dir, repair=True)
        self.reads, self.ns = self.journal[0]["reads"], self.journal[0]["namespace"]
        self.calls = load_jsonl(self.p_calls, repair=True)
        self.tokens = read_json(self.p_tokens, {})
        self.foreign = set()        # listed batches whose results are not those of any unresolved creation
        self.checked = None         # the prompts, once this process has read and checked its inputs

    def state(self):
        return derive(self.journal, self.calls)

    def event(self, ev):
        """Record an event of the journal. One that holds a stop puts the step in collection only at once."""
        ev = {**ev, "t": round(self.now(), 3)}
        append_jsonl(self.p_journal, [ev])
        self.journal.append(ev)
        if ev.get("stop"):
            self.write_stopped()
            self.say(ev["stop"])

    def write_ledger(self):
        write_json(self.p_ledger, {**summarize(self.journal, self.calls, self.cap),
                                   "updated": round(self.now(), 3)})

    def write_stopped(self):
        write_text(self.p_stopped, "\n".join(stop_lines(self.state(), self.dir)) + "\n")

    def record_stop(self, reason):
        """Record a stop as an event of the journal, unless the same stop is in force already."""
        st = self.state()
        if reason not in st.stops:
            self.event({"event": "stop", "epoch": st.epoch, "stop": reason})

    @entry_point
    def run(self):
        """Run the step until it finishes or stops. A stop of any cause puts the step in collection only, in which it
        submits nothing and polls and collects the batches in flight, and waits for the batches of unresolved
        creations until their waits end, before it exits. Only a failure of that collection ends the process earlier,
        once the rest of its pass has run. A step whose spend after collection is above its cap stops."""
        st = self.state()
        self.event({"event": "process_start", "pid": os.getpid(), "epoch": st.epoch, "cap_usd": str(self.cap),
                    "max_inflight": self.max_inflight, "anthropic": anthropic.__version__})
        self.p_done.unlink(missing_ok=True)         # written again if this run finds the step finished
        self.write_reads()
        if st.stopped:
            self.say("The step is stopped, so this run only collects the batches in flight. " + " ".join(st.stops))
        while True:
            if self.collect_pass():
                return self.halt(failed=True)
            st = self.state()
            if not st.stopped and st.spent > self.cap:
                self.record_stop(f"The step stopped because its spend after collection, {money(st.spent)} USD, is "
                                 f"above its cap of {money(self.cap)} USD.")
                st = self.state()
            self.write_ledger()
            if st.stopped:
                if st.known or st.waiting:
                    self.sleep(POLL_S)
                    continue
                return self.halt()
            if all(v.status for v in st.views):
                return self.finish(st)
            submitted = st.next_seq
            try:
                self.count_tokens()
                self.submit_all()
            except StepStop as stop:
                self.record_stop(str(stop))
                continue
            st = self.state()
            if st.stopped:
                continue
            if st.known or st.waiting or st.next_seq != submitted:     # a new creation is looked for first
                self.sleep(POLL_S)
                continue
            wait = self.next_wait(st)
            if wait is None:
                self.record_stop(self.blocked(st))
                continue
            self.sleep(wait)

    def finish(self, st):
        valid = sum(v.status == VALID for v in st.views)
        lost = sum(v.failure == CREATION_UNRESOLVED for v in st.views)
        text = (f"The step finished with {len(st.views)} reads, {valid} valid and {len(st.views) - valid} failed"
                + (f", {lost} of them with the reason {CREATION_UNRESOLVED}, whose worst case of "
                   f"{usd(st.reserved, 4)} USD stays reserved" if lost else "")
                + f", and spent {usd(st.spent, 4)} USD of its {usd(self.cap)} USD cap.")
        write_text(self.p_done, text + "\n")
        self.p_stopped.unlink(missing_ok=True)
        self.event({"event": "done", "text": text})
        self.write_ledger()
        self.say(text)
        return 0

    def halt(self, failed=False):
        """End the run of a stopped step with exit status 2. failed tells that collecting batches in flight failed in
        the last pass, each failure journalled as a stop when it was recognized. The batches it could not collect wait
        for the next run."""
        self.write_stopped()
        self.write_ledger()
        for line in stop_lines(self.state(), self.dir):
            self.say(line)
        if failed:
            self.say("This run ends here, because collecting the batches in flight failed. The same command collects "
                     "them again.")
        return 2

    def control(self, what, fn):
        """A control call of the step (control()). Each try first ends the due waits (end_due_waits())."""
        def attempt():
            self.end_due_waits()
            return fn()
        return control(what, attempt, self.now, self.sleep, self.say)

    def end_due_waits(self):
        """End the wait of every unresolved creation whose wait is due, UNRESOLVED_WAIT_S after the creation was
        journalled, with one journal event each that also stops the step and names the creation. It runs before every
        call the step makes to the API, and so before any collection work of a pass, and at the end of each pass. Each
        wait therefore ends on its own clock, and no call delays it by more than the call in progress."""
        st = self.state()
        ended = [s for s in st.waiting if self.now() >= s.t + UNRESOLVED_WAIT_S]
        for s in ended:
            self.event({"event": "wait_ended", "seq": s.seq, "epoch": st.epoch, "stop": wait_end_stop(s)})
        if ended:
            self.write_reads()

    def prompts(self):
        """The prompts of the step's active set-ups, the set-ups of its reads, which every new request needs. This
        process reads them, and the items file, when it first builds a request, and checks both against the step's
        identity. A missing or changed input stops the step with a text that names it."""
        if self.checked is None:
            try:
                active = active_setups(self.reads)
                prompts = load_prompts(active)
                ident = identity(self.items, prompts)
                if ident["items_sha256"] != self.journal[0]["identity"]["items_sha256"]:
                    raise InputError(f"The items file {self.items} differs from the step's.")
                if ident != self.journal[0]["identity"]:
                    files = " and ".join(str(p) for p in dict.fromkeys(SETUPS[name].prompt_file for name in active))
                    raise InputError(f"The prompts of {files} or the set-ups of the reader differ from the step's.")
            except InputError as e:
                raise StepStop(f"The step stopped before a new submission. {e}") from None
            write_templates(self.dir, prompts)
            self.checked = prompts
        return self.checked

    def request(self, r):
        """The request of read r, rebuilt from its images and its evidence (request_of()), with the evidence's PNG
        paths read against the folder of the items file the step began with, and checked against the request recorded
        when the step began. A missing or changed image or evidence file stops the step with a text that names it."""
        prompts = self.prompts()
        try:
            req = request_of(r, prompts, Path(self.journal[0]["items_file"]).parent)
        except InputError as e:
            raise StepStop(f"The step stopped before a new submission. {e}") from None
        if sha256(request_json(req)) != r["request_sha256"]:
            images = " or ".join(p for p in (r["field_png"], r["context_png"]) if p)
            evidence = f" or its evidence file {r['evidence']}" if "evidence" in r else ""
            raise StepStop(f"The step stopped because the request of item {r['item_id']} differs from the one recorded "
                           f"when the step began, so its image {images}{evidence} changed.")
        return req

    def count_tokens(self):
        """Count the input tokens of the exact request of each token key (token_key()) once, before a submission needs
        them. Each is counted on the request of an open read, so only the inputs of something to send are read."""
        st = self.state()
        for r in self.reads:
            key, v = token_key(r), st.views[r["index"]]
            if key in self.tokens or v.status or v.in_flight:
                continue
            req = self.request(r)
            n = self.control("token count", functools.partial(
                lambda q: self.client.messages.count_tokens(**count_params(q)).input_tokens, req))
            if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
                raise StepStop(f"The step stopped because the token count for {key} is not a positive integer.")
            self.tokens[key] = {"model": req["model"], "input_tokens": n, "counted_with": r["item_id"],
                                "t": round(self.now(), 3)}
            write_json(self.p_tokens, self.tokens)
            self.say(f"Counted {n} input tokens for {key}.")

    def eligible(self, st, i, now):
        v = st.views[i]
        return not v.status and not v.in_flight and (v.run == 0 or now >= v.last_t + wait_s(v.run))

    def choose(self):
        """The eligible reads that fit under the cap and --max-inflight, in their order."""
        st, now = self.state(), self.now()
        headroom = self.cap - st.spent - st.reserved
        room = BATCH_REQUESTS_MAX if self.max_inflight is None else self.max_inflight - st.n_in_flight
        worst, chosen, reserve = worst_cases(self.reads, self.tokens), [], Decimal(0)
        for r in self.reads:
            if len(chosen) >= room:
                break
            if self.eligible(st, r["index"], now) and reserve + worst[r["index"]] <= headroom:
                chosen.append(r)
                reserve += worst[r["index"]]
        return chosen

    def submit_all(self):
        """Create batches while the step is not stopped and eligible reads fit under the cap and --max-inflight. A
        creation whose batch may exist ends the round, so that the next one waits a poll. The due waits end before
        each create."""
        retry = Retry(self.now)
        while True:
            self.end_due_waits()
            if self.state().stopped:
                return
            chosen = self.choose()
            if not chosen:
                return
            outcome = self.create(chosen, retry)
            if outcome == UNRESOLVED:
                return
            if outcome == CREATED:
                retry = Retry(self.now)

    def create(self, chosen, retry):
        """One batch create as a new submission, journalled before it is sent, then one event that records its outcome
        together with the stop the outcome causes, if any. The submit event records the counted input tokens of each
        read, on which the read's worst case rests while it is in flight. It returns CREATED, NOT_CREATED or
        UNRESOLVED. A creation refused for a rate limit, or whose connection was never made, waits the retry's next
        wait, and its reads go again under a new submission."""
        st = self.state()
        seq = st.next_seq
        batch, size = pack(chosen, self.ns, seq)
        cids = [custom_id(self.ns, seq, r["index"]) for r in batch]
        requests = [{"custom_id": cid, "params": self.request(r)} for cid, r in zip(cids, batch)]
        counts =[self.tokens[token_key(r)]["input_tokens"] for r in batch]
        reserve = sum((worst_case(SETUPS[r["setup"]].model, n) for r, n in zip(batch, counts)), Decimal(0))
        self.event({"event": "submit", "seq": seq, "custom_ids": cids, "input_tokens": counts, "bytes": size,
                    "worst_usd": money(reserve)})
        try:
            b = self.client.messages.batches.create(requests=requests)
        except Exception as exc:
            kind = classify_exception(exc)
            if kind is None:
                raise       # not an answer of the API, so the batch may exist, and a restart finds the creation unresolved
            what = describe(exc)
            if made_no_batch(exc):
                stop = retry.stop("batch create", exc, kind)
                self.event({"event": "not_created", "seq": seq, "epoch": st.epoch, "reason": what, "stop": stop})
                if stop is None:
                    wait = retry.next()
                    self.say(f"The create of batch {seq} made no batch ({what}). Its reads go again under a new "
                             f"submission in {wait} s.")
                    self.sleep(wait)
                return NOT_CREATED
            stop = None if kind == UNANSWERED else (
                f"The step stopped because the API answered the create of batch {seq} with {what}, an answer the "
                f"reader does not know, so the batch may exist.")
            self.event({"event": "unresolved", "seq": seq, "epoch": st.epoch, "error": what, "stop": stop})
            if stop is None:
                self.say(f"The create of batch {seq} failed with {what}, so the batch may exist. Its {len(cids)} reads "
                         f"wait, with their worst case reserved, until a batch is matched to it.")
            return UNRESOLVED
        self.event({"event": "created", "seq": seq, "batch_id": b.id})
        self.say(f"Created batch {seq} ({b.id}) with {len(cids)} requests, {size / 1e6:.1f} MB, worst case "
                 f"{usd(reserve, 4)} USD.")
        return CREATED

    def next_wait(self, st):
        """Seconds until an open read that fits under the cap and --max-inflight leaves its wait after unanswered
        calls, or None when no open read fits. It is called only after a round that submitted nothing."""
        if self.max_inflight is not None and st.n_in_flight >= self.max_inflight:
            return None
        worst, headroom, now = worst_cases(self.reads, self.tokens), self.cap - st.spent - st.reserved, self.now()
        waits = [max(0.0, v.last_t + wait_s(v.run) - now) if v.run else 0.0
                 for i, v in enumerate(st.views) if not v.status and not v.in_flight and worst[i] <= headroom]
        return max(1.0, min(waits)) if waits else None

    def blocked(self, st):
        """The stop sentence when nothing can run and nothing is in flight to wait for. Then the only requests in
        flight are those of unresolved creations whose wait has ended. The sentence names --max-inflight when they
        fill it, else the cap."""
        if self.max_inflight is not None and st.n_in_flight >= self.max_inflight:
            seqs = ", ".join(str(s.seq) for s in st.unresolved)
            return (f"The step stopped because the {st.n_in_flight} requests of unresolved creations ({seqs}) fill "
                    f"--max-inflight {self.max_inflight}, and nothing else is in flight.")
        worst = worst_cases(self.reads, self.tokens)
        need = [worst[i] for i, v in enumerate(st.views) if not v.status and not v.in_flight]
        return (f"The step stopped because no open read fits under the cap of {usd(self.cap)} USD, since the spend "
                f"so far is {usd(st.spent, 4)} USD, the worst case reserved for the requests in flight is "
                f"{usd(st.reserved, 4)} USD and the smallest worst case of an open read is {usd(min(need), 4)} USD.")

    def collect_pass(self):
        """One pass of collection. It collects every created batch that has ended and looks for the batches of
        unresolved creations in the Batches list. Its collection work begins with a control call, and each control
        call first ends the due waits, so they end before any collection work. The pass ends them once more at its
        end, for a wait that fell due during its last call. Each failure is journalled as a stop when it is
        recognized, and keeps none of the rest from running. It returns whether anything failed."""
        failed = self.collect()
        failed |= self.reconcile()
        self.end_due_waits()
        return failed

    def failure(self, stop):
        """Journal a failure of collection as a stop, before the next call, and return True."""
        self.record_stop(str(stop))
        return True

    def collect(self):
        """Record the results of every created batch that has ended. A failure to collect one batch keeps none of the
        others from being collected. It returns whether anything failed."""
        failed = False
        for s in sorted(self.state().known, key=lambda s: s.seq):
            try:
                self.collect_batch(s)
            except StepStop as stop:
                failed = self.failure(stop)
        return failed

    def collect_batch(self, s):
        """Record the results of the batch of submission s if it has ended. StepStop when that fails, or when the
        batch has not ended an hour after it expired."""
        b = self.control("batch retrieve", functools.partial(self.client.messages.batches.retrieve, s.batch_id))
        if b.processing_status == "ended":
            self.record(s, self.control("batch results", functools.partial(
                fetch_results, self.client, b, set(s.custom_ids))))
        elif self.now() > b.expires_at.timestamp() + EXPIRY_SLACK_S:
            raise StepStop(f"The step stopped because batch {s.seq} ({s.batch_id}) has not ended an hour after it "
                           f"expired, which the Batches API does not allow.")

    def reconcile(self):
        """Look for the batch of each unresolved creation in the Batches list, newest first, one page per control call.
        The first page is read with no cursor, and each later one with after_id set to the last_id of the page before,
        while that page has_more. The batches of a page are looked at before the next page is read, so a batch matched
        on a page already read is adopted even when a later page fails. A listed batch of an unresolved creation's
        size that has ended is matched by its results, and adopted when matches() finds that they are exactly the
        creation's custom ids, all in this run folder's namespace. A batch that has not ended cannot be matched yet,
        and no listed batch extends a wait. The list is read on every pass while any creation is unresolved, so a
        creation whose wait has ended is still adopted when its batch is listed. A failed page ends the reading, and a
        failure to fetch the results of one listed batch keeps none of the others from being looked at. It returns
        whether anything failed."""
        failed, after = False, {}
        while self.state().unresolved:
            try:
                page = self.control("batch list", functools.partial(self.client.messages.batches.list,
                                                                    limit=LIST_PAGE, **after))
            except StepStop as stop:
                return self.failure(stop)
            st = self.state()
            known = {s.batch_id for s in st.subs.values() if s.batch_id} | self.foreign
            sizes = {len(s.custom_ids) for s in st.unresolved}
            for b in page.data:     # a batch's custom ids are in its results, which exist once it has ended
                if b.id not in known and batch_total(b) in sizes and b.processing_status == "ended":
                    failed |= self.adopt(b)
            if not (page.has_more and page.last_id):
                break
            after = {"after_id": page.last_id}
        return failed

    def adopt(self, b):
        """Adopt the listed batch b, which has ended, when its results are those of an unresolved creation. It returns
        whether fetching them failed."""
        try:
            rows = self.control("batch results", functools.partial(fetch_all_results, self.client, b))
        except StepStop as stop:
            return self.failure(stop)
        ids = [row.custom_id for row in rows]
        s = next((s for s in self.state().unresolved if matches(ids, s, self.ns) is None), None)
        if s is None:
            self.foreign.add(b.id)
            return False
        self.event({"event": "created", "seq": s.seq, "batch_id": b.id, "adopted": True})
        self.say(f"Batch {s.seq} was created as {b.id} although its answer was lost. It is adopted.")
        self.record(self.state().subs[s.seq], rows)
        return False

    def record(self, s, rows):
        """Record the results of batch s by custom id, one line per call, then every read that has ended."""
        st = self.state()
        lines = [self.call_line(s, row, st) for row in sorted(rows, key=lambda row: row.custom_id)
                 if row.custom_id not in st.recorded]
        append_jsonl(self.p_calls, lines)
        self.calls.extend(lines)
        self.write_reads()
        self.write_ledger()
        stops = [x["stop"] for x in lines if x["stop"]]
        if stops:
            self.write_stopped()
            for reason in stops:
                self.say(reason)
        n = {o: sum(x["outcome"] == o for x in lines) for o in (VALID, FAILED, UNANSWERED, REJECTED)}
        self.say(f"Batch {s.seq} ({s.batch_id}) ended with these calls: {n[VALID]} valid, {n[FAILED]} failed "
                 f"attempts, {n[UNANSWERED]} not answered, {n[REJECTED]} rejected. Spent {usd(self.state().spent, 4)} "
                 f"USD of {usd(self.cap)} USD.")

    def call_line(self, s, row, st):
        """The record of one call. Its stop field holds the reason when the call stops the step."""
        i = index_of(row.custom_id)
        r, res, v = self.reads[i], row.result, st.views[i]
        spec, kind = SETUPS[r["setup"]], classify_result(res)
        line = {"custom_id": row.custom_id, "index": i, "item_id": r["item_id"], "setup": r["setup"],
                "call": v.calls + 1, "attempt": None, "batch_id": s.batch_id, "seq": s.seq, "epoch": st.epoch,
                "model": spec.model, "effort": spec.effort, "request_sha256": r["request_sha256"],
                "result_type": res.type, "outcome": kind, "stop_reason": None, "error_type": None,
                "error_message": None, "usage": None, "counted_input_tokens": None, "cost_usd": None, "answer": None,
                "parsed": None, "parse_error": None, "message_id": None, "model_reported": None, "stop": None,
                "t": round(self.now(), 3)}
        if kind == ANSWERED:
            m = res.message
            usage = m.usage.to_dict(mode="json")
            outcome, parsed, why = judge(m, r["setup"])
            counted = s.counts[row.custom_id]       # the count its reserve rests on, from its submit event
            line.update(attempt=v.attempts + 1, outcome=outcome, stop_reason=m.stop_reason, usage=usage,
                        counted_input_tokens=counted,
                        cost_usd=money(call_cost(spec.model, usage["input_tokens"], usage["output_tokens"])),
                        answer=answer_text(m), parsed=parsed, parse_error=why, message_id=m.id, model_reported=m.model)
            if not usage_within(usage, counted):
                line["stop"] = (f"The step stopped because call {row.custom_id} was billed beyond the worst case "
                                f"reserved for it ({usage.get('input_tokens')} input tokens against {counted} counted, "
                                f"{usage.get('output_tokens')} output tokens, and cache tokens "
                                f"{usage.get('cache_creation_input_tokens') or 0} and "
                                f"{usage.get('cache_read_input_tokens') or 0}), so the cap no longer holds by "
                                f"construction.")
            return line
        error_type, message = result_error(res)
        line["error_type"], line["error_message"] = error_type, None if message is None else redact(message)
        what = res.type + (f" with {error_type}" if error_type else "")
        if kind == UNANSWERED and v.run + 1 >= UNANSWERED_STOP:
            line["stop"] = (f"The step stopped because item {r['item_id']} of set-up {r['setup']} had {v.run + 1} "
                            f"calls in a row that the API did not answer (the last one {what}).")
        if kind == REJECTED:
            line["stop"] = (f"The step stopped because the API rejected call {row.custom_id} of item {r['item_id']} "
                            f"({what}), which is a harness or account error.")
        return line

    def write_reads(self):
        """Write reads.jsonl whole, one line per read that has ended, in the order of the items file. It is derived
        from calls.jsonl and journal.jsonl alone, so a read that ended as CREATION_UNRESOLVED takes the answers of its
        creation's batch once the batch is adopted. A line's failure says why a read ended without a valid read, and
        its t is when the record that ended the read was written."""
        st, by_read = self.state(), {}
        for c in self.calls:
            by_read.setdefault(c["index"], []).append(c)
        lines = []
        for i, v in enumerate(st.views):
            if not v.status:
                continue
            r, calls, spec = self.reads[i], by_read.get(i, []), SETUPS[self.reads[i]["setup"]]
            answered = [c for c in calls if c["outcome"] in (VALID, FAILED)]
            valid = next((c for c in answered if c["outcome"] == VALID), None)
            lines.append({
                "index": i, "item_id": r["item_id"], "setup": r["setup"], "model": spec.model,
                "effort": spec.effort, "status": v.status, "failure": v.failure,
                **({k: valid["parsed"][k] for k in spec.fields} if valid else {k: None for k in spec.fields}),
                "custom_id": valid["custom_id"] if valid else None, "attempts": len(answered), "calls": len(calls),
                "failed_attempts": [{"custom_id": c["custom_id"], "stop_reason": c["stop_reason"],
                                     "parse_error": c["parse_error"]} for c in answered if c["outcome"] == FAILED],
                "cost_usd": money(sum((call_spend(c) for c in calls), Decimal(0))),
                "request_sha256": r["request_sha256"], "field_png": r["field_png"], "context_png": r["context_png"],
                "t": v.ended_t})
        write_text(self.p_reads, "".join(json.dumps(line) + "\n" for line in lines))


# ----- entry points ----------------------------------------------------------------------------------------------

def print_line(text):
    print(time.strftime("%Y-%m-%d %H:%M:%S "), text, sep="", flush=True)


def dry_run(run_dir, plan, ns, cap, max_inflight, say):
    """Write the batch plan of a dry run. Input tokens need the token-counting endpoint, so its worst cases hold the
    output part only (16,000 tokens at batch prices). Every line passed to say is redacted here."""
    say = redacting(say)
    out_part = {name: call_cost(spec.model, 0, MAX_TOKENS) for name, spec in SETUPS.items()}
    batches, rest, seq = [], list(plan["reads"]), 0
    while rest:
        taken, size = pack(rest, ns, seq)
        batches.append({"seq": seq, "requests": len(taken), "bytes": size,
                        "worst_case_output_part_usd": money(sum((out_part[r["setup"]] for r in taken), Decimal(0))),
                        "custom_ids": [custom_id(ns, seq, r["index"]) for r in taken]})
        rest, seq = rest[len(taken):], seq + 1
    wave, reserve = 0, Decimal(0)
    for r in plan["reads"]:
        if (max_inflight is None or wave < max_inflight) and reserve + out_part[r["setup"]] <= cap:
            wave, reserve = wave + 1, reserve + out_part[r["setup"]]
    setups = {}
    for r in plan["reads"]:
        spec = SETUPS[r["setup"]]
        x = setups.setdefault(r["setup"], {"model": spec.model, "effort": spec.effort, "reads": 0,
                                           "request_bytes_min": None, "request_bytes_max": 0,
                                           "worst_case_output_part_usd": money(out_part[r["setup"]])})
        x["reads"] += 1
        x["request_bytes_min"] = min(x["request_bytes_min"] or r["request_bytes"], r["request_bytes"])
        x["request_bytes_max"] = max(x["request_bytes_max"], r["request_bytes"])
    total = sum((out_part[r["setup"]] for r in plan["reads"]), Decimal(0))
    report = {"namespace": ns, "identity": plan["identity"], "cap_usd": money(cap), "max_inflight": max_inflight,
              "batch_bytes_max": BATCH_BYTES_MAX, "reads": len(plan["reads"]), "setups": setups,
              "worst_case_output_part_usd": money(total), "first_wave_reads": wave, "batches": batches,
              "note": "Input tokens are counted with the token-counting endpoint when the step runs, so these worst "
                      "cases hold the output part only."}
    write_json(run_dir / "dry_run.json", report)
    for name, x in setups.items():
        say(f"{name}: {x['reads']} reads to {x['model']} at effort {x['effort']}, requests of {x['request_bytes_min']} "
            f"to {x['request_bytes_max']} bytes, worst case {usd(out_part[name], 4)} USD per read before input tokens.")
    say(f"{len(plan['reads'])} reads in {len(batches)} batches of at most {BATCH_BYTES_MAX / 1e6:.0f} MB. Their worst "
        f"case before input tokens is {usd(total)} USD, and {wave} reads fit in the first wave under the cap of "
        f"{usd(cap)} USD. The plan is in {run_dir / 'dry_run.json'}.")
    return 0


@entry_point
def run(items, run_dir, cap_usd, max_inflight=None, dry=False, client_factory=None, now=time.time, sleep=time.sleep,
        say=print_line):
    """The run command. A first run checks every input before it touches the run folder. Every run takes the run
    folder's lock before it reads any state, and a folder whose journal is lost or whose first line is not the step's
    record is refused before anything is written (load_journal()). A first run records the step as the journal's first
    line, with cap_usd as the step's cap, before any other state. A restart under another cap refuses to start. A
    restart reads no input before it collects, and Step reads the inputs only to build a new request. A dry run reads
    every input, and on a folder with a step it checks them against the step."""
    say, run_dir = redacting(say), Path(run_dir)
    # A folder with no journal is a first run, as far as can be known before the lock, which reads its inputs first.
    inputs = None if (run_dir / JOURNAL).exists() else read_inputs(items)
    run_dir.mkdir(parents=True, exist_ok=True)
    with run_dir_lock(run_dir, "this runner did not start"):
        journal = load_journal(run_dir)
        if journal and cap_usd != step_cap(journal):
            raise InputError(f"The step in {run_dir} has a cap of {money(step_cap(journal))} USD, so this runner did "
                             f"not start under a cap of {money(cap_usd)} USD. Only reader_api.py reopen --run-dir "
                             f"{run_dir} --reason TEXT --cap-usd X changes the cap.")
        if dry or not journal:
            prompts, plan = inputs or read_inputs(items)
            if journal and (plan["identity"], plan["reads"]) != (journal[0]["identity"], journal[0]["reads"]):
                raise InputError(f"The run folder {run_dir} holds a different step, so its items file, images or "
                                 f"prompts differ.")
            if dry:     # with no step yet, the namespace is a sample, since the step draws its own when it begins
                write_templates(run_dir, prompts)
                ns = journal[0]["namespace"] if journal else secrets.token_hex(16)
                return dry_run(run_dir, plan, ns, cap_usd, max_inflight, say)
            begin_step(run_dir, plan, cap_usd, now)
        return Step(run_dir, items, cap_usd, max_inflight, client_factory(), now, sleep, say).run()


@entry_point
def status(run_dir, say=print):
    """The status command, offline, from the records alone. It reads without the lock, so it works while a step runs."""
    say, run_dir = redacting(say), Path(run_dir)
    journal = load_journal(run_dir)
    if not journal:
        say(f"No step has started in {run_dir}.")
        return 1
    calls = load_jsonl(run_dir / "calls.jsonl")
    cap = step_cap(journal)
    s, st = summarize(journal, calls, cap), derive(journal, calls)
    r, b = s["reads"], s["batches"]
    setups = ", ".join(f"{name} ({x['model']}, effort {x['effort']})"     # as the step's identity recorded them
                       for name, x in journal[0]["identity"]["setups"].items())
    say(f"Step in {run_dir}, with the set-ups {setups}. Its custom ids begin with the namespace "
        f"{journal[0]['namespace']}.")
    say(f"Reads: {r['reads']} in all, {r['valid']} valid, {r['failed']} failed, {r['open']} open, {r['in_flight']} in flight."
        + (f" {r['creation_unresolved']} of the failed reads ended with the reason {CREATION_UNRESOLVED}."
           if r["creation_unresolved"] else ""))
    for name, x in s["setups"].items():
        say(f"  {name}: {x['valid']} valid, {x['failed']} failed, {x['open']} open. Calls: {x['answered']} answered, "
            f"{x['unanswered']} not answered, {x['rejected']} rejected. Tokens {x['input_tokens']} in and "
            f"{x['output_tokens']} out, {usd(Decimal(x['spent_usd']), 4)} USD.")
    say(f"Batches: {b['submitted']} submitted, {b['created']} created ({b['adopted']} adopted), {b['in_flight']} in "
        f"flight, {b['unresolved']} unresolved, {b['not_created']} not created, {b['resolved']} resolved by the owner.")
    say(f"Spent {usd(st.spent, 4)} USD of a cap of {usd(cap)} USD. Worst case in flight {usd(st.reserved, 4)} USD. "
        f"Reopens: {st.epoch}.")
    if st.stopped or st.unresolved:
        for line in stop_lines(st, run_dir) if st.stopped else stop_lines(st, run_dir)[:-1]:
            say(line)
    if (run_dir / "DONE.txt").exists():
        say((run_dir / "DONE.txt").read_text(encoding="utf-8").strip())
    return 0


def _reason(reason, command):
    """The owner's reason on one line, or InputError when there is none."""
    reason = " ".join(str(reason).split())
    if not reason:
        raise InputError(f"A {command} needs the owner's reason, so nothing was recorded.")
    return reason


@entry_point
def reopen(run_dir, reason, cap_usd=None, now=time.time, say=print_line):
    """The reopen command. It records an explicit reopen of a stopped step with the owner's reason, under the run
    folder's lock, and only after it does the step submit again. The reopen event records the step's cap from then
    on, which is cap_usd when it is given. A cap below the spend already committed, the spend so far plus the worst
    case reserved for the requests in flight, unresolved ones included, is refused, and nothing is recorded."""
    say, run_dir = redacting(say), Path(run_dir)
    reason = _reason(reason, "reopen")
    if not run_dir.is_dir():
        say(f"No step has started in {run_dir}.")
        return 1
    with run_dir_lock(run_dir, "the reopen was not recorded"):
        journal = load_journal(run_dir, repair=True)
        if not journal:
            say(f"No step has started in {run_dir}.")
            return 1
        p_journal = run_dir / JOURNAL
        st = derive(journal, load_jsonl(run_dir / "calls.jsonl", repair=True))
        if not st.stopped:
            say(f"The step in {run_dir} is not stopped, so there is nothing to reopen.")
            return 1
        if cap_usd is not None and cap_usd < st.spent + st.reserved:
            say(f"The reopen was not recorded, because the cap of {money(cap_usd)} USD is below the spend that the step "
                f"in {run_dir} has committed, {money(st.spent)} USD spent and {money(st.reserved)} USD reserved for its "
                f"requests in flight, unresolved ones included.")
            return 1
        cap = step_cap(journal) if cap_usd is None else cap_usd
        append_jsonl(p_journal, [{"event": "reopen", "epoch": st.epoch + 1, "reason": reason, "cap_usd": money(cap),
                                  "cleared": st.stops, "t": round(now(), 3)}])
        (run_dir / "STOPPED.txt").unlink(missing_ok=True)
        say(f"The step in {run_dir} is reopened (reopen {st.epoch + 1}) with a cap of {money(cap)} USD, and the next run "
            f"with --cap-usd {money(cap)} submits again. The owner's reason is recorded in the journal as given, "
            f"\"{reason}\".")
        if st.unresolved:
            say(f"{len(st.unresolved)} unresolved batch creations keep their reads in flight and their worst case "
                f"reserved until a listed batch is matched to them or the owner records one with reader_api.py resolve.")
        return 0


def batch_finding(client, batch_id, sub, ns):
    """(the batch's id, None) when batch batch_id has ended and its results hold exactly the custom ids of unresolved
    creation sub, all in the namespace ns, else (None, the sentence that says why the reader does not adopt it)."""
    try:
        b = client.messages.batches.retrieve(batch_id)
        if b.processing_status != "ended":
            return None, (f"Batch {batch_id} has not ended, and its custom ids can be checked only in its results, "
                          f"which exist once it has ended.")
        rows = fetch_all_results(client, b)
    except IncompleteResults:
        return None, f"The results of batch {batch_id} arrived incomplete."
    except (anthropic.APIError, httpx2.RequestError) as exc:
        return None, f"The API answered the check of batch {batch_id} with {describe(exc)}."
    why = matches([row.custom_id for row in rows], sub, ns)
    return (b.id, None) if why is None else (None, f"Batch {batch_id} is not the batch of creation {sub.seq}, because {why}.")


@entry_point
def resolve(run_dir, seq, reason, batch_id, client_factory=None, now=time.time, say=print_line):
    """The resolve command. It records the batch that the owner found for an unresolved creation in the Batches list
    of the Anthropic Console, as its own event in the journal, under the run folder's lock. The reader retrieves the
    batch and records it only when it has ended and its results hold exactly the creation's custom ids, all in the run
    folder's namespace, and the next run collects it. The creation may still wait for its batch, or its wait may have
    ended. Nothing else resolves a creation, because no answer proves that a batch does not exist. A stopped step stays
    stopped until a reopen."""
    say, run_dir = redacting(say), Path(run_dir)
    reason = _reason(reason, "resolve")
    batch_id = "" if batch_id is None else str(batch_id).strip()
    if not batch_id:
        raise InputError("The batch id is empty, so nothing was recorded.")
    if not run_dir.is_dir():
        say(f"No step has started in {run_dir}.")
        return 1
    with run_dir_lock(run_dir, "the resolve was not recorded"):
        journal = load_journal(run_dir, repair=True)
        if not journal:
            say(f"No step has started in {run_dir}.")
            return 1
        ns, p_journal = journal[0]["namespace"], run_dir / JOURNAL
        calls = load_jsonl(run_dir / "calls.jsonl", repair=True)
        sub = next((s for s in derive(journal, calls).unresolved if s.seq == seq), None)
        if sub is None:
            say(f"Creation {seq} of the step in {run_dir} is not unresolved, so nothing was recorded.")
            return 1
        batch_id, why = batch_finding(client_factory(), batch_id, sub, ns)
        if why is not None:
            say(why + " Nothing was recorded.")
            return 1
        ev = {"event": "resolve", "seq": seq, "batch_id": batch_id, "reason": reason, "t": round(now(), 3)}
        append_jsonl(p_journal, [ev])
        st = derive(journal + [ev], calls)
        if (run_dir / "STOPPED.txt").exists():
            write_text(run_dir / "STOPPED.txt", "\n".join(stop_lines(st, run_dir)) + "\n")
        say(f"Creation {seq} is resolved as batch {batch_id}, and the next run records its results. The owner's "
            f"reason is recorded in the journal as given, \"{reason}\".")
        if st.stopped:
            say(f"The step is stopped, so it submits again only after reader_api.py reopen --run-dir {run_dir} "
                f"--reason TEXT.")
        return 0


def _usd_arg(text):
    try:
        x = Decimal(text)
    except InvalidOperation:
        raise argparse.ArgumentTypeError("not a number") from None
    if not x.is_finite() or x <= 0:
        raise argparse.ArgumentTypeError("must be a positive amount")
    return x


def _count_arg(text):
    if not (text.isascii() and text.isdigit()) or int(text) < 1:
        raise argparse.ArgumentTypeError("must be a whole number of at least 1")
    return int(text)


def _seq_arg(text):
    if not (text.isascii() and text.isdigit()):
        raise argparse.ArgumentTypeError("must be a whole number")
    return int(text)


class Parser(argparse.ArgumentParser):
    """An argument parser whose messages are redacted of the key, since an error message repeats the bad value."""

    def _print_message(self, message, file=None):
        super()._print_message(redact(message) if message else message, file)


def parser():
    setups = ", ".join(f"{name} ({s.model}, effort {s.effort}, {s.prompt_file.name} block {s.block}, {s.image_px} px)"
                       for name, s in SETUPS.items())
    p = Parser(prog="reader_api.py", allow_abbrev=False, description=(
        f"Send the PATHfinder round-2 reads through the Anthropic Message Batches API, report a step's status, "
        f"reopen a stopped step, or record the batch the owner found for an unresolved batch creation. The set-ups, "
        f"each with its model, effort, prompt file and block, and the side of the square PNG on which check_api.py "
        f"counts it, are {setups}."))
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run", allow_abbrev=False, help="run or resume a step", description=(
        "Run a step, or resume it with the same items file and the same cap. The first run records the step's cap, a "
        "later run under another cap refuses to start, and only reopen --cap-usd changes the cap. --max-inflight may "
        "change on a restart. A restart collects its batches without its inputs, which it reads only to send "
        "something new. A stopped step only collects its batches in flight until the owner reopens it. Before the "
        "paid run, check_api.py --items ITEMS counts the request of the first read of each set-up of the items file, "
        "at no charge. The run itself counts its requests before it submits them."))
    r.add_argument("--items", required=True, type=Path,
                   help="the items file, one JSON object per line, with an evidence path for a set-up with evidence")
    r.add_argument("--run-dir", required=True, type=Path, help="the step's run folder, made if missing")
    r.add_argument("--cap-usd", required=True, type=_usd_arg,
                   help="the step's cap on real spend, in USD, which every later run of the step repeats")
    r.add_argument("--max-inflight", type=_count_arg, default=None,
                   help="the most requests in flight at once, unresolved ones included, by default as many as the cap allows")
    r.add_argument("--dry-run", action="store_true",
                   help="build every request and write the templates and the batch plan, with no key and no network")
    s = sub.add_parser("status", allow_abbrev=False, help="print a step's counts, spend and stops, offline",
                       description="Print a step's counts, spend and stops from its records, offline.")
    s.add_argument("--run-dir", required=True, type=Path, help="the step's run folder")
    o = sub.add_parser("reopen", allow_abbrev=False, help="reopen a stopped step with the owner's reason", description=(
        "Record an explicit reopen of a stopped step with the owner's reason, and with --cap-usd a new cap for the "
        "step. Only after it does the step submit again. A cap below the spend already committed, the spend so far "
        "plus the worst case reserved for the requests in flight, is refused. Unresolved batch creations keep their "
        "reads in flight and their worst case reserved."))
    o.add_argument("--run-dir", required=True, type=Path, help="the step's run folder")
    o.add_argument("--reason", required=True, help="the owner's reason, recorded in the journal")
    o.add_argument("--cap-usd", type=_usd_arg, default=None,
                   help="the step's new cap on real spend, in USD, by default the cap it has")
    v = sub.add_parser("resolve", allow_abbrev=False, help="record the batch the owner found for an unresolved creation",
                       description=(
        "Record the batch that the Batches list in the Anthropic Console shows for an unresolved batch creation, as "
        "its own event in the journal. The reader retrieves that batch and records it only when it has ended and its "
        "results hold exactly the creation's custom ids, all in the run folder's namespace. A stopped step stays "
        "stopped until a reopen."))
    v.add_argument("--run-dir", required=True, type=Path, help="the step's run folder")
    v.add_argument("--submission", required=True, type=_seq_arg, metavar="N",
                   help="the number of the unresolved creation, as STOPPED.txt names it")
    v.add_argument("--batch", required=True, metavar="ID", help="the id of the batch the Console shows for the creation")
    v.add_argument("--reason", required=True, help="the owner's reason, recorded in the journal")
    return p


@entry_point
def main(argv=None):
    a = parser().parse_args(argv)
    factory = lambda: make_client(load_key())
    try:
        if a.command == "status":
            return status(a.run_dir)
        if a.command == "reopen":
            return reopen(a.run_dir, a.reason, a.cap_usd)
        if a.command == "resolve":
            return resolve(a.run_dir, a.submission, a.reason, a.batch, client_factory=factory)
        return run(a.items, a.run_dir, a.cap_usd, a.max_inflight, a.dry_run, client_factory=factory)
    except ReaderError as e:
        print(e, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("The reader was interrupted. Its records are kept, and the same command resumes the step.", file=sys.stderr)
        return 130
    except Exception:
        print(redact(traceback.format_exc()), file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
