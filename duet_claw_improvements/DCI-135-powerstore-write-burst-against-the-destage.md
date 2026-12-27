# DCI-135 A write burst against the destage in DellPowerStore: the NVRAM cache absorbs a burst for C / (λ − μ) seconds, and the same 6 GB/s burst fills it in about 5 s on pre-compressed data and never on 5:1 data

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

DellPowerStore explains the write path in words: a host write lands on the
mirrored NVRAM drives, is acknowledged, and is destaged to the capacity
SSDs "later, off the latency path". That is true only while destage keeps
up. When a burst arrives faster than the array can reduce and write it
out, the cache fills, and from then on the host is acknowledged at the
destage rate, not the NVRAM rate. The twin has no rates at all, so it
cannot show where "off the latency path" stops being true.

This item adds a small fluid model of the write cache as a pure lab
(`DellPowerStore/backend/app/writeburst.py`):

- cache level x(t), usable capacity C, offered write rate λ (logical
  GB/s), destage rate μ in logical GB/s, which is the capacity tier's
  physical write rate times the data reduction ratio, capped by the nodes'
  reduction throughput;
- dx/dt = a(x) − μ, where the admitted rate a(x) is λ below a high-water
  mark H and is throttled smoothly above it;
- the host-visible result: how long the burst is free, what throughput the
  host sees after, and how long the cache takes to drain.

The headline: a burst is free for T_free = C / (λ − μ) when λ > μ, and
for ever when λ ≤ μ. Because μ scales with data reduction, the same
burst behaves completely differently on different data. With the
illustrative constants below (all estimates), a 6 GB/s burst fills a 16 GB
cache in 5.3 s on data that does not reduce (encrypted or already
compressed, ratio 1:1), is exactly balanced at 2:1, and never fills at
Dell's guaranteed 5:1, where reduction throughput, not the drives, sets μ
at 8 GB/s.

## Motivation

- The twin's catalog leads with "always-on data reduction, 5:1
  guaranteed" and its engine says destage is off the latency path; this
  item connects the two, which is the real reason reduction matters for
  performance and not only for capacity.
- It answers a question customers ask in practice: why does a backup
  restore of compressed images write slower than a database load on the
  same array.
- `TWIN_IMPROVEMENTS.md` proposes a "Write-path workload" for this twin:
  a trace of one host write through both NVRAM drives to the ack and the
  destage. That is the path of a single write, step by step, with no
  rates. This item is the complement: rates and levels over a burst, which
  is what decides whether the destage stays off the latency path. If the
  write-path trace lands first, the lab should reuse its region ids and
  its ack step. No catalog item or `future_enhancements/` entry models the
  cache's rates (DCI-023's write amplification is about flash wear inside
  the SSDs; DCI-087 adds QLC drives to PhysicsStorage).

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `DellPowerStore/backend/app/engine.py`: the bring-up trace; the "NVRAM
  write cache initializes" step explains mirrored NVRAM pairs, acknowledge
  after both drives of a pair hold the write, and asynchronous destage. No
  rate, capacity or level.
- `DellPowerStore/backend/app/failover.py`: node-loss trace; its docstring
  (from Dell's H18149 and H18157) says the peer node is not in the write
  path, so a node loss does not force write-through. The lab must respect
  this: one node carrying all volumes changes μ (half the reduction
  throughput), not the acknowledgement path.
- `DellPowerStore/backend/app/anatomy.py`: the data reduction stat and the
  sources for Dell's 5:1 guarantee (May 2024 press release, Future-Proof
  Program).
- No module in the twin has a time-rate model.

## Proposed design

Constants (estimates unless a Dell figure is found; each with reasoning):
usable NVRAM write cache C = 16 GB, high-water mark H = 0.75 C, capacity
tier physical write rate 3 GB/s, node reduction throughput 8 GB/s logical
for the appliance (4 GB/s per node), burst λ = 6 GB/s.

Model, with μ = min(physical rate × DRR, reduction cap):

- **Fill:** x rises at λ − μ until H, at t_H = H / (λ − μ).
- **Throttle:** above H, a(x) = μ + (λ − μ)(C − x)/(C − H). Then
  x(t) = C − (C − H) exp(−(t − t_H)/τ) with τ = (C − H)/(λ − μ), so the
  cache approaches C without hitting a wall, and the host's rate decays
  smoothly from λ to μ. The extra data admitted above μ after t_H is
  exactly C − H.
- **Drain:** after the burst, x falls at μ (plus the residual host rate),
  t_drain = x_end / μ.

Worked numbers (illustrative):

| Data | DRR | μ (GB/s logical) | Time to H (s) | τ (s) | Free burst C/(λ − μ) (s) | Host rate after (GB/s) | Drain from full (s) |
|---|---|---|---|---|---|---|---|
| Encrypted / pre-compressed | 1:1 | 3 | 4.0 | 1.33 | 5.3 | 3 | 5.3 |
| Mixed files | 2:1 | 6 | never | — | unlimited | 6 | — |
| Database at the guarantee | 5:1 | 8 (reduction cap) | never | — | unlimited | 6 | — |

A 60-second 1:1 burst without throttling: 5.3 s at 6 GB/s, then 54.7 s at
3 GB/s, so 196 GB acknowledged of 360 GB offered (3.27 GB/s average, 46 %
below the offered rate). With one node out (`failover`'s degraded
state), the reduction cap halves to 4 GB/s, so the 5:1 case is capped at
4 GB/s and now fills in 8 s: the node loss keeps writes safe but turns a
free burst into a throttled one.

Surface: a "write burst" lab on the use-case page with three dials (data
type, burst rate, burst length) and a small strip chart of x(t) and the
host's rate, drawn with the twin's existing chart pieces. The bring-up and
failover traces and their digests do not change.

## Implementation steps

1. Look for Dell figures for NVRAM drive capacity and any published
   ingest or destage guidance in the PowerStore spec sheet and white papers
   H18149 and H18157; keep every unfound value as an estimate with its
   reasoning.
2. Write `writeburst.py` (pure, AST-checked like `failover.py`) with the
   closed forms and a fixed-step integrator, and tests: the closed form
   matches the integrator to 10⁻⁶; admitted excess above μ after t_H
   equals C − H; λ ≤ μ never reaches H; the table above pinned.
3. Add the degraded-node variant (reduction cap halved) with its test.
4. Expose `/api/writeburst`, add the lab panel and chart, and the explain
   text that ties it to "off the latency path".
5. Run the twin's tests, golden digests (unchanged) and build.

## Acceptance criteria

- The pinned table and the 196 GB / 360 GB example are reproduced.
- The throttle never lets x exceed C, and the host rate is continuous at
  t_H.
- The degraded case shows the 5:1 burst filling in 8 s.
- Existing traces' digests are unchanged; every estimated constant is
  badged.

## Effort estimate

M (about 5 hours). A one-dimensional fluid model with closed forms, a
handful of tests, one endpoint and one lab panel; the sourcing pass for
NVRAM capacity is the uncertain part.

## Risks

- Real PowerStoreOS flow control is not public; the watermark throttle is
  the twin's illustration and must be labelled as such.
- Data reduction throughput depends on the model (500T to 9200T) and the
  data; one appliance-wide cap is a simplification. Consider a model
  selector only if Dell publishes per-model figures.
- Reading "5:1 never fills" as a promise would be wrong; the lab must say
  the result holds for these illustrative rates only.

## Status history

- 2026-12-08: Proposed (16:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing writeburst.py and WriteBurstLab.tsx. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
