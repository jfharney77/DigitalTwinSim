# DellSecureConnectGateway — support-connectivity digital twin

Same architecture as the other twins in this repo, applied to **Dell Secure
Connect Gateway (SCG) 5.x**: the on-premises software that connects a
customer's Dell servers, storage, networking and data-protection systems to
Dell's support backend. It is the successor to SupportAssist Enterprise
(retired July 31, 2022) and Secure Remote Services (retired January 31, 2024).
It ships as a virtual appliance (VMware, Hyper-V, KVM), as a container (Docker,
Podman, Kubernetes, OpenShift) and as a Windows or Linux application; it needs
no licence, only a Dell support contract on the monitored systems. The subject
is software, so the pattern is adapted as `DellCloudIQ/` adapts it: the
"anatomy" is a left-to-right map and the "power-on trace" is the life of one
hardware fault.

The one idea: **every connection is opened from the inside.** The gateway dials
out to Dell; Dell never dials in. Dell's security paper says so in terms: "All
communications ... are initiated outbound by the secure connect gateway" and
"The backend server can never initiate an inbound connection to the gateway
server." A remote support session is not an exception. The request reaches the
gateway as a message on a connection the gateway already holds, the gateway
checks the customer's policy, and then the gateway itself dials out to a relay
where the engineer's connection meets it.

The trace follows one failed drive in a PowerEdge server: iDRAC alert to the
gateway (inside the site) → alert and collection out to Dell → case opened →
part dispatched → engineer requests a session → the customer's policy asks a
person → the gateway dials the relay → session → closed and audited.

The hero counter is `inboundConnectionsFromDell`, which exists to be zero on
every step. It is computed. The map carries its connections as data
(`ANATOMY.flows`, each naming the region that opens it and the region that
accepts it); each trace step names the flows in use; and
`engine.connection_ledger()` classifies each by which side of the customer's
firewall opened it. The tests check both halves: connections demonstrably cross
(an outbound one is open on every step, two during the session, 12.5 MB sent),
and a flow drawn the other way really does move the counter. The second
counter, `sessionsWithoutPolicyApproval`, is opened minus approved, and a
doctored trace with the approval removed reads one.

The honest cost is waiting for a person. `approvalWaitMinutes` is the counter
that is allowed to be non-zero, and the approval step is the trace's unique
longest stage. The other cost is paid before the trace starts: Dell's own FAQ
says site preparation, meaning the firewall change, takes "days to potentially
months" on a first deployment.

`DellCloudIQ/` draws this whole product as one region on its telemetry path;
this twin is that region opened. `DellIDRAC/` is the source of the alert.
`DellFortZero/`'s policy decision point is the general form of the policy step.
`DellOpenManageEnterprise/`'s Services plugin is Dell's alternative path for a
server-only estate (alerting, dispatch and collection, without Policy-Manager-
governed remote sessions). `DellPowerProtect/`'s air gap is opened from the
vault side for the same reason this connection is opened from the customer's
side. The unbuilt `DellMDR/` spec is where Policy Manager's syslog stream would
go.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{PathView,AnatomyPage,
           CatalogPage,UseCasePage,SupportControls,SupportCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8086 background, frontend :5259
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8086` (override with `API_TARGET`).
  Trace endpoint is `GET /api/support` returning `SupportResponse`; also
  `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/health`, `/api/coverage`, `/api/storm`, `/api/heldline`, `/api/scenarios`. Pages: `/` (the fault's
  life), `#anatomy`, `#components`, `#usecases`, `#tour`, `#tour/<stepId>`,
  `#scenario=alert-storm`, `#approval/<coverage>/<day-HHMM>[/<timeout>]`, and
  `#phase=<name>` / `#step=N` deep links.

Phase order:
`watch → alert → forward → case → dispatch → request → policy → tunnel → session → closed`
(12 steps; `forward` and `policy` have two each).

## Where research changed the brief

- **Two outbound ports, not one.** The gateway uses 443 (HTTPS to Dell's
  enterprise servers; a mutually authenticated WebSocket to a Global Access
  Server for a session) and 8443 (MQTT over TLS, the standing subscription).
  `test_the_outbound_ports_are_443_and_8443` pins it. Port 8443 is what
  distinguishes SCG's requirements from Secure Remote Services' (Dell KB).
- **The outbound-only claim holds, and is Dell's.** It is stated in the
  security paper and matches the remote-access section of the Infrastructure
  and Alert Policy Guide. What "inbound" means needs care: the gateway does
  accept connections, from the customer's own devices inside the site (9443
  for most storage products, 5700 for its web interface). The zero is about
  the internet firewall.
