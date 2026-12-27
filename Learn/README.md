# Learn the twins

A course over the twins in this repository. Each twin teaches one idea; this
puts them in a teaching order, asks a question before each one, links the
step of the running twin that settles the answer, and checks every link,
cite and quoted number against the code.

The design brief, with the evidence behind every answer, is
[`docs/COURSE_DESIGN.md`](../docs/COURSE_DESIGN.md).

## Open it

```
./Learn/scripts/serve.sh                 # http://localhost:5172/Learn/
scripts/dev.sh DellPowerFlex             # then start the twins a module uses
```

`serve.sh` serves the repository root on 5172 (reserved in `ports.json` as
`reserved.learnPages`), so the pages' relative links to `../CustomerSetup/`
resolve. Opening `Learn/index.html` straight from disk also works; the
liveness chips behave most consistently over http.

## The modules

| Module | Twins | The one idea |
|---|---|---|
| The roofline | GPU | Compute-bound or memory-bound is the kernel's ratio against the chip's ridge point |
| A server wakes up | R760, iDRAC | A plugged-in server is never off; memory training is the slow stage |
| Heat in one box | R760Thermal | Fans are part of the load they cool; fan power goes as speed cubed |
| Eight GPUs, then seventy-two | XE9680, XE9712, PhysicsCompute | Where the NVLink domain's wall sits is the decision |
| Liquid: heat in equals heat out | IR7000, PhysicsCDU | A loop makes three numbers equal; coordination decides what gives |
| Storage arithmetic and the mirrored ack | PhysicsME5, PowerStore | Every write costs more than one write |
| Deleting the controller | PowerFlex, PowerScale, Exascale, PhysicsStorage | Scale-out removes one thing and the design follows |
| The fabric: lossless two ways | SN6000, Quantum-X800, PhysicsFabric | Ethernet proves it loses nothing to congestion; InfiniBand cannot express that loss; both pay in backpressure |
| Survive, verify, contain | PowerProtect, CyberDetect, FortZero, PhysicsResilience | Three separate questions: survive, clean, reachable |
| Running the estate | CloudIQ, VxRail, PrivateCloud, NativeEdge, PhysicsFleet | Operations is where architecture sends its bills |
| Inference at the edge | ProMaxPlus, GPU, PhysicsClient | Decode is memory-bound, so never move the weights again |
| Capstone: stand up an AI factory | PhysicsAIFactory, PhysicsCompute, CustomerSetup | GPUs idle because data did not arrive |

Eight more modules cover the twenty NVIDIA twins, ordered from one card to
one megawatt. They are electives (`core: false`), gathered in their own
**NVIDIA stack** track and listed in the electives track too:

| Module | Twins | The one idea |
|---|---|---|
| One plug, one limit | GeForce RTX 5090 | The connector states its limit before the load; the total is held, the six pins are not measured |
| The frame's journey | Reflex, DLSS, G-SYNC, GeForce NOW | Where a frame waits, which pixels were computed, and what each technique costs |
| Sharing a GPU | MIG, Run:ai, compose (`c9`) | A wall cannot lend, and a loan can be called in |
| Serving a model | Dynamo-Triton, NIM | When to run a request, and which build of the model to load |
| One scene, many authors | Omniverse | The stronger opinion wins when the stage is read; no weaker file is rewritten |
| The loop closes on the machine, safely | Jetson AGX Thor, Jetson Orin Nano Super, IGX, DRIVE Hyperion | A round trip is paid in every cycle; safety must not depend on the AI stack |
| The adapter is a computer | ConnectX-8, BlueField-3 | The kernel leaves the data path; the host leaves the control path, in one mode only |
| The rack: amps, watts, cables and light | 800 VDC and Kyber, Grace, Vera Rubin NVL72, Quantum-X Photonics | Each deletes one physical thing and presents the bill |

