"""Inputs of different shapes (``app/shapes.py``, TI-076).

The rule pinned here is Triton's ``GetDynamicBatch``: same-shaped requests at
the head of the queue batch together, a request of another shape sends the
pending batch at once, and nothing is reordered."""

from __future__ import annotations

import ast

import pytest
from fastapi.testclient import TestClient

import app.shapes as shapes_module
from app.engine import (
    MAX_BATCH_SIZE,
    MAX_QUEUE_DELAY_US,
    arrivals,
    batch_records,
    dynamic_run,
    exec_us,
    gpu_busy_us_by,
    end_us,
    run_schedule,
)
from app.leveling import leveled
from app.main import app as api
from app.shapes import (
    ALTERNATING,
    SHAPE_LENGTHS,
    alternating,
    one_shape,
    padding_factor,
    random_four,
    run_mix,
    shape_rows,
    shapes_response,
)
from twinkit.testing import IMPURE_MODULES

CLIENT = TestClient(api)
ROWS = {r.id: r for r in shape_rows()}


def _same(a, b) -> bool:
    return a.requests == b.requests and a.batches == b.batches


@pytest.mark.parametrize("max_batch,delay,limit", [
    (MAX_BATCH_SIZE, MAX_QUEUE_DELAY_US, 0),
    (MAX_BATCH_SIZE, 0, 0),
    (1, 0, 0),
    (4, 500, 3),
])
def test_no_shapes_and_one_shape_are_the_same_schedule(max_batch, delay, limit):
    plain = run_schedule(arrivals(), max_batch, delay, limit)
    uniform = run_schedule(arrivals(), max_batch, delay, limit, shapes=["x"] * 68)
    assert _same(plain, uniform)
    assert batch_records(plain) == batch_records(uniform)


def test_the_one_shape_row_is_the_trace():
    assert _same(run_mix(one_shape()), dynamic_run())
    assert (ROWS["one"].executions, ROWS["one"].gpu_us) == (19, 72_000)


def test_two_alternating_shapes_leave_no_batch_at_all():
    row = ROWS["alternating"]
    assert row.executions == 68
    assert row.gpu_us == 170_000 == 68 * exec_us(1)
    assert row.mean_batch == 1.0
    assert set(alternating()) == set(ALTERNATING)


def test_a_mismatch_sends_the_pending_batch_without_waiting():
    s = run_schedule([0, 100], 8, 2_000, shapes=["a", "b"])
    assert [(b.dispatch_us, b.size) for b in s.batches][0] == (100, 1)
    assert batch_records(s)[0].reason == "shape"


def test_the_batcher_does_not_reorder():
    s = run_schedule([0, 0, 0, 0], 8, 2_000, shapes=["a", "a", "b", "a"])
    assert [b.request_ids for b in s.batches] == [(0, 1), (2,), (3,)]
    assert [r.reason for r in batch_records(s)][:2] == ["shape", "shape"]


@pytest.mark.parametrize("seed", range(20))
def test_no_batch_ever_mixes_shapes(seed):
    lengths = random_four(seed)
    s = run_mix(lengths)
    assert sorted(i for b in s.batches for i in b.request_ids) == list(range(68))
    for b in s.batches:
        assert len({lengths[i] for i in b.request_ids}) == 1
        assert b.size <= MAX_BATCH_SIZE
        assert list(b.request_ids) == list(range(b.request_ids[0], b.request_ids[-1] + 1))


def test_every_row_answers_everything_and_drops_nothing():
    for row in ROWS.values():
        assert row.requests_dropped == 0
        assert row.requests_served == 68
        assert sum(len(b.lengths) for b in row.batches) == 68
        assert len(row.batches) == row.executions


def test_padding_restores_batching_and_charges_for_it():
    padded = [max(random_four())] * 68
    at_one = run_mix(padded, 1.0)
    assert len(at_one.batches) == 19
    assert gpu_busy_us_by(at_one, end_us(at_one)) == ROWS["one"].gpu_us
    row = ROWS["padded"]
    assert row.padding_factor > 1.0
    assert row.padding_factor == round(padding_factor(random_four()), 3)
    assert row.gpu_us > ROWS["one"].gpu_us
    assert row.gpu_us < ROWS["random"].gpu_us
    # The lanes keep what the clients sent, not the padded length.
    assert {n for b in row.batches for n in b.lengths} == set(SHAPE_LENGTHS)
    assert row.padded_length == max(SHAPE_LENGTHS)


def test_random_sits_between_one_shape_and_the_worst_case():
    assert (
        ROWS["one"].executions
        < ROWS["random"].executions
        < ROWS["alternating"].executions
    )


def test_a_shape_list_of_the_wrong_length_is_refused():
    with pytest.raises(ValueError):
        run_schedule([0, 1], 8, 0, shapes=["a"])


def test_the_only_impurity_is_a_seeded_generator():
    tree = ast.parse(open(shapes_module.__file__, encoding="utf-8").read())
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            assert node.module != "random"
            imported.add(node.module.split(".")[0])
    assert not imported & (IMPURE_MODULES - {"random"})
    uses = [
        n for n in ast.walk(tree)
        if isinstance(n, ast.Attribute)
        and isinstance(n.value, ast.Name)
        and n.value.id == "random"
    ]
    assert [u.attr for u in uses] == ["Random"]


def test_the_panel_reads_at_three_registers_and_keeps_its_numbers():
    base = shapes_response()
    one, three, five = (leveled(base, n) for n in (1, 3, 5))
    for attr in ("intro", "rule", "cost_note"):
        texts = [getattr(r, attr) for r in (one, three, five)]
        assert len(set(texts)) == 3
        assert len(texts[0]) > len(texts[2])
    assert [r.name for r in one.remedies] == [r.name for r in five.remedies]
    assert all(a.text != b.text for a, b in zip(one.remedies, five.remedies))
    assert one.rows == five.rows


def test_the_route():
    body = CLIENT.get("/api/shapes").json()
    assert [r["id"] for r in body["rows"]] == ["one", "alternating", "random", "padded"]
    assert len(body["remedies"]) == 3
