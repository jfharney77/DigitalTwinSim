"""Expected port-hours lost per switch per year, for both builds (DCI-130).

NVIDIA claims ten times better network resiliency for co-packaged optics
and gives no baseline. This module does not settle the claim. It states a
model on the engine's own part counts, so that the claim becomes a
statement about four failure rates, and solves for the one nobody
publishes: the optical engine's.

Pure, like the engine: no IO, no clock. Every count comes from a function
in ``engine.py``; none is retyped here. Every rate and repair time comes
from ``constants.py`` and is an estimate (see that file), so every result is
conditional on them.

The model, with rates per hour and times in hours:

* **Pluggable build.** A module fails when any of its lasers or its other
  electronics fail; the module's ports are down for the wait and the swap::

      E_pl = modules * (lasers_per_module * l_laser + l_module)
             * ports_per_module * (T_wait + T_swap)

* **Co-packaged, faceplate side.** A failed laser darkens its own port
  until the swap and all of its module's ports during the swap; a failed
  laser module's electronics darken all of its ports for both::

      E_els = lasers * l_laser * (ports_per_laser * T_wait
                                  + ports_per_els * T_swap)
            + els_modules * l_els * ports_per_els * (T_wait + T_swap)

* **Co-packaged, package side.** A failed engine takes its sub-assembly's
  ports (the unit the trace fails) until the switch is taken out, and then
  every port while the switch is out. This is the twin's assumption that
  the repair is not a faceplate job::

      E_osa = engines * l_engine * (ports_per_osa * T_osa_dark
                                    + ports * T_switch_out)

What the model leaves out, each of which would move the answer: it counts
every port-hour alike (eight ports dark at once on one switch may stall a
job that two would not); it takes a pluggable laser failure as the whole
module (two ports) from the first minute; it counts an engine failure as
its sub-assembly's six ports, not the engine's own two; it has no spare
lasers and no early-life or wear-out failures; and it ignores the fibre,
the connectors and the cable plant, which both builds have.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from .constants import ESTIMATES, FIT_HOURS, HOURS_PER_YEAR
from .engine import (
    CPO_PATH,
    ELS_MODULES,
    PLUGGABLE_PATH,
    PORTS,
    cf_lasers,
    lanes_per_laser,
    lanes_per_port,
    lasers,
    optical_engines,
    ports_lost,
    ports_per_els,
    ports_per_osa,
    transceivers_in,
)


@dataclass(frozen=True)
class Rates:
    """Failure rates in FIT and repair times in hours. All estimates."""

    laser_fit: float = ESTIMATES["laser_fit"].value
    els_fit: float = ESTIMATES["els_fit"].value
    module_fit: float = ESTIMATES["module_fit"].value
    engine_fit: float = ESTIMATES["engine_fit"].value
    wait_hours: float = ESTIMATES["wait_hours"].value
    swap_hours: float = ESTIMATES["swap_hours"].value
    osa_dark_hours: float = ESTIMATES["osa_dark_hours"].value
    switch_out_hours: float = ESTIMATES["switch_out_hours"].value

    def __post_init__(self) -> None:
        for name, value in self.__dict__.items():
            if not (isinstance(value, (int, float)) and value >= 0):
                raise ValueError(f"{name} must be a number >= 0, got {value!r}")

    def with_(self, **changes: float) -> "Rates":
        return replace(self, **changes)


DEFAULT_RATES = Rates()


# --- the counts, all from the engine -------------------------------------------


def modules() -> int:
    """Pluggable modules in the counterfactual build."""
    return transceivers_in(PLUGGABLE_PATH, PORTS)


def lasers_per_module() -> int:
    return cf_lasers(PORTS) // modules()


def ports_per_module() -> int:
    """Ports one failed pluggable module takes down."""
    return ports_lost(PLUGGABLE_PATH, "els")


def ports_per_laser() -> int:
    """Ports one external laser lights (one, by NVIDIA's manual)."""
    return lanes_per_laser() // lanes_per_port()


def counts() -> dict[str, int]:
    """Every count the closed forms use, as served to the page."""
    return {
        "ports": PORTS,
        "modules": modules(),
        "lasers_per_module": lasers_per_module(),
        "ports_per_module": ports_per_module(),
        "lasers": lasers(),
        "els_modules": ELS_MODULES,
        "ports_per_laser": ports_per_laser(),
        "ports_per_els": ports_lost(CPO_PATH, "els"),
        "engines": optical_engines(),
        "ports_per_osa": ports_lost(CPO_PATH, "osa"),
    }


# --- expected port-hours lost a year ---------------------------------------------


def _per_year(fit: float) -> float:
    """Failures a year for one part at ``fit``."""
    return fit / FIT_HOURS * HOURS_PER_YEAR


def terms(rates: Rates = DEFAULT_RATES) -> dict[str, float]:
    """Port-hours lost a year, by cause. The five add up to the two totals."""
    faceplate = rates.wait_hours + rates.swap_hours
    module_outage = ports_per_module() * faceplate
    return {
        "pluggable_lasers": (
            modules() * lasers_per_module() * _per_year(rates.laser_fit)
            * module_outage
        ),
        "pluggable_electronics": (
            modules() * _per_year(rates.module_fit) * module_outage
        ),
        "cpo_lasers": lasers() * _per_year(rates.laser_fit) * (
            ports_per_laser() * rates.wait_hours
            + ports_per_els() * rates.swap_hours
        ),
        "cpo_els": (
            ELS_MODULES * _per_year(rates.els_fit) * ports_per_els() * faceplate
        ),
        "cpo_engines": optical_engines() * _per_year(rates.engine_fit) * (
            ports_per_osa() * rates.osa_dark_hours
            + PORTS * rates.switch_out_hours
        ),
    }


def faceplate_port_hours(rates: Rates = DEFAULT_RATES) -> float:
    """E_els: the co-packaged build's loss to its laser modules alone."""
    t = terms(rates)
    return t["cpo_lasers"] + t["cpo_els"]


def expected_port_hours(path: tuple[str, ...], rates: Rates = DEFAULT_RATES) -> float:
    """Expected port-hours lost per switch per year in the build ``path``
    describes."""
    t = terms(rates)
    if "cage" in path:
        return t["pluggable_lasers"] + t["pluggable_electronics"]
    return t["cpo_lasers"] + t["cpo_els"] + t["cpo_engines"]


def ratio(rates: Rates = DEFAULT_RATES) -> float:
    """Pluggable port-hours lost over co-packaged: the claim's number, on
    this model. Above 1 the co-packaged build loses less."""
    return expected_port_hours(PLUGGABLE_PATH, rates) / expected_port_hours(
        CPO_PATH, rates
    )


def ceiling_ratio(rates: Rates = DEFAULT_RATES) -> float:
    """The ratio with engines that never fail: the most these rates allow."""
    return ratio(rates.with_(engine_fit=0))


def port_hours_per_engine_fit(rates: Rates = DEFAULT_RATES) -> float:
    """What each FIT of engine failure rate costs, in port-hours a year."""
    return terms(rates.with_(engine_fit=1))["cpo_engines"]


def engine_fit_for(target_ratio: float, rates: Rates = DEFAULT_RATES) -> float | None:
    """The engine failure rate at which ``ratio`` equals ``target_ratio``.

    The ratio falls as the engine rate rises, so this is the highest rate at
    which the build still reaches the target. Linear in the engine rate, so
    it is solved directly. ``None`` when not even an engine that never fails
    reaches the target."""
    if target_ratio <= 0:
        raise ValueError("target_ratio must be positive")
    room = (
        expected_port_hours(PLUGGABLE_PATH, rates) / target_ratio
        - faceplate_port_hours(rates)
    )
    per_fit = port_hours_per_engine_fit(rates)
    if room < 0 or per_fit <= 0:
        return None
    return room / per_fit


def module_fit_for(target_ratio: float, rates: Rates = DEFAULT_RATES) -> float:
    """The pluggable module's non-laser rate at which the ratio reaches
    ``target_ratio`` at these rates. Linear in that rate too."""
    per_fit = terms(rates.with_(module_fit=1))["pluggable_electronics"]
    need = target_ratio * expected_port_hours(CPO_PATH, rates)
    return max(0.0, (need - terms(rates)["pluggable_lasers"]) / per_fit)


def sensitivity(rates: Rates = DEFAULT_RATES) -> dict[str, float]:
    """Each cause's share of its own build's port-hours lost."""
    t = terms(rates)
    pluggable = expected_port_hours(PLUGGABLE_PATH, rates)
    cpo = expected_port_hours(CPO_PATH, rates)
    return {
        "pluggable_lasers": t["pluggable_lasers"] / pluggable if pluggable else 0.0,
        "pluggable_electronics": (
            t["pluggable_electronics"] / pluggable if pluggable else 0.0
        ),
        "cpo_lasers": t["cpo_lasers"] / cpo if cpo else 0.0,
        "cpo_els": t["cpo_els"] / cpo if cpo else 0.0,
        "cpo_engines": t["cpo_engines"] / cpo if cpo else 0.0,
    }


# --- incidents, NVIDIA's other wording --------------------------------------------


def incidents_per_year(path: tuple[str, ...], rates: Rates = DEFAULT_RATES) -> float:
    """Part failures a year per switch, whatever each one costs. NVIDIA's
    product page words a claim as "mean time between incidents"; this is the
    count that wording is about."""
    if "cage" in path:
        return modules() * _per_year(
            lasers_per_module() * rates.laser_fit + rates.module_fit
        )
    return (
        lasers() * _per_year(rates.laser_fit)
        + ELS_MODULES * _per_year(rates.els_fit)
        + optical_engines() * _per_year(rates.engine_fit)
    )


def incident_ratio(rates: Rates = DEFAULT_RATES) -> float:
    return incidents_per_year(PLUGGABLE_PATH, rates) / incidents_per_year(
        CPO_PATH, rates
    )


# --- what it would take to know ---------------------------------------------------


def engine_hours_to_show(engine_fit: float, confidence: float = 0.95) -> float:
    """Engine-hours of failure-free running needed to show, at
    ``confidence``, that the engine rate is no higher than ``engine_fit``
    (a constant rate; zero failures seen). The "rule of three" at 95%."""
    if engine_fit <= 0:
        raise ValueError("engine_fit must be positive")
    return -math.log(1 - confidence) / (engine_fit / FIT_HOURS)


#: The pluggable non-laser rates and dark waits the break-even table walks.
TABLE_MODULE_FITS = (150, 1_000, 2_000)
TABLE_DARK_HOURS = (72, 24)


def break_even_table(rates: Rates = DEFAULT_RATES) -> list[dict]:
    """Parity and 10x engine rates for each pluggable rate and repair
    policy in the table."""
    rows = []
    for dark in TABLE_DARK_HOURS:
        for module_fit in TABLE_MODULE_FITS:
            r = rates.with_(module_fit=module_fit, osa_dark_hours=dark)
            rows.append(
                {
                    "module_fit": module_fit,
                    "osa_dark_hours": dark,
                    "ceiling_ratio": ceiling_ratio(r),
                    "engine_fit_for_parity": engine_fit_for(1, r),
                    "engine_fit_for_ten_x": engine_fit_for(10, r),
                }
            )
    return rows
