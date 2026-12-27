# DCI-199 Pin once or pin per message, in NvidiaConnectX8: an 8 ms registration beside a 10 ms 1 GB write leaves 444 of 800 Gb/s when every message pins, an LRU registration cache whose hit rate Che's approximation gives (about 61 % for 64 of 192 buffers), and pipelining that hides the pin entirely while it is shorter than the transfer

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

The ConnectX-8 twin's honest cost of RDMA is setup: registration pins a
buffer and programs the translation tables (`REGISTER_MS = 8`, inside
NVIDIA's "up to milliseconds"), and the trace's `reuse` step shows a
second tensor skipping it. Real applications send from many buffers, not
one. If each send registers its buffer, the pin sits in the data path;
libraries therefore keep a registration cache. This item answers three
questions from the twin's own constants: what per-message pinning costs,
how big the cache must be for a given buffer mix, and when pipelining
makes the cache unnecessary.

## The model (twin constants: 800 Gb/s, 1 GB messages, 8 ms pin)

- Transfer of one 1 GB message: `transfer_ms(1) = 10 ms`.
- Pin on every message, serialized: 10 + 8 = 18 ms, so the link delivers
  10 / 18 = 55.6 %, **444 Gb/s**.
- With an LRU cache holding C of K buffers and hit rate h: per-message
  time 10 + (1 − h) · 8 ms.
- Che's approximation for LRU with request probabilities pᵢ: find the
  characteristic time T with Σ (1 − e^(−pᵢT)) = C; then
  h = Σ pᵢ (1 − e^(−pᵢT)).
- **Pipelining:** if the next buffer is pinned while the current one
  transfers, the pin is hidden whenever pin ≤ transfer, that is for
  messages of at least 0.8 GB at 8 ms per pin. Below that the exposed
  part is pin − transfer per miss.
- Single-message break-even against the socket path (10 GB/s host
  copies): 108 + 10 s = 100 s ⇒ s = 1.2 GB, matching the README's "about
  a gigabyte or less".

## Worked case (K = 192 one-gigabyte buffers, Zipf popularity; buffer mix is illustrative)

| Cache C (GB) | h, α = 0.8 | Per msg (ms) | Link share | h, α = 1.0 | Link share |
|---|---|---|---|---|---|
| none | 0 | 18.0 | 55.6 % | 0 | 55.6 % |
| 16 | 0.267 | 15.9 | 63.0 % | 0.422 | 68.4 % |
| 32 | 0.418 | 14.7 | 68.2 % | 0.573 | 74.5 % |
| 64 | 0.609 | 13.1 | 76.2 % | 0.733 | 82.4 % |
| 128 | 0.845 | 11.2 | 89.0 % | 0.902 | 92.7 % |
| 192 (all) | 1 | 10.0 | 100 % | 1 | 100 % |

A seeded LRU simulation (200,000 requests, α = 0.8) gives h = 0.419 at
C = 32 and 0.611 at C = 64, within 0.002 of Che's values.

The point for the twin: a cache sized to a third of the buffers still
leaves a quarter of the link on the table at α = 0.8, while pipelining the
pin recovers all of it for 1 GB messages. Registering the whole pool once
at startup (what the `reuse` step already implies) beats both whenever the
pool fits the pinnable limit.

## Motivation

The twin teaches that "the kernel leaves the data path" and that setup is
the price. It never shows what happens when setup returns to the data
path, which is the most common way real RDMA code loses bandwidth. The
cache and the pipelining rule are the two answers engineers reach for.

## Current state

- `NvidiaConnectX8/backend/app/engine.py`: `REGISTER_MS = 8`,
  `SETUP_MS = 108`, `transfer_ms`, `socket_transfer_ms`, `PathModel`
  published as `arithmetic`; `anatomy.py`: `LINK_GBPS = 800`.
- `future_enhancements/51` adds a `registration-fails` scenario (pin
  refused); nothing models a cache or per-message pinning.

## Proposed design

- `backend/app/regcache.py` (pure): `che_hit_rate(probs, capacity)`,
  `zipf(k, alpha)`, `per_message_ms(msg_gb, hit, pipelined)`,
  `link_share(...)`, and `plan(k, alpha, capacities, msg_gb)`.
- `GET /api/regcache` and a `CachePanel`: sliders for buffers, Zipf
  α, cache size and message size, a pipelined switch, and the table.

## Implementation steps

1. Write `regcache.py` with tests: Che equals a seeded LRU simulation to
   within 0.01 on three cases; link share 55.6 % with no cache; 100 % when
   C = K; pipelined share 100 % at 1 GB and below 100 % at 0.5 GB.
2. Pin the table above; `transfer_ms` is called, not re-derived.
3. Add the endpoint and panel; label the buffer mix as illustrative and
   `REGISTER_MS` as "the twin's choice inside NVIDIA's bound".
4. Read NVIDIA's GPUDirect RDMA guide (registration cost against region
   size, BAR1 limits) and note whether pin time scales with size; if it
   does, make `REGISTER_MS` a function of size and re-pin.

## Acceptance criteria

- The six-row table and the break-even 1.2 GB pinned in tests.
- The default trace, both hero counters and the golden digest unchanged.
- The panel states which of cache, pipelining or register-once it is
  showing.

## Effort estimate with reasoning

M: one pure module with a root-find and a seeded simulation for checks,
an endpoint and a panel. About 4 to 5 hours.

## Risks

- Pin cost probably grows with region size; the twin's single 8 ms is a
  choice, not a measurement, and the table inherits that.
- Deregistration on eviction is not charged here; charging it raises
  every miss cost.
- Zipf is a stand-in for a real buffer trace.

## Status history

- 2026-12-10: Proposed (20:00 ET slot). Constants from the unchanged
  engine on `add-ai-factory-twins` 5a22ed8; table from a deterministic
  scratch script with a seeded LRU check (seed 196). First item for
  NvidiaConnectX8.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