Every one of the twenty was re-verified against primary sources
(`<Twin>/VERIFICATION.md`), and several findings limit what a question may
claim. Where a twin's number is illustrative or disputed, the module asks about
the mechanism and the reveal says which part is sourced and which is the twin's
model: Thor's on-board inference time, Reflex's exactly-summing ledger,
G-SYNC's 48 Hz floor, ConnectX-8's registration time, BlueField-3's Zero Trust
condition and its undrawn reset, Grace's module swap, the Vera Rubin drawing's
front bays, and the IGX and DRIVE stop sequences. Keep that habit when editing
them.

Five existing modules point at the track with one line each
(`bridge.also`: a module id and a sentence in both registers, rendered under
"Where this leads" with a link). The Sharing a GPU module links the compose app
as an ordinary entry with a `root` link and names the `partition-to-pool` chain
and coupling `c9` in prose, since only the capstone has a `couplings` section;
the entry also carries `chain` and `couplings` as data so
`test_compose_entries_name_real_chains` can pin them.

Seven electives (rack power, the shared chassis, the rugged edge, dedupe,
modernizing without migrating, the laptop power path, the data pipeline) use
the same template. Tracks are ordered subsets for different readers: the
whole course, AI infrastructure, storage and backup, power and cooling,
security, platform operations, a short predict-only version, what goes wrong,
the NVIDIA stack, the electives, and the labs.

## When it goes wrong

Thirty narrative twins (ten Dell, twenty NVIDIA) serve a second trace beside the happy path: one failure,
with its own invariant and tests, opened with `#scenario=<id>`. The module
that teaches each twin carries a "When it goes wrong" stop for it, after the
checks: a prediction with options, the deep link into the failure trace
(locked until the reader commits), the answer hidden until revealed, and the
tests that settle it. The "What goes wrong" track strings the thirty stops
together and shows only them; a stop is done when its answer is revealed.
Outside that track the stops are optional and do not count toward finishing a
module.

| Module | Twin | Scenario | Opens at |
|---|---|---|---|
| A server wakes up | DellIDRAC | `firmware-update-rollback` | `&step=7` |
| Eight GPUs, then seventy-two | DellPowerEdgeXE9712 | `coolant-fault` | `&phase=leak` |
| Storage arithmetic and the mirrored ack | DellPowerStore | `node-loss-failover` | `&phase=degraded` |
| The fabric: lossless two ways | DellPowerSwitchSN6000 | `gray-link` | `&phase=blind` |
| Survive, verify, contain | DellPowerProtect | `cleaning-gc` | `&step=5` |
| Survive, verify, contain | DellCyberDetect | `dwell-exceeds-retention` | `&phase=verdict` |
| Running the estate | DellCloudIQ | `connected-no-data` | `&phase=stale` |
| Running the estate | DellVxRail | `node-add-mismatch` | `&phase=refused` |
| Running the estate | DellNativeEdge | `attestation-fails` | `&phase=quarantine` |
| The laptop's power path | DellAlienware | `charge-taper-diagnostics` | `&phase=heat` |
| One plug, one limit | NvidiaGeForceRTX5090 | `half-seated-connector` | `&phase=sense` |
| The frame's journey | NvidiaReflex | `cpu-bound` | `&phase=queue` |
| The frame's journey | NvidiaDLSS | `input-starved` | `&phase=ceiling` |
| The frame's journey | NvidiaGSync | `below-the-floor` | `&phase=held` |
| The frame's journey | NvidiaGeForceNOW | `path-collapses` | `&phase=starve` |
| Sharing a GPU | NvidiaMIG | `uncontained-memory-error` | `&phase=reset` |
| Sharing a GPU | NvidiaRunAI | `non-preemptible-over-quota` | `&phase=waits` |
| Serving a model | NvidiaTriton | `queue-overflows` | `&phase=overflow` |
| Serving a model | NvidiaNIM | `no-profile-fits` | `&phase=failed` |
| One scene, many authors | NvidiaOmniverse | `broken-reference` | `&phase=missing` |
| The loop closes on the machine, safely | NvidiaJetsonAGXThor | `loop-overruns` | `&phase=act` |
| The loop closes on the machine, safely | NvidiaJetsonOrinNanoSuper | `model-does-not-fit` | `&phase=retry` |
| The loop closes on the machine, safely | NvidiaIGX | `safety-mcu-heartbeat-lost` | `&phase=safe` |
| The loop closes on the machine, safely | NvidiaDRIVEHyperion | `both-computers-fault` | `&phase=fallback` |
| The adapter is a computer | NvidiaConnectX8 | `registration-fails` | `&phase=register` |
| The adapter is a computer | NvidiaBlueField3 | `left-in-dpu-mode` | `&phase=compromise` |
| The rack: amps, watts, cables and light | NvidiaKyber800VDC | `rectifier-trips` | `&phase=shed` |
| The rack: amps, watts, cables and light | NvidiaGraceCPU | `memory-fault-on-module` | `&phase=swap` |
| The rack: amps, watts, cables and light | NvidiaVeraRubinNVL72 | `module-not-seated` | `&phase=check-fails` |
| The rack: amps, watts, cables and light | NvidiaQuantumXPhotonics | `laser-source-fails` | `&phase=servicecall` |

