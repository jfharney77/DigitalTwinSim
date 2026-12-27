# DellSmartFabricManager — fabric-intent digital twin

Same architecture as the other twins in this repo, applied to **Dell
SmartFabric Manager for SONiC** (SFM): a virtual appliance that designs,
deploys and looks after fabrics of Dell PowerSwitch switches running
Enterprise SONiC Distribution by Dell Technologies. It is software, so the
"anatomy" is an architecture map and the trace is the life of one fabric
intent.

The one idea: **the fabric is declared, not typed, and it is checked against
its cables before anything is pushed.** An operator picks a blueprint (a
predefined fabric design with its wiring plan) and states nine fabric-wide
values. The manager derives every switch's configuration from them, finds
the switches over the out-of-band management network, and compares the
cabling with the blueprint link by link. In the trace two cables were
swapped between racks 3 and 4, which leaves each of those leaves with both
uplinks on one spine. Validation catches it, nothing is pushed, a technician
moves the two cable ends, the validation is run again on a fresh reading,
and only then does the configuration go out.

Hero counters, both of which exist to be 0 and both computed from the switch
and link tables every step carries:

- `switchesConfiguredByHand` counts switches holding any line the manager
  did not derive. The ledger beside it closes: `configLinesPushed ==
  configLinesDerived` (90 lines from 9 inputs), switch by switch.
- `miscabledLinksCarryingTraffic` counts links that carry traffic while
  cabled somewhere the blueprint does not say. The tests run the
  counterfactual (`push_without_validation`) and get 2, with every routing
  session up and two racks one spine failure from isolation.

Beside them run two views of the same fact: `linksMismatched` is the
manager's count from its last reading, and `linksActuallyMiscabled` is where
the cables really are. After the recable the second is 0 and the first is
still 2 until the manager reads the switches again; the gate stays shut for
that step.

Neighbours: `DellPowerSwitchZ9964F/` draws this manager as one small box
beside its spines that "builds the fabric and is never in a packet's path";
this twin opens that box. `DellPowerSwitchSN6000/` is the fabric under
congestion, which is what the telemetry here would have to watch.
`DellOpenManageEnterprise/` is the same idea for server firmware (a declared
baseline, proven by a fresh inventory) and is the console Dell says SFM
integrates with. `DellQuantumX800/`'s subnet manager is the InfiniBand
relative: it programs the fabric and leaves the data path.
`DellAutomationStudio/initial_spec.md` (unbuilt) is about drift between a
running estate and its description, reconciled without editing the
description; this twin does not take that idea. Its default trace stops at
the first faithful build, and its one later scenario is narrower: see "The
hand-fix scenario" below.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{FabricView,FabricTables,AnatomyPage,
           CatalogPage,UseCasePage,IntentControls,IntentCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

## Run, test, build

- Run: `./DellSmartFabricManager/scripts/start_all.sh` (backend :8083
  background, frontend :5256 foreground). Stop:
  `./DellSmartFabricManager/scripts/stop_all.sh`.
