"""Prefill beside in-flight decode (DCI-303). The closed forms in
``app/prefill.py`` are checked against ``tools/triton_prefill_tables.py`` (a
second implementation with no shared code), against the module's own seeded
event simulation, and against the catalog item's table. Every figure is an
estimate from the roofline model; nothing here is a measurement."""

from __future__ import annotations

import ast
import importlib.util
import inspect
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import generate as gen
from app import prefill as pf
from app.main import app
from twinkit.testing import IMPURE_MODULES

TOOL_PATH = Path(__file__).resolve().parents[3] / "tools" / "triton_prefill_tables.py"
_spec = importlib.util.spec_from_file_location("triton_prefill_tables", TOOL_PATH)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

R = pf.prefill_response()
ROWS = {r.prompt_tokens: r for r in R.rows}
RUNS = R.runs


def run(mode, prompt, load, budget="any", link_fast=None):
    out = [
        r for r in RUNS
        if r.mode == mode and r.prompt_tokens == prompt and r.load == load
        and (budget == "any" or r.chunk_budget == budget)
    ]
    assert out
    return out[0]


# --- purity and independence ---------------------------------------------------


def test_the_module_is_pure_and_its_only_randomness_is_seeded():
    tree = ast.parse(inspect.getsource(pf))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            imported.add(node.module.split(".")[0])
    assert not imported & (IMPURE_MODULES - {"random"})
    # No random.* call of its own: the requests come from generate.requests.
    assert not [
        n for n in ast.walk(tree)
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "random"
    ]


