"""Pure electro-thermal and aging model of the six 12 V paths (DCI-168).

Beside the trace, not inside it: ``engine.pin_currents`` and the trace are
untouched, and this module's tables are served on their own
(``GET /api/connector``). Same purity rule as ``engine.py``: no IO, no
clock, no randomness. The derivations are in ``spec_contact.md``, and
``tools/rtx5090_contact_tables.py`` recomputes the tables without importing
this file.

The network. Six 12 V paths from the supply to the card's input plane, each

    R_i = r_card,i(T_c,i) + r_wire(T_w,i) + r_supply,i(T_w,i)

sharing a fixed total current in proportion to conductance. The six ground
returns are taken as a mirror image of the 12 V side and are not solved
separately.

Temperatures (lumped):

    T_w,i = T_a + theta_w * q_i                    q_i = I_i^2 r'(T_w,i)
    T_c,i = T_a + theta_s * P_i + theta_m * sum_{j != i} P_j + kappa (T_w,i - T_a)

Aging (card-end contacts only):

    dr_i/dt = A exp(-Ea/kB (1/T_c,i - 1/T_ref))

``A`` is not calibrated, so "years" here are model years at an assumed
rate. They show a shape and a sensitivity and are not a forecast.
"""

from __future__ import annotations

import math
from functools import lru_cache
from itertools import product
from typing import NamedTuple

from .engine import CARD_TGP_W, PIN_RATING_A, POWER_PINS, RAIL_VOLTS, split
from .leveling import L
from .models import (
    AgingCase,
    BlowupRow,
    ConnectorReport,
    ConnectorState,
    CrowdingRow,
    PinPath,
    SweepResult,
    UnevenRow,
)

# Copper, per kelvin, and 16 AWG copper in milliohms per metre at 20 C
# (PowerStream's wire table: 13.17248 ohm per km). Intel's ATX 3.1 guide
# requires 16 AWG on all twelve power and ground pins.
ALPHA = 0.00393
WIRE_MOHM_PER_M_20C = 13.17
# Intel's ATX 3.1 guide, plug recommendations: low level contact resistance
# under 6 mOhm new and after 30 insertions, temperature rise at most 30 K.
LLCR_LIMIT_MOHM = 6.0
RISE_LIMIT_K = 30.0
RATED_CURRENT_A = PIN_RATING_A
TEST_AMBIENT_C = 25.0  # the rise check's assumed bench ambient
BOLTZMANN_EV = 8.617333e-5
T_REF_K = 333.15  # 60 C
# The aging rate at T_ref: a contact gains 6 mOhm in five years. Chosen, not
# measured.
AGING_MOHM_PER_YEAR = 6.0 / 5.0
MATING_STEP_MOHM = 0.1  # per insertion, estimate
# Where the model stops: the housing is long gone by here. Estimate.
CEILING_C = 250.0


class Constants(NamedTuple):
    """Every estimate the model rests on. ``SWEEP`` gives their ranges."""

    theta_w: float = 12.0   # K m/W, wire to air
    theta_s: float = 20.0   # K/W, terminal in its cavity
    theta_m: float = 4.0    # K/W, from each of the other five contacts
    kappa: float = 0.7      # share of the wire's rise reaching the terminal
    length_m: float = 0.6   # one conductor
    contact_mohm: float = 6.0   # a good card-end contact
    supply_mohm: float = 6.0    # a good supply-end contact
    ea_ev: float = 0.7      # activation energy of the creep


NOMINAL = Constants()
AMBIENT_C = 35.0
HOT_AMBIENT_C = 60.0

#: parameter -> (low, high). ``contact_mohm`` moves both ends together.
SWEEP: dict[str, tuple[float, float]] = {
    "theta_w": (6.0, 16.0),
    "theta_s": (10.0, 30.0),
    "theta_m": (2.0, 6.0),
    "kappa": (0.4, 0.9),
    "length_m": (0.45, 0.75),
    "contact_mohm": (2.0, 6.0),
}
EA_RANGE = (0.5, 0.9)


def load_amps() -> float:
    """The twin's connector current at full load: 563 W at 12 V."""
    return split(CARD_TGP_W)[1] / RAIL_VOLTS


