"""The prefill lab "Chunk, whole or split" and the utilisation control
(DCI-303). Pure.

``app/prefill.py`` serves fixed tables at the twin's own estimates. This
module answers one reader-chosen configuration: how the prompt is run (whole,
chunked, split), its length, the decode slots a GPU keeps, the chunk budget,
the GPU counts of a split pool, and ``mu``, the share of the dense rate the
arithmetic reaches. ``outcome()`` is the roofline at full decode load for
that configuration (``POST /api/prefill/attempt``); ``grade_attempt()`` grades
it against the lab (``POST /api/prefill/labs/{id}/grade``).

This twin's other three labs grade a batching ``Scenario`` through the trace
engine. A prefill configuration is not a ``Scenario`` and the roofline is not
a trace, so the lab has a grading path of its own and its own routes:
``GET /api/labs`` and ``GET /api/explain`` stay byte-identical.

The served ``finding`` on ``/api/prefill`` says to split when the target sits
between the memory time and the chunked step. That is right at the table's 32
slots. This lab lets the slots move, and then cutting them beats splitting at
every length in the table; the page says so beside the rule, and hint two
names it (``tests/test_prefill_lab.py`` checks the claim).

Steady state, per GPU that decodes, with ``B`` slots, prompts of ``P`` tokens
and replies averaging ``R``::

    need  C* = B P / R             prompt tokens a step that keep B slots fed
    budget C = chunk, or max(free, C*)   (the scheduler's rule in prefill.serve)
    a       = min(C, C*)           prompt tokens a step on average
    f       = a / C                share of steps that carry a full budget
    mean gap = f t(C) + (1 - f) t(0),  slowest gap = t(C)
    t(c)    = max(t_m, t_c(B, c))
    requests a second = (a / P) / mean gap

A whole prompt is a budget of ``P``. A split pool decodes at ``t(0)`` on
``d`` GPUs and prefills one prompt at a time on ``p`` GPUs; the slower side
sets the pool's rate. Where the budget starves the slots, or a split pool is
short of prefill GPUs, fewer than ``B`` sequences are live and the real
memory time is shorter than the ``t_m`` used here: those gaps are an upper
bound. Estimates throughout; see ``spec_prefill.md``.

The work measure is requests answered a second per GPU at full load. It is
zero with no slots, no decode GPUs or no prefill GPUs, and it is an
illustrative proxy, not a benchmark.

No FastAPI, no IO, no clock, no randomness (AST-checked).
"""

from __future__ import annotations

import math

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from . import generate as gen
from .leveling import L
from .models import Explain, PrefillAttempt, PrefillOutcome
from .prefill import (
    KV_LINK_BYTES_PER_S,
    MFU,
    compute_s,
    free_tokens,
    hidden_limit,
    mean_context,
    memory_s,
    need_tokens,
    prefill_s,
)

WHOLE = "whole"
CHUNKED = "chunked"
SPLIT = "split"


# --- the roofline for one configuration --------------------------------------


def _step_s(batch: int, chunk: float, prompt: int, mfu: float) -> float:
    return max(memory_s(batch * mean_context(prompt)), compute_s(batch, chunk, prompt, mfu))


def _hidden(batch: int, mu: float) -> float:
    """The longest hidden prompt, or 0 where no prompt hides at all (decode's
    own arithmetic already outlasts the memory time, or there are no slots;
    the bisection in ``prefill.hidden_limit`` then stops at its floor of 1)."""
    if batch == 0:
        return 0.0
    limit = hidden_limit(batch, mu)
    return 0.0 if limit <= 1.0 + 1e-9 else limit


