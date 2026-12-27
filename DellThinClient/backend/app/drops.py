"""What a link drop costs, against the broker's three timers (DCI-184).

Pure and seeded. An outage of ``D`` seconds lands in one of four bands:

- ``hold``   D <= t1: session reliability keeps the window; no sign-in.
- ``auto``   D <= t1 + t2: the client signs back in by itself.
- ``signin`` longer than that: the user signs in again by hand.
- ``lost``   D > t1 + t3: the broker has logged the disconnected session off,
  and unsaved work goes with it.

The logoff timer counts from the moment the session is marked disconnected,
which is when the hold ends, so the boundary is ``t1 + t3`` and not ``t3``.
Where no logoff is configured there is no ``lost`` band at all.

Outage lengths are lognormal. Its median and spread are estimates, chosen so
that most drops are Wi-Fi roams of seconds and a few are minutes; no site's
drops were measured.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, replace

#: Outage-length distribution (estimates).
MEDIAN_S = 6.0
SIGMA_LN = 1.6
#: Pause added by an automatic reconnect, and by signing in by hand (estimates).
RECONNECT_S = 8.0
SIGNIN_S = 35.0

BANDS = ("hold", "auto", "signin", "lost")

_CITRIX_HOLD_URL = "https://docs.citrix.com/en-us/citrix-virtual-apps-desktops/policies/reference/ica-policy-settings/session-reliability-policy-settings.html"
_CITRIX_ACR_URL = "https://docs.citrix.com/en-us/citrix-virtual-apps-desktops/policies/reference/ica-policy-settings/auto-client-reconnect-policy-settings.html"
_CITRIX_LIMITS_URL = "https://docs.citrix.com/en-us/citrix-virtual-apps-desktops/policies/reference/ica-policy-settings/session-limits-policy-settings.html"
_AVD_URL = "https://learn.microsoft.com/en-us/azure/virtual-desktop/fast-reconnect"
_RDS_URL = "https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2008-R2-and-2008/ee791886%28v=ws.10%29"


@dataclass(frozen=True)
class Timer:
    value_s: float | None  # None: never
    status: str  # "read" | "to-confirm" | "estimate"
    source: str
    url: str | None = None


@dataclass(frozen=True)
class BrokerTimers:
    id: str
    broker: str
    hold: Timer
    auto: Timer
    logoff: Timer

    @property
    def hold_s(self) -> float:
        return self.hold.value_s or 0.0

    @property
    def auto_reconnect_s(self) -> float:
        return self.auto.value_s or 0.0

    @property
    def logoff_s(self) -> float | None:
        return self.logoff.value_s


_HOLD_CITRIX = Timer(
    180.0, "read",
    "Citrix, Session reliability policy settings: timeout 180 seconds by default (read 2026-12-11)",
    _CITRIX_HOLD_URL,
)
_AUTO_CITRIX = Timer(
    120.0, "read",
    "Citrix, Auto client reconnect policy settings: timeout 120 seconds by default "
    "(read 2026-12-11). Citrix's Sessions page also says the desktop client keeps "
    "retrying for five minutes",
    _CITRIX_ACR_URL,
)

#: The policy the trace and the worked figures use: Citrix's two reconnect
#: defaults, and a one-hour logoff that is an estimate of what an
#: administrator might set, not any vendor's default.
WORKED = BrokerTimers(
    "worked",
    "Citrix defaults with a one-hour logoff",
    _HOLD_CITRIX,
    _AUTO_CITRIX,
    Timer(3600.0, "estimate", "A logoff policy an administrator might set. Not a vendor default"),
)

BROKERS: tuple[BrokerTimers, ...] = (
    WORKED,
    BrokerTimers(
        "citrix",
        "Citrix, as shipped",
        _HOLD_CITRIX,
        _AUTO_CITRIX,
        Timer(
            None, "read",
            "Citrix, Session limits policy settings: by default disconnected sessions are not "
            "logged off; if the timer is turned on its default is 1,440 minutes (read 2026-12-11)",
            _CITRIX_LIMITS_URL,
        ),
    ),
    BrokerTimers(
        "avd",
        "Microsoft Azure Virtual Desktop",
        Timer(
            30.0, "read",
            "Microsoft Learn, Session Auto-Reconnect: retries for about 30 seconds, then asks "
            "the user to retry or cancel. A newer mode that waits instead is rolling out "
            "(read 2026-12-11)",
            _AVD_URL,
        ),
        Timer(
            0.0, "to-confirm",
            "No second automatic window was found. Whether the retry prompt needs a sign-in "
            "is not stated on the page read",
        ),
        Timer(
            None, "to-confirm",
            "Microsoft Learn, Session Time Limits (Windows Server 2008 R2): disconnected "
            "sessions are kept for an unlimited time by default. That it holds for Azure "
            "Virtual Desktop and Windows 365 today was not confirmed",
            _RDS_URL,
        ),
    ),
    BrokerTimers(
        "horizon",
        "Omnissa Horizon",
        Timer(180.0, "to-confirm", "Placeholder copied from the Citrix row. Omnissa's pages refused the read"),
        Timer(120.0, "to-confirm", "Placeholder copied from the Citrix row. Omnissa's pages refused the read"),
        Timer(
            None, "to-confirm",
            "Horizon has a pool setting, Automatically logoff after disconnect (immediately, "
            "never, or after a time). Its default was not read",
        ),
    ),
)

BROKER_BY_ID = {b.id: b for b in BROKERS}


def with_hold(t: BrokerTimers, hold_s: float) -> BrokerTimers:
    """The same policy with another hold timer: the reader's slider."""
    if hold_s == t.hold_s:
        return t
    return replace(t, hold=Timer(hold_s, "estimate", "Set by the reader"))