- Backend tests: `cd DellSmartFabricManager/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd DellSmartFabricManager/frontend && npm run build`
- Frontend unit tests (the map's reading marks): `cd DellSmartFabricManager/frontend && npm test`
- Vite proxies `/api` to `http://localhost:8083`. The trace endpoint is
  `GET /api/intent`, returning `IntentResponse` (the trace, the intent's
  nine values, and the configuration derived for each switch).
- Pages: `/` (one intent), `#anatomy`, `#components`, `#usecases`, `#tour`
  and `#tour/<stepId>`; `#phase=<name>` and `#step=N` open the trace at a
  step.

## The trace

Phase order, one step each:
`racked → blueprint → intent → derive → discover → validate → recable →
revalidate → deploy → fabric → operate`.

## The hand-fix scenario (TI-053)

`GET /api/intent?scenario=hand-fix-at-night&policy=overwrite|adopt|flag`
(`overwrite` if no policy is named; `GET /api/scenarios` lists both traces;
unknown ids are 404, a policy on the first build is 422). In the UI:
`#scenario=hand-fix-at-night&policy=flag`, with `&step=N` or `&phase=`.

`operating → flap → typed → read → decide → change → push → after`. Leaf 2's
uplink to spine 1 flaps, an engineer shuts the port from the switch, the
manager is asked to read the switch, a policy is applied, the time server is
changed in the intent and pushed. `backend/app/drift.py` is pure and built on
`derive_config`; its `DriftState` models are separate from `IntentState`, so
the default trace's zero rules stay strict.

| Policy | Basis | What the push does |
|---|---|---|
| `overwrite` | Dell: SFM configuration overrides switch-side changes to managed commands, `shutdown` among them, without warning (user guides 1.0.0, 1.4.1) | removes the typed line; the port flaps again |
| `adopt` | design choice | the line is in the intent with an owner and a reason; the port stays shut |
| `flag` | design choice | five switches move, leaf 2 is held; two revisions are live |

The read step follows the 2.2.1 guide's "View switch configuration drift",
where a person selects two local backups and views the difference. That page
describes no automatic check or remediation. So `linesDriftKnown` (the last
reading) lags `linesDrifted` (the switches) until someone asks. Not sourced:
that the override happens at the next push, that a push re-sends the whole
configuration, whether releases after 1.4.1 behave the same way, the flap,
the port, the times and every line. The CLI-command pages and the drift page
were read through a summarising fetch. The 1.0.0 page is
<https://www.dell.com/support/manuals/en-ai/smartfabric-manager-for-sonic/sfm-100-user-guide-pub/sonic-cli-commands-managed-by-sfm?guid=guid-e7792c9b-33a0-4609-82e6-cecd473cbbed&lang=en-us>.

This is not the `DellAutomationStudio` spec: one typed line on one switch, not
reconciliation of a running estate.

`tests/test_drift.py`: lines on a switch equal pushed plus typed at every
step; known drift lags until the read; `overwrite` removes exactly the typed
line; `adopt` makes a later derivation reproduce it; `flag` moves the other
five and lists the held one; the default answer is unchanged.

## Invariants (`backend/tests/`)

Engine (`test_engine.py`), on top of the shared trace invariants, determinism
and AST-checked purity:

- **No switch is configured by hand.** `switchesConfiguredByHand == 0` and
  `linesTyped == 0` on every switch at every step; a typed line added in the
  test is counted, and the state model refuses a non-zero value.
- **The ledger closes.** From the deploy on, lines pushed equal lines derived
  on every switch; before it, lines pushed are 0.
- **The derivation is real.** `derive_config` is a function of the intent
  and the wiring plan: six different configurations, unique loopbacks and
  leaf AS numbers, every port stanza naming the neighbour the blueprint
  gives that port; 9 inputs become 90 lines.
- **No miscabled link ever carries traffic**, and the claim is tested:
  the cabling really is wrong at the start (a swap, so no port is empty),
  and without the gate two miscabled links would be in service.
- **The push refuses** when the cabling is unread, when it is read and
  wrong, and when it has been fixed but not read again.
- **Nothing is pushed before validation passes**; the gate is exactly
  "every link read, every link matching, reading current".
- **Only a person moves a cable**: the recable step lights two leaves and no
  manager region, and it is the only step on which the cabling changes. The
  manager's reading changes only on the two validation steps.
- **Revalidation reads all eight links**, not the two that moved.
- **The finished fabric survives the loss of either spine**
  (`leavesOneFailureFromIsolation` is 2 until the recable and 0 after).
- **The manager is never in the data path**: the step where traffic starts
  lights spines, leaves and racks only. The manager and a switch are lit
  together only with the management network between them.
- **The unpublished integration block is never lit.**
- **The first cabling validation is the unique longest stage** (`cycleCost`
  14: eight links compared plus six neighbour tables filling from cold; the
  warm re-run costs 8 and the push 6).

Map (`test_anatomy.py`):

- every manager region lies strictly left of the management network and
  every switch and rack strictly right;
- nothing that is not a switch or a rack is drawn inside the fabric's box;
- the management network spans both switch tiers and stops above the racks;
- the manager's column reads top to bottom in the order a fabric is made,
  validation sits above deployment and is the largest stage;
- tiers are ordered spines, leaves, racks, uniform within each, every rack
  under its own leaf;
- the wiring plan (`anatomy.links`) has exactly one link per leaf-spine
  pair, leaf to spine only, and uses no port twice.

Tour (`test_tour.py`): signature step **`checked-before-pushed`**, whose
`trace_cursor` is the `validate` step (matched by label); it is also the
longest beat. The beat after it lights no software; the traffic beat lights
no manager region; no beat lights anything the trace step it pins does not.

## Sourced, illustrative, unpublished

**Sourced** (URLs in the anatomy `sources`):

- Dell's SmartFabric Manager for SONiC spec sheet (2025): virtual-appliance
  fabric manager; discovers PowerSwitch S and Z series and the N3248TE on
  SONiC 4.3 or later; inventory; static onboarding of end devices from
  blueprints; "Fabric discovery and connectivity validation within a given
  fabric based on Blueprints", "Zero Touch Provisioning", "Network cabling
  validation"; up to 192 switches; multiple fabrics across sites over
  out-of-band connectivity; 3-tier Clos, BGP EVPN with VXLAN, Layer 3 BGP,
  Layer 2 with MC-LAG at the leaf; HA by the host's VM HA; image upgrade
  and downgrade with automatic rollback, maintenance mode, faulty-switch
  replacement, fabric backup and restore; AI-fabric blueprints; automatic
  RoCEv2, PFC watchdog and DLB for GPU fabrics; rail-optimized topologies;
  REST API for all functions; RBAC.
- Dell Info Hub, "SmartFabric Manager (SFM) for SONiC AI blueprints guide":
  the definition of a blueprint, the three blueprint types, user-defined
  copies with the original kept, workbook export and import for GPU
  blueprints, Create Infrastructure, Validate before Edit & Deploy, the
  list of GPU blueprints (standalone to 64 GPUs, pure rail 64 to 128, six
  rail-optimized designs from 512 to 8,192 GPUs, no 3-tier GPU blueprint),
  the named switch models.
- Dell blog, May 19, 2025: SmartFabric Manager 1.4 alongside Enterprise
  SONiC 4.5; "plug-and-play automation".
- Dell's SC25 blog and the November 17, 2025 press release (read as carried
  by HPCwire): AI Factory integration, automated PowerScale deployment
  support, rack-scale integration with OpenManage Enterprise, extension to
  Spectrum-X platforms, "globally available 1H26".

