# DCI-406 A page of its own that draws the PowerEdge R740, R750, R760 and R770 to one scale: the width and length of every part, the gaps between parts, and what moved from one generation to the next

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-22 (asked for by John)

## Summary

A new root page, `server-layouts.html`, beside `crossrefs.html` and
`glossary.html`. It draws the four 2U servers from above at one scale, with
the rack ears lined up, and answers two questions: how wide and long is each
part, and how did the space between parts change.

A finished reference is in this directory, under `DCI-406-server-layouts/`:

| File | What it is |
|---|---|
| `layouts.json` | The data: every part's position, width, length and basis, the gaps, and the checks |
| `measure.py` | Turns picks off Dell's figures into `layouts.json` and fails if a check fails |
| `page.src.html`, `build_page.py` | The reference page and the script that puts the data into it |
| `layout-comparison.html` | The built reference page. Open it in a browser |

The build is a port of that page into the repo's Dell skin, with its data,
generator, tests and links. The figures below come from `layouts.json`, so
the spec, the page and the data agree.

## Motivation

- John asked for this comparison on its own page. A panel inside one twin
  would hide the other three servers.
- The suite has twins of the R760 (`DellPowerEdgeR760`,
  `DellPowerEdgeR760Thermal`) and the R770 (`DellPowerEdgeR770`), and none
  of the R740 or R750. The two that exist use normalized, stylized
  coordinates, so they can't be laid side by side to compare sizes.
