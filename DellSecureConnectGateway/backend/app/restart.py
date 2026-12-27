"""A drive fails while the gateway is restarting (scenario
``drive-fails-during-gateway-restart``).

Pure, like ``engine.py``. The alert's first hop, iDRAC to gateway, is inside
the site and depends on how the alert is sent:

* ``trap``: an SNMP trap is one UDP datagram with no acknowledgement. If the
  gateway is not listening, it is gone.
* ``redfish``: iDRAC retries a failed Redfish event delivery. Dell's
  documented defaults are 3 retries, 30 seconds apart, so the gateway must be
  listening again within 90 seconds.

``outage_s`` is how long the gateway stays unreachable after the drive fails.
Sent and resolved happen on one step, so ``alerts_sent`` equals
``alerts_received`` plus ``alerts_lost`` on every step.

Estimates, not Dell figures: the restart (10 minutes, the drive failing 2
minutes in), each attempt failing at once, the alert being dropped after the
last retry, and the time to the next periodic collection (half of a 30-day
month). Dell documents a monthly periodic collection and says analysing a
collection can open a case; it does not say this one would, so the lost
branch ends with no case.
"""

from __future__ import annotations

from .engine import _steps, run
from .leveling import L
from .models import RestartState, ScenarioInfo, SourceLink
from .viz import RESTART_VIZ as VIZ  # noqa: F401  (re-exported for main.py)

SCENARIO_ID = "drive-fails-during-gateway-restart"
TRANSPORTS = ("trap", "redfish")
DEFAULT_TRANSPORT = "trap"

#: iDRAC.RedfishEventing defaults (Dell).
RETRY_ATTEMPTS = 3
RETRY_INTERVAL_S = 30
RETRY_WINDOW_S = RETRY_ATTEMPTS * RETRY_INTERVAL_S

RESTART_S = 600  # estimate
FAILS_INTO_RESTART_S = 120  # estimate
_FAILS_INTO_MIN = FAILS_INTO_RESTART_S // 60
DEFAULT_OUTAGE_S = RESTART_S - FAILS_INTO_RESTART_S
MAX_OUTAGE_S = 86400
#: Half of a 30-day month, in minutes: estimate.
NEXT_COLLECTION_MIN = 15 * 24 * 60
#: The clock: the gateway goes down at minute 1, the drive fails at minute 3.
RESTART_MIN = 1
FAULT_MIN = RESTART_MIN + _FAILS_INTO_MIN