## Do it: the graded labs

Sixteen of the apps a module opens carry graded labs ([`docs/LAB_PATTERN.md`](../docs/LAB_PATTERN.md)):
a goal, its constraints, a scenario the reader builds with the app's own
controls, and a pure scoring function that grades the trace. The module that
teaches the idea carries one lab stop, after the failure stops — the lab's
goal, the lever to look at, the deep link (`#lab=<id>`), and the tests that
pin the lab itself. The course never grades: the app does, in its own engine,
and the reader marks the stop passed here to keep their place.

The **Labs** track visits only those stops, in course order. A stop is done
when it is marked passed; outside that track a lab is optional and does not
count toward finishing a module.

| Module | App | Lab | Title |
|---|---|---|---|
| Heat in one box | DellPowerEdgeR760Thermal | `psu-sweet-spot` | Find the PSU sweet spot |
| Eight GPUs, then seventy-two | PhysicsCompute | `worst-seat` | Keep the worst seat cool |
| Liquid: heat in equals heat out | PhysicsCDU | `full-rack-lean-pumps` | Full rack, leanest pumps |
| Storage arithmetic and the mirrored ack | PhysicsME5 | `pay-the-write-tax` | Pay the write tax |
| Deleting the controller | PhysicsStorage | `size-for-the-survivor` | Size for the survivor's worst hour |
| The fabric: lossless two ways | PhysicsFabric | `elephants-on-a-budget` | Tame the elephants on a power budget |
| Survive, verify, contain | PhysicsResilience | `back-within-a-day` | Back within a day, losing as little as you can |
| Running the estate | PhysicsFleet | `headroom-for-the-last-day` | Headroom for the last day |
| Inference at the edge | PhysicsClient | `charge-while-you-play` | Charge while you play |
| Capstone: stand up an AI factory | PhysicsAIFactory | `feed-the-worst-day` | Feed the cluster on its worst day |
| Rack power: the runtime the battery really has | PhysicsRackPower | `three-feeds-eight-servers` | Three feeds, eight unequal servers |
| Shared chassis: the noisy neighbor | PhysicsMX7000 | `spread-the-heat` | Spread the heat |
| Rugged edge: the filter nobody changed | PhysicsXR | `dust-and-heat` | Six months of dust, one hot afternoon |
| Dedupe as arithmetic: the entropy alarm | PhysicsDataDomain | `branch-box-memory` | How long can the branch box remember? |
| The laptop's power path | DellAlienware | `fit-the-brick` | Fit the game inside the brick |
| The data pipeline: the bottleneck moves | PhysicsData | `quiet-and-quick` | A detector that is quiet and quick |

## The chain, coupled

The capstone module ends where the course has been heading: `compose/`, which
runs two engines at once and asserts an identity across the hand-off. Its last
section links the `factory-fed` chain — the AI factory computed from the other
engines' traces rather than from its own aggregates — and the seam table, and
names the couplings that chain leans on (`c1`…`c4`, `c8`). Those ids and the
chain id are pinned against `compose/catalog.py` and `compose/presets.py`.