**Announced, not confirmed as shipped:** the SC25 additions. Dell gave the
first half of 2026. This twin found no release note confirming the version
that shipped or its number, so the copy says "announced" and gives Dell's
date. The latest version this twin could source by number is 1.4.

**This twin's reading, labelled as such in the copy:**

- that cabling validation reads each port's neighbour over LLDP (Dell names
  the feature, not the mechanism);
- that a mismatch blocks deployment (Dell's guide puts Validate before
  Deploy; whether a cabling mismatch blocks or warns is not in the pages
  opened);
- that a reading goes stale when a cable moves and must be taken again;
- the word "intent" for a blueprint plus its infrastructure values;
- the cost model that makes the first validation the longest stage.

**Illustrative:** the two-spine, four-leaf fabric (smaller than any GPU
blueprint Dell lists), the nine values and their contents, every derived
configuration line (pseudo-configuration, not SONiC syntax and not Dell's
output), the choice of interface-based routing sessions, the crossed pair,
every count and every timing.

The interface-based sessions matter to the lesson. With them, a miscabled
link comes up and the fault is silent, which is the counterfactual the tests
run. If each link carried its own addresses, the two sessions would fail to
form and the two leaves would run on one uplink each: a visible fault, and
the same loss of redundancy. Dell does not publish which SFM derives.

**Unpublished, and so not modelled:** the configuration SFM generates, its
ZTP sequence, appliance sizing, how the OpenManage Enterprise integration
is wired (the `integrations` block is drawn dashed and lit on no step),
per-switch deployment times.

**Sources not opened:**

- Dell's SmartFabric Manager for SONiC solution brief
  (`delltechnologies.com/asset/en-uk/products/networking/briefs-summaries/smartfabric-manager-for-sonic-brief.pdf`):
  downloaded, but its text could not be extracted; nothing is cited from it.
- The Business Wire copy of the November 17, 2025 press release returned
  403; HPCwire's copy was read instead.
- The SFM user guide's cabling-validation pages and release notes have not
  been read, which is why the mechanism of cabling validation and the current
  version number are stated as unknown. (On 2026-12-12 a few user-guide pages
  were found and read for the hand-fix scenario; see above.) The au spec
  sheet PDF returned 403 that day.
- The spec sheet PDF did not render through the fetch tool; its text was
  extracted from the file directly, so small transcription errors are
  possible. One translated edition reportedly gives SONiC 4.4, not 4.3, as
  the minimum; the English edition read here says 4.3.

## Research changed the brief

The brief suggested a "topology blueprint" stated as an intent, with
validation as the longest stage; that survives. Three things moved:

- Dell does not use the word "intent". Its objects are a blueprint and an
  infrastructure created from one. The twin keeps "intent" as its own word
  and says so.
- The brief implied the manager catches the miswire and proceeds. The
  manager can name a miswire and cannot fix one, so the trace has a step no
  software region is lit on, and a stale-reading step after it.