def wire_mohm(temp_c: float, length_m: float) -> float:
    return WIRE_MOHM_PER_M_20C * length_m * (1 + ALPHA * (temp_c - 20))


def _contact(mohm_25c: float, temp_c: float) -> float:
    return mohm_25c * (1 + ALPHA * (temp_c - 25))


class Solution(NamedTuple):
    card_mohm: tuple[float, ...]    # at temperature
    supply_mohm: tuple[float, ...]
    wire_mohm: tuple[float, ...]
    amps: tuple[float, ...]
    contact_w: tuple[float, ...]
    wire_w_per_m: tuple[float, ...]
    terminal_c: tuple[float, ...]
    wire_c: tuple[float, ...]
    iterations: int
    runaway: bool


def solve(
    contacts: tuple[float, ...],
    amps: float,
    ambient_c: float,
    k: Constants = NOMINAL,
    supply: tuple[float, ...] | None = None,
    *,
    tol: float = 1e-7,
    max_iter: int = 4000,
    damping: float = 0.7,
    bound_c: float = 1000.0,
) -> Solution:
    """Damped fixed-point iteration on the twelve temperatures.

    ``contacts`` and ``supply`` are resistances at 25 C. ``runaway`` means an
    iterate passed ``bound_c`` or did not settle: no steady state at any
    temperature a connector could be at."""
    n = len(contacts)
    supply = supply or (k.supply_mohm,) * n
    tc = [ambient_c] * n
    tw = [ambient_c] * n
    for it in range(1, max_iter + 1):
        rc = [_contact(contacts[i], tc[i]) for i in range(n)]
        rp = [_contact(supply[i], tw[i]) for i in range(n)]
        rw = [wire_mohm(tw[i], k.length_m) for i in range(n)]
        g = [1.0 / (rc[i] + rw[i] + rp[i]) for i in range(n)]
        total = sum(g)
        cur = [amps * gi / total for gi in g]
        p = [cur[i] ** 2 * rc[i] / 1000 for i in range(n)]
        q = [cur[i] ** 2 * WIRE_MOHM_PER_M_20C / 1000 * (1 + ALPHA * (tw[i] - 20))
             for i in range(n)]
        heat = sum(p)
        new_tw = [ambient_c + k.theta_w * q[i] for i in range(n)]
        new_tc = [
            ambient_c + k.theta_s * p[i] + k.theta_m * (heat - p[i])
            + k.kappa * k.theta_w * q[i]
            for i in range(n)
        ]
        step = max(max(abs(new_tw[i] - tw[i]), abs(new_tc[i] - tc[i])) for i in range(n))
        done = step < tol
        blown = max(max(new_tw), max(new_tc)) > bound_c
        if done or blown or it == max_iter:
            return Solution(
                tuple(rc), tuple(rp), tuple(rw), tuple(cur), tuple(p), tuple(q),
                tuple(new_tc), tuple(new_tw), it, not done,
            )
        tw = [tw[i] + damping * (new_tw[i] - tw[i]) for i in range(n)]
        tc = [tc[i] + damping * (new_tc[i] - tc[i]) for i in range(n)]
    raise AssertionError("unreachable")


# --- Theorem 1: the contraction certificate ----------------------------------

def loop_gains(s: Solution, k: Constants = NOMINAL) -> tuple[float, float]:
    """(proven bound, the gain without current redistribution) at a state.

    The bound is the largest row sum of the map's Jacobian in the sup norm:
    each path's heat carries the factor 1 + 4 (1 - s_j), s_j its share of the
    conductance, because heating any path moves current between all of them.
    Below 1 on a box the map is a contraction there."""
    n = len(s.amps)
    total = sum(s.amps)
    lam = [1 + 4 * (1 - a / total) for a in s.amps]
    proven = plain = 0.0
    for j in range(n):
        wire = k.theta_w * s.wire_w_per_m[j]
        others = [m for m in range(n) if m != j]
        row_c = (k.theta_s * s.contact_w[j] * lam[j]
                 + k.theta_m * sum(s.contact_w[m] * lam[m] for m in others)
                 + k.kappa * wire * lam[j])
        proven = max(proven, ALPHA * wire * lam[j], ALPHA * row_c)
        plain = max(plain, ALPHA * (
            wire + k.theta_s * s.contact_w[j]
            + k.theta_m * sum(s.contact_w[m] for m in others)))
    return proven, plain