## Progress that survives the browser

The course keeps progress in `localStorage` under `learn-progress-v1` and
nowhere else. Two pages, linked from the course home, make it portable. There
are no accounts and no server: the file is the record.

- `progress.html` shows a printable summary, downloads the progress as a small
  JSON file, and loads such a file back in. Loading adds to what the browser
  holds and never undoes anything done there; on an empty browser the result
  is exactly what the file held.
- `teacher.html` loads several files and shows one row per file and a
  module-by-module grid. It stores nothing and uploads nothing.

A file carries two fingerprints. `course.hash` is the SHA-256 of the canonical
JSON of `window.COURSE`, so a summary says which version of the course it was
earned on. `contentHash` is the SHA-256 of the rest of the file, so a file
changed after export is reported and is not loaded until the reader asks. It is
not a signature: there is no key and anyone can recompute it. Both pages say,
in both registers, that this is a record, not a credential.

A file from another course version loads. Modules the course in front of the
reader does not have are kept in the stored progress, listed under the summary
by the title the file carried, and written into the next export.

Lab scores are typed in by the reader from the app's result (an optional field
on each lab stop), because the course cannot read the app's grade. Dates are
the day an answer was committed, a module finished and a lab marked passed.

The logic (hash, export, read, merge, summarise) is `progress.js`, a pure
module with no DOM, storage, network or clock, loaded by both pages and run
under node by `tests/test_progress.py`. `progress-page.js` draws both pages.
`e2e/learn_progress.check.mjs` does the round trip in a real browser against
the repository root or the hosted build:

```
python3 -m http.server 6172 --directory . --bind 127.0.0.1 &
SITE_URL=http://127.0.0.1:6172 node e2e/learn_progress.check.mjs
```

The Learn pages follow the device's light or dark setting, or the theme chosen
in a twin (`twin-theme`); the dark tokens are at the top of `learn.css`.

## How it is built

```
Learn/
  index.html            course home: tracks, modules, progress
  modules/<id>.html     one page per module (generated shells)
  course.js             the course as data: window.COURSE = <JSON>
  prereqs.js            what a track skips: the pure part (see below)
  learn.js              renderer + progress store (plain ES5, no build)
  learn.css             accents over ../CustomerSetup/shared/setup.css
  scripts/serve.sh      python3 -m http.server 5172 over the repo root
  scripts/gen_pages.py  writes modules/<id>.html from course.js
  tests/test_links.py   pins everything below
  tests/test_prereqs.py track order, the skipped-prerequisite table, the gates
```

- **Pages load `course.js`, `prereqs.js`, `learn.js`, then `../CustomerSetup/shared/setup.js`.**
  `learn.js` renders synchronously, so when `setup.js` runs on
  `DOMContentLoaded` the entry links exist and get their liveness chips, start
  hints and step-count readout (`data-twin-port` / `data-twin-start` /
  `data-twin-trace`, the same markup the CustomerSetup pages use). The shared
  files are used unchanged.
- **Predict first.** A module's entry links stay locked until the reader
  commits to an answer; then the answer can be revealed, with the pytest case
  that settles it.
- **Progress** lives in `localStorage["learn-progress-v1"]`, every access in a
  `try/catch`. A module is done when its answer is revealed and every check is
  marked (the predict-only track needs only the reveal). Nothing is graded.
- **Reading level** uses the twins' shared `twin-reading-level` key through
  `setup.js`: levels 1 and 2 read the novice register, 3 to 5 the standard one.
  Everything a reader meets is authored in both: the idea, the prerequisite,
  the objectives, the question, the reveal, the checks, the how-to and
  bridging lines under the links, and the bridge. Options are leveled where
  the standard wording uses a term the novice text has not introduced. The
  pytest ids under an answer show in the standard register only. The short
  track reads novice unless the reader has already picked a level.
