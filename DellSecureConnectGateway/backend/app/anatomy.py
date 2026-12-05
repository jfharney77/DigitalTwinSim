"""Map of a Dell Secure Connect Gateway deployment, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 60 coordinate space that the frontend renders as SVG.
Geometry is stylized: a mental model of who opens which connection, not a
network diagram (project scope guardrail).

The drawing is built around one boundary, the customer's internet firewall,
drawn as a narrow vertical strip. Everything left of it belongs to the
customer: the administrator, the optional Policy Manager, the monitored
systems, and the gateway itself, opened up into its parts. Everything right
of it is Dell's support backend: the enterprise servers that receive alerts
and telemetry, the MQTT broker the gateway stays subscribed to, the Global
Access Server where the two halves of a remote session meet, case creation,
parts dispatch, the support portal and the engineer.

The connections are data as well (``ANATOMY.flows``). Each names the region
that opens it and the region that accepts it. The geometry tests then check
the twin's argument against the drawing: every flow that crosses the
firewall starts on the left, starts at the gateway and nowhere else, and
uses port 443 or 8443. No flow starts on the right and ends on the left.

The CloudIQ twin draws this whole product as one block on its telemetry
path. This map is that block opened.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import Flow, GatewayMap, MapRegion, SourceLink, Stat

ANATOMY = GatewayMap(
    id="secure-connect-gateway-5x",
    name="Dell Secure Connect Gateway 5.x · Virtual Edition · Policy Manager",
    vendor="Dell Technologies",
    form_factor="Software: a virtual appliance (VMware, Hyper-V, KVM), a container, or a Windows / Linux application",
    generation="Secure Connect Gateway 5.x, successor to SupportAssist Enterprise and Secure Remote Services",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "When a company buys Dell servers and storage with a support "
            "contract, Dell can watch that equipment for faults and start "
            "fixing them without waiting for a phone call. The piece of "
            "software that makes this possible is the Secure Connect "
            "Gateway. It runs inside the company's own network, and this "
            "map is drawn around the one line that makes security teams "
            "willing to install it: the tall narrow strip in the middle is "
            "the company's firewall, the barrier between its network and "
            "the internet. Everything to the left belongs to the company: "
            "its Dell machines, an administrator, an optional rule book "
            "called Policy Manager, and the gateway, drawn opened up so you "
            "can see its parts. Everything to the right belongs to Dell: "
            "the servers that receive fault reports, the system that opens "
            "support cases, the warehouse that ships spare parts, and a "
            "support engineer. Lines cross the firewall, but look at where "
            "each one starts. Every crossing begins on the left, at the "
            "gateway, like a phone call the company places. Dell's side "
            "can answer a call. It cannot place one. Even when a Dell "
            "engineer works on a machine remotely, the engineer is using a "
            "call that the gateway made, and made only after the company's "
            "own rules allowed it. The price is that the gateway has to "
            "keep calling out, and when a person must approve a session, "
            "everyone waits for that person."
        ),
        plain=(
            "Secure Connect Gateway is the software that connects a "
            "company's Dell equipment to Dell's support organisation. It "
            "runs inside the company's network. The map is built around "
            "the company's internet firewall, the narrow strip in the "
            "middle. Left of it is the customer: the monitored systems, "
            "the administrator, the optional Policy Manager (separate "
            "software holding the rules for remote access), and the "
            "gateway, shown as its parts. Right of it is Dell: the servers "
            "that receive alerts and system data, a message broker, a "
            "relay for remote sessions, case creation, parts dispatch and "
            "the support engineer. Every connection that crosses the "
            "firewall is opened by the gateway, outbound, on port 443 or "
            "8443. Dell says its servers can never open a connection in to "
            "the gateway. A remote support session rides a connection the "
            "gateway opened after checking the customer's policy. The "
            "costs are that the gateway must be able to reach Dell at all "
            "times, and that an approval rule makes Dell's engineer wait "
            "for a person."
        ),
        standard=(
            "Dell Secure Connect Gateway (SCG) is the on-premises software "
            "that connects a customer's Dell infrastructure to Dell's "
            "support backend, and this map is drawn around the boundary "
            "that decides whether a security team will allow it: the "
            "customer's internet firewall, the narrow strip in the middle. "
            "To its left is the customer's site: the monitored systems (a "
            "PowerEdge server and its iDRAC management controller, a "
            "storage array), the administrator, the optional Policy "
            "Manager, and the gateway opened into its parts: an alert "
            "listener, a collection manager, a communications manager, a "
            "remote-access proxy, a policy cache and an audit log. To its "
            "right is Dell: the enterprise servers that receive alerts and "
            "telemetry, the MQTT ("
            + term("MQTT", "a publish-and-subscribe messaging protocol")
            + ") broker the gateway stays subscribed to, a Global "
            "Access Server (GAS) that relays remote sessions, case "
            "creation, parts dispatch, the support portal and an engineer. "
            "Dell's security paper states that all communication is "
            "initiated outbound by the gateway and that the backend can "
            "never initiate an inbound connection to it. On this map that "
            "is checkable: every flow crossing the firewall starts at the "
            "gateway and uses port 443 or 8443. A remote session is not an "
            "exception. The request reaches the gateway as a message on a "
            "connection the gateway already holds; the gateway checks the "
            "customer's policy and then dials out to the relay itself. "
            "Policy Manager is optional, and without it there is no "
            "per-session approval, only an audit record. The costs are "
            "dependence on outbound reachability and, with an approval "
            "rule, a wait for a person."
        ),
        technical=(
            "Customer site, gateway, internet firewall, Dell backend. "
            "Left: PowerEdge + iDRAC, storage array, administrator, "
            "optional Policy Manager (HTTPS listener, default 8443), and "
            "SCG as listener, collection manager, communications manager, "
            "remote-access proxy, policy cache, audit log. Right: "
            "enterprise servers (HTTPS 443), MQTT broker (MQTT over TLS "
            "8443), Global Access Server (mTLS WebSocket 443), case "
            "creation, dispatch, support portal (MFA), engineer. All "
            "firewall-crossing flows are gateway-initiated on 443 or 8443 "
            "under mutual TLS; Dell states the backend never initiates "
            "inbound. Remote session: request published over MQTT, cached "
            "policy checked, gateway dials GAS with the session ID, "
            "engineer joins the same GAS, gateway forwards to the device. "
            "Policy Manager is optional and unavailable for the "
            "Application edition; without it sessions are audited, not "
            "approved one by one."
        ),
        expert=(
            "SCG between devices and Dell. Every firewall crossing is "
            "gateway-initiated: 443 HTTPS, 8443 MQTT/TLS, 443 mTLS "
            "WebSocket to GAS. Zero inbound. Remote sessions gated by "
            "cached Policy Manager rules where PM is deployed; audited "
            "either way."
        ),
    ),
    regions=[
        # ---- The customer's site ---------------------------------------
        MapRegion(
            id="admin", kind="admin", label="Customer administrator", zone="site",
            x=3, y=3, w=19, h=8,
            description=L(
                standard=(
                    "The person at the customer who owns the decision. With an "
                    "ask-for-approval rule, Policy Manager emails this person "
                    "for each remote-access request, and they accept or deny it "
                    "in Policy Manager's web interface (Dell). They can also "
                    "read the audit trail in the gateway's own interface. "
                    "Dell's FAQ notes that Policy Manager's APIs let a customer "
                    "approve or deny from their own tools instead."
                ),
                novice=(
                    "This is the person at the customer who makes the decision. If "
                    "the rule is set to ask for approval, Policy Manager sends this "
                    "person an email each time a Dell engineer asks for remote "
                    "access. According to Dell, they accept or refuse the request "
                    "on Policy Manager's web page. They can also read the record of "
                    "what has happened, on the gateway's own web page. Dell's list "
                    "of questions and answers notes that other programs can drive "
                    "Policy Manager, so a customer can approve or refuse from tools "
                    "it already uses."
                ),
                expert=(
                    "Owns the decision. Under ask for approval, Policy Manager "
                    "emails them per request and they accept or deny in its web "
                    "interface (Dell); they also read the gateway's audit trail. "
                    "Policy Manager's APIs allow approval from the customer's own "
                    "tools."
                ),
            ),
        ),
        MapRegion(
            id="policy-manager", kind="policy", label="Policy Manager", zone="site",
            x=3, y=14, w=19, h=10,
            description=L(
                standard=(
                    "Policy Manager for Secure Connect Gateway: "
                    + term(
                        "Policy Manager",
                        "separate, optional software the customer installs and "
                        "runs",
                    )
                    + ". It holds "
                    "the rules for remote access, file transfer and remote "
                    "actions, which can be set per device type or model, and it "
                    "keeps an audit log that Dell says cannot be edited and can "
                    "be streamed to a syslog server. It is an HTTPS listener, "
                    "by default on port 8443, and the gateway polls it; it does "
                    "not call the gateway. It works with the Virtual and "
                    "Container editions of the gateway only, not the "
                    "Application edition. Deny file transfers here and, Dell "
                    "warns, the gateway cannot receive alert files from "
                    "devices, so a rule can switch off the monitoring too."
                ),
                novice=(
                    "Policy Manager for Secure Connect Gateway is a separate piece "
                    "of software. It is optional, and the customer installs and "
                    "runs it. It holds the rules about three things: remote access, "
                    "the transfer of files, and actions carried out from a "
                    "distance. The rules can be different for each type or model of "
                    "device. It keeps a record of events that Dell says cannot be "
                    "edited, and it can send that record on to a log server. Policy "
                    "Manager waits for connections, by default on port 8443, and "
                    "the gateway comes to it regularly to ask. Policy Manager never "
                    "contacts the gateway. It works only with the Virtual and "
                    "Container editions of the gateway, and not with the "
                    "Application edition. Dell gives one warning. The gateway "
                    "receives alert files from devices as file transfers, so if "
                    "file transfers are refused here, a rule can switch off the "
                    "monitoring too."
                ),
                expert=(
                    "Separate, optional, customer-run software holding rules for "
                    "remote access, file transfer and remote actions, per device "
                    "type or model, with an uneditable audit log that can stream to "
                    "syslog. An HTTPS listener, default 8443, polled by the "
                    "gateway. Virtual and Container editions only. Denying file "
                    "transfers stops alert files reaching the gateway."
                ),
            ),
        ),
        MapRegion(
            id="idrac", kind="bmc", label="iDRAC", zone="site",
            x=3, y=28, w=19, h=7,
            description=L(
                standard=(
                    "The integrated Dell Remote Access Controller, the "
                    "always-on management processor in a PowerEdge server. It "
                    "is the thing that notices the failed drive and raises the "
                    "alert, and it is what the gateway collects system state "
                    "from, using credentials the gateway holds. The DellIDRAC "
                    "twin in this repo is this block opened. Recent PowerEdge "
                    "models can also carry a Dell Connectivity Client that "
                    "connects the iDRAC straight to Dell; Dell tells customers "
                    "who want a single gateway connection to disable it."
                ),
                novice=(
                    "iDRAC stands for integrated Dell Remote Access Controller. It "
                    "is a small management computer inside a PowerEdge server, and "
                    "it is always on. It is the part that notices the failed drive "
                    "and sends the alert. It is also what the gateway signs in to, "
                    "with a user name and password the gateway keeps, to collect "
                    "information about the state of the server. The DellIDRAC twin "
                    "in this collection shows what is inside this block. Recent "
                    "PowerEdge models can also carry software called the Dell "
                    "Connectivity Client, which connects the iDRAC straight to "
                    "Dell. Dell tells customers who want everything to go through a "
                    "single gateway to turn it off."
                ),
                expert=(
                    "The always-on BMC in a PowerEdge: it raises the alert and is "
                    "what the gateway collects from, with credentials the gateway "
                    "holds. See the DellIDRAC twin. Recent models carry a Dell "
                    "Connectivity Client that connects directly; Dell advises "
                    "disabling it for a single gateway connection."
                ),
            ),
        ),
        MapRegion(
            id="server", kind="device", label="PowerEdge server", zone="site",
            x=3, y=36, w=19, h=10,
            description=L(
                standard=(
                    "The monitored server, with a drive that is about to fail. "
                    "It has no connection of its own to Dell on this map: "
                    "everything it reports goes to the gateway, inside the "
                    "site. Dell's FAQ says remote support for PowerEdge and "
                    "PowerSwitch products has to be enabled per device in the "
                    "gateway's interface; storage, data-protection and "
                    "hyperconverged products have it by design."
                ),
                novice=(
                    "This is the server being watched, and one of its drives is "
                    "about to fail. On this map the server has no connection of its "
                    "own to Dell. Everything it reports goes to the gateway, and "
                    "stays inside the customer's site. Dell's list of questions and "
                    "answers says that remote support for PowerEdge servers and "
                    "PowerSwitch network switches has to be switched on for each "
                    "device, in the gateway's screens. Dell's storage, backup and "
                    "hyperconverged products have it from the start."
                ),
                expert=(
                    "The monitored server, with a drive about to fail. No "
                    "connection of its own to Dell; it reports to the gateway "
                    "inside the site. Remote support for PowerEdge and PowerSwitch "
                    "is enabled per device; storage, data-protection and HCI "
                    "products have it by design."
                ),
            ),
        ),
        MapRegion(
            id="array", kind="device", label="Storage array", zone="site",
            x=3, y=49, w=19, h=8,
            description=L(
                standard=(
                    "A second monitored system, drawn to show that the gateway "
                    "is an aggregation point: Dell's FAQ describes it as the "
                    "only thing connecting outbound over the internet, with "
                    "every device's changes kept to internal ports. Most "
                    "storage products register with the gateway and send alert "
                    "and heartbeat data to it over HTTPS on port 9443 (Dell's "
                    "support matrix). It plays no part in this trace's fault."
                ),
                novice=(
                    "This is a second system being watched, a storage system. It is "
                    "drawn to show that the gateway gathers many devices behind one "
                    "connection. Dell's list of questions and answers describes the "
                    "gateway as the only thing that connects out across the "
                    "internet, while each device needs changes only to its "
                    "connections inside the customer's network. According to Dell's "
                    "list of supported products, most storage products register "
                    "with the gateway and send it their alerts and regular 'still "
                    "here' messages over HTTPS on port 9443. This system has "
                    "nothing to do with the fault in this trace."
                ),
                expert=(
                    "A second monitored system, showing the gateway as the "
                    "aggregation point: the only outbound internet connection, with "
                    "device changes kept to internal ports. Most storage products "
                    "register and send alerts and heartbeats over HTTPS on 9443 "
                    "(support matrix). No part in this fault."
                ),
            ),
        ),
        # ---- Inside the gateway ----------------------------------------
        MapRegion(
            id="gw-policy", kind="policycache", label="Policy cache", zone="gateway",
            x=27, y=5, w=13, h=8,
            description=L(
                standard=(
                    "The gateway's local copy of Policy Manager's rules. Dell "
                    "documents that the gateway polls Policy Manager regularly "
                    "and caches the permissions, and that it enforces the "
                    "cached policy even when Policy Manager is unavailable. So "
                    "the decision is made here, inside the customer's network, "
                    "by the customer's rule. With no Policy Manager deployed "
                    "this cache is empty and nothing is asked. The polling "
                    "interval is not published."
                ),
                novice=(
                    "This is the gateway's own copy of the rules held in Policy "
                    "Manager. Dell's documents say that the gateway asks Policy "
                    "Manager for the rules regularly and keeps a copy of what is "
                    "allowed. They also say that the gateway goes on applying its "
                    "copy when Policy Manager cannot be reached. So the decision "
                    "about a session is made here, inside the customer's network, "
                    "by the customer's rule. If the customer has not installed "
                    "Policy Manager, this copy is empty and nobody is asked "
                    "anything. Dell does not publish how often the gateway asks."
                ),
                expert=(
                    "Local copy of Policy Manager's rules. The gateway polls "
                    "regularly, caches the permissions and enforces the cache when "
                    "Policy Manager is unavailable (Dell), so the decision is made "
                    "inside the customer's network. Empty with no Policy Manager. "
                    "Polling interval unpublished."
                ),
            ),
        ),
        MapRegion(
            id="gw-audit", kind="audit", label="Audit log", zone="gateway",
            x=42, y=5, w=11, h=8,
            description=L(
                standard=(
                    "The gateway's record of what crossed: Dell's FAQ says "
                    "every remote support session and every event and "
                    "telemetry transfer can be viewed in the gateway's "
                    "interface, under Audit. The web interface listens on port "
                    "5700 inside the site. Customers who must keep the record "
                    "for auditors are pointed to Policy Manager for longer "
                    "retention."
                ),
                novice=(
                    "This is the gateway's record of everything that crossed "
                    "between the customer and Dell. Dell's list of questions and "
                    "answers says every remote support session, and every transfer "
                    "of alerts and system information, can be looked at on the "
                    "gateway's web page, under Audit. That web page is reached on "
                    "port 5700, from inside the site. Customers who have to keep "
                    "the record for auditors are directed to Policy Manager, which "
                    "keeps it for longer."
                ),
                expert=(
                    "The gateway's record of what crossed: every remote session and "
                    "every event and telemetry transfer, under Audit (Dell's FAQ). "
                    "Web interface on port 5700 inside the site. Longer retention "
                    "is Policy Manager's job."
                ),
            ),
        ),
        MapRegion(
            id="gw-listener", kind="listener", label="Alert listener", zone="gateway",
            x=27, y=17, w=13, h=12,
            description=L(
                standard=(
                    "Where alerts from devices arrive, inside the site. This is "
                    "the gateway's inbound side, and it is worth being exact "
                    "about: the gateway does accept connections, from the "
                    "customer's own devices on the customer's own network. "
                    "Dell's security paper describes HTTPS listener services, "
                    "and FTP and SMTP listeners for legacy products. The "
                    "gateway checks an alert against Dell's alert policy before "
                    "anything is sent on, and stops processing a device that "
                    "raises an event storm."
                ),
                novice=(
                    "This is where alerts from the customer's devices arrive, "
                    "inside the site. It is the side of the gateway that receives "
                    "connections, and it is worth being exact about that. The "
                    "gateway does accept connections, but only from the customer's "
                    "own devices on the customer's own network. Dell's security "
                    "paper describes services that listen for HTTPS, the encrypted "
                    "connection web browsers use, and others that listen for the "
                    "older FTP and SMTP methods used by older products. Before "
                    "anything is sent on, the gateway checks each alert against "
                    "Dell's list of alerts that matter. If one device sends a flood "
                    "of alerts, the gateway stops handling that device."
                ),
                expert=(
                    "The gateway's inbound side, from the customer's own devices "
                    "only. Dell's security paper describes HTTPS listeners plus FTP "
                    "and SMTP for legacy products. Alerts are checked against "
                    "Dell's alert policy before forwarding; an event storm stops "
                    "processing for that device."
                ),
            ),
        ),
        MapRegion(
            id="gw-collector", kind="collector", label="Collection manager", zone="gateway",
            x=27, y=32, w=13, h=12,
            description=L(
                standard=(
                    "Gathers system state from a device after an alert and on a "
                    "schedule: configuration, logs and health data, listed "
                    "device by device in Dell's Reportable Items documents. It "
                    "connects to the device, inside the site, with credentials "
                    "from the gateway's own store or from a credential vault "
                    "(Dell lists CyberArk, Azure Key Vault and HashiCorp). "
                    "Dell states that the system identifier is the only "
                    "information about the company collected from devices."
                ),
                novice=(
                    "This part gathers information about the state of a device, "
                    "both after an alert and at regular set times. It collects "
                    "settings, logs and health readings. Dell lists exactly what is "
                    "collected from each kind of device, in documents called "
                    "Reportable Items. To collect, it connects to the device inside "
                    "the site and signs in. The user name and password come from "
                    "the gateway's own store or from a vault, a separate product "
                    "that keeps passwords safe. Dell lists CyberArk, Azure Key "
                    "Vault and HashiCorp. Dell states that the system's identifier "
                    "is the only information about the company that is collected "
                    "from devices."
                ),
                expert=(
                    "Gathers configuration, logs and health data after an alert and "
                    "on a schedule, per Dell's Reportable Items documents, using "
                    "credentials from the gateway's store or a vault (CyberArk, "
                    "Azure Key Vault, HashiCorp). Dell states the system identifier "
                    "is the only company information collected."
                ),
            ),
        ),
        MapRegion(
            id="gw-comms", kind="comms", label="Communications manager", zone="gateway",
            x=42, y=17, w=11, h=27,
            description=L(
                standard=(
                    "The outbound client, named as in Dell's security "
                    "architecture diagram. It opens two kinds of connection to "
                    "Dell and holds them from the inside: HTTPS on port 443 to "
                    "Dell's enterprise servers for alerts, collections and "
                    "heartbeats, and MQTT over TLS on port 8443 for messages "
                    "coming back, including remote-session requests. Both are "
                    "mutually authenticated with a certificate Dell's "
                    "certificate authority issued to this gateway at "
                    "registration. Dell's FAQ gives TLS 1.3 for telemetry; the "
                    "security paper lists TLS 1.2 cipher suites. A proxy that "
                    "decrypts this traffic breaks it, and the gateway treats "
                    "that as a possible man-in-the-middle attack."
                ),
                novice=(
                    "This is the part of the gateway that makes the connections "
                    "going out to Dell. Its name comes from the diagram in Dell's "
                    "security paper. It opens two kinds of connection, and keeps "
                    "them open, always starting from inside the customer's network. "
                    "The first is HTTPS on port 443 to Dell's main servers. It "
                    "carries alerts, collected system information and regular "
                    "'still here' messages. The second is MQTT, a way of passing "
                    "messages, encrypted with TLS on port 8443. It carries messages "
                    "coming back from Dell, including requests for remote sessions. "
                    "On both connections each end proves its identity to the other, "
                    "using a certificate that Dell's certificate authority gave to "
                    "this gateway when it was registered. Dell's list of questions "
                    "and answers gives TLS version 1.3 for the information sent, "
                    "and the security paper lists encryption methods for TLS 1.2. "
                    "If a proxy server opens up this encrypted traffic, the "
                    "connection breaks, and the gateway treats it as a possible "
                    "attack by someone in the middle."
                ),
                expert=(
                    "The outbound client, named as in Dell's architecture diagram: "
                    "HTTPS on 443 to the enterprise servers for alerts, collections "
                    "and heartbeats, and MQTT over TLS on 8443 for return messages "
                    "including session requests. Both mutually authenticated with "
                    "the certificate issued at registration. TLS 1.3 per the FAQ, "
                    "TLS 1.2 suites per the security paper. A decrypting proxy "
                    "breaks it."
                ),
            ),
        ),
        MapRegion(
            id="gw-remote", kind="remote", label="Remote access proxy", zone="gateway",
            x=27, y=47, w=26, h=9,
            description=L(
                standard=(
                    "The part that carries a remote support session. When a "
                    "session is permitted it opens a mutually authenticated "
                    "WebSocket connection out to the Global Access Server Dell "
                    "named, on port 443, quoting the session ID. It then "
                    "unwraps what arrives and forwards it to one address and "
                    "port: the device in the request. The engineer never has a "
                    "route into the site, only into this proxy's end of one "
                    "tunnel. The session lasts until it is ended or times out "
                    "from inactivity; Dell does not publish the timeout. "
                    "Available in the Virtual and Container editions only."
                ),
                novice=(
                    "This is the part that carries a remote support session. When a "
                    "session has been allowed, it opens a connection going out, on "
                    "port 443, to the Global Access Server that Dell named. The "
                    "connection is a WebSocket, which stays open in both "
                    "directions, and each end proves its identity to the other. The "
                    "gateway quotes the session's ID number when it connects. It "
                    "then unpacks whatever arrives and passes it on to one address "
                    "and one port only: the device named in the request. The "
                    "engineer never has a route into the customer's site. The "
                    "engineer only reaches this part's end of one tunnel. The "
                    "session lasts until someone ends it or until nothing has "
                    "happened for a set time. Dell does not publish how long that "
                    "time is. This part exists only in the Virtual and Container "
                    "editions."
                ),
                expert=(
                    "Carries the session: a mutually authenticated WebSocket out to "
                    "the named Global Access Server on 443, quoting the session ID, "
                    "then forwarding to one address and port, the requested device. "
                    "The engineer reaches only this end of one tunnel. Ends on "
                    "close or an unpublished inactivity timeout. Virtual and "
                    "Container editions only."
                ),
            ),
        ),
        # ---- The boundary ----------------------------------------------
        MapRegion(
            id="firewall", kind="firewall", label="Customer firewall", zone="boundary",
            x=57, y=2, w=4, h=56,
            description=L(
                standard=(
                    "The customer's internet firewall, and the line this twin "
                    "is about. The rule a network team has to add is outbound "
                    "only: from the gateway to Dell's enterprise servers and "
                    "Global Access Servers on ports 443 and 8443. No inbound "
                    "rule is needed, because Dell's side never opens a "
                    "connection. Dell also asks that these destinations be "
                    "exempt from TLS inspection. Dell's own FAQ is candid "
                    "that getting this agreed is the slow part of a first "
                    "deployment: days to potentially months."
                ),
                novice=(
                    "This is the customer's internet firewall, the barrier between "
                    "its own network and the internet, and it is the line this twin "
                    "is about. The rule that the network team has to add covers "
                    "outgoing connections only. It allows the gateway to reach "
                    "Dell's main servers and Dell's Global Access Servers on ports "
                    "443 and 8443. No rule for incoming connections is needed, "
                    "because Dell's side never starts a connection. Dell also asks "
                    "that the firewall does not open up the encrypted traffic to "
                    "these servers to inspect it. Dell's own list of questions and "
                    "answers admits that getting this agreed is the slow part of a "
                    "first installation, taking from days to, possibly, months."
                ),
                expert=(
                    "The line this twin is about. One outbound-only rule: gateway "
                    "to Dell's enterprise servers and Global Access Servers on 443 "
                    "and 8443. No inbound rule, because Dell never opens a "
                    "connection. Destinations exempt from TLS inspection. Agreement "
                    "takes days to potentially months (Dell's FAQ)."
                ),
            ),
        ),
        # ---- Dell's support backend ------------------------------------
        MapRegion(
            id="enterprise", kind="ingest", label="Enterprise servers", zone="dell",
            x=66, y=5, w=14, h=12,
            description=L(
                standard=(
                    "Where the gateway's HTTPS connections land: Dell's "
                    "documents name production and disaster-recovery hosts "
                    "(esrs3-core.emc.com and esrs3-coredr.emc.com) on port "
                    "443. Alerts, collections and heartbeats arrive here "
                    "compressed and are unpacked for analysis. Dell says most "
                    "of this data is hosted in a data centre in the United "
                    "States."
                ),
                novice=(
                    "This is where the gateway's HTTPS connections arrive at Dell. "
                    "Dell's documents name the servers: a main one and a standby "
                    "for emergencies (esrs3-core.emc.com and esrs3-coredr.emc.com), "
                    "both on port 443. Alerts, collected system information and "
                    "regular 'still here' messages arrive here in compressed form "
                    "and are unpacked so they can be analysed. Dell says most of "
                    "this information is kept in a data centre in the United "
                    "States."
                ),
                expert=(
                    "Where the gateway's HTTPS lands: production and DR hosts "
                    "(esrs3-core.emc.com, esrs3-coredr.emc.com) on 443. Alerts, "
                    "collections and heartbeats arrive compressed. Mostly hosted in "
                    "a US data centre (Dell)."
                ),
            ),
        ),
        MapRegion(
            id="analysis", kind="casework", label="Case creation", zone="dell",
            x=83, y=5, w=14, h=12,
            description=L(
                standard=(
                    "Dell's backend compares the alert and the collected state "
                    "with its own incident and engineering history, decides "
                    "whether this is something to act on, and opens a support "
                    "case when it is. That is what a support contract plus "
                    "connectivity buys. Dell's FAQ limits predictive cases, "
                    "opened before a part has failed, to server hard drives, "
                    "backplanes and expanders on systems with ProSupport Plus."
                ),
                novice=(
                    "Dell's systems compare the alert, and the information "
                    "collected about the system, with Dell's own history of past "
                    "problems and engineering knowledge. They decide whether this "
                    "is something that needs action. If it is, they open a support "
                    "case. This is what a customer gets from having a support "
                    "contract together with a connection to Dell. Dell's list of "
                    "questions and answers says that predictive cases, which are "
                    "opened before a part has actually failed, are limited to hard "
                    "drives, backplanes and expanders in servers that are covered "
                    "by the ProSupport Plus contract."
                ),
                expert=(
                    "The backend compares alert and collected state with incident "
                    "and engineering history and opens a case when it is "
                    "actionable. Predictive cases are limited to server hard "
                    "drives, backplanes and expanders under ProSupport Plus (Dell's "
                    "FAQ)."
                ),
            ),
        ),
        MapRegion(
            id="broker", kind="broker", label="MQTT broker", zone="dell",
            x=66, y=21, w=14, h=10,
            description=L(
                standard=(
                    "MQTT is a publish-and-subscribe messaging protocol: a "
                    "client connects out to a broker and subscribes, and the "
                    "broker delivers messages down that connection. The "
                    "gateway is the client, on port 8443. This is how Dell "
                    "gets a message to a gateway it is not allowed to call: it "
                    "publishes, and the gateway, already connected, receives. "
                    "Dell's older security paper describes the same idea as a "
                    "request queued until the gateway's next heartbeat "
                    "collects it."
                ),
                novice=(
                    "MQTT is a way of passing messages that works by publishing and "
                    "subscribing. A program connects out to a central service, "
                    "called a broker, and says which messages it wants. The broker "
                    "then sends those messages down the connection the program "
                    "opened. Here the gateway is the program, and it connects on "
                    "port 8443. This is how Dell gets a message to a gateway that "
                    "it is not allowed to call. Dell publishes the message, and the "
                    "gateway, which is already connected, receives it. An older "
                    "security paper from Dell describes the same idea in another "
                    "way: a request waits in a queue until the gateway's next "
                    "regular check-in collects it."
                ),
                expert=(
                    "MQTT pub/sub: the gateway is the client on 8443, already "
                    "connected, so Dell reaches a gateway it cannot call by "
                    "publishing. Dell's older security paper describes the same "
                    "idea as a request queued until the next heartbeat."
                ),
            ),
        ),
        MapRegion(
            id="dispatch", kind="logistics", label="Parts dispatch", zone="dell",
            x=83, y=21, w=14, h=10,
            description=L(
                standard=(
                    "For some alert types the case triggers an automatic parts "
                    "dispatch (Dell: depending on the type of issue). Dell uses "
                    "contact details it already holds for the customer, not "
                    "anything collected from the device. The replacement drive "
                    "is the one thing in this story that enters the building, "
                    "and it comes through the loading dock."
                ),
                novice=(
                    "For some kinds of alert, the support case causes a replacement "
                    "part to be sent out automatically. Dell says this depends on "
                    "the type of problem. To send it, Dell uses the contact details "
                    "it already holds for the customer, and nothing that was "
                    "collected from the device. The replacement drive is the one "
                    "thing in this whole story that comes into the customer's "
                    "building, and it arrives at the loading dock."
                ),
                expert=(
                    "Some alert types trigger automatic parts dispatch (Dell: "
                    "depending on the issue), using contact details Dell already "
                    "holds. The replacement drive is the only thing that enters the "
                    "building."
                ),
            ),
        ),
        MapRegion(
            id="gas", kind="relay", label="Global Access Server", zone="dell",
            x=66, y=36, w=14, h=11,
            description=L(
                standard=(
                    ""
                    + term(
                        "Global Access Server",
                        "A relay on Dell's side where the two halves of a remote "
                        "session meet",
                    )
                    + ". The gateway connects out to it on port 443 "
                    "with a session ID; the engineer's machine connects to the "
                    "same server with the same ID; the server joins them. "
                    "Neither end accepts a connection from the other. Dell "
                    "runs several of these and tells the gateway which one to "
                    "use in the session request."
                ),
                novice=(
                    "A Global Access Server is a relay on Dell's side where the two "
                    "halves of a remote session meet. The gateway connects out to "
                    "it on port 443 and gives a session ID number. The engineer's "
                    "computer connects to the same server and gives the same ID. "
                    "The server joins the two together. Neither end ever accepts a "
                    "connection from the other. Dell runs several of these servers, "
                    "and the request for a session tells the gateway which one to "
                    "use."
                ),
                expert=(
                    "A relay where the two halves of a session meet: gateway and "
                    "engineer each connect out with the same session ID and the "
                    "server joins them. Neither end accepts a connection. Dell runs "
                    "several and names one in the session request."
                ),
            ),
        ),
        MapRegion(
            id="portal", kind="portal", label="Remote support portal", zone="dell",
            x=83, y=36, w=14, h=11,
            description=L(
                standard=(
                    "Where a Dell engineer asks for a session. Dell states "
                    "that engineers sign in with multi-factor authentication, "
                    "are trained, and need management sign-off for access. The "
                    "request names the engineer, the device's product type and "
                    "serial number, the remote application wanted, and, "
                    "optionally, the service request number."
                ),
                novice=(
                    "This is where a Dell engineer asks for a session. Dell states "
                    "that engineers sign in with multi-factor authentication, which "
                    "means they need more than a password. Dell also states that "
                    "they are trained, and that a manager has to approve their "
                    "access. A request gives the engineer's name, the type of "
                    "product and the serial number of the device, and the remote "
                    "application the engineer wants to use. It can also give the "
                    "number of the support case."
                ),
                expert=(
                    "Where an engineer requests a session, behind MFA, training and "
                    "management sign-off (Dell). The request names the engineer, "
                    "product type and serial number, the remote application and "
                    "optionally the service request number."
                ),
            ),
        ),
        MapRegion(
            id="engineer", kind="agent", label="Dell support engineer", zone="dell",
            x=72, y=50, w=25, h=7,
            description=L(
                standard=(
                    "The person who works the case. Their reach is the far end "
                    "of one tunnel to one device for as long as the session "
                    "lasts, and what they do is in the customer's audit log. "
                    "Whether a single failed drive needs a remote session at "
                    "all is a judgement; this twin includes one because it is "
                    "the part of the product a security review asks about."
                ),
                novice=(
                    "This is the person at Dell who works on the support case. All "
                    "they can reach is the far end of one tunnel, leading to one "
                    "device, for as long as the session lasts. What they do is "
                    "written in the customer's record of events. Whether one failed "
                    "drive needs a remote session at all is a matter of judgement. "
                    "This twin includes a session because it is the part of the "
                    "product that a security review asks about."
                ),
                expert=(
                    "Works the case. Reach: the far end of one tunnel to one device "
                    "for the session's duration, recorded in the customer's audit "
                    "log. The session is included because it is what a security "
                    "review asks about."
                ),
            ),
        ),
    ],
    flows=[
        # ---- Inside the site -------------------------------------------
        Flow(id="alert-in", source="idrac", target="gw-listener",
             protocol="SNMP trap or Redfish event", label="alert"),
        Flow(id="array-in", source="array", target="gw-listener", port=9443,
             protocol="HTTPS", label="alerts, heartbeat"),
        Flow(id="collect", source="gw-collector", target="idrac",
             protocol="device management protocol", label="collection"),
        Flow(id="policy-poll", source="gw-policy", target="policy-manager", port=8443,
             protocol="HTTPS", label="poll rules, ask"),
        Flow(id="approve", source="admin", target="policy-manager",
             protocol="HTTPS (web interface)", label="approve"),
        Flow(id="audit-read", source="admin", target="gw-audit", port=5700,
             protocol="HTTPS (web interface)", label="read audit"),
        Flow(id="relay-to-device", source="gw-remote", target="idrac",
             protocol="the remote application's own protocol", label="forward"),
        # ---- Across the firewall: all opened by the gateway -------------
        Flow(id="telemetry-out", source="gw-comms", target="enterprise", port=443,
             protocol="HTTPS, mutual TLS", label="443 · alerts, telemetry"),
        Flow(id="mqtt-out", source="gw-comms", target="broker", port=8443,
             protocol="MQTT over TLS", label="8443 · MQTT"),
        Flow(id="session-out", source="gw-remote", target="gas", port=443,
             protocol="WebSocket, mutual TLS", label="443 · session tunnel"),
        # ---- Inside Dell -----------------------------------------------
        Flow(id="ingest-to-analysis", source="enterprise", target="analysis",
             protocol="internal", label="analyse"),
        Flow(id="case-to-dispatch", source="analysis", target="dispatch",
             protocol="internal", label="dispatch"),
        Flow(id="engineer-to-portal", source="engineer", target="portal",
             protocol="HTTPS, multi-factor sign-in", label="request"),
        Flow(id="portal-to-broker", source="portal", target="broker",
             protocol="internal", label="publish"),
        Flow(id="engineer-to-gas", source="engineer", target="gas",
             protocol="session client", label="join"),
    ],
    stats=[
        Stat(label="Who opens every connection to Dell (Dell's statement)", value="The gateway, outbound"),
        Stat(label="Outbound ports to Dell", value="443 (HTTPS, session tunnel) and 8443 (MQTT over TLS)"),
        Stat(label="Inbound ports from Dell", value="None"),
        Stat(label="Authentication", value="Mutual TLS; certificate issued to the gateway by Dell's CA"),
        Stat(label="Policy Manager", value="Optional, separate; default listener port 8443 inside the site"),
        Stat(label="Remote support and Policy Manager", value="Virtual and Container editions only"),
        Stat(label="Editions", value="Virtual (VMware, Hyper-V, KVM), Container, Application (Windows, Linux)"),
        Stat(label="Licence", value="None; needs a Dell support contract on the monitored systems"),
        Stat(label="Replaces", value="SupportAssist Enterprise (retired July 2022), Secure Remote Services (retired January 2024)"),
    ],
    sources=[
        SourceLink(
            label="Dell — Secure Connect Gateway security white paper (all communication initiated outbound by the gateway; backend can never initiate inbound; remote access steps; Policy Manager caching and audit; certificate enrolment; TLS cipher suites)",
            url="https://www.delltechnologies.com/asset/en-us/services/support/industry-market/secure-connect-gateway-security-wp.pdf",
        ),
        SourceLink(
            label="Dell — Secure Connect Gateway customer FAQ, March 2026 (editions; retirement dates; remote support and Policy Manager limited to Virtual and Container editions; MQTT; TLS 1.3; audit; predictive cases; Dell Connectivity Client; site preparation time)",
            url="https://www.delltechnologies.com/asset/en-us/services/support/briefs-summaries/secure-connect-gateway-customer-faq.pdf",
        ),
        SourceLink(
            label="Dell — Secure Connect Gateway Infrastructure and Alert Policy Guide: Remote access (request published over MQTT; policy check if Policy Manager is enabled; mTLS WebSocket to a Global Access Server on port 443; forwarding to the device; session end)",
            url="https://www.dell.com/support/manuals/en-us/secure-connect-gateway/scg_iapg/remote-access?guid=guid-81884bd2-7037-46c5-bbfe-a15dd2495bbd&lang=en-us",
        ),
        SourceLink(
            label="Dell — Infrastructure and Alert Policy Guide: Policy Manager for Secure Connect Gateway (HTTPS listener, default port 8443; polling and caching; ask-for-approval email; cached policy enforced when Policy Manager is unavailable; denying file transfers blocks alerts)",
            url="https://www.dell.com/support/manuals/en-us/secure-connect-gateway/scg_iapg/policy-manager-for-secure-connect-gateway?guid=guid-dbfc55c0-2e5d-443e-98e2-b6bfb42e4890&lang=en-us",
        ),
        SourceLink(
            label="Dell KB 000208160 — Secure Connect Gateway: invalid host and port details (enterprise servers and Global Access Servers on ports 443 and 8443; no TLS decryption)",
            url="https://www.dell.com/support/kbdoc/en-in/000208160/secure-connect-gateway-invalid-host-and-port-details-re-enter-details-and-try-again",
        ),
        SourceLink(
            label="Dell — Secure Connect Gateway Virtual Edition Troubleshooting Guide: network requirements (5700 web interface, 9443 device registration and alerts, 8443 MQTT over TLS outbound, 8443 to Policy Manager)",
            url="https://www.dell.com/support/manuals/en-us/secure-connect-gateway/scg_ve_tsg/network-requirements?guid=guid-d092009c-cd78-4acc-ac8c-b90f6162c907&lang=en-us",
        ),
        SourceLink(
            label="Dell — Policy Manager 5.x for Secure Connect Gateway User's Guide",
            url="https://www.dell.com/support/manuals/en-ca/secure-connect-gateway-ve/pm_5.x_ug/introduction",
        ),
        SourceLink(
            label="Dell Community — Remote access through the Secure Connect Gateway (Policy Manager is not required for remote access to work)",
            url="https://www.dell.com/community/en/conversations/secure-connect-gateway/remote-access-through-the-secure-connect-gateway/647fa33bf4ccf8a8de90c5de",
        ),
    ],
)


SUPPORT_INTRO_TITLE = L(
    novice="One broken disk, and who is allowed to call whom",
    plain="One failed drive, from alert to closed case",
    standard="A fault's life: every connection is opened from the inside",
    technical="SCG trace: alert, connect home, case, dispatch, MQTT request, policy, GAS tunnel, audit",
    expert="SCG fault-to-close trace",
)

SUPPORT_INTRO = L(
    novice=(
        "Follow one broken disk drive through a company's support "
        "arrangement with Dell. A drive inside a server fails. The server "
        "tells a piece of software called the Secure Connect Gateway, which "
        "runs in the company's own network. The gateway tells Dell. Dell "
        "opens a support case and posts a replacement drive. Then a Dell "
        "engineer asks to look at the server remotely, the company's own "
        "rules decide, a person at the company says yes, and the engineer "
        "does the work and leaves. Watch two numbers. The first counts "
        "connections that Dell started into the company's network. It "
        "reads zero at every step, even while a Dell engineer is working "
        "on the server, because every connection was started from inside "
        "by the gateway. The second counts minutes spent waiting for the "
        "company's approval. That one is not zero. It is the honest price "
        "of keeping the decision."
    ),
    plain=(
        "Follow one failed drive through Dell Secure Connect Gateway. The "
        "server's management controller raises an alert to the gateway "
        "inside the site. The gateway sends the alert and a collection of "
        "system data out to Dell, which opens a case and dispatches a "
        "part. A Dell engineer then requests a remote session; the request "
        "reaches the gateway over a connection the gateway already holds, "
        "the customer's policy asks an administrator, and on approval the "
        "gateway dials out to a relay. Watch inbound connections from Dell "
        "stay at zero on every step, and watch the approval wait, which is "
        "the cost of the control."
    ),
    standard=(
        "Follow one failed drive through Dell Secure Connect Gateway. The "
        "server's iDRAC raises an alert to the gateway, inside the site. "
        "The gateway forwards it to Dell over HTTPS on port 443, follows "
        "it with a collection of system state, and Dell's backend opens a "
        "case and dispatches a replacement. A Dell engineer then requests "
        "a remote session. The request is published to the gateway over "
        "the MQTT connection the gateway opened on port 8443; the gateway "
        "checks its cached Policy Manager rule, the rule asks the "
        "customer's administrator, and only after approval does the "
        "gateway dial out to a Global Access Server. Watch inbound "
        "connections from Dell read zero on every step, computed from who "
        "opened each connection in use, while outbound connections come "
        "and go. Watch approval wait, the counter that is allowed to be "
        "non-zero. This trace assumes Policy Manager is deployed with an "
        "ask-for-approval rule; without it the session would be audited "
        "but not asked about. Durations and sizes are illustrative."
    ),
    technical=(
        "Trace: steady heartbeat, drive fault, iDRAC alert to the gateway, "
        "connect-home on 443, collection upload, case creation, parts "
        "dispatch, session request over MQTT (8443), cached-policy check "
        "and human approval, gateway-initiated mTLS WebSocket to GAS on "
        "443, forwarded session, teardown and audit. A connection ledger "
        "classifies every active flow by initiator; inbound from Dell is 0 "
        "throughout. Assumes Policy Manager with ask-for-approval. Numbers "
        "illustrative."
    ),
    expert=(
        "Alert, connect home, case, dispatch, MQTT session request, "
        "policy, GAS tunnel, audit. Inbound from Dell 0 throughout; cost "
        "is the approval wait."
    ),
)