# --- Lemmas 1 and 2 ----------------------------------------------------------

def peak_self_heating(amps: float, others_mohm: tuple[float, ...], rest_mohm: float
                      ) -> tuple[float, float]:
    """Lemma 1: (r*, P_max in watts) for one contact, total current fixed."""
    g = sum(1.0 / r for r in others_mohm)          # 1/mOhm
    r_star = 1.0 / g + rest_mohm
    p_max = amps ** 2 / (4 * g * 1000 * (1 + g * rest_mohm))
    return r_star, p_max


def run_amps(theta_w: float) -> float:
    """Current above which a lone 16 AWG wire has no steady temperature."""
    return (ALPHA * theta_w * WIRE_MOHM_PER_M_20C / 1000) ** -0.5


def wire_rise(amps: float, theta_w: float, ambient_c: float = AMBIENT_C) -> float | None:
    """Lemma 2: a lone wire's rise over ambient with self-heating, the wire's
    resistance taken at the ambient it starts from. ``None``: no steady state."""
    q20 = amps ** 2 * WIRE_MOHM_PER_M_20C / 1000
    gain = ALPHA * theta_w * q20
    if gain >= 1:
        return None
    return theta_w * q20 * (1 + ALPHA * (ambient_c - 20)) / (1 - gain)


# --- Theorem 2: the spread mode ----------------------------------------------

def _even_state(k: Constants, amps: float, ambient_c: float, contact: float
                ) -> tuple[float, float]:
    """(terminal, wire) temperature with all six contacts equal, closed form."""
    i0 = amps / POWER_PINS
    wq = i0 ** 2 * WIRE_MOHM_PER_M_20C / 1000
    tw = (ambient_c + k.theta_w * wq * (1 - 20 * ALPHA)) / (1 - k.theta_w * wq * ALPHA)
    big = k.theta_s + 5 * k.theta_m
    cp = i0 ** 2 * contact / 1000
    tc = ((ambient_c + k.kappa * (tw - ambient_c) + big * cp * (1 - 25 * ALPHA))
          / (1 - big * cp * ALPHA))
    return tc, tw


def spread_slope(k: Constants = NOMINAL, amps: float | None = None,
                 ambient_c: float = AMBIENT_C) -> float:
    """Theorem 2: how much hotter (K per mOhm) the worse pin's terminal gets
    than the others' when contacts spread apart at the even state. Negative
    means the spread shrinks as the contacts age."""
    amps = load_amps() if amps is None else amps
    i0 = amps / POWER_PINS
    tc, tw = _even_state(k, amps, ambient_c, k.contact_mohm)
    kc = 1 + ALPHA * (tc - 25)
    rc = k.contact_mohm * kc / 1000                                # ohm
    rw0 = WIRE_MOHM_PER_M_20C * k.length_m / 1000
    rp0 = k.supply_mohm / 1000
    r = rc + wire_mohm(tw, k.length_m) / 1000 + rp0 * (1 + ALPHA * (tw - 25))
    rprime = WIRE_MOHM_PER_M_20C / 1000 * (1 + ALPHA * (tw - 20))
    a_c = k.contact_mohm / 1000 * ALPHA                            # d r_c / d T_c
    a_w = (rw0 + rp0) * ALPHA                                      # d rest / d T_w
    sm = (k.theta_s - k.theta_m) * i0 ** 2
    tq = k.theta_w * i0 ** 2
    # dTw = tq [ (r'20 alpha) dTw - 2 r'/R dR ],  dR = kc + a_c dTc + a_w dTw
    m11 = 1 - tq * (WIRE_MOHM_PER_M_20C / 1000 * ALPHA - 2 * rprime / r * a_w)
    m12 = tq * 2 * rprime / r * a_c
    b1 = -tq * 2 * rprime / r * kc
    # dTc = sm [ (kc + a_c dTc) (1 - 2 rc/R) - 2 rc/R a_w dTw ] + kappa dTw
    m21 = sm * 2 * rc / r * a_w - k.kappa
    m22 = 1 - sm * a_c * (1 - 2 * rc / r)
    b2 = sm * kc * (1 - 2 * rc / r)
    det = m11 * m22 - m12 * m21
    d_tc = (m11 * b2 - m21 * b1) / det                             # K per ohm
    return d_tc / 1000


