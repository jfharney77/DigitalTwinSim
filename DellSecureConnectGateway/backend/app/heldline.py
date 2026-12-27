"""What keeps the gateway's held line held (DCI-349).

The trace keeps one flow open on every step (``engine.STANDING_FLOWS``): the
MQTT connection the gateway opened to Dell's broker on port 8443. A session
request arrives on it. A stateful firewall or NAT in the customer's path
remembers a connection only while packets cross it; after its idle timeout it
forgets the connection. This module asks what that does to a request from Dell.

Everything here about the gateway is an **estimate**. Dell's Secure Connect
Gateway pages returned HTTP 403 on 2026-12-19, and nothing the twin already
cites states a keep-alive, a heartbeat interval or a reconnect time. What was
read on 2026-12-19:

* MQTT 3.1.1 and 5.0 (OASIS): the client must send a control packet within
  each Keep Alive period, a PINGREQ if it has nothing else; a client that gets
  no PINGRESP "within a reasonable amount of time" should close the
  connection; the server closes it after one and a half Keep Alive periods of
  silence.
* Azure Load Balancer: idle timeout default 4 minutes. Azure NAT Gateway: TCP
  idle timeout 4 to 120 minutes, default 4; the flow is dropped silently and a
  reset is sent only when traffic is next seen on it.
* AWS NAT gateway: a connection idle for 350 seconds or more times out, and
  the NAT gateway returns an RST to a resource behind it that tries to go on.
* Google Cloud NAT: TCP Established Connection Idle Timeout default 1,200 s.
* RFC 5382 REQ-5: a NAT's established-connection idle timeout "MUST NOT be
  less than 2 hours 4 minutes". The three cloud defaults above are all shorter.

Not read: an enterprise firewall's default. Palo Alto's page returned 404 and
Cisco's 403, so the one-hour preset is carried as "quoted, not re-read".

The model covers two cases of a line that went idle too long. In the silent
case the gateway's next keep-alive gets no answer and it waits ``D`` before it
gives up. In the reset case (what AWS and Azure document for their NAT
gateways) the firewall answers that keep-alive with a reset and ``D`` is zero.

Pure: no IO, no clock, no sampling.
"""

from __future__ import annotations

from twinkit.models import CamelModel

from .leveling import L

# --- the gateway's side: estimates, none published by Dell ----------------------

#: Seconds between the gateway's keep-alive packets (estimate; choices offered).
KEEPALIVE_CHOICES_S = (60, 300, 900)
DEFAULT_KEEPALIVE_S = 60
#: Seconds the gateway waits for the missing PINGRESP before it closes
#: (estimate; MQTT says only "a reasonable amount of time").
DETECT_S = 30
#: Seconds to reconnect: TCP, TLS with certificates both ways, subscribe (estimate).
RECONNECT_S = 3
#: Seconds between heartbeats in the polling comparison (estimate).
HEARTBEAT_S = 300

MQTT_311_URL = "https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html"
MQTT_5_URL = "https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html"
AZURE_LB_URL = "https://learn.microsoft.com/en-us/azure/load-balancer/load-balancer-tcp-idle-timeout"
AZURE_NAT_URL = "https://learn.microsoft.com/en-us/azure/nat-gateway/nat-gateway-resource"
AWS_NAT_URL = "https://docs.aws.amazon.com/vpc/latest/userguide/nat-gateway-troubleshooting.html"
GCP_NAT_URL = "https://cloud.google.com/nat/docs/tune-nat-configuration"
RFC_5382_URL = "https://www.rfc-editor.org/rfc/rfc5382.txt"


class Firewall(CamelModel):
    """One idle-timeout preset: whose default it is and how it was checked."""

    id: str
    name: str
    idle_s: int
    #: True when the vendor's page was read on 2026-12-19.
    confirmed: bool
    #: True when the vendor documents a reset to the next packet from inside.
    resets: bool
    source: str
    url: str = ""


FIREWALLS: dict[str, Firewall] = {
    f.id: f
    for f in (
        Firewall(
            id="azure", name="Azure load balancer or NAT gateway, default", idle_s=240,
            confirmed=True, resets=True, url=AZURE_NAT_URL,
            source=(
                "Microsoft, read 2026-12-19: default 4 minutes; the NAT gateway "
                "drops the flow silently and resets when traffic is next seen on it"
            ),
        ),
        Firewall(
            id="aws", name="AWS NAT gateway", idle_s=350,
            confirmed=True, resets=True, url=AWS_NAT_URL,
            source=(
                "AWS, read 2026-12-19: idle for 350 seconds or more times out; "
                "an RST goes to a resource behind it that tries to continue"
            ),
        ),
        Firewall(
            id="gcp", name="Google Cloud NAT, default", idle_s=1200,
            confirmed=True, resets=False, url=GCP_NAT_URL,
            source=(
                "Google, read 2026-12-19: TCP Established Connection Idle "
                "Timeout default 1,200 seconds; no reset behaviour stated there"
            ),
        ),
        Firewall(
            id="enterprise", name="Enterprise firewall, one-hour TCP timeout", idle_s=3600,
            confirmed=False, resets=False,
            source=(
                "Quoted, not re-read: a commonly cited default. Palo Alto's page "
                "returned 404 and Cisco's 403 on 2026-12-19"
            ),
        ),
    )
}
DEFAULT_FIREWALL = "azure"


