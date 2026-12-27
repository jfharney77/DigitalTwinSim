# DCI-324 What zoning style costs the director in DellConnectrixDCX7: on a full 384-port ED-DCX7 (320 hosts, 64 array ports, two array ports per host), one big zone makes a boot storm send 73,536 state-change notices and return about 18.9 million directory entries, against 640 notices and 4,160 entries with single-initiator or peer zones, and one flapping host link notifies 766 ports instead of 4

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

DellConnectrixDCX7's catalog already explains, in prose, that membership
changes go out as registered state change notifications (RSCNs) to the
ports zoned with the one that changed, that single-initiator zones mean
"no cross-host RSCNs", and that peer zones give the same isolation with
far fewer zones (`backend/app/catalog.py`, the zoning entries). Nothing
computes it. The trace's three hosts and two array ports are too small
for the difference to show.

This item adds a pure, closed-form RSCN model and a scaled scenario on a
full chassis, using the twin's own rule (`zoned`, zone-filtered
notification) and three zoning styles:

| Style | Zones | RSCNs, boot storm | Directory entries returned | RSCNs per host link bounce |
|---|---|---|---|---|
| One zone, all 384 ports | 1 | 73,536 | 18,874,240 | 766 |
| Single initiator (host + its 2 array ports) | 320 | 640 | 4,160 | 4 |
| Peer zone per array port (principal = array port) | 64 | 640 | 4,160 | 4 |

One big zone sends **115 times** the notices. If the active control
processor answers about 1,000 name-server queries a second (an estimate;
Fabric OS publishes no such figure that this run found), the storm's
queries take about 74 s to drain with one zone and about 1 s otherwise.

## Motivation

- It turns the twin's best-practice prose into a number a SAN admin can
  check, on the twin's real product scale (Dell lists 384 64G ports with
  48-port blades, per the twin's README).
- It explains *why* "one zone for everything" is unsafe even when every
  port is trusted: notification load is quadratic in zone size, and every
  host bounce disturbs every other host's I/O path with a rescan.
- It complements DCI-148 (slow drain, the data plane) with the control
  plane, and DCI-321 (who knows whom) with what it costs to tell them.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellConnectrixDCX7/backend/app/engine.py`: `ZONES` (three
  single-initiator zones), `zoned(a, b, zones)`, `visible_targets`. The
  trace has a `nameserver` and a `zoning` phase but no notification count.
- `catalog.py` describes RSCNs, single-initiator zoning, and peer /
  target-driven zoning in text.
- No RSCN or name-server load figure exists anywhere in the repo
  (`git grep -i rscn` finds only the catalog prose and the glossary).

## Proposed design

### Model

Let N hosts and M array ports log in to one fabric, array ports first,
then hosts one at a time; each host is zoned to `t` array ports, spread
round-robin, so each array port serves `h = N t / M` hosts. A login by
port `x` sends one RSCN to every logged-in port that shares a zone with
`x` and is notified under that zone type (in a peer zone, non-principal
members are not notified about each other). Each notified port queries
the name server and receives the logged-in ports it may see.

**One zone.** Array port j's login notifies the j − 1 array ports before
it; host k's login notifies M + k − 1 ports:

```
RSCN = Σ_{j=1..M} (j − 1) + Σ_{k=1..N} (M + k − 1)
     = M(M − 1)/2 + N M + N(N − 1)/2
entries ≈ Σ (peers notified × peers each sees) + the joiner's own query
```

**Single initiator or peer zones.** A host's login notifies only its `t`
array ports; array ports are in no zone together:

```
RSCN = N t
entries = M · Σ_{i=1..h} i + N t
```

**Link bounce.** A logout and a login each notify the same set:
`2 (N + M − 1)` for one zone, `2 t` otherwise.

With N = 320, M = 64, t = 2 (h = 10): one zone 2,016 + 71,520 = 73,536
RSCNs and 18,874,240 entries; single initiator 640 and 4,160. The twin's
own cast (three hosts, two array ports, one array port per host) gives 3
notices with its three single-initiator zones and 1 + 6 + 3 = 10 if all
five ports shared one zone; a test pins both against the brute-force count.

### Algorithm (also the test oracle)

A brute-force simulator: keep the set of logged-in ports; for each login
in order, notify each logged-in `y` with `notified(x, y, zones)`, and
for each notified `y` add `len([z for z in logged_in if visible(y, z)])`
entries. The closed forms must equal it on random small fabrics
(property test, N ≤ 12, M ≤ 6, all three styles).

### Data model

```python
class ZoningStyle(str, Enum): one_zone, single_initiator, peer

class RscnLoad(CamelModel):
    style: ZoningStyle
    zones: int
    rscn_boot: int
    entries_boot: int
    rscn_per_bounce: int
    drain_seconds: float        # at ns_queries_per_sec (estimate)

class RscnModel(CamelModel):
    hosts: int = 320
    array_ports: int = 64
    targets_per_host: int = 2
    ns_queries_per_sec: float = 1000.0   # estimate
    rows: list[RscnLoad]
```

Returned from `GET /api/rscn` and as an optional `rscn` block on the
fabric response; the trace and goldens are untouched.

### Frontend

A small `RscnPanel` under the fabric map: three bars on a log scale for
notices and for entries, a slider for hosts (8 to 320) that refetches,
and one sentence: "One zone: every host bounce makes 766 ports rescan."

## Implementation steps

1. Look for Broadcom or Dell documentation of Fabric OS name-server and
   RSCN handling (rates, RSCN suppression options, peer-zone principal
   rules); cite what exists and keep the rate as an estimate if nothing
   does.
2. Write `backend/app/rscn.py`: `notified`, `brute_force_storm`,
   `closed_form_storm`, `bounce`, `rscn_model`.
3. Tests: closed form equals brute force on random small fabrics; the
   default table above is pinned; one-zone RSCNs grow as N²/2 and the
   other two as N t; peer and single-initiator rows are equal in notices
   and differ only in `zones` (64 against 320).
4. Endpoint and optional response block; `RscnPanel`; a use case
   ("Why not one zone for everything?") in `usecases.py`.

## Acceptance criteria

- The default table reproduces exactly: 73,536 / 18,874,240 / 766 for one
  zone; 640 / 4,160 / 4 for the other two; zone counts 1, 320, 64.
- The brute-force and closed-form counts agree on every random case.
- The fabric trace's goldens are unchanged.
- The query rate is labelled an estimate wherever it appears.

## Effort estimate

M (about 4 to 5 hours): the model is closed-form and its oracle is a
twenty-line simulator; the rest is an endpoint, a panel and a use case.

## Risks

- Real fabrics coalesce and can suppress RSCNs (per-port RSCN suppression,
  delayed delivery); the model counts notices before any suppression and
  must say so.
- Hosts may log in in parallel; order changes the entry count slightly but
  not the notice count for one zone (each pair is notified once whichever
  logs in second), which a test can show.
- Directory entries are counted, not bytes; a GID_FT-style response size
  per entry would need a source.

## Status history

- 2026-12-15: Proposed (catalog run, 00:00 ET slot). Counts computed with
  the closed forms above for N = 320, M = 64, t = 2; zoning rule and
  terminology from `DellConnectrixDCX7/backend/app/engine.py` and
  `catalog.py` on `add-ai-factory-twins` (`5f368ec`).
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