- The OpenManage Enterprise and AI Factory integrations are announcements
  with a date, not documented mechanisms, so they are catalog entries and a
  dashed block, not part of the trace.

No product photos ship; `frontend/public/` is empty.

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).

## The recabling plan (DCI-159)

The recable step carries `recablingPlan` (pure module `backend/app/recable.py`,
drawn as the "Recabling plan" table under the link table). It is computed from
the manager's last reading (`observed*`), never from the cabled truth.

- A cable is named by its spine end, which does not move. If the cable seen at
  leaf port `p` is the one the blueprint puts at `q`, that is an edge `p → q`;
  the edges form disjoint **cycles** (cables swapped among themselves) and
  **chains** (ending at an empty port, or at a cable that reaches no blueprint
  port, which the plan marks "needs a cable").
- Procedure (one of several, stated rather than claimed to be the only safe
  one): unplug the start port's cable and hold it; at each next port unplug its
  cable and plug the held one in; the last cable goes into the start port. A
  cycle of length `L` is `L` moves and `L − 1` swaps, at most two ends in hand.
  Chains run from their open end so every plug lands in an empty port.
- The start of each cycle is chosen by brute force over its `L` starts: fewest
  leaves with no uplink at any moment, then fewest (action, leaf) pairs on one
  spine, then blueprint order.
- The trace's fault is one 2-cycle (`l3-s2 ↔ l4-s1`): 2 moves, 1 swap, and either
  start keeps every leaf on an uplink, so the plan starts at `l3-s2` by order.
  A synthetic 3-cycle `l2-s1 → l2-s2 → l3-s1` starts at `l3-s1`; the other two
  starts leave leaf 2 with no uplink for one handling.
- `tests/test_recable.py` runs all 40,320 permutations of the eight leaf ends
  (about 10 s): moves = misplaced ends, swaps = `n − c`, the replay ends on the
  blueprint, and where some start avoids a dark leaf (checked independently) the
  chosen one does.

## What the manager last saw, on the map (DCI-351)

The map draws both views of the cabling, where before it drew one. Everything
is read from fields the default trace already carried; the trace and every
existing route are unchanged.

- **A ghost for a stale reading.** Where a link's `observed*` end differs from
  its `cabled*` end, the cable is drawn in a neutral grey at the port it is on
  (unverified) and the reading is a faded, dashed red line to the port it was
  read on. On the default trace that is the `recable` step only, for two links:
  leaf 3 Eth1/2 (read at spine 1 Eth1/4, now at spine 2 Eth1/3) and leaf 4
  Eth1/1 (read at spine 2 Eth1/3, now at spine 1 Eth1/4). Before this the step
  drew two dashed red cables at ports that were correct.
- **A tag in the validation block** while `validationStatus` is `stale`, with
  the leveled sentence under the map.
- **A blueprint tick on every spine port**, labelled with the leaf it expects
  (`L3` is leaf 3). All eight ports are assigned, so a crossed cable still
  lands on a tick; it is the label that shows it is another leaf's.
- **A band around a leaf whose usable uplinks reach one spine**: leaf 3 and
  leaf 4 on steps 0 to 5, nobody after. It is computed from `cabledSpine` and
  equals `leavesOneFailureFromIsolation` on all eleven steps. On steps 0 to 4
  it is dashed, because the manager has read nothing and cannot know. In the
  hand-fix scenario the shut port is left out, so leaf 2 is ringed while its
  port to spine 1 is shut, which equals that scenario's counter too.

Where things live: `frontend/src/linkGlyphs.ts` (pure: tones, ghosts, ticks,
one-spine leaves), `FabricView`'s optional `reading` prop, and
`GET /api/mapnotes?level=` (`backend/app/mapnotes.py`, pure), which serves only
the marks' words at the five reading levels. Tests:
`frontend/src/linkGlyphs.test.ts` and `components/FabricViewReading.test.tsx`
count the marks on every step; `components/FabricView.test.tsx` checks that
without the prop the SVG is byte-identical to the one drawn before the change
(20 saved digests); `backend/tests/test_frontend_fixture.py` keeps the saved
trace equal to the engine; `backend/tests/test_mapnotes.py` checks the words.
Run the frontend tests with `npm test` in `frontend/`.

Drawn differently from the catalog item: the isolation mark is a 0.9-unit
translucent band, not a 0.3-unit ring, because the leaves stand 1 unit apart
and a lit switch already has a 0.5-unit outline that hid the thin ring; the
ghost is at 45% opacity, not 35%; and the ticks carry a leaf label.
