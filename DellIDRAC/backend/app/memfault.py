"""Which DIMM to replace: DRAM fault modes read from correctable-error
addresses, and the odds of an uncorrectable error (DCI-058).

Pure functions only: no I/O, no clock, no ``random``. ``DellIDRAC/spec_memfault.md``
derives every equation and lists where each number comes from.

What is modelled, in one paragraph. A fault is a rectangle in the (bank, row,
column) space of one DRAM device: a single cell, a row, a column, a bank, or
every bank of the device. Faults land uniformly at random. Under ECC that
corrects any one device of a codeword (``device``), an existing fault turns
into an uncorrectable error (UE) when a new fault lands in another device of
the same rank and the two footprints share an address; new faults arrive as
a Poisson process. Faults may also widen inside their device (bit to row or
column, then bank, then the whole device), a continuous-time Markov chain
whose absorbing state is the UE; its transition matrix is exponentiated by
uniformisation. The correctable errors (CEs) iDRAC logs are read back into a
posterior over the five modes from the number of distinct banks, rows and
columns they touch, and the posterior and the chain give each DIMM a
probability of a UE by a horizon, which drives one action: keep, repair the
row (post-package repair), or replace.

Which numbers are read from a document and which are estimates is in
``PARAMS`` and ``spec_memfault.md``. The recommendation is this twin's model,
not Dell's policy, and its threshold is a choice.
"""

from __future__ import annotations

import math
from typing import NamedTuple

MODES: tuple[str, ...] = ("bit", "row", "column", "bank", "multibank")
UE = "ue"
HOURS_PER_YEAR = 8760.0
FIT = 1e-9  # failures per device-hour


class Geometry(NamedTuple):
    banks: int
    rows: int
    cols: int
    bits_per_col: int
    # Devices read together into one ECC codeword (one rank, or one DDR5
    # sub-channel of an RDIMM).
    devices: int

    @property
    def bits(self) -> int:
        return self.banks * self.rows * self.cols * self.bits_per_col


class Number(NamedTuple):
    value: float
    unit: str
    source: str
    estimated: bool


class Params(NamedTuple):
    geometry: Geometry
    lam_fit: float                       # new faults per device, FIT
    mix: tuple[tuple[str, float], ...]   # mode -> share of new faults
    e1: float                            # per hour: bit -> row, bit -> column (each)
    e2: float                            # per hour: row -> bank, column -> bank
    e3: float                            # per hour: bank -> multibank
    scheme: str = "device"               # "device" or "bit"

    def mix_of(self, mode: str) -> float:
        return dict(self.mix)[mode]


# --- the geometry -------------------------------------------------------------

#: A 16 Gb x4 DDR5 device: 8 bank groups of 4 banks, rows R0-R15, columns
#: C0-C10, 4 bits per column address. Micron's 16Gb DDR5 SDRAM addendum
#: (MT60B4G4, die revision D), Table 1 "16Gb Addressing".
DDR5_16GB_X4 = Geometry(banks=32, rows=65_536, cols=2_048, bits_per_col=4, devices=10)


def extents(mode: str, geo: Geometry) -> tuple[int, int, int]:
    """(banks, rows, columns) a fault of ``mode`` covers in one device."""
    b, r, c = geo.banks, geo.rows, geo.cols
    return {
        "bit": (1, 1, 1),
        "row": (1, 1, c),
        "column": (1, r, 1),
        "bank": (1, r, c),
        "multibank": (b, r, c),
    }[mode]


def overlap(f: str, g: str, geo: Geometry) -> float:
    """Probability that faults ``f`` and ``g``, each placed uniformly in its
    own device, share at least one (bank, row, column) address.

    Per dimension of size ``N``: 1 if either fault spans it, otherwise
    ``(a_f + a_g - 1) / N`` for extents ``a``; the dimensions are independent,
    so the product."""
    p = 1.0
    sizes = (geo.banks, geo.rows, geo.cols)
    for a, b, n in zip(extents(f, geo), extents(g, geo), sizes):
        if a == n or b == n:
            continue
        p *= (a + b - 1) / n
    return p


def spread(f: str, params: Params) -> float:
    """``S(f)``: the chance that the next new fault, of a mode drawn from the
    mix, overlaps an existing fault ``f``."""
    geo = params.geometry
    return sum(w * overlap(f, g, geo) for g, w in params.mix)