- Three changes only show at a common scale:
  1. **Power supplies.** The R740 has both on the left, 5 mm apart. From
     the R750 there is one in each rear corner, and in the R770 they are
     271 mm apart and 73.5 mm wide instead of 86 mm.
  2. **Memory.** 24 slots became 32 in the same 434 mm body. The spacing
     went from 9.2 mm to 7.5 mm, and the space at the side walls from
     23 mm to 16 mm.
  3. **Length.** Front edge to supply handle, without a bezel, went from
     737.5 mm to 801.5 mm (Dell's figures). The rear wall moved 21.9 mm
     and the supply handles reach 34.2 mm further past it. The fans grew
     from 42 mm to 61 mm deep.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- **HarneyHome is ahead of GitHub.** That machine holds newer work that is
  not committed. Everything in this section was read on the pushed branch,
  so check each path there before building, and check that no layout or
  size comparison has been added since.
- Root pages that are not twins are plain HTML plus JSON written by a
  script: `crossrefs.html` with `crossrefs.json` from
  `scripts/gen_crossrefs.py`, and `glossary.html` from
  `scripts/gen_glossary.py`. `index.html` links both (lines 84 and 85) and
  `scripts/build_site.sh` copies both (lines 62 and 64).
- `e2e/crossrefs.check.mjs` tests one such page against its JSON, and
  `e2e/static_pages.check.mjs` visits the static pages and fails on script
  errors or images from another host.
- `packages/twin-ui` has `CompareView` and `DiffOutline`. They compare two
  states of one twin on one stage, so they don't fit four products at a
  common scale. Do not bend them to it.
- `DellPowerEdgeR760` and `DellPowerEdgeR770` keep their stylized
  coordinates. This item does not change them.

## What is drawn

Each server is drawn in the configuration that Dell's own inside view shows,
because that is where the measurements come from:

- **R740:** 2.5-inch drive front with a backplane expander, three risers, as Dell draws it. 24 DDR4 slots, Xeon Scalable, LGA3647.
- **R750:** 2.5-inch drive front, risers 1 to 4, 86 mm power supplies, as Dell draws it. 32 DDR4 slots, Xeon Scalable, LGA4189.
- **R760:** two 8-drive backplanes, risers 1 to 4, 86 mm power supplies, as Dell draws it. 32 DDR5 slots, Xeon Scalable, LGA4677.
- **R770:** rear I/O with an E3.S front, risers 1 to 5, 73.5 mm power supplies, as Dell draws it. 32 DDR5 slots, Xeon 6, LGA4710.

The four are close but not identical. The R770 picture has E3.S drives and
the others 2.5-inch, and the R760 picture has two backplanes. The page must
say so.

### Where each number comes from

| Mark | Basis | Meaning |
|---|---|---|
| P | Published | Dell prints it |
| S | Standard | Fixed by a standard or by Intel for that part |
| M | Measured | Taken off Dell's top-view figure, scaled to the published chassis |
| E | Estimate | Partly hidden in the figure, or seen edge-on |

Of the 116 part widths and lengths in the size table, 7 are published, 23
standard, 80 measured and 6 estimates. All 28 chassis dimensions are
published.

**Dell does not publish** the size or position of the parts inside, except
the width class of the power supplies in the R750, R760 and R770. Treat a
measured size as good to about 5 mm. Three checks support that:

- The scale across and the scale along each figure agree within 1 %.
- In the R740, R750 and R770, the processor spacing from the chassis figure
  and from the separate board figure agree within 2 mm. The R760 has no
  such check, because its board figure had to be scaled from its chassis
  figure.
- The R770's power supply measures 76 × 186 mm, against a standard
  73.5 × 185 mm.

### Chassis, mm (all P)

| | R740 | R750 | R760 | R770 |
|---|---|---|---|---|
| Across the rack ears (Xa) | 482 | 482 | 482 | 482 |
| Body width (Xb) | 434 | 434 | 434 | 434 |
| Height (Y) | 86.8 | 86.8 | 86.8 | 86.8 |
| Front to rack ears, no bezel (Za) | 22 | 22 | 22 | 29.89 |
| Front to rack ears, with bezel (Za) | 35.84 | 35.84 | 35.84 | 30.78 |
| Rack ears to rear wall (Zb) | 678.8 | 700.7 | 700.7 | 700.7 |
| Rack ears to supply handle (Zc) | 715.5 | 736.29 | 736.29 | 771.62 |
| Front to supply handle, no bezel (sum) | 737.5 | 758.29 | 758.29 | 801.51 |

R770 figures are for the rear I/O configuration. With front I/O, Dell gives
42.9 mm from the front to the rack ears.

### Part sizes, width × length, mm (inches)

The two letters are the basis of the width and of the length.

| | R740 | R750 | R760 | R770 |
|---|---|---|---|---|
| Drive bay | 434 × 136 (17.1 × 5.4) PM | 434 × 136 (17.1 × 5.4) PE | 434 × 137 (17.1 × 5.4) PM | 434 × 147 (17.1 × 5.8) PM |
| Backplane (R760: one of two) | 286 × 3 (11.3 × 0.1) ME | not shown | 142 × 3 (5.6 × 0.1) ME | 84 × 48 (3.3 × 1.9) MM |
| RAID card | 107 × 68 (4.2 × 2.7) MM | not shown | 108 × 77 (4.3 × 3.0) EE | not shown |
| Fan, one of six | 63 × 42 (2.5 × 1.7) MM | 62 × 60 (2.4 × 2.4) MM | 61 × 59 (2.4 × 2.3) MM | 62 × 61 (2.4 × 2.4) MM |
| System board | 414 × 434 (16.3 × 17.1) MM | 418 × 331 (16.5 × 13.0) MM | 420 × 332 (16.5 × 13.1) MM | 420 × 360 (16.5 × 14.2) MM |
| Processor socket frame (left) | 77 × 106 (3.0 × 4.2) MM | 77 × 108 (3.0 × 4.3) MM | 76 × 117 (3.0 × 4.6) MM | 79 × 118 (3.1 × 4.6) MM |
| Processor package | 56.5 × 76.0 (2.2 × 3.0) SS | 56.5 × 77.5 (2.2 × 3.1) SS | 56.5 × 77.5 (2.2 × 3.1) SS | 56.5 × 77.5 (2.2 × 3.1) SS |
| Outer memory bank (left) | 53 × 142 (2.1 × 5.6) MS | 63 × 142 (2.5 × 5.6) MS | 60 × 142 (2.4 × 5.6) MS | 59 × 142 (2.3 × 5.6) MS |
| Middle memory bank | 108 × 142 (4.3 × 5.6) MS | 123 × 142 (4.8 × 5.6) MS | 121 × 142 (4.8 × 5.6) MS | 120 × 142 (4.7 × 5.6) MS |
| Left riser | Riser 3: 123 × 227 (4.8 × 8.9) MM | Riser 4: 129 × 228 (5.1 × 9.0) MM | Riser 4: 128 × 224 (5.0 × 8.8) MM | Riser 5: 128 × 231 (5.0 × 9.1) MM |
| Middle riser | Riser 2: 124 × 227 (4.9 × 8.9) MM | Riser 3: 126 × 228 (5.0 × 9.0) MM | Riser 3: 125 × 224 (4.9 × 8.8) MM | Riser 3: 128 × 231 (5.0 × 9.1) MM |
| Right riser | Riser 1: 128 × 182 (5.0 × 7.2) MM | Riser 1: 124 × 228 (4.9 × 9.0) MM | Riser 1: 125 × 224 (4.9 × 8.8) MM | Riser 1: 123 × 231 (4.8 × 9.1) MM |
| Network card | 90 × 98 (3.5 × 3.9) EM | 76 × 115 (3.0 × 4.5) SS | 76 × 115 (3.0 × 4.5) SS | 76 × 115 (3.0 × 4.5) SS |
| Rear I/O or management card | on the board | 64 × 107 (2.5 × 4.2) MM | 57 × 120 (2.2 × 4.7) MM | 72 × 120 (2.8 × 4.7) MM |
| Boot drive slot | not shown | 32 × 158 (1.3 × 6.2) MM | 28 × 157 (1.1 × 6.2) MM | not shown |
| Power supply, one of two | 86 × 194 (3.4 × 7.6) MM | 86 × 218 (3.4 × 8.6) PM | 86 × 223 (3.4 × 8.8) PM | 73.5 × 185 (2.9 × 7.3) PS |

### Gaps, mm (inches)

Worked out from the measured positions, except the last row.

| | R740 | R750 | R760 | R770 |
|---|---|---|---|---|
| Drive bay to fans | 89 (3.5) | 94 (3.7) | 93 (3.7) | 82 (3.2) |
| Fans to memory | 16 (0.63) | 40 (1.6) | 28 (1.10) | 27 (1.06) |
| Memory to power supply | 82 (3.2) | 33 (1.3) | 41 (1.6) | 87 (3.4) |
| Between the power supplies | 5 (0.20) | 242 (9.5) | 242 (9.5) | 271 (10.7) |
| Memory slot to slot | 9.2 (0.36) | 7.9 (0.31) | 7.6 (0.30) | 7.5 (0.30) |
| Processor to processor, centres | 194 (7.6) | 205 (8.1) | 201 (7.9) | 202 (8.0) |
| Processor frame to memory, average | 5.3 (0.21) | 2.1 (0.08) | 2.7 (0.11) | 1.6 (0.06) |
| Side wall to memory, average | 23 (0.91) | 11 (0.43) | 14 (0.55) | 16 (0.63) |
| Fan 3 to fan 4 | 20 (0.79) | 19 (0.75) | 20 (0.79) | 16 (0.63) |
| Rear wall to supply handle (P) | 36.7 (1.4) | 35.6 (1.4) | 35.6 (1.4) | 70.9 (2.8) |

### The chains add up

Front to rear runs from the front edge to the rear wall through the left
memory bank and the left power supply: drives, _gap_, fans, _gap_, memory,
_gap_, supply. Side to side runs through the memory and processors. Gaps are
in italics. Each part is rounded to the millimetre, and the depth totals
equal Za + Zb to within 1 mm.

| | R740 | R750 | R760 | R770 |
|---|---|---|---|---|
| Front to rear | 136 + _89_ + 42 + _16_ + 142 + _82_ + 194 = 701 | 136 + _94_ + 60 + _40_ + 142 + _33_ + 218 = 723 | 137 + _93_ + 59 + _28_ + 142 + _41_ + 223 = 723 | 147 + _82_ + 61 + _27_ + 142 + _87_ + 185 = 731 |
| Side to side | _29_ + 53 + _6_ + 77 + _4_ + 108 + _5_ + 77 + _5_ + 53 + _17_ = 434 | _11_ + 63 + _2_ + 77 + _3_ + 123 + _2_ + 77 + _2_ + 63 + _11_ = 434 | _14_ + 60 + _4_ + 76 + _3_ + 121 + _1_ + 76 + _2_ + 63 + _14_ = 434 | _16_ + 59 + _1_ + 79 + _2_ + 120 + _1_ + 78 + _3_ + 59 + _16_ = 434 |

### Two cautions the page carries

- The R760 figure draws its memory latches open, so its slots look 158 mm
  long. The standard 142 mm is used.
- A cover hides the rear edge of the R750's drive bay. It is taken from the
  R740 and R760 and marked as an estimate.

## Proposed design

One page, in this order. The reference page shows each part working.

1. **Four plans side by side**, all in the same `viewBox`, front at the
   bottom, rack ears on one line. Four across on a desktop, two by two
   under 640 px. Buttons pick a part (power supplies first); it fills in
   all four plans, and each caption gives its width × length in mm and
   inches with its basis. One sentence says what changed. Risers are drawn
   only when picked, because they sit above the power supplies. Estimates
   have dashed edges.
2. **Three findings** with their figures, as listed under Motivation.
3. **One server at a time** with each size written on the drawing, the gaps
   front to rear as lines with their length, and the chassis table.
4. **Front to rear and side to side** as bars on a common scale, one row per
   server, with gaps hatched.
5. **Every gap**, ten groups of four bars.
6. **One server over another**, any two of the four, lined up at the rack
   ears, with a table of what moved.
7. **All the sizes**, the table above, stacked by part on a phone.
8. **Where the numbers come from**: basis counts, tolerance, configurations,
   cautions and links.

Rules for the port:

- Use the root pages' Dell tokens (`--dell-blue`, `--dell-text`,
  `--dell-page` and so on) and Roboto, not the reference page's colours and
  fonts. Follow the `dell-clean-design` skill.