def pin_slopes(k: Constants = NOMINAL, ambient_c: float = AMBIENT_C
               ) -> tuple[float, float]:
    """(dT of the worse pin, dT of each other pin) in K per mOhm added to one
    contact, by central difference of the full solve."""
    h = 0.01
    r = k.contact_mohm
    hi = solve((r + h,) + (r,) * 5, load_amps(), ambient_c, k, tol=1e-11)
    lo = solve((r - h,) + (r,) * 5, load_amps(), ambient_c, k, tol=1e-11)
    return ((hi.terminal_c[0] - lo.terminal_c[0]) / (2 * h),
            (hi.terminal_c[1] - lo.terminal_c[1]) / (2 * h))


# --- aging and Theorem 3 ------------------------------------------------------

def aging_rate(terminal_c: float, ea_ev: float) -> float:
    """mOhm per model year."""
    return AGING_MOHM_PER_YEAR * math.exp(
        -ea_ev / BOLTZMANN_EV * (1 / (terminal_c + 273.15) - 1 / T_REF_K))


def critical_contact_mohm(k: Constants = NOMINAL, amps: float | None = None) -> float:
    """The uniform contact resistance at which the terminals' own temperature
    coefficient leaves no steady state: 1 / (Theta I0^2 alpha)."""
    amps = load_amps() if amps is None else amps
    i0 = amps / POWER_PINS
    return 1000 / ((k.theta_s + 5 * k.theta_m) * i0 ** 2 * ALPHA)


def time_to_contact(target_mohm: float, ea_ev: float, k: Constants = NOMINAL,
                    ambient_c: float = AMBIENT_C, steps: int = 4000) -> float:
    """Model years for six equal contacts to creep from their start to
    ``target_mohm``, exact Arrhenius (midpoint rule on dr / rate)."""
    start = k.contact_mohm
    if target_mohm <= start:
        return 0.0
    dr = (target_mohm - start) / steps
    years = 0.0
    for n in range(steps):
        tc, _ = _even_state(k, load_amps(), ambient_c, start + (n + 0.5) * dr)
        years += dr / aging_rate(tc, ea_ev)
    return years


def linearised_blowup_years(ea_ev: float, k: Constants = NOMINAL,
                            ambient_c: float = AMBIENT_C) -> float:
    """Theorem 3's closed form with Arrhenius linearised about 60 C:
    t* = 1 / (gamma beta rate(T0))."""
    i0 = load_amps() / POWER_PINS
    gamma = ea_ev / (BOLTZMANN_EV * T_REF_K ** 2)
    beta = (k.theta_s + 5 * k.theta_m) * i0 ** 2 / 1000          # K per mOhm
    t0, _ = _even_state(k, load_amps(), ambient_c, k.contact_mohm)
    rate0 = AGING_MOHM_PER_YEAR * math.exp(gamma * (t0 + 273.15 - T_REF_K))
    return 1 / (gamma * beta * rate0)


def contact_at_terminal(temp_c: float, k: Constants = NOMINAL,
                        ambient_c: float = AMBIENT_C) -> float:
    """The uniform contact resistance that puts the terminals at ``temp_c``
    (bisection; the even-state temperature rises with resistance)."""
    lo, hi = 0.0, critical_contact_mohm(k) * (1 - 1e-9)
    for _ in range(60):
        mid = (lo + hi) / 2
        if _even_state(k, load_amps(), ambient_c, mid)[0] < temp_c:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


class Case(NamedTuple):
    id: str
    contacts: tuple[float, ...]
    ambient_c: float