- **Policy approval is optional.** Policy Manager is separate software that
  many customers do not deploy; Dell's material says remote access works
  without it and is then audited, with approval happening in Dell's backend,
  not at the customer. So "remote sessions without customer-policy approval =
  0" holds only for a deployment with Policy Manager and a rule other than
  always-allow. The trace assumes ask-for-approval and says so at every level;
  the catalog lists the other three configurations.
- **Remote sessions depend on the edition.** Remote support and Policy Manager
  exist only for the Virtual and Container editions. The Application edition
  has neither, so for it the last five phases do not exist.
- **How the request arrives.** The current guide says the backend publishes
  the request to the gateway over MQTT; the older security paper says it is
  queued until the gateway's heartbeat retrieves it. Both are
  gateway-initiated. The twin draws MQTT and mentions the older wording.
- **A failed drive may not need a session at all.** The trace includes one
  because it is the part a security review asks about, and the engineer
  region's description says that. Remote support on PowerEdge has to be
  enabled per device in the gateway's interface (Dell FAQ).

## Invariants (backend/tests)

Engine (`test_engine.py`):

- Shared trace invariants, determinism, AST purity (`random` banned too).
- **Dell never opens a connection in**: `inboundConnectionsFromDell == 0` and
  `inboundFirewallPortsOpened == 0` on every step.
- **Things demonstrably cross**: an outbound connection on every step, two
  during the session, one alert forwarded, more than 10 MB sent.
- **The ledger is recomputed from the map** in the test, without the engine's
  helper; **a flow drawn the other way moves the counter** (the session tunnel
  reversed reads inbound 1 on the steps that use it).
- The MQTT subscription is held on every step; outbound ports used end as
  exactly `[443, 8443]` and only grow.
- **No session opens without approval**: `sessionsWithoutPolicyApproval == 0`
  and `opened <= approved <= requested` on every step; **removing the approval
  makes it 1**.
- Session status runs `none → requested → approved → open → ended`; no session
  flow is active outside `open`.
- **The request arrives without a new connection from Dell**: at the request
  step the only firewall crossing is `mqtt-out`.
- The engineer reaches a device only through the gateway's proxy; the alert
  step lights only customer-side regions; case precedes dispatch and both
  precede the request.
- Every upload and every session event adds an audit record.
- **Waiting for a person is the longest stage**: unique max `cycleCost`, the
  only step that adds to `approvalWaitMinutes` (18), and the same 18 minutes
  appear on the elapsed clock.

Geometry (`test_anatomy.py`):

- The firewall is one narrow strip spanning the full height; every customer
  region is strictly left of it and every Dell region strictly right.
- The gateway's parts fill the gap between the monitored systems and the
  firewall.
- **Every flow across the firewall starts on the customer's side**, is drawn
  left to right, and **starts at the gateway and nowhere else**; the parts that
  dial out are the gateway's right-hand edge.
- Crossing ports are exactly `{443, 8443}`.
- Every flow touching a device or the iDRAC has the gateway at its other end.
- Policy Manager is drawn outside the gateway and the cache inside; the flow
  between them is opened by the gateway on 8443.
- The policy cache and audit log are the gateway's top row and the remote
  access proxy its bottom row.
- Both halves of a session arrive at the Global Access Server and nothing
  leaves it.
- The outbound-only claim is labelled as Dell's; Policy Manager is described
  as optional.

Tour (`test_tour.py`): the shared invariants; signature step
`opened-from-the-inside` pins the trace step labelled "Tunnel — the gateway
dials out to the relay Dell named" and frames the proxy, the firewall and the
relay; the longest stage has its own beat and lights no Dell region; beats
light only what the trace lights; the firewall is lit only on beats where
something crosses; scripts at levels 1/3/5.

## Sourced, illustrative, unpublished