def outcome(a: PrefillAttempt) -> PrefillOutcome:
    """The attempt at full decode load. Pure and deterministic."""
    p, b, mu = a.prompt_tokens, a.batch, a.mfu
    tm = memory_s(b * mean_context(p))
    need = need_tokens(p, b)
    free = free_tokens(p, b, mu)
    tp = prefill_s(p, mu)
    if a.mode == SPLIT:
        step = _step_s(b, 0, p, mu)
        decode = a.decode_gpus * b / (gen.MEAN_REPLY * step)
        prefill = a.prefill_gpus / tp
        rate = min(decode, prefill)
        gpus = a.decode_gpus + a.prefill_gpus
        if rate == 0:
            limited = "nothing to serve"
        else:
            limited = "decode GPUs" if decode <= prefill else "prefill GPUs"
        return PrefillOutcome(
            attempt=a,
            gpus=gpus,
            memory_ms=tm * 1e3,
            need_tokens_per_step=need,
            free_tokens_per_step=free,
            budget_tokens_per_step=0.0,
            prompt_tokens_per_step=0.0,
            hidden_limit_tokens=_hidden(b, mu),
            compute_bound=step > tm,
            mean_gap_ms=step * 1e3,
            slowest_gap_ms=step * 1e3,
            requests_per_s=rate,
            requests_per_s_per_gpu=rate / gpus if gpus else 0.0,
            prefill_ms=tp * 1e3,
            lone_first_token_ms=(tp + p * gen.KV_BYTES_PER_TOKEN / KV_LINK_BYTES_PER_S) * 1e3,
            limited_by=limited,
        )
    if a.mode == WHOLE:
        budget = float(p)
    elif a.chunk_tokens is not None:
        budget = float(a.chunk_tokens)
    else:
        budget = max(math.floor(free), need)
    avg = min(budget, need)
    f = avg / budget
    full, empty = _step_s(b, budget, p, mu), _step_s(b, 0, p, mu)
    mean = f * full + (1 - f) * empty
    rate = avg / p / mean
    if b == 0:
        limited = "nothing to serve"
    else:
        limited = "decode slots" if budget >= need else "prompt budget"
    return PrefillOutcome(
        attempt=a,
        gpus=1,
        memory_ms=tm * 1e3,
        need_tokens_per_step=need,
        free_tokens_per_step=free,
        budget_tokens_per_step=budget,
        prompt_tokens_per_step=avg,
        hidden_limit_tokens=_hidden(b, mu),
        compute_bound=full > tm,
        mean_gap_ms=mean * 1e3,
        slowest_gap_ms=full * 1e3,
        requests_per_s=rate,
        requests_per_s_per_gpu=rate,
        prefill_ms=tp * 1e3,
        lone_first_token_ms=math.ceil(p / budget) * full * 1e3,
        limited_by=limited,
    )


def measure(o: PrefillOutcome) -> dict[str, float]:
    """One configuration as named numbers, rounded to what the page shows."""
    a = o.attempt
    return {
        "requestsPerSPerGpu": round(o.requests_per_s_per_gpu, 2),
        "slowestGapMs": round(o.slowest_gap_ms, 2),
        "meanGapMs": round(o.mean_gap_ms, 2),
        "memoryMs": round(o.memory_ms, 2),
        "promptTokens": float(a.prompt_tokens),
        "batch": float(a.batch),
        "mfu": round(a.mfu, 3),
        "gpus": float(o.gpus),
        "decodeGpus": float(a.decode_gpus if a.mode == SPLIT else 1),
        "prefillGpus": float(a.prefill_gpus if a.mode == SPLIT else 0),
        "loneFirstTokenMs": round(o.lone_first_token_ms, 1),
        "hiddenLimitTokens": round(o.hidden_limit_tokens),
    }


# --- the equations the lab cites -----------------------------------------------

