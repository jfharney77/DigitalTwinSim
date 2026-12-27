# DCI-197 PowerEdge T360 twin: a one-socket tower that is Category 1 in every build Dell tested except the one with a 60 W NVIDIA A2, which takes the same Feature Rich chassis from 4.7 B to 7.5 B operating (631 times the sound power, Category 5), where capping the card's performance by up to 20 % buys back 1.6 B, and where the 700 W Titanium supply has no 120 V rating

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-10

## Summary

The Dell PowerEdge T360 is a one-socket tower for small offices: Intel
Xeon 6300 or E-2400 (up to 95 W) or Pentium G7400, four DDR5 UDIMM slots,
up to eight 3.5-inch drives, four PCIe slots, and room for one 60 W
single-width GPU. The repo already cites its technical guide (DCI-120 and
the T560 twin use its acoustical categories) but models no T360. The
twin's one idea: **in a tower, one card can choose the room.** Five of
Dell's six tested builds fall in Category 1 (table-top office) by the
category rule the T560 twin already uses; the sixth adds an NVIDIA A2 and
lands in Category 5 (unattended data center). A hero counter,
`roomsRuledOut`, counts the categories a build can no longer live in,
computed from Dell's own table.

## Sources read (this slot)

- **PowerEdge T360 Technical Guide, Rev. A06, March 2025**
  (delltechnologies.com, regulatory model E78S): one socket; Xeon 6300
  (up to 12 cores, e.g. 6377P at 95 W), Xeon E-2400 (up to 8 cores) or
  Pentium G7400/G7400T; maximum TDP 95 W (46 W Pentium); four DDR5 ECC
  UDIMM slots, 16 GB 1R or 32 GB 2R, maximum 128 GB, 4400 MT/s at 1 DPC,
  4000 or 3600 MT/s at 2 DPC; supplies 450 W Platinum cabled
  (non-redundant), 600 W Platinum hot-swap and 700 W Titanium hot-swap,
  1+1, a second supply enabled only if it matches the first; Table 30:
  700 W has **no AC low-line rating**; Table 18: 450 W 6.5 A to 3.5 A,
  600 W 7.1 A to 3.6 A, 700 W 4.1 A (200 to 240 V only); slots 1 x8 Gen4,
  2 x16 Gen5, 3 x1 Gen4, 4 x8 Gen4, all FHHL, not hot-swap; one
  single-width 60 W GPU (NVIDIA A2) in slot 2, which with any card above
  25 W needs the HPR PCI fan and shroud; 95 W processors need HPR/STD
  fans, 80 W and lower STD/STD; ASHRAE A2 10 to 35 °C to 900 m, then 1 °C
  per 300 m; under A3/A4 the A2 GPU and cards above 25 W are not
  supported; 382.5 × 175.0 × 579.72 mm with feet and bezel, 25.10 kg
  fully populated.
- **Acoustics (Tables 20 to 22):** six configurations with LwA,m idle /
  operating: Quietest 3.6 / 3.8, Entry 3.6 / 3.8, Volume 3.8 / 3.8,
  Volume Plus 4.7 / 4.8, **Feature Rich with GPU 5.4 / 7.5** (LpA 63 dB
  operating), Feature Rich Max Storage 3.5 / 4.7. Table 22: GPU build
  7.5 B Category 5 without power capping, **5.9 B Category 4 with**, and
  "Power capping solutions provide better acoustic performance by limiting
  GPU performance by up to 20%."
- **dell.com US product page**, stored copy retrieved 2026-12-10 (page
  metadata dated 12/04/26 and 12/10/26), "Starting at $4,229.00" with a
  Xeon E-2436 (6 cores, 65 W), one 16 GB UDIMM, one 2 TB 3.5-inch SATA
  drive and the 450 W cabled supply; the A2 is listed as an option.

## What the twin can say from Dell's figures

Category by the T560 twin's `category_for_pair` (limits it reads from the
T360 guide Rev. A03):

