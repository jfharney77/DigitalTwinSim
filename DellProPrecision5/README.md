# DellProPrecision5 — LPCAMM2 mobile-workstation digital twin

A digital twin of the **Dell Pro Precision 5 16** (PW516261, 2026): a 16-inch
mobile workstation on Intel Core Ultra Series 3 (Panther Lake H) with optional
NVIDIA RTX PRO Blackwell graphics, whose LPDDR5X memory sits on one **LPCAMM2**
module instead of being soldered to the mainboard. The 14-inch sibling is
described from press coverage.

The one idea: **the memory comes out and the mainboard stays.** LPDDR5X
(low-power DDR5X) runs at low voltage and needs a very short path to the
processor, which is why thin laptops solder it down. LPCAMM2 (low-power
compression-attached memory module; JEDEC's CAMM2 standard, which grew out of
Dell's CAMM) keeps the short path and moves the chips onto a small board that
screws press against pads beside the processor. The trace is an upgrade, not a
power-on: a 16 GB module out, a 64 GB module in, one long first boot.

The hero counter is `mainboardsReplaced`, which exists to be 0. It is computed:
`engine.repair_ledger()` reads each part's `attach` field from the anatomy and
answers "what leaves the machine when this part is replaced?". Beside it run
`cfPartsRetired` / `cfMainboardsReplaced`, the same function on the same anatomy
with the memory's `attach` flipped to soldered: one mainboard and six parts.

The copy is honest about the limits: one slot (an upgrade displaces the old
module, so `partsRetired` is 1, not 0), 64 GB maximum, 8533 MT/s against the
9600 MT/s that soldered LPDDR5X reaches in `DellXPS14/`, soldered graphics
memory, and full memory training on the first boot with a new module.

## Run

```
./DellProPrecision5/scripts/start_all.sh     # backend :8093, frontend :5266
./DellProPrecision5/scripts/stop_all.sh
cd DellProPrecision5/backend && . .venv/bin/activate && python -m pytest -q
cd DellProPrecision5/frontend && npm run build
```

Vite proxies `/api` to `http://localhost:8093`. The trace endpoint is
`GET /api/upgrade` (returns `UpgradeResponse`: the trace, the leveled intro,
and both ledgers). Pages: `/` (memory upgrade), `#anatomy`, `#components`,
`#usecases`, `#tour` and `#tour/<stepId>`; `#phase=<name>` and `#step=N` open
the trace at a step.

## Capacity buys fit, not speed (TI-020)

Under the trace, a table says where model weights of 4, 8, 20, 40 and 60 GB
run on a 16, 32 or 64 GB module, and the most tokens a second each can
produce. One 128-bit module at 8533 MT/s peaks at 136.5 GB/s at every
capacity, and weights that are all read once per token cannot beat bandwidth
divided by size: 3.4 tokens/s for 40 GB, 17 for 8 GB. It is a ceiling, not a
benchmark. `app/fit.py` is pure; `GET /api/fit` returns the table, or one
cell with `memory_gb` and `model_gb` (`gpu_gb` 0, 6 or 8, default 6). The
trace and `/api/upgrade` are unchanged.

- Sourced: 8533 MT/s and one dual-channel module (Dell PW516261); the 128-bit
  width (iFixit, "128-bit wide dual-channel performance"; no JEDEC or Dell
  statement of the width was read).
- Estimates: the operating system keeps 4 GB; a paged model reads the part
  that does not fit from the SSD at 5 GB/s (harmonic combination).
- Assumed: the soldered 9600 MT/s peer is also 128 bits wide (153.6 GB/s,
  12.5 percent more); weights only, no working data.
- Not computed: the graphics card's own bandwidth.

## What the speed costs, and what paging costs (DCI-330)

Under the fit table, a second panel puts a number on two sentences the twin
already says: that the module runs below soldered 9600 MT/s, and that the
40 GB working set on 16 GB is capacity-bound, not speed-bound. `app/memspeed.py`
is pure; `GET /api/memspeed` returns the rows (`ssd_gb_s`, default 1.0, moves
only the paged rows). The upgrade trace and `/api/upgrade` are unchanged.

- **Speed.** `1 − 8533 / 9600` = 11.1 percent at most, for work that waits on
  memory all the time (run time 1.125 times). A job that waits on memory for
  a share `m` of its time takes `1 + m × (9600 / 8533 − 1)` times as long:
  0.6 percent of throughput lost at `m` = 0.05, 3.6 percent at 0.3.
- **The twist.** The XPS 14 twin's 16 GB configuration is soldered at 7467
  MT/s, so at 16 GB the module is 14.3 percent faster than its soldered peer;
  at 32 and 64 GB it is 11.1 percent slower.
- **Capacity.** One pass over 40 GB takes 0.29 s from memory (peak rate). On
  16 GB, 24 GB is on the SSD and the pass takes 24.1 s (best case) to 40 s
  (every page faulted, the LRU worst case for cyclic access): 82 to 137 times
  longer. Soldered 64 GB at 9600 does it in 0.26 s.

- Sourced: the three transfer rates (Dell's PW516261 document; the `DellXPS14/`
  twin by value, checked as text by `test_memspeed.py`); 22,000 random 4 KB
  reads a second at queue depth 1 on a Samsung 990 PRO (Samsung's data sheet,
  opened 2026-12-19), which is 0.09 GB/s and makes the worst-case pass about
  7.4 minutes. It is a typical PCIe Gen 4 drive, not the one Dell fits.
- Estimates: the 1 GB/s page-fault rate (clustered faults, a few in flight);
  the memory-bound shares 0.05 and 0.3; the 40 GB working set.
- Assumed: 128 bits for both designs. Intel's processor page returned 403;
  Wikipedia's Panther Lake article gives two channels and LPDDR5X-9600 and no
  width in bits. If the width is different only the GB/s change.
- Peak bandwidth is not achieved bandwidth; the ratios hold better than the
  GB/s. The fit table above uses 5 GB/s and a 4 GB operating-system reserve
  because it asks about a model file read in order; this panel follows the
  trace's own `paged_gb` (24 GB) and page faults.

## Invariants (backend/tests)

Trace (`test_engine.py`), phase order
`running → shutdown → open → remove → fit → close → train → boot → upgraded`:

- **No mainboard is replaced on any step**, and the zero is the value
  `repair_ledger(ANATOMY, memory)` returns, carried from the removal on.
- **Soldering the memory down would cost the mainboard**: the counterfactual
  anatomy differs in exactly one field, and the same function then retires one
  mainboard and every soldered part (memory, processor, graphics chip, GDDR7,
  charging circuit, connector).
- **The ledger does not flatter the product**: asked about the graphics
  memory, which really is soldered, it answers one mainboard.
- **One slot means the old module leaves**: `partsRetired` is 1; installed
  memory goes 16, 0, 64 and is never the sum.
- **Installed is not usable**: usable memory and speed are nonzero only when
  the operating system is up; between `fit` and the end of `train` the machine
  holds 64 GB and can use none.
- **Speed is the same before and after (8533 MT/s) and below the soldered
  peer (9600)**.
- **First-boot memory training is the unique longest stage** (max `cycleCost`
  and the largest single step of the clock).
- Nothing is powered while the machine is open; the battery is isolated before
  the cover comes off; the remove and fit steps light only the module and its
  connector.
- Paging is arithmetic (`max(0, working set − usable)`): 24 GB before, 0 after,
  and the SSD is lit for it only before.

Geometry (`test_anatomy.py`, stylized 100×60 view from below, cover off):

- The module sits against the processor with only the connector between, in
  one row at one height, and nothing else lies in that gap.
- Nothing but the connector is nearer the processor than the module is.
- The memory is the only main silicon not soldered (processor, graphics chip,
  graphics memory and connector pads are).
- One memory region, because Dell lists one slot.
- The module lies inside the mainboard outline (the bounding box of the
  soldered parts, which is also what the frontend draws as the board).
- Cooling is not over the module; the base cover is the outermost strip.

On the trace page the map also shows how each part is held (solder dots, screw
heads or a latch tab, from `attach`), hatches what leaves with the selected part
(`frontend/src/ledgerGlyphs.ts`, a port of `repair_ledger()` that `npm test`
holds to the backend's own table) and draws installed, usable and paged memory
as three bars. The anatomy page and the tour draw as before.

Tour (`test_tour.py`): signature step `module-out-board-stays`, pinned to the
trace step "The 16 GB module comes out — the mainboard stays"; it lights the
module and every soldered part and nothing else.

## Sourced, illustrative, unpublished

**Sourced** (Dell's Setup and Specifications document for the PW516261, May
2026, Rev. A00, unless noted): one LPCAMM2 slot; 16, 32 or 64 GB; 8533 MT/s;
dual-channel from one module; Core Ultra 5 336H / 7 366H / 9 386H with their
core counts; RTX PRO 500 / 1000 / 2000 Blackwell with 6 / 8 / 8 GB GDDR7; one
M.2 SSD (2230 Gen 4 or 2280 Gen 5); 64 or 96 Wh battery; 100 or 130 W USB-C
adapter; dimensions and 2.16 kg minimum weight. Announcement date and the
"Dell brings back Precision — now Dell Pro Precision" wording: Dell's March
25, 2026 release. On sale since late May 2026, US price, "user-replaceable":
Notebookcheck. The 14-inch model's memory (up to 64 GB LPCAMM LPDDR5X-8533):
Notebookcheck. Why LPDDR was soldered and how LPCAMM2 attaches: iFixit. The
XPS 14's soldered 7467 / 9600 MT/s figures: the `DellXPS14/` twin.

**Illustrative**: the 40 GB working set and the paging it causes; every step
time, including about three minutes of first-boot training; every wattage; the
fleet sizes in the use cases.

**The twin's reading, labelled in the copy**: the service steps (how the
battery is isolated, that only the base cover has to come off, that the module
is clear of the cooling assembly); that the graphics chip and charging circuit
are soldered to the mainboard; that the soldered counterfactual is a mainboard
replacement and not bench rework of the memory packages.

**Unpublished or not confirmed**: the number of screws on Dell's module and
base cover; Dell's training time; whether Dell classes the module as
customer-replaceable for warranty on this model; whether larger third-party
modules work; the 14-inch model's slot count (assumed to match the 16); which
Pro Precision models get Dell's modular USB-C ports, mainboards and
customer-replaceable batteries.

## Where research changed the brief

- Dell's own document says the memory tops out at **64 GB at 8533 MT/s in one
  slot**. So "fast like soldered" is nearly true, not exactly (soldered reaches
  9600), and "upgraded" means replaced, never added to. Both are in the trace
  and the tests.
- The suggested "solder joints reworked" counter was dropped. The LPDDR5X is
  still soldered, to the module; what a service call replaces on a soldered
  design is the board. The ledger models the board.
- Dell's press release attaches the LPCAMM2 line to the 5S models; Dell's
  specification document confirms it for the 16. The 14 rests on Notebookcheck.
- Naming: Dell's March 25, 2026 release says "Dell brings back Precision — now
  Dell Pro Precision" and does not use the words "Pro Max" in its body.
  Notebookcheck reports the mapping as Pro Max → Pro Precision 5, Pro Max
  Premium → Pro Precision 7, and Pro Max Plus to be replaced by a Pro Precision
  9 in 2027. So the rename is Dell's for the Precision name and trade press's
  for the tier-by-tier mapping, and Pro Max Plus machines remain current.

## Sources

- Dell, Pro Precision 5 16 PW516261 Setup and Specifications (May 2026, Rev. A00), read from a third-party mirror — https://cdn.iceshop.nl/objects/mmo_149622633_1784817160_1966_385394.pdf
- Dell newsroom, March 25, 2026 — https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~03~dell-reimagines-commercial-pcs-with-new-sleek-and-powerful-designs.htm
- Notebookcheck, announcement — https://www.notebookcheck.net/Dell-unveils-Dell-Pro-Precision-5-Series-14-and-16-with-Intel-Panther-Lake-and-LPCAMM-memory.1251264.0.html
- Notebookcheck, 16-inch on sale (May 29, 2026) — https://www.notebookcheck.net/Dell-releases-new-16-inch-laptop-with-64-GB-LPCAMM2-RAM-and-Nvidia-graphics.1310669.0.html
- Notebookcheck, 2026 Dell Pro hands-on — https://www.notebookcheck.net/Dell-is-back-in-the-laptop-game-2026-Dell-Pro-laptops-hands-on.1271200.0.html
- iFixit, LPCAMM2 — https://www.ifixit.com/News/95078/lpcamm2-memory-is-finally-here
- Samsung, 990 PRO data sheet (queue-depth-1 random read, DCI-330) — https://download.semiconductor.samsung.com/resources/data-sheet/Samsung_NVMe_SSD_990_PRO_Datasheet_Rev.1.0.pdf
- Wikipedia, Panther Lake (two memory channels, LPDDR5X-9600) — https://en.wikipedia.org/wiki/Panther_Lake_%28microprocessor%29

Not opened: Dell's product page and owner's (service) manual for the model;
Dell's specification document for the 14-inch; JEDEC's JESD318 announcement
(https://www.jedec.org/node/9357, seen in search results only); Micron's
LPCAMM2 page (the fetch failed, so none of Micron's space or power percentages
are quoted).

## Cross-references

`DellXPS14/` (soldered LPDDR5X beside the package: the design this argues
with), `DellPowerEdgeR760/` (DDR5 memory training as the longest stage),
`DellPowerEdgeR7725/` (the server answer to running out of memory slots),
`DellCircularDesign/initial_spec.md` (repairability and reuse),
`DellProMaxPlus/` (the workstation tier above, still under the old name).

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `lpcamm2-module`: A generic LPCAMM2 memory module (an Essencore part on a trade-show stand, not Dell's). The LPDDR5X chips sit on a small board that is screwed down onto a pad of contacts, so it can be removed. Credit: 4300streetcar · CC BY 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:Essencore_LPCAMM2_module_on_display_at_Computex_2025.jpg).
