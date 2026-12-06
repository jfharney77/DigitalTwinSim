"""The context arithmetic (DCI-039): how much shorter "a shorter context"
is, derived from an illustrative model shape.

Every expected number here is written out as a hand calculation in the
test, not read back from the engine. Gigabytes are 10^9 bytes throughout,
as in ``engine.GB``."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.context as context_module
import app.engine as engine_module
from app.context import SHAPE_LABEL, SOURCES, context_fit
from app.engine import (
    ACTIVATIONS_GB,
    BYTES_PER_KV_ELEMENT,
    GB,
    HOST_A,
    HOST_B,
    HOST_TOO_SMALL,
    KV_BLOCK_TOKENS,
    KV_CACHE_GB,
    MANIFEST,
    MAX_MODEL_LEN,
    MODEL_SHAPE,
    OVERHEAD_GB_PER_GPU,
    REFERENCE_CONTEXT_TOKENS,
    classify,
    concurrent_sequences,
    estimate_gb,
    kv_bytes,
    kv_bytes_per_token,
    kv_free_bytes,
    ledger,
    max_context_tokens,
    select_profile,
    simulate,
    verdicts,
)
from app.leveling import variant_for
from app.main import app as api
from app.nofit import HOST_C, simulate_no_fit
from twinkit.testing import assert_engine_is_pure

CLIENT = TestClient(api)
HOSTS = (HOST_A, HOST_B, HOST_C, HOST_TOO_SMALL)
PER_TOKEN = 196_608          # 2 x 48 x 8 x 128 x 2, by hand
PER_BLOCK = 3_145_728        # 16 x 196,608, by hand


def host(gpus: int, gb: int) -> dict:
    return {"name": "h", "gpu_count": gpus, "gpu_memory_gb": gb}


# ---- the formula -------------------------------------------------------------


def test_the_shape_is_the_specs_and_one_token_costs_196608_bytes():
    assert MODEL_SHAPE == {"layers": 48, "kv_heads": 8, "head_dim": 128}
    assert (MAX_MODEL_LEN, KV_BLOCK_TOKENS, REFERENCE_CONTEXT_TOKENS) == (102_400, 16, 8_192)
    # one key and one value vector, per layer, per KV head, 128 wide, 2 bytes
    assert kv_bytes_per_token() == 2 * 48 * 8 * 128 * 2 == PER_TOKEN
    assert PER_TOKEN * KV_BLOCK_TOKENS == PER_BLOCK


def test_fp8_kv_elements_halve_the_bytes_per_token():
    assert BYTES_PER_KV_ELEMENT == {"bf16": 2, "fp8": 1}
    assert kv_bytes_per_token("fp8") == 98_304
    assert kv_bytes_per_token("bf16") == 2 * kv_bytes_per_token("fp8")


def test_the_cache_is_linear_in_tokens_and_in_sequences():
    assert kv_bytes(1) == PER_TOKEN
    assert kv_bytes(0) == 0 and kv_bytes(100, 0) == 0
    assert kv_bytes(8_192, 3) == 3 * 8_192 * PER_TOKEN == 4_831_838_208
    assert kv_bytes(1_000, 7, "fp8") == 7 * 1_000 * 98_304


def test_the_twenty_gb_is_now_derived_and_still_twenty():
    assert kv_bytes(MAX_MODEL_LEN) == 20_132_659_200
    assert KV_CACHE_GB == round(20_132_659_200 / 1e9) == 20
    assert isinstance(KV_CACHE_GB, int)
    # The pins the twin had before the cache was derived.
    assert estimate_gb("bf16", 1) == 84 and estimate_gb("fp8", 1) == 54
    assert all(isinstance(estimate_gb(p, tp), int) for p, tp in MANIFEST)
    assert {v.estimated_gb_per_gpu for v in verdicts(HOST_B)} == {84, 43, 54, 28}


# ---- free memory ---------------------------------------------------------------


def test_free_memory_is_what_the_other_three_terms_leave():
    assert (ACTIVATIONS_GB, OVERHEAD_GB_PER_GPU) == (2, 2)
    assert kv_free_bytes("bf16", 1, HOST_A) == (80 - 60 - 2 - 2) * GB == 16 * GB
    assert kv_free_bytes("fp8", 1, HOST_A) == (80 - 30 - 2 - 2) * GB == 46 * GB
    assert kv_free_bytes("bf16", 2, HOST_B) == (96 - 60 - 2 - 4) * GB == 30 * GB
    assert kv_free_bytes("fp8", 2, HOST_B) == (96 - 30 - 2 - 4) * GB == 60 * GB
    assert kv_free_bytes("fp8", 1, HOST_B) == (48 - 30 - 2 - 2) * GB == 14 * GB
    assert kv_free_bytes("fp8", 1, HOST_C) == (40 - 30 - 2 - 2) * GB == 6 * GB


def test_tensor_parallelism_sums_memory_and_charges_overhead_per_gpu():
    """Doubling tp on the same GPUs adds one GPU's memory less one GPU's
    overhead: the weights and activations are paid once."""
    one, two = host(4, 48), host(4, 48)
    for precision in ("bf16", "fp8"):
        gain = kv_free_bytes(precision, 2, two) - kv_free_bytes(precision, 1, one)
        if kv_free_bytes(precision, 1, one) > 0:
            assert gain == (48 - OVERHEAD_GB_PER_GPU) * GB
    assert kv_free_bytes("fp8", 4, host(4, 48)) == (192 - 30 - 2 - 8) * GB


def test_nothing_is_ever_negative():
    """Limiting cases: weights that do not fit, no memory, no GPUs, a
    profile that wants more GPUs than exist."""
    assert kv_free_bytes("bf16", 1, HOST_B) == 0          # 60 GB into 48
    assert kv_free_bytes("bf16", 1, HOST_TOO_SMALL) == 0  # 60 GB into 16
    assert kv_free_bytes("bf16", 2, HOST_A) == 0          # wants two GPUs
    assert kv_free_bytes("fp8", 1, host(1, 0)) == 0
    assert kv_free_bytes("fp8", 1, host(0, 0)) == 0
    # Weights fit exactly and the fixed terms do not: still zero, not -4 GB.
    assert kv_free_bytes("fp8", 1, host(1, 30)) == 0
    assert kv_free_bytes("fp8", 1, host(1, 34)) == 0
    for gb in range(0, 100):
        for gpus in (0, 1, 2):
            h = host(gpus, gb)
            for precision, tp in MANIFEST:
                for dtype in ("bf16", "fp8"):
                    assert kv_free_bytes(precision, tp, h) >= 0
                    assert max_context_tokens(precision, tp, h, dtype) >= 0
                    assert concurrent_sequences(precision, tp, h, 8_192, dtype) >= 0
    assert max_context_tokens("bf16", 1, HOST_B) == 0
    assert concurrent_sequences("bf16", 1, HOST_B, 1) == 0


def test_a_context_of_zero_tokens_is_refused():
    for bad in (0, -16):
        with pytest.raises(ValueError):
            concurrent_sequences("fp8", 1, HOST_A, bad)


# ---- the spec's worked table, by hand ---------------------------------------------


def test_the_worked_table():
    """DCI-039's table. Each row: free bytes / 196,608, floored to 16."""
    # A, bf16 tp1: 16e9 / 196,608 = 81,380.2 -> 5,086 blocks -> 81,376
    assert 16 * GB // PER_BLOCK == 5_086
    assert max_context_tokens("bf16", 1, HOST_A) == 5_086 * 16 == 81_376
    assert concurrent_sequences("bf16", 1, HOST_A, 102_400) == 0
    assert concurrent_sequences("bf16", 1, HOST_A, 8_192) == 9      # 9.93
    # A, fp8 tp1: 46e9 / 196,608 = 233,968.1 -> 14,623 blocks -> 233,968
    assert max_context_tokens("fp8", 1, HOST_A) == 14_623 * 16 == 233_968
    assert concurrent_sequences("fp8", 1, HOST_A, 102_400) == 2     # 2.28
    assert concurrent_sequences("fp8", 1, HOST_A, 8_192) == 28      # 28.56
    # B, bf16 tp2: 30e9 / 196,608 = 152,587.9 -> 9,536 blocks -> 152,576
    assert max_context_tokens("bf16", 2, HOST_B) == 9_536 * 16 == 152_576
    assert concurrent_sequences("bf16", 2, HOST_B, 102_400) == 1    # 1.49
    assert concurrent_sequences("bf16", 2, HOST_B, 8_192) == 18     # 18.63
    # 79 % of the full context on the low-memory row
    assert round(100 * 81_376 / 102_400) == 79


