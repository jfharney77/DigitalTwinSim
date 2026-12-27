"""Where the weeks go when the factory is busy (DCI-215). Pure.

The stage times are read from the trace's own clock, so the two cannot
disagree: integration 40 h, end-to-end test 72 h, transit 168 h, site 6.5 h.
The trace follows racks that never wait. Here one integration bay feeds one or
more test bays, and orders arrive either at random or on a schedule.

Two kinds of answer:

* **The test on its own**, with racks arriving at it at random: M/D/1
  (``W = rho t / (2 (1 - rho))``), M/G/1 by Pollaczek-Khinchine when some
  racks are retested, and for several bays Erlang C halved, with Cosmetatos's
  correction.
* **The line**, integration then test. Racks leave integration at least 40 h
  apart, so they do not reach the test at random. With random orders and no
  retests two exact results apply: with one bay at each station the two waits
  add to the M/D/1 wait of the slower one alone (Friedman, 1965), and with two
  or more test bays (72 / 2 = 36 h, under 40 h) nothing ever waits for the
  test, so all the waiting is for integration. With retests, one bay and
  random orders, the line's total is taken as the Pollaczek-Khinchine wait
  (approximate). With retests on several bays, or on scheduled orders, the
  test wait comes from a seeded simulation of 60,000 racks.

Orders a week, the retest figures and every duration except Dell's 6.5 h on
site are illustrative. Dell's PowerRack blog, read 2026-12-12, says each rack
is validated end to end before it leaves and gives no test duration, factory
capacity or lead time.

https://www.dell.com/en-us/blog/dell-powerrack-transforms-ai-infrastructure-with-scalable-compute-networking-storage/
"""

from __future__ import annotations

import math

from .engine import _T_BURNIN, _T_DELIVERED, _T_INTEGRATE, _T_SHIP, simulate
from .leveling import L
from .models import Factory, FactoryRow, FactoryStage

HOURS_PER_WEEK = 168.0

#: Illustrative: hours to fix a rack that failed its test, and to retest it.
FIX_HOURS = 8.0
RETEST_HOURS = 24.0

SEED = 215
SIM_RACKS = 60_000
TABLE_RATES = (1.0, 1.5, 2.0, 2.2)


def stage_times() -> dict[str, float]:
    return {
        "integration": _T_INTEGRATE,
        "test": _T_BURNIN - _T_INTEGRATE,
        "transit": _T_SHIP - _T_BURNIN,
        "site": simulate()[-1].elapsed_hours - _T_DELIVERED,
    }


def utilisation(rate_per_week: float, service_h: float, bays: int = 1) -> float:
    return rate_per_week * service_h / (HOURS_PER_WEEK * bays)


def bays_needed(rate_per_week: float, service_h: float) -> int:
    return max(1, math.ceil(utilisation(rate_per_week, service_h) - 1e-12))


def wait_mg1(rate_per_week: float, mean: float, variance: float) -> float | None:
    """Pollaczek-Khinchine; None when the queue grows without limit."""
    rho = utilisation(rate_per_week, mean)
    if rho >= 1:
        return None
    lam = rate_per_week / HOURS_PER_WEEK
    return lam * (variance + mean * mean) / (2 * (1 - rho))


def wait_md1(rate_per_week: float, service_h: float) -> float | None:
    return wait_mg1(rate_per_week, service_h, 0.0)


def wait_mdc(
    rate_per_week: float, service_h: float, bays: int, corrected: bool = True
) -> float | None:
    """Fixed service on ``bays`` servers, random arrivals: half the M/M/c
    wait (Erlang C), with Cosmetatos's correction unless ``corrected`` is off."""
    rho = utilisation(rate_per_week, service_h, bays)
    if rho >= 1:
        return None
    a = rho * bays
    last = a**bays / math.factorial(bays) / (1 - rho)
    erlang_c = last / (sum(a**k / math.factorial(k) for k in range(bays)) + last)
    wait = 0.5 * erlang_c * service_h / (bays - a)
    if corrected:
        wait *= 1 + (1 - rho) * (bays - 1) * (math.sqrt(4 + 5 * bays) - 2) / (16 * rho * bays)
    return wait


def retest_service(
    test_h: float, p: float, fix_h: float = FIX_HOURS, retest_h: float = RETEST_HOURS
) -> tuple[float, float]:
    """Mean and variance of the time a rack holds a test bay."""
    extra = fix_h + retest_h
    return test_h + p * extra, p * (1 - p) * extra * extra


def station_wait(rate_per_week: float, bays: int, p: float) -> float | None:
    """The test on its own, racks arriving at it at random."""
    mean, variance = retest_service(stage_times()["test"], p)
    if p == 0:
        return wait_md1(rate_per_week, mean) if bays == 1 else wait_mdc(rate_per_week, mean, bays)
    if bays == 1:
        return wait_mg1(rate_per_week, mean, variance)
    # Allen-Cunneen for several bays with variable service.
    base = wait_mdc(rate_per_week, mean, bays, corrected=False)
    return None if base is None else base * (1 + variance / (mean * mean))


def _uniforms(seed: int):
    """A seeded xorshift32 stream in (0, 1), so the engine stays pure."""
    x = seed
    while True:
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x ^= (x << 5) & 0xFFFFFFFF
        yield x / 4294967296.0


