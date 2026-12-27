"""The prefill lab "Chunk, whole or split" and the utilisation control
(DCI-303): the shared lab invariants, the lab's lesson staying true on the
roofline, a second implementation in ``tools/triton_prefill_tables.py``
agreeing with ``app/prefill_lab.py``, and the routes."""

from __future__ import annotations

import importlib.util
import itertools
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.prefill_lab as lab_module
from app import prefill as pf
from app.leveling import registry
from app.main import app as api
from app.models import PrefillAttempt
from app.prefill_lab import (
    CHUNK_WHOLE_OR_SPLIT,
    EXPLAINS,
    GAMING_ATTEMPTS,
    LABS,
    REFERENCE_SOLUTIONS,
    grade_attempt,
    measure,
    outcome,
)
from twinkit.labs import Lab, grade
from twinkit.testing import assert_engine_is_pure, assert_lab_invariants

TOOL_PATH = Path(__file__).resolve().parents[3] / "tools" / "triton_prefill_tables.py"
_spec = importlib.util.spec_from_file_location("triton_prefill_tables", TOOL_PATH)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

CLIENT = TestClient(api)
LAB_ID = CHUNK_WHOLE_OR_SPLIT.id


def _failed(a: PrefillAttempt) -> list[str]:
    return [c.id for c in grade_attempt(LAB_ID, a).criteria if not c.passed]


# --- the shared invariants ---------------------------------------------------


def test_lab_invariants():
    assert_lab_invariants(
        LABS,
        grade_attempt,
        REFERENCE_SOLUTIONS,
        explain_ids=[e.id for e in EXPLAINS],
        registry=registry(),
        parse_start=PrefillAttempt.model_validate,
        gaming_attempts=GAMING_ATTEMPTS,
        module=lab_module,
    )


def test_equations_are_the_explain_entries_verbatim():
    by_id = {e.id: e.equation for e in EXPLAINS}
    for lab in LABS:
        for c in lab.criteria:
            assert c.equation == by_id[c.explain_id], c.id
        assert lab.objective.equation == by_id[lab.objective.explain_id]


def test_every_metric_the_lab_names_is_measured():
    m = measure(outcome(PrefillAttempt()))
    for c in CHUNK_WHOLE_OR_SPLIT.criteria:
        assert c.metric in m, c.id
    assert CHUNK_WHOLE_OR_SPLIT.objective.metric in m


def test_grading_a_lab_needs_only_data():
    """A Lab dumped to JSON and a metrics dict are the whole grading
    specification, so the hosted build can grade in the browser."""
    for a in [PrefillAttempt(), REFERENCE_SOLUTIONS[LAB_ID]]:
        lab = Lab.model_validate(json.loads(CHUNK_WHOLE_OR_SPLIT.model_dump_json()))
        again = grade(lab, measure(outcome(a)))
        assert again.model_dump() == grade_attempt(LAB_ID, a).model_dump()


# --- the lesson --------------------------------------------------------------


def test_the_start_fails_only_on_the_token_gap():
    assert _failed(PrefillAttempt()) == ["token-gap"]


def test_the_start_is_the_tables_4096_row():
    o, r = outcome(PrefillAttempt()), pf.row(4_096)
    assert o.slowest_gap_ms == pytest.approx(r.chunked_step_ms, rel=1e-12)
    assert o.mean_gap_ms == pytest.approx(r.chunked_step_ms, rel=1e-12)
    assert o.requests_per_s_per_gpu == pytest.approx(r.chunked_requests_per_s, rel=1e-12)
    assert o.memory_ms == pytest.approx(r.memory_ms, rel=1e-12)
    assert outcome(PrefillAttempt(mode="whole")).slowest_gap_ms == pytest.approx(r.whole_step_ms)
    split = outcome(PrefillAttempt(mode="split", decode_gpus=2, prefill_gpus=3))
    assert split.slowest_gap_ms == pytest.approx(r.split_step_ms, rel=1e-12)
    # With a whole-GPU pool the rate is the saturated pool's closed form.
    assert split.requests_per_s == pytest.approx(pf.split_pool_requests_per_s(4_096, 2, 3), rel=1e-12)


def test_every_row_of_the_table_reproduces_at_the_default_attempt():
    for p in pf.PROMPTS:
        r, o = pf.row(p), outcome(PrefillAttempt(prompt_tokens=p))
        assert o.mean_gap_ms == pytest.approx(r.chunked_step_ms, rel=1e-12), p
        assert o.requests_per_s == pytest.approx(r.chunked_requests_per_s, rel=1e-12), p


