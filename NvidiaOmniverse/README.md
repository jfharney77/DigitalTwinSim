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

- **Local (the L of LIVERPS)**: the root layer and its sublayers, gathered
  depth-first in listed order, earlier stronger, as one layer stack.
- **References (the R)**: a referenced prim's opinions arrive beneath every
  local one, with paths translated (`/Robot/Gripper` is read as
  `/Cell/Robot/Gripper`), and the target's own layer stack is resolved
  recursively by the same rule.
- **Layer muting**: a muted layer is skipped when the layer stack is built.
- **Variant sets (the V)**: the selection is taken from the strongest site
  that states one and used in every layer stack below; the selected variant
  sits beneath the authoring stack's local opinions and above references.
- **Payloads (the P)**: references, weaker than references, that the stage may
  leave unloaded.
- **Inherits (the I)**: a prim takes the opinions authored on its class,
  beneath its own local ones and above everything a reference brings. The arc
  is implied in every layer stack that references the one that authored it,
  with the class path mapped through the reference.
- **Specializes (the S)**: the same reach, and weaker than every opinion that
  arrives any other way, at every level of referencing.

The happy path uses only L and R; V and P are shown by the
`variants-and-payloads` scenario and I and S by `inherits-and-specializes`.

Omitted, and said so in the engine, the catalog and the overview:
relocates; arcs or selections authored inside a variant;
application fallback selections; list-editing of reference, inherit and
specialize lists (prepend/append/delete); time samples and value clips; layer offsets;
instancing; the session layer; metadata resolution. Reference lists are
explicit lists: a stronger layer's list replaces a weaker layer's, which is
OpenUSD's rule for an explicit list. Where a prim's own reference and an
ancestor's would both apply, the prim's own is stronger. That is OpenUSD's
documented rule (glossary, "Direct Opinion"; AOUSD Core Specification,
"Strength Ordering"), not a simplification. Values are default values:
strongest wins, nothing merges.

## Invariants (`backend/tests/`)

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
  referenced layer's own stack, a direct reference over an ancestral one,
  and a stronger layer's explicit reference list replacing a weaker one's.

Anatomy (`test_anatomy.py`): strength is position never size; sublayer rows
in the engine's `SUBLAYER_ORDER`; the asset below the stack with a wider
gap; the root strip spans its sublayers and stops short of the asset; each
tool level with the file it owns (owner map imported from the engine);
authors, then files, then composition, then the stage; only the stage and
the composition step span every layer; runtime above and storage below.

Inherits and specializes (`test_classes.py`): the new `PrimSpec` fields
default empty and no earlier layer uses them; the happy path's speed limits,
site counts and arcs are what they were; each row of the scenario's table,
with the rule it rests on quoted in the test; the class rule reaches 2 robots
and wins on 1, whatever the sublayer order; the Core Specification's worked
examples come out in its order; every step lists the opinions OpenUSD 26.11
listed, in its order; a cycle of inherits ends.

Tour (`test_tour.py`): signature step pins `resolve` by label; it is the
longest beat and pins the longest stage; no beat lights a file that does
not exist yet; scripts at levels 1/3/5 with no code identifiers.

## Scenario: `variants-and-payloads`

`GET /api/compose?scenario=variants-and-payloads` (`backend/app/variants.py`,
`#scenario=variants-and-payloads`). The asset gains a `mode` variant set and a
geometry payload (`robot_geom.usdc`, drawn on the composed stage, not a map
region).

| Step | Phase | Selection | Speed limit | Mass | Prims |
|---|---|---|---|---|---|
| 0 | stock | standard (asset) | 0.5 from review.usda | 250 kg | 7 |
| 1 | select | collaborative (layout.usda) | 0.5 from review.usda | 250 kg | 7 |
| 2 | unmask | collaborative | 2.0: the asset's local opinion beats its variant | 250 kg | 6 |
| 3 | variant | collaborative | 0.25 from the variant | 250 kg | 6 |
| 4 | unload | collaborative | 0.25 | none (payload only) | 4 |
| 5 | deselect | standard (asset) | 2.0 from the standard variant | none | 3 |

