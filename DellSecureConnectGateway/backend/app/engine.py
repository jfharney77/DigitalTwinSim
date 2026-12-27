"""Pure trace engine for the Dell Secure Connect Gateway twin.

``simulate()`` returns the deterministic trace of one hardware fault's life:
a quiet estate, a drive failing in a PowerEdge server, the alert reaching
the gateway inside the site, the gateway sending it and a collection out to
Dell, a case, a parts dispatch, a Dell engineer's request for a remote
session, the customer's policy and a person deciding, the gateway dialling
out to a relay, the session, and the audited close. Same purity rule as
every twin in this repo: no FastAPI, no IO, no timers, no randomness. The
frontend owns the playback clock.

The one idea is ``inbound_connections_from_dell``: zero on every step. It is
not a constant. Each step names the flows in use, by id, from the map's own
flow list, and :func:`connection_ledger` classifies each one by which side
of the customer's firewall opened it. A flow whose source is on Dell's side
and whose target is on the customer's counts as inbound. None of the map's
flows is one, and ``tests/test_engine.py`` checks both halves: connections
really do cross (they are counted as outbound), and a flow drawn the other
way really would move the counter.

The second counter, ``sessions_without_policy_approval``, is the same kind
of thing: each step declares session events, and :func:`run` counts a
session opened without a prior approval. It is zero here because the trace
assumes Policy Manager with an ask-for-approval rule. Policy Manager is
optional; without it Dell's own documents say the session is audited, not
asked about.

The honest cost is the wait for a person. The approval step holds the
unique longest dwell and is the only step that adds to
``approval_wait_minutes``. Durations and sizes are illustrative.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .leveling import L
from .models import Flow, SupportState

#: Zones on the customer's side of the customer's firewall.
CUSTOMER_ZONES = ("site", "gateway")
#: The zone on the far side.
DELL_ZONE = "dell"

#: The gateway's standing subscription to Dell's MQTT broker. Open on every
#: step: it is how a message reaches a gateway nobody is allowed to call.
STANDING_FLOWS = ["mqtt-out"]

ZONE_OF: dict[str, str] = {r.id: r.zone for r in ANATOMY.regions}
FLOWS: dict[str, Flow] = {f.id: f for f in ANATOMY.flows}


def direction(flow: Flow, zone_of: dict[str, str] | None = None) -> str:
    """``outbound``, ``inbound`` or ``internal``, from who opens the flow.

    Outbound: opened on the customer's side, accepted on Dell's. Inbound:
    opened on Dell's side, accepted on the customer's. Everything else stays
    on one side of the firewall.
    """
    zones = ZONE_OF if zone_of is None else zone_of
    src, dst = zones[flow.source], zones[flow.target]
    if src in CUSTOMER_ZONES and dst == DELL_ZONE:
        return "outbound"
    if src == DELL_ZONE and dst in CUSTOMER_ZONES:
        return "inbound"
    return "internal"


def connection_ledger(
    flows: list[Flow], zone_of: dict[str, str] | None = None
) -> dict[str, list[Flow]]:
    """Sort the flows in use into outbound, inbound and internal."""
    ledger: dict[str, list[Flow]] = {"outbound": [], "inbound": [], "internal": []}
    for flow in flows:
        ledger[direction(flow, zone_of)].append(flow)
    return ledger


def _steps() -> list[dict]:
    """The fault's life as a list of moments, before the ledgers run."""
    return [
        dict(
            phase="watch",
            label="Watching — heartbeats go out, nothing comes in",
            description=L(
                novice=(
                    "Nothing is wrong yet. The company's Dell machines are "
                    "running, and the Secure Connect Gateway, a piece of "
                    "software inside the company's own network, is keeping "
                    "in touch with Dell. Look at how it does that. Every so "
                    "often it places a call out to Dell to say the machines "
                    "are alive and to hand over routine health readings. It "
                    "also keeps one line open to a Dell message service, so "
                    "that Dell has a way to leave it a message. Both of "
                    "those were started by the gateway. The counter to "
                    "watch is the number of connections Dell has started "
                    "into the company's network. It reads zero now, and the "
                    "claim this story tests is that it reads zero at every "
                    "step, including the one where a Dell engineer is "
                    "working on a server."
                ),
                plain=(
                    "A quiet estate. The storage array and the server "
                    "report to the gateway inside the site. The gateway "
                    "sends heartbeats and routine system data out to Dell "
                    "over HTTPS on port 443, and keeps a second outbound "
                    "connection open to Dell's message broker on port 8443 "
                    "so that Dell can leave it messages. Both connections "
                    "were opened by the gateway. Inbound connections from "
                    "Dell reads zero, and the trace that follows tests "
                    "whether it stays there."
                ),
                standard=(
                    "Steady state. Devices report to the gateway inside the "
                    "site; the storage array uses HTTPS on port 9443. The "
                    "gateway's communications manager sends heartbeat "
                    "polling and routine telemetry to Dell's enterprise "
                    "servers over HTTPS on port 443, and holds a standing "
                    "MQTT-over-TLS connection to Dell's broker on port "
                    "8443. Both are mutually authenticated with the "
                    "certificate Dell issued to this gateway when it was "
                    "registered, and both were opened from inside. Two "
                    "outbound connections are in use and none is inbound. "
                    "That count is computed from the map: each connection "
                    "in use is classified by which side of the firewall "
                    "opened it. The rest of the trace is a test of whether "
                    "the inbound count ever moves."
                ),
                technical=(
                    "Steady state. Array to gateway on 9443 (HTTPS). "
                    "Gateway to enterprise servers on 443 (HTTPS, mTLS): "
                    "heartbeat and telemetry. Gateway to broker on 8443 "
                    "(MQTT over TLS): standing subscription. "
                    "outboundConnectionsOpen = 2, "
                    "inboundConnectionsFromDell = 0, both from the "
                    "initiator ledger."
                ),
                expert=(
                    "Idle. 443 heartbeat + 8443 MQTT subscription, both "
                    "gateway-initiated. Inbound 0."
                ),
            ),
            active_regions=["array", "gw-listener", "gw-comms", "firewall", "enterprise", "broker"],
            flows=["array-in", "telemetry-out"],
            events=[], audited=0, alerts=0, sent_mb=0.4, wait=0,
            case="none", part="none", minute=0, cost=1,
        ),
        dict(
            phase="alert",
            label="Drive fails — the server tells the gateway, inside the site",
            description=L(
                novice=(
                    "A disk drive in one of the servers fails. Every Dell "
                    "server has a small second computer inside it, called "
                    "the iDRAC, whose whole job is to watch the server's "
                    "health. It notices the failed drive and sends an alert "
                    "to the gateway. This message never leaves the "
                    "building: it goes from one machine on the company's "
                    "network to another. So here is something worth being "
                    "exact about. The gateway does accept incoming "
                    "messages, but only from the company's own machines. "
                    "The barrier this story is about is the one between "
                    "the company and the internet, and nothing has touched "
                    "it yet."
                ),
                plain=(
                    "A drive in the PowerEdge server fails. The iDRAC, the "
                    "server's built-in management controller, detects it "
                    "and sends an alert to the gateway's listener. That "
                    "connection is inside the site, from the customer's "
                    "device to the customer's gateway. The gateway does "
                    "listen, but on the internal network only. Nothing "
                    "new has crossed the internet firewall."
                ),
                standard=(
                    "A drive fails in the PowerEdge server. Its iDRAC, the "
                    "always-on management controller, raises the alert to "
                    "the gateway's listener as an SNMP trap or a Redfish "
                    "event; the port depends on the device and is in "
                    "Dell's support matrix. This is the gateway's inbound "
                    "side, and it is entirely inside the site: a device "
                    "the customer owns, connecting to software the "
                    "customer runs. The claim under test concerns the "
                    "internet firewall, which this alert does not reach. "
                    "The only connection crossing it is still the MQTT "
                    "subscription the gateway holds. The DellIDRAC twin "
                    "shows where this alert comes from."
                ),
                technical=(
                    "Drive fault. iDRAC to gateway listener (SNMP trap or "
                    "Redfish event, device-specific port): site-internal. "
                    "No new firewall crossing; the standing 8443 "
                    "subscription is the only outbound connection. "
                    "Inbound 0."
                ),
                expert="Fault. iDRAC alert to listener, site-internal. Inbound 0.",
            ),
            active_regions=["server", "idrac", "gw-listener"],
            flows=["alert-in"],
            events=[], audited=0, alerts=0, sent_mb=0.0, wait=0,
            case="none", part="none", minute=1, cost=1,
        ),
        dict(
            phase="forward",
            label="Connect home — the gateway sends the alert out on port 443",
            description=L(
                novice=(
                    "The gateway reads the alert and checks it against a "
                    "list from Dell of the alerts that are worth reporting; "
                    "a failed drive is one of them. Then it calls out. It "
                    "opens an encrypted connection through the company's "
                    "firewall to Dell's servers, the same kind of "
                    "connection a browser makes to a bank, and sends the "
                    "alert. Before either side says anything useful, each "
                    "proves who it is with a digital certificate: Dell "
                    "proves it is Dell, and the gateway proves it is the "
                    "particular gateway Dell registered for this company. "
                    "The gateway writes a line in its log saying what it "
                    "sent. The alert left the building because the gateway "
                    "carried it out, not because Dell came in to fetch it."
                ),
                plain=(
                    "The gateway validates the alert against Dell's alert "
                    "policy, compresses it, and sends it to Dell's "
                    "enterprise servers over HTTPS on port 443. The "
                    "connection is opened by the gateway and both ends "
                    "authenticate with certificates (mutual TLS). The "
                    "transfer is recorded in the gateway's audit log. One "
                    "alert has been forwarded, two outbound connections "
                    "are open, and none is inbound."
                ),
                standard=(
                    "Connect home. The gateway checks the alert against "
                    "Dell's alert policy, compresses the event file and "
                    "sends it to Dell's enterprise servers over HTTPS on "
                    "port 443, inside a mutually authenticated TLS tunnel "
                    "it opened itself. Dell's security paper lists this as "
                    "the remote-notification function and says the gateway "
                    "deletes the file from its listener directory once it "
                    "is sent, and queues events if the network is down. "
                    "The transfer is written to the gateway's audit log, "
                    "where the customer can read it. Alerts forwarded "
                    "reads one. The firewall rule that made this possible "
                    "is an outbound one, to named Dell hosts."
                ),
                technical=(
                    "Connect home: alert validated against the alert "
                    "policy, compressed, HTTPS POST to the enterprise "
                    "servers on 443 under mTLS, gateway-initiated. Listener "
                    "copy deleted after send; events queue on network "
                    "failure (Dell). Audited. alertsForwarded = 1, outbound "
                    "2, inbound 0."
                ),
                expert="Alert out on 443, mTLS, gateway-initiated. Audited. Inbound 0.",
            ),
            active_regions=["gw-listener", "gw-comms", "gw-audit", "firewall", "enterprise"],
            flows=["telemetry-out"],
            events=[], audited=1, alerts=1, sent_mb=0.1, wait=0,
            case="none", part="none", minute=2, cost=1,
        ),
        dict(
            phase="forward",
            label="Collection — system state is gathered and sent",
            description=L(
                novice=(
                    "An alert on its own says only that something is "
                    "wrong. To work out what, Dell needs to see the "
                    "server's state: its configuration, its logs, which "
                    "drive, which slot. So the gateway goes and gets it. "
                    "It signs in to the server's management controller "
                    "with a password it keeps for the purpose, gathers a "
                    "bundle of that information, and sends the bundle out "
                    "to Dell the same way it sent the alert. Dell "
                    "publishes a list of exactly what is in such a bundle. "
                    "Notice who did the reaching: the gateway reached into "
                    "the server, inside the building, and then the gateway "
                    "reached out to Dell. Dell reached nowhere."
                ),
                plain=(
                    "The gateway's collection manager signs in to the "
                    "iDRAC with credentials the gateway holds, gathers "
                    "system state (configuration, logs, health data), and "
                    "the gateway sends it to Dell over the same outbound "
                    "HTTPS path. About 12 MB in this twin, which is an "
                    "illustrative size. Dell publishes what a collection "
                    "contains in its Reportable Items documents. The "
                    "transfer is audited."
                ),
                standard=(
                    "The alert triggers a collection. The gateway's "
                    "collection manager connects to the iDRAC, inside the "
                    "site, with credentials from the gateway's store or a "
                    "credential vault, and gathers the system state Dell "
                    "lists in its Reportable Items documents. The "
                    "communications manager uploads it on port 443: about "
                    "12 MB here, an illustrative figure. Dell states that "
                    "the system identifier is the only information about "
                    "the company collected from devices. The direction of "
                    "each hop is the point. The gateway pulls from the "
                    "device and pushes to Dell; the device has no route "
                    "out, and Dell has no route in. This step is slower "
                    "than the alert, so the playback dwells on it."
                ),
                technical=(
                    "Collection: gateway to iDRAC with stored or vaulted "
                    "credentials (site-internal), then upload on 443 under "
                    "mTLS. ~12 MB, illustrative. Contents per Dell's "
                    "Reportable Items. Audited. Device has no outbound "
                    "path; inbound 0."
                ),
                expert="Collection pulled from iDRAC, pushed on 443 (~12 MB, illustr.). Inbound 0.",
            ),
            active_regions=["idrac", "gw-collector", "gw-comms", "gw-audit", "firewall", "enterprise"],
            flows=["collect", "telemetry-out"],
            events=[], audited=1, alerts=0, sent_mb=12.0, wait=0,
            case="none", part="none", minute=6, cost=2,
        ),
        dict(
            phase="case",
            label="Case opened — Dell's backend acts on the alert",
            description=L(
                novice=(
                    "Now the work is on Dell's side. Dell's systems unpack "
                    "what the gateway sent and compare it with years of "
                    "records of how this kind of hardware fails. They "
                    "conclude that the drive really has failed and that "
                    "the server is covered by a support contract, and they "
                    "open a support case: a numbered record that a Dell "
                    "team is now responsible for. Nobody at the company "
                    "picked up a phone. Nothing at all is crossing the "
                    "firewall for this step except the one line the "
                    "gateway keeps open for messages."
                ),
                plain=(
                    "Dell's backend decompresses the alert and the "
                    "collection, analyses them against its incident and "
                    "engineering history, confirms the failure and the "
                    "support entitlement, and opens a case. This happens "
                    "entirely on Dell's side. The only connection across "
                    "the firewall is the gateway's standing subscription."
                ),
                standard=(
                    "Dell's backend unpacks the event and the collection, "
                    "correlates them with its incident and engineering "
                    "data, and opens a support case against the server. "
                    "This is the function Dell markets as automated case "
                    "creation, and it needs a support contract on the "
                    "system. Dell's FAQ limits the predictive form, a case "
                    "opened before the part has failed, to server hard "
                    "drives, backplanes and expanders under ProSupport "
                    "Plus; this trace is the plain form, a drive that has "
                    "already failed. Everything in this step is on the "
                    "right of the map. The OpenManage Enterprise twin's "
                    "Services plugin reaches the same backend for a "
                    "server-only estate; the gateway is the route when the "
                    "estate is mixed."
                ),
                technical=(
                    "Backend: decompress, correlate, entitlement check, "
                    "case created. Dell-side only. Predictive cases are "
                    "limited to server HDD, backplane and expander under "
                    "ProSupport Plus (Dell); this is a reactive case. "
                    "Outbound 1 (the MQTT subscription), inbound 0."
                ),
                expert="Backend analysis, case opened. Dell-side only. Inbound 0.",
            ),
            active_regions=["enterprise", "analysis"],
            flows=["ingest-to-analysis"],
            events=[], audited=0, alerts=0, sent_mb=0.0, wait=0,
            case="open", part="none", minute=9, cost=1,
        ),
        dict(
            phase="dispatch",
            label="Part dispatched — a replacement drive is on its way",
            description=L(
                novice=(
                    "For a failed drive, the case does one more thing "
                    "without being asked: it orders a replacement drive to "
                    "be sent to the company. Dell already has the "
                    "company's address and contact from the support "
                    "contract, so it did not need to collect them from the "
                    "server. A drive in a box, arriving tomorrow at the "
                    "loading dock, is the only thing in this whole story "
                    "that Dell sends into the building."
                ),
                plain=(
                    "Because the fault is a failed drive, the case "
                    "triggers an automatic parts dispatch. Dell uses the "
                    "contact details it already holds for the customer. "
                    "Dell says automatic dispatch depends on the type of "
                    "issue. The replacement drive is the only thing Dell "
                    "sends on site."
                ),
                standard=(
                    "The case triggers an automatic parts dispatch. Dell "
                    "says this happens depending on the type of issue, "
                    "and that it uses contact information already stored "
                    "on Dell's servers, not anything gathered from the "
                    "device. From the customer's side, a fault that "
                    "happened ten minutes ago (an illustrative figure) has "
                    "a case number and a part in transit, and no network "
                    "connection has been accepted from outside. The drive "
                    "itself is the one inbound item, and it arrives by "
                    "courier."
                ),
                technical=(
                    "Auto-dispatch from the case (issue-type dependent, "
                    "per Dell), using contact data Dell already holds. "
                    "partStatus = dispatched at about t+10 min, "
                    "illustrative. Inbound 0."
                ),
                expert="Auto-dispatch. Part in transit. Inbound 0.",
            ),
            active_regions=["analysis", "dispatch"],
            flows=["case-to-dispatch"],
            events=[], audited=0, alerts=0, sent_mb=0.0, wait=0,
            case="open", part="dispatched", minute=10, cost=1,
        ),
        dict(
            phase="request",
            label="Session requested — the message arrives on a line the gateway holds",
            description=L(
                novice=(
                    "A Dell engineer picks up the case and wants to look "
                    "at the server directly. This is the moment a security "
                    "team worries about, so watch closely. The engineer "
                    "signs in to a Dell support website, proving who they "
                    "are in two separate ways, and asks for a session with "
                    "this one server. Dell cannot call the gateway. What "
                    "it can do is leave a message. Remember the line the "
                    "gateway has kept open to Dell's message service since "
                    "the start: Dell puts the request on that line, and "
                    "the gateway, at the other end of its own call, hears "
                    "it. A request has now arrived inside the company's "
                    "network, and still nobody outside has opened a "
                    "connection into it. The counter reads zero."
                ),
                plain=(
                    "A Dell engineer signs in to the remote support portal "
                    "with multi-factor authentication and requests a "
                    "session with the server, quoting its serial number "
                    "and the case. Dell's backend publishes the request to "
                    "its message broker, and it reaches the gateway over "
                    "the MQTT connection the gateway opened on port 8443. "
                    "No connection has been made from Dell to the site; "
                    "the request arrived as a reply on the customer's own "
                    "connection. The gateway records the request."
                ),
                standard=(
                    "A Dell engineer authenticates to the remote support "
                    "portal with multi-factor authentication and requests "
                    "a session. Dell documents what the request carries: "
                    "the engineer's ID, the device's product type and "
                    "serial number, the remote application wanted and, "
                    "optionally, the service request number. The backend "
                    "publishes it to the gateway over MQTT, with a session "
                    "ID and the Global Access Server (GAS) assigned to "
                    "relay it. MQTT is publish-and-subscribe: the gateway "
                    "connected out to the broker on port 8443 and "
                    "subscribed, so the broker can deliver down that "
                    "connection. Dell's older security paper describes the "
                    "same thing as a request queued until the gateway's "
                    "heartbeat collects it. Either way the request reaches "
                    "the site without an inbound connection. Sessions "
                    "requested reads one. Nothing has been opened, and "
                    "nothing will be until the customer's side decides."
                ),
                technical=(
                    "Engineer: MFA at the portal; request (user ID, "
                    "product type, serial, remote application, optional "
                    "SR). Backend publishes over MQTT with session ID and "
                    "assigned GAS; delivered down the gateway's standing "
                    "8443 subscription. sessionsRequested = 1, "
                    "sessionsOpened = 0, inbound 0. Audited."
                ),
                expert="Session request published over the gateway's MQTT subscription. Inbound 0.",
            ),
            active_regions=["engineer", "portal", "broker", "firewall", "gw-comms", "gw-audit"],
            flows=["engineer-to-portal", "portal-to-broker"],
            events=["request"], audited=1, alerts=0, sent_mb=0.0, wait=0,
            case="open", part="dispatched", minute=40, cost=1,
        ),
        dict(
            phase="policy",
            label="Policy check — the gateway consults the customer's rule",
            description=L(
                novice=(
                    "The gateway does not act on the request. It looks up "
                    "the company's rule book first. The company has "
                    "installed a second piece of software, Policy Manager, "
                    "where its own staff wrote down what Dell is allowed "
                    "to do; the gateway keeps a copy of those rules so it "
                    "can decide even if Policy Manager is switched off. "
                    "For this kind of server the rule says: ask a person "
                    "every time. So the gateway passes the request to "
                    "Policy Manager, and Policy Manager sends an email to "
                    "the company's administrator. One thing to be honest "
                    "about: Policy Manager is optional. A company that "
                    "never installs it still gets a record of every "
                    "session, but nobody is asked first."
                ),
                plain=(
                    "Before doing anything, the gateway checks its cached "
                    "copy of the Policy Manager rules. Policy Manager is "
                    "separate software the customer runs, and the rule for "
                    "this device type is ask for approval. The gateway "
                    "refers the request to Policy Manager, which emails "
                    "the customer's administrator. The decision point is "
                    "inside the customer's network. Policy Manager is "
                    "optional: without it, sessions are audited but not "
                    "individually approved."
                ),
                standard=(
                    "The gateway looks up the device and checks the "
                    "request against its cached Policy Manager rules. Dell "
                    "documents that the gateway polls Policy Manager and "
                    "caches the permissions, and that it enforces the "
                    "cache even when Policy Manager is unreachable, so "
                    "the control does not fail open. The rule here is ask "
                    "for approval: Policy Manager, on its own HTTPS "
                    "listener (port 8443 by default, inside the site), "
                    "records the request and emails the designated "
                    "address. Two honest qualifications. Policy Manager is "
                    "optional software, and Dell's own material says "
                    "remote access works without it; in that deployment "
                    "this step does not exist and the session is only "
                    "audited. And it is not available for the Application "
                    "edition, which has no remote support at all. The "
                    "Fort Zero twin's policy decision point is the "
                    "general form of this step."
                ),
                technical=(
                    "Gateway resolves the device from its local "
                    "repository and evaluates the cached Policy Manager "
                    "rule: ask for approval. Policy Manager (HTTPS "
                    "listener, default 8443, site-internal) logs the "
                    "request and emails the approver. Cache is enforced "
                    "when Policy Manager is down (Dell). Optional "
                    "component; Virtual and Container editions only."
                ),
                expert="Cached Policy Manager rule: ask. Request logged, approver emailed. Nothing opened.",
            ),
            active_regions=["gw-policy", "policy-manager", "admin"],
            flows=["policy-poll"],
            events=[], audited=1, alerts=0, sent_mb=0.0, wait=0,
            case="open", part="dispatched", minute=41, cost=2,
        ),
        dict(
            phase="policy",
            label="Approval — a person at the customer says yes",
            description=L(
                novice=(
                    "Now everybody waits for one person. The administrator "
                    "is in a meeting. Eighteen minutes later, in this "
                    "telling, they read the email, open Policy Manager in "
                    "a browser, see who is asking, for which server and "
                    "which case, and click to accept. They could have "
                    "clicked deny, and the story would end here with the "
                    "refusal on record. Those eighteen minutes are the "
                    "real cost of this design. Dell's engineer was ready "
                    "the whole time; the delay is the company choosing to "
                    "keep the decision for itself. A rule of always allow "
                    "would have cost no time and given up the choice. "
                    "That is why this step stays on screen longest."
                ),
                plain=(
                    "The administrator reads the email, opens Policy "
                    "Manager's web interface, reviews the request and "
                    "accepts it, 18 minutes after it was made in this twin "
                    "(illustrative). A denial would end the trace here, "
                    "audited. The wait is the cost of an ask-for-approval "
                    "rule; an always-allow rule removes the wait and the "
                    "decision together. The approval is recorded, and "
                    "sessions approved reads one."
                ),
                standard=(
                    "The customer's administrator opens Policy Manager's "
                    "web interface, reads who is asking for what, and "
                    "accepts. The approval is recorded in Policy Manager's "
                    "audit log, which Dell says cannot be edited. In this "
                    "twin that took 18 minutes, an illustrative figure "
                    "for a person who was doing something else, and it is "
                    "the longest stage of the trace on purpose. This is "
                    "where the design costs something. Dell's engineer was "
                    "authenticated and waiting; a disk was failed "
                    "throughout. An always-allow rule would cut the wait "
                    "to nothing and hand the decision to Dell's process. "
                    "Dell's FAQ notes that Policy Manager's APIs let a "
                    "customer take this decision in their own tooling, "
                    "which is how an organisation shortens the wait "
                    "without giving it up. Sessions approved reads one; "
                    "sessions opened still reads zero."
                ),
                technical=(
                    "Approver accepts in the Policy Manager web interface; "
                    "written to its non-editable audit log. "
                    "approvalWaitMinutes = 18 (illustrative), the unique "
                    "max cycleCost. sessionsApproved = 1, sessionsOpened = "
                    "0. Always-allow removes the wait and the decision; "
                    "the Policy Manager API allows approval from other "
                    "tools."
                ),
                expert="Human approval after 18 min (illustr.). Approved 1, opened 0. Longest stage.",
            ),
            active_regions=["admin", "policy-manager", "gw-policy", "gw-audit"],
            flows=["approve", "policy-poll"],
            events=["approve"], audited=1, alerts=0, sent_mb=0.0, wait=18,
            case="open", part="dispatched", minute=59, cost=6,
        ),
        dict(
            phase="tunnel",
            label="Tunnel — the gateway dials out to the relay Dell named",
            description=L(
                novice=(
                    "With the approval in hand, the gateway makes a new "
                    "call. The request named a meeting point, one of "
                    "Dell's relay servers, and a one-time session number. "
                    "The gateway calls that relay through the company's "
                    "firewall, on the same kind of encrypted connection as "
                    "before, and quotes the number. The Dell engineer's "
                    "computer calls the same relay and quotes the same "
                    "number, and the relay joins the two calls together. "
                    "Think of two people each dialling in to the same "
                    "conference line. The engineer and the gateway are now "
                    "connected, and neither one accepted a call from the "
                    "other. The count of connections Dell started into the "
                    "company's network is still zero."
                ),
                plain=(
                    "Now permitted, the gateway's remote access proxy "
                    "opens a new outbound connection to the Global Access "
                    "Server named in the request, on port 443, quoting the "
                    "session ID. The engineer's machine connects to the "
                    "same server with the same ID, and the server joins "
                    "the two. The result is a tunnel from the engineer to "
                    "the gateway in which both ends dialled out. Dell "
                    "states the backend can never open a connection to the "
                    "gateway. Inbound connections from Dell: zero."
                ),
                standard=(
                    "The gateway's remote access proxy establishes a "
                    "mutually authenticated WebSocket connection to the "
                    "assigned Global Access Server on port 443, presenting "
                    "the session ID. The engineer's machine connects to "
                    "the same GAS with the same ID, and Dell's guide "
                    "describes the result as an end-to-end tunnel between "
                    "the user's machine and the gateway. Dell's security "
                    "paper is unambiguous about direction: the TLS "
                    "connection is always initiated by the gateway, and "
                    "the backend server can never initiate an inbound "
                    "connection to it. On this step the ledger counts two "
                    "outbound connections, the subscription and the "
                    "tunnel, and no inbound one. Sessions opened becomes "
                    "one, and because sessions approved was already one, "
                    "sessions without policy approval stays zero. That "
                    "second counter is a subtraction, not a label."
                ),
                technical=(
                    "Gateway to assigned GAS: mTLS WebSocket on 443 with "
                    "the session ID. Engineer's client joins the same GAS "
                    "with the same ID; GAS splices the two. "
                    "Gateway-initiated by construction (Dell). "
                    "sessionsOpened = 1, sessionsApproved = 1, "
                    "sessionsWithoutPolicyApproval = 0, outbound 2, "
                    "inbound 0. Audited."
                ),
                expert="Gateway dials GAS on 443 (mTLS WebSocket, session ID); engineer joins. Inbound 0.",
            ),
            active_regions=["gw-remote", "firewall", "gas", "engineer", "gw-audit"],
            flows=["session-out", "engineer-to-gas"],
            events=["open"], audited=1, alerts=0, sent_mb=0.0, wait=0,
            case="open", part="dispatched", minute=60, cost=2,
        ),
        dict(
            phase="session",
            label="Session — the engineer works through the gateway's tunnel",
            description=L(
                novice=(
                    "The engineer gets to work. They look at the server's "
                    "management controller, confirm which drive failed "
                    "and that the server has kept running on the drives "
                    "that remain, and check that the replacement on its "
                    "way is the right one. Everything they send travels "
                    "down the tunnel to the gateway, and the gateway "
                    "passes it on to that one server and nowhere else. "
                    "The engineer is not loose on the company's network. "
                    "They are at the far end of a single pipe, and the "
                    "company's own gateway is holding the near end and "
                    "writing down what goes through. A Dell employee is "
                    "working on a machine inside the building, and the "
                    "counter of connections started from outside still "
                    "reads zero."
                ),
                plain=(
                    "The engineer works on the server's iDRAC through the "
                    "tunnel. The gateway unwraps each message and forwards "
                    "it to one address and port, the device named in the "
                    "request; the engineer has no other route into the "
                    "site. The session is recorded in the audit log. Two "
                    "outbound connections are open, the tunnel and the "
                    "subscription, and there are no inbound ones."
                ),
                standard=(
                    "The session runs. Dell's guide describes the gateway "
                    "unwrapping the WebSocket messages and forwarding them "
                    "to the target device's IP address and port, so the "
                    "engineer's reach is one device through one proxy, "
                    "and the last hop is opened by the gateway, inside "
                    "the site. The engineer confirms the failed drive and "
                    "the state of the array it belonged to. Remote "
                    "support for a PowerEdge server has to be enabled per "
                    "device in the gateway's interface; storage products "
                    "have it by design. Every flow in use is now lit, and "
                    "this is the step the hero counter exists for: a "
                    "remote engineer is active on a device and inbound "
                    "connections from Dell reads zero. What a session "
                    "does on the device is recorded on the customer's "
                    "side. How much per-command detail the audit holds is "
                    "not something Dell's public documents specify."
                ),
                technical=(
                    "Session live. GAS-relayed WebSocket frames are "
                    "unwrapped at the gateway and forwarded to the target "
                    "device's IP and port (gateway-initiated, "
                    "site-internal). Reach: one device via one proxy. "
                    "PowerEdge remote support is enabled per device. "
                    "Outbound 2, inbound 0, sessionsWithoutPolicyApproval "
                    "0. Audited; per-command granularity not published."
                ),
                expert="Session live via GAS; gateway forwards to one device. Outbound 2, inbound 0.",
            ),
            active_regions=["engineer", "gas", "firewall", "gw-remote", "idrac", "server", "gw-audit"],
            flows=["session-out", "engineer-to-gas", "relay-to-device"],
            events=[], audited=1, alerts=0, sent_mb=0.0, wait=0,
            case="open", part="dispatched", minute=85, cost=3,
        ),
        dict(
            phase="closed",
            label="Closed — tunnel gone, drive replaced, everything on record",
            description=L(
                novice=(
                    "The engineer ends the session and the tunnel "
                    "disappears; the gateway would also have closed it by "
                    "itself after a period of silence. The next day the "
                    "replacement drive arrives, somebody slides it into "
                    "the server, and Dell closes the case. The "
                    "administrator opens the gateway's log and reads the "
                    "whole story back: the alert that went out, the "
                    "bundle of information that followed, the request, "
                    "the approval they gave, the session and when it "
                    "ended. Count what crossed the company's firewall: "
                    "several connections, every one of them started from "
                    "inside by the gateway, to two port numbers. Count "
                    "what Dell started: none. The price was paid in the "
                    "middle, in eighteen minutes of waiting for a person, "
                    "and in advance, in the work of persuading a network "
                    "team to let the gateway call out at all."
                ),
                plain=(
                    "The engineer ends the session and the tunnel is torn "
                    "down; it would also have timed out after inactivity. "
                    "The next day the drive is fitted and Dell closes the "
                    "case. The administrator reads the audit trail in the "
                    "gateway's interface: one alert, one collection, one "
                    "request, one approval, one session. Across the whole "
                    "trace the gateway dialled out on two ports, 443 and "
                    "8443, and accepted nothing from Dell. The costs were "
                    "the 18-minute approval wait and the outbound "
                    "firewall rule."
                ),
                standard=(
                    "The session is ended by the engineer; Dell's guide "
                    "says it would otherwise close on inactivity, after a "
                    "period Dell does not publish. The tunnel is gone and "
                    "the gateway is back to its heartbeat and its "
                    "subscription. The next day (illustrative) the drive "
                    "is replaced and the case closes. The administrator "
                    "reads the gateway's audit view, on port 5700 inside "
                    "the site: the alert, the collection, the request, "
                    "the approval, the session's start and end. The "
                    "trace's totals are the argument. Outbound ports "
                    "used: 443 and 8443. Inbound firewall ports opened: "
                    "zero. Sessions without policy approval: zero. The "
                    "bill was itemised earlier: 18 minutes waiting for a "
                    "person, and before any of this a firewall change "
                    "that Dell's own FAQ says can take days to months to "
                    "agree. The PowerProtect twin's air gap is opened "
                    "from the vault side for the same reason this "
                    "connection is opened from the customer's side."
                ),
                technical=(
                    "Session ended by the user (else inactivity timeout, "
                    "unpublished). Tunnel torn down; standing 8443 "
                    "subscription remains. Drive fitted next day "
                    "(illustrative), case closed. Audit read on 5700, "
                    "site-internal. Totals: outboundPortsUsed [443, "
                    "8443], inboundFirewallPortsOpened 0, "
                    "sessionsWithoutPolicyApproval 0, "
                    "approvalWaitMinutes 18."
                ),
                expert="Torn down, part fitted, case closed, audited. Ports out: 443, 8443. Inbound 0.",
            ),
            active_regions=["server", "admin", "gw-audit", "analysis"],
            flows=["audit-read"],
            events=["end"], audited=1, alerts=0, sent_mb=0.0, wait=0,
            case="closed", part="installed", minute=1500, cost=2,
        ),
    ]


