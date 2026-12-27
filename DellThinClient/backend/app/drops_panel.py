"""The ``/api/drops`` answer: every broker at every slider stop, with prose.

The sliders are stepped, so the whole grid travels in one response and the
page does no arithmetic of its own."""

from __future__ import annotations

from . import drops as D
from .engine import simulate
from .leveling import L
from .models import (
    DensityPoint,
    DropBroker,
    DropCase,
    DropDensity,
    DropsResponse,
    DropTimer,
)

HOLD_STOPS = (15.0, 30.0, 60.0, 180.0, 600.0)
MEDIAN_STOPS = (2.0, 6.0, 20.0, 60.0)
_DENSITY_AT = tuple(round(10 ** (i / 10), 4) for i in range(41))  # 1 s to 10,000 s

CONDITION = L(
    standard=(
        "A drop costs time and keeps the work, as long as it ends before the broker logs the "
        "disconnected session off. Past that point the unsaved keystrokes are gone. Whether "
        "that point exists, and where it is, is a policy setting somebody chose."
    ),
    novice=(
        "When the network comes back, your work is still there, with one condition. The service "
        "that keeps your desktop (the broker) can be told to close a desktop that has been "
        "cut off for too long. If it does, whatever you had not saved is gone. An "
        "administrator decides whether that happens and after how long."
    ),
    expert="Work survives iff the outage ends before hold + disconnected-session logoff. Policy, not protocol.",
)

ILLUSTRATION = L(
    standard=(
        "The outage lengths are an illustration: a lognormal spread with a median you can move. "
        "Every site's drops differ, and none were measured here. The average barely moves with "
        "the timers; what they decide is the rare long drop."
    ),
    novice=(
        "Nobody measured how long your network drops last, so this picture makes a reasonable "
        "guess: most are a few seconds, a very few are minutes. Move the sliders to try your "
        "own. The timers hardly change the average wait. They change what happens on the rare "
        "long one."
    ),
    expert="Lognormal outage length, estimated parameters. Timers move the tail, not the mean.",
)

_NOTES = {
    "worked": L(
        standard="The policy the session trace is classified against. Its logoff hour is an estimate.",
        novice="The example policy used for the recording above. The one-hour limit in it is our own guess.",
        expert="Trace policy; t3 = 3,600 s is an estimate.",
    ),
    "citrix": L(
        standard="With Citrix's defaults left alone there is no logoff, so no drop is long enough to lose work.",
        novice="If nobody changes Citrix's settings, a cut-off desktop is simply kept, however long the cut lasts.",
        expert="Default: disconnected-session timer off. No lost band.",
    ),
    "avd": L(
        standard=(
            "The first window is far shorter than Citrix's, and after it the user is asked what to do. "
            "Windows 365 is assumed to behave the same way; that was not checked."
        ),
        novice=(
            "Microsoft's client keeps trying on its own for about half a minute and then asks you "
            "whether to try again. Your desktop keeps running meanwhile. We assume Windows 365 is "
            "the same, but did not check."
        ),
        expert="About 30 s retry, then a prompt. Windows 365 parity assumed, unchecked.",
    ),
    "horizon": L(
        standard="Horizon's own figures were not read. The two reconnect numbers are placeholders, drawn hatched.",
        novice="We could not read Omnissa's pages, so the striped numbers here are stand-ins and not Omnissa's.",
        expert="Unread. Hatched values are Citrix placeholders.",
    ),
}

_LABELS = {
    "worked": {"hold": "window kept", "auto": "signs back in by itself", "signin": "sign in by hand", "lost": "logged off, unsaved work lost"},
    "citrix": {"hold": "session reliability holds the window", "auto": "auto client reconnect", "signin": "sign in by hand", "lost": "logged off, unsaved work lost"},
    "avd": {"hold": "reconnecting, screen frozen", "auto": "second automatic window", "signin": "prompted to retry or cancel", "lost": "session ended, unsaved work lost"},
    "horizon": {"hold": "reconnect (placeholder)", "auto": "automatic sign-back (placeholder)", "signin": "sign in by hand", "lost": "logged off, unsaved work lost"},
}


def _timer(t: D.Timer) -> DropTimer:
    return DropTimer(value_s=t.value_s, status=t.status, source=t.source, url=t.url)


def build() -> DropsResponse:
    cases = []
    holds = sorted(set(HOLD_STOPS))
    for broker in D.BROKERS:
        for hold in holds:
            timers = D.with_hold(broker, hold)
            for median in MEDIAN_STOPS:
                s = D.band_shares(median, D.SIGMA_LN, timers)
                cases.append(
                    DropCase(
                        broker=broker.id, hold_s=hold, median_s=median,
                        hold_share=round(s["hold"], 8), auto_share=round(s["auto"], 8),
                        signin_share=round(s["signin"], 8), lost_share=round(s["lost"], 8),
                        mean_outage_s=round(D.mean_outage(median, D.SIGMA_LN), 3),
                        mean_pause_s=round(D.expected_pause(median, D.SIGMA_LN, timers), 3),
                    )
                )
    return DropsResponse(
        brokers=[
            DropBroker(
                id=b.id, name=b.broker, hold=_timer(b.hold), auto_reconnect=_timer(b.auto),
                logoff=_timer(b.logoff), band_labels=_LABELS[b.id], note=_NOTES[b.id],
            )
            for b in D.BROKERS
        ],
        cases=cases,
        hold_stops_s=holds,
        median_stops_s=list(MEDIAN_STOPS),
        densities=[
            DropDensity(
                median_s=m,
                points=[DensityPoint(s=x, d=round(D.density(m, D.SIGMA_LN, x), 5)) for x in _DENSITY_AT],
            )
            for m in MEDIAN_STOPS
        ],
        sigma_ln=D.SIGMA_LN,
        reconnect_s=D.RECONNECT_S,
        signin_s=D.SIGNIN_S,
        trace_outage_s=float(simulate()[-1].work_paused_seconds),
        default_median_s=D.MEDIAN_S,
        condition=CONDITION,
        illustration=ILLUSTRATION,
    )


DROPS = build()