- **Dell clean design**: no eyebrow text, no visible step or module numbering,
  no divider rules, no highlighted text, no serifs.

## What a track skips

A module's `prereqs` are ideas, and a track may leave out the module that
teaches one. Ten of the eleven tracks do (26 skipped modules, counted once a
track; the table is `SKIPPED` in `tests/test_prereqs.py`). `prereqs.js` works
out what each track takes for granted, and `learn.js` acts on it:

- **A gate.** A module whose track skips a prerequisite opens with that
  module's own `predict` question, ahead of the objectives. A right answer is
  noted. A wrong one shows the answer and a link to the skipped module. Nothing
  is locked either way. At most two questions open a module: the two skipped
  prerequisites deepest in the prerequisite graph, later in course order on a
  tie; the rest stay links in the "Before you start" line.
- **Tracks with no prediction** ("What goes wrong", "Labs") get one line with
  the links and no question.
- **The track page** lists each skipped module once: "Assumes … · you answered
  its question right", "you missed its question" or "not yet asked". A reader
  who already committed the module's own prediction on another track is not
  asked again.
- **The store** keeps `gates[trackId][moduleId] = { predicted, right }` beside
  `modules` in `learn-progress-v1`. A record without `gates` means nothing was
  asked, and loads as before. `progress.js` exports, imports and merges it (an
  answer given in this browser stays).
- **Order.** A track may skip a prerequisite; it may not teach it after the
  stop that needs it. `test_no_track_puts_a_module_before_its_own_prerequisite`
  fails on that. "Power and cooling" (M4 now before M5) and "Platform
  operations" (M7 and M9 now before M10) were reordered to pass it.

`e2e/learn_gates.check.mjs` clicks it in a browser against the repo root
served as files.

## Adding or changing a module

1. Write for what the reader will see. Quote the twin's on-screen step
   numbers (they count from one; `#step=N` counts from zero) and its on-screen
   phase labels, never engine ids or field names. Quote the number the screen
   shows, not the bound a test asserts. A question has to be answerable from
   what the page and the linked steps have shown by then, and the lede, the
   objectives and the locked link labels must not give the prediction away
   (`lockedLabel` is the neutral label shown until the reader commits).
2. Edit `course.js` (it must stay valid JSON after `window.COURSE = `).
   A link is one of: `tour` (`#tour/<id>`), `phase` (`#phase=<name>`), `step`
   (`#step=N` with an `expectPhase`), `scenario` (`#scenario=<id>` with the
   scenario's exact `title`), `root`, `lesson` (GPU `#live/tour`, with the
   lesson id to step to), or `setup` (a CustomerSetup page).
3. Cite the test that settles each answer as `path::test_name`, and add a
   `pins` entry (`twin`, `step` or `"agg": "max"`, `field`, `value`) for every
   trace number the text quotes.
   A number quoted from a physics app's guided scenario gets a
   `scenarioPins` entry instead (`twin`, `scenario`, `step` as a tick index
   with -1 for the last, `field` in the wire's camelCase, `value`, an optional
   `tol`, and an optional `patch` merged into the scenario body when the text
   tells the reader to change a control). Under a link, `how` says what to do
   and what to watch; on an entry, `note` says why the reader is being sent
   there and how its numbers relate to the previous twin's. Each entry carries
   the twin's `pageTitle`, which the page compares with whatever answers on
   the port.
4. A failure stop goes in the module's `failures` list: `twin`, `port`,
   `name`, `scenario`, `at` (a `phase`, or a `step` with `expectPhase`),
   `trace` (the GET endpoint; a POST twin gives a `request` with `method`,
   `endpoint` and `body` instead), `label`, `q` and `a` in both registers,
   `options`, `answer`, `cite`, and `pins` read from the failure trace. Add
   the twin to the `what-goes-wrong` track's step for that module.
5. To point from one module at another outside its own track, add
   `"also": [{"module": "<id>", "text": {standard, novice}}]` to its `bridge`.
6. Run `python3 Learn/scripts/gen_pages.py`, then `pytest Learn`.