EXPLAINS: list[Explain] = [
    Explain(
        id="prefill-work",
        title="Requests a GPU",
        equation="requests a second per GPU = (prompt tokens run a step ÷ P) ÷ mean step ÷ GPUs",
        explanation=L(
            standard=(
                "A request needs its whole prompt run once and then one "
                "decode step for each token of its reply. In steady state "
                "the server finishes requests as fast as it runs prompts: "
                "the prompt tokens it runs a step divided by the prompt "
                "length, divided by the mean step. A split pool counts "
                "every GPU, prefill and decode. With no slots, or no GPUs "
                "on either side of a split, it is zero. Illustrative."
            ),
            novice=(
                "Every request has two parts: the model reads the whole "
                "question once, then writes the answer one piece at a "
                "time. Over a long stretch, a server can only finish "
                "requests as fast as it gets through the reading. So the "
                "twin counts how much question it reads in each round of "
                "work, turns that into whole questions, and divides by "
                "how long a round takes and by the number of GPUs used. "
                "A setup with nowhere to put a request finishes none. "
                "The figure is a yardstick for this model, not a "
                "measurement."
            ),
            expert="(a ÷ P) ÷ mean step ÷ GPUs, a = min(C, BP/R). Zero with no slots or an empty pool side.",
        ),
    ),
    Explain(
        id="prefill-step",
        title="One step: memory time or arithmetic",
        equation="step = max(t_m, t_c);  t_m = (W + κ·B·c) ÷ BW;  t_c = (B·2N + C·(2N + 2LdP)) ÷ (μ·F)",
        explanation=L(
            standard=(
                "Every step reads the weights and every live cache, and "
                "does the arithmetic for one token per slot plus the "
                "prompt tokens it carries. The twin assumes the two "
                "overlap, so the step is the longer of them. While the "
                "arithmetic fits under the memory time, prompt tokens "
                "ride for nothing; past that, every prompt token adds to "
                "every user's gap. The slowest gap is a step carrying a "
                "full budget: a whole prompt, or a whole chunk."
            ),
            novice=(
                "Each round of work has two jobs that run side by side. "
                "One is fetching the model and everyone's notes from "
                "memory. The other is the sums. The round takes as long "
                "as the slower of the two. Writing one word-piece for "
                "each person is mostly fetching, so there is spare time "
                "for sums, and a slice of somebody's question can be "
                "read in that spare time for free. A bigger slice than "
                "that makes the sums the slower job, and then everyone "
                "waits longer for their next word-piece."
            ),
            expert="Roofline, overlap assumed. Slowest gap = t at a full budget; whole prompt = budget P.",
        ),
    ),
    Explain(
        id="prefill-utilisation",
        title="How much of the GPU's arithmetic is reached",
        equation="μ = the share of the dense BFLOAT16 rate a step reaches (twin's estimate 0.6; F = 1,979 ÷ 2 teraFLOPS)",
        explanation=L(
            standard=(
                "NVIDIA lists 1,979 teraFLOPS of BFLOAT16 with sparsity "
                "for the H100 SXM. The twin takes half of it as the dense "
                "rate and assumes a step reaches 60% of that. Neither "
                "step is sourced. A higher μ shortens every compute-bound "
                "step, so the lab does not let it rise above the twin's "
                "estimate; a lower one is allowed and shows how fragile "
                "an answer is."
            ),
            novice=(
                "The GPU's published top speed for this kind of sum is a "
                "best case that real programs do not reach. The twin "
                "guesses the real programs get 60% of half that figure. "
                "Nobody has measured that guess. If you assume more, "
                "every round full of sums gets quicker on paper, so the "
                "lab will not accept a figure above the twin's guess. "
                "You may try a lower one to see whether your answer "
                "still holds if the guess is too kind."
            ),
            expert="μ ≤ 0.6 graded; F_dense = 989.5 TFLOPS is half NVIDIA's with-sparsity figure. Both estimates.",
        ),
    ),
    Explain(
        id="prefill-split",
        title="A split pool",
        equation="split requests a second = min(d·B ÷ (R·t(0)), p ÷ t_prefill);  per GPU ÷ (d + p)",
        explanation=L(
            standard=(
                "In a split pool the decode GPUs never run a prompt, so "
                "their step stays at the memory time; the prefill GPUs "
                "run one prompt at a time and ship its cache over the "
                "link. The slower side sets the pool's rate, and every "
                "GPU in the pool counts against requests per GPU."
            ),
            novice=(
                "Splitting gives the reading of questions to some GPUs "
                "and the writing of answers to others. The writers never "
                "stop to read, so their pace stays steady. But the pool "
                "can only go as fast as its slower half, and the readers "
                "do nothing else, so each GPU in the pool finishes fewer "
                "requests than a GPU that does both."
            ),
            expert="Pool rate = min(decode side, prefill side); per GPU over d + p. Decode step = t(0).",
        ),
    ),
    Explain(
        id="prefill-prompt",
        title="What a prompt costs",
        equation="FLOP a prompt token = 2N + 2LdP;  need a step C* = B·P ÷ R",
        explanation=L(
            standard=(
                "A prompt token pays the weights' pass and attention over "
                "the prompt before it, so a longer prompt costs more a "
                "token and needs more tokens a step to keep the slots "
                "fed. Short prompts hide under the memory time; the "
                "question this lab asks only exists for long ones."
            ),
            novice=(
                "Reading a word-piece of a question means a pass through "
                "the whole model plus a look back at everything read so "
                "far. Long questions cost more per word-piece and have "
                "more word-pieces, so they need a bigger share of each "
                "round. Short questions fit in the spare time and cause "
                "no trouble, which is why the lab asks about long ones."
            ),
            expert="q(P) = 2N + 2LdP; C* = BP/R. Below ~1,926 tokens at B = 32, μ = 0.6, it is free.",
        ),
    ),
]

_EQ = {e.id: e.equation for e in EXPLAINS}


# --- the lab -------------------------------------------------------------------

TARGET_GAP_MS = 12.0
WORK_FLOOR = 4.5
LAB_PROMPT = 4_096

