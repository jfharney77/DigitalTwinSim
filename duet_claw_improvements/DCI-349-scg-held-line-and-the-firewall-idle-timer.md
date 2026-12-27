# DCI-349 The line DellSecureConnectGateway holds only stays held if something crosses the firewall more often than the firewall forgets: with a 60-second keep-alive no common idle timeout ever cuts it, but at 300 s behind a 4-minute cloud NAT about 28 % of Dell's requests land on a dead line and wait up to about 93 s, at 900 s about 74 % wait up to about 11.5 minutes, and the heartbeat on the other connection does not help, because the firewall keeps state per connection (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

DellSecureConnectGateway's one idea is that every connection is opened
from the inside. The trace keeps one standing flow open on every step
(`STANDING_FLOWS = ["mqtt-out"]` in `engine.py`), and the `request` step
is titled "Session requested — the message arrives on a line the gateway
holds". The twin never asks what keeps that line held.

A stateful firewall or NAT in the customer's path remembers each
connection only while traffic crosses it. After its idle timeout it
forgets the connection without telling either end. From then on Dell's
broker can publish, but nothing reaches the gateway, and the gateway
does not know until its own next packet goes unanswered. The defence is
the MQTT keep-alive: the client must send something at least every
`K` seconds, and as long as `K` is shorter than the firewall's idle
timeout the line never goes idle long enough to be forgotten.

Add a small, pure "held line" model to the twin: given the keep-alive
`K`, the firewall's idle timeout `T`, the time the gateway takes to
notice a dead line `D` and to reconnect `R`, return the share of Dell's
messages that arrive on a dead line and how long they wait. Show it as a
read-out on the `request` step and as a use-case card, beside the older
model Dell's paper describes (a request queued until the next heartbeat
collects it), so the reader can compare a held line with polling.

## The model (estimates; SCG's own intervals are unpublished)

**Never idle.** If `K < T` the firewall's timer is reset before it runs
out; the line is held and a message is delivered at once (network time
only).

**Idle-killed.** If `K ≥ T` and nothing else crosses, every quiet spell
kills the line at `T`. The gateway's next keep-alive at `K` gets no
answer; it waits `D` for the reply it should have had (MQTT 3.1.1 asks
the client to close the connection if it does not get a PINGRESP "within
a reasonable amount of time"), then reconnects in `R` (TCP, TLS with
mutual certificates, subscribe). The cycle repeats with period
`K + D + R`, and the line is dead from `T` to `K + D + R` in each cycle.
For a message arriving at a uniformly random moment:

```
dead share   q = (K + D + R − T) / (K + D + R)
mean wait    W̄ = q · (K + D + R − T) / 2
worst wait   W_max = K + D + R − T
```

With `D = 30 s` and `R = 3 s` (estimates):

| Keep-alive K | Idle timeout T | Dead share | Mean wait | Worst wait |
|---|---|---|---|---|
| 60 s | 240 s, 350 s, 3,600 s | 0 | 0 | 0 |
| 300 s | 240 s | 27.9 % | 13 s | 93 s |
| 300 s | 350 s or 3,600 s | 0 | 0 | 0 |
| 900 s | 240 s | 74.3 % | 257 s | 693 s |
| 900 s | 350 s | 62.5 % | 182 s | 583 s |
| 900 s | 3,600 s | 0 | 0 | 0 |

The three idle timeouts stand for a cloud load balancer or NAT with a
four-minute default, a cloud NAT gateway with a 350-second timeout, and an
enterprise firewall's one-hour TCP default. All three are commonly
documented defaults to be re-read from each vendor's page in step 1, not
facts taken from this run.

**Whether the message survives.** If Dell's broker keeps the gateway's
session (persistent session, QoS 1 or 2), the message is delivered after
the reconnect and the table's waits apply. If not, a message published to
a dead line is lost and Dell has to resend; the wait becomes Dell's resend
interval. The twin says which case it assumes and why.

**Polling, for comparison.** Dell's older security paper, which the twin
already quotes, describes a request "queued until the gateway's next
heartbeat collects it". With heartbeats every `H`, the wait is uniform on
`[0, H]`: mean `H/2`, worst `H`. At `H = 300 s` that is 150 s on average
for every request, against 0 for a held line with `K < T`. Polling never
depends on the firewall's memory; a held line is faster and only as
reliable as `K < T`.

**The heartbeat on the other connection does not help.** The gateway's
HTTPS traffic on 443 (alerts, collections, heartbeats) is a different
connection, and a stateful firewall keeps state per connection (per
source and destination address and port). Busy 443 traffic does nothing
for the MQTT connection on 8443.

## Motivation