# --- the model -------------------------------------------------------------------

def held(k: float, t: float) -> bool:
    """True when the keep-alive resets the firewall's timer before it runs out."""
    return k < t


def cycle_s(k: float, d: float, r: float) -> float:
    """One round of an idle-killed line: keep-alive, give up, reconnect."""
    return k + d + r


def worst_wait(k: float, t: float, d: float = DETECT_S, r: float = RECONNECT_S) -> float:
    """Seconds a request waits if it lands the moment the firewall forgets."""
    return 0.0 if held(k, t) else cycle_s(k, d, r) - t


def dead_share(k: float, t: float, d: float = DETECT_S, r: float = RECONNECT_S) -> float:
    """Share of requests, arriving at a uniformly random moment, that land on
    a line the firewall has already forgotten."""
    return worst_wait(k, t, d, r) / cycle_s(k, d, r)


def mean_wait(k: float, t: float, d: float = DETECT_S, r: float = RECONNECT_S) -> float:
    """Mean wait over every request, the ones delivered at once included."""
    return dead_share(k, t, d, r) * worst_wait(k, t, d, r) / 2


def poll_wait(h: float = HEARTBEAT_S) -> tuple[float, float]:
    """(mean, worst) wait when a request is queued for the next heartbeat."""
    return h / 2, float(h)


# --- what is served --------------------------------------------------------------

class Wait(CamelModel):
    """The three numbers for one way of noticing the dead line."""

    detect_s: int
    dead_share: float
    mean_wait_s: float
    worst_wait_s: float


class HeldLineRow(CamelModel):
    keepalive_s: int
    firewall: str
    idle_s: int
    held: bool
    #: The gateway's keep-alive goes unanswered and it waits ``DETECT_S``.
    silent: Wait
    #: The firewall answers that keep-alive with a reset: no wait to notice.
    reset: Wait


class Polling(CamelModel):
    heartbeat_s: int
    mean_wait_s: float
    worst_wait_s: float


class HeldLineSource(CamelModel):
    label: str
    url: str


class HeldLineResponse(CamelModel):
    rows: list[HeldLineRow]
    chosen: HeldLineRow
    keepalives: list[int]
    firewalls: list[Firewall]
    detect_s: int
    reconnect_s: int
    polling: Polling
    #: One sentence, for the read-out: why port 443 does not help.
    per_connection: str
    notes: list[str]
    sources: list[HeldLineSource]


def _wait(k: int, t: int, d: int) -> Wait:
    return Wait(
        detect_s=d,
        dead_share=round(dead_share(k, t, d), 4),
        mean_wait_s=round(mean_wait(k, t, d), 1),
        worst_wait_s=worst_wait(k, t, d),
    )


def row(keepalive_s: int, firewall_id: str) -> HeldLineRow:
    fw = FIREWALLS[firewall_id]
    return HeldLineRow(
        keepalive_s=keepalive_s, firewall=fw.id, idle_s=fw.idle_s,
        held=held(keepalive_s, fw.idle_s),
        silent=_wait(keepalive_s, fw.idle_s, DETECT_S),
        reset=_wait(keepalive_s, fw.idle_s, 0),
    )


PER_CONNECTION = L(
    standard=(
        "Traffic on port 443 does not keep the 8443 line alive: a stateful "
        "firewall keeps one timer per connection, and these are two connections."
    ),
    novice=(
        "The gateway also talks to Dell on a second connection, on port 443, "
        "to send alerts and heartbeats. That does not help here. The firewall "
        "keeps a separate timer for each connection, so a busy port 443 does "
        "nothing for the quiet line on port 8443."
    ),
    plain=(
        "The gateway's other connection, on port 443, does not help. The "
        "firewall times each connection on its own, so traffic on 443 does not "
        "keep the 8443 line alive."
    ),
    technical=(
        "443 traffic does not keep the 8443 line alive: firewall state is per "
        "connection (addresses and ports at both ends), one idle timer each."
    ),
    expert="State is per connection: 443 traffic does not refresh the 8443 flow.",
)

