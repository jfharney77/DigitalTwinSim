# DCI-002 PowerEdge R6715 twin: one socket, 1U, and the second DIMM per channel

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Add `DellPowerEdgeR6715/`, a twin of Dell's 1U single-socket AMD EPYC 9005
server. Its one idea: **filling the second DIMM slot on a channel doubles
capacity and slows every DIMM on that channel.** The trace populates memory one
DIMM at a time and shows capacity, bandwidth and speed move against each other.

## Motivation

The repo models the R7725 (2U, two sockets, CXL memory expansion) and the R9810
(single-socket 2U, sixteen channels, announced for 2027), but no 1U
single-socket AMD box, which is the volume dense-compute building block. The
R6715 is also the cleanest place to teach the 1DPC versus 2DPC trade-off,
because its 24 slots on 12 channels make the choice unavoidable, and Dell states
it will not support CXL on it, so the R7725's escape hatch is absent.

## Current state

- The R6715 appears only as a name in `DellPERC13/backend/app/anatomy.py` and
  `catalog.py` (the PERC 13 support list). No twin exists.
- Closest patterns: `DellPowerEdgeR7725/` (memory and CXL placement, `/api/memory`),
  `DellPowerEdgeR9810/` (single-socket placement, `/api/placement`),
  `DellPowerEdgeR770/` (17th-generation chassis twin).
- Each twin follows the repo pattern: pure-engine FastAPI `backend/`, React/Vite
  `frontend/` in the Dell clean-design skin, `scripts/`, an entry in
  `components.json` and `ports.json`, generated docs via `scripts/gen_docs.py`.

## Facts from Dell's documents

From the PowerEdge R6715 Technical Guide (March 2025, Rev. A01) and spec sheet
(December 2025). Re-check both before building, because a reader only saw part
of the technical guide verbatim.

- 1U rack, 42.8 mm high.
- One 5th Gen AMD EPYC 9005 processor, up to 160 Zen 5 cores, maximum TDP 400 W.
- 12 memory channels, 24 DDR5 RDIMM slots (2 DIMMs per channel).
- DDR5 up to 5200 MT/s at 1DPC and 4400 MT/s at 2DPC.
- Up to three PCIe Gen5 slots, two OCP NIC 3.0 slots, up to three 75 W GPUs.
- Front storage up to 16 E3.S Gen5 NVMe (20 later), up to 10 × 2.5-inch or
  4 × 3.5-inch; 2 rear E3.S.
- Two redundant PSUs, 800 W to 1800 W options.
- Up to four hot-plug dual-fan modules; air or direct liquid cooling.
- iDRAC10. CXL 2.0 not supported.
- **Unresolved:** maximum memory capacity (the spec sheet says 6 TB; a summary
  of the guide says 3 TB). Resolve from the primary document before writing it
  into the twin.

Sources:
- https://www.delltechnologies.com/asset/en-au/products/servers/technical-support/poweredge-r6715-technical-guide.pdf
- https://www.delltechnologies.com/asset/de-de/products/servers/technical-support/poweredge-r6715-spec-sheet.pdf
- https://www.dell.com/en-in/shop/ipovw/poweredge-r6715

## Proposed design

- **Endpoint:** `/api/populate`. Trace: empty board → 12 DIMMs (1DPC, every
  channel at 5200 MT/s) → 13th DIMM (channel 0 drops to 4400) → … → 24 DIMMs
  (all channels at 4400).
- **State:** per-channel DIMM count, per-channel MT/s, capacity, theoretical
  bandwidth (`channels × MT/s × 8 bytes`), and a balance flag.
- **Invariants:** capacity is monotonic; a channel with two DIMMs never runs
  faster than 4400; bandwidth at 24 DIMMs is lower than at 12; an unbalanced
  population (some channels with 2, some with 1) is flagged, because
  interleaving suffers.
- **Contrast panel:** the same capacity target on the R7725 (two sockets, CXL)
  and the R9810 (sixteen channels), each named by link to its twin.
- **Anatomy map:** 1U top view with socket, 24 slots, risers, fan modules, PSUs,
  E3.S bays.
- Port pair from `ports.json`'s next free slot; register in `components.json`.

## Implementation steps

1. Confirm the facts above (especially capacity and the 2DPC speeds by DIMM
   rank) from Dell's PDFs, and record them with quotes in `SOURCES`.
2. Scaffold from `DellPowerEdgeR7725/` (closest memory twin).
3. Write the pure engine and invariant tests with `twinkit.testing`
   (`assert_trace_invariants`, `assert_deterministic`, `assert_engine_is_pure`).
4. Anatomy, tour, leveling, use cases, as the other server twins have.
5. Frontend in the clean-design skin.
6. Regenerate `components.json`, docs and root pytest; run the root suite.

## Acceptance criteria

- Twin starts with `scripts/dev.sh DellPowerEdgeR6715`.
- Backend tests pass, including the invariants above.
- Every hardware number on screen has a cited Dell source.
- `scripts/gen_components.py --check`, `gen_docs.py --check` and
  `gen_root_pytest.py --check` pass.
- Smoke test loads the page in a browser.

## Effort estimate with reasoning

L (1 to 2 days). The scaffold, invariants, anatomy and tour follow a
well-worn pattern with about 25 server twins as templates. The engine is small.
Most of the time goes to sourcing and the anatomy map.

## Risks

- Spec drift between the guide and the sheet (capacity, depth). Cite the newer
  document and say where they differ.
- Port collisions: take the pair from `ports.json`, not by hand.
- Build only after `add-ai-factory-twins` settles, or on top of it, since that
  branch owns the component registry.

## Status history

- 2026-12-04: Proposed.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellPowerEdgeR6715/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Two DIMMs per channel run at 4,000 MT/s for all but one module, not the spec's 4,400. Technical guide not opened (403).
