# Improvements (2026-12-12)

100 proposals, none built. 50 are visual and 50 are not. They are kept apart from `duet_claw_improvements/`, whose catalog and numbering a scheduled run owns, and were checked against its titles, `twin_improvements_2026-12/` and `future_enhancements/` to avoid repeats.

Priority: P1 23, P2 68, P3 9. Effort: S 26, M 59, L 15.

## Broken today

Found while writing the specs. Nothing here has been fixed.

- PhysicsME5 shows "1 in NaN": the server sends `pLoss1Y`, the UI reads `pLoss1y` ([IMP-001](IMP-001-nan-on-screen-camelcase-digits.md)).
- `stop_all.sh` kills whatever holds the port. GPU's kills :8000, which an unrelated project uses on this machine (IMP-054).
- The dev backends listen on every interface (IMP-055).
- `tools/check_twins.py` exits 1, and nothing runs it (IMP-052).
- The GitLab `deploy-frontend` job points at a `frontend/` directory that does not exist (IMP-053).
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