def test_fp8_kv_elements_would_lift_host_as_low_memory_profile_past_full_context():
    """Engine function only: no profile, verdict or page uses fp8 KV."""
    # 16e9 / 98,304 = 162,760.4 -> 10,172 blocks -> 162,752
    assert max_context_tokens("bf16", 1, HOST_A, kv_dtype="fp8") == 162_752
    assert 162_752 > MAX_MODEL_LEN > max_context_tokens("bf16", 1, HOST_A)
    assert concurrent_sequences("bf16", 1, HOST_A, 102_400, "fp8") == 1
    # The default is bf16, and the verdicts are computed at the default.
    assert max_context_tokens("bf16", 1, HOST_A) == max_context_tokens("bf16", 1, HOST_A, "bf16")
    assert classify("bf16", 1, HOST_A) == "low-memory"


# ---- the acceptance criteria ------------------------------------------------------


def test_max_context_is_a_whole_number_of_blocks_and_never_exceeds_what_fits():
    for gb in range(0, 200):
        for gpus in (1, 2):
            h = host(gpus, gb)
            for precision, tp in MANIFEST:
                for dtype in ("bf16", "fp8"):
                    tokens = max_context_tokens(precision, tp, h, dtype)
                    free = kv_free_bytes(precision, tp, h)
                    assert tokens % KV_BLOCK_TOKENS == 0
                    assert kv_bytes(tokens, 1, dtype) <= free
                    # ... and one more block would not fit.
                    assert kv_bytes(tokens + KV_BLOCK_TOKENS, 1, dtype) > free


