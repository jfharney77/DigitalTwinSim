# Improvements

Five sets: IMP-001 to IMP-100 (2026-12-12), described first, [IMP-101 to IMP-200](#second-set-2026-12-16), all visual, and IMP-201 to IMP-300 in [`THIRD_SET_2026-12-30.md`](THIRD_SET_2026-12-30.md), which says item by item what is built. The fourth, IMP-301 to IMP-1300, is in [`FOURTH_SET_2026-12-31/`](FOURTH_SET_2026-12-31/README.md): 1,000 proposals, of which the 18 P1 items are built ([record](BATCH_2027-01-01.md)). The fifth, IMP-1301 to IMP-1400, is in [`FIFTH_SET_VISUAL_2027-01-01.md`](FIFTH_SET_VISUAL_2027-01-01.md): 100 visual proposals, 85 of them about zooming in on components, none built.

## First set (2026-12-12)

100 proposals, none built. 50 are visual and 50 are not. They are kept apart from `duet_claw_improvements/`, whose catalog and numbering a scheduled run owns, and were checked against its titles, `twin_improvements_2026-12/` and `future_enhancements/` to avoid repeats.

Priority: P1 23, P2 68, P3 9. Effort: S 26, M 59, L 15.

## Broken today

Found while writing the specs. Nothing here has been fixed.

- PhysicsME5 shows "1 in NaN": the server sends `pLoss1Y`, the UI reads `pLoss1y` ([IMP-001](IMP-001-nan-on-screen-camelcase-digits.md)).
- `stop_all.sh` kills whatever holds the port. GPU's kills :8000, which an unrelated project uses on this machine (IMP-054).
- The dev backends listen on every interface (IMP-055).
- `tools/check_twins.py` exits 1, and nothing runs it (IMP-052).
- The GitLab `deploy-frontend` job points at a `frontend/` directory that does not exist (IMP-053; the job was removed on 2027-01-01).
- Concurrent posts to GPU's live ingest can leave a recording that will not replay (IMP-086).
- 9 of 10 CustomerSetup drawings have text spilling out of boxes (IMP-035).
- compose prints unequal values joined by "=" (IMP-036).

## Visual

| ID | Title | Category | Priority | Effort |
|---|---|---|---|---|
| [IMP-001](IMP-001-nan-on-screen-camelcase-digits.md) | Stop printing "1 in NaN" and "undefined A": digit-suffixed fields miss the UI's names | Correctness | P1 | M |
| [IMP-002](IMP-002-hero-counter-sentence.md) | Fix the hero counter's doubled sentence: "would mean Above zero would mean..." | Visual | P1 | S |
| [IMP-003](IMP-003-timeline-phase-colours-repeat.md) | Make the Timeline tell phases apart when a trace has more than six | Visual | P1 | M |
| [IMP-004](IMP-004-phone-zoom-buttons-cover-map.md) | Move the phone zoom buttons off the diagrams they now cover | Visual | P1 | S |
| [IMP-005](IMP-005-compact-phone-header.md) | Shrink the phone header from about a third of the screen to two rows | Visual | P1 | M |
| [IMP-018](IMP-018-dlss-input-label-overflow.md) | NvidiaDLSS: the input-sample label spills out of both ends of its box | Visual | P1 | S |
| [IMP-024](IMP-024-powerflex-chunks-in-the-nodes.md) | DellPowerFlex: draw the chunks in the nodes so protection visibly drops to 68% and climbs back | Visual | P1 | M |
| [IMP-025](IMP-025-powerprotect-copies-on-the-shelves.md) | DellPowerProtect: fill the two Data Domains with copies and open the air gap on screen | Visual | P1 | L |
| [IMP-028](IMP-028-vxrail-primary-and-datastore.md) | DellVxRail: mark the elected primary and draw the four drive bays becoming one datastore | Visual | P1 | M |
| [IMP-029](IMP-029-triton-requests-in-the-pipeline.md) | NvidiaTriton: draw each request as a token in the queue, the batcher and the GPU, in both lanes | Visual | P1 | L |
| [IMP-031](IMP-031-exascale-layout-request-and-write-direction.md) | DellExascale: draw the one layout question, and reverse the dots when the checkpoint writes | Visual | P1 | M |
| [IMP-034](IMP-034-sn6000-one-set-of-fabric-lines.md) | DellPowerSwitchSN6000: one set of leaf-to-spine lines, routed clear of the optics and rack labels | Visual | P1 | M |
| [IMP-035](IMP-035-customersetup-drawing-text-fits.md) | Fit every label inside its box on the CustomerSetup drawings | Visual | P1 | M |
| [IMP-036](IMP-036-compose-seam-readout-not-equals.md) | compose: stop printing "0.04 = 0.01 MW" and draw the two sides against the tolerance | Visual | P1 | M |
| [IMP-039](IMP-039-physics-strip-charts-axes-events.md) | One strip chart for the scenario apps with a time axis, a value scale and event marks | Visual | P1 | L |
| [IMP-043](IMP-043-gpu-anatomy-true-sm-count.md) | GPU die anatomy: draw as many SM tiles as the cluster's label says | Visual | P1 | S |
| [IMP-006](IMP-006-phone-map-follows-the-step.md) | On phones, frame the lit parts of a map so their labels can be read | Visual | P2 | L |
| [IMP-007](IMP-007-anatomy-page-empty-column.md) | Fill the anatomy page's empty left half: pin the map while the overview scrolls | Visual | P2 | M |
| [IMP-008](IMP-008-flow-rate-labels-collide.md) | Keep flow-rate numbers off region names and off the edges of parts | Visual | P2 | M |
| [IMP-009](IMP-009-tour-camera-crops-labels.md) | Stop the tour camera slicing region names and map captions in half | Visual | P2 | M |
| [IMP-010](IMP-010-phone-tour-transport-bar.md) | Keep the tour's Play and Next on screen on a phone | Visual | P2 | M |
| [IMP-011](IMP-011-desktop-header-step-sentence.md) | Stop the desktop header wrapping into three lines around the step's sentence | Visual | P2 | M |
| [IMP-012](IMP-012-shared-physics-timeline.md) | One themed scrub timeline for the Physics apps, replacing 16 copies | Visual | P2 | L |
| [IMP-013](IMP-013-compare-maps-too-small.md) | Make side-by-side compare maps big enough to read | Visual | P2 | M |
| [IMP-014](IMP-014-telemetry-values-wrap.md) | Stop counter values breaking from their units and table numbers colliding | Visual | P2 | M |
| [IMP-016](IMP-016-loading-and-error-states.md) | Give every page a visible loading state and a plain error with Retry | Visual | P2 | L |
| [IMP-019](IMP-019-thinclient-crossing-labels.md) | DellThinClient: move "keystrokes" and "pixels" off the network-link block | Visual | P2 | S |
| [IMP-020](IMP-020-connectx8-routes-through-gutters.md) | NvidiaConnectX8: route the socket and RDMA paths around block labels, not across them | Visual | P2 | M |
| [IMP-021](IMP-021-runai-split-gang-mark.md) | NvidiaRunAI: replace the unreadable "a gang here spans servers" line with a linking mark | Visual | P2 | M |
| [IMP-022](IMP-022-h710-file-chip-follows-pool.md) | DellPowerScaleH710: the file chip covers the pool name during the tour | Visual | P2 | S |
| [IMP-023](IMP-023-m9825-two-budgets-on-the-rack.md) | DellPowerEdgeM9825: draw the two budgets that pay for the cores, and the 32 enclosures off screen | Visual | P2 | M |
| [IMP-026](IMP-026-promaxplus-weights-fill.md) | DellProMaxPlus: fill the 64 GB memory block as the weights cross, and keep them there | Visual | P2 | S |
| [IMP-027](IMP-027-privatecloud-pool-contents.md) | DellPrivateCloud: show what each pool holds, so storage can double while compute stands still | Visual | P2 | M |
| [IMP-030](IMP-030-powerstore-write-path.md) | DellPowerStore: draw the acknowledged write, host to both NVRAM drives and back | Visual | P2 | M |
| [IMP-032](IMP-032-lakehouse-pipe-shows-what-crosses.md) | DellDataLakehouse: make "Network: what crosses" show how much each source sends | Visual | P2 | M |
| [IMP-033](IMP-033-e3200-faceplate-port-grid.md) | DellPowerSwitchE3200: draw the front panel as ports that light when their devices have power | Visual | P2 | M |
| [IMP-037](IMP-037-compose-text-overflow.md) | compose: keep seam identities and injected config inside their cards | Visual | P2 | S |
| [IMP-038](IMP-038-compose-charts-scale-and-gap.md) | compose: give seam charts a scale and a shaded gap, and drop the empty loop boxes | Visual | P2 | M |
| [IMP-040](IMP-040-fabric-gauge-captions-clipped.md) | PhysicsFabric's gauge captions are clipped away; restore them and print the limits | Visual | P2 | S |
| [IMP-041](IMP-041-lab-grade-as-margin-bars.md) | Show a lab's grade as measured-against-limit bars, not "measured 464 s (needs <= 0)" | Visual | P2 | M |
| [IMP-042](IMP-042-keep-diagram-on-screen.md) | Keep the diagram and transport on screen while scrolling the scenario apps and GPU | Visual | P2 | M |
| [IMP-044](IMP-044-gpu-anatomy-legend-readable.md) | GPU die anatomy: a legend whose swatches can be told apart | Visual | P2 | S |
| [IMP-045](IMP-045-gpu-roofline-readable.md) | GPU: move the roofline under the die at a size where its labels can be read | Visual | P2 | M |
| [IMP-046](IMP-046-learn-course-map.md) | Learn: draw the course as a map of which module builds on which | Visual | P2 | L |
| [IMP-047](IMP-047-learn-level-control-and-tags.md) | Learn and CustomerSetup: stop the level control colliding with the intro, fix double tags | Visual | P2 | S |
| [IMP-048](IMP-048-scenarios-sticky-basket-needs.md) | scenarios: show need coverage and the site's power meter inside the sticky basket | Visual | P2 | M |
| [IMP-050](IMP-050-crossrefs-family-overview.md) | crossrefs: open on a family-to-family grid and focus one component's neighbours | Visual | P2 | L |
| [IMP-015](IMP-015-print-light-maps.md) | Print the diagrams on white, with the current step's caption | Visual | P3 | M |
| [IMP-017](IMP-017-legend-state-swatches.md) | Draw the legend's Failed and Absent keys so they can be told apart | Visual | P3 | S |
| [IMP-049](IMP-049-root-index-entry-tiles.md) | Replace the root index's link paragraph with picture tiles and even out the twin cards | Visual | P3 | M |

## Everything else

| ID | Title | Category | Priority | Effort |
|---|---|---|---|---|
| [IMP-051](IMP-051-node-backed-tests-skip-silently-in-ci.md) | Node-backed course and scenarios tests skip silently in the CI pytest shards | Engineering | P1 | S |
| [IMP-052](IMP-052-revive-check-twins-linter.md) | tools/check_twins.py fails with 147 problems and nothing runs it: repair it and gate on it | Engineering | P1 | M |
| [IMP-053](IMP-053-deploy-frontend-job-is-broken.md) | The deploy-frontend job targets a directory that does not exist and ignores the tests | Engineering | P1 | S |
| [IMP-054](IMP-054-stop-scripts-kill-unrelated-processes.md) | The stop_all.sh scripts kill whatever holds the port, including other projects' servers | Engineering | P1 | M |
| [IMP-056](IMP-056-smoke-the-hosted-site-before-publishing.md) | Publish the hosted site only after scripts/smoke_static.sh passes on the built files | Engineering | P1 | M |
| [IMP-074](IMP-074-course-predict-keyboard-and-screen-reader.md) | The course's predict-and-reveal loses keyboard focus and says nothing to a screen reader | Accessibility | P1 | S |
| [IMP-086](IMP-086-gpu-live-hub-lock.md) | Lock GPU's LiveHub so two concurrent posters cannot corrupt a recording | Correctness | P1 | S |
| [IMP-055](IMP-055-backends-bind-all-interfaces.md) | All 142 start_backend.sh scripts listen on every interface; default to loopback | Security | P2 | S |
| [IMP-057](IMP-057-github-has-no-test-workflow.md) | Add a GitHub Actions test workflow: origin publishes Pages but runs no tests | Engineering | P2 | M |
| [IMP-058](IMP-058-shard-e2e-smoke-and-make-it-gate.md) | Shard the e2e-smoke CI job from gen_ci.py so it can finish and become a real gate | Engineering | P2 | M |
| [IMP-059](IMP-059-pin-python-and-node-toolchains.md) | Pin the Python packages and the Node version: every install floats and CI mixes Node 20 and 24 | Engineering | P2 | M |
| [IMP-060](IMP-060-one-shared-venv.md) | One shared virtual environment instead of 142 copies using 11 GB | Performance | P2 | M |
| [IMP-061](IMP-061-run-root-pytest-in-parallel.md) | Run the 12-minute root pytest across cores with pytest-xdist | Performance | P2 | M |
| [IMP-062](IMP-062-pyodide-worker-never-retries.md) | A failed Pyodide boot is cached forever: every later run fails until the page is reloaded | Correctness | P2 | S |
| [IMP-063](IMP-063-deduplicate-static-snapshots-and-budget-the-site.md) | Store each static answer once and put a size ceiling on the whole hosted site | Performance | P2 | M |
| [IMP-064](IMP-064-level-store-and-control-into-twin-ui.md) | Move level.ts and LevelControl.tsx, copied 142 times each, into packages/twin-ui | Engineering | P2 | M |
| [IMP-065](IMP-065-late-response-overwrites-newer-reading-level.md) | A slow old response can overwrite a newer reading level: add one latest-wins fetch hook | Correctness | P2 | L |
| [IMP-066](IMP-066-error-boundary-for-every-frontend.md) | 141 of 142 frontends go blank on a render error: share GPU's ErrorBoundary | Engineering | P2 | M |
| [IMP-067](IMP-067-check-frontend-types-against-backend-models.md) | Check the 142 hand-written types.ts files against what each backend serves | Engineering | P2 | L |
| [IMP-068](IMP-068-hub-name-search.md) | Find a twin by name on the front page, and keep the filtered view in the address | Product | P2 | S |
| [IMP-069](IMP-069-related-links-in-twin-header.md) | Each twin says which course module, buying brief and customer setup use it | Product | P2 | L |
| [IMP-070](IMP-070-terms-on-this-step.md) | "Terms on this step": put the marked glossary definitions beside the trace | Learning | P2 | L |
| [IMP-071](IMP-071-catalog-hits-open-category.md) | A catalog search result should open the category it quoted, not the top of the page | Interaction | P2 | M |
| [IMP-072](IMP-072-copy-link-to-this-step.md) | "Copy link to this step" on narrative twins, carrying scenario and reading level | Product | P2 | M |
| [IMP-073](IMP-073-deep-links-in-open-tabs.md) | Deep links should work in an open tab and say when they name something that is gone | Correctness | P2 | M |
| [IMP-075](IMP-075-customersetup-diagrams-keyboard.md) | Customer setup walkthroughs and diagram links work only by sight and mouse | Accessibility | P2 | M |
| [IMP-076](IMP-076-tour-one-voice.md) | Narrated tours talk over screen readers and leave the voice to chance | Accessibility | P2 | S |
| [IMP-078](IMP-078-review-what-you-missed.md) | A review page in the course for the predictions and checks a reader got wrong | Learning | P2 | M |
| [IMP-079](IMP-079-lab-answers-as-links-and-into-progress.md) | Share a lab answer as a link, and let the course read the score the app gave | Learning | P2 | L |
| [IMP-080](IMP-080-scenario-basket-share-print-undo.md) | Send or print a buying basket, and stop one button from silently replacing it | Product | P2 | M |
| [IMP-082](IMP-082-ask-answers-keep-step-and-link-sources.md) | "Ask about this step" shows old answers under a new step and unclickable sources | Correctness | P2 | S |
| [IMP-083](IMP-083-announced-not-shipping-on-cards.md) | Say which products are announced and not shipping, with the date that was checked | Product | P2 | M |
| [IMP-085](IMP-085-labs-passed-by-changing-givens.md) | Close two lab shortcuts: an empty start battery, and an array that never fills | Correctness | P2 | M |
| [IMP-087](IMP-087-trusted-host-and-origin-guard.md) | Refuse foreign Host and Origin headers on every twin API | Security | P2 | M |
| [IMP-088](IMP-088-gpu-recording-store-failures.md) | Stop one bad name or file from turning GPU's live routes into 500s | Correctness | P2 | M |
| [IMP-089](IMP-089-nan-in-request-body-422.md) | Answer 422, not 500, when a request body carries NaN or Infinity | Engineering | P2 | M |
| [IMP-090](IMP-090-physics-inputs-need-bounds.md) | Give the scenario apps lower bounds: negative watts and zero capacity are accepted | Correctness | P2 | L |
| [IMP-091](IMP-091-gpu-custom-profile-limits.md) | Bound GPU's posted die profile and trace length | Correctness | P2 | M |
| [IMP-092](IMP-092-events-that-do-nothing-are-refused.md) | Refuse or report scenario events that name a part or a time that does not exist | Correctness | P2 | M |
| [IMP-093](IMP-093-gpu-peak-power-calibration-kernel.md) | Record GPU's measured peak power against the kernel that drew it | Correctness | P2 | S |
| [IMP-094](IMP-094-health-names-the-component.md) | Make /api/health say which component answered, and check it | Engineering | P2 | M |
| [IMP-097](IMP-097-physicscompute-seat-order-copy.md) | Correct PhysicsCompute's two map sentences that its engine contradicts | Correctness | P2 | S |
| [IMP-098](IMP-098-xe9680-feed-loss-agreement.md) | Make PhysicsCompute's XE9680 and the XE9680 twin agree on losing three supplies | Correctness | P2 | M |
| [IMP-100](IMP-100-hosted-dials-without-snapshots.md) | Fix hosted-site dials whose GET values have no snapshot and no engine | Correctness | P2 | M |
| [IMP-077](IMP-077-crossref-map-keyboard-and-links.md) | The cross-reference map is 148 tab stops with no name search and no link to a selection | Accessibility | P3 | M |
| [IMP-081](IMP-081-tour-questions-for-six-twins.md) | Six guided tours ask no question; write them and make the test require one | Learning | P3 | M |
| [IMP-084](IMP-084-compose-edit-a-chain.md) | Let a reader change one input of a coupled chain and see what arrives at the far end | Product | P3 | L |
| [IMP-095](IMP-095-csv-exports-escape-text.md) | Quote GPU's recording CSV and neutralise formula text in both CSV exports | Security | P3 | S |
| [IMP-096](IMP-096-build-hash-validation.md) | Validate #build= links before the page adopts them | Correctness | P3 | S |
| [IMP-099](IMP-099-rate-limit-ask-endpoint.md) | Put a concurrency and hourly limit on POST /api/ask | Security | P3 | S |

## Second set (2026-12-16)

100 more proposals, IMP-101 to IMP-200, all visual and none built. 101 to 160 are mostly twins that had no visual idea in any backlog, 161 to 180 are second looks, and 181 to 200 are shared parts and site pages. Each was written from saved screenshots (about 2026-12-10 to 12-15) or rendered pages plus the code, and checked against the first set, `duet_claw_improvements/`, `twin_improvements_2026-12/` and `future_enhancements/`.

Priority: P1 30, P2 67, P3 3. Effort: S 23, M 76, L 1. P1 here means the drawing is wrong, misleading or unreadable today.

Before building:

- Build IMP-181, 182 and 183 together; they change the same part of `packages/twin-ui`. IMP-182 goes with or after IMP-003.
- IMP-168 stops the refusal at the policy band; DCI-301 says the edge. Settle which first.
- IMP-169 and DCI-296 both draw the R6725 coolant path and should share one geometry.
- IMP-134: prefer its frontend-only option, because the main trace's format is meant to stay fixed.
- A spec that adds a served field changes golden digests; each says so.

| ID | Title | Priority | Effort |
|---|---|---|---|
| [IMP-102](IMP-102-r360-fitted-parts-and-what-holds-the-class.md) | DellPowerEdgeR360: draw only the parts this order fits, and mark the two that hold the server to a 35 °C room | P1 | M |
| [IMP-104](IMP-104-r570-tile-numbers-and-ledger-labels-clipped.md) | DellPowerEdgeR570: stop the memory figure printing over its bar and the stranded totals being cut off | P1 | S |
| [IMP-105](IMP-105-r660xs-one-chart-where-the-class-lines-meet.md) | DellPowerEdgeR660xs: draw the three class ceilings on one altitude chart, so the reader sees them meet near 3,000 m | P1 | M |
| [IMP-108](IMP-108-r760-parts-stay-on-once-powered.md) | DellPowerEdgeR760: keep parts that have come up visibly on, so the finished server does not look half switched off | P1 | M |
| [IMP-114](IMP-114-r7625-name-the-second-socket-and-wire-its-slots.md) | DellPowerEdgeR7625: give the second processor its missing name, and draw which slots each socket owns | P1 | M |
| [IMP-120](IMP-120-xe8640-four-loops-and-failed-pump.md) | DellPowerEdgeXE8640: draw four loops that do not overlap, mark the failed pump, and uncross the facility-water label | P1 | M |
| [IMP-124](IMP-124-powermax-fabric-reaches-the-drives.md) | DellPowerMax: run the InfiniBand fabric to the drive enclosure, which today it stops short of | P1 | S |
| [IMP-125](IMP-125-powerprotectone-unit-appears-when-policy-saved.md) | DellPowerProtectOne: leave the storage units empty until a policy makes them, and draw the policy making them | P1 | M |
| [IMP-128](IMP-128-s5212f-uplinks-match-the-count.md) | DellPowerSwitchS5212F: draw the number of uplinks the switch really has, and take the pair link's port out of them | P1 | M |
| [IMP-129](IMP-129-sn6600-one-coolant-path.md) | DellPowerSwitchSN6600: send the return manifold's coolant to the CDU, and move the dots onto the pipes | P1 | S |
| [IMP-136](IMP-136-scg-firewall-name-clear-of-port-labels.md) | DellSecureConnectGateway: stop printing port labels over the firewall's name, and route the audit line round the policy cache | P1 | S |
| [IMP-138](IMP-138-circulardesign-leak-leaves-from-recovery.md) | DellCircularDesign: take the leak out from behind Reclaim, and make the three exits as wide as their kilograms | P1 | M |
| [IMP-139](IMP-139-nim-weights-do-not-pass-through-the-backend.md) | NvidiaNIM: route the download and GPU-read arrows around the inference backend, not through it | P1 | S |
| [IMP-142](IMP-142-dell27plus4k-request-against-the-cable.md) | Dell27Plus4K: draw the request against the cable's bore, so 32.27 Gb/s visibly fails to enter 25.92 | P1 | M |
| [IMP-144](IMP-144-pro14premium-both-doors-stay-drawn.md) | DellPro14Premium: keep both management doors on the map, the Windows one broken and the other open | P1 | M |
| [IMP-154](IMP-154-ultrasharp52-one-region-per-computer.md) | DellUltraSharp52: draw each computer's region once, instead of printing its full size in every quarter | P1 | S |
| [IMP-161](IMP-161-physicsdata-good-is-not-red.md) | PhysicsData: stop painting a perfect anomaly detector red, and show what it caught and missed | P1 | M |
| [IMP-162](IMP-162-physicsresilience-segments-as-cells.md) | PhysicsResilience: draw segments as cells an intruder can or cannot cross, instead of painting safeguards red | P1 | M |
| [IMP-163](IMP-163-physicslifecycle-one-personality-at-a-time.md) | PhysicsLifecycle: show only the blocks the chosen product uses, so half the map is no longer a row of zeros | P1 | M |
| [IMP-164](IMP-164-physicsdatadomain-blocks-say-what-they-do.md) | PhysicsDataDomain: replace two blocks that read 100% every day with the numbers they really have | P1 | M |
| [IMP-166](IMP-166-physicsclient-ribbons-off-the-parts.md) | PhysicsClient: route the power ribbons around the battery, memory and palm rest instead of across them | P1 | M |
| [IMP-168](IMP-168-delldesksideagenticai-verdict-at-the-policy.md) | DellDesksideAgenticAI: move the refusal off the block borders and show the policy layer making it | P1 | S |
| [IMP-169](IMP-169-r6725-coolant-route-off-the-labels.md) | DellPowerEdgeR6725: take the coolant line off the part names and show two pipes, in and out | P1 | S |
| [IMP-170](IMP-170-thunderboltdock-lines-around-the-ports.md) | DellThunderboltDock: route the dock's wires between the blocks, so power no longer seems to feed the Wi-Fi | P1 | M |
| [IMP-178](IMP-178-xe9780-one-lane-per-gpu.md) | DellPowerEdgeXE9780: route each GPU's road to its own port around the other GPUs | P1 | M |
| [IMP-181](IMP-181-trace-charts-honest-scale.md) | Trace charts (twin-ui): print each scale and put compared fields on one scale, so 18,519 A no longer looks like 1,250 A | P1 | M |
| [IMP-182](IMP-182-trace-charts-step-lines-under-timeline.md) | Trace charts (twin-ui): draw steps as steps, lined up under the timeline, so the NVLink domain jumps to 72 instead of climbing | P1 | M |
| [IMP-183](IMP-183-ledger-flow-first-label-clipped.md) | Ledger flow (twin-ui): stop cutting the top half off the first label when its band is thin | P1 | S |
| [IMP-191](IMP-191-gpu-live-provenance-not-clipped.md) | GPU Live page: stop cutting "not captured on hardware" off the die heading | P1 | S |
| [IMP-198](IMP-198-customersetup-phone-drawing.md) | CustomerSetup on a phone: a readable drawing and a table that fits | P1 | M |
| [IMP-101](IMP-101-hs5610-two-technicians-on-the-map.md) | DellPowerEdgeHS5610: put both technicians on the map, so the reader sees one walk to the hot aisle while the other stays in front | P2 | M |
| [IMP-103](IMP-103-r470-draw-the-cage-fan-and-heatsink-fitted.md) | DellPowerEdgeR470: draw the front cage, fans and heat sink that each step actually fits, so the one change that flips the verdict is visible | P2 | M |
| [IMP-106](IMP-106-r670-bytes-from-drive-to-card.md) | DellPowerEdgeR670: draw the bytes from each half of the drives to the card, with the share that crosses UPI | P2 | M |
| [IMP-107](IMP-107-r6715-bus-speed-on-the-channels.md) | DellPowerEdgeR6715: draw each memory channel to the processor at its running speed, so one doubled channel is seen to slow all twelve | P2 | M |
| [IMP-109](IMP-109-r760thermal-fans-show-speed-and-watts.md) | DellPowerEdgeR760Thermal: draw each fan's speed and its share of the fan watts, so five fans are seen paying more than six | P2 | M |
| [IMP-110](IMP-110-r760xa-card-pairs-across-the-sockets.md) | DellPowerEdgeR760xa: draw the six card pairs, four of them crossing between the processors | P2 | M |
| [IMP-111](IMP-111-r760xd2-every-part-against-its-limit.md) | DellPowerEdgeR760xd2: show every part's distance to its limit, so the reader sees a rear disk, not a processor, set the fans | P2 | M |
| [IMP-112](IMP-112-r760xs-write-each-parts-ceiling-on-it.md) | DellPowerEdgeR760xs: write each part's room limit on the part, so the lowest number in the box is seen to set the room | P2 | M |
| [IMP-113](IMP-113-r7615-draw-the-gpus-being-refused.md) | DellPowerEdgeR7615: draw the GPUs in the risers, with a mark on the part that refuses them | P2 | M |
| [IMP-115](IMP-115-r770ap-cores-filling-past-the-channels.md) | DellPowerEdgeR770AP: draw 128 cores filling a socket, and show that those after about the 41st bring no more bandwidth | P2 | M |
| [IMP-116](IMP-116-r7725-hot-pages-move-between-tiers.md) | DellPowerEdgeR7725: draw the hot pages landing in the CXL cards and then changing places with cold ones | P2 | M |
| [IMP-117](IMP-117-r7725xd-drives-a-third-full-network-full.md) | DellPowerEdgeR7725xd: fill each drive and network card to what it is carrying, so idle drives beside a full wire can be seen | P2 | M |
| [IMP-118](IMP-118-r9810-where-the-second-socket-would-cut.md) | DellPowerEdgeR9810: draw a ghost line where a second socket would split the machine, with the accesses that would cross it | P2 | M |
| [IMP-119](IMP-119-t360-mark-the-two-parts-that-change-the-room.md) | DellPowerEdgeT360: outline only the parts that changed since the last build, so one card and its fan stand out | P2 | S |
| [IMP-121](IMP-121-xe9680-domain-boundary.md) | DellPowerEdgeXE9680: draw the NVLink domain as one outline that stops at the chassis wall, and the eight NICs as the only lines through it | P2 | M |
| [IMP-122](IMP-122-xe9685l-outline-only-what-started.md) | DellPowerEdgeXE9685L: stop outlining every block at once, so the eye goes to what this step switched on | P2 | S |
| [IMP-123](IMP-123-xr5610-rings-below-at-over.md) | DellPowerEdgeXR5610: make each part's temperature ring say below, at or over its line as the cabinet warms | P2 | S |
| [IMP-126](IMP-126-f910-directory-moves-between-pools.md) | DellPowerScaleF910: show the directory's 90 TB leaving one pool and arriving in the other, inside the nodes | P2 | M |
| [IMP-127](IMP-127-metadataiq-as-of-tag.md) | DellPowerScaleMetadataIQ: tag the index with how old it is, and hold the changes it has not seen on the clusters' side | P2 | M |
| [IMP-130](IMP-130-z9964f-trace-one-packet.md) | DellPowerSwitchZ9964F: trace one packet across both designs: three numbered switches here, five through the tier that is not built | P2 | M |
| [IMP-131](IMP-131-quantumx800-sharp-adds-in-the-switch.md) | DellQuantumX800: show SHARP adding in the switches, with last step's link width left as a ghost | P2 | M |
| [IMP-132](IMP-132-ds7710b-mark-the-stopped-switch-and-the-missing-link.md) | DellConnectrixDS7710B: draw the failed unit as failed, and label the link that is deliberately not there | P2 | S |
| [IMP-133](IMP-133-cyberdetect-restore-arrow-and-price.md) | DellCyberDetect: draw the restore from the named copy to production, with the hours of work it gives up | P2 | M |
| [IMP-134](IMP-134-idrac-host-off-and-the-wires.md) | DellIDRAC: put the powered-off host on the map and wire the controller to everything it reaches | P2 | M |
| [IMP-135](IMP-135-ome-two-verdicts-on-every-server.md) | DellOpenManageEnterprise: give every server two marks, what is installed and what the console last read, so the gap shows until the next inventory | P2 | M |
| [IMP-137](IMP-137-smartfabric-gate-on-the-deploy-line.md) | DellSmartFabricManager: draw the deploy gate, shut until a current reading matches, and stop drawing a fixed cable as still wrong | P2 | M |
| [IMP-140](IMP-140-omniverse-light-the-winning-route.md) | NvidiaOmniverse: light the route the winning value takes to the stage, and stop the weaker one where it loses | P2 | M |
| [IMP-141](IMP-141-dell14s-battery-cut-into-the-day.md) | Dell14S: cut the battery block into the day's activities, so 70 Wh is seen being spent | P2 | S |
| [IMP-143](IMP-143-oled39-small-highlight-and-held-white.md) | DellAlienwareOLED39: show the 1,300-nit highlight as a small patch and the white screen held to 300 | P2 | M |
| [IMP-145](IMP-145-pro5micro-ninety-cells-in-the-brick.md) | DellPro5Micro: fill the adapter with ninety one-watt cells, so the brick is seen running out | P2 | M |
| [IMP-146](IMP-146-pro7webcam-one-output-pixel-on-the-sensor.md) | DellPro7Webcam: draw one output pixel on the sensor, with its shutter time and the light it caught | P2 | M |
| [IMP-147](IMP-147-gb300-one-span-across-the-seam.md) | DellProMaxGB300: lay the 480 GB model across one 748 GB bar, over the seam between the two memories | P2 | M |
| [IMP-148](IMP-148-promaxmicro-asked-and-who-took-it.md) | DellProMaxMicro: show what each chip asked for, and whether heat or the brick took the rest | P2 | M |
| [IMP-149](IMP-149-promaxslim-stop-mark-on-the-ceiling-that-holds.md) | DellProMaxSlim: put a stop mark on the ceiling that is holding: rail, cooler or slot | P2 | M |
| [IMP-150](IMP-150-p27-call-pips-on-the-laptop.md) | DellProP27Conferencing: three pips on the laptop for the call's camera, microphones and speakers | P2 | S |
| [IMP-151](IMP-151-proplusearbuds-selector-with-two-sockets.md) | DellProPlusEarbuds: draw the multipoint block as a selector with two sockets and one lever | P2 | M |
| [IMP-152](IMP-152-precision7r1-one-drawing-of-the-link.md) | DellProPrecision7R1: draw each flow on the link once, and draw the cut when the link drops | P2 | M |
| [IMP-153](IMP-153-rugged12-shell-heat-budget.md) | DellProRugged12Tablet: stack the four heat sources on the back shell, with the watts the limit refused | P2 | M |
| [IMP-155](IMP-155-xps14-core-cells-asleep-and-awake.md) | DellXPS14: one cell per core, so "the big cores sleep" and "two of four are awake" can be counted | P2 | S |
| [IMP-156](IMP-156-gsync-frames-on-the-range-ruler.md) | NvidiaGSync: place this step's frames on a refresh-range ruler under the signal chain | P2 | M |
| [IMP-157](IMP-157-rtx5090-one-meter-six-unmeasured-pins.md) | NvidiaGeForceRTX5090: draw one current meter on the 12 V plane and six pins with none | P2 | M |
| [IMP-158](IMP-158-jetson-thor-two-loops-against-one-deadline.md) | NvidiaJetsonAGXThor: run both loops along one 50 ms ruler, so the offloaded one is seen to cross the deadline | P2 | M |
| [IMP-159](IMP-159-bluefield3-five-gates-that-the-mode-closes.md) | NvidiaBlueField3: five gates on the host's side, open as shipped and shut only after the power cycle | P2 | M |
| [IMP-160](IMP-160-hyperion-command-lines-to-the-wheel.md) | NvidiaDRIVEHyperion: draw the two command lines to the wheel, with the one in charge touching it | P2 | M |
| [IMP-165](IMP-165-physicsrackpower-strips-fill-to-the-breaker.md) | PhysicsRackPower: fill each phase strip to its share of the breaker, with the 80% and trip lines on the map | P2 | M |
| [IMP-167](IMP-167-physicscdu-facility-valve-on-the-pipe.md) | PhysicsCDU: draw the facility valve on its pipe, opening and hitting its stop | P2 | M |
| [IMP-171](IMP-171-gb10-out-and-back-lanes.md) | DellProMaxGB10: draw the cable as two lanes, out and back, clear of the adapter names | P2 | S |
| [IMP-172](IMP-172-safebios-measurement-out-verdict-back.md) | DellSafeBIOS: draw the measurement leaving the PC and the verdict coming back from outside | P2 | M |
| [IMP-173](IMP-173-nativeedge-requests-start-at-the-device.md) | DellNativeEdge: draw the connection starting at the device, so "pulled, not pushed" is visible | P2 | M |
| [IMP-174](IMP-174-cloudiq-links-with-the-batch-on-them.md) | DellCloudIQ: connect the pipeline and mark where this batch of telemetry is | P2 | M |
| [IMP-175](IMP-175-s5448f-capacity-label-off-the-bonds.md) | DellPowerSwitchS5448F: move the capacity reading to where it covers nothing, and keep the cables off the switch name | P2 | S |
| [IMP-176](IMP-176-kyber-heat-leaves-at-each-stage.md) | NvidiaKyber800VDC: show where the 123.6 kW is lost, as a heat mark at each stage on the map | P2 | M |
| [IMP-177](IMP-177-ir7000-heat-leaves-the-rack.md) | DellIR7000: connect the CDU to facility water, so the heat has a way out on the map | P2 | M |
| [IMP-179](IMP-179-alienware-lines-as-wide-as-their-watts.md) | DellAlienware: make each power line as wide as its watts, and stop clipping "AC mains" | P2 | M |
| [IMP-180](IMP-180-perc13-energy-labels-clear-of-their-lines.md) | DellPERC13: make the energy pack readable when its three levels sit close together, and name the PCIe link | P2 | S |
| [IMP-184](IMP-184-desktop-tour-fits-one-screen.md) | Guided tour (twin-ui): fit the diagram, the narration and Play in one laptop window | P2 | M |
| [IMP-186](IMP-186-use-case-build-on-the-map.md) | Use cases (all narrative twins): make "This build in the chassis" readable and tie each row to its block | P2 | M |
| [IMP-187](IMP-187-catalog-compact-and-comparable.md) | Components & options (all narrative twins): compact option rows and a category bar that works on a phone | P2 | M |
| [IMP-188](IMP-188-scenario-strip-where-it-departs.md) | Failure scenarios (twin-ui): a shared picker that shows where the failure leaves the normal run | P2 | L |
| [IMP-189](IMP-189-scenario-app-gutters.md) | Physics apps: give the panels a page margin and room between controls and labels | P2 | S |
| [IMP-190](IMP-190-lab-limits-on-the-charts.md) | Labs: draw each limit on the live chart it applies to, so a reader sees the run cross it before grading | P2 | M |
| [IMP-193](IMP-193-dark-theme-on-static-pages.md) | Static pages: the hub, cross-references, scenarios and customer setups follow the dark theme | P2 | M |
| [IMP-194](IMP-194-hub-phone-list.md) | Hub on a phone: a compact list in place of 142 stacked picture cards | P2 | S |
| [IMP-195](IMP-195-glossary-index-columns.md) | Glossary: a dense index in columns in place of a 92,000 px column of cards | P2 | M |
| [IMP-196](IMP-196-learn-module-pictures.md) | Learn module pages: show the map of each twin beside its links, lit where the module looks | P2 | M |
| [IMP-197](IMP-197-not-running-is-not-an-error.md) | Liveness chips: make "not running" a quiet state, so red means something is wrong | P2 | S |
| [IMP-200](IMP-200-compose-map-of-the-seams.md) | compose: open "The seams" on one drawing of which engine feeds which, with the loop visible | P2 | M |
| [IMP-185](IMP-185-posters-show-the-signature-moment.md) | Posters (gen_posters.py): light the signature step and draw the phases as long as they take | P3 | M |
| [IMP-192](IMP-192-isometric-fills-the-stage.md) | Isometric view (twin-ui): frame the machine, not the headroom, and keep labels off the edges | P3 | M |
| [IMP-199](IMP-199-scenario-product-cards-compare.md) | Buying scenarios: product rows with a picture and bars for price and power, so options can be compared | P3 | M |
