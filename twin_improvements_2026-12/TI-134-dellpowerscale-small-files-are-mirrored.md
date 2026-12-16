# TI-134 DellPowerScale: a 4 KB file is not erasure coded but mirrored, so the same cluster that stores large files at 83 % efficiency stores it at about 17 %
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Usable capacity on scale-out NAS depends on the file size mix. A buyer who
sizes from large-file efficiency and then stores instrument samples, mail or
image tiles runs out years early. Add a file-size dial to the protection page.

## Current state
- `DellPowerScale/backend/app/protection.py` and `MODEL.md` report a stripe
  and a usable share per policy. `MODEL.md` states "Mirroring (2x to 8x) is not
  priced".
- The usable share assumes full-width stripes whatever the file size.
- The trace counts TB with no overhead at all; no file in `backend/app`
  mentions small files (`tour.py` mentions a mirrored journal-style copy
  only).

## Proposed design
- In `protection.py`, `file_footprint(size_bytes, policy, nodes)`:
  - block size 8 KiB; at or below 128 KiB the file is stored as `m + 1`
    mirrors of its blocks (3x for +2d:1n);
  - above it, full stripes of `u * nodes - m` data blocks plus `m` parity,
    with a short last stripe carrying its own parity.
- Efficiency = logical bytes / physical blocks bytes.
- For six nodes at +2d:1n: 4 KiB file 24 KiB on disk (17 %); 128 KiB file 384
  KiB (33 %); a large file 10 data + 2 parity (83 %).
- `GET /api/protection` gains `file_kib` (optional). The response adds
  `efficiency_at_size` and a short curve from 1 KiB to 1 GiB.
- A mix control: two or three size classes with their share of logical bytes,
  giving a blended usable TB against the large-file figure.
- The page draws one file of the chosen size as blocks on six nodes.

## Implementation steps
1. Add the footprint function with hand-computed tests.
2. Extend the endpoint and the page; keep responses without `file_kib`
   byte-identical.
3. Derive it in `MODEL.md`, including what is left out (metadata, inline
   reduction, small-file packing).

## Acceptance criteria
- The three figures above are asserted exactly.
- Efficiency is `1 / (m + 1)` or lower at every size at or below 128 KiB.
- Efficiency at 1 GiB is within 0.5 point of the existing stripe figure.
- With no `file_kib`, the response is unchanged.
- Raising the protection level lowers small-file efficiency.

## Sources to confirm
- Dell's OneFS data layout or protection paper: the 128 KiB mirroring rule,
  8 KiB block size and the mirror count per policy. None of these was read for
  this spec.
- OneFS small file storage efficiency (containerization of small mirrored
  files): what it recovers and on which node types. Mention it on the page,
  and price it only if Dell gives a rule.

## Risks
- Newer releases or all-flash platforms may pack small files by default,
  making 17 % a worst case. Label it "without small-file packing".
- The footprint function is a simplification of OneFS layout; keep the claim
  to the two regimes and do not present the curve's middle as measured.