The ledger closes with two more terms: authored = resolved + shadowed +
ignored + unselected + unloaded. In this scenario `cell.usda` holds the
reference, not `layout.usda`, so muting the layer that holds the selection
leaves the robot on the stage. Its files are written as real `.usda`
(`engine.to_usda`; the happy path keeps its flat reading form, so its digests
did not move). `tests/test_usd_parity.py` compares the resolver with OpenUSD's
on every step and on 400 random stacks. It needs `pip install usd-core`, which
is not a requirement of this backend, so it is skipped without it; run on
12 December 2026 against usd-core 26.11, it passed. Rules read the same day
from the OpenUSD glossary and the AOUSD Core Specification 1.1.0 are quoted
beside the tests in `tests/test_variants.py`.

## Scenario: `inherits-and-specializes`, one rule for every robot

`GET /api/compose?scenario=inherits-and-specializes` (`backend/app/classes.py`,
`#scenario=inherits-and-specializes`, DCI-399). The cell gains a second robot
that references the same `robot.usd`, and a fifth author, a safety officer,
whose `safety.usda` holds one opinion: a speed limit of 1.0 m/s on
`/_class_Robot`, a class the asset's robot inherits. The trace starts where
the happy path stands at `mute`.

| Step | Phase | What is written | `/Cell/Robot` speed | `/Cell/Robot2` speed | Grip force, both |
|---|---|---|---|---|---|
| 0 | one-robot | the happy path at `mute` | 1.5, sim.usda, local | not on the stage | 140, robot.usd, reference |
| 1 | second-robot | layout.usda references the asset again | 1.5, local | 2.0, robot.usd, reference | 140, reference |
| 2 | class | robot.usd: empty `class "_class_Robot"`, `/Robot` inherits it | 1.5 | 2.0 | 140 |
| 3 | safety | safety.usda, listed first: 1.0 on the class | **1.5**, local beats inherited | **1.0**, safety.usda, inherited beats reference | 140 |
| 4 | mute-safety | nothing (safety.usda muted) | 1.5 | 2.0 again | 140 |
| 5 | default | robot.usd: `class "_spec_Gripper"` with 100, the gripper specializes it | 1.5 | 2.0 | 140, the asset's own value beats the default |
| 6 | strip | robot.usd drops its own grip force | 1.5 | 2.0 | 100, robot.usd, specialized |

Why each value, by LIVERPS:

- **Robot2 reads 1.0 at `safety`.** No layer of the cell has a local opinion
  on `/Cell/Robot2`. The inherit arc is authored in `robot.usd`, and the Core
  Specification says each inherit arc "implies the presence of an inherit arc
  in all upstream layer stacks that introduced the original layer stack ... up
  to and including the root layer stack". The class path lies outside the
  referenced `/Robot`, and inherit arcs map "all other paths to themselves", so
  the cell's own stack is read at `/_class_Robot`, where `safety.usda` says
  1.0. Inherits come before references, so the asset's 2.0 is shadowed. The
  OpenUSD glossary's own example ends the same way: "even though the
  referenced /TreeB had specified its own primvars:displayColor ... the
  reddish color override in /class_Tree wins."
- **Robot still reads 1.5.** `sim.usda` has an opinion on `/Cell/Robot`
  itself. Glossary: "inherited opinions are weaker than direct opinions on
  prims that inherit the opinions. This allows us to always create exceptions
  to the broadcast behavior". `safety.usda` is the strongest sublayer and
  loses anyway: sublayer order ranks opinions at one spec path, and these are
  at two. A class-wide rule holds on every robot except those the cell
  already overrides directly.
- **The default loses at `default` and shows at `strip`.** Glossary: "any
  opinion expressed directly on the specialized prim will always be stronger
  than any opinion expressed on the base prim, in any referencing context."
  Core Specification: "opinions introduced by specializes arcs are *globally*
  weaker than other opinions." NVIDIA's Learn OpenUSD: the base's spec "is
  applied to all specializes destination prims if there isn't another authored
  opinion for that spec."

Counters, all counted from the resolver: `classRuleReaches` and
`classRuleWinsOn` (2 and 1 at `safety`), `defaultReaches` and `defaultWinsOn`
(2 and 0 at `default`, 2 and 2 at `strip`), `robotsChanged` (1, 1, 0, 1, 1, 0,
2 across the steps). With two prims on one asset a value count no longer
equals an opinion count, so this trace's ledger closes on opinions: authored =
winning + shadowed + ignored. Composing the stage consults 41 layer sites
before the class exists and 73 after, with no value changed; the glossary
calls this "a runtime cost to keeping inherits live".