CASES: tuple[Case, ...] = (
    Case("even", (6.0,) * 6, AMBIENT_C),
    # One contact at the new-connector limit plus 100 insertions' worth of wear.
    Case("one-worn", (6.0 + 100 * MATING_STEP_MOHM,) + (6.0,) * 5, AMBIENT_C),
    # Two good contacts and four that barely touch: what it takes, at this
    # load, to put 22 A on a pin as der8auer measured.
    Case("reseated-badly", (1.0, 1.0, 600.0, 600.0, 600.0, 600.0), AMBIENT_C),
    Case("uniform-hot", (6.0,) * 6, HOT_AMBIENT_C),
)
HORIZON_YEARS = 12
SAMPLES = 13


def _state(years: float, s: Solution) -> ConnectorState:
    return ConnectorState(
        years=round(years, 4),
        paths=[
            PinPath(
                pin=i + 1,
                card_contact_mohm=round(s.card_mohm[i], 2),
                supply_contact_mohm=round(s.supply_mohm[i], 2),
                wire_mohm=round(s.wire_mohm[i], 2),
                amps=round(s.amps[i], 2),
                contact_watts=round(s.contact_w[i], 3),
                wire_watts_per_m=round(s.wire_w_per_m[i], 3),
                terminal_c=round(s.terminal_c[i], 1),
                wire_c=round(s.wire_c[i], 1),
            )
            for i in range(len(s.amps))
        ],
        max_pin_amps=round(max(s.amps), 2),
        pins_over_rating=sum(1 for a in s.amps if a > PIN_RATING_A),
        runaway=s.runaway,
    )


def _march(case: Case, k: Constants, times: tuple[float, ...]):
    """Explicit Euler on the contacts, visiting ``times`` in order. A step is
    at most 0.05 model years and moves no contact by more than 0.05 mOhm.
    Yields (time, solution, contacts, stopped) at each time, and once more at
    a runaway: no steady state, or a terminal past ``CEILING_C``."""
    r = list(case.contacts)
    t = 0.0
    pending = list(times)
    while pending:
        s = solve(tuple(r), load_amps(), case.ambient_c, k)
        if s.runaway or max(s.terminal_c) >= CEILING_C:
            yield t, s, tuple(r), True
            return
        if t >= pending[0] - 1e-12:
            pending.pop(0)
            yield t, s, tuple(r), False
            continue
        rates = [aging_rate(tc, k.ea_ev) for tc in s.terminal_c]
        dt = min(0.05, 0.05 / max(rates), pending[0] - t)
        r = [r[i] + rates[i] * dt for i in range(len(r))]
        t += dt


def age(case: Case, k: Constants = NOMINAL, horizon: float = HORIZON_YEARS
        ) -> tuple[list[ConnectorState], float | None, list[tuple[float, ...]]]:
    """``SAMPLES`` evenly spaced samples from new to the horizon, or to the
    runaway if that comes first, so a case that fails in a fortnight is still
    drawn with a shape.

    Returns (samples, the model year the case stopped at or ``None``, the
    contact resistances at each sample)."""
    stopped = next(
        (t for t, _, _, gone in _march(case, k, (horizon,)) if gone), None)
    end = horizon if stopped is None else stopped
    times = tuple(end * n / (SAMPLES - 1) for n in range(SAMPLES))
    samples: list[ConnectorState] = []
    contacts: list[tuple[float, ...]] = []
    for t, s, r, gone in _march(case, k, times):
        state = _state(t, s)
        if gone:
            state = state.model_copy(update={"runaway": True})
        samples.append(state)
        contacts.append(r)
    # The last sample of a stopped case is the runaway itself.
    if stopped is not None and not samples[-1].runaway:
        samples[-1] = samples[-1].model_copy(update={"runaway": True})
    return samples, None if stopped is None else round(stopped, 4), contacts


# --- the sweep ----------------------------------------------------------------

def rise_at_rating(k: Constants) -> float:
    """Terminal rise with every contact at ``k.contact_mohm`` carrying 9.2 A:
    the condition the 30 K temperature-rise requirement is written for."""
    tc, _ = _even_state(k, RATED_CURRENT_A * POWER_PINS, TEST_AMBIENT_C, k.contact_mohm)
    return tc - TEST_AMBIENT_C


