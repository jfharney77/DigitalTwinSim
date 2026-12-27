#!/usr/bin/env python3
"""Prefill beside in-flight decode, chunked or split: the tables (DCI-303).

A second implementation of the arithmetic in
``NvidiaTriton/backend/app/prefill.py``. It shares no code with the backend
and imports nothing from it: the constants are typed again here, the sums are
exact rationals (``fractions.Fraction``), and the longest hidden prompt is the
root of a quadratic where the backend bisects.
``NvidiaTriton/backend/tests/test_prefill.py`` loads this file by path and
compares every row.

The model (derivation: ``NvidiaTriton/spec_prefill.md``). One iteration that
decodes ``B`` sequences of mean context ``c`` and also runs ``C`` prompt tokens
from prompts of length ``P``::

    memory time   t_m = (W + B c k) / beta
    compute time  t_c = (B 2N + C (2N + 2 L d P)) / (mu F_peak)
    step          t   = max(t_m, t_c)        (overlap; the additive bound is t_m + t_c)

Sourced: beta = 3.35 TB/s and 1,979 teraFLOPS of BFLOAT16 "with sparsity"
(NVIDIA's H100 page, H100 SXM column). Estimates: the dense rate as half the
listed one, mu = 0.6, the 8B model and its shape, the reply lengths, B = 32,
and the 400 Gb/s link.

    python3 tools/triton_prefill_tables.py           # the table
    python3 tools/triton_prefill_tables.py --json    # the same, as JSON
"""

from __future__ import annotations

import json
import math
import sys
from fractions import Fraction as Fr

PARAMS = 8 * 10**9  # N
WEIGHTS = 2 * PARAMS  # W, bytes at 16 bits
KV = 2 * 32 * 8 * 128 * 2  # k, bytes a token
BETA = 3_350 * 10**9  # bytes/s
LISTED_BF16 = 1_979 * 10**12  # FLOP/s, "with sparsity"
DENSE = Fr(LISTED_BF16, 2)  # estimate: half
MU = Fr(6, 10)  # estimate
LAYERS = 32
WIDTH = 4_096
BATCH = 32
REPLY = Fr(16 + 512, 2)  # mean reply, tokens
LINK = 50 * 10**9  # bytes/s, a 400 Gb/s port
NVLINK = 900 * 10**9  # bytes/s, NVIDIA's interconnect row
PROMPTS = (512, 1_024, 2_048, 4_096, 8_192)


def rate(mu=MU):
    return mu * DENSE


def token_flop(p):
    """FLOP for one prompt token of a P-token prompt: the weights' pass plus
    causal attention averaged over the prompt."""
    return 2 * PARAMS + 2 * LAYERS * WIDTH * p


def context(p):
    return p + REPLY / 2


def memory_s(p, batch=BATCH):
    return Fr(WEIGHTS + batch * context(p) * KV, BETA)


def compute_s(p, chunk, batch=BATCH, mu=MU):
    return (batch * 2 * PARAMS + chunk * token_flop(p)) / rate(mu)


def need(p, batch=BATCH):
    """Prompt tokens a step that keep the slots fed: B P / R."""
    return batch * Fr(p) / REPLY


def free(p, batch=BATCH, mu=MU):
    """Prompt tokens a step whose arithmetic fits under the memory time."""
    return max(Fr(0), (rate(mu) * memory_s(p, batch) - batch * 2 * PARAMS) / token_flop(p))


def hidden_limit(batch=BATCH, mu=MU, frozen=False):
    """The prompt length where need(P) meets free(P). With ``frozen`` the
    memory time is held at its 512-token value (the mistake)."""
    f = rate(mu)
    a = Fr(2 * LAYERS * WIDTH * batch) / REPLY
    if frozen:
        b = Fr(2 * PARAMS * batch) / REPLY
        c = batch * 2 * PARAMS - f * memory_s(512, batch)
    else:
        b = Fr(2 * PARAMS * batch) / REPLY - f * batch * KV / BETA
        c = batch * 2 * PARAMS - f * Fr(WEIGHTS + batch * (REPLY / 2) * KV, BETA)
    disc = b * b - 4 * a * c
    return (-float(b) + math.sqrt(float(disc))) / (2 * float(a))


def row(p, batch=BATCH, mu=MU):
    tm = memory_s(p, batch)
    c = need(p, batch)
    tc = compute_s(p, c, batch, mu)
    step = max(tm, tc)
    chunked = batch / (REPLY * step)
    prefill = p * token_flop(p) / rate(mu)
    # A decode-only step is still a roofline: with enough sequences (or a low
    # enough mu) the decode tokens' own arithmetic outlasts the memory time.
    split_step = max(tm, compute_s(p, 0, batch, mu))
    decode = batch / (REPLY * split_step)
    ratio = decode * prefill
    whole = max(tm, compute_s(p, p, batch, mu))
    return {
        "promptTokens": p,
        "needTokensPerStep": float(c),
        "freeTokensPerStep": float(free(p, batch, mu)),
        "memoryMs": float(tm * 1000),
        "chunkedStepMs": float(step * 1000),
        "additiveStepMs": float((tm + tc) * 1000),
        "chunkedRequestsPerS": float(chunked),
        "wholeStepMs": float(whole * 1000),
        "splitStepMs": float(split_step * 1000),
        "splitPrefillMs": float(prefill * 1000),
        "prefillGpusPerDecodeGpu": float(ratio),
        "splitRequestsPerSPerGpu": float(decode / (1 + ratio)),
        "kvBytes": p * KV,
        "kvLinkMs": float(Fr(p * KV, LINK) * 1000),
        "kvNvlinkMs": float(Fr(p * KV, NVLINK) * 1000),
    }


