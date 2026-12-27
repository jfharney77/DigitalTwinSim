# DCI-284 What telemetry streaming costs in DellIDRAC: at one report a second a server sends about 0.8 Mb/s, so 48 servers use under 4 % of a 1 GbE management uplink, and the real bill is the 8.6 TB a day of JSON a 1,000-server fleet's collector must parse into about 48 GB of stored samples

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

DellIDRAC's catalog presents telemetry streaming as the Datacenter
licence's headline feature ("high-rate metric reports pushed to" a
collector) and its use cases mention fleet telemetry, but the twin puts
no number on it. The questions a buyer asks are numeric: how short an
interval can I afford, does it load the management network, and what
does the collector need?

This item adds a small, pure budget model:

- **Per server on the wire:** `M` metric values per report × `B` bytes
  per value in Redfish JSON ÷ interval.
- **Per management switch:** servers per switch × that rate, against the
  uplink.
- **Per fleet at the collector:** JSON bytes to parse per second, and
  samples per second to store after time-series compression.

With the defaults below (all estimates, labelled), the answer is that
the network is never the limit, which agrees with DCI-262's finding that
a 48-port 1 GbE management switch runs out of ports long before
bandwidth. What grows is parsing and storage.

## Motivation

- The twin already has the PowerSwitch S3248T-ON story (DCI-262) for
  the management network and the predictive-failure model (DCI-004)
  that wants high-rate fan and PSU data. Telemetry streaming is the
  pipe between them, and it is unmeasured.
- The interval is the one knob an operator turns, and its cost is not
  where intuition puts it.

## Current state

- `DellIDRAC/backend/app/catalog.py`: Datacenter tier summary
  ("Enterprise plus telemetry streaming and advanced thermal/power"),
  capability `lc-telemetry` "Telemetry streaming".
- `DellIDRAC/backend/app/usecases.py`: management scenarios including
  telemetry; no figures.
- `DellIDRAC/backend/app/predictive.py`, `prognostics.py`: DCI-004's
  daily fan and PSU model (`N_DAYS`, seeded noise).
- No bandwidth, report-size or collector figures in the twin.

## Proposed design

### Model (scratch figures, every constant an estimate)

Defaults: `M` = 400 metric values per report cycle across the enabled
reports (sensors, power, thermal, CPU, memory, NIC, drive; estimate,
read Dell's iDRAC9 Telemetry Streaming reference guide for the report
list and per-report metric counts before quoting); `B` = 250 bytes per
`MetricValue` object (id, property path, value, timestamp; estimate,
measure on a captured report).

| Interval | Per server | 48 servers on one 1 GbE uplink |
|---|---|---|
| 1 s | 0.800 Mb/s | 38.4 Mb/s (3.84 %) |
| 5 s | 0.160 Mb/s | 7.7 Mb/s (0.77 %) |
| 60 s | 0.013 Mb/s | 0.6 Mb/s (0.06 %) |

A 1,000-server fleet at 1 s: 400,000 samples/s; 100 MB/s of JSON
(8.64 TB a day) for the collector to parse, about one core at an assumed
100 MB/s of JSON per core; stored at an assumed 1.4 bytes a sample
after delta-of-delta and XOR compression (the Gorilla paper's figure,
recalled; confirm), about 48 GB a day. The ratio between what the wire
carries and what is kept is about 180 to 1.

The binding limits therefore order as: the iDRAC's own minimum interval
per report (Dell documents per-report limits; read them, the twin must
not invent them), then collector parse CPU, then retention storage, and
only last the network.

### Twin changes

- `DellIDRAC/backend/app/telemetry.py`: pure `TelemetryBudget(metrics,
  bytes_per_value, interval_s, servers_per_switch, uplink_gbps,
  fleet_servers, parse_mb_s_per_core, stored_bytes_per_sample)` with
  `per_server_mbps`, `uplink_share`, `collector_cores`,
  `stored_gb_per_day`, `json_tb_per_day`, and `binding_limit` (which of
  the four bites first, given Dell's per-report minimum intervals as a
  table with sources).
- `GET /api/telemetry?interval=…&fleet=…` returning the table rows.
- A "Telemetry budget" panel on the catalog page under the Datacenter
  tier: an interval slider (1 s to 300 s, snapping to Dell's allowed
  values) and four bars (uplink, parse cores, storage per day, iDRAC
  minimum) that show which one binds.

## Implementation steps

1. Read Dell's iDRAC9 Telemetry Streaming documentation (report list,
   metric counts, minimum intervals) and record each with URL and date
   in `DellIDRAC/sources.json`.
2. Capture or find a sample metric report to measure `B`; if none is
   available, keep 250 B as an estimate.
3. Write `telemetry.py` with tests pinning the table above.
4. Add the endpoint and panel; add a tour step that points the reader
   from DCI-004's daily model to the interval it would need.

## Acceptance criteria

- `telemetry.py` tests reproduce 0.800 / 0.160 / 0.013 Mb/s and 3.84 %
  at 48 servers on 1 GbE, and 8.64 TB / 48.4 GB a day at 1,000 servers
  and 1 s.
- `binding_limit` names the network last for every interval from 1 s to
  300 s with the defaults.
- Every Dell figure cites a Dell page; every other number is marked as
  an estimate in the panel.

## Effort estimate with reasoning

M (about 4 to 6 hours): one pure module with tests, one endpoint, one
panel; most of the time is reading Dell's telemetry reference for the
report list and minimum intervals.

## Risks

- `M` and `B` vary by a factor of several with the reports enabled and
  the server's configuration; the panel must show them as inputs.
- Dell may stream reports in batched or compressed form in later
  firmware; if so, `B` falls and the lesson strengthens.
- The collector figure depends entirely on the software; it is given as
  a rate per core input, not a product claim.

## Status history

- 2026-12-13: Proposed (16:00 ET slot). `catalog.py`, `usecases.py` and
  the predictive modules read on `add-ai-factory-twins` `5f368ec`;
  figures from a scratch script, all estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
