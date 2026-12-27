"""``GET /api/resiliency``: the model in ``availability.py`` as page data
(DCI-130).

Pure data built once at import. The page recomputes the model as the
reader moves a slider, from the ``counts`` and ``rates`` served here and
the same closed forms (``frontend/src/availability.ts``, kept equal to this
module by ``tests/test_frontend_fixture.py``). Every rate is an estimate
and the prose says so.
"""

from __future__ import annotations

from . import availability as av
from .constants import ESTIMATES, FIT_HOURS, HOURS_PER_YEAR, SOURCES_READ
from .engine import CPO_PATH, PLUGGABLE_PATH
from .leveling import L
from .models import (
    BreakEvenRow,
    ResiliencyCounts,
    ResiliencyRate,
    ResiliencyResponse,
    ResiliencyResult,
    SourceRead,
)

#: Decimal places on the wire.
PLACES = 4

#: id -> (label, slider minimum, maximum, step, on a slider).
_CONTROLS = {
    "module_fit": ("Pluggable module, apart from its lasers", 0, 2_000, 10, True),
    "engine_fit": ("Optical engine", 0, 40, 0.1, True),
    "osa_dark_hours": ("Ports dark before the switch is replaced", 0, 168, 1, True),
    "wait_hours": ("Wait for a technician", 0, 24, 0.5, True),
    "laser_fit": ("Laser, in either build", 0, 500, 5, False),
    "els_fit": ("Laser module, apart from its lasers", 0, 500, 5, False),
    "swap_hours": ("Faceplate swap", 0, 2, 0.25, False),
    "switch_out_hours": ("Switch out for an engine repair", 0, 24, 0.5, False),
}


def _r(x: float | None) -> float | None:
    return None if x is None else round(x, PLACES)


def result(rates: av.Rates = av.DEFAULT_RATES) -> ResiliencyResult:
    t = av.terms(rates)
    return ResiliencyResult(
        **{k: _r(v) for k, v in t.items()},
        pluggable=_r(av.expected_port_hours(PLUGGABLE_PATH, rates)),
        cpo_faceplate=_r(av.faceplate_port_hours(rates)),
        cpo=_r(av.expected_port_hours(CPO_PATH, rates)),
        ratio=_r(av.ratio(rates)),
        ceiling_ratio=_r(av.ceiling_ratio(rates)),
        port_hours_per_engine_fit=_r(av.port_hours_per_engine_fit(rates)),
        engine_fit_for_parity=_r(av.engine_fit_for(1, rates)),
        engine_fit_for_ten_x=_r(av.engine_fit_for(10, rates)),
        incident_ratio=_r(av.incident_ratio(rates)),
    )


_D = av.DEFAULT_RATES
_E_PL = av.expected_port_hours(PLUGGABLE_PATH, _D)
_E_ELS = av.faceplate_port_hours(_D)
_CEILING = av.ceiling_ratio(_D)
_PARITY = av.engine_fit_for(1, _D)
_NEED = round(av.module_fit_for(10, _D), -2)
_INCIDENTS = av.incident_ratio(_D)
_SHOW = av.engine_hours_to_show(_PARITY)
_SWITCH_YEARS = _SHOW / av.optical_engines() / HOURS_PER_YEAR