CHUNK_WHOLE_OR_SPLIT = Lab(
    id="chunk-whole-or-split",
    title="Chunk, whole or split",
    difficulty=3,
    goal=LabGoal(
        statement=L(
            standard=(
                "Serve 4,096-token prompts beside in-flight decode so that "
                "no user ever waits more than 12 ms between two tokens, "
                "and answer as many requests a second per GPU as you can. "
                "Run the prompt whole, in chunks, or on separate GPUs."
            ),
            novice=(
                "People are sending long questions, 4,096 word-pieces "
                "each, to a GPU that is already writing answers for "
                "others. You have promised everyone that the gap between "
                "two word-pieces of their answer will never be longer "
                "than 12 thousandths of a second. Choose how the "
                "questions are read: all at once, a slice at a time, or "
                "on separate GPUs. Keep the promise and finish as many "
                "requests per GPU as you can."
            ),
            expert="P = 4,096, slowest token gap ≤ 12 ms, maximize requests/s per GPU. Whole, chunked or split.",
        ),
        constraints=[
            L(
                standard="Prompts of at least 4,096 tokens.",
                novice="Every question is at least 4,096 word-pieces long.",
                expert="P ≥ 4,096.",
            ),
            L(
                standard="The slowest gap between two of a user's tokens is at most 12 ms.",
                novice=(
                    "Even the slowest gap between two word-pieces of an "
                    "answer is 12 thousandths of a second or less."
                ),
                expert="Slowest step ≤ 12 ms.",
            ),
            L(
                standard="The utilisation estimate μ stays at the twin's 0.6 or below.",
                novice=(
                    "You may not assume the GPU's sums run faster than "
                    "the twin's guess of 0.6 of the dense rate."
                ),
                expert="μ ≤ 0.6.",
            ),
        ],
        delivered_work=L(
            standard=(
                "Delivered work must reach 4.5 requests answered a second "
                "per GPU, counting every GPU a split pool uses."
            ),
            novice=(
                "The grader counts requests finished each second and "
                "divides by every GPU you used, readers and writers "
                "alike. It needs at least 4.5."
            ),
            expert="Requests/s per GPU ≥ 4.5, all pool GPUs counted.",
        ),
    ),
    criteria=[
        Criterion(
            id="work", label="Delivered work: requests a second per GPU",
            metric="requestsPerSPerGpu", op=">=", threshold=WORK_FLOOR,
            unit="req/s", weight=2.0, guards_work=True,
            explain_id="prefill-work", equation=_EQ["prefill-work"],
            why=L(
                standard=(
                    "Requests finish only as fast as prompts are run. A "
                    "chunk smaller than the need starves the slots, a "
                    "split pool short of GPUs on either side runs at the "
                    "slower side's rate, and every pool GPU counts."
                ),
                novice=(
                    "A request is finished only after its question has "
                    "been read. If each round reads too little, the "
                    "writers run out of work. If a split pool has too few "
                    "readers or writers, it goes at the pace of the "
                    "short side. And every GPU you add counts against "
                    "the figure."
                ),
                expert="(a ÷ P) ÷ mean step ÷ GPUs. Starved budget or an unbalanced pool fails here.",
            ),
        ),
        Criterion(
            id="long-prompts", label="Prompt length",
            metric="promptTokens", op=">=", threshold=LAB_PROMPT,
            unit="tokens", explain_id="prefill-prompt",
            equation=_EQ["prefill-prompt"],
            why=L(
                standard=(
                    "Shorter prompts fit under the memory time and the "
                    "question disappears, so the length is measured, not "
                    "assumed."
                ),
                novice=(
                    "Short questions can be read in the spare time of "
                    "each round, so the problem goes away. The grader "
                    "checks the length you set rather than trusting it."
                ),
                expert="P ≥ 4,096 measured. Below ~1,926 the prompt is free.",
            ),
        ),
        Criterion(
            id="utilisation", label="Utilisation estimate μ",
            metric="mfu", op="<=", threshold=MFU, unit="",
            explain_id="prefill-utilisation", equation=_EQ["prefill-utilisation"],
            why=L(
                standard=(
                    "A higher μ shortens every compute-bound step on "
                    "paper. Raising it would pass the lab by assuming a "
                    "faster GPU, not by choosing a better schedule."
                ),
                novice=(
                    "Assuming the GPU does its sums faster makes every "
                    "busy round shorter on paper. That would be passing "
                    "by wishing, not by choosing a better plan, so the "
                    "grader stops it here."
                ),
                expert="μ ≤ 0.6. A faster assumed GPU is not a schedule.",
            ),
        ),
        Criterion(
            id="token-gap", label="Slowest gap between a user's tokens",
            metric="slowestGapMs", op="<=", threshold=TARGET_GAP_MS,
            unit="ms", weight=2.0, explain_id="prefill-step",
            equation=_EQ["prefill-step"],
            why=L(
                standard=(
                    "The slowest gap is a step carrying a full budget. A "
                    "whole 4,096-token prompt makes that step about 119 "
                    "ms; a chunk sized to the need at 32 slots makes it "
                    "15.1 ms, because past about 1,926 tokens the "
                    "arithmetic, not the memory, sets the step."
                ),
                novice=(
                    "The longest wait between two word-pieces happens in "
                    "the round that reads the most question. Reading a "
                    "whole 4,096-piece question in one round makes that "
                    "round about 119 thousandths of a second. Reading "
                    "just enough each round for 32 people still takes "
                    "15.1, because questions this long make the sums the "
                    "slower job."
                ),
                expert="t(C) = max(t_m, t_c). Whole ≈ 119 ms; chunked at C* with B = 32 is 15.1 ms.",
            ),
        ),
    ],
    objective=Objective(
        label="Requests a second per GPU", metric="requestsPerSPerGpu",
        direction="maximize", par=8.0, worst=WORK_FLOOR, unit="req/s",
        explain_id="prefill-work", equation=_EQ["prefill-work"],
    ),
    hints=[
        L(
            standard=(
                "Grade the start as it is and read the token-gap line: "
                "the step is compute-bound, so the chunk is not riding "
                "under the memory time any more."
            ),
            novice=(
                "Grade the starting setup without changing it, then read "
                "the line about the gap between word-pieces. The rounds "
                "are slow because of the sums, not the fetching: the "
                "slice of question no longer fits in the spare time."
            ),
            expert="Start fails on t_c > t_m at C* = 496 tokens, B = 32.",
        ),
        L(
            standard=(
                "The table's rule says split here, and it holds for a GPU "
                "kept at 32 slots: splitting keeps the gap at the memory "
                "time and passes. Look at what it costs per GPU, then ask "
                "what else makes a compute-bound step shorter."
            ),
            novice=(
                "The table above says to hand the reading to separate "
                "GPUs, and with 32 people per GPU that is right: it keeps "
                "the pace and passes. But look at how few requests each GPU finishes. "
                "Then ask what else would make a round full of sums take "
                "less time."
            ),
            expert="The table's rule fixes B = 32: split passes near 5 req/s/GPU. What else shortens t_c?",
        ),
        L(
            standard=(
                "Past the hidden limit a chunked GPU's requests a second "
                "are set by arithmetic alone: μF ÷ (2N·R + P·q), with no "
                "B in it. Fewer slots shorten the step "
                "without costing throughput until the step falls back to "
                "the memory time. Then lower μ to 0.4 and grade again."
            ),
            novice=(
                "When the sums are the slow part, the work for each "
                "request is the same however many people share a round, "
                "so the number finished per second does not depend on "
                "how many share. Fewer people per round makes each round "
                "shorter for free, until fetching becomes the slow part "
                "again. Afterwards, try the lower utilisation guess of "
                "0.4 and see whether your plan still keeps its promise."
            ),
            expert="Compute-bound: req/s = μF ÷ (2N·R + P·q), B-free. Cut B until t_c ≤ 12 ms; recheck at μ = 0.4.",
        ),
    ],
    start=PrefillAttempt().model_dump(by_alias=True),
)