- Every drawing, table and sentence with a figure reads from the JSON.
  Nothing numeric is typed into the markup twice.
- The basis shows as a word as well as a mark, never by colour alone.
- Draw from the data. Don't copy Dell's figures into the repo or the page.
- Labels are at least 13 px on screen, except on the drawings (12.5 px),
  and controls are at least 44 px tall. No sideways scrolling at 360 px.

Data contract, one object per server in `server_layouts.json`:

- `name`, `year`, `cpu`, `dimms`, `ddr`, `pkg` `[w, l]`, `fit`
- `Xa`, `Xb`, `Y`, `Za` (no bezel), `Zab` (with bezel), `Zb`, `Zc`
- `parts[]`: `id`, `kind`, `label`, `x0`, `x1`, `y0`, `y1`, `w`, `l`, `bw`,
  `bl`, `note`, plus `n` (slots) for memory and `poly` for the board
- `depth[]` and `width[]`: `[part|gap, label, from, to, basis]`
- `gaps{}` and `checks{}`

The origin is the chassis centre line at the rack-ear face, x to the right
and y to the rear, in mm.

## Implementation steps

1. Copy `measure.py` to `scripts/gen_server_layouts.py`, make it write
   `server_layouts.json` at the root, and add the `--check` mode that
   `gen_crossrefs.py` has, which fails when the JSON is stale.