NOTES = [
    L(
        standard=(
            "Every figure about the gateway here is an estimate. Dell publishes "
            "no keep-alive, heartbeat or reconnect time for Secure Connect "
            "Gateway that this twin has read, and Dell's pages could not be "
            "opened on 2026-12-19. The firewall timeouts are each vendor's "
            "documented default except the one-hour enterprise figure, which is "
            "quoted and was not re-read."
        ),
        novice=(
            "The numbers about the gateway on this panel are our own estimates. "
            "A keep-alive is a tiny message a program sends just to show it is "
            "still there. Dell does not say, anywhere this twin has read, how "
            "often the gateway sends one, how often it sends a heartbeat or how "
            "long it takes to reconnect, and Dell's pages would not open on 19 "
            "December 2026. The firewall time limits are different: each comes "
            "from that company's own page, except the one-hour figure for an "
            "office firewall, which we are quoting without having re-read it."
        ),
        plain=(
            "The gateway's numbers here are estimates. Dell does not publish "
            "how often the gateway sends a keep-alive or a heartbeat, or how "
            "long a reconnect takes, in anything this twin has read. The "
            "firewall time limits come from each vendor's page, except the "
            "one-hour enterprise figure, which was not re-read."
        ),
        technical=(
            "Keep-alive, PINGRESP wait (30 s), reconnect (3 s) and heartbeat "
            "(300 s) are estimates; Dell publishes none that this twin has "
            "read (Dell pages 403 on 2026-12-19). Idle timeouts are vendor "
            "defaults read that day, except 3,600 s (quoted, not re-read)."
        ),
        expert="K, D = 30 s, R = 3 s, H = 300 s: estimates. T: vendor defaults; 3,600 s not re-read.",
    ),
    L(
        standard=(
            "The model covers a line killed by idleness and nothing else. If "
            "the keep-alive is shorter than the firewall's timeout, the timer "
            "never runs out. If it is not, the line is dead from the timeout "
            "until the gateway's next keep-alive fails and it has reconnected. "
            "Some firewalls answer that keep-alive with a reset, as AWS and "
            "Azure document for their NAT gateways, and then the gateway "
            "learns at once; the read-out shows both cases. A TCP keep-alive "
            "set on the gateway's operating system, separate from MQTT's, "
            "could also hold the line."
        ),
        novice=(
            "This panel looks at one way the line can fail: nothing crossed "
            "the firewall for too long, so the firewall forgot the line. If "
            "the gateway sends its keep-alive more often than the firewall's "
            "time limit, the firewall never forgets. If it sends it less "
            "often, the line is dead from the moment the limit runs out until "
            "the gateway notices and connects again. Some firewalls tell the "
            "gateway straight away, by replying with a message called a "
            "reset; Amazon and Microsoft say their cloud firewalls do. Others "
            "stay silent and the gateway has to wait before it gives up. The "
            "panel shows both. The gateway's operating system can also send "
            "its own keep-alives, which would hold the line too."
        ),
        plain=(
            "The model covers one failure: the line went quiet for longer "
            "than the firewall's limit. A keep-alive shorter than the limit "
            "prevents it. Otherwise the line is dead from the limit until the "
            "gateway's next keep-alive fails and it reconnects. A firewall "
            "that replies with a reset (AWS and Azure say their NAT gateways "
            "do) tells the gateway at once; a silent one makes it wait. Both "
            "are shown. An operating-system TCP keep-alive could also hold "
            "the line."
        ),
        technical=(
            "Idle kill only. K < T: never idle. K >= T: dead from T to "
            "K + D + R each cycle; share (K + D + R - T) / (K + D + R), worst "
            "wait K + D + R - T, mean share x worst / 2. D = 0 where the "
            "firewall resets the next packet (AWS and Azure NAT gateways, per "
            "their documentation). TCP keep-alive is not modelled."
        ),
        expert="q = (K + D + R - T) / (K + D + R) for K >= T, else 0. D = 0 on reset. Idle kill only.",
    ),
    L(
        standard=(
            "Whether a request sent to a dead line survives depends on Dell's "
            "broker, and that is not public. If the broker keeps the gateway's "
            "session and the message is sent at a quality of service that "
            "asks for an acknowledgement, the request is delivered after the "
            "reconnect and the waits shown apply. If not, it is lost and Dell "
            "has to send it again, and the wait is Dell's resend interval, "
            "which is unpublished. The read-out assumes the first case and "
            "says so."
        ),
        novice=(
            "What happens to a request Dell sends while the line is dead? It "
            "depends on Dell's message service, and Dell has not said how it "
            "is set up. One possibility is that the service keeps the message "
            "and hands it over as soon as the gateway connects again. Then "
            "the waits on this panel are right. The other possibility is that "
            "the message is simply lost, and Dell has to send it again later. "
            "Then the wait is however long Dell takes to try again, which we "
            "do not know. The panel assumes the message is kept."
        ),
        plain=(
            "A request sent to a dead line is either kept or lost, and which "
            "depends on Dell's broker, which is not public. If the broker "
            "keeps the session, the request arrives after the reconnect and "
            "the waits shown apply. If not, Dell must resend and the wait is "
            "Dell's resend interval, which is unpublished. The read-out "
            "assumes the request is kept."
        ),
        technical=(
            "Persistent session and QoS 1 or 2: delivered after reconnect, "
            "waits as shown (assumed). Clean session or QoS 0: lost; the wait "
            "becomes Dell's resend interval (unpublished). Broker "
            "configuration is not public."
        ),
        expert="Waits assume a persistent session, QoS >= 1. Otherwise lost; resend interval unpublished.",
    ),
    L(
        standard=(
            "For comparison, Dell's older security paper describes a request "
            "queued until the gateway's next heartbeat collects it. With a "
            "heartbeat every 300 seconds (an estimate) every request waits "
            "150 seconds on average and up to 300. Polling does not depend on "
            "the firewall's memory. A held line delivers at once and is only "
            "as reliable as its keep-alive is short."
        ),
        novice=(
            "There is an older way to do this, which a Dell security paper "
            "describes: Dell keeps the request and the gateway picks it up "
            "the next time it checks in. If the gateway checks in every five "
            "minutes (our estimate), a request waits two and a half minutes "
            "on average and five at worst, every time. That way never depends "
            "on what the firewall remembers. The held line is faster, since a "
            "request arrives straight away, but only while the gateway keeps "
            "talking often enough."
        ),
        plain=(
            "The older design in Dell's security paper holds a request until "
            "the gateway's next heartbeat. At one heartbeat every 300 seconds "
            "(an estimate) every request waits 150 seconds on average, 300 at "
            "worst. It does not depend on the firewall. A held line is "
            "immediate, but only if the keep-alive is shorter than the "
            "firewall's limit."
        ),
        technical=(
            "Polling (Dell's older paper): wait uniform on [0, H]; H = 300 s "
            "(estimate) gives mean 150 s, worst 300 s, independent of "
            "firewall state. Held line: 0 while K < T."
        ),
        expert="Polling: mean H/2, worst H; H = 300 s (estimate). Held line: 0 iff K < T.",
    ),
]

