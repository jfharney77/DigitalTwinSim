"""The slow check (about ten seconds): a log that is actually cleaned, against
the closed form the engine uses (DCI-023, spec section 3).

Tolerances, and why they are what they are:

* FIFO simulation against ``wa_fifo``: 3 %, the spec's acceptance figure.
  The runs here land within about 1 %; the residue is sampling noise in the
  mean valid fraction of a few thousand cleaned blocks.
* Greedy no higher than FIFO: greedy may exceed the closed form by at most
  1 %, an allowance for that same noise. In these runs it is 1 % to 15 %
  below.
* Greedy against Desnoyers' Equation 15 (greedy as FIFO with a block-size
  correction): 3 %.
"""

from __future__ import annotations

import pytest

import app.gc_sim as gc_module
from app.flash import wa_fifo
from app.gc_sim import simulate_gc
from twinkit.testing import assert_engine_is_pure

ALPHAS = (0.30, 0.50, 0.70, 0.80, 0.90, 0.95)
KW = dict(blocks=256, pages_per_block=64, reserve=2, warm_turns=5.0, measure_turns=10.0)
PAGES = 64


def closed(alpha: float) -> float:
    # The simulation's effective alpha can sit above the engine's 0.98 clamp
    # only by accident; ask the unclamped closed form.
    return wa_fifo(alpha, 0.0001, 0.9999)


@pytest.fixture(scope="module")
def runs():
    return {
        (a, policy): simulate_gc(a, policy, seed=11, **KW)
        for a in ALPHAS for policy in ("fifo", "greedy")
    }


def test_closed_form_matches_the_fifo_simulation_within_three_percent(runs):
    for a in ALPHAS:
        r = runs[(a, "fifo")]
        ratio = r.write_amplification / closed(r.alpha_effective)
        assert abs(ratio - 1.0) < 0.03, (a, r, ratio)


def test_the_reserve_raises_the_effective_alpha(runs):
    """Two blocks in 256 held erased: about 1 % more of the flash is live
    than the nominal figure says, and at alpha 0.95 that is worth over 10 %
    of write amplification. Ignoring it is how a simulation appears to
    disagree with the closed form."""
    for a in ALPHAS:
        r = runs[(a, "fifo")]
        assert 1.004 < r.alpha_effective / r.alpha_nominal < 1.02
    r = runs[(0.95, "fifo")]
    assert r.write_amplification / closed(r.alpha_nominal) > 1.10


def test_greedy_is_no_higher_than_fifo(runs):
    for a in ALPHAS:
        g = runs[(a, "greedy")]
        assert g.write_amplification <= closed(g.alpha_effective) * 1.01, (a, g)
        assert g.write_amplification <= runs[(a, "fifo")].write_amplification * 1.01


def test_greedy_matches_the_published_block_size_correction(runs):
    """Desnoyers (SYSTOR 2012), Equation 15: greedy cleaning with Np pages a
    block behaves as LRU at alpha' = (1 + 1/(2 Np)) alpha, divided by the
    same factor. His alpha is T/U, the reciprocal of the one used here."""
    k = 1.0 + 1.0 / (2 * PAGES)
    for a in ALPHAS:
        g = runs[(a, "greedy")]
        predicted = closed(g.alpha_effective / k) / k
        assert abs(g.write_amplification / predicted - 1.0) < 0.03, (a, g, predicted)


def test_measured_wa_is_one_over_one_minus_x(runs):
    """WA = 1/(1 - x) is bookkeeping, so the simulation must show it."""
    for r in runs.values():
        assert r.programs == pytest.approx(r.host_writes + r.cleans * PAGES * r.victim_valid_fraction, rel=0.002)
        assert r.write_amplification == pytest.approx(1.0 / (1.0 - r.victim_valid_fraction), rel=0.01)


def test_the_simulation_is_seeded_and_repeatable():
    small = dict(blocks=64, pages_per_block=16, warm_turns=2.0, measure_turns=2.0)
    a = simulate_gc(0.8, "greedy", seed=3, **small)
    assert a == simulate_gc(0.8, "greedy", seed=3, **small)
    assert a != simulate_gc(0.8, "greedy", seed=4, **small)


def test_bad_arguments_are_refused():
    with pytest.raises(ValueError):
        simulate_gc(0.8, "random")
    with pytest.raises(ValueError):
        simulate_gc(0.8, reserve=1)
    with pytest.raises(ValueError):
        simulate_gc(0.999, blocks=64)


def test_the_simulation_is_pure_and_the_engine_never_imports_it():
    import ast
    import pathlib

    assert_engine_is_pure(gc_module)
    app_dir = pathlib.Path(gc_module.__file__).parent
    for name in ("engine.py", "flash.py", "flash_view.py", "labs.py", "main.py",
                 "presets.py", "validation.py", "constants.py", "models.py"):
        tree = ast.parse((app_dir / name).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                names = [node.module or ""] + [a.name for a in node.names]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            else:
                continue
            assert not any("gc_sim" in n for n in names), f"{name} imports gc_sim"
