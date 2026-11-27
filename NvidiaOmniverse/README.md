# NVIDIA Omniverse — an OpenUSD stage, composed

A narrative digital twin of the smallest piece of NVIDIA Omniverse that
explains the rest: how an OpenUSD stage is composed from layers. Same
architecture as the other twins in this repo (pure-engine FastAPI backend,
React/Vite frontend in the house clean-design skin), on the
`DellPrivateCloud/` template.

## The one idea

**Nobody overwrites anybody's file.**

Omniverse is a set of libraries, a development kit (Kit SDK) and reference
workflows for building simulation and digital-twin applications on OpenUSD,
the scene description Pixar open-sourced in 2016. What every Omniverse
application reads is a *stage*, and a stage is not a file. It is composed on
demand from files called layers. Each layer holds opinions (one layer's
statement of one value), OpenUSD orders the opinions by a fixed strength
rule, and the strongest wins when the stage is read. The weaker layer's file
is not modified. Take the stronger opinion away and the weaker one is what
the stage reads again.

The trace (`GET /api/compose`) is a factory-cell digital twin assembled by a
CAD tool, a layout tool, a simulation tool and a reviewer, and it follows
one value, the robot's speed limit:

| Phase | What happens | Composed speed limit |
|---|---|---|
| `empty` | Three tools, a reviewer, no files | none |
| `asset` | CAD exports `robot.usd` (2.0 m/s, 250 kg) | none (no stage) |
| `root` | Layout tool authors the root layer `cell.usda` | none (no robot) |
| `reference` | `layout.usda` references the robot and places it | 2.0 from `robot.usd` |
| `simulate` | `sim.usda` listed above layout, sets 1.5 | 1.5 from `sim.usda` |
| `override` | Reviewer writes `review.usda` (0.5), not yet listed | still 1.5 |
| `resolve` | `review.usda` listed first; stage recomposed | 0.5 from `review.usda` |
| `mute` | `review.usda` muted; no file written | 1.5 from `sim.usda` |
| `update` | CAD re-exports `robot.usd` (2.5 m/s, 262 kg) | 1.5; mass reads 262 |

The idea is carried three ways:

- **Hero counters.** `sourceLayersModifiedByOthers` exists to be 0 and
  `fileConversions` exists to be 0. Both are counted.
- **Geometry.** Every layer is the same box, drawn in the engine's own
  strength order; the referenced asset sits below the stack with a gap; each
  tool sits beside the one file it owns; the composed stage is the only
  thing (with the composition step) drawn across every layer.
- **Tour.** The signature step `stronger-opinion-wins` pins trace step 6
  (`resolve`), the step that makes the same claim.

## The resolver is real, and a subset

`backend/app/engine.py` holds a small layer model and a resolver over it.
Every composed value in the trace comes out of that resolver; none is typed
into a step.

Modelled, correctly:

- **Local (the L of LIVRPS)**: the root layer and its sublayers, gathered
  depth-first in listed order, earlier stronger, as one layer stack.
- **References (the R)**: a referenced prim's opinions arrive beneath every
  local one, with paths translated (`/Robot/Gripper` is read as
  `/Cell/Robot/Gripper`), and the target's own layer stack is resolved
  recursively by the same rule.
- **Layer muting**: a muted layer is skipped when the layer stack is built.

Omitted, and said so in the engine, the catalog and the overview: inherits,
variant sets, relocates, payloads, specializes; list-editing of reference
lists (prepend/append/delete); time samples and value clips; layer offsets;
instancing; the session layer; metadata resolution. Where a prim's own
reference and an ancestor's would both apply, the prim's own is taken as
stronger (a simplification). Values are default values: strongest wins,
nothing merges.

## Invariants (`backend/tests/`, 83 tests)

Shared: `assert_trace_invariants` with a real `TraceProfile` (phase order,
all nine phases reached, advancing clock, only real regions lit),
`assert_deterministic`, `assert_engine_is_pure`, `assert_tour_invariants`.

Engine (`test_engine.py`):

- **Nobody modifies anybody's file**: `sourceLayersModifiedByOthers == 0` on
  every step, while `editsByOwner` rises to 9, so the zero is not the zero
  of nothing happening.
- **The counter is counted, not declared**: every write goes through
  `apply_edit`, which takes a SHA-256 of every file before and after. The
  same ledger given a non-owner's write reads 1; a write that renames the
  file's owner is still charged; a write that changes nothing is not an edit.
- **Overwrite counterfactual**: the reviewer edits the file that holds the
  value. Same model: the stage reads the same 0.5, the counter reads 1, and
  the earlier 1.5 is in no file afterwards.