| Build | Idle / operating (B) | Category | Rooms ruled out |
|---|---|---|---|
| Quietest, Entry | 3.6 / 3.8 | 1 | 0 |
| Volume | 3.8 / 3.8 | 1 | 0 |
| Volume Plus | 4.7 / 4.8 | 1 | 0 |
| Feature Rich Max Storage | 3.5 / 4.7 | 1 | 0 |
| Feature Rich with GPU, power-capped | 5.4 / 5.9 | 4 | 3 |
| Feature Rich with GPU, uncapped | 5.4 / 7.5 | 5 | 4 |

- The function reproduces both categories Dell states (5 uncapped, 4
  capped): a test should assert that, so the transcription checks itself.
- Same processor class, DIMMs and controller, with and without the card:
  4.7 → 7.5 B operating, 2.8 B, a factor of 10^2.8 ≈ **631** in sound
  power; capping returns 1.6 B, a factor of about 40, for up to 20 % of
  the card's performance.
- **Power at the wall socket (120 V, 15 A, 12 A continuous):** the 450 W
  and 600 W supplies are rated at low line (6.5 A and 7.1 A maximum
  input); the 700 W Titanium is not, so a 120 V office build is 450 W or
  600 W, and the twin's socket ledger should refuse 700 W there.

## Open conflicts to record

1. Feature Rich Max Storage idles at 3.5 B, quieter than "Quietest" at
   3.6 B. Keep both as printed and say so.
2. Rev. A06 as read this slot carries no table of category limits; the
   T560 twin cites Rev. A03 for them. Re-read Rev. A03 (or the PowerEdge
   acoustics white paper) before reusing the limits.
3. The guide names "Xeon 6300 series"; confirm against Intel's naming and
   the US configurator, which offers only E-2400 parts in the stored copy.
4. Fan hot-swap is not stated in Rev. A06; do not draw it as hot-swap.

## Proposed design

- `scripts/new_twin.py DellPowerEdgeT360 --template DellPowerEdgeT560`.
- Move the category table and `category_for_pair` into `twinkit` (or
  import them from the T560 twin's module) so both towers read one copy.
- Trace: unboxing on a desk (Quietest), a Volume build on two 600 W
  supplies, adding the A2 (fan and shroud become required, the category
  jumps), power capping (Category 4), and an attempt to fit the 700 W
  supply on a 120 V socket, refused.
- Hero counter `roomsRuledOut` = category − 1, computed per step from
  Dell's figures; a second ledger in amperes at the socket.

## Implementation steps

1. Re-read the guide's Tables 18, 20 to 22, 30 and 42 from the PDF and
   the US page; record each figure with its table in `sources.json`.
2. Scaffold from the T560 template; replace the acoustics table, supply
   table and drawing; keep the category limits shared.
3. Tests: the six rows above; Dell's two stated categories reproduced;
   700 W refused at 120 V; A2 requires the HPR fan and shroud; A2 refused
   under A3/A4.
4. Frontend `TowerView` with the card slot, the fan and a room ladder
   that steps up when the A2 goes in.

## Acceptance criteria

- Every figure in the trace carries a table reference; the four conflicts
  are listed on the page.
- The category function reproduces Dell's Category 5 and Category 4 for
  the GPU build.
- Backend tests and `npm run build` pass; the twin registers in
  `components.json`.

## Effort estimate with reasoning

L: a new twin from a close template, a shared category module, five
trace steps with leveled prose, and a redrawn tower. About a day and a
half.

## Risks

- The 20 % figure is "up to"; the twin must not compute a speed loss from
  it.
- The category limits come from an older revision than the figures they
  judge; until re-read, the page should say so.

## Status history

- 2026-12-10: Proposed (20:00 ET slot). Facts from the T360 Technical
  Guide Rev. A06 (March 2025) and the dell.com US page stored copy
  retrieved 2026-12-10; categories computed with the T560 twin's function
  on `add-ai-factory-twins` 5a22ed8.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