def hazard(mode: str, params: Params) -> float:
    """Per-hour rate at which an existing fault of ``mode`` becomes a UE
    without widening first.

    ``device`` ECC: a new fault in one of the other ``D - 1`` devices of the
    codeword must overlap it. ``bit`` ECC: a second fault anywhere in the
    codeword's ``D`` devices that overlaps a bit fault is two bits in one word;
    a fault wider than one cell is already uncorrectable when read, so its
    hazard is infinite and the chain treats it as the UE state itself."""
    lam = params.lam_fit * FIT
    d = params.geometry.devices
    if params.scheme == "device":
        return (d - 1) * lam * spread(mode, params)
    if params.scheme == "bit":
        if mode != "bit":
            return math.inf
        return d * lam * spread(mode, params)
    raise ValueError(f"unknown ECC scheme {params.scheme!r}")


# --- the chain ----------------------------------------------------------------

STATES: tuple[str, ...] = (*MODES, UE)


def generator(params: Params) -> list[list[float]]:
    """The 6 x 6 rate matrix ``Q`` over (bit, row, column, bank, multibank, UE).

    Under ``bit`` ECC a widening out of ``bit`` goes straight to UE, and the
    wider modes are absorbing at UE (they are UEs already)."""
    idx = {s: i for i, s in enumerate(STATES)}
    q = [[0.0] * len(STATES) for _ in STATES]

    def add(a: str, b: str, rate: float) -> None:
        if rate:
            q[idx[a]][idx[b]] += rate

    wider = params.scheme == "bit"
    add("bit", UE if wider else "row", params.e1)
    add("bit", UE if wider else "column", params.e1)
    if not wider:
        add("row", "bank", params.e2)
        add("column", "bank", params.e2)
        add("bank", "multibank", params.e3)
    for m in MODES:
        h = hazard(m, params)
        if math.isinf(h):
            continue  # handled by p_ue: already a UE
        add(m, UE, h)
    for i in range(len(STATES)):
        q[i][i] = -sum(q[i][j] for j in range(len(STATES)) if j != i)
    return q


def _matmul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    n = len(a)
    return [[sum(a[i][k] * b[k][j] for k in range(n)) for j in range(n)] for i in range(n)]


def _eye(n: int) -> list[list[float]]:
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def expm_uniform(q: list[list[float]], t: float, tol: float = 1e-15) -> list[list[float]]:
    """``exp(Q t)`` by uniformisation: ``sum_k Poisson(k; L t) P^k`` with
    ``P = I + Q / L``. Every term is non-negative, so the result is a proper
    transition matrix. Long horizons are split so that ``L t`` per piece stays
    small enough for ``exp(-L t)`` not to underflow."""
    n = len(q)
    rate = max(-q[i][i] for i in range(n))
    if rate == 0.0 or t == 0.0:
        return _eye(n)
    pieces = max(1, math.ceil(rate * t / 20.0))
    dt = t / pieces
    lt = rate * dt
    p = [[(1.0 if i == j else 0.0) + q[i][j] / rate for j in range(n)] for i in range(n)]
    term = _eye(n)
    weight = math.exp(-lt)
    total = weight
    step = [[weight * term[i][j] for j in range(n)] for i in range(n)]
    k = 0
    while 1.0 - total > tol and k < 1000:
        k += 1
        term = _matmul(term, p)
        weight *= lt / k
        total += weight
        for i in range(n):
            for j in range(n):
                step[i][j] += weight * term[i][j]
    out = step
    for _ in range(pieces - 1):
        out = _matmul(out, step)
    return out


def expm_taylor(q: list[list[float]], t: float, terms: int = 30) -> list[list[float]]:
    """``exp(Q t)`` by scaling and squaring a truncated Taylor series. The
    second solver, kept only so the tests can check the first against it."""
    n = len(q)
    norm = max(sum(abs(q[i][j]) * t for j in range(n)) for i in range(n))
    s = max(0, math.ceil(math.log2(norm)) + 1) if norm > 0.5 else 0
    a = [[q[i][j] * t / (2 ** s) for j in range(n)] for i in range(n)]
    out = _eye(n)
    term = _eye(n)
    for k in range(1, terms + 1):
        term = [[x / k for x in row] for row in _matmul(term, a)]
        out = [[out[i][j] + term[i][j] for j in range(n)] for i in range(n)]
    for _ in range(s):
        out = _matmul(out, out)
    return out