2. Add `tests/test_server_layouts.py` with the checks listed below.
3. Port `page.src.html` to `server-layouts.html`, loading the JSON with
   `fetch` as `crossrefs.html` does, in the Dell skin.
4. Link it from `index.html` next to the cross-reference map, and copy the
   page and its JSON in `scripts/build_site.sh`.
5. Add `/server-layouts.html` to `e2e/static_pages.check.mjs`, and write
   `e2e/server_layouts.check.mjs` in the shape of `crossrefs.check.mjs`.
6. Link to the page from the R760 and R770 twins' catalog cards, if the
   root index has a place for it.
7. Look at the page at 390 px and 1280 px and compare it with the reference.

## Acceptance criteria

- `python3 -m pytest tests/test_server_layouts.py` passes and covers:
  - the front-to-rear chain equals Za + Zb rounded, and the side-to-side
    chain equals 434 mm, for all four servers;
  - no gap is negative, no part lies outside its chassis, and no two fans,
    processors, memory banks or supplies overlap;
  - memory slots total 24, 32, 32 and 32;
  - every width and length has a basis from the four allowed words;
  - the two scales agree within 1.5 %, and the two processor spacings
    within 3 mm.
- All four plans have the same `viewBox` and the same pixel width, so one
  mm is the same length in each.
- Picking any of the 12 parts by mouse or keyboard fills it in every plan
  that has it, and says so in words where a server doesn't show it.
- Every size on the page shows mm, inches and its basis.
- The page states the configuration drawn for each server, the tolerance,
  and that Dell does not publish the inside dimensions.
- No script errors and no sideways scroll at 360, 390 and 1280 px.
- The page is reachable from the root index, and the hosted build has it.

## Effort estimate

M (2 to 6 hours). The data and a working page exist. The work is the skin,
the generator and tests, the links and the browser check.

## Risks

- **Measured sizes read as exact.** The basis on every size, the tolerance
  and the counts are there to prevent that. Keep them in the port.
- **Small gaps.** The space between a processor frame and the memory is
  under 3 mm in the later three servers. That is below what this method can
  rank, and the page says so.
- **Power supply length.** The R750 and R760 measure 218 and 223 mm. The two
  use the same 86 mm class, so the 5 mm difference is probably measuring
  error.
- **Other configurations differ.** Front I/O on the R770, 3.5-inch bays and
  60 mm power supplies all change the drawing. They are out of scope.
- **Dell may move its pages.** The links carry the date they were read.

## Sources (read 2026-12-22)