- **Weaker files are byte-identical across the override**: the digests of
  `sim.usda`, `layout.usda` and `robot.usd` at `resolve` equal those at
  `simulate`.
- **The stronger opinion wins**: at `resolve` the opinions are review 0.5
  (local), sim 1.5 (local), asset 2.0 (reference), in that order.
- **A file off the stage has no say**: `review.usda` is on disk for a whole
  step before the composed value moves.
- **Muting restores the earlier value and writes nothing**: every digest at
  `mute` equals the one at `resolve`.
- **A change beneath flows through where nobody overrides**: after the
  re-export, mass reads 262 and the speed limit still reads 1.5.
- **Exact arithmetic**: `opinionsAuthored == valuesResolved +
  opinionsShadowed + opinionsIgnored` on every step, no tolerance; the
  ignored count is recomputed independently from the ledger rows.
- **Composition is the unique longest stage**: `cycleCost` is the number of
  layer sites the resolver consulted (32 at `resolve`, 25 on the steps
  either side). The honest cost of the idea is that the value is in no
  single file.
- **No conversions between tools, and the export is counted**:
  `fileConversions == 0` on every step; `exportsToUsd` is 1, then 2 after
  the re-export. `exchange_counterfactual()` gives each tool its own format
  and the same counter reads 3.
- Resolver checked directly: depth-first sublayers, swapping two sublayers
  swaps the winner without changing a digest, local beats reference even
  from the weakest sublayer, path translation, recursion into the
  referenced layer's own stack.

Anatomy (`test_anatomy.py`): strength is position never size; sublayer rows
in the engine's `SUBLAYER_ORDER`; the asset below the stack with a wider
gap; the root strip spans its sublayers and stops short of the asset; each
tool level with the file it owns (owner map imported from the engine);
authors, then files, then composition, then the stage; only the stage and
the composition step span every layer; runtime above and storage below.

Tour (`test_tour.py`): signature step pins `resolve` by label; it is the
longest beat and pins the longest stage; no beat lights a file that does
not exist yet; scripts at levels 1/3/5 with no code identifiers.

## Run

```
./NvidiaOmniverse/scripts/start_all.sh   # backend :8113, frontend :5286
./NvidiaOmniverse/scripts/stop_all.sh
cd NvidiaOmniverse/backend && . .venv/bin/activate && python -m pytest -q
cd NvidiaOmniverse/frontend && npm run build
```

Vite proxies `/api` to `http://localhost:8113`. Pages: `/` (the stage),
`#anatomy`, `#components`, `#usecases`, `#tour`, `#tour/stronger-opinion-wins`;
`#phase=<name>` and `#step=N` deep-link the trace.

## Where research changed the brief