def p_ue(mode: str, horizon_h: float, params: Params) -> float:
    """Probability that an existing fault of ``mode`` has become a UE by
    ``horizon_h`` hours: ``[exp(Q H)]_{mode, UE}``."""
    if math.isinf(hazard(mode, params)):
        return 1.0
    p = expm_uniform(generator(params), horizon_h)
    return min(1.0, max(0.0, p[STATES.index(mode)][STATES.index(UE)]))


def p_ue_all(horizon_h: float, params: Params) -> dict[str, float]:
    """``p_ue`` for every mode from one matrix exponential."""
    p = expm_uniform(generator(params), horizon_h)
    out = {}
    for m in MODES:
        if math.isinf(hazard(m, params)):
            out[m] = 1.0
        else:
            out[m] = min(1.0, max(0.0, p[STATES.index(m)][STATES.index(UE)]))
    return out


# --- reading the mode from the log ---------------------------------------------


def log_falling(n: int, j: int) -> float:
    """``log(n (n-1) ... (n-j+1))``."""
    return sum(math.log(n - i) for i in range(j))


def log_likelihood(mode: str, k: int, distinct: tuple[int, int, int], geo: Geometry) -> float:
    """Log probability that ``k`` CEs, each a uniform cell of a ``mode``
    footprint, show the observed pattern of distinct banks, rows and columns.
    ``-inf`` where the mode cannot produce it (a fault confined to one row
    cannot show two rows)."""
    total = 0.0
    sizes = (geo.banks, geo.rows, geo.cols)
    for extent, n, j in zip(extents(mode, geo), sizes, distinct):
        if extent == n:
            total += log_falling(n, j) - k * math.log(n)
        elif j > 1:
            return -math.inf
    return total


def posterior(k: int, distinct: tuple[int, int, int], params: Params) -> dict[str, float]:
    """Posterior over the five modes, prior = the arrival mix. Summed in log
    space so that forty events at one cell do not underflow."""
    logs = {}
    for m in MODES:
        ll = log_likelihood(m, k, distinct, params.geometry)
        w = params.mix_of(m)
        logs[m] = ll + math.log(w) if (w > 0 and ll != -math.inf) else -math.inf
    top = max(logs.values())
    if top == -math.inf:
        raise ValueError(f"no mode explains {k} events with distinct {distinct}")
    un = {m: (math.exp(v - top) if v != -math.inf else 0.0) for m, v in logs.items()}
    z = sum(un.values())
    return {m: un[m] / z for m in MODES}


class CeEvent(NamedTuple):
    """One correctable error as iDRAC's log gives it: the DIMM, the rank, the
    device the syndrome names (``device`` ECC) and the decoded address."""

    t_h: float
    dimm: str
    rank: int
    device: int
    bank: int
    row: int
    col: int


class DeviceReading(NamedTuple):
    dimm: str
    rank: int
    device: int
    events: int
    distinct: tuple[int, int, int]
    posterior: dict[str, float]


def classify(events: list[CeEvent], params: Params) -> list[DeviceReading]:
    """Group the events by (DIMM, rank, device), count distinct banks, rows
    and columns, and give each device its posterior. Sorted by DIMM, rank,
    device so the answer does not depend on log order."""
    groups: dict[tuple[str, int, int], list[CeEvent]] = {}
    for e in events:
        groups.setdefault((e.dimm, e.rank, e.device), []).append(e)
    out = []
    for key in sorted(groups):
        evs = groups[key]
        distinct = (
            len({e.bank for e in evs}),
            len({e.row for e in evs}),
            len({e.col for e in evs}),
        )
        out.append(DeviceReading(*key, len(evs), distinct, posterior(len(evs), distinct, params)))
    return out


# --- the recommendation ---------------------------------------------------------

ACTIONS = ("keep", "repair-row", "replace")


class DimmVerdict(NamedTuple):
    dimm: str
    events: int
    devices: list[DeviceReading]
    p_ue: float          # by the horizon, before any repair
    p_ue_after: float    # after the repair the action names (= p_ue if none)
    action: str
    reason: str          # a short machine key: why
    years_to_theta: float | None  # keep only: when it would cross theta