**Sourced (Dell documents, in `anatomy.py` `sources`):** all communication
initiated outbound by the gateway, the backend never initiating inbound
(security white paper); outbound ports 443 and 8443 and the named enterprise
and Global Access servers, no TLS decryption (KB 000208160, troubleshooting
guide); MQTT over TLS on 8443, web interface on 5700, device registration and
alerts on 9443, Policy Manager on 8443 (troubleshooting guide, support matrix
as reported by search); the remote-access sequence, mTLS WebSocket to a GAS on
443, forwarding to the device, end on inactivity (Infrastructure and Alert
Policy Guide); Policy Manager as an optional HTTPS listener that the gateway
polls and caches, ask-for-approval emails, cache enforced when Policy Manager
is down, deny-file-transfer blocking alerts (same guide); editions, retirement
dates, remote support and Policy Manager limited to Virtual and Container
editions, TLS 1.3, multi-factor authentication for engineers, audit view,
predictive-case scope, Dell Connectivity Client, credential vaults, site
preparation time (customer FAQ, March 2026); certificate enrolment, TLS 1.2
cipher suites, US data centre (security white paper).

**Vendor claims, labelled as Dell's in the copy:** that the backend can never
initiate a connection; that Policy Manager audits cannot be edited; that the
system identifier is the only company information collected from devices.

**Illustrative (the twin's, not Dell's):** every duration (alert at +1 min,
case at +9, dispatch at +10, request at +40, the 18-minute approval wait, the
part fitted the next day), the 12 MB collection, the audit record counts, and
the three use-case organisations.

**Unpublished or not verified, and said so in the copy:** the gateway's
Policy Manager polling interval; the heartbeat interval; the session
inactivity timeout; how much per-command detail the audit holds; the port on
which a PowerEdge iDRAC's alert reaches the gateway (the flow carries no port
number; the copy says SNMP trap or Redfish event per Dell's support matrix).
The exact Policy Manager rule labels were not read from the user's guide:
"ask for approval" and "always allow" appear in Dell's guide and a Dell KB
title; "deny" is taken from the guide's wording about denying file transfers.

**Sources not opened directly:** the two Dell PDFs (security white paper,
customer FAQ) were downloaded and read as extracted text, not through a
browser. The Virtual Edition troubleshooting guide's port table, the 5.x
support matrix, the Policy Manager 5.x User's Guide and KB 000208160 were read
only as search-result summaries. The Virtual Edition User's Guide itself
(network requirements and its page on configuring Policy Manager) was not
opened. No press or trade coverage was used.

No product photos ship. Tour signature step: `opened-from-the-inside`.

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).

## A drive fails while the gateway restarts (`app/restart.py`, TI-052)

`GET /api/support?scenario=drive-fails-during-gateway-restart&transport=trap|redfish&outage=<seconds>`,
listed by `/api/scenarios`; UI `#scenario=drive-fails-during-gateway-restart&transport=...&outage=...`.
`outage` is how long the gateway stays away after the drive fails (default 480).
The usual trace is unchanged; the line about the two transports on its fault
step comes from `/api/scenarios`, not from the trace.

A trap is unacknowledged, so any outage loses it. A Redfish event is retried 3
times, 30 s apart (Dell defaults), so 90 s is delivered and 91 s is lost. After a
loss the twin shows the next monthly periodic collection and no case: Dell says
analysing a collection can open one, not that it would for a lost alert. So the
loss may turn out to be a delay.

Estimates: a 10-minute restart with the drive failing 2 minutes in, each attempt
failing at once, the event being dropped after the last retry, 15 days to the
next collection. No Dell document found says iDRAC can send acknowledged SNMP
informs, so there is no third transport. The retry defaults and the collection
schedule were read through fetch summaries on 2026-12-12. A search summary of
Dell KB 000190637 says alerts generated during an upgrade from SupportAssist
Enterprise are not processed; the article itself returned 404 and nothing relies
on it.

## The alert storm (`app/storm.py`, DCI-169)

