# TI-125 DellPowerEdgeXE9785L: split the node into two four-GPU jobs and each GPU can use only three of its seven links
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin shows a lone pair getting a seventh of the fabric. The common case on a
shared node is a tenant of two or four GPUs. On a mesh with no switch, a job of k
GPUs owns only the links among its members: (k - 1) x 153.6 GB/s per GPU, so
153.6 for two, 460.8 for four, 1,075.2 for eight. The other links sit idle. On a
switched board a group keeps its full port. That changes how jobs should be sized
and whether this node suits a many-tenant cluster.

## Current state
- `DellPowerEdgeXE9785L/backend/app/patterns.py`: pair, one ring, three rings and
  seven rings, all over one eight-GPU job (DCI-166).
- `engine.py`: `GPU_FABRIC_GBPS`, `LINKS_PER_GPU`. Nothing models subsets.

## Proposed design
- `patterns.py`: `tenant_split(sizes)` returning links owned per job, per-GPU
  rate, and idle links out of 28.
- Picker entries `8`, `4+4`, `4+2+2`, `2+2+2+2`: links tinted by job, idle
  cross-job links faint.
- A column for the switched comparison using the XE9680 figure per GPU, labelled
  as a different GPU and vendor; compare fractions (share of own fabric), not GB/s.
- Additive entries in the `patterns` block; trace steps unchanged.

## Implementation steps
1. Function and tests, reusing the link ids.
2. Response and `linkUse` drawing; extend the frontend fixture test.
3. Leveled caption; golden accept.

## Acceptance criteria
- 4+4 owns 12 of 28 links, 16 idle; each GPU 460.8 GB/s (3/7).
- 2+2+2+2 owns 4 links; each GPU 153.6 GB/s.
- 8 reproduces the existing seven-ring figure of 1,075.2.
- No link belongs to two jobs.

## Sources to confirm
Link counts and rates are AMD's, already cited. Whether ROCm libraries or a
scheduler relay traffic through GPUs outside a job was not read; the model assumes
they do not, and says so. Whether AMD offers a different lane allocation for
partitions was not read.

## Risks
The 1,075.2 is both directions added; keep the same convention in every row. The
claim is about bandwidth available, not job speed, which may be compute bound.