- The twin's argument rests on a connection held from the inside. A
  reader who runs a gateway behind a cloud NAT can be told "Dell can
  always reach you" by the trace and find otherwise; the model says
  exactly when that is true.
- It turns a protocol detail (keep-alive) into a visible trade: shorter
  keep-alive costs a few bytes a minute and buys immediate delivery.
- DCI-169 (alert storm, time to the last case) and DCI-229 (waiting for
  an approver) price two other waits in this twin; this is the wait
  before either, and neither item models the connection.

## Current state

- `DellSecureConnectGateway/backend/app/engine.py`: `STANDING_FLOWS =
  ["mqtt-out"]`, open on every step; `direction()` classifies flows as
  outbound, inbound or internal from who opens them; the hero counter
  `inboundConnectionsFromDell` is 0 on every step. The `request` step
  delivers the session request on the held line with no time cost.
- `DellSecureConnectGateway/backend/app/anatomy.py`: the communications
  manager holds "HTTPS on port 443 ... for alerts, collections and
  heartbeats, and MQTT over TLS on port 8443 for messages coming back,
  including remote-session requests"; the MQTT region notes Dell's older
  paper's "request queued until the gateway's next heartbeat" model; the
  Policy Manager region says "Polling interval unpublished." Nothing
  models an idle timeout or a keep-alive.
- `DellSecureConnectGateway/frontend/src/components/PathView.tsx` draws
  the flows; `SupportCounters.tsx` the counters.

## Proposed design

- `backend/app/heldline.py` (pure): `held(k, t) -> bool`,
  `dead_share(k, t, d, r)`, `mean_wait(k, t, d, r)`,
  `worst_wait(k, t, d, r)`, `poll_wait(h)`; constants with
  `estimated=True` and source notes (`keepalive_s`, `detect_s`,
  `reconnect_s`, `heartbeat_s`) and a small table of idle-timeout presets
  with their vendor and a "to confirm" flag.
- `GET /api/heldline?keepalive=&idle=` returns the table rows and the
  chosen row. The trace stays unchanged and its digest pinned.
- UI: on the `request` step, a one-line read-out under the counters:
  "Line held: Dell's request arrives at once (keep-alive 60 s, firewall
  forgets after 240 s)", with two selects (keep-alive, firewall) that
  switch it to "28 % of requests wait, up to 93 s" and so on. One new
  use-case card, "Behind a cloud NAT", carrying the table.
- Leveled copy at five levels; every number labelled as an estimate,
  since Dell publishes neither SCG's keep-alive nor its heartbeat
  interval.

## Implementation steps

1. Read SCG 5.x's documentation and Dell's current security paper for
   any stated keep-alive, heartbeat or reconnect behaviour; read the
   MQTT 3.1.1 and 5.0 keep-alive sections (client PINGREQ, the server's
   1.5 × keep-alive rule); read two cloud providers' NAT and load-balancer
   idle-timeout pages and one enterprise firewall's default TCP timeout.
   Replace each estimate or keep it labelled.
2. Write `heldline.py` and tests pinning the table (dead shares 27.9 %,
   74.3 %, 62.5 %; worst waits 93, 693, 583 s; zero rows) and the
   identity `q = 0` whenever `K < T`.
3. Add the endpoint, the read-out on the `request` step and the use-case
   card; prove the trace's golden digest unchanged.
4. Add one tour sentence on the `request` step: the line is held because
   the gateway keeps talking.

## Acceptance criteria

- For every `K < T` the model returns 0 dead share and 0 wait.
- The table above is reproduced exactly from the stated inputs.
- The UI never says Dell's keep-alive or heartbeat interval is a fact
  unless step 1 finds it published.
- The read-out states that 443 traffic does not keep the 8443 line
  alive.
- `GET /api/frame` (or the twin's trace endpoint) and its digest are
  unchanged.

## Effort estimate

M, about 4 hours: a pure module of five short functions, one endpoint, a
read-out and a card. Step 1's reading is most of the uncertainty; if SCG
publishes nothing, the item ships with labelled estimates.

## Risks

- Some firewalls send a reset when they drop state, or the client's TCP
  keep-alive (separate from MQTT's) may already hold the line; then the
  "silent" case does not arise. The model should say it covers the
  silent drop only.
- Dell's broker behaviour (persistent sessions, message expiry) is not
  public; the twin must present both cases rather than pick one.
- Real `D` depends on the client library; 30 s is an estimate.

## Status history

- 2026-12-15: Proposed (catalog run, 20:00 ET slot). Table from a scratch
  calculation on the stated estimates; idle-timeout defaults are recalled
  vendor defaults to be confirmed in step 1, not read this run.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