def delivered_after_s(transport: str, outage_s: int) -> int | None:
    """Seconds after the fault at which the alert lands, or None if lost."""
    if outage_s <= 0:
        return 0
    if transport == "trap":
        return None
    attempt = -(-outage_s // RETRY_INTERVAL_S)  # first retry that finds it up
    return attempt * RETRY_INTERVAL_S if attempt <= RETRY_ATTEMPTS else None


def _minutes(seconds: int) -> int:
    return -(-seconds // 60)


def _restart_step() -> dict:
    return dict(
        phase="watch",
        label="Gateway restarts for an update — nothing is listening",
        description=L(
            novice=(
                "The gateway is a piece of software on a machine, and software "
                "gets updated. It restarts, and for a few minutes it is not "
                "there: it sends nothing to Dell, and nothing inside the "
                "company can hand it a message. The Dell equipment carries on "
                "working and does not know the gateway has gone quiet. This "
                "company runs one gateway, so there is no second one to take "
                "the message."
            ),
            plain=(
                "The gateway restarts for an update. While it is down it has "
                "no connection to Dell, and its alert listener inside the site "
                "is closed. The servers and storage keep running. There is one "
                "gateway, so nothing stands in for it."
            ),
            standard=(
                "The one gateway restarts for an update. The communications "
                "manager drops its subscription to Dell, and the alert "
                "listener, the inbound side inside the site, is closed. The "
                "event queue Dell describes covers a lost network from the "
                "gateway to Dell. It does nothing for a message that never "
                "reaches the gateway."
            ),
            technical=(
                "Gateway restart. MQTT subscription dropped, SNMP and Redfish "
                "listeners closed. The gateway-side event queue (Dell) starts "
                "after receipt. One appliance."
            ),
            expert="Gateway down: no listener, no subscription.",
        ),
        active_regions=["server", "array"],
        flows=[], events=[], audited=0, alerts=0, sent_mb=0.0, wait=0,
        case="none", part="none", minute=RESTART_MIN, cost=2, gateway_down=True,
    )


def _send_step(transport: str, after: int | None) -> dict:
    if transport == "trap":
        label = "Drive fails — the SNMP trap is sent once, and nothing hears it"
        text = L(
            novice=(
                "A drive fails. The server's small management computer, the "
                "iDRAC, sends a short notice called an SNMP trap. It is like a "
                "postcard with no receipt: it is sent once, nobody confirms it "
                "arrived, and nobody sends it again. The gateway is off, so "
                "the notice is simply gone. The server does not know that."
            ),
            plain=(
                "A drive fails and iDRAC sends an SNMP trap: a single UDP "
                "message with no acknowledgement. The gateway is down, so the "
                "trap is dropped and nothing sends it again."
            ),
            standard=(
                "A drive fails and iDRAC raises an SNMP trap. A trap is one "
                "UDP datagram: the receiver does not acknowledge it, so the "
                "sender has nothing to retry on. The listener is closed and "
                "the alert is lost. Any overlap with the outage does this, "
                "however short."
            ),
            technical=(
                "SNMP trap to UDP 162, unacknowledged. Listener closed: "
                "dropped, no retransmission. alertsLost = 1."
            ),
            expert="Trap dropped. No ack, no retry.",
        )
    elif after is None:
        label = "Drive fails — every Redfish delivery attempt fails"
        text = L(
            novice=(
                "A drive fails. The server sends its notice as a Redfish "
                "event, which is a message that expects an answer. No answer "
                f"comes, so it tries again: {RETRY_ATTEMPTS} more times, "
                f"{RETRY_INTERVAL_S} seconds apart. The gateway is still off "
                f"after {RETRY_WINDOW_S} seconds, and the server stops "
                "trying. The notice is lost, just more slowly."
            ),
            plain=(
                "A drive fails and iDRAC sends a Redfish event. Delivery "
                f"fails, so it retries {RETRY_ATTEMPTS} times at "
                f"{RETRY_INTERVAL_S}-second intervals. The gateway is still "
                f"down at {RETRY_WINDOW_S} seconds, and the event is lost."
            ),
            standard=(
                "A drive fails and iDRAC sends a Redfish event over HTTPS. "
                "The delivery fails and is retried: Dell's defaults are "
                f"{RETRY_ATTEMPTS} attempts, {RETRY_INTERVAL_S} seconds apart, "
                f"a window of {RETRY_WINDOW_S} seconds. The gateway is out "
                "for longer than that. This twin assumes the event is then "
                "dropped."
            ),
            technical=(
                f"Redfish POST plus DeliveryRetryAttempts = {RETRY_ATTEMPTS} "
                f"at DeliveryRetryIntervalInSeconds = {RETRY_INTERVAL_S}. "
                f"Outage exceeds {RETRY_WINDOW_S} s: exhausted, assumed "
                "dropped. alertsLost = 1."
            ),
            expert=f"Retries exhausted at {RETRY_WINDOW_S} s. Lost.",
        )
    else:
        label = f"Drive fails — a Redfish retry lands {after} seconds later"
        text = L(
            novice=(
                "A drive fails. The server sends its notice as a Redfish "
                "event, a message that expects an answer. The first try gets "
                "none because the gateway is off. The server waits and tries "
                f"again, and {after} seconds after the failure the gateway is "
                "back and takes it. Nothing was lost, only delayed."
            ),
            plain=(
                "A drive fails and iDRAC sends a Redfish event. The first "
                "delivery fails, iDRAC retries, and the retry "
                f"{after} seconds later reaches the restarted gateway."
            ),
            standard=(
                "A drive fails and iDRAC sends a Redfish event over HTTPS. "
                "The first delivery fails. Dell's defaults retry it "
                f"{RETRY_ATTEMPTS} times, {RETRY_INTERVAL_S} seconds apart, "
                f"and the attempt {after} seconds after the fault finds the "
                "listener open. The outage fitted inside the "
                f"{RETRY_WINDOW_S}-second window."
            ),
            technical=(
                f"Redfish POST retried ({RETRY_ATTEMPTS} x "
                f"{RETRY_INTERVAL_S} s). Delivered at t+{after} s. "
                "alertsReceived = 1."
            ),
            expert=f"Delivered on retry at {after} s.",
        )
    lost = after is None
    return dict(
        phase="alert", label=label, description=text,
        active_regions=["server", "idrac"] + ([] if lost else ["gw-listener"]),
        flows=["alert-in"], events=[], audited=0, alerts=0, sent_mb=0.0, wait=0,
        case="none", part="none",
        minute=FAULT_MIN + _minutes(
            after if after is not None
            else (0 if transport == "trap" else RETRY_WINDOW_S)
        ),
        cost=3, gateway_down=lost,
    )


def _back_step(outage_s: int, sent_minute: int) -> dict:
    return dict(
        phase="alert",
        label="Gateway is back — and no alert arrives",
        description=L(
            novice=(
                "The gateway finishes restarting and calls Dell again. "
                "Everything looks healthy, and as far as the gateway knows it "
                "is: it was never told about the drive. The server is running "
                "with one drive fewer to spare, and neither Dell nor the "
                "gateway has heard of it. A person looking at the server's own "
                "screen or its warning light would see it."
            ),
            plain=(
                "The gateway returns and reconnects to Dell. It never received "
                "the alert, so it has nothing to forward and no case is "
                "opened. The server runs degraded until something else "
                "reports the drive."
            ),
            standard=(
                "The gateway returns and re-subscribes. From its side nothing "
                "happened: it holds no alert, so its queue has nothing in it "
                "and Dell receives only the heartbeat. The server is running "
                "degraded and unreported. The iDRAC log still records the "
                "failed drive, so a person who looks, or another alert "
                "destination such as email, would find it."
            ),
            technical=(
                "Listeners and subscription restored. No alert held, nothing "
                "queued, no case. Fault remains in the iDRAC log."
            ),
            expert="Gateway healthy, unaware. No case.",
        ),
        active_regions=["gw-listener", "gw-comms", "firewall", "enterprise"],
        flows=["telemetry-out"], events=[], audited=0, alerts=0, sent_mb=0.0,
        wait=0, case="none", part="none",
        # Never the same minute as the last retry.
        minute=max(FAULT_MIN + _minutes(outage_s), sent_minute + 1), cost=2,
    )


def _collection_step() -> dict:
    days = NEXT_COLLECTION_MIN // (24 * 60)
    return dict(
        phase="forward",
        label=f"Next periodic collection — about {days} days on (estimate)",
        description=L(
            novice=(
                "Once a month the gateway gathers a fresh report from each "
                "machine and sends it to Dell, whether or not anything is "
                f"wrong. Here that is about {days} days away, which is a "
                "guess. This is the next chance for Dell to notice the drive. "
                "Dell says a report can lead to a support case. It does not "
                "say this one would, so this story does not pretend a case is "
                "opened. If none is, the drive waits for a person to see it."
            ),
            plain=(
                f"About {days} days later (an estimate) the gateway's monthly "
                "periodic collection reads the server and sends the result to "
                "Dell. It may lead to a case; Dell's material does not say it "
                "would for this drive. Otherwise a person has to notice."
            ),
            standard=(
                "Dell says the gateway runs a periodic collection on a set day "
                "each month, and that analysing a collection can open a case. "
                f"The next one is taken to be {days} days off (estimate). "
                "Whether it raises a case for a drive whose alert was lost is "
                "not documented, so none is shown. Until it does, or a person "
                "notices, the server stays degraded and unreported."
            ),
            technical=(
                "Monthly periodic collection (Dell), t+"
                f"{days} d estimate. Case from collection: possible per Dell, "
                "not confirmed for a lost alert. caseStatus = none."
            ),
            expert=f"Monthly collection at ~{days} d (est.). Case unconfirmed.",
        ),
        active_regions=[
            "idrac", "gw-collector", "gw-comms", "gw-audit", "firewall", "enterprise",
        ],
        flows=["collect", "telemetry-out"], events=[], audited=1, alerts=0,
        sent_mb=12.0, wait=0, case="none", part="none",
        minute=FAULT_MIN + NEXT_COLLECTION_MIN, cost=3,
    )


def simulate_restart(
    transport: str = DEFAULT_TRANSPORT, outage_s: int = DEFAULT_OUTAGE_S
) -> list[RestartState]:
    """The fault's life when the gateway is restarting as the drive fails."""
    if transport not in TRANSPORTS:
        raise ValueError(f"unknown transport {transport!r}")
    if outage_s < 1:
        raise ValueError("outage_s must be at least 1")
    after = delivered_after_s(transport, outage_s)
    usual = _steps()
    steps = [usual[0], _restart_step(), _send_step(transport, after)]
    # (received, lost, minutes degraded with no report at Dell) per step.
    ledger: list[tuple[int, int, float]] = [(0, 0, 0.0), (0, 0, 0.0)]
    if after is None:
        steps += [_back_step(outage_s, steps[-1]["minute"]), _collection_step()]
        waited = 0 if transport == "trap" else RETRY_WINDOW_S
        ledger += [
            (0, 1, waited / 60),
            (0, 1, max(outage_s, waited) / 60),
            (0, 1, float(NEXT_COLLECTION_MIN)),
        ]
    else:
        # From here it is the usual telling, shifted by the delay.
        forward, collection, case = usual[2], usual[3], usual[4]
        sent_min = FAULT_MIN + _minutes(after)
        steps += [
            dict(forward, minute=sent_min + 1),
            dict(collection, minute=sent_min + 5),
            dict(case, minute=sent_min + 8),
        ]
        at_dell = after / 60 + 1  # one minute to forward, as in the usual trace
        ledger += [(1, 0, after / 60)] + [(1, 0, at_dell)] * 3
    return [
        RestartState(
            **base.model_dump(),
            alerts_sent=received + lost,
            alerts_received=received,
            alerts_lost=lost,
            minutes_degraded_unreported=round(unreported, 2),
            gateway_restarting=bool(step.get("gateway_down")),
        )
        for base, step, (received, lost, unreported) in zip(run(steps), steps, ledger)
    ]


INTRO_TITLE = "A drive fails while the gateway is restarting"
INTRO = L(
    novice=(
        "The story so far assumes the gateway is there to hear about a fault. "
        "Here it is in the middle of restarting after an update. Whether Dell "
        "ever hears about the drive depends on how the server sends its "
        "notice: one kind is sent once and forgotten, the other is tried again "
        "for a short while. Choose the kind, and how long the gateway stays "
        "away."
    ),
    plain=(
        "The gateway is restarting when a drive fails. An SNMP trap is sent "
        "once; a Redfish event is retried for a short time. Pick the sending "
        "method and the length of the outage and follow the alert."
    ),
    standard=(
        "The gateway's event queue protects the hop to Dell. This is the hop "
        "before it, iDRAC to gateway, while the gateway restarts. An SNMP "
        "trap is not acknowledged and is not resent. A Redfish event is "
        f"retried, by default for {RETRY_WINDOW_S} seconds. Inbound "
        "connections from Dell stays zero either way."
    ),
    technical=(
        "First-hop loss during a gateway restart. Trap: unacknowledged UDP. "
        f"Redfish: {RETRY_ATTEMPTS} retries at {RETRY_INTERVAL_S} s."
    ),
    expert="First hop, gateway down: trap vs Redfish retry.",
)

SCENARIOS = [
    ScenarioInfo(
        id=SCENARIO_ID,
        name="A drive fails while the gateway restarts",
        summary=L(
            standard=(
                "The one gateway is restarting for an update when a drive "
                "fails. Whether the alert survives depends on how it was sent."
            ),
            plain=(
                "A drive fails while the gateway restarts. The sending method "
                "decides whether the alert gets through."
            ),
        ),
        fault_step_note=L(
            novice=(
                "The two kinds of notice are not equal. An SNMP trap is sent "
                "once and never checked; a Redfish event is tried again if "
                "nobody answers. It matters when the gateway is not there."
            ),
            plain=(
                "An SNMP trap is sent once. A Redfish event is retried if the "
                "gateway does not answer."
            ),
            standard=(
                "The two transports differ when the gateway is away: an SNMP "
                "trap is sent once with no acknowledgement, while a failed "
                "Redfish event delivery is retried, by default "
                f"{RETRY_ATTEMPTS} times {RETRY_INTERVAL_S} seconds apart."
            ),
            technical=(
                "Trap: unacknowledged UDP. Redfish: retried "
                f"{RETRY_ATTEMPTS} x {RETRY_INTERVAL_S} s by default."
            ),
            expert="Trap: fire and forget. Redfish: retried.",
        ),
        hero_metric="alerts lost",
        basis=(
            "Dell: Redfish delivery retries (3 attempts, 30 s apart, by "
            "default); a monthly periodic collection that can open a case. "
            "Estimates: the 10-minute restart, the event being dropped after "
            "the last retry, and 15 days to the next collection. No Dell "
            "document found says iDRAC can send acknowledged SNMP informs, so "
            "there is no third transport."
        ),
        sources=[
            SourceLink(
                label="Dell: iDRAC Redfish API, Alerts (delivery retry attempts and interval)",
                url="https://developer.dell.com/apis/2978/versions/5.xx/docs/1Eventing.md",
            ),
            SourceLink(
                label="Dell: Support cases and telemetry collections in Secure Connect Gateway (video page)",
                url="https://www.dell.com/support/contents/en-ec/videos/videoplayer/support-cases-and-telemetry-collections-in-secure-connect-gateway/6281589623001",
            ),
        ],
    )
]