_STATUS_AFTER = {
    "request": "requested",
    "approve": "approved",
    "open": "open",
    "end": "ended",
    # Only coverage.py's timed-out request emits this (DCI-229).
    "deny": "denied",
}


def run(steps: list[dict], flows: dict[str, Flow] | None = None,
        zone_of: dict[str, str] | None = None) -> list[SupportState]:
    """Run the connection ledger and the session counts over ``steps``.

    ``simulate()`` calls this with the real steps and the map's own flows;
    the tests also call it with doctored inputs to show the zeros move.
    """
    known = FLOWS if flows is None else flows
    states: list[SupportState] = []
    inbound_ports: set[int] = set()
    outbound_ports: set[int] = set()
    requested = approved = opened = unapproved = 0
    status = "none"
    alerts = audit = wait = 0
    sent = 0.0
    for i, s in enumerate(steps):
        # A restarting gateway (restart.py) holds no subscription.
        standing = [] if s.get("gateway_down") else STANDING_FLOWS
        in_use = [known[fid] for fid in standing + s["flows"]]
        ledger = connection_ledger(in_use, zone_of)
        # A flow with no documented port still counts as a port opened.
        inbound_ports.update(f.port or 0 for f in ledger["inbound"])
        outbound_ports.update(f.port for f in ledger["outbound"] if f.port)
        for event in s["events"]:
            if event == "request":
                requested += 1
            elif event == "approve":
                approved += 1
            elif event == "open":
                opened += 1
                if opened > approved:
                    unapproved += 1
            status = _STATUS_AFTER[event]
        alerts += s["alerts"]
        audit += s["audited"]
        wait += s["wait"]
        sent += s["sent_mb"]
        states.append(
            SupportState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=s["active_regions"],
                active_flows=[f.id for f in in_use],
                inbound_connections_from_dell=len(ledger["inbound"]),
                inbound_firewall_ports_opened=len(inbound_ports),
                outbound_connections_open=len(ledger["outbound"]),
                outbound_ports_used=sorted(outbound_ports),
                sessions_requested=requested,
                sessions_approved=approved,
                sessions_opened=opened,
                sessions_without_policy_approval=unapproved,
                session_status=status,
                case_status=s["case"],
                part_status=s["part"],
                alerts_forwarded=alerts,
                telemetry_sent_mb=round(sent, 3),
                audit_records=audit,
                approval_wait_minutes=wait,
                elapsed_minutes=s["minute"],
                cycle_cost=s["cost"],
            )
        )
    return states


def simulate() -> list[SupportState]:
    """The fault's life as pure data, with the ledgers run over it."""
    return run(_steps())