def test_sixteen_more_tokens_per_extra_3145728_bytes(monkeypatch):
    """The step is exact in bytes. Hosts come in whole gigabytes, so the
    byte-level walk replaces ``kv_free_bytes`` and leaves the function
    under test alone."""
    free = {"bytes": 0}
    monkeypatch.setattr(engine_module, "kv_free_bytes", lambda *a: free["bytes"])
    base = 16 * GB - (16 * GB) % PER_BLOCK          # a block boundary
    for k in range(0, 50):
        free["bytes"] = base + k * PER_BLOCK
        at = max_context_tokens("bf16", 1, HOST_A)
        assert at == (base // PER_BLOCK + k) * 16
        free["bytes"] += PER_BLOCK - 1               # one byte short of the next
        assert max_context_tokens("bf16", 1, HOST_A) == at
        free["bytes"] += 1
        assert max_context_tokens("bf16", 1, HOST_A) == at + 16


def test_whole_gigabytes_move_it_by_the_same_rule():
    """Without patching anything: across real hosts the figure is always
    floor(free / 3,145,728) x 16."""
    for gb in range(34, 200):
        free = (gb - 34) * GB
        assert max_context_tokens("fp8", 1, host(1, gb)) == free // PER_BLOCK * 16


def test_compatible_profiles_hold_the_full_context_and_low_memory_ones_some_of_it():
    """On every host the twin runs or tests. See the next test for the
    narrow bands where the whole-gigabyte classes and the exact cache part
    company on other hosts."""
    seen = set()
    for h in HOSTS:
        for (precision, tp), v in zip(MANIFEST, verdicts(h)):
            seen.add(v.fit)
            if v.fit == "compatible":
                assert v.max_context_tokens >= MAX_MODEL_LEN, (h["name"], v.description)
                assert v.concurrent_at_full_context >= 1
            elif v.fit == "low-memory":
                assert 0 < v.max_context_tokens < MAX_MODEL_LEN, (h["name"], v.description)
                assert v.concurrent_at_full_context == 0
            else:
                assert v.max_context_tokens == 0 and v.concurrent_at_full_context == 0
            assert v.max_context_tokens == max_context_tokens(precision, tp, h)
    assert seen == {"compatible", "low-memory", "incompatible"}


def test_where_the_whole_gb_classes_and_the_exact_cache_disagree():
    """Stated, not hidden. ``classify`` compares whole gigabytes with the
    cache rounded to 20; the context arithmetic uses the exact 20.13 GB.
    A GPU of exactly 54 GB is "compatible" for fp8 tp1 and is 688 tokens
    short of the full context. And a GPU whose weights fit but whose fixed
    terms do not (31 to 34 GB for fp8) is "low memory" with no room for
    any context. Neither band contains a host the twin plays."""
    edge = host(1, 54)
    assert classify("fp8", 1, edge) == "compatible"
    assert max_context_tokens("fp8", 1, edge) == 101_712 == MAX_MODEL_LEN - 688
    assert max_context_tokens("fp8", 1, host(1, 55)) >= MAX_MODEL_LEN
    for gb in (31, 32, 33, 34):
        assert classify("fp8", 1, host(1, gb)) == "low-memory"
        assert max_context_tokens("fp8", 1, host(1, gb)) == 0
    assert max_context_tokens("fp8", 1, host(1, 35)) == 5_072   # 1e9 / 3,145,728 = 317 blocks
    for h in HOSTS:
        assert h["gpu_memory_gb"] not in (31, 32, 33, 34, 54, 84)


def test_the_concurrency_inequality():
    for gb in range(0, 200, 3):
        for gpus in (1, 2):
            h = host(gpus, gb)
            for precision, tp in MANIFEST:
                free = kv_free_bytes(precision, tp, h)
                for tokens in (1, 15, 16, 17, 4_096, 8_192, 50_000, MAX_MODEL_LEN):
                    for dtype in ("bf16", "fp8"):
                        n = concurrent_sequences(precision, tp, h, tokens, dtype)
                        assert n * tokens * kv_bytes_per_token(dtype) <= free
                        # One more would not fit, counted in whole blocks.
                        held = -(-tokens // 16) * 16
                        assert (n + 1) * kv_bytes(held, 1, dtype) > free


def test_a_sequence_is_charged_whole_blocks():
    # 17 tokens hold two blocks: 16e9 / (2 x 3,145,728) = 2,543.1
    assert concurrent_sequences("bf16", 1, HOST_A, 17) == 2_543
    assert concurrent_sequences("bf16", 1, HOST_A, 32) == 2_543
    assert concurrent_sequences("bf16", 1, HOST_A, 16) == 5_086
    # Consistent with max_context: exactly one sequence of that length fits.
    for h in HOSTS:
        for precision, tp in MANIFEST:
            longest = max_context_tokens(precision, tp, h)
            if longest:
                assert concurrent_sequences(precision, tp, h, longest) == 1
                assert concurrent_sequences(precision, tp, h, longest + 1) == 0


def test_more_context_never_means_more_conversations():
    last = None
    for tokens in range(16, 120_000, 1_000):
        n = concurrent_sequences("fp8", 1, HOST_A, tokens)
        assert last is None or n <= last
        last = n


# ---- nothing that was decided before has moved ----------------------------------------


def test_every_class_and_selection_is_what_it_was():
    assert select_profile(HOST_A) == ("fp8", 1) and select_profile(HOST_B) == ("bf16", 2)
    assert select_profile(HOST_C) is None
    assert [v.fit for v in verdicts(HOST_A)] == [
        "low-memory", "incompatible", "compatible", "incompatible"]
    assert [v.fit for v in verdicts(HOST_B)] == [
        "incompatible", "compatible", "low-memory", "compatible"]
    assert [v.fit for v in verdicts(HOST_C)] == [
        "incompatible", "incompatible", "low-memory", "incompatible"]


def test_the_context_arithmetic_feeds_no_decision(monkeypatch):
    """Classes and selection with the new functions removed: they are
    still computed, so nothing the selector decides reads them."""
    before = [
        (select_profile(h), [classify(p, tp, h) for p, tp in MANIFEST]) for h in HOSTS
    ]

    def gone(*args, **kwargs):
        raise AssertionError("the selector read the context arithmetic")

    for name in ("kv_free_bytes", "max_context_tokens", "concurrent_sequences",
                 "kv_bytes", "kv_bytes_per_token"):
        monkeypatch.setattr(engine_module, name, gone)
    after = [
        (select_profile(h), [classify(p, tp, h) for p, tp in MANIFEST]) for h in HOSTS
    ]
    assert before == after
    assert [estimate_gb(p, tp) for p, tp in MANIFEST] == [84, 86, 54, 56]


def test_the_modules_are_pure():
    assert_engine_is_pure(engine_module, also_ban=("random",))
    assert_engine_is_pure(context_module)


# ---- the trace and the API -------------------------------------------------------------


def test_the_ready_step_carries_the_sentence_and_its_description_is_untouched():
    trace = simulate()
    ready = next(s for s in trace if s.phase == "ready")
    assert "28 conversations of 8,192 tokens" in ready.context_note
    assert "2 at the full 102,400-token context" in ready.context_note
    assert "illustrative, not a named NIM" in ready.context_note
    assert all(s.context_note == "" for s in trace if s.phase != "ready")
    assert "8,192" not in ready.description and ready.description.endswith("reschedule it.")
    assert all(s.context_note == "" for s in simulate_no_fit())


def test_each_start_reports_its_capacity_at_8k():
    assert [s.concurrent_at_8k for s in ledger().starts] == [28, 28, 18]


def test_the_wire_keys_are_the_ones_the_frontend_types_name():
    body = CLIENT.get("/api/startup").json()
    low = body["trace"][3]["profiles"][0]
    assert (low["maxContextTokens"], low["concurrentAtFullContext"]) == (81_376, 0)
    assert body["ledger"]["starts"][0]["concurrentAt8k"] == 28
    assert body["trace"][6]["contextNote"].startswith("Capacity")
    fit = body["contextFit"]
    assert (fit["layers"], fit["kvHeads"], fit["headDim"]) == (48, 8, 128)
    assert (fit["vectorsPerHead"], fit["bytesPerKvElement"], fit["kvDtype"]) == (2, 2, "bf16")
    assert fit["kvBytesPerToken"] == 196_608 and fit["bytesPerBlock"] == 3_145_728
    assert (fit["maxModelLen"], fit["kvBlockTokens"]) == (102_400, 16)
    assert (fit["fullContextKvBytes"], fit["fullContextKvGb"]) == (20_132_659_200, 20)
    assert fit["referenceContextTokens"] == 8_192
    assert fit["shapeLabel"] == SHAPE_LABEL == "illustrative, not a named NIM"
    assert fit["worked"] == "2 x 48 x 8 x 128 x 2 = 196,608 bytes per token"


def test_the_explain_rows_are_the_worked_table():
    rows = {(r.host, r.profile): r for r in context_fit((HOST_A, HOST_B)).rows}
    a_low = rows[("host A", "vllm-bf16-tp1-pp1")]
    assert (a_low.fit, a_low.kv_free_gb, a_low.max_context_tokens,
            a_low.concurrent_at_full_context, a_low.concurrent_at_8k) == (
        "low-memory", 16, 81_376, 0, 9)
    a = rows[("host A", "vllm-fp8-tp1-pp1")]
    assert (a.selected, a.kv_free_gb, a.max_context_tokens,
            a.concurrent_at_full_context, a.concurrent_at_8k) == (True, 46, 233_968, 2, 28)
    b = rows[("host B", "vllm-bf16-tp2-pp1")]
    assert (b.selected, b.kv_free_gb, b.max_context_tokens,
            b.concurrent_at_full_context, b.concurrent_at_8k) == (True, 30, 152_576, 1, 18)
    # A profile that wants more GPUs than the host has is not a row.
    assert ("host A", "vllm-bf16-tp2-pp1") not in rows and len(rows) == 6


def test_the_failure_scenario_gets_the_entry_for_its_own_host():
    body = CLIENT.get("/api/startup?scenario=no-profile-fits").json()
    assert {r["host"] for r in body["contextFit"]["rows"]} == {"host C"}
    fallback = next(v for v in body["trace"][-1]["profiles"] if v["selected"])
    # 6e9 / 3,145,728 = 1,907 blocks -> 30,512 tokens
    assert (fallback["fit"], fallback["maxContextTokens"]) == ("low-memory", 30_512)
    assert body["trace"][-1]["ready"] is False


# ---- what the copy must say, and must not ---------------------------------------------


def test_the_shape_is_labelled_illustrative_at_every_level():
    for level in (1, 2, 3, 4, 5):
        fit = CLIENT.get(f"/api/startup?level={level}").json()["contextFit"]
        assert fit["shapeLabel"] == "illustrative, not a named NIM"
        assert "illustrative, not a named NIM" in fit["explanation"], level
        note = CLIENT.get(f"/api/startup?level={level}").json()["trace"][6]["contextNote"]
        assert "illustrative, not a named NIM" in note, level


def test_the_copy_does_not_claim_nim_computes_or_shortens_anything():
    entry = context_fit((HOST_A, HOST_B))
    for level in (1, 3, 5):
        text = variant_for(entry.explanation, level)
        assert "NIM does not" in text and "NIM_MAX_MODEL_LEN" in text, level
    assert "twin's arithmetic and not a NIM feature" in entry.explanation
    ready = next(s for s in simulate() if s.phase == "ready")
    for level in (1, 3):
        assert "this twin's arithmetic" in variant_for(ready.context_note, level)


def test_what_is_not_modelled_is_said_once_in_the_entry():
    entry = context_fit((HOST_A,))
    for word in ("gpu_memory_utilization", "CUDA graphs", "prefix caching"):
        assert word in entry.not_modelled
    assert "illustrative" in entry.not_modelled


def test_the_block_size_is_attributed_to_the_vllm_version_that_has_it():
    entry = context_fit((HOST_A,))
    assert "vLLM 0.32.0" in entry.block_basis and "0.34.0" in entry.block_basis
    assert "64" in entry.block_basis
    urls = [s.url for s in SOURCES]
    assert any("/v0.32.0/vllm/config/cache.py" in u for u in urls)
    assert all(u.startswith("https://") for u in urls)


def test_the_new_prose_is_leveled_and_has_no_em_dashes():
    entry = context_fit((HOST_A, HOST_B))
    ready = next(s for s in simulate() if s.phase == "ready")
    for text in (entry.explanation, entry.not_modelled, ready.context_note):
        novice, expert = variant_for(text, 1), variant_for(text, 5)
        assert novice != text != expert
        assert len(novice) > len(text) > len(expert)
        for v in (novice, text, expert):
            assert "—" not in v
    for text in (entry.block_basis, entry.title, entry.formula, entry.worked):
        assert "—" not in text
    one = CLIENT.get("/api/startup?level=1").json()
    five = CLIENT.get("/api/startup?level=5").json()
    assert one["contextFit"]["explanation"] != five["contextFit"]["explanation"]
    numbers = lambda b: {k: v for k, v in b["contextFit"].items()
                         if k not in ("explanation", "notModelled")}
    assert numbers(one) == numbers(five)
