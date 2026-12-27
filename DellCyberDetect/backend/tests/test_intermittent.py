"""DCI-223: intermittent encryption, and what to scan.

The pinned numbers are checked against
``tools/cyberdetect_intermittent_tables.py``, an independent computation with
no import from the app (Simpson integration for the chi-square, exact rational
hypergeometrics, binomials by recurrence, a seeded Monte Carlo).

The spec's own tables were computed with a normal approximation. The exact
convolution asks for 1 to 3 % fewer files; both are pinned here so the
difference stays visible.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib
import random

import pytest
from fastapi.testclient import TestClient

import app.intermittent as m
import app.scenario_intermittent as scenario_module
from app.anatomy import ANATOMY
from app.engine import simulate
from app.main import app as api
from app.scenario_intermittent import INTERMITTENT, facts, intermittent_panel, simulate_intermittent
from app.scenarios import simulate_scenario
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

SCRIPT = pathlib.Path(__file__).resolve().parents[3] / "tools" / "cyberdetect_intermittent_tables.py"
PHASES = ["clean", "intrusion", "encrypt", "blind", "inspect", "classify", "verdict", "recover", "restored"]


def _load():
    spec = importlib.util.spec_from_file_location("cyberdetect_intermittent_tables", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def independent():
    mod = _load()
    return mod, mod.tables()


# --- the tables --------------------------------------------------------------

ENTROPY = [5.000, 5.043, 5.143, 5.460, 6.372, 7.217, 8.000]
SAMPLED = {
    4: [2673, 178, 56, 36],
    8: [1786, 132, 56, 50],
    16: [1206, 110, 71, 70],
    32: [830, 112, 99, 99],
    256: [277, 277, 277, 277],
}
#: The spec's printed table (normal approximation, continuity corrected).
SPEC_SAMPLED = {
    4: [2728, 181, 56, 37],
    8: [1812, 134, 57, 51],
    16: [1219, 111, 71, 71],
    32: [836, 112, 99, 99],
    256: [278, 278, 278, 278],
}
THRESHOLDS = {4: (62, 40), 8: (110, 80), 16: (201, 160), 32: (377, 320), 256: (2683, 2528)}


def test_mixture_entropy(independent):
    _, t = independent
    assert [round(h, 3) for _, h in m.entropy_table()] == ENTROPY
    assert [h for _, h in m.entropy_table()] == pytest.approx(t["entropy"], abs=1e-12)
    assert m.entropy_crossing() == pytest.approx(0.4263, abs=5e-5)
    assert m.entropy_crossing() == pytest.approx(t["crossing"], abs=1e-9)


def test_entropy_rises_all_the_way_and_is_concave():
    h = [m.mixture_entropy(i / 200) for i in range(201)]
    assert all(b > a for a, b in zip(h, h[1:]))
    assert all(h[i + 1] - h[i] < h[i] - h[i - 1] for i in range(1, 200))


def test_block_test(independent):
    _, t = independent
    assert m.P_DETECT == pytest.approx(0.99893, abs=5e-6)
    assert m.P_DETECT == pytest.approx(t["pDetect"], abs=1e-9)
    # A text block never passes; nor does one striped inside.
    assert m.mean_statistic(0) > 20_000
    assert m.p_block_flagged(0) < 1e-12
    assert m.p_block_flagged(0.5) < 1e-12


def test_alarm_lines(independent):
    _, t = independent
    got = m.thresholds_table()
    assert {k: (j, round(mean)) for k, (j, mean) in got.items()} == THRESHOLDS
    for k, (j, mean) in got.items():
        assert (j, mean) == (t["thresholds"][k][0], pytest.approx(t["thresholds"][k][1]))


def test_sampled_table(independent):
    _, t = independent
    assert m.sampled_table() == SAMPLED == t["sampled"]


def test_the_specs_table_is_the_normal_approximation():
    ids = {4: "sample-4", 8: "sample-8", 16: "sample-16", 32: "sample-32", 256: "full"}
    for size, policy in ids.items():
        got = []
        for pattern in m.TABLE_PATTERNS:
            v = m.verdict(pattern, policy)
            got.append(m._least_true(
                lambda a: m.normal_alarm_probability(a, v.threshold_j, m.FILES - a, v.p_clean, v.p_file) >= m.TARGET,
                m.FILES,
            ))
        assert got == SPEC_SAMPLED[size]
        assert all(0 <= s - e <= max(1, 0.025 * s) for s, e in zip(got, SAMPLED[size]))


def test_exact_and_normal_agree_near_the_answer():
    for size, policy in ((8, "sample-8"), (256, "full")):
        v = m.verdict("one-block", policy)
        a = v.files_to_alarm
        exact = m.alarm_probability(a, v.threshold_j, m.FILES - a, v.p_clean, v.p_file)
        normal = m.normal_alarm_probability(a, v.threshold_j, m.FILES - a, v.p_clean, v.p_file)
        assert exact == pytest.approx(normal, abs=0.005), size


def test_anchored_header_and_changed_blocks(independent):
    _, t = independent
    assert m.verdict("first-block", "anchored-8").files_to_alarm == 50 == t["anchoredFirst"]
    # Anchoring does nothing for a block in the interior.
    assert m.verdict("one-block", "anchored-8").files_to_alarm == SAMPLED[8][0]
    for pattern in ("first-block", "one-block", "every-16th", "every-4th", "whole"):
        v = m.verdict(pattern, "changed")
        assert (v.files_to_alarm, v.threshold_j, v.reads) == (11, 11, 32_000)
    assert t["changed"] == {1: 11, 16: 11, 256: 11} and t["changedJ"] == 11
    assert m.churn_sweep() == {"10,000 changed files": 24, "64 changed blocks a file": 21}
    assert (t["churn10000"], t["blocks64"]) == (24, 21)


def test_false_flag_sweep(independent):
    _, t = independent
    got = m.fb_sweep()
    assert {fb: list(v.values()) for fb, v in got.items()} == t["fbSweep"]
    assert [got[fb]["sample-8 one-block"] for fb in (1e-5, 1e-4, 1e-3)] == [719, 1786, 5134]
    assert [got[fb]["changed one-block"] for fb in (1e-5, 1e-4, 1e-3)] == [4, 11, 32]


def test_monte_carlo_agrees(independent):
    mod, _ = independent
    rng = random.Random(mod.SEED)
    for e, size, policy_p in ((1, 8, "one-block"), (16, 8, "every-16th"), (64, 4, "every-4th")):
        est, half = mod.mc_p_att(e, size, 100_000, rng)
        assert abs(est - m.verdict(policy_p, f"sample-{size}").p_file) <= half
    v = m.verdict("one-block", "sample-8")
    a = v.files_to_alarm
    exact = m.alarm_probability(a, v.threshold_j, m.FILES - a, v.p_clean, v.p_file)
    est, half = mod.mc_alarm(m.FILES - a, v.p_clean, a, v.p_file, v.threshold_j, 5_000, rng)
    assert abs(est - exact) <= half


def test_sampling_more_helps_one_block_and_hurts_the_whole_file():
    table = m.sampled_table()
    one_block = [table[k][0] for k in (4, 8, 16, 32)]
    whole = [table[k][3] for k in (4, 8, 16, 32)]
    assert one_block == sorted(one_block, reverse=True)
    assert whole == sorted(whole)
    assert table[4][3] < table[256][3]


def test_no_count_test_here_catches_striping_inside_blocks():
    for q in m.POLICIES:
        assert m.verdict("byte-stripe", q.id).files_to_alarm is None
        assert m.first_alarm("byte-stripe", q.id) is None


def test_a_drip_under_the_line_is_missed_by_the_per_diff_count():
    assert m.slow_drip(5) == pytest.approx(0.105, abs=0.001)
    assert m.slow_drip(1) < 0.01
    assert m.slow_drip(11) > 0.99


def test_attacker_work():
    assert m.PATTERN_BY_ID["one-block"].work == 1 / 256
    assert m.whole_file_equivalent() == 390


def test_posterior_fed_with_the_scans_detection_rate(independent):
    _, t = independent
    pd = m.restore_posterior("one-block", "changed")
    assert pd == pytest.approx(t["posteriorChanged"], abs=1e-6)
    assert m.expected_flags("one-block", "changed") == [3, 3, 3, 23, 183, 1801, 17984]
    # A scan that cannot see the pattern learns nothing: the prior comes back.
    from app import restore

    prior_cdf = restore.p_dirty(restore.prior())
    assert m.restore_posterior("byte-stripe", "full") == pytest.approx(prior_cdf, abs=1e-9)


# --- the scenario ---------------------------------------------------------------


def test_trace_invariants():
    assert_trace_invariants(simulate_intermittent(), TraceProfile(phases=PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate_intermittent)
    assert simulate_scenario(INTERMITTENT) == simulate_intermittent()


def test_modules_are_pure():
    assert_engine_is_pure(m)
    assert_engine_is_pure(scenario_module)


def test_alerts_stay_zero_and_the_named_copy_is_clean():
    trace = simulate_intermittent()
    assert all(s.metadata_alerts == 0 for s in trace)
    first_dirty = next(i for i, a in enumerate(m.RUINED_BY_SNAPSHOT, start=1) if a)
    for s in trace:
        if s.last_clean_snapshot > 0:
            assert s.last_clean_snapshot == first_dirty - 1
    verdict = next(s for s in trace if s.phase == "verdict")
    assert verdict.last_clean_snapshot == 3
    assert facts()["sample_pick"] == 5  # what the sample would have certified


def test_no_certainty_before_the_changed_blocks_are_read():
    trace = simulate_intermittent()
    for s in trace:
        if PHASES.index(s.phase) < PHASES.index("verdict"):
            assert s.content_confidence_percent == 0
            assert s.last_clean_snapshot == -1
        else:
            assert s.content_confidence_percent == 99


def test_entropy_on_the_trace_moves_by_four_hundredths():
    values = {s.file_entropy_bits for s in simulate_intermittent()}
    assert values == {5.0, 5.043}


def test_no_step_claims_proof_or_the_products_policy():
    from app.leveling import registry

    for s in simulate_intermittent()[2:]:
        for text in [s.description, *registry().get(s.description, {}).values()]:
            assert "provably" not in text.lower()
            assert "cyber detect scans" not in text.lower()
            assert "cybersense" not in text.lower()


def test_prose_is_leveled():
    client = TestClient(api)
    path = f"/api/detect?scenario={INTERMITTENT}"
    one, three, five = (client.get(f"{path}&level={n}").json() for n in (1, 3, 5))
    for a, b, c in zip(one["trace"][2:], three["trace"][2:], five["trace"][2:]):
        assert len({a["description"], b["description"], c["description"]}) == 3
        assert len(a["description"]) > len(c["description"])
        for key in a:
            if key != "description":
                assert a[key] == b[key] == c[key]
    notes = {r["intermittent"]["note"] for r in (one, three, five)}
    assert len(notes) == 3


def test_endpoints_and_the_other_scenarios_are_unchanged():
    client = TestClient(api)
    body = client.get(f"/api/detect?scenario={INTERMITTENT}").json()
    panel = body["intermittent"]
    assert len(panel["rows"]) == len(m.PATTERNS) * len(m.POLICIES)
    assert panel["rows"] == json.loads(intermittent_panel().model_dump_json(by_alias=True))["rows"]
    for other in ("baseline", "dwell-exceeds-retention", "slow-start"):
        answer = client.get(f"/api/detect?scenario={other}").json()
        assert "intermittent" not in answer
        assert all("ruinedFiles" not in s and "fileEntropyBits" not in s for s in answer["trace"])
    tables = client.get("/api/intermittent").json()
    assert tables["filesToAlarm"]["8"] == SAMPLED[8]
    assert tables["parameters"]["source"] == "estimate"
    assert len(simulate()) == 9