def device_risk(post: dict[str, float], risks: dict[str, float]) -> float:
    return sum(post[m] * risks[m] for m in MODES)


def _combine(ps: list[float]) -> float:
    q = 1.0
    for p in ps:
        q *= 1.0 - p
    return 1.0 - q


def dominant(post: dict[str, float]) -> str:
    return max(MODES, key=lambda m: (post[m], -MODES.index(m)))


def risk_curve(params: Params, step_years: float = 0.25, max_years: float = 50.0) -> list[dict[str, float]]:
    """P(UE) of every mode at ``0, step, 2 step, ...`` up to ``max_years``,
    by repeated multiplication with one ``exp(Q step)``: exact at the grid
    points (the chain is time-homogeneous), and cheap enough to search."""
    n = round(max_years / step_years)
    one = expm_uniform(generator(params), step_years * HOURS_PER_YEAR)
    cur = _eye(len(STATES))
    out = []
    ue = STATES.index(UE)
    for _ in range(n + 1):
        out.append({
            m: 1.0 if math.isinf(hazard(m, params)) else min(1.0, max(0.0, cur[STATES.index(m)][ue]))
            for m in MODES
        })
        cur = _matmul(cur, one)
    return out


def years_to_cross(
    devices: list[DeviceReading], theta: float, curve: list[dict[str, float]], step_years: float = 0.25
) -> float | None:
    """Horizon, in years, at which the DIMM's P(UE) reaches ``theta``: the
    first grid point at or over it, interpolated linearly back to the one
    before. ``None`` if it stays under ``theta`` over the whole curve."""
    prev = 0.0
    for i, risks in enumerate(curve):
        p = _combine([device_risk(d.posterior, risks) for d in devices])
        if p >= theta:
            if i == 0:
                return 0.0
            return round((i - 1 + (theta - prev) / (p - prev)) * step_years, 2)
        prev = p
    return None


def recommend(
    events: list[CeEvent],
    horizon_h: float,
    theta: float,
    params: Params,
    ppr: bool = True,
    risks: dict[str, float] | None = None,
    curve: list[dict[str, float]] | None = None,
) -> list[DimmVerdict]:
    """One verdict per DIMM that logged an event.

    - **replace** if any device's posterior puts more than half on
      ``multibank`` (a whole device is gone: its rank has spent its
      correction), or if the DIMM's P(UE by H), after any row repair, exceeds
      ``theta``;
    - **repair-row** if a device's most likely mode is ``row`` and the
      platform supports post-package repair: the spare row removes that
      footprint, and the device's risk drops to that of a device with no
      fault, which this model counts as zero (it needs two new faults);
    - **keep** otherwise, with the horizon at which it would cross ``theta``
      (read from ``curve``, a ``risk_curve`` of the same parameters, when
      one is given).
    """
    if risks is None:
        risks = p_ue_all(horizon_h, params)
    readings = classify(events, params)
    by_dimm: dict[str, list[DeviceReading]] = {}
    for r in readings:
        by_dimm.setdefault(r.dimm, []).append(r)
    out = []
    for dimm in sorted(by_dimm):
        devs = by_dimm[dimm]
        p = _combine([device_risk(d.posterior, risks) for d in devs])
        n = sum(d.events for d in devs)
        if any(d.posterior["multibank"] > 0.5 for d in devs):
            out.append(DimmVerdict(dimm, n, devs, p, p, "replace", "whole-device", None))
            continue
        repaired = [d for d in devs if ppr and dominant(d.posterior) == "row"]
        kept = [d for d in devs if d not in repaired]
        after = _combine([device_risk(d.posterior, risks) for d in kept])
        if after > theta:
            reason = "over-theta-after-repair" if repaired else "over-theta"
            out.append(DimmVerdict(dimm, n, devs, p, after, "replace", reason, None))
        elif repaired:
            out.append(DimmVerdict(dimm, n, devs, p, after, "repair-row", "row-fault", None))
        else:
            ytc = years_to_cross(devs, theta, curve) if curve is not None else None
            out.append(DimmVerdict(dimm, n, devs, p, after, "keep", "under-theta", ytc))
    return out


# --- parameters -----------------------------------------------------------------

