"""The narrated tour of a Secure Connect Gateway deployment: pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats
that move a camera across the map of the customer's site, the gateway, the
firewall and Dell's backend, peel it from the things you could point at to
the software and then to the mechanisms, pin the support trace at the
moments that carry the story, and narrate each one. The frontend player
owns the clock; nothing here knows about time, IO or the web (AST-checked
in ``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``opened-from-the-inside``: a remote session is about
to start, and the connection that carries it is one the gateway dials out.
Every claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``GatewayMap`` is unchanged:

    0  what you could point at: the administrator, the server, the array,
       the firewall, the engineer, the parts warehouse
    1  the software on each side: iDRAC, Policy Manager, the gateway's
       listener, collector, communications manager and proxy, Dell's
       enterprise servers, case creation and portal
    2  the mechanisms: the policy cache, the audit log, the MQTT broker,
       the Global Access Server
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import GatewayMap

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "opened-from-the-inside"

_SURFACE = 0
_SOFTWARE = 1
_MECHANISM = 2

_LAYER_OF_KIND = {
    "admin": _SURFACE, "device": _SURFACE, "firewall": _SURFACE,
    "agent": _SURFACE, "logistics": _SURFACE,
    "policycache": _MECHANISM, "audit": _MECHANISM,
    "broker": _MECHANISM, "relay": _MECHANISM,
}


def layer_map(anatomy: GatewayMap) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {r.id: _LAYER_OF_KIND.get(r.kind, _SOFTWARE) for r in anatomy.regions}


def build_tour(anatomy: GatewayMap) -> Tour:
    """The Secure Connect Gateway tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="inside-and-outside",
            title="A site, a firewall, and Dell",
            script=L(
                novice=(
                    "This is a map of how a company's Dell equipment stays "
                    "in touch with Dell's support team. The tall strip in "
                    "the middle is the company's firewall, the barrier "
                    "between its own network and the internet. Left of it "
                    "is the company: its servers and storage, an "
                    "administrator, and a piece of software called the "
                    "Secure Connect Gateway. Right of it is Dell. Lines "
                    "will cross that strip during this tour. Each time one "
                    "does, ask which side started it. One counter keeps "
                    "score: connections that Dell started into the "
                    "company. It begins at zero."
                ),
                standard=(
                    "A Secure Connect Gateway deployment. Left of the "
                    "narrow strip is the customer's site: monitored "
                    "systems, the administrator, the optional Policy "
                    "Manager and the gateway. The strip is the customer's "
                    "internet firewall. Right of it is Dell's support "
                    "backend. The estate is quiet: the gateway is sending "
                    "heartbeats out on port 443 and holding a subscription "
                    "open on port 8443. The counter to watch is inbound "
                    "connections from Dell, which starts at zero."
                ),
                expert=(
                    "Site left, firewall, Dell right. Idle: 443 heartbeat, "
                    "8443 MQTT subscription. Inbound 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_SURFACE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-alert-stays-inside",
            title="A drive fails, and the alert stays indoors",
            script=L(
                novice=(
                    "A disk drive fails in one of the servers. Inside "
                    "every Dell server is a small second computer, the "
                    "iDRAC, that watches the server's health. It notices "
                    "the failure and tells the gateway. Look at where "
                    "that message travels: from one machine in the "
                    "building to another machine in the building. The "
                    "gateway does accept incoming messages, but only from "
                    "the company's own equipment. The firewall has not "
                    "been involved."
                ),
                standard=(
                    "A drive fails in the PowerEdge server. Its iDRAC, the "
                    "always-on management controller, raises the alert to "
                    "the gateway's listener. This is the gateway's inbound "
                    "side and it is entirely inside the site: a device the "
                    "customer owns connecting to software the customer "
                    "runs. Nothing new has reached the internet firewall."
                ),
                expert="Fault. iDRAC to gateway listener, site-internal. Inbound 0.",
            ),
            camera=frame("server", "idrac", "gw-listener", pad=3.0),
            region_ids=["server", "idrac", "gw-listener"],
            layer_reveal=_SOFTWARE,
            trace_cursor=1,
            duration_ms=24_000,
        ),
        TourStep(
            id="connect-home",
            title="The gateway carries the alert out",
            script=L(
                novice=(
                    "Now the gateway calls Dell. It opens an encrypted "
                    "connection out through the firewall to Dell's "
                    "servers and sends the alert. Before anything is "
                    "sent, each side proves who it is with a digital "
                    "certificate: Dell proves it is Dell, and the gateway "
                    "proves it is the gateway Dell registered for this "
                    "company. The alert left because the gateway carried "
                    "it out. Dell did not come in to collect it. A "
                    "bundle of the server's logs and settings follows the "
                    "same way a few minutes later."
                ),
                standard=(
                    "Connect home. The gateway's communications manager "
                    "sends the alert to Dell's enterprise servers over "
                    "HTTPS on port 443, inside a mutually authenticated "
                    "TLS tunnel it opened itself, and records the "
                    "transfer in its audit log. A collection of system "
                    "state follows on the same path. The firewall rule "
                    "that allows this is an outbound one, to named Dell "
                    "hosts."
                ),
                expert="Alert out on 443 under mTLS, gateway-initiated. Audited.",
            ),
            camera=frame("gw-listener", "gw-comms", "firewall", "enterprise", pad=3.0),
            region_ids=["gw-listener", "gw-comms", "firewall", "enterprise"],
            layer_reveal=_SOFTWARE,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="case-and-part",
            title="A case, and a drive in the post",
            script=L(
                novice=(
                    "On Dell's side, software reads what the gateway sent, "
                    "decides the drive really has failed, and opens a "
                    "support case. For a failed drive it also orders a "
                    "replacement to be sent to the company, using the "
                    "address Dell already has on file. Nobody at the "
                    "company has picked up a phone. The replacement drive "
                    "is the only thing in this story that Dell sends into "
                    "the building, and it arrives in a box."
                ),
                standard=(
                    "Dell's backend analyses the alert and the "
                    "collection, opens a support case and, because the "
                    "fault is a failed drive, triggers a parts dispatch. "
                    "Dell says automatic dispatch depends on the type of "
                    "issue and uses contact details it already holds. All "
                    "of this is on Dell's side of the map."
                ),
                expert="Backend analysis, case, auto-dispatch. Dell-side only.",
            ),
            camera=frame("enterprise", "analysis", "broker", "dispatch", pad=3.0),
            region_ids=["analysis", "dispatch"],
            layer_reveal=_SOFTWARE,
            trace_cursor=5,
            duration_ms=22_000,
        ),
        TourStep(
            id="request-on-a-held-line",
            title="Dell asks, on a line the gateway is holding",
            script=L(
                novice=(
                    "A Dell engineer wants to look at the server "
                    "directly. They sign in to a Dell website, proving "
                    "who they are in two ways, and ask for a session. "
                    "Dell is not able to call the gateway, so how does "
                    "the request get there? Since the start, the gateway "
                    "has kept a line open to a message service at Dell. "
                    "Dell puts the request on that line, and the gateway, "
                    "at the other end of its own call, receives it. A "
                    "request is now inside the company's network and "
                    "nobody outside opened a connection to deliver it. The "
                    "line stays open only because the gateway keeps sending "
                    "a small message along it, so the firewall does not "
                    "forget it."
                ),
                standard=(
                    "A Dell engineer signs in to the remote support "
                    "portal with multi-factor authentication and requests "
                    "a session. The backend publishes the request, with a "
                    "session ID and an assigned relay, over MQTT. The "
                    "gateway connected out to that broker on port 8443 "
                    "and subscribed, so the message is delivered down the "
                    "gateway's own connection. Sessions requested reads "
                    "one; nothing has been opened. The line is held because "
                    "the gateway keeps talking: its keep-alive has to cross "
                    "the firewall more often than the firewall's idle timeout."
                ),
                expert="Session request published down the gateway's 8443 MQTT subscription. Inbound 0. Held while keep-alive < firewall idle timeout.",
            ),
            camera=frame("gw-comms", "firewall", "broker", "portal", "engineer", pad=3.0),
            region_ids=["engineer", "portal", "broker", "firewall", "gw-comms"],
            layer_reveal=_MECHANISM,
            trace_cursor=6,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-customer-decides",
            title="The customer's rule, and a person",
            script=L(
                novice=(
                    "The gateway does not act on the request. It checks "
                    "the company's own rule book, which lives in a "
                    "separate program called Policy Manager; the gateway "
                    "keeps a copy. The rule here says to ask a person "
                    "every time, so the administrator gets an email, "
                    "reads who is asking and why, and clicks accept. In "
                    "this telling that took eighteen minutes. That wait "
                    "is the real price of keeping the decision, and it is "
                    "the longest moment in the story. Policy Manager is "
                    "optional: a company without it gets a record of "
                    "each session and is not asked first."
                ),
                standard=(
                    "The gateway checks its cached Policy Manager rule: "
                    "ask for approval. Policy Manager emails the "
                    "administrator, who accepts in its web interface 18 "
                    "minutes later (illustrative). This is the trace's "
                    "longest stage, and it is the cost of the control. "
                    "Policy Manager is optional software; without it the "
                    "session would be audited and nobody would be asked."
                ),
                expert="Cached rule: ask. Human approval, 18 min (illustr.). Longest stage. Policy Manager optional.",
            ),
            camera=frame("admin", "policy-manager", "gw-policy", "gw-audit", pad=3.0),
            region_ids=["admin", "policy-manager", "gw-policy"],
            layer_reveal=_MECHANISM,
            trace_cursor=8,
            duration_ms=30_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer (spec 29).
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The customer has said yes, so a Dell engineer may now work on "
                        "the server from a distance. A connection has to be made through "
                        "the customer's firewall, the barrier between its network and the "
                        "internet. Who do you think makes that connection?"
                    ),
                    standard=(
                        "The session is approved. Something now has to connect the "
                        "engineer to the device across the customer's firewall. Who opens "
                        "that connection?"
                    ),
                    expert=(
                        "Approved session: who initiates across the firewall?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Dell's server connects in to the gateway, through an opening the "
                            "firewall makes for sessions that were approved"
                        ),
                        standard=(
                            "Dell's relay connects in to the gateway, through a rule the "
                            "firewall opens for approved sessions"
                        ),
                        expert=(
                            "Relay connects inbound on a session rule"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "The gateway connects out to a relay server at Dell, and the "
                            "engineer joins it there"
                        ),
                        standard=(
                            "The gateway connects out to Dell's relay, and the engineer meets "
                            "it there"
                        ),
                        expert=(
                            "Gateway dials out to the GAS; engineer joins there"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "The engineer's computer connects straight to the server, using a "
                            "password that works for one session"
                        ),
                        standard=(
                            "The engineer's machine connects directly to the device with a "
                            "one-time credential"
                        ),
                        expert=(
                            "Engineer connects direct with a one-time credential"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The gateway makes the connection, going outward on port 443 to "
                        "the relay server Dell named, and gives the session's ID. The "
                        "engineer's computer connects to the same server with the same "
                        "ID, and the server joins the two. Dell states that the gateway "
                        "always starts the connection and that Dell's systems can never "
                        "start one going in. The count of connections coming in from Dell "
                        "stays at zero."
                    ),
                    standard=(
                        "The gateway's remote access proxy opens a mutually authenticated "
                        "WebSocket out to the assigned Global Access Server on port 443, "
                        "quoting the session ID. The engineer connects to the same server "
                        "with the same ID and the server joins them. Dell states the "
                        "connection is always initiated by the gateway; inbound "
                        "connections from Dell reads zero."
                    ),
                    expert=(
                        "Gateway opens an mTLS WebSocket out to the assigned GAS on 443 "
                        "with the session ID; the engineer joins there. Always "
                        "gateway-initiated; inbound from Dell: zero."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Every connection is opened from the inside",
            script=L(
                novice=(
                    "This is the moment the map was drawn for. With the "
                    "approval given, the gateway makes a new call out "
                    "through the firewall, to a relay server at Dell that "
                    "the request named, and quotes a one-time session "
                    "number. The engineer's computer calls the same relay "
                    "with the same number, and the relay joins the two "
                    "calls, like two people dialling in to one conference "
                    "line. The engineer and the gateway are connected, "
                    "and neither accepted a call from the other. Dell "
                    "states that its servers can never open a connection "
                    "to the gateway. Inbound connections from Dell reads "
                    "zero."
                ),
                standard=(
                    "The gateway's remote access proxy opens a mutually "
                    "authenticated WebSocket connection out to the "
                    "assigned Global Access Server on port 443, quoting "
                    "the session ID. The engineer's machine connects to "
                    "the same server with the same ID, and the server "
                    "joins them. Dell states that the connection is "
                    "always initiated by the gateway and that the backend "
                    "can never initiate an inbound connection to it. "
                    "Inbound connections from Dell reads zero. Sessions "
                    "opened is one, sessions approved was already one, so "
                    "sessions without policy approval is zero too."
                ),
                expert=(
                    "Gateway dials GAS on 443 (mTLS WebSocket, session "
                    "ID); engineer joins the same GAS. Gateway-initiated "
                    "by construction, per Dell. Inbound 0, unapproved 0."
                ),
            ),
            camera=frame("gw-remote", "firewall", "gas", "engineer", pad=3.0),
            region_ids=["gw-remote", "firewall", "gas", "engineer"],
            layer_reveal=_MECHANISM,
            trace_cursor=9,
            duration_ms=36_000,
        ),
        TourStep(
            id="one-device-one-pipe",
            title="One engineer, one pipe, one device",
            script=L(
                novice=(
                    "The engineer works on the server. Everything they "
                    "send travels down the tunnel to the gateway, and the "
                    "gateway passes it on to that one server and nowhere "
                    "else. The engineer is not loose on the company's "
                    "network. They are at the far end of a single pipe, "
                    "and the company's own gateway holds the near end and "
                    "keeps a record. A Dell employee is working on a "
                    "machine inside the building, and the count of "
                    "connections started from outside is still zero."
                ),
                standard=(
                    "The session runs. The gateway unwraps what arrives "
                    "from the relay and forwards it to one address and "
                    "port, the device named in the request, and that last "
                    "hop is opened by the gateway inside the site. The "
                    "engineer's reach is one device through one proxy. "
                    "Two outbound connections are open and none is "
                    "inbound."
                ),
                expert="Session live; gateway forwards to one device. Outbound 2, inbound 0.",
            ),
            camera=frame("idrac", "server", "gw-remote", "firewall", "gas", "engineer", pad=2.0),
            region_ids=["engineer", "gas", "gw-remote", "idrac", "server"],
            layer_reveal=_MECHANISM,
            trace_cursor=10,
            duration_ms=26_000,
        ),
        TourStep(
            id="on-the-record",
            title="Closed, and on the record",
            script=L(
                novice=(
                    "The engineer finishes and the tunnel is gone. Next "
                    "day the new drive is fitted and Dell closes the "
                    "case. The administrator reads the gateway's log: the "
                    "alert, the bundle of information, the request, the "
                    "approval, the session. Everything that crossed the "
                    "firewall was started from inside, by the gateway, to "
                    "two port numbers. Nothing was started by Dell. The "
                    "price was eighteen minutes waiting for a person, "
                    "and, before any of this, persuading a network team "
                    "to let the gateway call out at all."
                ),
                standard=(
                    "Session ended, tunnel torn down, drive fitted, case "
                    "closed. The audit view shows the alert, the "
                    "collection, the request, the approval and the "
                    "session. Totals: outbound ports used, 443 and 8443; "
                    "inbound firewall ports opened, zero; sessions "
                    "without policy approval, zero. The costs were an "
                    "18-minute wait for a person and an outbound firewall "
                    "rule that Dell's own FAQ says can take days to "
                    "months to agree."
                ),
                expert="Closed and audited. Out: 443, 8443. Inbound 0. Cost: approval wait, firewall change.",
            ),
            camera=whole_map(anatomy),
            region_ids=["gw-audit", "admin"],
            layer_reveal=_SURFACE,
            trace_cursor=11,
            duration_ms=24_000,
        ),
    ]

    return Tour(
        id="secure-connect-gateway-tour",
        title="One failed drive, and who is allowed to call whom",
        intro=L(
            novice=(
                "A guided walk through one hardware fault, from the alert "
                "to the closed case, narrated beat by beat. Sit back and "
                "watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through one fault handled over Secure "
                "Connect Gateway. Watch it play, or pause and explore; "
                "Resume tour brings the camera back."
            ),
            expert="Narrated fault-to-close trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: GatewayMap) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