def attempt(mode="chunked", p=4_096, batch=BATCH, chunk=None, decode_gpus=1, prefill_gpus=0, mu=MU):
    """One reader-chosen configuration at full decode load: the prefill lab
    and the utilisation control (``app/prefill_lab.py``), worked again.

    Steady state: the server runs a = min(C, need) prompt tokens a step on
    average, so a share a / C of the steps carry a full budget C and the rest
    carry none. Requests finish at a / P per mean step. Split: the decode side
    runs B / (R t(0)) per decode GPU, the prefill side 1 / t_prefill per
    prefill GPU, and the slower side sets the pool's rate."""
    mu = Fr(mu)
    tm = memory_s(p, batch)

    def t(c):
        return max(tm, compute_s(p, c, batch, mu))

    # One prompt alone on a prefill GPU: its arithmetic, or one read of the
    # weights and half the prompt's cache, whichever is longer.
    tp = max(p * token_flop(p) / rate(mu), Fr(WEIGHTS + Fr(p, 2) * KV, BETA))
    if mode == "split":
        dec = decode_gpus * batch / (REPLY * t(0))
        pre = prefill_gpus / tp
        r = min(dec, pre)
        gpus = decode_gpus + prefill_gpus
        return {
            "slowestGapMs": float(t(0) * 1000),
            "meanGapMs": float(t(0) * 1000),
            "requestsPerSPerGpu": float(r / gpus) if gpus else 0.0,
            "loneFirstTokenMs": float((tp + Fr(p * KV, LINK)) * 1000),
        }
    if mode == "whole":
        c = Fr(p)
    elif chunk is not None:
        c = Fr(chunk)
    else:
        c = max(Fr(math.floor(free(p, batch, mu))), need(p, batch))
    a = min(c, need(p, batch))
    mean = (a / c) * t(c) + (1 - a / c) * t(0)
    return {
        "slowestGapMs": float(t(c) * 1000),
        "meanGapMs": float(mean * 1000),
        "requestsPerSPerGpu": float(a / p / mean),
        "loneFirstTokenMs": float(math.ceil(Fr(p) / c) * t(c) * 1000),
    }


def compute_bound_requests_per_s(p, mu=MU):
    """Past the hidden limit a chunked GPU's rate has no B in it: every
    request costs 2N R FLOP of decode and P (2N + 2 L d P) of prefill."""
    return float(rate(Fr(mu)) / (2 * PARAMS * REPLY + p * token_flop(p)))


def table(batch=BATCH, mu=MU):
    return [row(p, batch, mu) for p in PROMPTS]


def main(argv):
    out = {
        "rows": table(),
        "hiddenLimitTokens": hidden_limit(),
        "hiddenLimitFrozenTokens": hidden_limit(frozen=True),
        "hiddenLimitByMu": {str(float(m)): hidden_limit(mu=m) for m in (Fr(4, 10), MU, Fr(8, 10))},
    }
    if "--json" in argv:
        print(json.dumps(out, indent=1))
        return 0
    print(
        "prompt  need  free   t_m ms  chunked ms  additive ms  req/s  whole ms"
        "  prefill ms  ratio  split req/s/GPU  KV MB  400G ms"
    )
    for r in out["rows"]:
        print(
            f"{r['promptTokens']:>6}  {r['needTokensPerStep']:>4.0f}  {r['freeTokensPerStep']:>4.0f}"
            f"  {r['memoryMs']:>6.2f}  {r['chunkedStepMs']:>10.2f}  {r['additiveStepMs']:>11.2f}"
            f"  {r['chunkedRequestsPerS']:>5.1f}  {r['wholeStepMs']:>8.1f}  {r['splitPrefillMs']:>10.1f}"
            f"  {r['prefillGpusPerDecodeGpu']:>5.2f}  {r['splitRequestsPerSPerGpu']:>15.1f}"
            f"  {r['kvBytes'] / 1e6:>5.0f}  {r['kvLinkMs']:>7.1f}"
        )
    print(f"longest hidden prompt at full decode load: {out['hiddenLimitTokens']:.0f} tokens")
    print(f"  with the memory time frozen at 512 tokens: {out['hiddenLimitFrozenTokens']:.0f}")
    for m, v in out["hiddenLimitByMu"].items():
        print(f"  at mu = {m}: {v:.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
