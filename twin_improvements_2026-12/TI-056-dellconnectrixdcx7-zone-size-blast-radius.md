# TI-056 DellConnectrixDCX7: A zone is also a notification list, so one big zone lets hosts address each other and makes every port flap everyone's problem
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin proves that nothing outside a zone is delivered. It never shows why zones are cut small. Add a zoning planner that takes a zoning style and counts what each style permits and what each disturbs.

## Current state
- `DellConnectrixDCX7/backend/app/engine.py` fixes `ZONES` to three two-member zones. `zoned(a, b, zones)` and `visible_targets(host, zones)` already accept another zone set, but nothing passes one.
- `catalog.py` says in prose that single-initiator zones avoid host-to-host addressing and cross-host RSCNs (registered state change notifications).
- No counter, step or page computes either quantity. No RSCN exists in the trace.

## Proposed design
- Pure module `zoning.py`:
  - `addressable_pairs(zones)`: unordered port pairs sharing a zone, split into host-target, host-host and target-target.
  - `rscn_recipients(port, zones)`: every other port that shares a zone with it.
  - `zones_for(style, hosts, targets)`: `one-zone`, `single-initiator` (one host plus its targets), `single-initiator-single-target`, `peer` (one target principal plus its hosts).
- Route `GET /api/zoning?style=&hosts=&targets=`; a panel on the trace page with a "flap this port" picker that rings the notified ports on the map.
- Results for the trace's 3 hosts and 2 array ports:

| Style | Allowed pairs | of which host-host | h3 flap notifies | s2 flap notifies |
|---|---|---|---|---|
| Today's three zones | 3 | 0 | 1 | 2 |
| One zone for everything | 10 | 3 | 4 | 4 |

- At 64 hosts and 4 array ports: one zone allows 2,278 pairs and each flap notifies 67 ports. One initiator and one target per zone makes 256 zones, 256 pairs, 4 recipients for a host flap and 64 for an array-port flap. Peer zoning gets the same pairs from 4 zones.
- Peer zones need their own rule: members talk to the principal, not to each other. `zoned()` today allows any two members, so `peer` must be modelled as a principal field, not as a plain zone.
- The default trace and `GET /api/fabric` stay byte-identical.

## Implementation steps
1. Write `zoning.py` with the four builders and two counters.
2. Add the route and a leveled explanation.
3. Add the panel and the flap highlight in `FabricView`.
4. Add one use-case sentence linking the storage planner to the counts.

## Acceptance criteria
- With today's `ZONES`, the counters give the first table row.
- `one-zone` gives n(n-1)/2 pairs and n-1 recipients for every port.
- `single-initiator` and `peer` give zero host-host pairs at any size.
- `peer` and single-initiator-single-target allow identical pair sets; only zone counts differ.
- `framesOutsideZone` stays 0 for every style.
- Engine purity holds for the new module.

## Sources to confirm
- Fibre Channel RSCN delivery scope (same-zone members only) and how Fabric OS applies it, from Broadcom's zoning administration guide.
- Peer zoning's principal/non-principal rule, same source.
- Do not quote a zone-database size limit without reading it.
- All host and port counts above are examples.

## Risks
- Real fabrics also send fabric-wide notifications for some events; say the count covers port state changes within zones.
- "Recipients" is not "outage": an RSCN costs a name-server re-query and possibly a brief I/O pause. Do not put a duration on it.
