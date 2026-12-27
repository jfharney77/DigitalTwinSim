"""The ``memory-ce-history`` trace (DCI-058): twelve weeks of correctable
memory errors on a working PowerEdge, read into fault modes, and one action
per DIMM.

Pure, like the engine that calls it. The model is ``memfault.py``; this
module scripts the faults, draws their errors with the seeded generator from
``prognostics.py``, and turns each week into a ``BringUpState`` step.

The story. Three DIMMs log correctable errors (CEs). ``A1`` has one bad cell
that a busy page reads often, so it logs the most errors by far. ``B2`` has a
bad row. ``A3`` has a bad bank, and from week 8 its errors reach other banks:
the whole device is failing. A count of errors ranks ``A1`` first; the
addresses say ``A1`` is the safest of the three, ``B2`` wants a spare row,
and ``A3`` is the one to replace.
"""

from __future__ import annotations

from .leveling import L
from .memfault import (
    GROWTH,
    HORIZON_YEARS,
    HOURS_PER_YEAR,
    MODES,
    NUMBERS,
    THETA,
    CeEvent,
    DimmVerdict,
    classify,
    dominant,
    p_ue_all,
    params,
    recommend,
    risk_curve,
    spread,
)
from .models import (
    BringUpState,
    MemDevice,
    MemDimm,
    MemFaultModel,
    MemModeRow,
    MemNumber,
    MemRisk,
    MemSnapshot,
)
from .prognostics import uniforms

SCENARIO = "memory-ce-history"
SEED = 58
WEEKS = 12
HORIZONS = [1, 2, 3, 4, 5]
GROWTHS = list(GROWTH)
DEFAULT_GROWTH = "none"
PPR = True

PHASES = ["quiet", "first-errors", "patterns", "widening", "verdict"]

#: Illustrative draw of the BMC's own power domain, as in the other scenarios.
BMC_WATTS = 6
_WEEK_H = 168.0


class Fault:
    """A scripted fault: where it is, when it starts, and how its errors
    spread over its footprint."""

    def __init__(self, dimm: str, device: int, mode: str, start_week: float, end_week: float,
                 count: int, bank: int, row: int | None, col: int | None, stream: int):
        self.dimm, self.device, self.mode = dimm, device, mode
        self.start_week, self.end_week, self.count = start_week, end_week, count
        self.bank, self.row, self.col, self.stream = bank, row, col, stream


#: The three faults. Their addresses and timing are illustrative; the event
#: counts are chosen so that the noisiest DIMM is the safest one.
FAULTS: list[Fault] = [
    # One cell in a page the workload reads all day.
    Fault("A1", 3, "bit", 0.5, 12.0, 40, bank=5, row=41_217, col=388, stream=11),
    # A row: same bank and row, any column.
    Fault("B2", 7, "row", 3.0, 12.0, 6, bank=12, row=9_004, col=None, stream=12),
    # A bank: any row and column of bank 20.
    Fault("A3", 5, "bank", 2.0, 8.0, 4, bank=20, row=None, col=None, stream=13),
    # The same device widening: errors now land in other banks too.
    Fault("A3", 5, "multibank", 8.0, 12.0, 3, bank=-1, row=None, col=None, stream=14),
]


def events(seed: int = SEED) -> list[CeEvent]:
    """Every CE of the twelve weeks, in time order. Each fault's errors are
    uniform in its time window and uniform over its footprint."""
    geo = params().geometry
    out: list[CeEvent] = []
    for f in FAULTS:
        u = uniforms(seed, f.stream, 4 * f.count)
        for i in range(f.count):
            ut, ub, ur, uc = u[4 * i: 4 * i + 4]
            t = (f.start_week + ut * (f.end_week - f.start_week)) * _WEEK_H
            bank = f.bank
            if f.bank < 0:
                # Any bank but the first one, so the widening is visible.
                bank = int(ub * (geo.banks - 1))
                bank = bank + 1 if bank >= 20 else bank
            row = f.row if f.row is not None else int(ur * geo.rows)
            col = f.col if f.col is not None else int(uc * geo.cols)
            out.append(CeEvent(round(t, 3), f.dimm, 0, f.device, bank, row, col))
    out.sort(key=lambda e: (e.t_h, e.dimm, e.device))
    return out