- **`fileConversions` is zero only between tools.** The CAD export into USD
  is itself a conversion out of a native format, and a lossy one. The twin
  keeps `fileConversions` (layers a tool reads in a non-USD format, counted
  from each staged layer's format) at 0 and adds `exportsToUsd`, which is 1
  and then 2, and says so on every surface.
- **"Removing the override restores the original" is done by muting, and the
  value that returns is the previous winner.** With three opinions in play
  the value that comes back is the simulation layer's 1.5, not the CAD
  file's 2.0. OpenUSD's API documents muting as a call on the stage; it does
  not say whether muting is saved. The twin says muting changes no file and
  that removing the sublayer entry is the saved equivalent.
- **The override is written one step before it takes effect.** A layer that
  is on disk and not in the stage's composition has no say, so `override`
  and `resolve` are separate phases.
- **The mnemonic has moved.** NVIDIA's Learn OpenUSD material now writes
  LIVERPS, adding relocates. The twin uses LIVRPS, notes the newer spelling,
  and lists relocates among the arcs it omits.
- **A fourth step was added at the end** (`update`): the asset is
  re-exported beneath the stack and nothing above is regenerated. It is the
  `DellPrivateCloud/` claim in this medium.

## Product shape, names that moved, and status (as read November 2026)

- **Omniverse Launcher**: deprecated 1 October 2025 (NVIDIA legacy-tools
  page). Kit, templates and connectors are now obtained from GitHub and NGC.
- **Nucleus**: Nucleus Workstation deprecated 1 October 2025; Nucleus Cache
  and Navigator end-of-life; Enterprise Nucleus Server continues on NGC and
  Live Sync runs through it. NVIDIA states no long-term plan for Nucleus in
  the pages read. The twin does not claim ovstorage replaces it.
- **Omniverse libraries** (ovrtx, ovphysx, ovstorage; also ovstage,
  ovnewton, ovui, ovstream on the developer page): ovrtx, ovphysx and
  ovstorage were early access per NVIDIA's 8 April 2026 post, with a
  production release "later in 2026". Whether that release has happened was
  not confirmed, so the twin says "early access (NVIDIA, April 2026)".
- **Kit SDK**: still NVIDIA's route for a new full application. USD Composer
  and USD Explorer are now Kit App Templates, not installable apps.
- **Omniverse Cloud**: an NVIDIA note (search excerpt) says Omniverse on
  cloud has been offered as part of DGX Cloud since 24 July 2025. The 2024
  "Omniverse Cloud APIs" are absent from the current developer page; no
  statement of rename or withdrawal was found, and the catalog says their
  status is unverified.
- **Blueprints** listed on the developer page: Mega (multi-robot fleet
  simulation), DSX (gigawatt-scale AI factories), GR00T-Mimic, interactive
  fluid simulation digital twin.
- **OpenUSD**: AOUSD Core Specification 1.0 announced 17 December 2025.

## Sourced / illustrative / the twin's own reading

**Sourced:** the dates and statuses above; the strength ordering and that
sublayers form one "local" layer stack gathered depth-first (NVIDIA Learn
OpenUSD); muted layers "do not participate in value resolution or
composition" and the root layer cannot be muted (OpenUSD `UsdStage` API);
`physics:mass` and `xformOp:translate` are real attribute names.

**Illustrative:** the factory cell, every value in it (speeds, masses,
positions, grip force), the `factory:` attributes, file names, elapsed
minutes, and the 200-robot count in the second use case.

**The twin's own reading, labelled in the copy:** that the layout tool owns
the root layer and makes every edit to its sublayer list (OpenUSD assigns no
owners); "layer sites consulted" as the measure of composition cost (a real
implementation caches its prim indices); direct references ranking above
ancestral ones; the three counterfactual native formats.

**Unpublished or unverified:** status and versions of ovstage, ovnewton,
ovui and ovstream; the current status of the 2024 Omniverse Cloud APIs;
whether the libraries have reached production release; licensing of ovrtx
and ovstorage.

**Use cases:** `commissioning-review` is representative (the trace itself).
`fleet-in-a-facility` rests on NVIDIA listing the Mega blueprint; the
configuration is representative. `library-in-an-existing-app` rests on
NVIDIA's April 2026 post (route and partner names); the configuration is
representative and describes no named company's product.

## Sources

Opened and read:

- NVIDIA Developer, Omniverse — https://developer.nvidia.com/omniverse
- NVIDIA Developer blog, 8 April 2026, Omniverse libraries —
  https://developer.nvidia.com/blog/integrate-physical-ai-capabilities-into-existing-apps-with-nvidia-omniverse-libraries/
- NVIDIA Developer, Omniverse Launcher (deprecated) —
  https://developer.nvidia.com/omniverse/legacy-tools
- NVIDIA Learn OpenUSD, What is LIVERPS? —
  https://docs.nvidia.com/learn-openusd/latest/creating-composition-arcs/strength-ordering/what-is-liverps.html
- OpenUSD API, `UsdStage` (the `MuteLayer` text) —
  https://openusd.org/release/api/class_usd_stage.html
- Linux Foundation, 17 December 2025, AOUSD Core Specification 1.0 —
  https://www.linuxfoundation.org/press/alliance-for-openusd-announces-core-specification-1.0-the-universal-language-for-building-3d-worlds

Opened in part: the OpenUSD glossary
(https://openusd.org/release/glossary.html) — only the first part of the
page was read and the definitions were not reached.

Read second-hand, from search excerpts only: the 24 July 2025 note on
Omniverse on DGX Cloud; the March 2024 Omniverse Cloud APIs announcement;
the NGC "Omniverse Production Branch 26h1" listing and Kit 109 release
notes (not quoted in the twin); Autodesk and SideFX forum descriptions of
muting; the developer-forum question on Nucleus's future.

Not opened: the AOUSD Core Specification itself; the Omniverse on DGX Cloud
documentation; any blueprint's own page or repository.

All pages were fetched through a summarizing tool, so quotations in the
twin are limited to the short phrases that tool returned verbatim.

## Cross-references

`DellPrivateCloud/` (a layer of a stack is swapped and nothing beneath
moves), `DellDataLakehouse/` (the data is never copied to be used),
`DellPowerScale/` and `DellPowerScaleAzure/` (one namespace over many nodes;
here one stage over many files), and `compose/` (this repository's own
composition of twins, where one engine's trace becomes another's scenario
and an identity is asserted across the seam).