RESILIENCY = ResiliencyResponse(
    title="Does ten times hold?",
    summary=L(
        novice=(
            "NVIDIA says this design is ten times more resilient than a "
            "switch with plug-in transceivers. It does not say how that "
            "was measured, and nobody publishes how often these parts "
            "fail. So this panel does not check the claim. It shows what "
            "the claim would need. It counts port-hours: one port out of "
            "action for one hour is one port-hour. The failure rates are "
            "guesses, and the sliders let you change them. One FIT is one "
            "failure in a billion hours of running."
        ),
        standard=(
            "NVIDIA claims ten times better network resiliency for "
            "co-packaged optics and publishes no baseline. This panel "
            "holds the claim against a stated model: expected port-hours "
            "lost per switch per year, from the part counts the trace "
            "already uses. Every failure rate and repair time is an "
            "estimate, so every result is conditional on them. One FIT is "
            "one failure in a billion device-hours."
        ),
        expert=(
            "Expected port-hours lost per switch-year from the trace's "
            "part counts. All rates estimated; results conditional."
        ),
    ),
    verdict=L(
        novice=(
            f"On these guesses the ordinary switch loses {_E_PL:.2f} "
            f"port-hours a year and this one {_E_ELS:.2f}. That is about "
            f"{_CEILING:.0f} times better, not ten, and only if the "
            "light-making parts beside the chips never fail. Those parts "
            "cannot be swapped from the front. If each one fails at more "
            f"than {_PARITY:.1f} FIT, this switch comes out worse than "
            "the ordinary one. Ten times needs two things at once: the "
            f"electronics in a plug-in transceiver failing at about "
            f"{_NEED:,.0f} FIT, and the built-in parts almost never "
            "failing. Neither figure is published, so the claim is "
            "neither confirmed nor ruled out here."
        ),
        standard=(
            "On the default estimates ten times does not hold. The "
            f"pluggable build loses {_E_PL:.2f} port-hours a year and "
            f"this one {_E_ELS:.2f} to its laser modules, a ratio of "
            f"{_CEILING:.2f} with engines that never fail, and no engine "
            "rate raises it. If a failed engine takes the switch out of "
            f"service, the two builds are level at {_PARITY:.1f} FIT per "
            "engine, and above that this build loses more. Ten times "
            "needs the pluggable module's non-laser electronics to fail "
            f"at about {_NEED:,.0f} FIT or more while the engines almost "
            "never do. Counting failures and not port-hours, which is "
            "how NVIDIA's product page words it, the ratio is "
            f"{_INCIDENTS:.2f} at best on the same estimates. No source "
            "publishes any of these rates, so the claim is neither "
            "confirmed nor refuted: it is a statement about engine "
            "reliability that the public record cannot yet check."
        ),
        expert=(
            f"Default estimates: {_CEILING:.2f}x at best, parity at "
            f"{_PARITY:.1f} FIT per engine, 10x needs about {_NEED:,.0f} "
            "FIT of pluggable electronics and near-zero engine failures. "
            "Unverifiable from published data."
        ),
    ),
    assumptions=[
        (
            "A failed optical engine is not a faceplate repair: its "
            "sub-assembly's six ports stay dark until the switch is taken "
            "out, and then all 144 are down. This is the twin's reading "
            "of NVIDIA's manual, which documents no field procedure."
        ),
        (
            "A failed laser in a pluggable module costs the whole module, "
            "two ports, from the first minute. A failed laser in a laser "
            "module costs its own port until the swap and all eight "
            "during it."
        ),
        (
            "Every port-hour counts the same. Eight ports dark at once on "
            "one switch may stall a job that two would not; the model "
            "does not price that."
        ),
        (
            "Failure rates are constant, with no early-life or wear-out "
            "failures and no spare lasers. Fibre, connectors and cables, "
            "which both builds have, are left out."
        ),
        (
            "Showing an engine rate no higher than "
            f"{_PARITY:.1f} FIT at 95% confidence takes about "
            f"{_SHOW / 1e6:,.0f} million engine-hours with no failure, "
            f"which is {_SWITCH_YEARS:,.0f} switch-years. The one "
            "co-packaged test read for this panel reports one million "
            "port-hours, on another vendor's switch."
        ),
    ],
    rates=[
        ResiliencyRate(
            id=key,
            label=label,
            unit=ESTIMATES[key].unit,
            value=ESTIMATES[key].value,
            min=lo,
            max=hi,
            step=step,
            slider=slider,
            basis=ESTIMATES[key].source,
            blurb=ESTIMATES[key].blurb,
        )
        for key, (label, lo, hi, step, slider) in _CONTROLS.items()
    ],
    counts=ResiliencyCounts(**av.counts()),
    result=result(),
    table=[
        BreakEvenRow(**{k: _r(v) for k, v in row.items()})
        for row in av.break_even_table()
    ],
    engine_hours_to_show_parity=round(_SHOW),
    hours_per_year=HOURS_PER_YEAR,
    fit_hours=FIT_HOURS,
    sources=[SourceRead(**s) for s in SOURCES_READ],
)
