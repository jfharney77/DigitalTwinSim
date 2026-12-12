"""How stale the console's compliance view is between inventories (DCI-214). Pure.

Out-of-band changes (firmware applied by hand from the iDRAC, a replaced part,
a rollback) arrive at each server as a Poisson process at rate ``lam`` per
hour. The console takes inventory every ``T`` hours, and a change stays
invisible until the next one. The fraction of time a server is shown compliant
while drifted is ``f(T) = 1 - (1 - e^(-lam T)) / (lam T)``, about
``lam T / 2``; a fleet of ``n`` therefore misreports ``n f(T)`` servers on
average, and a change waits ``T / 2`` on average to be seen.

The chance that *every* server is shown correctly depends on how the
inventory is scheduled:

* **All servers at once** (one task over the fleet, which is how the default
  task runs): everything is right just after the run and decays together,
  ``(1 - e^(-n lam T)) / (n lam T)``.
* **Spread evenly over the interval**: the servers are independent,
  ``(1 - f)^n``, about ``e^(-n f)``.

With ``c`` console-hours per server per inventory and ``w`` per misreported
server-hour, the hourly cost ``n c / T + w n lam T / 2`` is least at
``T* = sqrt(2 c / (w lam))``.

Every rate and cost here is the twin's estimate. What OME offers, read
2026-12-12: the OpenManage Enterprise 3.8 User's Guide lists a Default
Inventory Task running every day at 05:00; the 4.5 User's Guide lists these
alert policy actions: email, SNMP trap forwarding, syslog, ignore, SMS, power
control, remote script execution and a mobile notification. None of them
takes an inventory, so no alert-triggered policy is modelled.

https://www.dell.com/support/manuals/en-us/dell-openmanage-enterprise/ome_p_38_users_guide/openmanage-enterprise-default-jobs-and-schedule
https://www.dell.com/support/manuals/en-us/dell-openmanage-enterprise/ome_4_5_online_help_user_guide/create-an-alert-policy
"""

from __future__ import annotations

import math

from .leveling import L
from .models import BestInterval, Staleness, StalenessRow

#: Estimates, not Dell figures.
SERVERS = 500
DAYS_BETWEEN_CHANGES = 90.0
INVENTORY_MINUTES = 4.0  # console time per server per inventory
WEIGHT = 0.05  # cost of one misreported server-hour, in console-hours
INTERVAL_HOURS = 24.0

TABLE_HOURS = (6.0, 24.0, 72.0, 168.0, 720.0)
WEIGHTS = (0.01, 0.05, 0.2)


def misreported_fraction(lam: float, hours: float) -> float:
    """Fraction of time one server is shown compliant while drifted."""
    x = lam * hours
    return 1.0 + math.expm1(-x) / x


def fleet_view(n: int, lam: float, hours: float) -> StalenessRow:
    f = misreported_fraction(lam, hours)
    y = n * lam * hours
    return StalenessRow(
        hours=hours,
        misreported=n * f,
        right_together=-math.expm1(-y) / y,
        right_spread=(1.0 - f) ** n,
        mean_hours_to_see=hours / 2,
    )


def best_interval(c_hours: float, w: float, lam: float) -> float:
    """The square-root rule, on the small-``lam T`` form of the misreport."""
    return math.sqrt(2 * c_hours / (w * lam))


def staleness_table(n: int, lam: float, intervals=TABLE_HOURS) -> list[StalenessRow]:
    return [fleet_view(n, lam, t) for t in intervals]


ASSUMPTION = L(
    standard=(
        "The drift rate, the console time an inventory takes and the cost of a "
        "wrong line in the report are this twin's estimates, and the drift rate "
        "decides most of the answer. A server shown wrongly is not the same as "
        "a server harmed: how much it matters is yours to set."
    ),
    novice=(
        "How often somebody changes a server without telling the console, how "
        "long it takes to check one server, and how much a wrong answer costs "
        "are all guesses made for this twin. Move them and watch the numbers "
        "change. A server that the console describes wrongly is often still "
        "working fine, so only you can say how much the mistake matters."
    ),
    expert="Drift rate, inventory cost and error weight are estimates; lambda dominates.",
)

SCHEDULE_NOTE = L(
    standard=(
        "Dell's 3.8 guide lists a default inventory task that runs once a day. "
        "A task over the whole fleet refreshes every server together, so the "
        "view is all right just after it and goes wrong as the day passes. "
        "Spreading inventories across the interval leaves the average number "
        "wrong unchanged and makes a fully correct view rarer. The alert "
        "policy actions in Dell's 4.5 guide do not include taking an "
        "inventory, so a change is seen at the next scheduled run."
    ),
    novice=(
        "Dell's guide for an earlier version shows the console checking every "
        "server once a day without being asked. If it checks them all at the "
        "same time, its picture is fully right just afterwards and drifts "
        "until the next check. Checking a few servers at a time gives the same "
        "number of wrong lines on average, but there is nearly always at least "
        "one. Dell's list of things an alert can do does not include checking "
        "the server again, so a change waits for the next scheduled check."
    ),
    expert=(
        "Default task: daily, fleet-wide (3.8 guide). Staggering preserves E[wrong], "
        "lowers P(all right). No inventory alert action (4.5 guide)."
    ),
)


def build(
    *,
    n: int = SERVERS,
    days_between_changes: float = DAYS_BETWEEN_CHANGES,
    c_minutes: float = INVENTORY_MINUTES,
    w: float = WEIGHT,
    hours: float = INTERVAL_HOURS,
) -> Staleness:
    lam = 1.0 / (days_between_changes * 24.0)
    c_hours = c_minutes / 60.0
    weights = sorted(set(WEIGHTS) | {w})
    return Staleness(
        servers=n,
        days_between_changes=days_between_changes,
        inventory_minutes=c_minutes,
        weight=w,
        selected=fleet_view(n, lam, hours),
        table=staleness_table(n, lam),
        best_hours=best_interval(c_hours, w, lam),
        best_by_weight=[
            BestInterval(weight=x, hours=best_interval(c_hours, x, lam)) for x in weights
        ],
        assumption_note=ASSUMPTION,
        schedule_note=SCHEDULE_NOTE,
    )
