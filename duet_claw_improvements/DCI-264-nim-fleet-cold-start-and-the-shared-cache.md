# DCI-264 NvidiaNIM's 30 GB download when a fleet starts at once: on a 10 Gb/s site uplink, 16 hosts pulling from the registry each take 384 s instead of 240 s, 64 take 1,536 s, and one pull into a shared cache then local reads beats it from 12 hosts on 1 Gb/s links (from 2 hosts on 25 Gb/s), while sending the registry 30 GB instead of N × 30 GB (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

NvidiaNIM's trace makes the download the honest cost of the design:
"Download — 30 GB into the cache, once", 240 s at the twin's 1 Gb/s link
(`DOWNLOAD_GB_PER_SECOND = 0.125`), then about 35 s to load (30 GB at
`LOAD_GB_PER_SECOND = 2.0` plus `BACKEND_INIT_SECONDS = 20`), and a restart
that downloads nothing because the cache is a host volume. That is one
host. When a team rolls a new model to a fleet, every host starts at
once, and the 240 s turns into a queue on the site's uplink.

This item adds a fleet calculation beside the single-host trace:

- **Direct:** every host pulls its own 30 GB from the registry through a
  shared uplink B. Each host gets min(b, B/N), so the time to the last
  download is 240 Gb / min(b, B/N).
- **Shared cache:** one pull of 30 GB into a site cache over the uplink
  (240/B s), then each host reads from the cache over the LAN at
  min(b, C/N), where C is the cache's serving rate.

With B = 10 Gb/s and C = 40 Gb/s (illustrative), time to the last host
ready (download plus the twin's 4 s of proxy, detect and select and 35 s
of load):

| Hosts N | Host link 1 Gb/s, direct | 1 Gb/s, shared cache | Host link 25 Gb/s, direct | 25 Gb/s, shared cache | Registry egress, direct |
|---|---|---|---|---|---|
| 1 | 279 s | 303 s | 63 s | 73 s | 30 GB |
| 4 | 279 s | 303 s | 135 s | 87 s | 120 GB |
| 8 | 279 s | 303 s | 231 s | 111 s | 240 GB |
| 16 | 423 s | 303 s | 423 s | 159 s | 480 GB |
| 32 | 807 s | 303 s | 807 s | 255 s | 960 GB |
| 64 | 1,575 s | 447 s | 1,575 s | 447 s | 1,920 GB |

The shared cache wins from **N = 12** on 1 Gb/s hosts and from **N = 2**
on 25 Gb/s hosts. On a slow host link the cache costs one extra 24 s pull
for small fleets; on a fast one the uplink is the bottleneck from the
second host. With the cache, the registry sends 30 GB whatever N is.

## Motivation

- The twin already teaches "the cache is outside the container, so a
  restart downloads nothing". The fleet case is the same lesson one level
  up: the cache can be outside the host, so a fleet downloads once.
- It turns the twin's single illustrative link into the operator's real
  question, "how long until all of them answer", with the crossover as
  the takeaway.
- No existing item covers NIM start-up: DCI-039 (Implemented) is KV-cache
  sizing; nothing else in the catalog names NvidiaNIM's download.

## Current state

- `NvidiaNIM/backend/app/engine.py` at `5f368ec`: `PROXY_SECONDS = 2.0`,
  `DETECT_SECONDS = 1.0`, `SELECT_SECONDS = 1.0`,
  `DOWNLOAD_GB_PER_SECOND = 0.125`, `LOAD_GB_PER_SECOND = 2.0`,
  `BACKEND_INIT_SECONDS = 20.0`; the `download` step (about line 606)
  states 30 GB and 240 s; the `restart` step reuses the cache.
- `NvidiaNIM/backend/app/models.py`: phases `stopped`, `download`,
  `restart` and the per-step cache fields (downloaded against cached).
- Two illustrative hosts (`HOST_A`, `HOST_B`); no fleet notion.

## Proposed design

- `backend/app/fleet.py` (pure):
  - `FleetInputs(hosts, host_link_gbps=1.0, uplink_gbps=10.0,
    cache_gbps=40.0, profile_gb=30)`; the profile size comes from the
    selected profile, not a new constant.
  - `direct(inp)` and `shared_cache(inp)` return
    `{download_s, ready_s, registry_gb}` for the last host, reusing the
    engine's own fixed and load seconds.
  - `crossover(inp)` returns the smallest N where the shared cache is
    faster.
- `/api/fleet` with the inputs as query parameters; the single-host trace
  is untouched.
- In the frontend, a small table beside the download step's counters,
  with the six-row default and a slider for N.

## Implementation steps

1. Look in NVIDIA's NIM documentation for how the model cache can be
   pre-filled and shared (a read-only mount, an offline cache, or a local
   mirror of the registry), and for any registry rate guidance; cite what
   exists and mark the rest as illustrative.
2. Write `fleet.py` and `tests/test_fleet.py` pinning the table above and
   the two crossovers (12 and 2).
3. Add `/api/fleet` and the table component.
4. Add one tour question: "Sixteen hosts start at once; why does the
   first one take longer than 240 s?"

## Acceptance criteria

- `direct` gives 240 s for N ≤ 10 at 1 Gb/s and 384 s at N = 16;
  `shared_cache` gives 264 s download at N ≤ 40 on 1 Gb/s.
- Ready times add exactly the engine's 4 s and 35 s; a change to those
  constants changes the table.
- Registry egress is N × profile size direct and one profile size with
  the cache.
- The existing golden is byte-identical.

## Effort estimate with reasoning

M (about 3 to 4 hours): one pure module with closed-form times, an
endpoint, a small table, and a short documentation search.

## Risks

- Uplink, cache and host-link rates are illustrative; they are inputs.
- Real registry downloads may be capped per client below b, which would
  favour the cache even more; the model has a slot for that cap but no
  figure yet.
- A shared cache is one more thing to fail; the twin should say the
  restart lesson still holds per host if the cache is copied locally
  first.

## Status history

- 2026-12-13: Proposed (00:00 ET slot). Constants read from `NvidiaNIM` at
  `add-ai-factory-twins` (`5f368ec`); fleet figures from a scratch
  calculation of the formulas above, all estimates.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