# --- the per-week reading ------------------------------------------------------


class _Tables:
    """Everything that does not depend on the events: P(UE) per mode for
    every growth and horizon, and each growth's risk curve for the
    years-to-threshold search."""

    def __init__(self) -> None:
        self.risks = {
            (g, h): p_ue_all(h * HOURS_PER_YEAR, params(g)) for g in GROWTHS for h in HORIZONS
        }
        self.curves = {g: risk_curve(params(g)) for g in GROWTHS}


def _r(x: float, digits: int = 6) -> float:
    return float(f"{x:.{digits}g}")


def snapshot(evs: list[CeEvent], week: int, tables: _Tables) -> MemSnapshot:
    """Every DIMM's reading from the events logged so far."""
    if not evs:
        return MemSnapshot(week=week, dimms=[], most_errors=None)
    readings = classify(evs, params())
    verdicts: dict[tuple[str, int, str], DimmVerdict] = {}
    for g in GROWTHS:
        for h in HORIZONS:
            for v in recommend(evs, h * HOURS_PER_YEAR, THETA, params(g), PPR,
                               risks=tables.risks[(g, h)],
                               curve=tables.curves[g] if h == HORIZON_YEARS else None):
                verdicts[(g, h, v.dimm)] = v
    dimms = []
    for dimm in sorted({r.dimm for r in readings}):
        devs = [r for r in readings if r.dimm == dimm]
        risks = [
            MemRisk(growth=g, horizon_years=h, p_ue=_r(verdicts[(g, h, dimm)].p_ue),
                    action=verdicts[(g, h, dimm)].action, reason=verdicts[(g, h, dimm)].reason)
            for g in GROWTHS for h in HORIZONS
        ]
        ytt = {g: verdicts[(g, HORIZON_YEARS, dimm)].years_to_theta for g in GROWTHS
               if verdicts[(g, HORIZON_YEARS, dimm)].action == "keep"}
        dimms.append(MemDimm(
            dimm=dimm,
            events=sum(d.events for d in devs),
            devices=[
                MemDevice(rank=d.rank, device=d.device, events=d.events, distinct=list(d.distinct),
                          posterior={m: _r(d.posterior[m], 4) for m in MODES},
                          dominant=dominant(d.posterior))
                for d in devs
            ],
            risks=risks,
            years_to_theta=ytt,
        ))
    most = max(dimms, key=lambda d: (d.events, d.dimm)).dimm
    return MemSnapshot(week=week, dimms=dimms, most_errors=most)


def action(snap: MemSnapshot, dimm: str, growth: str = DEFAULT_GROWTH, horizon: int = HORIZON_YEARS) -> str | None:
    for d in snap.dimms:
        if d.dimm == dimm:
            return next(r.action for r in d.risks if r.growth == growth and r.horizon_years == horizon)
    return None


def model() -> MemFaultModel:
    """The fixed facts the page draws beside the trace."""
    p = params()
    bit = spread("bit", p)
    rows = []
    for m in MODES:
        rows.append(MemModeRow(
            mode=m,
            spread=_r(spread(m, p), 4),
            vs_bit=_r(spread(m, p) / bit, 3),
            p_ue={g: _r(p_ue_all(HORIZON_YEARS * HOURS_PER_YEAR, params(g))[m], 4) for g in GROWTHS},
        ))
    numbers = [MemNumber(name=k, value=n.value, unit=n.unit, source=n.source, estimated=n.estimated)
               for k, n in NUMBERS.items()]
    return MemFaultModel(
        theta=THETA, horizons=HORIZONS, growths=GROWTHS, default_growth=DEFAULT_GROWTH,
        default_horizon=HORIZON_YEARS, ppr=PPR, modes=rows, numbers=numbers,
        basis=L(
            novice=(
                "This is the twin's own model, not Dell's rule. The size of a memory chip's grid is "
                "read from a Micron data sheet. How often chips develop faults, and which kinds, is "
                "read from a published study of a supercomputer's memory (DDR3, not today's DDR5). "
                "How fast faults grow, the type of error correction and the 0.1% line are choices "
                "the twin makes, and the page labels them as estimates."
            ),
            standard=(
                "The twin's model, not Dell's policy. Sourced: the DDR5 device's banks, rows and "
                "columns (Micron), the fault rate and mode mix (Hopper, ASPLOS 2015, DDR3), and that "
                "post-package repair maps in a spare row at the next reboot (Dell KB, DDR4). "
                "Estimated: ten devices per codeword, device-correcting ECC, the growth rates, and "
                "the 0.1% threshold, which is a choice."
            ),
            expert=(
                "Twin's model. Sourced: Micron geometry, Hopper rate and mix, PPR at reboot (DDR4 KB). "
                "Estimated: D = 10, SDDC-class ECC, escalation rates, theta."
            ),
        ),
    )


