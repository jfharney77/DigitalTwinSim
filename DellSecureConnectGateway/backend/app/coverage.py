"""The approval wait as a question of when someone can answer (DCI-229).

``engine.py`` tells one request, made in working hours, whose approver takes
18 minutes. This module asks what that wait is when the request arrives at
some other time of the week. The response clock runs only while somebody on
the approval list is working; the reply itself is the twin's 18 minutes (in a
distribution, exponential with that mean).

What is Dell's and what is not. Policy Manager's User's Guide (topics
"Requests" and "Policies", read through a fetch summary on 2026-12-11) says it
emails the Policy Manager administrators when a request arrives, that a
policy has a Pending Timeout in minutes, and that a request not approved or
denied within it "is automatically denied and an audit log entry is created".
No default or range for the timeout was found, and nothing about approver
schedules or rotas. So the three coverage presets, the arrival patterns, the
reply distribution and every timeout value offered here are **estimates** or
the reader's own choice, not product settings.

Pure: no IO, no clock, no sampling. The distribution is computed directly;
``tools/scg_approval_tables.py`` draws 200,000 seeded requests as the
independent check.
"""

from __future__ import annotations

import math
import re
from functools import lru_cache

from twinkit.models import CamelModel

from . import engine
from .leveling import L
from .models import SupportState

DAY = 24 * 60
WEEK = 7 * DAY
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

#: The guide's two topics that document the email and the automatic denial.
REQUESTS_URL = "https://www.dell.com/support/manuals/en-us/secure-connect-gateway-ve/pm_5.x_ug/requests?guid=guid-92f1880d-16b1-4884-8ca2-75266cff2d2e&lang=en-us"
POLICIES_URL = "https://www.dell.com/support/manuals/en-us/secure-connect-gateway-ve/pm_5.x_ug/policies?guid=guid-a744cd3b-4b75-4346-89b6-84131816ea9d&lang=en-us"


class Coverage(CamelModel):
    """When somebody on the approval list is working, week after week."""

    id: str
    name: str
    #: (day 0 = Monday, start minute of day, end minute of day)
    windows: list[tuple[int, int, int]]
    source: str = "estimate"

    def spans(self) -> list[tuple[int, int]]:
        """The windows as minutes of the week, Monday 00:00 = 0, in order."""
        return sorted((d * DAY + a, d * DAY + b) for d, a, b in self.windows)

    @property
    def minutes_per_week(self) -> int:
        return sum(b - a for a, b in self.spans())


def _daily(days: range, start_h: int, end_h: int) -> list[tuple[int, int, int]]:
    return [(d, start_h * 60, end_h * 60) for d in days]


COVERAGES: dict[str, Coverage] = {
    c.id: c
    for c in (
        Coverage(id="office", name="weekday office hours",
                 windows=_daily(range(5), 8, 18)),
        Coverage(id="extended", name="extended hours and weekend days",
                 windows=_daily(range(5), 7, 22) + _daily(range(5, 7), 9, 17)),
        Coverage(id="rota", name="24-hour rota",
                 windows=_daily(range(7), 0, 24)),
    )
}

DEFAULT_COVERAGE = "office"
#: Tuesday 10:00, inside every preset with hours to spare: today's trace.
DEFAULT_REQUEST_AT = "tue-1000"
#: The request times the page offers; any ``<day>-<HHMM>`` is accepted.
REQUEST_CHOICES = {
    "tue-1000": "Tuesday 10:00",
    "tue-1750": "Tuesday 17:50",
    "fri-1900": "Friday 19:00",
    "sun-0300": "Sunday 03:00",
}
#: Pending timeouts the page offers, in minutes. The reader's choice: no
#: default was found in Dell's guide.
TIMEOUT_CHOICES = (60, 1440)
ARRIVALS = {
    "any-hour": "requests arrive at any hour of the week (estimate)",
    "business-hours": "requests arrive on weekdays 08:00 to 18:00 (estimate)",
}

_AT = re.compile(r"^(mon|tue|wed|thu|fri|sat|sun)[a-z]*[ +_-]*([01]?\d|2[0-3]):?([0-5]\d)$")


def parse_request_at(text: str) -> int:
    """``"Fri 19:00"`` or ``"fri-1900"`` to a minute of the week."""
    m = _AT.match(text.strip().lower())
    if not m:
        raise ValueError(f"requestAt must be a weekday and HH:MM, got {text!r}")
    return DAYS.index(m.group(1)) * DAY + int(m.group(2)) * 60 + int(m.group(3))