SOURCES = [
    HeldLineSource(label="OASIS: MQTT 3.1.1, section 3.1.2.10 Keep Alive (PINGREQ, the reasonable wait for PINGRESP, one and a half periods)", url=MQTT_311_URL),
    HeldLineSource(label="OASIS: MQTT 5.0, section 3.1.2.10 Keep Alive (the same rules, and Server Keep Alive)", url=MQTT_5_URL),
    HeldLineSource(label="Microsoft: Azure Load Balancer TCP idle timeout (default 4 minutes)", url=AZURE_LB_URL),
    HeldLineSource(label="Microsoft: Azure NAT Gateway (TCP idle timeout 4 to 120 minutes; silent drop, reset on next traffic)", url=AZURE_NAT_URL),
    HeldLineSource(label="AWS: NAT gateway troubleshooting (connection drops after 350 seconds idle; RST to the instance)", url=AWS_NAT_URL),
    HeldLineSource(label="Google: Cloud NAT timeouts (TCP established idle timeout default 1,200 seconds)", url=GCP_NAT_URL),
    HeldLineSource(label="RFC 5382, REQ-5 (a NAT's established idle timeout must not be less than 2 hours 4 minutes)", url=RFC_5382_URL),
]


def heldline_response(keepalive_s: int = DEFAULT_KEEPALIVE_S,
                      firewall_id: str = DEFAULT_FIREWALL) -> HeldLineResponse:
    mean, worst = poll_wait()
    return HeldLineResponse(
        rows=[row(k, f) for k in KEEPALIVE_CHOICES_S for f in FIREWALLS],
        chosen=row(keepalive_s, firewall_id),
        keepalives=list(KEEPALIVE_CHOICES_S),
        firewalls=list(FIREWALLS.values()),
        detect_s=DETECT_S,
        reconnect_s=RECONNECT_S,
        polling=Polling(heartbeat_s=HEARTBEAT_S, mean_wait_s=mean, worst_wait_s=worst),
        per_connection=PER_CONNECTION,
        notes=list(NOTES),
        sources=SOURCES,
    )