**Checked against OpenUSD itself.** The seven steps were written as `.usda`,
opened with usd-core 26.11 on 17 December 2026, and every opinion on the four
watched attributes compared in order (`UsdProperty::GetPropertyStack`): no
difference. `tools/omniverse_class_rule_oracle.py` prints that comparison;
its output is pinned as `OPENUSD_READS` in `tests/test_classes.py`, so the
check runs without OpenUSD. `tests/test_usd_parity.py` repeats it live and on
400 random stacks of classes, implied arcs through a reference and a payload,
a class of a class and a specialized base that inherits (3,000 were run once;
all agreed, in order). It is skipped where `usd-core` is absent.

**Where OpenUSD and a plain reading of the specification part.** Between two
specializes arcs the Core Specification's general rule would put one authored
on the prim itself ahead of one that arrives through its reference. OpenUSD
26.11 does the opposite: the arc met inside the reference comes first. The
resolver follows OpenUSD, and the engine's docstring says which is which.

**What the resolver still does not model:** relocates; an inherit, specialize,
reference, payload or selection authored inside a variant; list-editing of
the inherit and specialize lists (they are explicit lists here, as reference
lists are); the composition errors OpenUSD raises for an inherit whose target
has no spec in the authoring layer stack and for a cycle; instancing; time
samples and value clips; layer offsets; the session layer; metadata other
than variant selections. Inherits combined with variant sets were not part
of the random comparison. `flatten.py` has not been compared with OpenUSD on
a stage that uses these two arcs.

**Illustrative:** the second robot, the safety officer and `safety.usda`, the
1.0 m/s rule, the grip forces (unitless in this twin), every time. The map
does not draw `safety.usda` as a row: the class it writes on is drawn on the
composed stage, above the robots, and the specialized base below them.

## Scenario: `flattened-handoff`

`GET /api/compose?scenario=flattened-handoff` (`backend/app/flatten.py`,
`#scenario=flattened-handoff`). `flatten(disk, root, muted)` writes every prim
on the composed stage, at the values the stage reads, into one layer with no
sublayers, references, payloads or variant sets. The scenario hands that file
off and repeats the trace's last two moves against both.

| Step | Phase | Layered speed / mass | Flat file speed / mass | Opinions discarded |
|---|---|---|---|---|
| 0 | resolve (the main trace's state) | 0.5 m/s, 250 kg | not written | 0 |
| 1 | flatten | 0.5 m/s, 250 kg | 0.5 m/s, 250 kg | 4 |
| 2 | mute | 1.5 m/s, 250 kg | 0.5 m/s, 250 kg | 4 |
| 3 | update | 1.5 m/s, 262 kg | 0.5 m/s, 250 kg | 4 |

`opinionsDiscarded` is the opinions authored about the composed prims minus
the values the flat file keeps. The last step says when flattening is the
right choice: a frozen delivery. `tests/test_flatten.py` checks that the flat
copy agrees with the stage on 400 random stacks, and `test_usd_parity.py`
compares it with OpenUSD's `Stage.Flatten()` (passed on 12 December 2026 with
usd-core 26.11; skipped where the package is absent).

