"""Dell's published ceiling set beside the engine's temperatures (DCI-107).

The engine computes what the parts do; ``xr7620_rules.py`` holds what Dell's
tables support. This module joins the two for an XR7620 run, after the
engine has finished: it fills the ``Summary`` ceiling read-out and adds one
log line at the start and at every change of inlet temperature, naming the
part that sets the ceiling. It makes no claim that the tables were derived
from temperatures like the engine's. Other platforms pass through untouched.

Pure: no I/O, no clock, no randomness (AST-checked in
``tests/test_xr7620_rules.py``).
"""

from __future__ import annotations

from .models import LogEntry, Scenario, SimState, Summary
from .constants import value as C
from .xr7620_rules import GPU_LABELS, binding_label, caveat, ceiling_c, describe

#: The ambient operating range's top each card's maker publishes, in °C, and
#: the document it is read from. Cards with no datasheet read are absent.
CARD_RATED_AMBIENT_C: dict[str, tuple[float, str]] = {
    "a30": (55, "NVIDIA A30 product brief PB-10418-001_v03"),
    "a100": (50, "NVIDIA A100 80GB PCIe product brief PB-10577-001_v03"),
}


def ceiling_line(scenario: Scenario, inlet_c: float) -> tuple[str, str]:
    """(severity, message) for one inlet temperature on this build."""
    cfg, altitude_m = scenario.config, scenario.environment.altitude_m
    c = ceiling_c(cfg, altitude_m)
    text = describe(cfg, altitude_m)
    if c.limit_c is None:
        return "warning", f"{text} ({caveat(c)})"
    over = inlet_c - c.limit_c
    if over > 0:
        return "warning", (
            f"{text} The inlet is {inlet_c:g} °C, {over:.1f} °C over it. ({caveat(c)})"
        )
    return "info", f"{text} The inlet is {inlet_c:g} °C, inside it. ({caveat(c)})"


#: Time constants a step must last before its margin is read.
SETTLE_TAUS = 4


def card_air_c(state: SimState, cards: int) -> float:
    """The air reaching the double-width cards in one tick, in °C: the
    card's temperature less its own rise over that air (the engine's
    ``t_gpu = air + (P / n) * R``). Exact once the card has settled."""
    return state.gpu_temp_c - (state.gpu_power_w / cards) * C("gpu_r_th")


def margin_line(
    scenario: Scenario, trace: list[SimState], steps: list[tuple[int, float]]
) -> LogEntry | None:
    """The margin Dell kept, in the model: at the highest inlet step inside
    the tables' ceiling, the air the engine delivers to the cards against the
    ambient limit the card's maker publishes. None when the build has no
    card, no datasheet was read for it, or no step is inside the ceiling."""
    cfg = scenario.config
    cards = int(cfg.accels_double_wide)
    rated = CARD_RATED_AMBIENT_C.get(cfg.gpu_model)
    c = ceiling_c(cfg, scenario.environment.altitude_m)
    if not cards or rated is None or c.limit_c is None or not trace:
        return None
    inside = [(i, t, v) for i, (t, v) in enumerate(steps) if v <= c.limit_c + 1e-9]
    if not inside:
        return None
    i, start, inlet_c = max(inside, key=lambda x: (x[2], x[1]))
    end = steps[i + 1][0] if i + 1 < len(steps) else scenario.duration_s + 1
    # Four time constants leave under 2% of a step unsettled; a shorter step
    # gets no line rather than a number that is still moving.
    if end - start < SETTLE_TAUS * C("gpu_tau"):
        return None
    settled = [s for s in trace if start <= s.t < end and s.powered_on]
    if not settled:
        return None
    air = card_air_c(settled[-1], cards)
    limit, doc = rated
    return LogEntry(t=settled[-1].t, severity="info", message=(
        f"Margin at the ceiling, in the model: with the inlet at {inlet_c:g} °C "
        f"(Dell's tables allow {c.limit_c:.1f} °C) the air reaching the "
        f"{GPU_LABELS[cfg.gpu_model]} settles at {air:.1f} °C. {doc} gives "
        f"an ambient operating limit of {limit:g} °C, so the model leaves "
        f"{limit - air:+.1f} °C. Reading NVIDIA's ambient as the air entering "
        "the card is the twin's; the model's airflow is an estimate, and Dell's "
        "tables are not claimed to be derived this way."
    ))


def annotate(
    scenario: Scenario, log: list[LogEntry], summary: Summary,
    trace: list[SimState] | None = None,
) -> tuple[list[LogEntry], Summary]:
    """The engine's log and summary with the ceiling read-out added, and,
    given the trace, the margin line."""
    if scenario.config.platform != "xr7620":
        return log, summary
    steps = [(0, scenario.environment.inlet_c)] + [
        (min(e.at_s, scenario.duration_s), e.value)
        for e in sorted(scenario.events, key=lambda e: e.at_s)
        if e.action == "set-inlet" and e.value is not None and e.at_s <= scenario.duration_s
    ]
    added = []
    for t, inlet_c in steps:
        severity, message = ceiling_line(scenario, inlet_c)
        added.append(LogEntry(t=t, severity=severity, message=message))
    margin = margin_line(scenario, trace or [], steps)
    if margin is not None:
        added.append(margin)
    # Stable: at one tick the engine's own lines come first.
    merged = sorted(list(log) + added, key=lambda entry: entry.t)
    c = ceiling_c(scenario.config, scenario.environment.altitude_m)
    return merged, summary.model_copy(update={
        "ceiling_c": None if c.limit_c is None else round(c.limit_c, 1),
        "ceiling_part": binding_label(c),
        "ceiling_table": c.table,
        "ceiling_note": c.note,
    })