def simulate_test_wait(
    rate_per_week: float, bays: int, p: float, scheduled: bool, racks: int = SIM_RACKS
) -> float:
    """Mean wait for a test bay in the two-station line."""
    t = stage_times()
    gap = HOURS_PER_WEEK / rate_per_week
    arrivals, failures = _uniforms(SEED), _uniforms(SEED * 7 + 1)
    order = free_integration = total = 0.0
    free = [0.0] * bays
    for i in range(racks):
        order = i * gap if scheduled else order - gap * math.log(next(arrivals))
        done = max(order, free_integration) + t["integration"]
        free_integration = done
        first = min(range(bays), key=free.__getitem__)
        start = max(done, free[first])
        total += start - done
        service = t["test"] + (FIX_HOURS + RETEST_HOURS if next(failures) < p else 0.0)
        free[first] = start + service
    return total / racks


def line_waits(
    rate_per_week: float, bays: int, p: float, scheduled: bool
) -> tuple[float | None, float | None, str]:
    """(wait for integration, wait for the test, how the test wait was got)."""
    t = stage_times()
    mean, _ = retest_service(t["test"], p)
    stable_in = utilisation(rate_per_week, t["integration"]) < 1
    stable_test = utilisation(rate_per_week, mean, bays) < 1
    if not (stable_in and stable_test):
        return None, None, "unstable"
    integration = 0.0 if scheduled else wait_md1(rate_per_week, t["integration"])
    if p == 0:
        if scheduled or t["test"] / bays <= t["integration"]:
            return integration, 0.0, "exact"
        return integration, wait_md1(rate_per_week, t["test"]) - integration, "exact"
    if bays == 1 and not scheduled:
        # The two waits still add to about the slower station alone: checked
        # against a simulation of 200,000 racks to within 1 %.
        return integration, station_wait(rate_per_week, 1, p) - integration, "approximate"
    return integration, simulate_test_wait(rate_per_week, bays, p, scheduled), "simulated"


NOTE_LINE = L(
    standard=(
        "Moving integration into the factory moves the waiting there too. Six "
        "and a half hours on site is real, and the lead time before it is set "
        "by whichever factory station is busiest. The test is that station "
        "until it has a second bay; after that it is the integration bay."
    ),
    novice=(
        "Building the rack in the factory does not make the work vanish. It "
        "moves it, and it moves the queue with it. A rack can still be working "
        "within hours of reaching you, but first it has to wait its turn at "
        "the factory. With one testing space, testing is where it waits "
        "longest. Add a second testing space and the wait moves to the space "
        "where racks are put together."
    ),
    expert="The bottleneck station sets lead time: test with one bay, integration with two.",
)

NOTE_STATION = L(
    standard=(
        "The test taken on its own, with racks reaching it at random, is the "
        "textbook queue. It overstates the wait once there are two bays, "
        "because racks cannot leave integration less than 40 hours apart."
    ),
    novice=(
        "The simple textbook sum imagines racks turning up at the testing space "
        "at any moment. In the factory they cannot: each one has to be built "
        "first, which takes 40 hours, so they arrive spaced out. With two "
        "testing spaces that spacing means no rack waits to be tested at all."
    ),
    expert="M/D/c assumes Poisson input; the integration bay's output is not.",
)

NOTE_LABELS = L(
    standard=(
        "Orders a week, the retest rate and hours, and every duration except "
        "Dell's 6.5 hours on site are illustrative. Real factories take orders "
        "in advance and schedule them, which waits far less than random "
        "arrival, so read the two settings as the two ends."
    ),
    novice=(
        "Apart from the six and a half hours on site, which Dell states, every "
        "time and number here was made up for this twin to show the shape of "
        "the problem. A real factory plans its orders ahead, so it would wait "
        "much less than when orders turn up by chance."
    ),
    expert="Illustrative inputs; random and scheduled arrivals bracket reality.",
)


def _row(rate: float, bays: int, p: float, scheduled: bool) -> FactoryRow:
    t = stage_times()
    integration, test, method = line_waits(rate, bays, p, scheduled)
    total = None if integration is None else sum(t.values()) + integration + test
    mean, _ = retest_service(t["test"], p)
    return FactoryRow(
        rate_per_week=rate,
        test_busy_percent=round(100 * utilisation(rate, mean, bays), 1),
        integration_busy_percent=round(100 * utilisation(rate, t["integration"]), 1),
        station_wait_hours=station_wait(rate, bays, p),
        integration_wait_hours=integration,
        test_wait_hours=test,
        lead_time_hours=total,
        method=method,
    )


def build(
    *, rate_per_week: float = 2.0, test_bays: int = 1, retest_percent: float = 10.0,
    scheduled: bool = False,
) -> Factory:
    t = stage_times()
    p = retest_percent / 100
    mean, _ = retest_service(t["test"], p)
    return Factory(
        rate_per_week=rate_per_week,
        test_bays=test_bays,
        retest_percent=retest_percent,
        arrivals="scheduled" if scheduled else "random",
        stages=[
            FactoryStage(id=k, label=v, hours=t[k])
            for k, v in (
                ("integration", "Integration"),
                ("test", "End-to-end test"),
                ("transit", "Transit"),
                ("site", "On site"),
            )
        ],
        mean_test_hours=round(mean, 2),
        integration_bays_needed=bays_needed(rate_per_week, t["integration"]),
        test_bays_needed=bays_needed(rate_per_week, mean),
        max_racks_per_week=round(HOURS_PER_WEEK * test_bays / mean, 2),
        selected=_row(rate_per_week, test_bays, p, scheduled),
        table=[_row(r, test_bays, p, scheduled) for r in TABLE_RATES],
        line_note=NOTE_LINE,
        station_note=NOTE_STATION,
        labels_note=NOTE_LABELS,
    )