**Sourced:** what `Flatten` returns, that it removes most composition metadata
and keeps only selected variants (OpenUSD `UsdStage` API, read as downloaded
page text on 12 December 2026); that USD Composer offers "Save Flattened As"
(https://docs-prod.omniverse.nvidia.com/composer/latest/menu_file.html).
**Tried, not documented on that page:** muted layers and unloaded payloads are
not carried (usd-core 26.11). **Not modelled or not checked:** instancing and time samples; flattening a
stage that uses inherits or specializes; how other Omniverse applications
expose flattening; what Composer's command does with materials or meshes.
**Illustrative:** the file name `cell_flat.usda`, who runs it, the times.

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
  file's 2.0. OpenUSD's API documents muting as a call on the stage, and
  NVIDIA's Learn OpenUSD says muting "is not recorded in any layer, it is
  not saved". The twin says muting changes no file and that removing the
  sublayer entry is the saved equivalent. **This is true of OpenUSD and not
  of every Omniverse application:** Kit's `omni.kit.usd.layers` extension
  documents a "global" muteness scope in which mute states "will be
  persistent inside the customLayerData of root layer". Under that setting
  the `mute` step would write `cell.usda`. The trace models OpenUSD's
  behaviour (Kit's "local" scope), and the `mute` step, the tour, the
  review-layer region and the catalog all say so.
- **The override is written one step before it takes effect.** A layer that
  is on disk and not in the stage's composition has no say, so `override`
  and `resolve` are separate phases.
- **The mnemonic has moved.** The OpenUSD glossary, NVIDIA's Learn OpenUSD
  and the AOUSD Core Specification all write LIVERPS, adding relocates. The
  twin uses LIVERPS, notes that older material says LIVRPS, and lists
  relocates among the arcs it omits.
- **A fourth step was added at the end** (`update`): the asset is
  re-exported beneath the stack and nothing above is regenerated. It is the
  `DellPrivateCloud/` claim in this medium.

## Product shape, names that moved, and status (verified 27 November 2026)

- **Omniverse Launcher**: deprecated 1 October 2025 (NVIDIA legacy-tools
  page). Kit, templates and connectors are now obtained from GitHub and NGC.
- **Nucleus**: Nucleus Workstation deprecated 1 October 2025; Nucleus Cache
  and Navigator end-of-life; Enterprise Nucleus Server continues on NGC and
  Live Sync runs through it. NVIDIA states no long-term plan for Nucleus in
  the pages read. The twin does not claim ovstorage replaces it.
- **Omniverse libraries**: ovrtx, ovphysx and ovstorage were early access
  per NVIDIA's 8 April 2026 post, with a production release "later this
  year". **That release has not happened.** On GitHub on 27 November 2026:
  ovrtx 0.7.0 (14 November, flagged pre-release, README "currently
  pre-release software", NVIDIA proprietary licence); ovphysx 0.8.0 (13
  November, README "pre-release software and not yet mature", source Apache
  2.0, binaries under the NVIDIA Omniverse licence); ovstorage 0.4.0 (15
  October, "Preview", now on GitHub as well as NGC); ovstage 0.4.0
  (pre-release, proprietary); ovnewton 0.3.0; ovui 0.3.1; ovstream 0.5.7.
  NVIDIA's developer page is now titled "Omniverse Libraries" and calls the
  libraries "part of NVIDIA Agent Toolkit".
- **Kit SDK**: still NVIDIA's route for a new full application (April 2026
  post). USD Composer and USD Explorer are Kit App Templates, not
  installable apps. The `kit-app-template` repository has branches up to
  110.4.1.
- **Omniverse Cloud**: an editor's note on an NVIDIA blog post says "as of
  July 24, 2025, NVIDIA Omniverse on cloud is being offered as a part of
  NVIDIA DGX Cloud". The Omniverse on DGX Cloud documentation (first release
  August 2025, newest release note February 2026, pages last updated 4 March
  2026) is still served. NVIDIA's product page for it now redirects to the
  general Omniverse page, and the old Omniverse Cloud page redirects to DGX
  Cloud. No retirement notice was found. A January 2026 press report citing
  The Information says the earlier Omniverse Cloud service ended in August
  2025; NVIDIA has not confirmed it in anything read. The 2024 "Omniverse
  Cloud APIs" are absent from the current developer page; no statement of
  rename or withdrawal was found, and the catalog says their status is
  unverified.
- **Blueprints** listed on the developer page: Mega (multi-robot fleet
  simulation), DSX (gigawatt-scale AI factories), GR00T-Mimic, interactive
  fluid simulation digital twin.
- **OpenUSD**: AOUSD Core Specification 1.0 announced 17 December 2025 (the
  published document is v1.0.1, dated 12 December 2025). **Version 1.1.0 was
  released on 13 August 2026** and is the current one. The OpenUSD
  documentation read is for release 26.11.

## Sourced / illustrative / the twin's own reading