# --- the trace -------------------------------------------------------------------


def _phase(snap: MemSnapshot) -> str:
    """Read from the data, not the calendar: quiet with no events, widening
    once a device reads as a whole-device fault, patterns once every logging
    DIMM has a device with two or more events, first errors before that."""
    if not snap.dimms:
        return "quiet"
    if any(dev.posterior["multibank"] > 0.5 for d in snap.dimms for dev in d.devices):
        return "widening"
    if all(max(dev.events for dev in d.devices) >= 2 for d in snap.dimms) and len(snap.dimms) == 3:
        return "patterns"
    return "first-errors"


def _pct(p: float) -> str:
    return f"{100 * p:.3f}%"


def _prose(final: MemSnapshot) -> dict[str, str]:
    by = {d.dimm: d for d in final.dimms}
    a1, b2, a3 = by["A1"], by["B2"], by["A3"]

    def p3(d: MemDimm, g: str = DEFAULT_GROWTH) -> str:
        return _pct(next(r.p_ue for r in d.risks if r.growth == g and r.horizon_years == HORIZON_YEARS))

    return {
        "quiet": L(
            novice=(
                "The server is running its normal work. iDRAC, the management computer inside it, "
                "keeps a log of every memory error the processor fixes on the fly. This week the "
                "log is empty. Every memory stick, called a DIMM, is quiet, and there is nothing yet "
                "for the twin to read."
            ),
            standard=(
                "A working host, and iDRAC's log of correctable memory errors is empty. Each "
                "correctable error (CE) the memory controller fixes is logged with the DIMM and, "
                "where the platform decodes it, the device, bank, row and column."
            ),
            expert="Host up; CE log empty. Each CE carries DIMM, rank, device, bank, row, column.",
        ),
        "first": L(
            novice=(
                "Errors start to appear. Each one was fixed before it could do harm, so nothing is "
                "wrong with the work the server is doing. One error on its own says little: it could "
                "come from one bad memory cell or from a much bigger fault. The bars show the twin's "
                "best guess for each chip, and at first that guess is weak."
            ),
            standard=(
                "The first CEs arrive. Each was corrected, so the workload saw nothing. One event "
                "cannot tell a single cell from a bank: every footprint contains one address, so the "
                "posterior leans on the prior, which is mostly single-bit faults."
            ),
            expert="First CEs. With k = 1 the likelihood is uninformative; posterior equals prior.",
        ),
        "patterns": L(
            novice=(
                "With a few more errors per chip, the pattern of where they land tells the twin what "
                "kind of fault each chip has. A1's errors all hit the same single cell. B2's errors "
                "share one row but land in different columns. A3's errors are spread over many rows "
                "and columns of one bank. A big fault hitting the very same spot twice would be a long "
                "coincidence, so two or three errors are enough to tell the kinds apart."
            ),
            standard=(
                "Two or three events per device settle the mode. A1 repeats one address: a bad cell. "
                "B2 keeps one bank and row across columns: a row. A3 spreads over rows and columns of "
                "one bank: a bank. A wide fault hitting one column twice is a 1-in-2,048 coincidence, "
                "so the addresses carry far more than the count."
            ),
            expert=(
                "Distinct (bank, row, col) counts settle the mode in two or three events: A1 bit, "
                "B2 row, A3 bank."
            ),
        ),
        "widening": L(
            novice=(
                "A3's errors now land in a second bank of the same chip. A fault that crosses banks "
                "means the whole chip is failing. The error correction on this server can rescue a "
                "word when one chip of the group is bad, but not when two are. With one chip already "
                "gone, the next fault anywhere in its group would be an error nobody can fix. A1 still "
                "has the most errors, and it is still the safest of the three."
            ),
            standard=(
                "A3's errors reach a second bank: the device is failing whole. Device-correcting ECC "
                "rescues any one device of a codeword, so this rank has spent its correction, and the "
                "next fault anywhere in it is an uncorrectable error (UE). A1 still logs the most CEs."
            ),
            expert="A3 crosses banks: multibank posterior; the rank's single-device correction is spent.",
        ),
        "verdict": L(
            novice=(
                f"The verdict after twelve weeks. Replace A3: its chip has failed whole, and its "
                f"chance of an unfixable error in {HORIZON_YEARS} years is {p3(a3)}, far over the "
                f"0.1% line. Repair B2's row: the server can switch in a spare row at the next "
                f"restart. Keep A1, even with {a1.events} errors, the most of any: one bad cell read "
                f"many times is counted many times, but its chance of an unfixable error is only "
                f"{p3(a1)}. Counting errors measures how often a bad spot is read, not how dangerous "
                f"it is."
            ),
            standard=(
                f"Replace A3 ({a3.events} CEs; P(UE) in {HORIZON_YEARS} years {p3(a3)}, a whole device). "
                f"Repair B2's row ({b2.events} CEs) by post-package repair at the next reboot. Keep A1: "
                f"it has the most CEs ({a1.events}), but they are one cell read often, and its P(UE) is "
                f"{p3(a1)}. The count measures how often the bad cell is read, not how dangerous the "
                f"fault is. With fast growth, a bank fault would also be replaced: whether the mode "
                f"predicts anything depends on whether faults grow."
            ),
            expert=(
                f"Replace A3 (multibank, {p3(a3)} at {HORIZON_YEARS} y); PPR B2; keep A1 "
                f"({a1.events} CEs, {p3(a1)}). Count ranks inversely to risk."
            ),
        ),
    }