def sweep_points() -> list[Constants]:
    """Low, nominal and high of every swept constant. The nominal contact is
    the top of its range, so there are 3^5 x 2 = 486 points."""
    axes = []
    for name, (lo, hi) in SWEEP.items():
        axes.append([(name, v) for v in sorted({lo, getattr(NOMINAL, name), hi})])
    points = []
    for combo in product(*axes):
        values = dict(combo)
        values["supply_mohm"] = values["contact_mohm"]
        points.append(NOMINAL._replace(**values))
    return points


def _cold_uneven_good_amps(k: Constants) -> float:
    """The twin's 1 / 11 mOhm case with wire and supply end in series, at
    25 C resistances, supply end at ``k.supply_mohm``."""
    rest = WIRE_MOHM_PER_M_20C * k.length_m + k.supply_mohm
    g = [1 / (r + rest) for r in (1.0, 1.0, 11.0, 11.0, 11.0, 11.0)]
    return load_amps() * g[0] / sum(g)


def _holds(k: Constants) -> dict[str, bool]:
    rest = wire_mohm(20, k.length_m) + k.supply_mohm
    others = (k.contact_mohm + rest,) * 5
    r_star, p_max = peak_self_heating(load_amps(), others, rest)
    p_even = (load_amps() / 6) ** 2 * k.contact_mohm / 1000
    good = k.contact_mohm + rest
    need_bad = good * 22 / ((load_amps() - 44) / 4)
    return {
        "wire-dilutes": _cold_uneven_good_amps(k) < 22 and need_bad - rest > 100,
        "one-contact-peaks": r_star > 0 and p_max >= p_even,
        "even-is-stable": spread_slope(k) < 0,
        "plug-runs-away": critical_contact_mohm(k) > k.contact_mohm > 0,
        "last-wire-runs-away": load_amps() > run_amps(k.theta_w),
    }


def _result_statements() -> dict[str, str]:
    return {
        "wire-dilutes": L(
            standard="With the wire in the path, a 1 and 11 mOhm spread cannot put 22 A on a pin; only contacts that barely touch can.",
            novice="Each pin's route includes a length of wire that resists too. That wire is the same on every pin, so small differences between contacts matter less than they seem to. To get 22 amps through one pin, four of the others have to be hardly touching at all.",
            expert="Series wire dilutes the spread; 22 A requires near-open paths.",
        ),
        "one-contact-peaks": L(
            standard="One worsening contact's own heat peaks and then falls, because it loses current.",
            novice="As one contact gets worse it first gets hotter, but it also gets less of the current. Past a certain point it gets cooler again, so on its own it cannot heat up without limit.",
            expert="Single-contact self-heating is bounded (Lemma 1).",
        ),
        "even-is-stable": L(
            standard="Wear from heat evens the six pins out, because the worse pin's terminal warms less than the others'.",
            novice="A worse contact takes less current, so its wire runs cooler and its terminal heats less than its neighbours do. The neighbours then wear faster and catch up.",
            expert="Spread eigenvalue negative: even sharing stable.",
        ),
        "plug-runs-away": L(
            standard="If all six contacts wear together there is a resistance past which the plug has no steady temperature.",
            novice="If all six contacts get worse together, none of them can hand current to a better one. More resistance makes more heat, and more heat makes more resistance, until the temperature no longer settles.",
            expert="Collective mode: finite critical resistance.",
        ),
        "last-wire-runs-away": L(
            standard="With five of six paths open, the last wire carries all 46.9 A and has no steady temperature.",
            novice="If five of the six wires stop carrying, the one left takes the whole current. It then heats faster than the air can cool it.",
            expert="Five open: I exceeds the single-wire runaway current.",
        ),
    }