LABS: list[Lab] = [CHUNK_WHOLE_OR_SPLIT]
LABS_BY_ID: dict[str, Lab] = {lab.id: lab for lab in LABS}


# --- answers and cheap tricks (never served) -----------------------------------

REFERENCE_SOLUTIONS: dict[str, PrefillAttempt] = {
    CHUNK_WHOLE_OR_SPLIT.id: PrefillAttempt(batch=24),
}

GAMING_ATTEMPTS: dict[str, dict[str, PrefillAttempt]] = {
    CHUNK_WHOLE_OR_SPLIT.id: {
        "zero slots": PrefillAttempt(batch=0),
        "short prompts": PrefillAttempt(prompt_tokens=512),
        "assume a faster GPU": PrefillAttempt(mfu=0.9),
        "whole prompts": PrefillAttempt(mode=WHOLE, batch=24),
        "starve the chunk": PrefillAttempt(chunk_tokens=50),
        "split with no prefill GPUs": PrefillAttempt(mode=SPLIT, decode_gpus=4, prefill_gpus=0),
        "split with too many prefill GPUs": PrefillAttempt(mode=SPLIT, decode_gpus=1, prefill_gpus=4),
    },
}


def grade_attempt(lab_id: str, attempt: PrefillAttempt) -> LabResult:
    """Grade one configuration. ``KeyError`` for an unknown lab id."""
    lab = LABS_BY_ID[lab_id]
    return grade(lab, measure(outcome(attempt)))
