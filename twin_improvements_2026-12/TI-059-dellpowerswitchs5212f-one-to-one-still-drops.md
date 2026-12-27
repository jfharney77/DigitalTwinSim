# TI-059 DellPowerSwitchS5212F: Non-blocking is a statement about totals, and one 100 Gb/s sender into one 25 Gb/s port still fills the buffer
- **Category:** Intelligence
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The signature step teaches that 300 down and 300 up means the uplinks are never the bottleneck. A reader can easily hear "this switch does not drop". Add a buffer planner with mismatched port speeds, where the 1:1 switch drops.

## Current state
- `DellPowerSwitchS5212F/backend/app/engine.py`: `burst_absorb_ms(senders, port_gbps, buffer_mb)` assumes every sender runs at the receiver's speed. It gives 1.024 ms for 11 servers into one.
- The `burst` step parks 18.75 MB over 0.6 ms and drops nothing. Traffic from the 100 Gb/s uplinks is never part of it.
- The prose does say "oversubscription is about uplinks; incast is about one port". It does not cover a single fast sender into a slow port.
- The tour says of the 1:1 sum that "the switch is never the bottleneck".

## Proposed design
- Pure function `fill_time_ms(ingress_gbps, egress_gbps, buffer_mb) = buffer × 8 / (ingress − egress)`, with infinity when ingress does not exceed egress.
- A panel: pick the sources (servers at 25, uplinks at 100), one receiver, and a burst length. Show fill time, megabytes parked and megabytes dropped.
- Results from the twin's own 32 MB, all upper bounds:

| Into one 25 Gb/s server | Fill time | 0.6 ms burst |
|---|---|---|
| 11 servers (today's step) | 1.02 ms | fits |
| one 100 Gb/s upstream sender | 3.41 ms | fits, drops after 3.4 ms |
| two uplinks (the VLT pair's) | 1.46 ms | fits |
| 11 servers and two uplinks | 0.57 ms | 33.75 MB wanted, drops 1.75 MB |

- Correct the tour sentence to "the uplinks are never the bottleneck".
- The default trace stays byte-identical; only tour text changes.

## Implementation steps
1. Add the function beside `burst_absorb_ms` and pin the four rows.
2. Add `GET /api/buffer` and the panel.
3. Edit the tour script and check its level variants stay distinct.
4. Accept the golden digest for the tour change, with the reason.

## Acceptance criteria
- `fill_time_ms(275, 25, 32)` equals `burst_absorb_ms(11, 25, 32)`.
- Ingress at or below egress never drops for any burst length.
- The four table rows are reproduced to two decimals.
- Dropped MB equals `max(0, (ingress − egress) × t / 8 − 32)`.
- No answer string claims the switch cannot drop.

## Sources to confirm
- 32 MB and the port speeds are already sourced in the module.
- Per-port and per-queue buffer limits on this ASIC are not published here; every time above is a ceiling and must say so.
- Flow control and congestion marking, which would slow the sender instead of dropping, are not modelled; name them.

## Risks
- A real TCP sender backs off; present the figures as what an unreacted burst does in its first milliseconds.
- "Upstream sender" assumes the far switch can deliver 100 Gb/s of traffic for one host. Say it is the case of a storage or backup server upstream.