@lru_cache(maxsize=1)
def sweep_counts() -> dict[str, tuple[int, int, int, int]]:
    """result id -> (points holding, points, compliant holding, compliant)."""
    counts: dict[str, list[int]] = {}
    for k in sweep_points():
        ok = rise_at_rating(k) <= RISE_LIMIT_K
        for name, held in _holds(k).items():
            c = counts.setdefault(name, [0, 0, 0, 0])
            c[0] += held
            c[1] += 1
            c[2] += held and ok
            c[3] += ok
    return {name: tuple(c) for name, c in counts.items()}


def sweep_table() -> list[SweepResult]:
    nominal = _holds(NOMINAL)
    text = _result_statements()
    return [
        SweepResult(
            id=name,
            statement=text[name],
            holds_at_estimates=nominal[name],
            points_holding=c[0],
            points=c[1],
            compliant_holding=c[2],
            compliant_points=c[3],
            survives=c[0] == c[1],
        )
        for name, c in sweep_counts().items()
    ]


# --- the report ----------------------------------------------------------------

def crowding_table() -> list[CrowdingRow]:
    rows = []
    for k_open in range(1, POWER_PINS):
        amps = load_amps() / (POWER_PINS - k_open)
        rise = wire_rise(amps, NOMINAL.theta_w)
        rows.append(CrowdingRow(
            paths_open=k_open,
            amps_per_wire=round(amps, 1),
            wire_rise_k=None if rise is None else round(rise),
        ))
    return rows


def uneven_table() -> list[UnevenRow]:
    """What it takes to put 22 A on each of two pins at the twin's current."""
    each_bad = (load_amps() - 2 * 22) / 4
    return [
        UnevenRow(
            good_path_mohm=good,
            bad_path_mohm=round(good * 22 / each_bad),
            bad_pin_amps=round(each_bad, 2),
        )
        for good in (12.0, 14.9, 19.9, 25.0)
    ]


def assumptions() -> list[str]:
    def rng(name: str) -> str:
        lo, hi = SWEEP[name]
        return f"{getattr(NOMINAL, name):g} (swept {lo:g} to {hi:g})"

    return [
        f"Load {load_amps():.1f} A: the twin's 563 W at 12 V, its own 12 W slot share being illustrative.",
        f"Wire 16 AWG (required by Intel's ATX 3.1 guide), {WIRE_MOHM_PER_M_20C} mOhm per metre at 20 C (PowerStream table), length {rng('length_m')} m: estimate.",
        f"Contacts {rng('contact_mohm')} mOhm at each end: estimate under the guide's limit of less than 6 mOhm.",
        f"Wire to air {rng('theta_w')} K m/W: estimate.",
        f"Terminal to air {rng('theta_s')} K/W: estimate.",
        f"Heat from each other 12 V contact {rng('theta_m')} K/W: estimate.",
        f"Share of the wire's rise reaching the terminal {rng('kappa')}: estimate.",
        f"Air at the plug {AMBIENT_C:g} C, {HOT_AMBIENT_C:g} C in the hot case: estimate.",
        "Temperature coefficient 0.00393 per K (copper), used for the contacts too: the terminal alloy's was not found.",
        f"Activation energy {NOMINAL.ea_ev:g} eV (range {EA_RANGE[0]:g} to {EA_RANGE[1]:g}): estimate, no source for this terminal was found.",
        "Aging rate: 6 mOhm in five years at 60 C, chosen and not measured. Model years are not a forecast.",
        f"Wear per insertion {MATING_STEP_MOHM:g} mOhm: estimate.",
        "Only card-end contacts age. The supply-end contact follows the wire's temperature.",
        "Ground returns are taken as a mirror of the 12 V side; their heat is not added.",
        "No melting, spring loss or arcing. A case stops where there is no steady temperature or a terminal reaches 250 C.",
    ]