400 servers raise one alert each, together. The gateway runs `c` collections at
a time, each taking `D` minutes, and finished collections share the uplink. The
last case opens at `max(K*D + r*s, N*s + D)`, with `K = ceil(N/c)`,
`r = N - (K-1)*c` and `s` the minutes one collection needs on the whole link.
`tests/test_storm.py` checks that formula against the event simulation. At the
defaults (12 MB illustrative; D = 4 min and c = 5 estimates; 20 Mbit/s) the
last case opens at 320 min and the collections set the wait.

Two things differ from the DCI-169 text. Its formula put one collection's
upload, not the last wave's `r`, in the first term, so at c = 20 it printed 20
and 80 min where the queue gives 21.6 and 81.6. And with arrivals spread out,
the all-at-once figure is a floor on the last case counted from the first
alert, not a ceiling.

Dell, read through fetch summaries on 2026-12-11: 8,250 devices per gateway and
up to 100 devices in one manual multiple-device collection (Virtual Edition
Troubleshooting Guide); automatic maintenance mode for a device with more than
nine alerts (REST API Guide). No collection duration, collection size,
concurrency limit or cross-device grouping was found, so the "one incident"
figure is a what-if. A search summary of a third-party copy of the User's Guide
mentions 10 parallel operations; the page returned 403 and nothing relies on it.

## The approval wait by who can answer (`app/coverage.py`, DCI-229)

The request arrives at some time of the week; the 18-minute reply runs only
while an approver is working. `GET /api/support?coverage=&requestAt=&timeout=`
shifts the approval's wait and the clock of the later steps; with none of them
the trace is unchanged. Requests spread evenly over the week (estimate) give a
mean wait of 857 min on office hours, 186 on extended hours and 18 on a 24-hour
rota. `tools/scg_approval_tables.py` samples the same table (200,000 requests,
seed 229). The DCI-229 text printed 19 and 31 min for the two rota rows; with
nothing uncovered the mean is the mean reply, 18 and 30.

Policy Manager's User's Guide (read through fetch summaries on 2026-12-11) says
administrators are emailed, each policy has a Pending Timeout in minutes, and an
unanswered request is denied and logged. No default timeout and no rota or
schedule feature was found. The coverage presets, arrival patterns and timeout
values are estimates or the reader's choice.

## What keeps the line held (`app/heldline.py`, DCI-349)

The trace keeps the gateway's MQTT connection on 8443 open on every step and
delivers the session request on it. `GET /api/heldline?keepalive=&idle=` asks
what holds that line through a firewall or NAT that forgets idle connections.
With keep-alive `K`, idle timeout `T`, the wait for a missing reply `D` and the
reconnect `R`: if `K < T` nothing waits; otherwise the line is dead from `T`
to `K + D + R` in each cycle, so the share of requests that wait is
`(K + D + R − T) / (K + D + R)`, the worst wait `K + D + R − T` and the mean
over all requests share × worst / 2. `tests/test_heldline.py` pins the DCI-349
table (27.9% and 93 s, 74.3% and 693 s, 62.5% and 583 s) and checks the closed
form against a second-by-second walk of one cycle. The read-out appears on the
`request` step (`#phase=request`), and the use case "A gateway behind a cloud
NAT" carries the table. The trace and its digest are unchanged.

Sourced, read 2026-12-19: MQTT 3.1.1 and 5.0 keep-alive rules (OASIS); Azure
Load Balancer and NAT Gateway default 4 minutes; AWS NAT gateway 350 seconds;
Google Cloud NAT 1,200 seconds; RFC 5382's floor of 2 hours 4 minutes.
Estimates: the gateway's keep-alive (60, 300, 900 s offered), `D` = 30 s,
`R` = 3 s and the 300-second heartbeat in the polling comparison. Dell's pages
returned 403 that day, and nothing the twin cites states any of them. Quoted,
not re-read: the one-hour enterprise firewall preset (Palo Alto's page
returned 404, Cisco's 403).

Two things differ from the DCI-349 text. AWS and Azure document that their NAT
gateways answer the next packet on a forgotten flow with a reset, so the
gateway would not wait `D`; the response carries a second set of figures with
`D` = 0 (20.8% and 63 s where the silent case gives 27.9% and 93 s). And a
Google Cloud NAT preset was added because its page was the third one read.
Whether a request sent to a dead line is kept or lost depends on Dell's
broker, which is not public; the waits assume it is kept and the notes say so.