def test_past_the_limit_a_chunked_gpus_rate_has_no_batch_in_it():
    """The lab's aha: compute-bound, fewer slots shorten the step and keep
    the rate. It holds from where the step leaves the memory time to 32."""
    want = tool.compute_bound_requests_per_s(4_096)
    for b in range(16, 33):
        o = outcome(PrefillAttempt(batch=b))
        assert o.compute_bound, b
        assert o.requests_per_s_per_gpu == pytest.approx(want, rel=1e-9), b
    assert not outcome(PrefillAttempt(batch=15)).compute_bound


def test_the_largest_passing_batch_is_25():
    passing = [b for b in range(1, 33) if not _failed(PrefillAttempt(batch=b))]
    assert max(passing) == 25
    assert 26 not in passing


def test_split_passes_but_scores_below_cutting_the_slots():
    result, d, p = max(
        (
            (grade_attempt(LAB_ID, PrefillAttempt(mode="split", decode_gpus=d, prefill_gpus=p)), d, p)
            for d, p in itertools.product(range(1, 9), range(1, 13))
        ),
        key=lambda x: x[0].score,
    )
    assert result.passed
    ref = grade_attempt(LAB_ID, REFERENCE_SOLUTIONS[LAB_ID])
    assert ref.score == 100
    assert result.score < 80 < ref.score, (d, p, result.score)
    # Split per GPU stays under the chunked compute-bound rate at any pool.
    assert result.metrics["requestsPerSPerGpu"] < ref.metrics["requestsPerSPerGpu"]


def test_with_the_slots_free_chunking_is_never_beaten_by_a_split_pool():
    """The sentence the page puts beside the table's 32-slot rule: at the
    table's lengths, for any gap target, the best chunked slot count serves at
    least what the best split pool does, even one with a perfect GPU ratio."""
    for p in pf.PROMPTS:
        chunked, split = [], []
        for b in range(1, 129):
            o = outcome(PrefillAttempt(prompt_tokens=p, batch=b))
            chunked.append((o.slowest_gap_ms, o.requests_per_s_per_gpu))
            s = outcome(PrefillAttempt(mode="split", prompt_tokens=p, batch=b, decode_gpus=1, prefill_gpus=16))
            decode = b / (pf.gen.MEAN_REPLY * s.slowest_gap_ms / 1e3)
            split.append((s.slowest_gap_ms, decode / (1 + decode * pf.prefill_s(p))))
        for target in (5.5, 6, 8, 10, 12, 16, 32):
            best_c = max((r for g, r in chunked if g <= target), default=0.0)
            best_s = max((r for g, r in split if g <= target), default=0.0)
            assert best_c >= best_s > 0, (p, target)


def test_the_tables_rule_passes_the_lab_and_hint_two_names_it():
    """The lab does not fail the page's own advice; it shows what it costs."""
    r = grade_attempt(LAB_ID, PrefillAttempt(mode="split", decode_gpus=2, prefill_gpus=3))
    assert r.passed and 70 <= r.score < 80
    assert "table's rule says split" in CHUNK_WHOLE_OR_SPLIT.hints[1]


def test_whole_prompts_never_meet_the_gap():
    for b in (1, 8, 16, 24, 32):
        assert "token-gap" in _failed(PrefillAttempt(mode="whole", batch=b)), b


def test_a_lower_mu_breaks_the_chunked_answer_and_not_the_split_gap():
    """What the utilisation control shows: the chunked step moves with mu,
    the split decode step does not (it is the memory time)."""
    ref = REFERENCE_SOLUTIONS[LAB_ID]
    low = ref.model_copy(update={"mfu": 0.4})
    assert "token-gap" in _failed(low)
    split = PrefillAttempt(mode="split", decode_gpus=5, prefill_gpus=7)
    for mu in (0.3, 0.4, 0.6, 0.9):
        assert outcome(split.model_copy(update={"mfu": mu})).slowest_gap_ms == pytest.approx(
            outcome(split).slowest_gap_ms
        )


def test_step_never_shortens_as_mu_falls_or_the_prompt_grows():
    for mode in ("whole", "chunked", "split"):
        for b in (8, 32):
            prev = 0.0
            for mu in (0.9, 0.8, 0.6, 0.4, 0.2):
                g = outcome(PrefillAttempt(mode=mode, batch=b, mfu=mu, decode_gpus=2, prefill_gpus=3)).slowest_gap_ms
                assert g >= prev - 1e-12, (mode, b, mu)
                prev = g
            prev = 0.0
            for p in (512, 1_024, 2_048, 4_096, 8_192):
                g = outcome(PrefillAttempt(mode=mode, batch=b, prompt_tokens=p, decode_gpus=2, prefill_gpus=3)).slowest_gap_ms
                assert g >= prev - 1e-12, (mode, b, p)
                prev = g


def test_the_hidden_limit_moves_with_mu_as_the_sweep_says():
    for s in pf.prefill_response().sensitivity:
        o = outcome(PrefillAttempt(mfu=s.mfu))
        assert o.hidden_limit_tokens == pytest.approx(s.hidden_limit_tokens, rel=1e-9)


