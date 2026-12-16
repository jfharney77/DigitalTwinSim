# TI-052 DellSecureConnectGateway: an alert sent while the gateway is down can vanish, depending on how it was sent
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin says the gateway queues events when the network to Dell is down. The first hop, iDRAC to
gateway, has its own gap when the gateway itself is restarting.

## Current state
- `DellSecureConnectGateway/backend/app/engine.py`: the fault step sends an SNMP trap or a Redfish
  event to the listener; the next says events queue on network failure (gateway to Dell).
- `anatomy.py`'s flow is labelled "SNMP trap or Redfish event". The two are treated as equal.
- One gateway, on the customer's hypervisor. No scenario takes it down.

## Proposed design
`GET /api/support?scenario=drive-fails-during-gateway-restart&transport=trap|redfish`.
Steps: gateway reboots for an update; a drive fails; the alert is sent; gateway returns; then
- `trap`: unacknowledged UDP, nothing retries. No case until the next scheduled collection, if that
  collection raises one (to be confirmed), otherwise until a person notices.
- `redfish`: the sender retries a limited number of times at an interval; delivered if the outage is
  shorter than the retry window, else lost.
State adds `alertsSent`, `alertsReceived`, `alertsLost`, `minutesDegradedUnreported`.
The PathView greys the gateway and shows the alert stopping at the firewall's inside. The hero zero
(inbound from Dell) stays zero throughout. Default trace byte-identical.

## Implementation steps
1. Read Dell's iDRAC and SCG guides on alert retry and on scheduled collections.
2. Add the scenario module, list route and 404.
3. Five-level prose, `#scenario=` link, `smoke.json`.
4. Add one line to the fault step naming the two transports' difference.

## Acceptance criteria
- `alertsSent == alertsReceived + alertsLost` on every step.
- With `redfish`, an outage shorter than the retry window loses nothing; one second longer loses it.
- With `trap`, any overlap loses it.
- `inboundConnectionsFromDell` stays 0.
- The default trace digest is unchanged.

## Sources to confirm
- Redfish EventService retry attempts and interval: DMTF's schema defines the settings; iDRAC's
  defaults must be read from Dell, not assumed.
- Whether iDRAC can send acknowledged SNMP informs. If it can, add the third transport.
- Restart duration and collection schedule are estimates.

## Risks
- If Dell's collection does re-detect failed parts, the lesson becomes delay, not loss; write the
  copy after step 1.
- DCI-169 (alert storm) and DCI-229 (approval wait) sit later in the path; no overlap.