**Sourced:** the dates and statuses above; the strength ordering, that
sublayers form one "local" layer stack gathered depth-first with the layer
itself first and strongest, that local opinions beat those arriving across
an arc, and that a direct reference beats an ancestral one (OpenUSD
glossary, NVIDIA Learn OpenUSD, AOUSD Core Specification 1.1.0); that an
explicit reference list in a stronger layer resets the list (glossary,
"List Editing"); muted layers "do not participate in value resolution or
composition" and the root layer cannot be muted (OpenUSD `UsdStage` API);
muting is not saved in OpenUSD (NVIDIA Learn OpenUSD) and can be saved by
Kit (Kit layers extension); `physics:mass` and `xformOp:translate` are real
attribute names; OpenUSD's open-source release on 26 July 2016.

**Illustrative:** the factory cell, every value in it (speeds, masses,
positions, grip force), the `factory:` attributes, file names, elapsed
minutes, and the 200-robot count in the second use case.

**The twin's own reading, labelled in the copy:** that the layout tool owns
the root layer and makes every edit to its sublayer list (OpenUSD assigns no
owners); "layer sites consulted" as the measure of composition cost (a real
implementation caches its prim indices, as the glossary says); the three
counterfactual native formats. Direct references ranking above ancestral
ones was listed here before this verification pass; it is documented
OpenUSD behaviour and has moved to "sourced".

**Unpublished or unverified:** whether and when the libraries reach a
production (1.0) release; the present commercial status of Omniverse on DGX
Cloud; the current status of the 2024 Omniverse Cloud APIs; the report that
Omniverse Cloud ended in August 2025.

**Use cases:** `commissioning-review` is representative (the trace itself).
`fleet-in-a-facility` rests on NVIDIA listing the Mega blueprint; the
configuration is representative. `library-in-an-existing-app` rests on
NVIDIA's April 2026 post (route and partner names); the configuration is
representative and describes no named company's product.

## Sources

Every source below was re-read on 27 November 2026 as raw page text
(downloaded HTML converted to text locally), or as raw files from a Git
repository, with no summarizing tool in between. `VERIFICATION.md` has one
row per source and `sources.json` the machine-readable record.

- NVIDIA Developer, Omniverse Libraries — https://developer.nvidia.com/omniverse
- NVIDIA Developer blog, 8 April 2026, Omniverse libraries —
  https://developer.nvidia.com/blog/integrate-physical-ai-capabilities-into-existing-apps-with-nvidia-omniverse-libraries/
- NVIDIA Developer, Omniverse Launcher (deprecated) —
  https://developer.nvidia.com/omniverse/legacy-tools
- GitHub, ovrtx — https://github.com/NVIDIA-Omniverse/ovrtx
- GitHub, ovphysx — https://github.com/NVIDIA-Omniverse/PhysX/tree/main/ovphysx
- GitHub, ovstorage — https://github.com/NVIDIA-Omniverse/ovstorage
- NVIDIA Learn OpenUSD, What is LIVERPS? —
  https://docs.nvidia.com/learn-openusd/latest/creating-composition-arcs/strength-ordering/what-is-liverps.html
- NVIDIA Learn OpenUSD, What are inherit arcs? (read 17 December 2026) —
  https://docs.nvidia.com/learn-openusd/latest/creating-composition-arcs/inherits-specializes/what-is-inherits.html
- NVIDIA Learn OpenUSD, What are specialize arcs? (read 17 December 2026) —
  https://docs.nvidia.com/learn-openusd/latest/creating-composition-arcs/inherits-specializes/what-is-specializes.html
- NVIDIA Learn OpenUSD, Edit Targets and Layer Muting —
  https://docs.nvidia.com/learn-openusd/latest/beyond-basics/edit-targets-layer-muting.html
- Omniverse Kit, `omni.kit.usd.layers` overview (page shows extension 2.4.4) —
  https://docs-prod.omniverse.nvidia.com/kit/docs/omni.kit.usd.layers/latest/Overview.html
- OpenUSD API, `UsdStage` (the `MuteLayer` text) —
  https://openusd.org/release/api/class_usd_stage.html
- OpenUSD glossary, read in full —
  https://openusd.org/release/glossary.html
- Pixar, 26 July 2016, open-source release —
  https://openusd.org/release/press_opensource_release.html