def test_the_tool_shares_no_code_with_the_backend():
    tree = ast.parse(TOOL_PATH.read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert imported <= {"__future__", "json", "math", "sys", "fractions"}


# --- the two implementations agree ------------------------------------------------


@pytest.mark.parametrize("prompt", pf.PROMPTS)
def test_every_row_matches_the_independent_tool(prompt):
    theirs = tool.row(prompt)
    ours = ROWS[prompt].model_dump(by_alias=True)
    assert set(theirs) <= set(ours)
    for key, value in theirs.items():
        assert ours[key] == pytest.approx(value, rel=1e-9), key


@pytest.mark.parametrize("mfu", pf.MFU_SWEEP)
def test_the_hidden_limit_by_bisection_matches_the_tools_quadratic(mfu):
    from fractions import Fraction

    theirs = tool.hidden_limit(mu=Fraction(mfu).limit_denominator(100))
    assert pf.hidden_limit(mfu=mfu) == pytest.approx(theirs, rel=1e-9)
    assert pf.hidden_limit(frozen=True) == pytest.approx(tool.hidden_limit(frozen=True), rel=1e-9)


def test_the_tool_and_the_backend_agree_off_the_served_grid():
    for batch in (8, 16, 64):
        for prompt in (300, 1_500, 6_000):
            theirs = tool.row(prompt, batch=batch)
            ours = pf.row(prompt, batch=batch).model_dump(by_alias=True)
            for key, value in theirs.items():
                assert ours[key] == pytest.approx(value, rel=1e-9), (batch, prompt, key)


# --- the catalog item's table, and where the arithmetic differs ---------------------

# prompt: chunk, t_m ms, chunked step ms, chunked req/s, prefill ms, ratio,
# split req/s per GPU, KV MB, ms over 400 Gb/s. DCI-303 as written.
SPEC_TABLE = {
    512: (62, 5.58, 5.58, 21.7, 13.9, 0.30, 16.7, 67, 1.3),
    1_024: (124, 6.22, 6.22, 19.5, 28.1, 0.55, 12.6, 134, 2.7),
    2_048: (248, 7.51, 7.78, 15.6, 57.0, 0.92, 8.4, 268, 5.4),
    4_096: (496, 10.07, 15.14, 8.0, 117.8, 1.42, 5.0, 537, 10.7),
    8_192: (993, 15.20, 31.21, 3.9, 250.4, 2.00, 2.7, 1_074, 21.5),
}


@pytest.mark.parametrize("prompt", pf.PROMPTS)
def test_the_catalog_items_table_reproduces_within_one_percent(prompt):
    chunk, tm, step, rate, prefill, ratio, split, kv_mb, link = SPEC_TABLE[prompt]
    r = ROWS[prompt]
    # The spec prints to two or three figures; a half-unit of its last digit
    # is allowed on top of the 1%.
    def close(ours, theirs, digit):
        assert abs(ours - theirs) <= 0.01 * theirs + digit / 2, (ours, theirs)

    close(r.need_tokens_per_step, chunk, 1)
    close(r.memory_ms, tm, 0.01)
    close(r.chunked_step_ms, step, 0.01)
    close(r.chunked_requests_per_s, rate, 0.1)
    close(r.split_prefill_ms, prefill, 0.1)
    close(r.prefill_gpus_per_decode_gpu, ratio, 0.01)
    close(r.split_requests_per_s_per_gpu, split, 0.1)
    close(r.kv_bytes / 1e6, kv_mb, 1)
    close(r.kv_link_ms, link, 0.1)


def test_where_the_arithmetic_differs_from_the_catalog_item():
    """The spec's prose figures beside the ones the arithmetic gives."""
    # "about 175 prompt tokens": the spec divided the spare arithmetic by 2N;
    # a prompt token also pays its attention, 2 L d P.
    spec_free = pf.MFU * pf.DENSE_FLOPS * pf.memory_s(32 * 644) / (2 * pf.PARAMS) - 32
    assert spec_free == pytest.approx(175.2, abs=0.1)
    assert ROWS[512].free_tokens_per_step == pytest.approx(173.7, abs=0.05)
    # "P ~ 1,920" and "about 1,440 if t_m were held".
    assert R.config.hidden_limit_tokens == pytest.approx(1926.2, abs=0.1)
    assert R.config.hidden_limit_frozen_tokens == pytest.approx(1412.3, abs=0.1)
    # The spec typed the dense rate as 989e12; half of NVIDIA's 1,979 is 989.5.
    assert pf.DENSE_FLOPS == 989.5e12
    assert pf.LISTED_BF16_FLOPS / 989e12 == pytest.approx(2.0, rel=1e-3)


def test_the_page_quotes_what_the_rows_say():
    """The numbers written into the leveled prose."""
    assert round(ROWS[512].free_tokens_per_step) == 174
    assert round(ROWS[512].need_tokens_per_step) == 62
    assert round(ROWS[512].memory_ms, 2) == 5.58
    assert round(R.config.hidden_limit_tokens) == 1926
    assert round(R.config.hidden_limit_frozen_tokens) == 1412
    r = ROWS[4_096]
    assert round(r.chunked_requests_per_s, 1) == 8.0
    assert round(r.chunked_step_ms, 1) == 15.1
    assert round(r.split_requests_per_s_per_gpu, 1) == 5.0
    assert round(r.memory_ms, 1) == 10.1
    assert round(r.split_prefill_ms) == 118
    assert round(r.prefill_gpus_per_decode_gpu, 2) == 1.42
    assert round(r.kv_bytes / 1e6) == 537


# --- the claims -------------------------------------------------------------------


def test_512_token_prompts_ride_free_and_the_need_does_not_depend_on_the_step():
    r = ROWS[512]
    assert r.need_tokens_per_step < r.free_tokens_per_step
    assert not r.compute_bound
    assert r.chunked_step_ms == r.memory_ms
    # C* = B P / R whatever the step time is.
    assert r.need_tokens_per_step == 32 * 512 / 264


def test_the_prompts_set_the_step_from_the_hidden_limit_on():
    limit = R.config.hidden_limit_tokens
    for p in range(64, 8_193, 64):
        r = pf.row(p)
        assert r.compute_bound == (p > limit), p
    assert not ROWS[1_024].compute_bound and ROWS[2_048].compute_bound
    assert ROWS[2_048].chunked_step_ms - ROWS[2_048].memory_ms == pytest.approx(0.27, abs=0.01)


def test_freezing_the_memory_time_understates_the_limit():
    assert R.config.hidden_limit_frozen_tokens < R.config.hidden_limit_tokens - 500


def test_chunked_step_time_never_falls_as_the_prompt_or_the_chunk_grows():
    last = 0.0
    for p in range(16, 16_385, 16):
        t = pf.chunked_step_s(p)
        assert t >= last
        last = t
    for p in (512, 2_048, 8_192):
        last = 0.0
        for c in range(0, 2_001, 25):
            t = pf.chunked_step_s(p, c)
            assert t >= last
            last = t


def test_split_never_beats_chunked_on_requests_per_gpu():
    for mfu in (0.2, 0.4, 0.6, 0.8, 1.0):
        for batch in (1, 8, 32, 128):
            for p in (16, 64, 512, 1_926, 2_048, 8_192, 65_536):
                r = pf.row(p, batch, mfu)
                assert r.split_requests_per_s_per_gpu <= r.chunked_requests_per_s * (1 + 1e-12)


def test_a_decode_only_step_is_compute_bound_when_the_batch_outruns_the_arithmetic():
    """The catalog item divides the split pool's rate by the memory time
    unconditionally. At 128 sequences and mu = 0.2 the decode tokens alone
    take longer than the bytes, and that formula would put split above
    chunked; the roofline on the decode pool keeps the ordering."""
    r = pf.row(16, 128, 0.2)
    assert r.split_step_ms > r.memory_ms
    wrong = 128 / (gen.MEAN_REPLY * r.memory_ms / 1e3) / (
        1 + 128 / (gen.MEAN_REPLY * r.memory_ms / 1e3) * r.split_prefill_ms / 1e3
    )
    assert wrong > r.chunked_requests_per_s
    for row in R.rows:  # not on the served grid
        assert row.split_step_ms == row.memory_ms


def test_splitting_buys_the_token_gap_only_past_the_limit():
    for p, r in ROWS.items():
        # Split decodes at the memory time whatever the prompt length.
        assert (r.chunked_step_ms > r.memory_ms) == (p > R.config.hidden_limit_tokens)
    assert ROWS[4_096].chunked_step_ms / ROWS[4_096].memory_ms == pytest.approx(1.50, abs=0.01)


def test_a_lone_request_gets_its_first_token_sooner_whole_than_chunked_at_the_need():
    for p in pf.PROMPTS:
        r = ROWS[p]
        steps = math.ceil(p / r.need_tokens_per_step)
        chunked = steps * r.chunked_step_ms
        assert r.whole_step_ms <= chunked
    # 512 tokens: 9 steps at 62 a step, 3 at the free budget, 1 whole.
    r = ROWS[512]
    assert math.ceil(512 / r.need_tokens_per_step) * r.memory_ms == pytest.approx(50.2, abs=0.1)
    assert math.ceil(512 / r.free_tokens_per_step) * r.memory_ms == pytest.approx(16.7, abs=0.1)
    assert r.whole_step_ms == pytest.approx(14.8, abs=0.05)


def test_the_additive_bound_is_above_the_overlap_step_and_moves_the_finding_little():
    for r in R.rows:
        assert r.additive_step_ms >= r.chunked_step_ms
        assert r.additive_step_ms <= 2 * r.chunked_step_ms
    assert ROWS[512].additive_step_ms == pytest.approx(8.13, abs=0.01)


def test_the_answer_moves_with_the_compute_estimate_and_says_by_how_much():
    s = {x.mfu: x for x in R.sensitivity}
    assert [round(s[m].hidden_limit_tokens) for m in (0.4, 0.6, 0.8)] == [979, 1926, 3234]
    assert s[0.4].free_tokens_at_512 > ROWS[512].need_tokens_per_step  # 512 stays free
    for x in R.sensitivity:
        assert x.split_requests_per_s_per_gpu_at_4096 < x.chunked_requests_per_s_at_4096


# --- the simulation against the closed forms -----------------------------------------


@pytest.mark.parametrize("r", [x for x in RUNS if x.load == 1.0], ids=lambda x: f"{x.mode}-{x.prompt_tokens}")
def test_saturated_requests_per_gpu_within_two_percent_of_the_closed_form(r):
    assert r.requests_per_s_per_gpu == pytest.approx(r.closed_requests_per_s_per_gpu, rel=0.02)
    assert r.tpot_ms == pytest.approx(r.closed_tpot_ms, rel=0.02)
    assert r.requests_unfinished == 0


@pytest.mark.parametrize(
    "r", [x for x in RUNS if x.closed_mean_ttft_ms is not None],
    ids=lambda x: f"{x.mode}-{x.prompt_tokens}-{x.chunk_budget}-{x.decode_gpus}",
)
def test_mean_time_to_first_token_within_ten_percent_of_the_closed_form(r):
    assert r.load <= 0.7
    assert r.mean_ttft_ms == pytest.approx(r.closed_mean_ttft_ms, rel=0.10)
    assert r.p99_ttft_ms > r.mean_ttft_ms


@pytest.mark.parametrize("seed", [4, 5, 6])
def test_the_agreement_is_not_one_lucky_seed(seed):
    for prompt in (512, 2_048, 4_096):
        r = pf.simulate_chunked(prompt, 1.0, seed=seed, requests=2_000)
        assert r.requests_per_s_per_gpu == pytest.approx(r.closed_requests_per_s_per_gpu, rel=0.025)
    for load in (0.3, 0.5, 0.7):
        r = pf.simulate_chunked(512, load, seed=seed, requests=2_000)
        assert r.mean_ttft_ms == pytest.approx(r.closed_mean_ttft_ms, rel=0.10)
    r = pf.simulate_split(512, 0.7, 3, 1, seed=seed, requests=2_000)
    assert r.mean_ttft_ms == pytest.approx(r.closed_mean_ttft_ms, rel=0.10)


def test_the_simulation_is_deterministic():
    a = pf.simulate_chunked(512, 0.7, requests=500)
    b = pf.simulate_chunked(512, 0.7, requests=500)
    assert a == b


def test_the_simulated_split_pool_serves_fewer_requests_per_gpu_than_one_gpu_doing_both():
    for prompt in (512, 4_096):
        assert run(pf.SPLIT, prompt, 1.0).requests_per_s_per_gpu < run(pf.CHUNKED, prompt, 1.0).requests_per_s_per_gpu
    # ... and at 4,096 tokens holds the token gap a third lower.
    assert run(pf.SPLIT, 4_096, 1.0).tpot_ms < 0.7 * run(pf.CHUNKED, 4_096, 1.0).tpot_ms


def test_a_whole_prompt_stalls_every_decoding_user_and_chunking_does_not():
    whole = run(pf.WHOLE, 512, 0.7)
    chunked = run(pf.CHUNKED, 512, 0.7, budget=None)
    assert whole.p99_gap_ms > 2.5 * chunked.p99_gap_ms
    assert whole.p99_gap_ms == pytest.approx(ROWS[512].whole_step_ms, rel=0.05)
    assert chunked.p99_gap_ms < 1.02 * ROWS[512].memory_ms


def test_the_chunk_size_is_a_dial_with_a_free_region():
    """At the steady-state need the prompt queues for chunks; at the free
    budget it does not, and nobody's token gap changes."""
    top = run(pf.CHUNKED, 512, 0.7, budget=None)
    need = run(pf.CHUNKED, 512, 0.7, budget=math.ceil(pf.need_tokens(512)))
    assert need.mean_ttft_ms > 4 * top.mean_ttft_ms
    assert top.tpot_ms == pytest.approx(need.tpot_ms, rel=0.01)


def test_the_cache_trip_is_added_to_the_split_first_token_once():
    slow, fast = [r for r in RUNS if r.mode == pf.SPLIT and r.load == 0.7]
    trip = ROWS[512].kv_link_ms - ROWS[512].kv_nvlink_ms
    assert slow.mean_ttft_ms - fast.mean_ttft_ms == pytest.approx(trip, abs=1e-6)


# --- a resume is a prefill -------------------------------------------------------------


def test_a_resume_costs_a_prefill_of_the_paused_context():
    kv = gen.kv_run(gen.MAX_UTIL)
    r = pf.resume(kv)
    assert r == R.resume
    assert (r.pauses, r.recomputed_tokens) == (kv.pauses, kv.recomputed_tokens) == (21, 10_996)
    assert r.resume_ms == pytest.approx(14.2, abs=0.05)
    assert r.total_s == pytest.approx(0.30, abs=0.005)
    # Twenty-one pauses in 6,000 requests: the cost is real and small.
    assert 0 < r.share_of_run < 0.001
    assert pf.resume(gen.kv_run(gen.NO_EVICT)).total_s == 0.0


# --- the route --------------------------------------------------------------------------


def test_the_route_serves_the_answer_and_generate_is_untouched():
    client = TestClient(app)
    body = client.get("/api/prefill").json()
    assert [r["promptTokens"] for r in body["rows"]] == list(pf.PROMPTS)
    assert body["config"]["mfu"] == 0.6
    assert "freeTokensAt512" in body["sensitivity"][0]
    assert "chunkedRequestsPerSAt4096" in body["sensitivity"][0]
    assert body == client.get("/api/prefill?level=3").json()
    assert body["note"] != client.get("/api/prefill?level=1").json()["note"]
    assert "prefill" not in client.get("/api/generate").json()


def test_every_estimate_is_named_in_the_prose():
    client = TestClient(app)
    for level in (1, 2, 3, 4, 5):
        note = client.get(f"/api/prefill?level={level}").json()["note"].lower()
        assert "estimate" in note, level