def next_covered(t: float, coverage: Coverage) -> float:
    """The first minute at or after ``t`` when somebody is working."""
    base = math.floor(t / WEEK) * WEEK
    while True:
        for a, b in coverage.spans():
            if base + b > t:
                return max(t, base + a)
        base += WEEK


def wait_minutes(t: float, coverage: Coverage, reply_minutes: float) -> float:
    """Minutes from a request at ``t`` until the reply: ``reply_minutes`` of
    covered time have to pass, and uncovered time passes without counting."""
    base = math.floor(t / WEEK) * WEEK
    left = reply_minutes
    while True:
        for a, b in coverage.spans():
            a, b = base + a, base + b
            if b <= t:
                continue
            start = max(a, t)
            if left <= b - start:
                return start + left - t
            left -= b - start
        base += WEEK


def arrival_spans(arrivals: str) -> list[tuple[int, int]]:
    if arrivals == "any-hour":
        return [(0, WEEK)]
    if arrivals == "business-hours":
        return COVERAGES["office"].spans()
    raise KeyError(arrivals)


class WaitStats(CamelModel):
    mean_min: float
    median_min: float
    p90_min: float
    within_30: float


class _Exact:
    """The distribution without sampling. With an exponential reply of
    mean m, the chance that a request at t still waits after w minutes is
    exp(-A/m), where A is the covered time in [t, t+w]. Averaged over arrival
    times on a 5-minute midpoint grid."""

    STEP = 5

    def __init__(self, coverage: Coverage, mean_reply: float, arrivals: str) -> None:
        self.m = mean_reply
        on = [False] * WEEK
        for a, b in coverage.spans():
            on[a:b] = [True] * (b - a)
        self.on = on
        prefix = [0]
        for flag in on:
            prefix.append(prefix[-1] + flag)
        self.prefix = prefix
        self.per_week = prefix[-1]
        self.times = [t + 0.5
                      for a, b in arrival_spans(arrivals)
                      for t in range(a + self.STEP // 2, b, self.STEP)]

    def covered_to(self, x: float) -> float:
        """Covered minutes in [0, x]."""
        weeks, rest = divmod(x, WEEK)
        k = int(rest)
        return weeks * self.per_week + self.prefix[k] + (rest - k) * self.on[k]

    def survival(self, w: float) -> float:
        return sum(
            math.exp(-(self.covered_to(t + w) - self.covered_to(t)) / self.m)
            for t in self.times
        ) / len(self.times)

    def mean(self) -> float:
        """E[wait] from each minute, by the backward recurrence
        E(k) = (time spent in this minute) + (chance of no reply) x E(k+1)."""
        m, keep = self.m, math.exp(-1 / self.m)
        on_area = m * (1 - keep)
        e = 0.0
        start = [0.0] * WEEK
        # Three passes round the week: the carry-over has died away by then.
        for _ in range(3):
            for k in range(WEEK - 1, -1, -1):
                e = on_area + keep * e if self.on[k] else 1 + e
                start[k] = e
        half_keep = math.exp(-0.5 / m)
        total = 0.0
        for t in self.times:
            k = int(t)
            after = start[(k + 1) % WEEK]
            total += (m * (1 - half_keep) + half_keep * after) if self.on[k] else 0.5 + after
        return total / len(self.times)

    def quantile(self, q: float) -> float:
        lo, hi = 0.0, float(2 * WEEK)
        for _ in range(30):
            mid = (lo + hi) / 2
            if self.survival(mid) > 1 - q:
                lo = mid
            else:
                hi = mid
        return hi


@lru_cache(maxsize=64)
def _exact(coverage_id: str, mean_reply: float, arrivals: str) -> _Exact:
    return _Exact(COVERAGES[coverage_id], mean_reply, arrivals)


@lru_cache(maxsize=64)
def exact_distribution(coverage_id: str, mean_reply: float,
                       arrivals: str = "any-hour") -> WaitStats:
    x = _exact(coverage_id, mean_reply, arrivals)
    return WaitStats(
        mean_min=round(x.mean(), 1),
        median_min=round(x.quantile(0.5), 1),
        p90_min=round(x.quantile(0.9), 1),
        within_30=round(1 - x.survival(30), 4),
    )


def share_refused(coverage_id: str, mean_reply: float, timeout_min: int,
                  arrivals: str = "any-hour") -> float:
    """The share of requests Policy Manager would deny for lack of an answer."""
    return round(_exact(coverage_id, mean_reply, arrivals).survival(timeout_min), 4)


#: (coverage, mean reply in minutes, how the table names it)
TABLE_ROWS = (
    ("office", 18, "Weekdays 08:00 to 18:00"),
    ("office", 9, "Same hours, two approvers (mean reply 9 min)"),
    ("extended", 18, "Weekdays 07:00 to 22:00, weekends 09:00 to 17:00"),
    ("rota", 18, "24-hour rota"),
    ("rota", 30, "24-hour rota, mean reply 30 min"),
)


class CoverageRow(CamelModel):
    coverage: str
    label: str
    arrivals: str
    mean_reply_min: int
    covered_hours_per_week: float
    mean_min: float
    median_min: float
    p90_min: float
    within_30: float
    refused_at_60: float
    refused_at_1440: float


class Choice(CamelModel):
    id: str
    name: str


class CoverageSource(CamelModel):
    label: str
    url: str


class CoverageResponse(CamelModel):
    rows: list[CoverageRow]
    coverages: list[Choice]
    request_times: list[Choice]
    timeouts: list[int]
    arrivals: list[Choice]
    note: str
    sources: list[CoverageSource]


@lru_cache(maxsize=1)
def coverage_table() -> CoverageResponse:
    rows = []
    for arrivals in ARRIVALS:
        for cov, reply, label in TABLE_ROWS:
            stats = exact_distribution(cov, reply, arrivals)
            rows.append(CoverageRow(
                coverage=cov, label=label, arrivals=arrivals, mean_reply_min=reply,
                covered_hours_per_week=COVERAGES[cov].minutes_per_week / 60,
                refused_at_60=share_refused(cov, reply, 60, arrivals),
                refused_at_1440=share_refused(cov, reply, 1440, arrivals),
                **stats.model_dump(),
            ))
    return CoverageResponse(
        rows=rows,
        coverages=[Choice(id=c.id, name=c.name) for c in COVERAGES.values()],
        request_times=[Choice(id=k, name=v) for k, v in REQUEST_CHOICES.items()],
        timeouts=list(TIMEOUT_CHOICES),
        arrivals=[Choice(id=k, name=v) for k, v in ARRIVALS.items()],
        note=(
            "All of these are estimates built on the twin's illustrative "
            "18-minute reply. The hours are an arrangement the customer would "
            "make among its own people, not a Policy Manager setting: Dell's "
            "guide says administrators are emailed and an unanswered request "
            "is denied after the policy's Pending Timeout, and nothing found "
            "there describes rotas or schedules. No default timeout was found."
        ),
        sources=[
            CoverageSource(label="Dell: Policy Manager 5.x User's Guide, Requests (unanswered requests are denied after the timeout and audited)", url=REQUESTS_URL),
            CoverageSource(label="Dell: Policy Manager 5.x User's Guide, Policies (Pending Timeout in minutes; administrators are emailed)", url=POLICIES_URL),
        ],
    )


# --- one request, played through the same trace ---------------------------------

_GAP = L(
    standard=(
        "The request arrived, or ran into, hours when nobody on the approval "
        "list was working. The email waits in an inbox and nothing happens "
        "until somebody is on duty again; then the approver takes the twin's "
        "18 minutes, accepts, and Policy Manager records it. The counter shows "
        "the whole wait, and almost all of it is waiting for coverage rather "
        "than waiting for a reply. A disk stays failed throughout. The hours "
        "are an estimate chosen on this page, not a Policy Manager setting."
    ),
    novice=(
        "The request came in, or carried on into, a time when none of the "
        "people who are allowed to approve it were at work. An email has been "
        "sent, but nobody is there to read it. Nothing happens until one of "
        "them starts work again. Then they take about eighteen minutes to read "
        "it and say yes. Look at the waiting counter: nearly all of that time "
        "was spent waiting for somebody to be at work, and very little of it "
        "waiting for them to answer. The broken disk drive stays broken the "
        "whole time. The working hours used here are made up for this page; "
        "they are not a setting in Dell's software."
    ),
    expert=(
        "Request met uncovered hours. Response clock runs only in coverage "
        "(estimate); wait is mostly coverage, 18 min of it reply. Not a Policy "
        "Manager setting."
    ),
)

_EXPIRED = L(
    standard=(
        "Nobody answered inside the pending timeout set on the policy, so "
        "Policy Manager denies the request by itself and writes an audit log "
        "entry, as Dell's User's Guide describes. No tunnel is opened and no "
        "session happens; the engineer has to ask again. The timeout length is "
        "the one chosen on this page: no default was found in Dell's guide. "
        "Sessions opened reads zero, and the control has held by refusing."
    ),
    novice=(
        "Each rule can have a time limit for answering. Nobody answered within "
        "it, so Policy Manager says no on its own and writes that down in its "
        "record. Dell's guide describes this. No connection is made for the "
        "engineer and no remote work happens; they have to ask again. How long "
        "the limit is was chosen on this page, because we found no standard "
        "value from Dell. Nothing was opened without permission: the door "
        "stayed shut because nobody came to open it."
    ),
    expert=(
        "Pending timeout lapsed: auto-deny plus audit entry (Dell). No tunnel. "
        "Timeout value is the reader's; no published default found."
    ),
)

_CLOSED_LATE = L(
    standard=(
        "The engineer ends the session, the tunnel is torn down and the case "
        "closes. The audit trail holds the alert, the collection, the request, "
        "the approval and the session. Inbound firewall ports opened: zero. "
        "Sessions without policy approval: zero. What changed from the trace's "
        "usual telling is only the time: the approval waited for somebody to "
        "be on duty, and everything after it moved later by the same amount."
    ),
    novice=(
        "The engineer finishes, the connection is closed and Dell closes the "
        "case. The company's record shows every step. Dell started no "
        "connection into the company, and nothing was done without permission. "
        "The only difference from the usual version of this story is how long "
        "it took: the permission waited for somebody to be at work, and every "
        "step after it happened later by the same amount."
    ),
    expert=(
        "Closed and audited. Inbound 0, unapproved 0. Only the clock differs: "
        "approval waited for coverage and later steps shifted with it."
    ),
)

_CLOSED_REFUSED = L(
    standard=(
        "The replacement drive is fitted and the case closes without a remote "
        "session. The audit trail holds the alert, the collection, the request "
        "and the automatic denial. The fault was still reported and the part "
        "still came: only the session was lost. Inbound firewall ports opened "
        "and sessions without policy approval both read zero."
    ),
    novice=(
        "A new drive is put in and Dell closes the case, although the engineer "
        "never connected. The company's record shows the alert, the collected "
        "information, the request and the automatic no. The problem was still "
        "reported to Dell and the part still arrived; the only thing missed "
        "was the remote visit. Dell started no connection into the company."
    ),
    expert=(
        "Part fitted, case closed, no session. Audit holds the auto-deny. "
        "Inbound 0, unapproved 0."
    ),
)


def reply_minutes() -> int:
    """The twin's own reply time: the wait on the trace's approval step."""
    (wait,) = [s["wait"] for s in engine._steps() if s["wait"]]
    return wait


def simulate_request(coverage_id: str = DEFAULT_COVERAGE,
                     request_at: str = DEFAULT_REQUEST_AT,
                     timeout_min: int | None = None) -> list[SupportState]:
    """The same fault, with the request made at ``request_at`` and approved
    under ``coverage_id``. Only the approval's wait changes, and the clock of
    the steps after it; if a timeout lapses first, the session never opens."""
    coverage = COVERAGES[coverage_id]
    reply = reply_minutes()
    wait = math.ceil(wait_minutes(parse_request_at(request_at), coverage, reply))
    steps = engine._steps()
    i = next(k for k, s in enumerate(steps) if s["wait"])
    approval = steps[i]
    closed = steps[-1]

    if timeout_min is not None and wait > timeout_min:
        denial = dict(
            approval,
            label="Timed out — Policy Manager denies the request",
            description=_EXPIRED,
            active_regions=["policy-manager", "gw-policy", "gw-audit"],
            flows=["policy-poll"],
            events=["deny"],
            wait=timeout_min,
            minute=approval["minute"] + timeout_min - reply,
        )
        end = dict(
            closed,
            label="Closed — no session, drive replaced, refusal on record",
            description=_CLOSED_REFUSED,
            events=[],
            minute=max(closed["minute"], denial["minute"] + 1440),
        )
        return engine.run(steps[:i] + [denial, end])

    delta = wait - reply
    if delta:
        steps[i] = dict(approval, description=_GAP, wait=wait, minute=approval["minute"] + delta)
        for k in range(i + 1, len(steps)):
            steps[k] = dict(steps[k], minute=steps[k]["minute"] + delta)
        steps[-1]["description"] = _CLOSED_LATE
    return engine.run(steps)