- Linux Foundation, 17 December 2025, AOUSD Core Specification 1.0 —
  https://www.linuxfoundation.org/press/alliance-for-openusd-announces-core-specification-1.0-the-universal-language-for-building-3d-worlds
- AOUSD, USD Core Specification 1.0.1 and 1.1.0 (Markdown, cloned) —
  https://github.com/aousd/specifications-public
- NVIDIA blog, Omniverse services on Microsoft Azure (the 24 July 2025
  editor's note) —
  https://blogs.nvidia.com/blog/omniverse-cloud-services-microsoft-azure/
- NVIDIA documentation, Omniverse on DGX Cloud —
  https://docs-prod.omniverse.nvidia.com/omniverse-dgxc/latest/index.html
- NVIDIA newsroom, 18 March 2024, Omniverse Cloud APIs —
  https://nvidianews.nvidia.com/news/omniverse-cloud-apis-industrial-digital-twin

`docs.omniverse.nvidia.com` returned HTTP 403 to every request; the same
pages were read at NVIDIA's `docs-prod.omniverse.nvidia.com` address.

Read from one press report only, and labelled so in the catalog: the claim
that Omniverse Cloud ended in August 2025 (Digital Today, 6 January 2026,
citing The Information; The Information's article itself was not read).

Not read: any blueprint's own page or repository; the NGC listings; the
Autodesk and SideFX forum descriptions of muting and the developer-forum
question on Nucleus's future that the first build saw in search excerpts
(the catalog still mentions that the forum question exists; nothing else
rests on them).

## Cross-references

`DellPrivateCloud/` (a layer of a stack is swapped and nothing beneath
moves), `DellDataLakehouse/` (the data is never copied to be used),
`DellPowerScale/` and `DellPowerScaleAzure/` (one namespace over many nodes;
here one stage over many files), and `compose/` (this repository's own
composition of twins, where one engine's trace becomes another's scenario
and an identity is asserted across the seam).

## Photos

No photograph ships. Wikimedia Commons was searched on 2026-11-27 and 2026-11-30 for "Nvidia Omniverse". Omniverse is software; the results were people at events and unrelated artwork, and nothing shows hardware this twin draws.

## Failure scenario: `broken-reference`

`GET /api/compose?scenario=broken-reference` serves a second trace beside the
happy path (`GET /api/scenarios` lists both; an unknown id is a 404;
`#scenario=broken-reference` opens it in the UI, and `&phase=missing` pauses it
where the file is gone). The CAD tool moves its own `robot.usd` away from the
path `layout.usda` references, a tool reads the stage that composes without it,
and the CAD tool puts the file back.

| Step | Phase | Unresolved references | Prims | Values | Speed limit | Mass |
|---|---|---|---|---|---|---|
| 0 | composed | 0 | 5 | 7 | 1.5 m/s from sim.usda | 250 kg |
| 1 | missing | 1 | 4 | 5 | 1.5 m/s from sim.usda | none |
| 2 | reads | 1 | 4 | 5 | 1.5 m/s from sim.usda | none |
| 3 | restored | 0 | 5 | 7 | 1.5 m/s from sim.usda | 250 kg |

What must still hold, enforced in `backend/tests/test_scenarios.py`: the stage
composes on every step; the unresolved reference is counted from the layers;
`sourceLayersModifiedByOthers` is 0 throughout and the digests of `cell.usda`,
`layout.usda` and `sim.usda` never change; the asset returns with the digest it
left with; the happy path's trace is byte-identical to a pinned digest. The
failure states carry three extra fields (`unresolvedReferences`,
`missingFiles`, `primsOnStage`); the happy path's states do not. The engine is
not edited: the resolver already skipped a missing reference target.

**Documented** (OpenUSD API pages, read through a summarising fetch asked for
verbatim quotations on 4 December 2026): `PcpErrorInvalidAssetPath` is the
composition error for "invalid asset paths used by references or payloads", and
`UsdStage::GetCompositionErrors` returns "all composition errors encountered
when composing the prims and layer stacks on this stage". **This twin's
reading:** that the rest of the stage composes and the prim keeps its local
opinions (how OpenUSD is generally described; not quoted from a page read for
this scenario), the story of a moved file, and every value and time.
