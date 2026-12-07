"""Shared, offline helpers for the unify_final runs (no network, no key).

Every function here is a copy of the deployed code it names, so the requests of runs 1 to 4 are built the way the
final reader's requests (round 4 arm A3, set-up R4_scores_nine of reader build 10) were built:

  rank(), pixels_sha(), png_bytes()  AW/tool_arm_sonnet_r2/server.py rank(), pixels_sha(), png_item()
  ref_line()                         server.py text_item({"ref", "label", "cosine"})["text"]
  score_block()                      round3/stronger_reader/free/score_block.py block()
  route_t4()                         round2/t4/free/run_free.py route() with the nine-class flag (TUM)
  coef_sha256()                      round2/t4/free/run_free.py coef_sha256()
  json_bytes()                       round3/stronger_reader/free/g123/run_g123.py json_bytes()
  a3_evidence()                      R3 evidence (intro, then six pairs of reference line and PNG) + the 14th object
                                     {"text": score_intro + "\\n" + block}, run_g123.py lines 527 to 536
"""
import hashlib
import io
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FROZEN = HERE / "frozen"
C9 = ["ADI", "BACK", "DEB", "LYM", "MUC", "MUS", "NORM", "STR", "TUM"]
TUM = C9.index("TUM")
N_REFS = 6
REFUSE_COSINE = 0.999
SHARE = 0.10
H7K_FILE_SHA = "a769c34c433583f61d912a9dd4f7e45df04b5fe232c9d2c2ef4ab22515fea435"
H7K_COEF_SHA = "3825d0d39f5f9514c16556fe0333c08a2ee215a4fbccb33368bda055b75e6513"
POOL7K_SHA = "f2f6aa5f788b08e8"          # prefix of the SHA-256 of manifests/pool7k.npz in every tool arm
FROZEN_SHA = {"T4_READ_PROMPT.md": "368cdf7e320dc3c2c1404fa7eee02691c85ddfc2d4f4ff28e69586ab9152c07f",
              "evidence_intro.txt": "f720464037347e7b5607253b93596df091455564b8addfe94e832018a3c565f7",
              "score_intro.txt": "283c95d8df3f9939adee51c0c4671cbcf96f45912df439d57f73b6177489db52"}
PROMPT_NINE_SHA = "243f2ac04c036d3733d074e65c972d2cf17def9974b4ab2c95519c3eac5ff22f"   # A3 journal identity


def sha(b):
    return hashlib.sha256(b).hexdigest()


def frozen(name):
    b = (FROZEN / name).read_bytes()
    if sha(b) != FROZEN_SHA[name]:
        raise SystemExit(f"frozen/{name} differs from its recorded SHA-256")
    return b


def prompt_nine():
    """Block 0 of T4_READ_PROMPT.md, the prompt of R4_scores_nine (reader build 10 load_prompts())."""
    lines = frozen("T4_READ_PROMPT.md").decode("utf-8").split("\n")
    b = lines.index("----- BEGIN -----")
    e = lines.index("----- END -----", b)
    text = "\n".join(lines[b + 1:e])
    if sha(text.encode("utf-8")) != PROMPT_NINE_SHA:
        raise SystemExit("prompt block 0 differs from the A3 identity")
    return text


def json_bytes(obj):
    return (json.dumps(obj, indent=1) + "\n").encode("utf-8")


def pixels_sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def png_bytes(a):
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(a).save(b, format="PNG")
    return b.getvalue()


def rank(q_emb, q_pix, emb, labels, pix, label="any", exclude=()):
    s = emb @ q_emb
    ok = np.ones(len(s), bool) if label == "any" else (labels != TUM) if label == "not_TUM" else (labels == C9.index(label))
    order = [int(j) for j in np.argsort(-s, kind="stable") if ok[j] and int(j) not in exclude]
    keep, refused = [], []
    for j in order:
        (refused if (pix[j] == q_pix or s[j] > REFUSE_COSINE) else keep).append(j)
    return keep, refused, s


def ref_line(r, label, cosine):
    return json.dumps({"ref": r, "label": label, "cosine": cosine})


def retrieve(q_emb, q_pix, pool):
    """The six references of the R3 / A3 evidence: rank() with label any, the first six kept rows."""
    q = np.asarray(q_emb, np.float32)
    q = q / np.linalg.norm(q)
    keep, refused, s = rank(q, q_pix, pool["emb"], pool["label"], pool["pixel_sha256"])
    top = keep[:N_REFS]
    cos = [round(float(s[j]), 3) for j in top]
    lab = [C9[int(pool["label"][j])] for j in top]
    return {"rows": top, "cosine": cos, "label": lab,
            "lines": [ref_line(r + 1, lab[r], cos[r]) for r in range(len(top))], "refused": refused[:20]}


def score_block(pcv, pmv, phv):
    line = lambda n, p: f"{n}: " + ", ".join(f"{c} {v:.2f}" for c, v in zip(C9, p)) + f" (top: {C9[int(np.argmax(p))]})"
    return line("CONCH", pcv) + "\n" + line("MUSK", pmv) + "\n" + line("Supervised head", phv)


def a3_evidence(ref_lines, ref_pngs, block):
    intro = frozen("evidence_intro.txt").decode("utf-8")
    s_intro = frozen("score_intro.txt").decode("utf-8")
    blocks = [{"text": intro}]
    for line, png in zip(ref_lines, ref_pngs):
        blocks += [{"text": line}, {"png": png}]
    blocks.append({"text": s_intro + "\n" + block})
    assert len(blocks) == 14
    return blocks


def route_t4(lc, lm, ptum):
    """T4 route(): agreed flag, hard, safety net (top round(0.10 n) agreed non-flag by P(TUM), ties by index)."""
    fc, fm = np.isin(lc, (TUM,)), np.isin(lm, (TUM,))
    cat = np.where(fc & fm, "agreed_flag", np.where(fc ^ fm, "hard", "agreed_nonflag")).astype(object)
    rows = np.flatnonzero(~fc & ~fm)
    k = int(round(SHARE * len(rows)))
    ranked = rows[np.lexsort((rows, -ptum[rows]))]
    sn_rank = {int(r): i + 1 for i, r in enumerate(ranked)}
    cat[ranked[:k]] = "safety_net"
    return cat, sn_rank, len(rows), k


def coef_sha256(m):
    h = hashlib.sha256()
    for a in (m[0].mean_, m[0].scale_, m[-1].coef_, m[-1].intercept_):
        h.update(np.ascontiguousarray(a, dtype=np.float64).tobytes())
    return h.hexdigest()


def load_pool(path):
    b = Path(path).read_bytes()
    if not sha(b).startswith(POOL7K_SHA):
        raise SystemExit(f"{path} is not the recorded pool7k.npz")
    with np.load(io.BytesIO(b), allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