## How the tests read a twin, and what happens when they cannot

A quoted number, the phase a `#step=N` lands on and a failure scenario's trace
can only be checked by running the twin. The tests do that **in-process**: they
borrow the package name `app` for one twin at a time through
`twinkit.testing.claim_backend` (the mechanism the root `pytest` uses) and
hand it back afterwards. That needs only `pydantic`, `fastapi` and `httpx` in
the interpreter running pytest, so no per-twin `.venv` is required. The twin's
own `backend/.venv` is the fallback, run as
`Learn/tests/_twin_jobs.py <job> <json args>`; both paths call the same
functions in that file.

A twin that neither path can run is never a silent pass:

- by default, the row for that twin is a `pytest.skip` that names the twin and
  says why;
- with `LEARN_REQUIRE_TRACES=1` it is a failure. The `pytest` job in
  `.gitlab-ci.yml` sets this, so the `Learn` shard cannot go green without
  reading every twin the course quotes.

The five tests that need a running twin are parametrised (`PARAMS` in
`test_links.py`, wired up in `tests/conftest.py`): one row per twin, or per
failure stop, so one unreadable twin skips or fails its own rows and the rest
are still checked. `LEARN_TRACE_MODE=inprocess` or `=subprocess` forces one
path (default `auto` tries in-process, then the venv).

Every run ends with a count of what was actually compared, for example
`Learn compared against the twins: 187 numbers pinned, 42 phases checked,
26 tour ids checked`, then each counter, how the twins were read, and any twin
that was not read. If those numbers are zero, the run checked nothing.

## What the tests pin

`Learn/tests/test_links.py` (`python3 Learn/tests/test_links.py` or
`pytest Learn`, and part of the root `pytest`):

- ports against `ports.json`, and 5172 reserved and unused by any twin;
- `#phase=` names against the twin's `engine.py`, `#step=N` against the
  phase the trace actually has at N;
- `#tour/<id>` against the `TourStep` ids in the twin's `tour.py`, and a
  failure if a module links a twin that has a tour without using it;
- `#scenario=<id>` and its title against `GuidedScenario` in `presets.py`;
- every number quoted from a guided scenario (`scenarioPins`), by posting the
  scenario the app itself serves, patched as the text instructs, to the app's
  own `/api/simulate`;
- both registers on every prerequisite, objective, check, how-to and note,
  and a bridge into every twin after a module's first;
- each entry's `pageTitle` against the twin's `index.html`, unique per twin;
- a narrative twin's failure `#scenario=<id>` against its backend: the id is
  named in `backend/app`, and, through the twin's real routes (FastAPI's
  `TestClient`), it is listed by `GET /api/scenarios`, its trace returns 200, an
  unknown id returns 404, and the `&phase=` or `&step=` it pauses on is where
  the course says;
- every number a failure stop quotes, read from the failure trace;
- the failure-stop contract, and that the "What goes wrong" track visits every
  stop exactly once;
- every cite resolves to an existing test function;
- every quoted number, read from the twin's default trace;
- every lab stop against the app's own `backend/app/labs.py`: the lab id
  exists, the title and difficulty are the app's, the port is the twin's
  registered frontend port, its `App.tsx` answers `#lab=<id>`, the cites
  resolve, the goal and lever are in both registers, and a module whose app
  has labs and links none fails;
- the Labs track: exactly the lab stops, in course order, `labsOnly` set, and
  `learn.js` still handling all three;
- the capstone's coupled chain: every coupling id against `compose/catalog.py`,
  the chain id against `compose/presets.py`, the port, both registers, both
  cites, and `#chain=` / `#seams` in compose's `App.tsx`;
- every `bridge.also` pointer against the module list, in both registers;
- a compose entry's chain id, chain title and coupling ids against
  `compose/presets.py` and `compose/catalog.py`, and that the prose names them;
- trace endpoints against `main.py`, CustomerSetup links against disk, module
  pages against the generator, tracks and prerequisites for consistency, the
  predict/check contract, both registers, and no visible numbering.