def classify(outage_s: float, t: BrokerTimers) -> str:
    if outage_s <= t.hold_s:
        return "hold"
    if t.logoff_s is not None and outage_s > t.hold_s + t.logoff_s:
        return "lost"
    if outage_s <= t.hold_s + t.auto_reconnect_s:
        return "auto"
    return "signin"


def _cdf(x: float, median_s: float, sigma_ln: float) -> float:
    if x <= 0:
        return 0.0
    return 0.5 * (1 + math.erf(math.log(x / median_s) / (sigma_ln * math.sqrt(2))))


def band_shares(median_s: float, sigma_ln: float, t: BrokerTimers) -> dict[str, float]:
    """The share of drops in each band, from the lognormal CDF."""
    held = _cdf(t.hold_s, median_s, sigma_ln)
    lost_from = math.inf if t.logoff_s is None else t.hold_s + t.logoff_s
    below_lost = 1.0 if t.logoff_s is None else _cdf(lost_from, median_s, sigma_ln)
    reconnected = _cdf(min(t.hold_s + t.auto_reconnect_s, lost_from), median_s, sigma_ln)
    return {
        "hold": held,
        "auto": reconnected - held,
        "signin": below_lost - reconnected,
        "lost": 1.0 - below_lost,
    }


def mean_outage(median_s: float, sigma_ln: float) -> float:
    return median_s * math.exp(sigma_ln**2 / 2)


def expected_pause(
    median_s: float, sigma_ln: float, t: BrokerTimers,
    reconnect_s: float = RECONNECT_S, signin_s: float = SIGNIN_S,
) -> float:
    """Mean seconds paused per drop: the outage, plus what getting back costs."""
    s = band_shares(median_s, sigma_ln, t)
    return mean_outage(median_s, sigma_ln) + reconnect_s * s["auto"] + signin_s * (s["signin"] + s["lost"])


@dataclass(frozen=True)
class DropStats:
    n: int
    shares: dict[str, float]
    mean_outage_s: float
    mean_pause_s: float


def simulate(
    n: int, seed: int, median_s: float, sigma_ln: float, t: BrokerTimers,
    reconnect_s: float = RECONNECT_S, signin_s: float = SIGNIN_S,
) -> DropStats:
    """``n`` seeded drops, to check the closed form against."""
    rng = random.Random(seed)
    mu = math.log(median_s)
    counts = dict.fromkeys(BANDS, 0)
    outage = pause = 0.0
    for _ in range(n):
        d = rng.lognormvariate(mu, sigma_ln)
        band = classify(d, t)
        counts[band] += 1
        outage += d
        pause += d + {"hold": 0.0, "auto": reconnect_s}.get(band, signin_s)
    return DropStats(n, {k: v / n for k, v in counts.items()}, outage / n, pause / n)


def density(median_s: float, sigma_ln: float, s: float) -> float:
    """Density per natural-log unit of time, which is what a log ruler shows."""
    z = math.log(s / median_s) / sigma_ln
    return math.exp(-z * z / 2) / (sigma_ln * math.sqrt(2 * math.pi))
