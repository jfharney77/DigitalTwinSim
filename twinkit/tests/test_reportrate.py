"""twinkit.reportrate: the wait for the next report is half the interval on
average and the whole interval at worst."""

from __future__ import annotations

import ast
import pathlib

import pytest

from twinkit import reportrate
from twinkit.reportrate import avg_wait_ms, avg_wait_saved_ms, interval_ms, worst_wait_ms


@pytest.mark.parametrize(
    "rate, interval, average",
    [(125, 8.0, 4.0), (500, 2.0, 1.0), (1000, 1.0, 0.5), (2000, 0.5, 0.25),
     (4000, 0.25, 0.125), (8000, 0.125, 0.0625)],
)
def test_the_binary_rates_are_exact(rate, interval, average):
    """Every rate here divides 1000 into a binary fraction, so no tolerance."""
    assert interval_ms(rate) == interval
    assert worst_wait_ms(rate) == interval
    assert avg_wait_ms(rate) == average


def test_the_average_is_the_mean_of_a_uniform_arrival():
    """Rebuilt by another route: average the wait over evenly spaced arrival
    moments inside one interval."""
    for rate in (125, 1000, 4000, 8000):
        gap = 1000.0 / rate
        n = 100_000
        mean = sum(gap - (i + 0.5) * gap / n for i in range(n)) / n
        assert mean == pytest.approx(avg_wait_ms(rate), rel=1e-9)


def test_four_times_the_rate_saves_three_eighths_of_a_millisecond():
    assert avg_wait_saved_ms(1000, 4000) == 0.375
    assert avg_wait_saved_ms(4000, 1000) == -0.375
    assert avg_wait_saved_ms(1000, 1000) == 0.0


def test_the_reflex_twins_typed_constant_is_the_one_kilohertz_average():
    """NvidiaReflex types 0.5 ms for the wait at 1,000 Hz; this is where
    that number comes from. Read as text: twinkit never imports a twin."""
    engine = pathlib.Path(__file__).resolve().parents[2] / "NvidiaReflex/backend/app/engine.py"
    if not engine.exists():
        pytest.skip("NvidiaReflex is not in this checkout")
    values = {
        node.targets[0].id: node.value.value
        for node in ast.parse(engine.read_text()).body
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
        and isinstance(node.value, ast.Constant)
    }
    assert values["USB_POLL_WAIT_MS"] == avg_wait_ms(1000)


@pytest.mark.parametrize("bad", [0, -1000, float("nan")])
def test_a_rate_that_is_not_positive_is_refused(bad):
    with pytest.raises(ValueError):
        interval_ms(bad)


def test_the_module_imports_nothing():
    tree = ast.parse(pathlib.Path(reportrate.__file__).read_text())
    imported = [
        n for n in ast.walk(tree)
        if isinstance(n, (ast.Import, ast.ImportFrom))
        and not (isinstance(n, ast.ImportFrom) and n.module == "__future__")
    ]
    assert imported == []