- Dell R740 owner’s manual, chassis dimensions: <https://downloads.dell.com/topicspdf/poweredge-r740_Owners-Manual2_en-us.pdf>
- Dell R740 service manual, inside view: <https://www.dell.com/support/manuals/en-us/poweredge-r740/per740_ism_pub/inside-the-system?guid=guid-f95c16ad-8559-4dbe-96aa-f2c61da09fe0&lang=en-us>
- Dell R740 service manual, system board: <https://www.dell.com/support/manuals/en-us/poweredge-r740/per740_ism_pub/system-board-jumpers-and-connectors?guid=guid-7233c18e-b255-4620-be3d-c1a348083558&lang=en-us>
- Dell R740 service manual, back view (supply and riser widths): <https://www.dell.com/support/manuals/en-us/poweredge-r740/per740_ism_pub/back-view-of-the-system?guid=guid-bee3e90b-23bd-49b1-aec4-5dfe990215ef&lang=en-us>
- Dell R750 technical guide, chassis and supply sizes: <https://i.dell.com/sites/csdocuments/product_docs/en/poweredge-r750-technical-guide.pdf>
- Dell R750 service manual, inside view: <https://www.dell.com/support/manuals/en-us/poweredge-r750/per750_ism_pub/inside-the-system?guid=guid-86215914-c63d-48ee-9978-9eb22ee2149c&lang=en-us>
- Dell R750 service manual, system board: <https://www.dell.com/support/manuals/en-us/poweredge-r750/per750_ism_pub/system-board-connectors?guid=guid-f1535fb9-217b-498a-86eb-cb07394c704e&lang=en-us>
- Dell R760 technical guide, chassis and supply sizes: <https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r760-technical-guide.pdf>
- Dell R760 service manual, inside view: <https://www.dell.com/support/manuals/en-us/poweredge-r760/per760_ism_pub/inside-the-system?guid=guid-043d9f52-a16e-4494-a65a-128c47fd4ea4&lang=en-us>
- Dell R760 service manual, system board: <https://www.dell.com/support/manuals/en-us/poweredge-r760/per760_ism_pub/system-board-jumpers-and-connectors?guid=guid-b4217ed5-a742-4733-92bc-a58a6a25cbc8&lang=en-us>
- Dell R770 service manual, chassis dimensions: <https://www.dell.com/support/manuals/en-us/poweredge-r770/r770_ism_pub/chassis-dimensions?guid=guid-d0d91829-2483-4a5a-a4bd-8c0de309610e&lang=en-us>
- Dell R770 technical guide, supply sizes: <https://delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r770-technical-guide.pdf>
- Dell R770 service manual, inside view: <https://www.dell.com/support/manuals/en-us/poweredge-r770/r770_ism_pub/system-configurations-inside-view-for-poweredge-r770-system?guid=guid-553209fb-79c0-4720-8f1b-bb07ce1bf3de&lang=en-us>
- Dell R770 service manual, system board: <https://www.dell.com/support/manuals/en-us/poweredge-r770/r770_ism_pub/system-board-connectors-and-dip-switches?guid=guid-c7bf0ba3-8947-4f90-bd81-824972fdb05a&lang=en-us>
- Amphenol, DDR4 and DDR5 memory sockets (142 mm): <https://cdn.amphenol-cs.com/media/wysiwyg/files/documentation/customerpresentation/ddr5_productpresentation.pdf>
- Open Compute Project, OCP NIC 3.0 (76 × 115 mm): <https://www.opencompute.org/documents/ocp-nic-3-0-r1v00-20191219a-tn-no-cb-pdf/>
- Open Compute Project, M-CRPS power supply (73.5 × 185 mm): <https://www.opencompute.org/documents/m-crps-r1-v1p0-rc4-pdf/>
- Intel, processor package sizes: LGA3647: <https://www.intel.com/content/www/us/en/products/sku/193391/intel-xeon-gold-5215-processor-13-75m-cache-2-50-ghz/specifications.html>
- Intel, LGA4189: <https://www.intel.com/content/www/us/en/products/sku/212458/intel-xeon-gold-6330-processor-42m-cache-2-00-ghz/specifications.html>
- Intel, LGA4677: <https://www.intel.com/content/www/us/en/products/sku/231737/intel-xeon-gold-6430-processor-60m-cache-2-10-ghz/specifications.html>
- Intel, LGA4710: <https://www.intel.com/content/www/us/en/products/sku/241836/intel-xeon-6760p-processor-320m-cache-2-20-ghz/specifications.html>

The R740's measured supply and riser widths come from the back view. Fan,
heat sink, R740 power supply, boot module and management card sizes were
looked for and not found in Dell's documents.

## Status history

- 2026-12-22: Proposed. John asked for it in the channel. Repo read at
  `5f368ec`; Dell's manuals, technical guides and figures read the same day.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