def simulate_memory_ce_history(seed: int = SEED) -> list[BringUpState]:
    """One step a week for twelve weeks, then the verdict. The host is
    powered on every step: every error in the log was corrected."""
    evs = events(seed)
    tables = _Tables()
    snaps = [snapshot([e for e in evs if e.t_h <= w * _WEEK_H], w, tables) for w in range(WEEKS + 1)]
    final = snaps[-1]
    text = _prose(final)
    states: list[BringUpState] = []
    seen = 0
    for w, snap in enumerate(snaps):
        n = sum(d.events for d in snap.dimms)
        new = n - seen
        seen = n
        phase = _phase(snap)
        key = {"quiet": "quiet", "first-errors": "first", "patterns": "patterns", "widening": "widening"}[phase]
        label = f"Week {w}: {n} correctable errors logged" if n else f"Week {w}: no errors logged"
        log = None
        if new:
            log = (f"Illustrative log: {new} correctable memory error{'s' if new != 1 else ''} this week; "
                   f"most so far on DIMM {snap.most_errors}")
        states.append(BringUpState(
            step=len(states), phase=phase, label=label, description=text[key],
            active_regions=["soc", "monitor", "sb-espi"] if new else ["soc", "monitor"],
            power_watts=BMC_WATTS, progress_percent=round(100 * w / (WEEKS + 1)),
            elapsed_seconds=int(w * _WEEK_H * 3600), cycle_cost=4 if phase != _phase(snaps[w - 1]) and w else 1,
            host_powered=True, log_entry=log, week=w, memory=snap,
        ))
    states.append(BringUpState(
        step=len(states), phase="verdict", label="Week 12: one action per DIMM",
        description=text["verdict"], active_regions=["soc", "monitor", "nic"],
        power_watts=BMC_WATTS, progress_percent=100, elapsed_seconds=int(WEEKS * _WEEK_H * 3600) + 3600,
        cycle_cost=4, host_powered=True,
        log_entry="Twin's model, not Dell's policy: replace A3, repair the row on B2, keep A1",
        week=WEEKS, memory=final,
    ))
    return states