def test_work_is_zero_when_nothing_can_be_served():
    for a in (
        PrefillAttempt(batch=0),
        PrefillAttempt(mode="whole", batch=0),
        PrefillAttempt(mode="split", decode_gpus=0, prefill_gpus=3),
        PrefillAttempt(mode="split", decode_gpus=3, prefill_gpus=0),
        PrefillAttempt(mode="split", decode_gpus=0, prefill_gpus=0),
    ):
        assert outcome(a).requests_per_s_per_gpu == 0.0, a
        assert "work" in _failed(a), a


def test_every_gaming_attempt_fails_for_its_own_reason():
    reasons = {
        "zero slots": "work",
        "short prompts": "long-prompts",
        "assume a faster GPU": "utilisation",
        "whole prompts": "token-gap",
        "starve the chunk": "work",
        "split with no prefill GPUs": "work",
        "split with too many prefill GPUs": "work",
    }
    attempts = GAMING_ATTEMPTS[LAB_ID]
    assert set(attempts) == set(reasons)
    for name, a in attempts.items():
        assert _failed(a) == [reasons[name]], name


def test_the_lab_module_is_pure():
    assert_engine_is_pure(lab_module)


# --- a second implementation ---------------------------------------------------

GRID = [
    PrefillAttempt(mode=m, prompt_tokens=p, batch=b, chunk_tokens=c, decode_gpus=d, prefill_gpus=q, mfu=mu)
    for m, p, b, c, (d, q), mu in itertools.product(
        ("whole", "chunked", "split"),
        (512, 2_048, 4_096, 8_192, 16_384),
        (1, 8, 24, 32, 128),
        (None, 50, 300, 2_000),
        ((1, 1), (2, 3), (5, 7), (0, 2)),
        (0.2, 0.4, 0.6, 0.9),
    )
    if not (c is not None and m != "chunked") and not ((d, q) != (1, 1) and m != "split")
]


def test_the_tool_agrees_on_every_configuration_of_a_grid():
    assert len(GRID) > 400
    for a in GRID:
        o = outcome(a)
        t = tool.attempt(a.mode, a.prompt_tokens, a.batch, a.chunk_tokens, a.decode_gpus, a.prefill_gpus, a.mfu)
        for key, got in (
            ("slowestGapMs", o.slowest_gap_ms),
            ("meanGapMs", o.mean_gap_ms),
            ("requestsPerSPerGpu", o.requests_per_s_per_gpu),
            ("loneFirstTokenMs", o.lone_first_token_ms),
        ):
            assert got == pytest.approx(t[key], rel=1e-9, abs=1e-12), (a, key)


def test_the_hidden_limit_is_the_tools_quadratic_root():
    for b, mu in itertools.product((8, 16, 32, 64), (0.2, 0.4, 0.6, 0.9)):
        o = outcome(PrefillAttempt(batch=b, mfu=mu))
        assert o.hidden_limit_tokens == pytest.approx(max(0.0, tool.hidden_limit(b, tool.Fr(mu))), rel=1e-6), (b, mu)


# --- the routes --------------------------------------------------------------


def test_the_routes():
    labs = CLIENT.get("/api/prefill/labs").json()
    assert [lab["id"] for lab in labs] == [LAB_ID]
    assert labs[0]["start"] == PrefillAttempt().model_dump(by_alias=True)
    explains = CLIENT.get("/api/prefill/explain?level=1").json()
    assert {e["id"] for e in explains} == {e.id for e in EXPLAINS}
    r = CLIENT.post(f"/api/prefill/labs/{LAB_ID}/grade", json={"batch": 24}).json()
    assert r["passed"] and r["score"] == 100
    assert CLIENT.post("/api/prefill/labs/nope/grade", json={}).status_code == 404
    out = CLIENT.post("/api/prefill/attempt", json={"mfu": 0.4, "batch": 24}).json()
    assert out["slowestGapMs"] == pytest.approx(outcome(PrefillAttempt(mfu=0.4, batch=24)).slowest_gap_ms)
    assert CLIENT.post("/api/prefill/attempt", json={"mfu": 0.95}).status_code == 422


def test_no_reference_solution_is_served():
    body = json.dumps([CLIENT.get(f"/api/prefill/labs?level={lv}").json() for lv in range(1, 6)])
    assert '"batch": 24' not in body and '"batch":24' not in body


def test_the_batching_labs_and_explain_are_untouched():
    assert [lab["id"] for lab in CLIENT.get("/api/labs").json()] == [
        "keep-pace-with-the-stream", "spare-the-lone-request", "shed-the-least",
    ]
    assert LAB_ID not in {e["id"] for e in CLIENT.get("/api/explain").json()}