@lru_cache(maxsize=1)
def connector_report() -> ConnectorReport:
    amps = load_amps()
    even = solve((NOMINAL.contact_mohm,) * 6, amps, AMBIENT_C)
    proven, plain = loop_gains(even)
    rest = wire_mohm(20, NOMINAL.length_m) + NOMINAL.supply_mohm
    good = NOMINAL.contact_mohm + rest
    r_star, p_max = peak_self_heating(amps, (good,) * 5, rest)
    worse, other = pin_slopes()
    r_crit = critical_contact_mohm()
    r_ceiling = contact_at_terminal(CEILING_C)
    uneven_rest = rest
    g = [1 / (r + uneven_rest) for r in (1.0, 1.0, 11.0, 11.0, 11.0, 11.0)]
    ref = linearised_blowup_years(NOMINAL.ea_ev)
    blowup = []
    for ea in (EA_RANGE[0], NOMINAL.ea_ev, EA_RANGE[1]):
        lin = linearised_blowup_years(ea)
        blowup.append(BlowupRow(
            ea_ev=ea,
            linearised_years=round(lin, 1),
            linearised_ratio=round(lin / ref, 2),
            exact_years_to_ceiling=round(time_to_contact(r_ceiling, ea), 1),
        ))
    cases = []
    for case in CASES:
        samples, stopped, _ = age(case)
        cases.append(AgingCase(
            id=case.id, ea_ev=NOMINAL.ea_ev, ambient_c=case.ambient_c,
            start_contacts_mohm=list(case.contacts),
            stopped_at_year=stopped, samples=samples,
        ))
    return ConnectorReport(
        title=L(standard="Pins over time", novice="How the six pins change as the plug wears"),
        intro=L(
            standard=(
                "The trace's sharing table is a snapshot of six contacts alone. "
                "This model adds the wire and the supply-end contact, lets each "
                "path heat up, and lets the card-end contacts wear with heat. "
                "Nearly every constant is an estimate, listed below, and the "
                "years are not a forecast."
            ),
            novice=(
                "The table on the first page shows the six pins at one moment, "
                "counting only the contacts. Here the wire and the other end of "
                "the cable are counted too. Each pin heats up, and heat slowly "
                "wears the contact at the card. Almost all the numbers behind "
                "this are educated guesses, listed below. The years show the "
                "shape of what happens and do not predict when."
            ),
            expert=(
                "Coupled six-path electro-thermal fixed point with Arrhenius "
                "contact creep. Estimated constants; uncalibrated rate."
            ),
        ),
        load_amps=round(amps, 2),
        pin_rating_amps=PIN_RATING_A,
        llcr_limit_mohm=LLCR_LIMIT_MOHM,
        spec_note=L(
            standard=(
                "Intel's ATX 3.1 guide asks for under 6 mOhm on every pin, no pin "
                "more than 50% from its group's average, and at most 30 K of "
                "temperature rise. The first page's uneven case (11 mOhm) is "
                "outside that limit."
            ),
            novice=(
                "The public design guide says every contact should measure under "
                "6 milliohms, a very small resistance, that no pin should differ "
                "from its group's average by more than half, and that the plug "
                "should warm by no more than 30 degrees. The uneven example on "
                "the first page, with 11 milliohm contacts, breaks that rule."
            ),
            expert="CEM limits via Intel: LLCR < 6 mOhm, within 50% of group mean, rise <= 30 K. The 11 mOhm case is out of spec.",
        ),
        wire_mohm=round(wire_mohm(20, NOMINAL.length_m), 2),
        uneven_good_amps=round(amps * g[0] / sum(g), 1),
        uneven_poor_amps=round(amps * g[2] / sum(g), 1),
        peak_contact_mohm=round(r_star, 1),
        peak_contact_milliwatts=round(p_max * 1000),
        even_contact_milliwatts=round((amps / 6) ** 2 * NOMINAL.contact_mohm),
        run_amps=round(run_amps(NOMINAL.theta_w), 1),
        contraction_bound=round(proven, 2),
        gain_without_redistribution=round(plain, 2),
        worse_pin_kelvin_per_mohm=round(worse, 2),
        other_pin_kelvin_per_mohm=round(other, 2),
        critical_contact_mohm=round(r_crit),
        ceiling_contact_mohm=round(r_ceiling),
        rise_at_rating_k=round(rise_at_rating(NOMINAL), 1),
        rise_limit_k=RISE_LIMIT_K,
        crowding=crowding_table(),
        uneven_needs=uneven_table(),
        blowup=blowup,
        cases=cases,
        results=sweep_table(),
        assumptions=assumptions(),
    )