#: The spec's illustrative fixture (DCI-058 sections 3 to 5). Kept so the
#: tests can reproduce the spec's three tables; the scenario does not use it.
SPEC_MIX = (("bit", 0.50), ("row", 0.15), ("column", 0.15), ("bank", 0.15), ("multibank", 0.05))
SPEC_GROWTH = {
    "none": (0.0, 0.0, 0.0),
    "slow": (2e-6, 5e-6, 1e-5),
    "fast": (2e-5, 5e-5, 1e-4),
}


def spec_params(growth: str = "none", scheme: str = "device") -> Params:
    e1, e2, e3 = SPEC_GROWTH[growth]
    return Params(DDR5_16GB_X4, 30.0, SPEC_MIX, e1, e2, e3, scheme)


_HOPPER = (
    "Sridharan et al., Memory Errors in Modern Systems, ASPLOS 2015, "
    "Table 2 (DRAM fault modes in Hopper, total faults)"
)

#: Hopper's total-fault shares, Table 2: single-bit 78.9 % (single-word 0.0 %),
#: single-column 5.9 %, single-row 9.2 %, single-bank 4.3 %, multiple-bank
#: 0.6 %, multiple-rank 1.0 %. Multiple-rank faults are folded into
#: ``multibank`` (their footprint is the whole device position), and the
#: shares are renormalised over the 99.9 % the table prints.
_HOPPER_RAW = {"bit": 78.9, "row": 9.2, "column": 5.9, "bank": 4.3, "multibank": 0.6 + 1.0}
HOPPER_MIX = tuple((m, _HOPPER_RAW[m] / sum(_HOPPER_RAW.values())) for m in MODES)

NUMBERS: dict[str, Number] = {
    "geometry": Number(
        16, "Gib per device: 32 banks x 65,536 rows x 2,048 columns x 4 bits",
        "Micron 16Gb DDR5 SDRAM addendum, MT60B4G4 die revision D, Table 1 (16Gb Addressing): "
        "8 bank groups / 4 banks / 32 banks, R0-R15, C0-C10 for x4, 1KB page", False,
    ),
    "devices": Number(
        10, "x4 devices per codeword",
        "estimate: a DDR5 RDIMM sub-channel of 32 data bits and 8 check bits read from x4 "
        "devices; not read from a Dell document", True,
    ),
    "lam_fit": Number(
        25, "FIT per DRAM device (all fault modes, transient and permanent)",
        "Sridharan et al., ASPLOS 2015, section 7.2: Hopper has a fault rate of 25 FIT/device "
        "(DDR3, 2012-era). Not a DDR5 figure", False,
    ),
    "mix": Number(
        1, "shares of new faults by mode", f"{_HOPPER}; multiple-rank folded into multibank", False,
    ),
    "growth": Number(
        0, "per hour (e1, e2, e3)",
        "estimate: no study read gives escalation rates; the twin shows none, slow "
        "(2e-6, 5e-6, 1e-5) and fast (ten times slow), the spec's illustrative settings", True,
    ),
    "scheme": Number(
        1, "device-correcting ECC",
        "estimate: assumed for x4 RDIMMs; which correction a given PowerEdge, processor and DIMM "
        "width provide was not read from a Dell document (Dell's memory RAS paper refused the "
        "fetch). The 'device' class is the chipkill-correct code Sridharan et al. describe "
        "(ASPLOS 2015, section 2)", True,
    ),
    "theta": Number(
        0.001, "P(UE) by the horizon", "a choice, not a source: the twin's replace threshold", True,
    ),
    "horizon": Number(3, "years", "a choice: the default horizon slider position", True),
    "ppr": Number(
        1, "post-package repair available",
        "Dell KB 000053203 (DDR4, Intel Xeon Scalable): certain correctable errors schedule "
        "PPR for a DIMM slot; it runs at the next reboot and maps a spare row in. Not confirmed "
        "for DDR5 PowerEdge", True,
    ),
}

#: Escalation settings, per hour (e1, e2, e3): estimates, the spec's two.
GROWTH = SPEC_GROWTH


def params(growth: str = "none", scheme: str = "device") -> Params:
    """The scenario's parameters: Micron's geometry, Hopper's rate and mix,
    estimated escalation."""
    e1, e2, e3 = GROWTH[growth]
    return Params(DDR5_16GB_X4, NUMBERS["lam_fit"].value, HOPPER_MIX, e1, e2, e3, scheme)


THETA = NUMBERS["theta"].value
HORIZON_YEARS = int(NUMBERS["horizon"].value)
