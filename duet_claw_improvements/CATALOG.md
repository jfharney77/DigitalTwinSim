# Duet Claw improvement catalog

A running list of recommended improvements to DigitalTwinSim, kept up to date
by a scheduled Claude run every four hours. Each run first re-checks every open
item (anything Proposed, Approved, In progress or Suspended) against the code and moves
unfinished work to the top, then adds five new items. Of each five, at least one
is a visual improvement, at least one is a Dell product the repo does not yet
model, and at least one is a deep-reasoning task that will consume a lot of
tokens.

Every item has its own spec in this directory, named `DCI-NNN-short-slug.md`.

## Legend

- **Category:** Visual, New product, Intelligence, Other.
- **Priority:** P1 (do next), P2 (soon), P3 (when convenient); Implemented
  items carry none (—).
- **Status:** Proposed, Approved, In progress, Implemented, Suspended,
  Declined. Approved means John has approved the item for building; it
  moves to In progress when work starts.
- **Effort:** S under 2 hours, M 2 to 6 hours, L 1 to 2 days, XL 3 or more days.
  Items marked **Deep reasoning** need long, token-heavy design and verification
  passes (hundreds of thousands of tokens), not just typing time.

## Catalog

| ID | Title | Category | Priority | Status | Effort | Added | Spec |
|---|---|---|---|---|---|---|---|
| DCI-106 | Draw the sick link and the queues on PhysicsFabric's FabricView: the gray link marked where it runs, a queue bead on every uplink, and the flows the hash piled on the worst one | Visual | P1 | In progress | M | 2026-12-08 | [spec](DCI-106-fabricview-sick-link-and-queue-beads.md) |
| DCI-109 | Drain or keep the gray link in PhysicsFabric: what the three surviving spines pay, and the load-aware drain line | Intelligence | P1 | In progress | M | 2026-12-08 | [spec](DCI-109-fabric-drain-or-keep-the-gray-link.md) |
| DCI-110 | One thermal-restriction matrix in twinkit: R6725's transcribed tables become a shared type, so new server twins fill in a table with a source on every cell | Other | P1 | In progress | M | 2026-12-08 | [spec](DCI-110-twinkit-thermal-restriction-matrix.md) |
| DCI-107 | PowerEdge XR7620 in PhysicsXR: 55 °C until you add a full-length GPU, and then the card, not the processor, sets the ceiling | New product | P1 | In progress | L | 2026-12-08 | [spec](DCI-107-poweredge-xr7620-gpu-sets-the-ceiling.md) |
| DCI-108 | Ride-through in PhysicsCDU when the chillers stop: two minutes of coolant, facility water as the real buffer, 23 s without the CDU pumps on the UPS, and a flat cap that beats holding 85 °C | Intelligence | P1 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-08 | [spec](DCI-108-cdu-ride-through-when-the-chillers-stop.md) |
| DCI-056 | Draw the copies and the air gap on PhysicsResilience's ResilienceView: which copies are still clean, and when the gate opens | Visual | P1 | In progress | M | 2026-12-05 | [spec](DCI-056-resilience-copy-shelf-and-gap-gate.md) |
| DCI-061 | Light PhysicsDisplay's MonitorView zones from a picture: which zones the content lights, the floor glow, and the halo around a bright object | Visual | P1 | In progress | M | 2026-12-06 | [spec](DCI-061-display-zones-lit-by-a-scene.md) |
| DCI-066 | Draw the release wave, drift and the exposure window on PhysicsFleet's FleetView: one tile per node | Visual | P1 | In progress | M | 2026-12-06 | [spec](DCI-066-fleetview-node-tiles-wave-drift-exposure.md) |
| DCI-071 | Draw what the dust costs on PhysicsXR's ThermalChassisView: a filter that fills with grain, and the fan watts a clean filter would save | Visual | P1 | In progress | M | 2026-12-06 | [spec](DCI-071-xr-filter-dust-watts.md) |
| DCI-076 | Draw who pays for the fans and how hard the PSU pool works on PhysicsMX7000's ChassisView: a ribbon per sled sized by its fan bill, need ticks, and a load bar and efficiency on each PSU | Visual | P1 | In progress | M | 2026-12-06 | [spec](DCI-076-mx7000-chassis-fan-bill-and-psu-pool.md) |
| DCI-081 | Draw the pipeline's constraint on PhysicsData's DataView: pipes as wide as each stage's rate, the pile in front of the limiter, and the hours of staleness it holds | Visual | P1 | In progress | M | 2026-12-06 | [spec](DCI-081-dataview-pipes-backlog-and-the-limiter.md) |
| DCI-086 | Draw the knee on PhysicsStorage's ProductView: latency against demand, the curve that slides left when a controller fails, and the dot that rides it | Visual | P1 | In progress | M | 2026-12-06 | [spec](DCI-086-storage-productview-knee-curve.md) |
| DCI-091 | Draw the carbon ledger on PhysicsLifecycle's LifecycleView: one block per device and part, use carbon beside them, and the bar that always closes | Visual | P1 | In progress | M | 2026-12-06 | [spec](DCI-091-lifecycle-ledger-drawn-to-close.md) |
| DCI-096 | Draw each seat's air and headroom on PhysicsCompute's SystemView: the preheat staircase, the rise, and the clock the hottest-looking card is not paying | Visual | P1 | In progress | M | 2026-12-07 | [spec](DCI-096-compute-systemview-seat-headroom.md) |
| DCI-101 | Draw where the watts come from and go on PhysicsClient's DeviceView: the supply bar that always closes, a watt label on each engine, and the PL2 boost window draining on the CPU | Visual | P1 | In progress | M | 2026-12-07 | [spec](DCI-101-client-deviceview-watts-and-boost-window.md) |
| DCI-111 | Draw the cables that are not there on NvidiaVeraRubinNVL72's TrayView: the cabled tray's ten cables and ten hoses as a faint ghost, and the two mates a bay swap disturbs ringed until the tray is tested again | Visual | P1 | In progress | M | 2026-12-08 | [spec](DCI-111-vera-rubin-trayview-cabled-ghost-and-disturbed-mates.md) |
| DCI-116 | Draw the promise on DellPERC13's ControllerView: the pack's joules against the arming line and the save's cost, and where every acknowledged write is | Visual | P1 | In progress | M | 2026-12-08 | [spec](DCI-116-perc13-controllerview-pack-gauge-and-write-ledger.md) |
| DCI-121 | Draw the chunk on DellObjectScale's ObjectPathView: three mirror copies on arrival, sixteen fragment pips dealt round the nodes, the doubled-up nodes ringed, and the half that moves when the cluster doubles | Visual | P1 | In progress | M | 2026-12-08 | [spec](DCI-121-objectscale-pathview-chunk-pips-and-the-moving-half.md) |
| DCI-126 | Draw the blast radius on NvidiaQuantumXPhotonics' LightpathView: 144 port ticks on the faceplate, the 8 a laser module darkens, the 6 an engine takes, and the pluggable's 2 beside them | Visual | P1 | In progress | M | 2026-12-08 | [spec](DCI-126-quantum-x-photonics-lightpathview-port-ticks-and-blast-radius.md) |
| DCI-131 | Draw the wall on NvidiaMIG's GpuView: one cell per SM slice filled to what it delivers, the saturated instance's 300 queued units stopped at its lane edge, and the 210 idle units next door hatched | Visual | P1 | In progress | M | 2026-12-08 | [spec](DCI-131-mig-gpuview-slice-cells-and-the-queue-that-cannot-spill.md) |
| DCI-136 | Draw the click's lap on NvidiaGeForceNOW's LoopView: a time ring whose arcs are each stage's microseconds, the queue's wait hatched on the downlink against the 16 ms slack, and the late frames counted at the display | Visual | P1 | In progress | M | 2026-12-08 | [spec](DCI-136-geforce-now-loopview-time-ring.md) |
| DCI-141 | Draw the row in force on NvidiaJetsonOrinNanoSuper's KitView: each mode row's three caps as bars, the CPU bar that gets shorter when the budget grows, and the module's watts stacked in a bucket the budget line closes | Visual | P1 | In progress | M | 2026-12-09 | [spec](DCI-141-jetson-kitview-budget-bucket-and-clock-rows.md) |
| DCI-146 | Draw the gate on DellPowerEdgeXE9712's RackView: an 18-rung branch ladder on the manifold, four GPU pips in every drawn tray lit only behind a verified branch, and a domain seal that reads 72 or 0, never 68 | Visual | P1 | In progress | M | 2026-12-09 | [spec](DCI-146-xe9712-rackview-branch-ladder-and-gpu-pips.md) |
| DCI-151 | Draw the work the factory did on DellPowerRack's RackView: 70 in-rack threads that appear at the factory, a tested-at-factory seal on each rack, and a per-rack ledger chip that reads "made here / made on site" | Visual | P1 | In progress | M | 2026-12-09 | [spec](DCI-151-powerrack-rackview-factory-threads-and-seals.md) |
| DCI-156 | Draw the road out and the air on DellPowerEdgeXE9780's NodeView: each GPU's lane to its own port lit hop by hop with a "0 slots crossed" tag, air streaks at the fan speed, and a supply-bank bar that reads 13,000 of 19,200 W | Visual | P1 | In progress | M | 2026-12-09 | [spec](DCI-156-xe9780-nodeview-road-out-air-and-bank.md) |
| DCI-160 | Draw where the data lives and which door the hosts use on DellPowerStoreElite's ChassisView: bay fills that empty the prior array into the Elite (66 % moved at step 6), the host path that switches only at cutover, and the IOPS sag above its 85 % floor | Visual | P1 | In progress | M | 2026-12-09 | [spec](DCI-160-powerstore-elite-chassisview-where-the-data-lives.md) |
| DCI-033 | The FEC cliff: a physical link-health model that predicts the gray link before it bites | Intelligence | P1 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-04 | [spec](DCI-033-fec-cliff-link-health.md) |
| DCI-161 | Draw the upgrade on DellPowerSwitchS5448F's FabricView: two member pips on every drawn bond that go hollow on the reloading leaf, a 90 s delay-restore clock on leaf B, a version badge on each leaf, and a capacity bar that halves to 4,800 Gb/s and comes back | Visual | P1 | Approved | M | 2026-12-09 | [spec](DCI-161-s5448f-fabricview-bond-pips-and-restore-clock.md) |
| DCI-166 | Draw what each collective uses on DellPowerEdgeXE9785L's NodeView: one pair lights 1 of 28 links, one ring 8, and seven directed rings all 28 in both directions | Visual | P1 | Approved | M | 2026-12-09 | [spec](DCI-166-xe9785l-nodeview-collective-link-use.md) |
| DCI-171 | Draw who holds the wheel on NvidiaDRIVEHyperion's VehicleView: an authority ribbon under the two lanes (A, A, a hatched 120 ms hold, then B), the hold as 3.0 m of road beside a car, and the standby's 660 s of unused compute as a ghost track | Visual | P1 | Approved | M | 2026-12-10 | [spec](DCI-171-hyperion-vehicleview-authority-ribbon-and-hold-strip.md) |
| DCI-176 | Draw what leaves with each part on DellProPrecision5's BoardView: a hatched set for the selected part (any soldered part takes the mainboard and 4 others, the memory module leaves alone), solder and screw marks on every part, and installed, usable and paged memory bars | Visual | P1 | Approved | M | 2026-12-10 | [spec](DCI-176-proprecision5-boardview-what-leaves-with-it.md) |
| DCI-181 | Draw the pressure on DellAlienwareArea51's TowerView: one arrow per fan bank as wide as its air (132 / 84 / 72 CFM at peak), the rear split 230 / 58, a pressure column on the square law up to 16 Pa, outward leak ticks on every seam, and the two other fan layouts drawn on the map | Visual | P1 | Approved | M | 2026-12-10 | [spec](DCI-181-area51-towerview-bank-arrows-pressure-and-seams.md) |
| DCI-186 | Draw what crosses the link on DellSafeID's VaultView: each step's messages as arrows on the one wire and a running tally (196 bytes of commands in, 36 bytes of handles and results out, 0 credential bytes) beside the 93,248 bytes of fingerprint data that never leave the chip | Visual | P1 | Approved | M | 2026-12-10 | [spec](DCI-186-safeid-vaultview-link-traffic.md) |
| DCI-191 | Draw the move on DellPowerEdgeR9825's NodeView: 104 workload pips that leave the old row server by server, a 512-cell core grid on the two processors that fills to 416, and the empty old row drawn as the way back that still burns 3,250 W for 168 hours | Visual | P1 | Approved | M | 2026-12-10 | [spec](DCI-191-r9825-nodeview-workload-pips-and-the-way-back.md) |
| DCI-196 | Draw the one thing a neighbour can move on DellPowerEdgeC6600's ChassisView: a tick per sled on the shared fan bar with the hottest ringed (sled 3, whose request alone costs 21 W of fan), the fault step where sleds 1, 2 and 4 lose 12 points of air while `neighboursDisturbed` stays 0, and a supply bar at 1,034 of one 2,400 W supply | Visual | P1 | Approved | M | 2026-12-10 | [spec](DCI-196-c6600-chassisview-fan-requests-and-supply-bar.md) |
| DCI-201 | Draw the refusals on NvidiaBlueField3's DpuView: six arrows from root on the host that stop at the card (five management attempts refused at step 9, 5,000 forbidden packets dropped at step 10), a 16-cell Arm core gauge that fills to 5, and a slow-path tick showing 51 of 1,007,001 packets ever touched the Arm cores | Visual | P1 | Approved | M | 2026-12-11 | [spec](DCI-201-bluefield3-dpuview-attempt-arrows-and-arm-gauge.md) |
| DCI-206 | Draw where the watts go on DellProRugged14's PowerMapView: a load-split bar above the bus (17 W outdoors as 5 computing, 7.5 display, 4.5 radio against 8.5 W in the cab), a bus line as thick as its watts, an "alone for" clock on the feeding pack (3.1 h at 17 W with the other bay open, 6.3 h at 8.5 W), and a ledger strip that crosses the 107 Wh installed line 70 minutes into the last stretch | Visual | P1 | Approved | M | 2026-12-11 | [spec](DCI-206-prorugged14-powermap-load-split-and-alone-clock.md) |
| DCI-211 | Draw the click on one clock in NvidiaReflex's ClickCounters: two lanes from 0 to 41 ms (Reflex on ends at 23.5 ms, off at 40), the 16 ms of back pressure and queue drawn as an empty gap, the three 0.5 ms overlaps hatched, and the 25 and 41 ms stage sums as ghost bars past each lane's end | Visual | P1 | Approved | M | 2026-12-11 | [spec](DCI-211-reflex-click-clock-strip.md) |
| DCI-216 | Draw where each access goes on DellPowerEdgeR960's NodeView: a local/remote ring on every socket (25 / 75 interleaved, 90 / 10 NUMA-aware), six socket-pair links filled to what they carry (40 of 40 GB/s, then 9.4, then 14.1 with socket 4 offline), and a per-socket bandwidth gauge with both ceilings marked and the binding one ringed | Visual | P1 | Approved | M | 2026-12-11 | [spec](DCI-216-r960-nodeview-where-each-access-goes.md) |
| DCI-221 | Draw where the heat goes on DellPowerEdgeXE8812's RackView: each drawn board's cold-plate branch tinted by the coolant rise (0.1 °C at standby to 10.3 °C at full load) and stroked as thick as its 80 to 8,330 W, a ring around each board's four GPUs once the 36 NVL4 domains fuse ("× 9" for the four drawn boards), a scale-out tick per board when the SuperNICs join, and an air chute that stays empty at 0 W | Visual | P1 | Approved | M | 2026-12-11 | [spec](DCI-221-xe8812-rackview-board-warmth-and-nvl4-islands.md) |
| DCI-226 | Draw the 80 seconds on DellPowerScaleCybersecurity's ClusterView: a file-loss strip on user-4's path filling at 8 files a second (80, 320, 480, 640), a lag bracket from the first encrypted file to the lockout with signal and snapshot ticks at +40 s and +60 s, and at restore 160 files back from the protective snapshot beside 480 hatched files back from the 6-hour-old scheduled one | Visual | P1 | Approved | M | 2026-12-11 | [spec](DCI-226-powerscale-cyber-clusterview-the-80-seconds.md) |
| DCI-234 | A commit check that every import resolves to a file git tracks: `15ddf9c5` imports about 130 modules that were never committed and registers 16 twins with no directory | Other | P1 | Approved | M | 2026-12-12 | [spec](DCI-234-commit-check-every-import-is-tracked.md) |
| DCI-060 | Ask the twin: check that every number an answer quotes is in the step it cites | Other | P2 | In progress | M | 2026-12-05 | [spec](DCI-060-ask-the-twin-number-grounding.md) |
| DCI-064 | Fan noise from the fan laws in PhysicsClient: 50·log10 of speed, added to the room as energy | Intelligence | P2 | In progress | M | 2026-12-06 | [spec](DCI-064-client-fan-noise-from-fan-laws.md) |
| DCI-065 | PSU hot spare in the R760 thermal twin: one supply carries the light load, the other sleeps | Intelligence | P2 | In progress | M | 2026-12-06 | [spec](DCI-065-r760-psu-hot-spare.md) |
| DCI-069 | A phase-balance planner for PhysicsRackPower: the fewest moves under the 80 % line, and what each extra move does to the neutral | Intelligence | P2 | In progress | M | 2026-12-06 | [spec](DCI-069-rack-power-phase-balance-planner.md) |
| DCI-070 | p99 from the queue in PhysicsStorage: the slowest 1 % grows faster than the mean near the knee | Intelligence | P2 | In progress | M | 2026-12-06 | [spec](DCI-070-storage-p99-from-the-queue.md) |
| DCI-074 | A spares kit for PhysicsXR's edge site: how many fans, PSUs and drives to leave in the cabinet, and how dust and heat change the answer | Intelligence | P2 | In progress | M | 2026-12-06 | [spec](DCI-074-xr-edge-site-spares-kit.md) |
| DCI-075 | Download the run: a CSV of any Physics twin's trace, with each column's unit in the header | Other | P2 | In progress | M | 2026-12-06 | [spec](DCI-075-physics-trace-csv-export.md) |
| DCI-080 | Share the exact run: a link that carries a Physics twin's own settings, events and moment in the URL hash | Other | P2 | In progress | M | 2026-12-06 | [spec](DCI-080-share-the-exact-run-link.md) |
| DCI-084 | PhysicsAIFactory's power cap through the clock: a warm spell costs 1.8 % of tokens, not 6.3 % | Intelligence | P2 | In progress | M | 2026-12-06 | [spec](DCI-084-aifactory-power-cap-through-clocks.md) |
| DCI-085 | PhysicsData's days-to-full that knows when it is wrong: a short-window check, a range, and an expansion that does not read as "never full" for a week | Intelligence | P2 | In progress | M | 2026-12-06 | [spec](DCI-085-data-forecast-range-and-expansion-reset.md) |
| DCI-090 | Restore order in PhysicsResilience: most valuable per hour of pipe first, and the same 62-hour restore costs a quarter as much downtime | Intelligence | P2 | In progress | M | 2026-12-06 | [spec](DCI-090-resilience-restore-order.md) |
| DCI-095 | Draw the battery truth gap on PhysicsRackPower's UpsPanel: the faded pack inside its nameplate outline, and the front panel's countdown that runs 1.31 minutes per minute | Visual | P2 | In progress | M | 2026-12-06 | [spec](DCI-095-rack-power-ups-panel-truth-gap-drawing.md) |
| DCI-100 | When the map's words make a claim about the trace, test it: "coolest", "hottest", "throttles first" and "sets the fans" checked against the engine's own runs | Other | P2 | In progress | M | 2026-12-07 | [spec](DCI-100-anatomy-claims-become-trace-tests.md) |
| DCI-104 | Two checkpoint intervals for one workload in NvidiaRunAI: about every half hour while it borrows GPUs, about once a day while it runs inside its quota | Intelligence | P2 | In progress | M | 2026-12-07 | [spec](DCI-104-runai-checkpoint-interval-by-quota-status.md) |
| DCI-105 | What the hand feels in PhysicsClient: contact temperature from the shell's material, so a 46 °C aluminium palm rest and a 46 °C plastic one stop being the same number | Intelligence | P2 | In progress | M | 2026-12-07 | [spec](DCI-105-client-skin-contact-temperature-by-material.md) |
| DCI-115 | One region pulse for every twin, and it stops for readers who ask for less motion: 118 copied keyframes move to twin-ui, and a check proves no map moves under reduced motion | Other | P2 | In progress | M | 2026-12-08 | [spec](DCI-115-one-region-pulse-that-honours-reduced-motion.md) |
| DCI-120 | What the T560 sounds like at your desk: Dell's sound power through distance and the room, where walking from 1 m to 3 m buys 2 dB and an absorbent room buys 3.5 | Intelligence | P2 | In progress | M | 2026-12-08 | [spec](DCI-120-t560-sound-at-the-desk-room-and-distance.md) |
| DCI-124 | The rebalance in DellObjectScale has a duration and an order: 320 TB to move, and moving one chunk's fragments together halves the time each chunk spends at the lower tolerance | Intelligence | P2 | In progress | M | 2026-12-08 | [spec](DCI-124-objectscale-rebalance-order-and-exposure.md) |
| DCI-125 | One coolant property table in twinkit: the six liquid-cooled twins carry four different PG25 figures, none from a cited table, and Dow's rows say their heat capacity per litre is right while their density and specific heat are each off | Other | P2 | In progress | M | 2026-12-08 | [spec](DCI-125-twinkit-coolant-property-table.md) |
| DCI-129 | The drain line in DellVxRail: how full a vSAN ESA cluster may be before a host can leave, 75 % for the twin's four nodes, and 69.4 % for six nodes once a host is gone past 24 hours | Intelligence | P2 | In progress | M | 2026-12-08 | [spec](DCI-129-vxrail-drain-line-adaptive-raid5.md) |
| DCI-130 | Test NVIDIA's "10x resiliency" in NvidiaQuantumXPhotonics: port-hours lost a year from the part counts, and the engine failure rate the claim needs (parity at about 5 FIT per engine if an engine fault takes the switch out) | Intelligence | P2 | In progress | M | 2026-12-08 | [spec](DCI-130-quantum-x-photonics-test-the-10x-resiliency-claim.md) |
| DCI-134 | Repartition or wait in NvidiaMIG: the layout change that would end instance 2's queue, what draining the instances it touches costs, and why the twin's own 30-minute backlog is too short to pay for it | Intelligence | P2 | In progress | M | 2026-12-08 | [spec](DCI-134-mig-repartition-or-wait.md) |
| DCI-135 | A write burst against the destage in DellPowerStore: the NVRAM cache absorbs a burst for C / (λ − μ) seconds, and the same 6 GB/s burst fills it in about 5 s on pre-compressed data and never on 5:1 data | Intelligence | P2 | In progress | M | 2026-12-08 | [spec](DCI-135-powerstore-write-burst-against-the-destage.md) |
| DCI-139 | Dynamic thresholds in PhysicsFabric: each lossless port may fill α times the free buffer, so the SN6000 preset's first pause moves from 9 senders to 24 at α = 1, and static slices win only when nearly every port is hot | Intelligence | P2 | In progress | M | 2026-12-08 | [spec](DCI-139-fabric-dynamic-threshold-buffer-sharing.md) |
| DCI-140 | Size GeForce NOW's jitter buffer from the path: the twin's 16 ms slack holds 2 ms of mean jitter to one late frame in 25 s and fails eight times a second on 6 ms, and 360 fps does not shrink the buffer in milliseconds | Intelligence | P2 | In progress | M | 2026-12-08 | [spec](DCI-140-geforce-now-jitter-buffer-from-the-path.md) |
| DCI-144 | Holdover in DellPowerEdgeXR8720t: when the sled loses its time source, its sectors may stay on air about 12 hours on an oven oscillator, about 20 minutes on a plain one, and weeks if SyncE survives | Intelligence | P2 | In progress | M | 2026-12-09 | [spec](DCI-144-xr8720t-holdover-when-timing-is-lost.md) |
| DCI-145 | Tensor or layer split on DellProMaxGB10's pair: splitting by tensor nearly doubles one stream (25.8 against 13.5 tokens/s) only if each of 188 crossings costs under about 200 µs, and two streams through the layer split match it | Intelligence | P2 | In progress | M | 2026-12-09 | [spec](DCI-145-gb10-pair-tensor-or-layer-split.md) |
| DCI-149 | Size NvidiaIGX's heartbeat window from both sides: each millisecond is 2 mm more safety distance, a shorter window means false stops, and independent late beats call for a shorter period while pauses set the window in time | Intelligence | P2 | In progress | M | 2026-12-09 | [spec](DCI-149-igx-heartbeat-window-sizing.md) |
| DCI-150 | A maintenance-window planner for DellOpenManageEnterprise: groups roll on their own clocks instead of in lock-step waves (515 minutes become 407 on 48 servers), load decides how many may be down, and the windows a baseline needs | Intelligence | P2 | In progress | M | 2026-12-09 | [spec](DCI-150-ome-maintenance-window-planner.md) |
| DCI-154 | Fill DellProMaxGB300's HBM by bytes read per token, not by kind: the KV cache outranks every routed expert, so at 128k tokens of context keeping it in HBM gives 52 tokens/s and leaving it in LPDDR5X gives 14 | Intelligence | P2 | In progress | M | 2026-12-09 | [spec](DCI-154-gb300-hbm-by-read-density.md) |
| DCI-155 | How long an altered BIOS goes unseen in DellSafeBIOS: 12 hours on average with the 24-hour check, about 9 with a check after every daily boot, and 22 when 3 in 10 checks find the laptop offline | Intelligence | P2 | In progress | M | 2026-12-09 | [spec](DCI-155-safebios-blind-window.md) |
| DCI-159 | A recabling plan from DellSmartFabricManager's mismatch table: misplaced ends form cycles, every end moves once, and the start of each cycle decides whether a rack is cut off while you work (2 of 3 starts do, in a 3-cycle) | Intelligence | P2 | In progress | M | 2026-12-09 | [spec](DCI-159-smartfabric-recabling-plan.md) |
| DCI-059 | Which tour questions mislead a class: first answers in the progress file, with difficulty, discrimination and the winning wrong answer | Other | P2 | In progress | L | 2026-12-05 | [spec](DCI-059-tour-question-item-analysis.md) |
| DCI-079 | Free-cooling hours in PhysicsCDU: a dry cooler, a chiller trim and a year of weather bins turn the facility-water setpoint into chiller-off hours and MWh | Intelligence | P2 | In progress | L | 2026-12-06 | [spec](DCI-079-cdu-free-cooling-hours-from-weather.md) |
| DCI-089 | ADAPT distributed RAID in PhysicsME5: no hot spare, spare space on every drive, a rebuild every drive works on, and why 16+2 rebuilds slower than 8+2 | Intelligence | P2 | In progress | L | 2026-12-06 | [spec](DCI-089-me5-adapt-distributed-raid.md) |
| DCI-094 | The SSD read cache in PhysicsME5: hit ratio from how skewed the reads are (Che's approximation), what one or two SSDs buy in latency, and the hours it takes to warm up after a failover | Intelligence | P2 | In progress | L | 2026-12-06 | [spec](DCI-094-me5-ssd-read-cache-hit-ratio.md) |
| DCI-099 | PhysicsData's anomaly detector on real noise: false alarms from the Gaussian tail instead of a 48·k-hour timetable, and a CUSUM that finds a slow drift a third sooner | Intelligence | P2 | In progress | L | 2026-12-07 | [spec](DCI-099-data-detector-from-real-noise-cusum.md) |
| DCI-114 | PowerFlex 5.0's erasure coding in the DellPowerFlex twin: 80 % usable instead of 50 %, eight reads for every chunk rebuilt, and why the slower rebuild is still the safer one | Intelligence | P2 | In progress | L | 2026-12-08 | [spec](DCI-114-powerflex-5-erasure-coding-rebuild-trade.md) |
| DCI-119 | In-flight batching in NvidiaTriton: for a model that generates tokens, a batch held until its longest reply wastes 43 % of its slots, and a short answer waits eight times longer | Intelligence | P2 | In progress | L | 2026-12-08 | [spec](DCI-119-triton-inflight-batching-for-generation.md) |
| DCI-057 | PowerEdge HS5610 twin: a cloud-scale 1U server you service from the cold aisle, and the one step that still sends you round the back | New product | P2 | Approved | L | 2026-12-05 | [spec](DCI-057-poweredge-hs5610-cold-aisle-service-twin.md) |
| DCI-062 | Dell UltraSharp 40 Curved Thunderbolt Hub Monitor (U4025QW) as PhysicsDisplay's third panel: a 140 W hub at 28 V, and a 5K2K stream one DisplayPort link cannot carry raw | New product | P2 | In progress | L | 2026-12-06 | [spec](DCI-062-ultrasharp-40-u4025qw-panel-class.md) |
| DCI-067 | PowerEdge R670 twin: twenty-two NVMe drives in 1U, and which processor's PCIe lanes each one rides | New product | P2 | Approved | L | 2026-12-06 | [spec](DCI-067-poweredge-r670-lane-budget-twin.md) |
| DCI-072 | Dell Pro Rugged 12 Tablet (RA02260) twin: sealed against water jets, so the shell is the heatsink, and sun, screen and processor share one heat budget | New product | P2 | Approved | L | 2026-12-06 | [spec](DCI-072-pro-rugged-12-tablet-sealed-shell-twin.md) |
| DCI-077 | Dell Pro Max Micro (FCM2250) twin: a 70 W workstation card and a desktop processor in 2.9 litres on one 280 W (or 180 W) adapter, and which chip gives way | New product | P2 | Approved | L | 2026-12-06 | [spec](DCI-077-pro-max-micro-fcm2250-two-chips-one-brick.md) |
| DCI-082 | PowerEdge R470 twin: the same Xeon 6 socket in 1U, where the drive cage and the fan decide which processor you may fit | New product | P2 | Approved | L | 2026-12-06 | [spec](DCI-082-poweredge-r470-1u-heatsink-and-drive-cage.md) |
| DCI-087 | PowerStore 3200Q in PhysicsStorage: QLC at 30.72 TB a drive, half the drives, twice the rebuild window, and data reduction keeping wear in budget | New product | P2 | In progress | L | 2026-12-06 | [spec](DCI-087-powerstore-3200q-qlc-in-physicsstorage.md) |
| DCI-092 | Dell Pro 7 Webcam 4K (WB726) twin: photons per pixel, and why 4K at 60 fps needs a brighter room than 1080p at 30 | New product | P2 | Approved | L | 2026-12-06 | [spec](DCI-092-pro-7-webcam-wb726-photon-budget.md) |
| DCI-097 | PowerEdge R760xd2 twin: 28 hard drives in 2U, the middle row breathing the front row's air, and why the processors stop at 185 W | New product | P2 | Approved | L | 2026-12-07 | [spec](DCI-097-poweredge-r760xd2-drives-before-processors.md) |
| DCI-102 | PowerEdge R360 twin: the server for a room that is not a data hall, where a warm closet takes out the 95 W processor, the boot card and the GPU, and the outlet decides the power supply | New product | P2 | Approved | L | 2026-12-07 | [spec](DCI-102-poweredge-r360-closet-server.md) |
| DCI-112 | PowerEdge R7615 twin: the 6400 MT/s DIMM that runs at 4800, and the GPU that takes away the 3.5-inch drives | New product | P2 | Approved | L | 2026-12-08 | [spec](DCI-112-poweredge-r7615-dimm-speed-and-gpu-rules.md) |
| DCI-117 | PowerEdge R760xs twin: the cheaper 2U where the drive cage, the boot card and a 75 W GPU set the room's temperature limit, not the processor | New product | P2 | Approved | L | 2026-12-08 | [spec](DCI-117-poweredge-r760xs-drive-cage-sets-the-room.md) |
| DCI-122 | PowerEdge R7625 twin: the two-socket server sold with one socket filled, where Riser Config 9's three slots, half the memory channels and no GPU are what the empty socket costs | New product | P2 | Approved | L | 2026-12-08 | [spec](DCI-122-poweredge-r7625-the-empty-second-socket.md) |
| DCI-127 | PowerEdge R660xs twin: the 1U economy server whose A3 and A4 ratings are worth nothing at 3,048 m, because Dell's three altitude slopes meet at 27.8 °C | New product | P2 | Approved | L | 2026-12-08 | [spec](DCI-127-poweredge-r660xs-altitude-erases-the-class.md) |
| DCI-132 | Dell UltraSharp 27 4K Thunderbolt Hub Monitor (U2725QE) in PhysicsDisplay: the room's light sets the backlight, so the same panel draws about 17 W at night and 39 W by a window | New product | P2 | In progress | L | 2026-12-08 | [spec](DCI-132-ultrasharp-u2725qe-the-room-sets-the-backlight.md) |
| DCI-137 | PowerEdge R770AP twin: twelve memory channels a socket at one DIMM each, so the "Advanced Performance" box buys bandwidth per socket (614.4 GB/s at 6400 MT/s) while bandwidth per core stays at the R770's 4.8 GB/s | New product | P2 | Approved | L | 2026-12-08 | [spec](DCI-137-poweredge-r770ap-channels-not-capacity.md) |
| DCI-142 | PowerSwitch S5212F-ON twin: a half-width 25GbE switch with as much uplink as downlink (300 against 300 Gb/s), two in one rack unit as a VLT pair, and the third of the uplink the pair spends to stay up | New product | P2 | Approved | L | 2026-12-09 | [spec](DCI-142-powerswitch-s5212f-half-width-vlt-pair.md) |
| DCI-147 | Connectrix DS-7710B twin: an 8-to-24-port 64G Fibre Channel switch in 1U where ports are a licence, Dell's page lists one power-and-fan unit, and redundancy comes from a second switch on a second fabric | New product | P2 | Approved | L | 2026-12-09 | [spec](DCI-147-connectrix-ds-7710b-entry-switch-two-fabrics.md) |
| DCI-152 | PowerEdge XR5610 twin: the 1U short-depth edge server you order facing one way for good, where the same GPU is good to 50 °C cabled from the front and 40 °C cabled from the back | New product | P2 | Approved | L | 2026-12-09 | [spec](DCI-152-poweredge-xr5610-which-way-it-faces.md) |
| DCI-157 | Dell Pro Max 14 (MC14250) in PhysicsClient: a 14-inch, 1.79 kg workstation whose parts can ask for about 205 W at a burst, fed by a 100 W or 130 W USB-C adapter and a 72 Wh battery | New product | P2 | In progress | L | 2026-12-09 | [spec](DCI-157-pro-max-14-in-physicsclient.md) |
| DCI-008 | Durability model: MTTDL and the odds of data loss | Intelligence | P2 | In progress | XL, **Deep reasoning** (~500k to 1M tokens) | 2026-12-04 | [spec](DCI-008-durability-mttdl-model.md) |
| DCI-058 | Which DIMM to replace: DRAM fault modes read from correctable-error addresses, and the odds of an uncorrectable error | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-05 | [spec](DCI-058-dram-fault-modes-and-ue-risk.md) |
| DCI-063 | Where "battery health" comes from: calendar and cycle aging of a laptop pack under Dell's charge modes, so PhysicsClient's health slider becomes an output | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-06 | [spec](DCI-063-laptop-battery-aging-charge-modes.md) |
| DCI-068 | Flow through the rack manifold in PhysicsCDU: pump curves meet a network of cold plates, and the far bank gets less | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-06 | [spec](DCI-068-cdu-manifold-flow-network.md) |
| DCI-073 | Soft errors in PhysicsAIFactory: site altitude and ECC coverage turn cosmic-ray neutrons into crashes and silent corruption, and the verification cadence that bounds the damage | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-06 | [spec](DCI-073-aifactory-soft-errors-altitude-verified-checkpoints.md) |
| DCI-078 | Where recirculation comes from: a contained-aisle pressure and flow balance derives R760Thermal's recirculation, and server fans that speed up breathe more of their own exhaust | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-06 | [spec](DCI-078-aisle-airflow-balance-derived-recirculation.md) |
| DCI-083 | Staged rollouts in PhysicsFleet: how wide each wave should be, so a bad release is caught on a dozen stores instead of five hundred | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-06 | [spec](DCI-083-fleet-staged-rollout-blast-radius.md) |
| DCI-088 | Harmonics in PhysicsRackPower: why a balanced rack's neutral is not zero, how far it climbs (√3 × a phase), and what the twin's own 0.98 power factor implies | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-06 | [spec](DCI-088-rack-power-harmonics-and-the-neutral.md) |
| DCI-093 | Where UPS runtime really comes from in PhysicsRackPower: bound charge (KiBaM), the voltage sag that pulls more current, the load a small pack cannot carry, and whether it outlasts the generator's cranking | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-06 | [spec](DCI-093-rack-power-ups-discharge-physics.md) |
| DCI-098 | Why the fans hunt: the suite's fan "proportional" controller is a pure integrator whose ringing no gain can speed up, and a gain-scheduled PI that settles in one swing | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-07 | [spec](DCI-098-fan-loop-stability-pi-gain-scheduling.md) |
| DCI-103 | Node topology in NvidiaRunAI: every 8-GPU gang in today's trace straddles two servers, what that costs, and a best-fit placement with priced consolidation that gives each gang a whole node | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-07 | [spec](DCI-103-runai-node-topology-gang-fragmentation.md) |
| DCI-113 | A breaker that remembers in PhysicsRackPower: a two-body thermal model inside IEC 60898-1's bands, so 110 % holds for an hour, 133 % takes about forty minutes from warm, and a pulsing GPU load is judged by its RMS | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-08 | [spec](DCI-113-rack-power-breaker-thermal-memory-iec-bands.md) |
| DCI-118 | Voltage droop in the GPU twin: the edge where the lanes wake, a three-stage power-delivery ladder, and why a 184 ns ramp beats a 43 % guardband | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-08 | [spec](DCI-118-gpu-voltage-droop-pdn-ladder.md) |
| DCI-123 | A slow leak found before it reaches the floor in PhysicsCDU: the expansion tank's pressure as a coolant inventory, corrected for warm coolant and a warm room, so a 0.2 mL/min weep is caught in about an hour instead of two days | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-08 | [spec](DCI-123-cdu-slow-leak-from-the-expansion-tank.md) |
| DCI-128 | A power budget for NvidiaRunAI's pool: one clock per gang, equal throughput per marginal watt, and slowing every gang a little keeps 89.1 % at 70 % power where evicting the borrower keeps 72.6 % | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-08 | [spec](DCI-128-runai-pool-power-budget-equal-marginal-clocks.md) |
| DCI-133 | What a clock costs in years: a silicon wear-out ledger for the GPU twin, where electromigration, gate-oxide breakdown and NBTI are summed over the thermal run, a 10 % boost costs 97 % of the chip's life, and clocking memory-bound kernels down buys the same throughput with 34 % more life | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-08 | [spec](DCI-133-gpu-silicon-wearout-budget.md) |
| DCI-138 | The slowest fragment sets a wide read in DellObjectScale: order statistics across a chunk's 12 data fragments, the parity hedge that turns "all 12 of 12" into "any 12 of 13" (p99 63.5 to 14.3 service times with 2 % slow nodes at 50 % load), its load cost, and the width below which hedging is a loss | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-08 | [spec](DCI-138-objectscale-wide-read-tail-and-parity-hedge.md) |
| DCI-143 | How fast a static HUD really ages on DellAlienwareOLED39: a stretched-exponential emitter, aging that grows with brightness to the 1.7 power (an 11.3 times HUD-to-scene gap, not 4.2), a compensation that spends drive headroom, and the day burn-in becomes visible | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-09 | [spec](DCI-143-oled39-aging-with-compensation-headroom.md) |
| DCI-148 | Slow drain from credits in DellConnectrixDCX7: every flow sharing a credit queue with a slow device runs at its drain over its demand (the victim gets 3 Gb/s, not 9), no switch can protect a victim on the array's own port, and quarantine helps only past the first hop | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-09 | [spec](DCI-148-connectrix-slow-drain-from-credits.md) |
| DCI-153 | Which snapshot to restore in DellCyberDetect, as a probability: a million files at 99.99 % give 100 false flags on every clean copy, a slow first night (20 files) leaves snapshot 4 dirty with probability 0.47, and the restore point comes from lost work against the cost of restoring the attack | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-09 | [spec](DCI-153-cyberdetect-restore-point-posterior.md) |
| DCI-158 | How hot the 64 optics run in DellPowerSwitchZ9964F and what the fans pay: at 27 °C inlet about 105 W of fans with ports facing the cold aisle against 328 W facing the hot one, inlet ceilings of 45 against 35 °C, and why the liquid FL saves 780 W only at its worst case | Intelligence | P2 | In progress | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-09 | [spec](DCI-158-z9964f-optics-heat-and-fan-watts.md) |
| DCI-162 | Dell Pro 24 All-in-One (QC24250) in PhysicsClient: a 65 W desktop processor that turbos to 121 W, a 250-nit 23.8-inch panel and an internal supply in one 57.9 mm-deep shell, where about 150 W of burst sits close to a 160 W supply | New product | P2 | Approved | L | 2026-12-09 | [spec](DCI-162-dell-pro-24-all-in-one-in-physicsclient.md) |
| DCI-163 | PoE heat in the cable, not just the budget, in DellPowerSwitchE3200: 48 ports at 90 W lose about 18 W each in the cable, warm a 48-cable bundle by about 11 K, and only the power shelf lets every port run Class 8 at once | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-09 | [spec](DCI-163-e3200-poe-cable-bundle-heat-and-port-planner.md) |
| DCI-164 | How much context fits beside Llama 4 Scout on DellProMaxPlus's 64 GB card: about 15,000 tokens if every layer keeps its full cache, about 36,000 with the chunked layers capped at 8,192, and decode slowing from 22 to about 17 tokens/s at 32k | Intelligence | P2 | Approved | M | 2026-12-09 | [spec](DCI-164-promaxplus-context-that-fits-beside-scout.md) |
| DCI-165 | How many colleagues one DellDesksideAgenticAI box serves: one task at a time, the wait passes the task itself at about 35 tasks an hour; decoding four tasks together keeps the mean wait near zero even at 60 an hour | Intelligence | P2 | Approved | M | 2026-12-09 | [spec](DCI-165-deskside-agentic-queue-and-batched-decode.md) |
| DCI-167 | PowerEdge R760xa twin: four double-width GPUs at the front of a 2U box, so the processors breathe the GPUs' exhaust, and each pair of GPUs belongs to one processor | New product | P2 | Approved | L | 2026-12-09 | [spec](DCI-167-poweredge-r760xa-twin.md) |
| DCI-168 | The RTX 5090's six pins over time: an electro-thermal and aging model of the 12V-2x6 connector, where heat-driven wear evens the pins out, the whole plug can still run away, and only a near-open contact gives 22 A | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-09 | [spec](DCI-168-rtx5090-connector-electrothermal-and-aging.md) |
| DCI-169 | An alert storm through DellSecureConnectGateway: when 400 servers raise the same alert, the last case waits on the collections, not the uplink (80 to 320 minutes by gateway concurrency) | Intelligence | P2 | Approved | M | 2026-12-09 | [spec](DCI-169-scg-alert-storm-time-to-last-case.md) |
| DCI-170 | The price of a fixed ratio in DellPrivateCloud: five years of growth bought as hyperconverged nodes or as separate pools, 8,877 idle cores by year five once the drive bays are full | Intelligence | P2 | Approved | M | 2026-12-09 | [spec](DCI-170-private-cloud-stranded-capacity-planner.md) |
| DCI-172 | Dell Pro Max Slim (FCS1250) twin: the Tower T2's processors in a 95 mm-wide box, where the half-height slot picks the card (70 W), the cooler picks the sustained watts (65 or 125 W), and the 360 W supply's 18 A rails may not feed a 250 W turbo | New product | P2 | Approved | L | 2026-12-10 | [spec](DCI-172-dell-pro-max-slim-three-ceilings.md) |
| DCI-173 | One Core Ultra 9 285K in three boxes: Intel's moving-average turbo budget, the heatsink's heat capacity and the supply rail as one model in twinkit, where the tower holds 250 W, the 1U and slim boxes fall to 125 W after 36.5 s, and the 65 W cooler sinks to 65 W after 122 s | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-10 | [spec](DCI-173-turbo-budget-heatsink-and-rail-in-three-boxes.md) |
| DCI-174 | Variant sets and payloads in NvidiaOmniverse's resolver: a "collaborative" variant cannot beat a speed the asset also authors outside it, the selection is itself an opinion, and an unloaded payload changes the prims but not the speed limit | Intelligence | P2 | Approved | L | 2026-12-10 | [spec](DCI-174-omniverse-variant-sets-and-payloads.md) |
| DCI-175 | How long a grant should live in DellFortZero: a stolen grant lasts T/2 without push revocation and about the detection delay with it, every renewal is a policy decision, and the engine's capacity sets the shortest TTL (2,000 sessions at 50 decisions/s saturate at 40 s) | Intelligence | P2 | Approved | M | 2026-12-10 | [spec](DCI-175-fortzero-grant-ttl-planner.md) |
| DCI-177 | PowerEdge R7725xd twin: 24 Gen5 NVMe drives and no RAID controller in 2U, where the drives can read about 3.4 times faster than 800 GbE can carry, and 176 Gen5 lanes meet Dell's "up to 128" with no stated answer | New product | P2 | Approved | L | 2026-12-10 | [spec](DCI-177-poweredge-r7725xd-drives-outrun-the-wire.md) |
| DCI-178 | Forty drives in front of two 500 W processors: a front-bay NVMe thermal model in twinkit for DellPowerEdgeR7725, where unthrottled-drive fan watts grow as the 3.75th power of inverse headroom, the binding part switches at 16 to 18 W a drive, and fans held at the processors' need settle every drive at that crossover | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-10 | [spec](DCI-178-front-bay-nvme-thermal-and-fan-bill.md) |
| DCI-179 | What one update costs in DellPowerProtectOne: both halves in one longer window, invisible to a policy only if it fits in RPO minus run time (75 min > 70 for hourly), and a planner that places it between runs | Intelligence | P2 | Approved | M | 2026-12-10 | [spec](DCI-179-powerprotect-one-update-window-planner.md) |
| DCI-180 | Reflex when frame times wobble, in NvidiaReflex: the sleep needs a margin, GPU idle is a normal loss function of it, the best margin is a quantile, and a 2.3 ms margin keeps most of the 10 ms the queue cost | Intelligence | P2 | Approved | M | 2026-12-10 | [spec](DCI-180-reflex-sleep-margin-under-jitter.md) |
| DCI-182 | Dell XPS 13 (2026, DX13260) as DellXPS14's second machine: 52 Wh and 1 kg from $749.99, whose 17 h streaming claim works out to 3.06 W against the XPS 14's 2.59 W, with the processor's share of the gap left unexplained until Intel's figures are read | New product | P2 | Approved | L | 2026-12-10 | [spec](DCI-182-xps-13-2026-second-machine-in-dellxps14.md) |
| DCI-183 | "Days to full" with an honest error bar in DellCloudIQ: capacity as drifted Brownian motion, the slope you don't know as the biggest error (32 % at 90 days of history), an order-by rule that runs out 2.7 % of the time where the plain days-to-full line runs out 48 %, and a CUSUM for a new workload | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-10 | [spec](DCI-183-cloudiq-time-to-full-with-honest-uncertainty.md) |
| DCI-184 | What a link drop costs in DellThinClient: the broker's hold, auto-reconnect and logoff timers as bands, the trace's 40 s drop in the first, and timers that move the average by under a second but decide the 1-in-140 drop that needs a new sign-in | Intelligence | P2 | Approved | M | 2026-12-10 | [spec](DCI-184-thinclient-what-a-link-drop-costs.md) |
| DCI-185 | When to compact the Iceberg table in DellDataLakehouse: small files every query pays to open, a square-root rule (about 1.6 h in the worked case, a nightly job 7.5 times the cost), and pruning that cannot help because new files land in the partition most queries read | Intelligence | P2 | Approved | M | 2026-12-10 | [spec](DCI-185-lakehouse-when-to-compact-the-iceberg-table.md) |
| DCI-187 | Dell UltraSharp 32 4K Thunderbolt Hub Monitor (U3225QE) as DellUltraSharp52's second monitor: the same 140 W hub on a 30.5 W screen, 3.68 W per megapixel against the U52's 4.04, and a 335 W maximum that is 11 times typical because 155 W of it is passed on through Thunderbolt | New product | P2 | Approved | L | 2026-12-10 | [spec](DCI-187-ultrasharp-32-u3225qe-second-monitor.md) |
| DCI-188 | Replace DellPowerEdgeXR9700's flat 8 K sun with an energy balance on the shell: paint, orientation, wind and a sky colder than the air on a design day, calibrated to today's 0.05 K/W, where calm air costs 8.3 K, the sun 1.5 to 5.4 K, and a dark box in still air misses 46 °C by 6 K | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-10 | [spec](DCI-188-xr9700-sun-wind-shell-energy-balance.md) |
| DCI-189 | How often SyncIQ can run in DellPowerScaleAzure: worst-case loss is interval plus job time (about 24.7 h nightly, 68 min hourly, 21 min every 15 min), a fixed per-job cost sets the floor near 5 minutes with the 8 Gb/s link 5 % busy, and a 1 TB burst overruns one 15-minute job | Intelligence | P2 | Approved | M | 2026-12-10 | [spec](DCI-189-powerscale-azure-synciq-schedule-and-rpo.md) |
| DCI-190 | The part of a frame that doesn't shrink with resolution, in NvidiaDLSS: with 40 % of a 1080p frame's cost fixed, Performance mode speeds the standard scene up 2.6 times instead of the linear model's 3.7, and Ultra Performance 3.7 instead of 7.6 | Intelligence | P2 | Approved | M | 2026-12-10 | [spec](DCI-190-dlss-frame-cost-that-does-not-shrink.md) |
| DCI-192 | PowerEdge XE8640 twin: four 700 W H100 GPUs cooled by liquid that never leaves the box, so every watt still exits as air (`airWatts == itWatts`, facility water 0), on 3+1 power supplies of 2,800 W with 8,400 W usable, and four open conflicts between Dell's page and its guide | New product | P2 | Approved | L | 2026-12-10 | [spec](DCI-192-poweredge-xe8640-liquid-inside-air-out.md) |
| DCI-193 | How much dirty cache DellPowerMax's standby battery can still save: a constant-power discharge model where the pack runs out of voltage before charge (23 % stranded new, 49 % after five years at 35 °C), the safe write-pending limit falling from about 1,080 GB to 410 GB, a naive Wh-per-W estimate 2.1 times too high, and a mirrored pair about 90 times weaker than independence suggests when the batteries age together | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-10 | [spec](DCI-193-powermax-sps-vault-energy-budget.md) |
| DCI-194 | When a bad update hits the fleet, in DellPro14Premium: the reachability truth table as a fleet share (46 % rescuable remotely, 73 % if users plug in before calling), 37 technician-minutes per rescue from the trace, and how many of 2,000 laptops go in a box | Intelligence | P2 | Approved | M | 2026-12-10 | [spec](DCI-194-pro14premium-fleet-rescue-planner.md) |
| DCI-195 | How long to keep the old row powered in DellPowerEdgeR9825: 3,250 W an hour against a fading chance of rollback, T* = θ ln(Lπ/θc), about 278 h in the worked case against the trace's 168 h, and retiring on day one about ten times costlier | Intelligence | P2 | Approved | M | 2026-12-10 | [spec](DCI-195-r9825-how-long-to-keep-the-way-back.md) |
| DCI-197 | PowerEdge T360 twin: a one-socket tower that is Category 1 in every build Dell tested except the one with a 60 W NVIDIA A2, which takes the Feature Rich chassis from 4.7 to 7.5 B operating (631 times the sound power, Category 5), where capping the card buys back 1.6 B (Category 4), and where the 700 W Titanium supply has no 120 V rating | New product | P2 | Approved | L | 2026-12-10 | [spec](DCI-197-poweredge-t360-one-card-sets-the-room.md) |
| DCI-198 | Cap or count in NvidiaGraceCPU's 20 kW rack: a voltage-frequency power model and a roofline, where the right cap is the highest frequency at which the chosen count fits (a staircase), 48 capped nodes do 45 % more memory-bound work at lower cost per unit but only 7 % more compute-bound work at 28 % more, and whether compute and memory overlap flips the memory-bound verdict | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-10 | [spec](DCI-198-grace-cap-or-count-in-a-fixed-rack.md) |
| DCI-199 | Pin once or pin per message in NvidiaConnectX8: an 8 ms pin beside a 10 ms 1 GB write leaves 444 of 800 Gb/s, an LRU registration cache whose hit rate Che's approximation gives (61 % for 64 of 192 buffers, checked by simulation), and pipelining that hides the pin while it is shorter than the transfer | Intelligence | P2 | Approved | M | 2026-12-10 | [spec](DCI-199-connectx8-registration-cache-and-the-pin-per-message.md) |
| DCI-200 | Rank DellCircularDesign's levers by virgin kilograms per device-year: repair (4 to 7 years) cuts it 43 %, a three-year second life for 3,100 refurbished laptops 32 %, the recycled share 34 to 46 % 18 %, and the typed 46 % derived from the 3,350 reclaimed kilograms (it needs 54 % of them back as usable feedstock) | Intelligence | P2 | Approved | M | 2026-12-10 | [spec](DCI-200-circular-design-levers-in-virgin-kg-per-device-year.md) |
| DCI-202 | Dell Pro Dock WD25 as DellThunderboltDock's USB-C sibling: DisplayPort Alt Mode on two lanes leaves about 12.8 Gb/s for every screen together, which reproduces Dell's table exactly (one 4K, two QHD, three FHD, four HD at 60 Hz without compression) and refuses each next step up, and a 130 W adapter gives a Dell laptop 100 W and any other 96 W | New product | P2 | Approved | L | 2026-12-11 | [spec](DCI-202-dell-pro-dock-wd25-two-lanes-set-the-pixels.md) |
| DCI-203 | Deadline or buffer in NvidiaJetsonAGXThor: with 3.1 ms of slack a 4 % spread in inference time misses about one 50 ms tick in 33 and the default 120W mode nine in ten if inference is GPU-bound, while the model's own 40-action chunks make the deadline a 38-tick buffer that never runs dry in any power mode when the robot re-plans every second tick, cutting average power from 101.5 to 72.8 W for 25 ms more observation age | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-11 | [spec](DCI-203-jetson-thor-deadline-or-chunk-buffer.md) |
| DCI-204 | Which limit binds in DellPowerEdgeM9825, and by how much: slots set today's 36,864 cores with 17.5 % coolant and 22.2 % power to spare, the reported 600 W processor rating cuts the coolant margin to 7.7 %, coolant binds first at 646 W a socket or below 102.2 L/min, a second lost shelf strands 3,072 cores, and the 28.8 kW of air is not counted as a limit | Intelligence | P2 | Approved | M | 2026-12-11 | [spec](DCI-204-m9825-which-limit-binds-and-by-how-much.md) |
| DCI-205 | The starved switch the rack meter cannot see, in DellPowerSwitchSN6600: a branch at four times its normal resistance gets half its neighbours' flow and runs a 16.4 °C rise instead of 8.7 °C while the rack's flow meter still reads 45.6 L/min and its mixed return 8.7 °C, and a 15 °C limit is crossed at about 3.3 times the normal resistance | Intelligence | P2 | Approved | M | 2026-12-11 | [spec](DCI-205-sn6600-the-starved-switch-the-rack-meter-cannot-see.md) |
| DCI-207 | Dell 14S and Dell 16S twin: one 70 Wh pack and six battery-life claims from 14 to 39 hours, which are six average powers from 1.8 to 5.0 W, and the 16S's streaming figure beating its productivity figure while the 14S's does the opposite | New product | P2 | Approved | L | 2026-12-11 | [spec](DCI-207-dell-14s-16s-battery-claims-are-wattages.md) |
| DCI-208 | Mixture-of-experts in the GPU twin: random routing drops only 0.58 % of tokens at capacity factor 1.0, router skew drops 21 % and needs a capacity factor of 3.74 to get under 1 %, while dropless experts placed by longest-first put the busiest GPU only 3.7 % over the mean (2.4 times over it if hot experts sit together), and one expert per GPU needs five copies of the hottest | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-11 | [spec](DCI-208-gpu-moe-capacity-factor-skew-and-expert-placement.md) |
| DCI-209 | Dell's 70 % is a full-load number in DellPowerEdgeXE9685L: from the twin's own watts the liquid share falls to 61.7 % with the GPUs idle, so a 96-GPU rack still puts 21.6 kW into air when nothing runs and 46.6 kW at full load, and the air side swings 2.2 times while the liquid side swings 3.1 times | Intelligence | P2 | Approved | M | 2026-12-11 | [spec](DCI-209-xe9685l-liquid-share-is-a-full-load-number.md) |
| DCI-210 | Two nodes and a witness across DellNativeEdge's 400 sites: a second node cuts site downtime from about 2,500 to 6.9 site-hours a year, three quarters of what is left is a node failure while the witness link is down, a 99.99 % link does more than a twice-as-fast repair, and the fleet still needs about 70 repair visits a year | Intelligence | P2 | Approved | M | 2026-12-11 | [spec](DCI-210-nativeedge-two-nodes-and-a-witness-at-400-sites.md) |
| DCI-212 | Dell Pro Max 18 Plus (MB18250) in PhysicsClient: Dell's default 165 W adapter under a 175 W RTX PRO 5000 and a 55 W Core Ultra 9 285HX, where the unchanged engine drains the pack at 69.5 W while plugged in and empties it in 73 minutes, and the 280 W adapter, a $10 option, covers even the 266 W peak | New product | P2 | Approved | L | 2026-12-11 | [spec](DCI-212-dell-pro-max-18-plus-the-adapter-sets-the-gpu.md) |
| DCI-213 | Where a fanless thin client's heat goes, in DellThinClient: a 2 mm plastic shell spreads heat only about 6 mm (8 % of the face works), so the box must be metal or vented; an aluminium top makes 88 % work and holds 7.7 W at a 48 °C touch limit in a 25 °C room but 3.6 W behind a warm monitor, long before the N150's 105 °C junction; and standing the vented box up cuts its air's rise 1.75 times | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-11 | [spec](DCI-213-thinclient-fanless-heat-spreading-and-chimney.md) |
| DCI-214 | How stale OpenManage Enterprise's compliance view is, in DellOpenManageEnterprise: with one out-of-band change per server every 90 days, a daily inventory leaves about 2.8 of 500 servers shown compliant while drifted (the console is fully right only 6 % of the time), a weekly one 19, and the best interval follows a square-root rule | Intelligence | P2 | Approved | M | 2026-12-11 | [spec](DCI-214-ome-inventory-interval-and-stale-compliance.md) |
| DCI-215 | Where the weeks go in DellPowerRack: the 72-hour factory test is the bottleneck (1.8 test bays per integration bay), one bay taking two racks a week queues each about 9 days, longer than the test, a 10 % retest rate adds half again to that wait, and a second bay brings it to about 8 hours | Intelligence | P2 | Approved | M | 2026-12-11 | [spec](DCI-215-powerrack-factory-test-bay-queue.md) |
| DCI-217 | Dell Pro Rugged 13 (RA13250, and its PR713260 "Extreme" refresh) as DellProRugged14's fully rugged sibling: the same 53.5 Wh pack, a second bay that ships with either a pack or a blank airbay cover, and a 1,400-nit panel, so the one-pack build loses power 4.6 hours into the Rugged 14's shift while the two-pack build with spares still never turns off | New product | P2 | Approved | L | 2026-12-11 | [spec](DCI-217-dell-pro-rugged-13-one-pack-or-two.md) |
| DCI-218 | The rugged battery in the cold, for DellProRugged14 and the Rugged 13: cell resistance that rises about 19-fold by −29 °C, a constant-power load that collapses when the pack cannot supply it, I²R self-heating and a 15-minute thermal time constant, so a cold-soaked full pack cannot deliver the 26 W boot below about −21 °C in the base case (−28 °C in the most generous row) and the hot-swap only keeps the machine on if the spare is warm | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-11 | [spec](DCI-218-rugged-battery-in-the-cold.md) |
| DCI-219 | Sub-NUMA clustering in DellPowerEdgeR9810: split the one socket into 2 or 4 memory domains and the same workload crosses a domain on 35 % or 52.5 % of accesses, yet its mean latency falls (2.1 % and 3.0 % in the base case) because SNC off already spreads every access over all channels, and SNC only loses once load balancing moves more than half (SNC2) or three quarters (SNC4) of the threads | Intelligence | P2 | Approved | M | 2026-12-11 | [spec](DCI-219-r9810-sub-numa-clustering.md) |
| DCI-220 | One memory-placement model in twinkit: the R960's local share, latency and two-ceiling bandwidth, the R9810's crossing count and the R7725's tiered mean latency are one weighted-access formula written three ways, so a shared `twinkit/numa.py` pins all three twins' numbers and shows that the R7725 treats every DIMM access as local on a two-socket server | Other | P2 | Approved | M | 2026-12-11 | [spec](DCI-220-twinkit-shared-memory-placement-model.md) |
| DCI-222 | Dell Pro 14 Plus (PB14250) as DellPro14Premium's sibling: dell.com lists 15 builds on Core Ultra 200U (DDR5) and 200V (LPDDR5X), only 10 labelled vPro, so the twin's broken update is repaired remotely on 10 and ends with `devicesShipped = 1` on 5, and the RJ45 port exists only on the 200U laptop build | New product | P2 | Approved | L | 2026-12-11 | [spec](DCI-222-dell-pro-14-plus-which-builds-can-be-reached.md) |
| DCI-223 | Intermittent encryption against DellCyberDetect: one 4 KiB block per 1 MiB file is 1/256 of the work and moves whole-file entropy from 5.00 to 5.04 bits/byte, an 8-block sample needs 1,812 ruined files (of 100,000) to alarm at 99 %, a full scan 278, and scanning only the blocks changed since the last snapshot 11 for every pattern with 32,000 reads | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-11 | [spec](DCI-223-cyberdetect-intermittent-encryption-and-what-to-scan.md) |
| DCI-224 | Motion blur in pixels in NvidiaGSync: at 960 px/s the twin's Pulsar frames blur 0.8 to 2.4 px against 3.2 to 9.6 px held, Pulsar at its 90 fps floor equals a 360 Hz hold (2.67 px), and at 89 fps the frame is held and blurs 10.8 px | Intelligence | P2 | Approved | M | 2026-12-11 | [spec](DCI-224-gsync-pulsar-blur-in-pixels-and-the-90-fps-cliff.md) |
| DCI-225 | Seats per link in DellProPrecision7R1: the twin's own 6 to 60 Mbit/s session rates, under an estimated working mix (mean 24.5), fit 15 seats on 1 GbE sized for peak, 24 at a 0.1 % chance of running short and 36 sized for the average; 150 / 323 / 367 on 10 GbE | Intelligence | P2 | Approved | M | 2026-12-11 | [spec](DCI-225-precision-7r1-seats-per-link.md) |
| DCI-227 | Dell 27 Plus 4K (S2725QS) as a twin of the cable: dell.com lists 4K, 120 Hz and "1.07 Billion Colors" on DisplayPort 1.4 and HDMI 2.1, but 10-bit at 4K 120 Hz needs about 32.3 Gb/s with reduced blanking (estimate) against DisplayPort 1.4's 25.92, so on DisplayPort it is 120 Hz at 8 bpc (99.6 % full) or 10-bit at 60 Hz unless the guide states compression | New product | P2 | Approved | L | 2026-12-11 | [spec](DCI-227-dell-27-plus-4k-s2725qs-colours-or-120-hz.md) |
| DCI-228 | How slow ransomware must go to stay under DellPowerScaleCybersecurity's lockout: a rate threshold budgeted at one false lockout a year sits at the owner's copy bursts (about 1,500 to 2,150 events a window, estimate), leaving a night attacker about 34,000 files unseen; a night baseline plus a daily total cut it to about 1,350 a day, and the trace's 40-second signal would falsely lock the owner out on about 200 of 250 working days | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-11 | [spec](DCI-228-powerscale-cyber-slow-attacks-under-the-threshold.md) |
| DCI-229 | The approval wait in DellSecureConnectGateway as a question of who can answer: with the twin's 18-minute reply and requests at any hour (estimate), office-hours approvers mean about 14 hours of waiting (90th percentile about 46), extended hours about 3 hours and a 24-hour rota 19 minutes; a second approver saves only 16 minutes | Intelligence | P2 | Approved | M | 2026-12-11 | [spec](DCI-229-scg-approval-wait-by-who-can-answer.md) |
| DCI-230 | What the chassis wall costs an all-reduce in DellPowerEdgeXE9680: from the twin's 900 GB/s NVLink and eight 400 GbE NICs, a 1 GB all-reduce takes 3.9 ms inside one server and 8.6 ms across 16 with one NIC per GPU, against about 41 ms through one shared NIC (bandwidth-only estimates) | Intelligence | P2 | Approved | M | 2026-12-11 | [spec](DCI-230-xe9680-what-the-wall-costs-an-allreduce.md) |
| DCI-231 | Draw what can stop the server on DellPowerEdgeT160's TowerView: a ring on every part in `exposed` (two all year, three while the mirror rebuilds) and a downtime band that fills to 24 h unplanned and 0.5 h planned | Visual | P2 | Approved | M | 2026-12-12 | [spec](DCI-231-t160-towerview-single-points-and-downtime-band.md) |
| DCI-232 | PowerSwitch S5232F-ON as the spine for S5248F-ON leaf pairs: 32 ports of 100 GbE hold 16 leaves on two spines or 32 on four at the same 3:1, one lost spine leaves 6:1 or 4:1, and Dell's pages give 4.8 and 2.4 Bpps | New product | P2 | Approved | L | 2026-12-12 | [spec](DCI-232-powerswitch-s5232f-spine-for-leaf-pairs.md) |
| DCI-233 | When DellProPlusEarbuds' audio drops: a 2.4 GHz link budget with Rayleigh fades, where a dropout is a fade longer than the buffer, so a call needs about 18 dB walking and 26 dB turning at the desk (estimates) against 8 and 13 dB for music | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-12 | [spec](DCI-233-earbuds-when-the-audio-drops-fades-and-buffers.md) |
| DCI-235 | Where DellPowerScaleH710's 30- and 180-day rules could come from: two read curves through the trace's 400 and 12 reads a day disagree about thirteen-fold on the waiting a move adds (3 h against 41 h), and the long tail is never 180 days unread | Intelligence | P2 | Approved | M | 2026-12-12 | [spec](DCI-235-h710-policy-days-from-the-read-curve.md) |
| DCI-236 | Draw the temperature staircase beside DellPowerEdgeXR9700's BoxView: ambient, sun, loop, plate and silicon as stacked steps against 95 °C, so the cold morning's 85 K loop step (pump slowed on purpose) and the hot afternoon's 2.3 K of headroom show at a glance | Visual | P2 | Approved | M | 2026-12-12 | [spec](DCI-236-xr9700-boxview-temperature-staircase.md) |
| DCI-237 | Dell UltraSharp 34 Curved Thunderbolt Hub Monitor (U3425WE) as the second monitor on one cable: two 3440 × 1440 panels at 120 Hz and 10-bit need about 38.6 Gb/s of a 40 Gb/s Thunderbolt link (estimate), and Dell's user guide decides whether the chain uses two tunnels or one 25.92 Gb/s MST link | New product | P2 | Approved | L | 2026-12-12 | [spec](DCI-237-ultrasharp-34-u3425we-daisy-chain-budget.md) |
| DCI-238 | Test NVIDIA's reason for liquid in NvidiaQuantumXPhotonics with a micro-ring lock model: about 0.06 nm/K of drift, a bias point about 1.3 K from the flip, heater watts under about 2 % of the 648 W interface budget, so lock speed against package transients binds (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-12 | [spec](DCI-238-quantum-x-photonics-micro-ring-lock-margin.md) |
| DCI-239 | Bits per fronthaul link in DellPowerEdgeXR8720t: one 100 MHz stream is about 1.76 Gb/s at 9-bit compression, so a 4-stream radio uses about 28 % of a 25 GbE port (ports bind, not bandwidth) while a 16-layer radio needs two ports or 7-bit compression (estimates) | Intelligence | P2 | Approved | M | 2026-12-12 | [spec](DCI-239-xr8720t-fronthaul-bits-per-link.md) |
| DCI-240 | Seconds to the limit when DellPowerEdgeXR9700's pump stops: about 8 to 33 s on the hottest afternoon against about 44 s to 5 minutes on a 20 °C day, so in summer only the processor's own throttle is fast enough (estimates) | Intelligence | P2 | Approved | M | 2026-12-12 | [spec](DCI-240-xr9700-seconds-when-the-pump-stops.md) |
| DCI-241 | Draw the grid-loss test on DellPowerEdgeXE7740's ChassisView: each GPU-zone supply as a bar with its 3,200 W rating and 2,900 W notch, outlined by grid, and two "if this grid is lost" bars against the zone load, so 1,440, 540 and −2,360 W (eight cards) and 5,040, 4,140 and 1,240 W (sixteen) read off the drawing | Visual | P2 | Approved | M | 2026-12-12 | [spec](DCI-241-xe7740-chassisview-grid-loss-bars.md) |
| DCI-242 | PowerEdge R6615 twin: twelve slots at one DIMM per channel, so capacity has one knob and every build runs at 4,800 MT/s, 460.8 GB/s from 192 GB to 3 TB (against the R6715's 499.2 and 384.0), with Dell's 1U thermal matrix saying which 400 W processors need liquid | New product | P2 | Approved | L | 2026-12-12 | [spec](DCI-242-poweredge-r6615-one-knob-for-capacity.md) |
| DCI-243 | When DellPowerScaleF910's 90 TB SmartPools move can run: the job takes a share of the write-bound new pool and clients queue on the rest, so a 5 ms p99 target allows a pause by day and MEDIUM by night, done in about 6.9 h of one night, while HIGH breaks it even at night (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-12 | [spec](DCI-243-f910-smartpools-move-schedule-and-client-latency.md) |
| DCI-244 | What DellPowerEdgeXE7740's fans really cost per build: by the cube law sixteen 75 W cards need about 58 W of fan, not 2,160 W, so their grid-loss spare is about 3,340 W, while a cooler room never rescues eight 600 W cards and a cap near 455 W a card does (estimates) | Intelligence | P2 | Approved | M | 2026-12-12 | [spec](DCI-244-xe7740-fan-watts-follow-the-cards.md) |
| DCI-245 | What one index host risks in DellPowerScaleMetadataIQ: 1,610 M documents are about 0.6 to 1.3 TB, 80 to 160 GB a shard on Dell's example 8 shards, and with no room for a replica a lost disk means the 310-minute first build again unless the index was snapshotted (about 21 to 43 min to restore; estimates) | Intelligence | P2 | Approved | M | 2026-12-12 | [spec](DCI-245-metadataiq-what-one-index-host-risks.md) |
| DCI-246 | Draw the heat ledger on DellIR7000's RackView: a cold-plate ribbon and a rear-door ribbon that add to the IT load on every step (55 + 5, 137 + 13, 240 + 24 kW), flow arrows that run three steps before the first watt, and a rise gauge computed from the flow (10.05, 10.05, 10.08 K) | Visual | P2 | Approved | M | 2026-12-12 | [spec](DCI-246-ir7000-rackview-heat-ledger-and-rise.md) |
| DCI-247 | PowerProtect Data Manager Appliance DM5500 twin: software and storage in one 2U box with three capacities that differ (18 drives fitted, 216 TB raw, 96 TB licensable), licences in 12 TB steps, a second metadata cache SSD before the 25th terabyte, and a last step to 256 TB of 16 TB | New product | P2 | Approved | L | 2026-12-12 | [spec](DCI-247-powerprotect-dm5500-three-capacities.md) |
| DCI-248 | When a job steps DellIR7000 from 60 to 264 kW in a second: held flow heads for a 44 K rise, a return-temperature PI alone overshoots to about 18 K (18 s above 15 K), full-load gains ring at light load, and feedforward from rack power holds about 12 K (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-12 | [spec](DCI-248-ir7000-flow-follows-the-load-step.md) |
| DCI-249 | The cable sets DellPro5Micro's USB-C budget: 100 W needs a 5 A cable, an ordinary 3 A cable caps it at 60 W so the loaded step is about 26 W over, and the allowed cable drop and voltage tolerance leave 6 to 11 W of headroom, not 15 (estimates) | Intelligence | P2 | Approved | M | 2026-12-12 | [spec](DCI-249-pro5micro-the-cable-sets-the-usb-c-budget.md) |
| DCI-250 | Where DellQuantumX800's "half the buffer at full load" could come from: credits in flight are rate times the credit loop's round trip (about 21 KB at 2 m, 48 KB at 30 m, 115 KB at 100 m at 800 Gb/s), so held share grows with cable length and long links run out of credit first (estimates) | Intelligence | P2 | Approved | M | 2026-12-12 | [spec](DCI-250-quantum-x800-credits-from-cable-length.md) |
| DCI-251 | Draw the AC ledger on DellPowerEdgeT560's TowerView: each cord as wide as the watts it carries (88 + 88 W at power-on, 142 + 143 W at work, 0 + 165 W after the cord pull), a socket gauge of 0.11 to 2.38 A against the 12 A continuous limit and the 15 A breaker, and each supply's share of its 600 W | Visual | P2 | Approved | M | 2026-12-12 | [spec](DCI-251-t560-towerview-cords-and-socket-gauge.md) |
| DCI-252 | PowerEdge R860 twin: the R960's four sockets and 64 DIMMs in 2U on two supplies, so 1+1 means one supply carries the whole box, and at 100 to 120 V no supply Dell lists can (2,400 W derates to 1,400 W; 1,800 and 2,800 W are not rated there) | New product | P2 | Approved | L | 2026-12-12 | [spec](DCI-252-poweredge-r860-four-sockets-two-supplies.md) |
| DCI-253 | Where DellPowerEdgeR960's watts go under a power cap: with even load an equal split is optimal and a 29 % cut costs about 8 %, but with one hot socket a per-socket split holds full service down to about 700 W, 22 % better than an even cap there (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~300k to 600k tokens) | 2026-12-12 | [spec](DCI-253-r960-power-cap-across-four-sockets.md) |
| DCI-254 | The midplane's mates as a wear budget in NvidiaVeraRubinNVL72: 12 mating actions for 10 joins already counted; failures barely touch a 200-cycle rating, but a weekly troubleshooting reseat spends it in under four years (estimates) | Intelligence | P2 | Approved | M | 2026-12-12 | [spec](DCI-254-verarubin-midplane-mates-as-a-wear-budget.md) |
| DCI-255 | The room sets DellProP27Conferencing's echo tail: T60 about 0.34 s furnished and 0.84 s bare (Sabine), so a 256 ms canceller has won 45 dB in one room and 18 dB in the other, and suppression clips double-talk for the rest (estimates) | Intelligence | P2 | Approved | M | 2026-12-12 | [spec](DCI-255-p27-echo-tail-and-the-room.md) |
| DCI-256 | Draw the trust gate under DellPowerEdgeR770's NodeView: a strip on the trace's own clock (0 to 300 s) with the DC-SCM's 8 to 20 W alone for 90 s, a gate line at 74 s where the firmware is verified, the 15 module chips filling at 86 s and the host's first watt at 92 s, so the 18 s of "verified but still dark" show | Visual | P2 | Approved | M | 2026-12-12 | [spec](DCI-256-r770-nodeview-trust-gate-strip.md) |
| DCI-257 | Dell Pro Tower (QCT1250) twin: a 14.6 L business desktop with a 180 W Bronze or 360 W Platinum supply, three Gen3 slots and four cards up to a GeForce RTX 5060, so the supply picks the card and how much wall power is heat in the supply | New product | P2 | Approved | L | 2026-12-12 | [spec](DCI-257-dell-pro-tower-qct1250-two-supplies.md) |
| DCI-258 | A short on NvidiaKyber800VDC's 800 V bus: the capacitors ring in at 800 A/µs toward about 40 kA, a solid-state breaker (2,500 A trip, 2 µs) opens at about 4.1 kA with about 8 J in the inductance whatever the capacitance, a millisecond breaker lets 1,280 J out, and the 54 V bus's capacitors cannot reach twice its rated current (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~300k to 600k tokens) | 2026-12-12 | [spec](DCI-258-kyber-bus-fault-and-the-breaker-race.md) |
| DCI-259 | An office day on DellAlienwareOLED39: at a 200-nit page the twin's model gives 110.5 W light against 41.1 W dark and about five times the nit-hours (8.7 against about 44 years of working days to the wear budget), and a light page asked for 400 nits is held at 323 (estimates) | Intelligence | P2 | Approved | M | 2026-12-12 | [spec](DCI-259-oled39-office-day-light-or-dark-theme.md) |
| DCI-260 | DellPowerEdgeR770's memory training from the DIMMs fitted: channels in parallel, ranks in turn, so about 45 s for 16 single-rank, 70 s for 16 dual-rank, the trace's 120 s for 32 dual-rank, and about 10 s on a warm reboot with saved training (estimates) | Intelligence | P2 | Approved | M | 2026-12-12 | [spec](DCI-260-r770-memory-training-from-the-dimm-population.md) |
| DCI-261 | Draw who acted under DellNativeEdge's PlatformView: three lanes (person at the site, the device, the Orchestrator) on the trace's own clock, where the person's one 120 s chip is followed by 660 s of nothing, the device proves itself for 180 s and the Orchestrator does the other 420 s, with a second person chip for the replacement three days later | Visual | P2 | Approved | M | 2026-12-13 | [spec](DCI-261-nativeedge-platformview-who-acted-lanes.md) |
| DCI-262 | PowerSwitch S3248T-ON twin: the 1GbE management switch that keeps every iDRAC reachable when the data fabric is down; Dell's figures close exactly (48 × 1 + 4 × 10 + 2 × 100 = 288 Gb/s, 576 Gb/s full duplex), so ports run out before bandwidth, and one 550 W supply carries the 212 W maximum at 39 % | New product | P2 | Approved | L | 2026-12-13 | [spec](DCI-262-powerswitch-s3248t-on-out-of-band-network.md) |
| DCI-263 | How many of NvidiaVeraRubinNVL72's 18 trays to hold back as spares: the NVLink domain ends at the rack, and a repairable k-out-of-18 model says one spare pays once a tray takes about 41 h to return (14 h at three times the failure rate) and a second past about 205 h (68 h) (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~300k to 600k tokens) | 2026-12-13 | [spec](DCI-263-verarubin-spare-trays-in-the-nvlink-domain.md) |
| DCI-264 | NvidiaNIM's 30 GB download when a fleet starts at once: on a 10 Gb/s uplink 16 hosts take 384 s and 64 take 1,536 s, and one pull into a shared cache beats it from 12 hosts on 1 Gb/s links (2 on 25 Gb/s) while the registry sends 30 GB instead of N × 30 GB (estimates) | Intelligence | P2 | Approved | M | 2026-12-13 | [spec](DCI-264-nim-fleet-cold-start-and-the-shared-cache.md) |
| DCI-265 | What a bad WAN does to DellNativeEdge's 240 s provision: about 24 GB in lockstep needs about 1 Gb/s to fit the trace, and with an outage every few hours a resumable pull takes 68 min at 50 Mb/s where restarting takes 81 (170 against 265 at 20 Mb/s) (estimates) | Intelligence | P2 | Approved | M | 2026-12-13 | [spec](DCI-265-nativeedge-provision-over-a-bad-wan.md) |
| DCI-266 | Draw the boxes taking turns under DellProMaxGB10's PairView: a turn strip where unit A's 36.6 ms read, a 0.5 ms cable tick, unit B's 36.6 ms and the return tick tile one 74.3 ms token, so each box idles 50.7 % of every token, beside memory bars showing the 71 and 70 GB halves inside 120 GB each | Visual | P2 | Approved | M | 2026-12-13 | [spec](DCI-266-gb10-pairview-turn-strip.md) |
| DCI-267 | Dell Pro Premium Wireless ANC Headset (WL7024) twin: one 750 mAh battery and four published run times are four average currents (9.4, 12.5, 26.8, 28.8 mA), so a call costs about 17 mA over music and ANC about 3, and a day with four hours of calls uses about 165 mAh, 4.5 days a charge (estimates) | New product | P2 | Approved | L | 2026-12-13 | [spec](DCI-267-pro-premium-wireless-anc-headset-wl7024.md) |
| DCI-268 | Which of DellPowerScaleH710's sixty drives to retire before they fail: a three-state SMART model where a flag raises yearly failure odds from about 0.4 % to 22 %, retiring on growth catches half the failures with one false retirement in twelve years, and the best policy turns on what an unplanned rebuild costs (crossovers 0.21, 0.54 and 1.19 drives), not on data loss, unless a batch goes bad (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~300k to 500k tokens) | 2026-12-13 | [spec](DCI-268-h710-smart-proactive-smartfail-policy.md) |
| DCI-269 | Where DellExascale's metadata server comes back into the path: throughput is min(6 TB/s, files opened per second × file size), so at 500,000 opens a second files under 12 MB never reach 6 TB/s, 110 KB images get 55 GB/s, and 256 MB shards turn a 33-minute epoch into 18 s (estimates) | Intelligence | P2 | Approved | M | 2026-12-13 | [spec](DCI-269-exascale-small-files-and-the-metadata-ceiling.md) |
| DCI-270 | Which mixture-of-experts imbalance DellPowerEdgeXE9785L's mesh punishes: a hot expert costs no more than on a switch of equal bandwidth, but a hot pair rides one 76.8 GB/s link, so sending half of every GPU's tokens to one peer makes the all-to-all 4.2 times slower, and 7 times at the limit (estimates) | Intelligence | P2 | Approved | M | 2026-12-13 | [spec](DCI-270-xe9785l-which-moe-skew-the-mesh-punishes.md) |
| DCI-271 | Draw DellProMaxTowerT2's FitMatrix as bars: each build's peak as a stacked CPU + card + rest bar against its supply's rating line, the overflow marked (580, 57, 40 and 190 W over), and an efficiency curve under TowerView whose dot rides the trace from 78.9 % at idle to 91.2 % at the 940 W peak | Visual | P2 | Approved | M | 2026-12-13 | [spec](DCI-271-tower-t2-fit-matrix-bars.md) |
| DCI-272 | Dell UltraSharp 32 6K Monitor (U3224KB) twin: resolution is an angle, so its 0.1134 mm pixels stop being resolvable past 15.3 inches against 24.6 for a 32-inch 4K panel and 26.6 for the U52, the 6K gain at a desk is 2x-scaled text on a 3072 × 1728 workspace, and the Thunderbolt 4 input needs compression for 6K60 at any colour depth | New product | P2 | Approved | L | 2026-12-13 | [spec](DCI-272-ultrasharp-32-6k-u3224kb-pixels-at-the-chair.md) |
| DCI-273 | When a DellProMaxTowerT2 build that fits on average trips on a spike: over-power protection as a filtered threshold gives a closed-form trip curve, short periodic spikes raise what it sees by only 2 to 5 points, and the 500 W build trips if its card holds 1.64 times its rating for about 10 ms while a 100 µs spike would need 7.7 times (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~300k to 500k tokens) | 2026-12-13 | [spec](DCI-273-tower-t2-spikes-and-the-trip-curve.md) |
| DCI-274 | Is DellPowerEdgeR570's first-fit packing the fewest servers? A lower bound proves it is in all 36 scenarios, but the eight inference-on-800 W ones need a big-item bound: no two 380 W services fit in one 650 W budget, so six is the minimum where total demand says four | Intelligence | P2 | Approved | M | 2026-12-13 | [spec](DCI-274-r570-fewest-servers-lower-bound.md) |
| DCI-275 | One 80 PLUS table in twinkit: eight twins carry their own supply-efficiency curves, PhysicsClient's "Gold" curve is Platinum's 90 / 92 / 89 % and PhysicsCompute's and PhysicsXR's "Titanium" curves give 94 % at full load against a 91 % minimum, so each twin names a grade, an input and a cited light-load estimate | Other | P2 | Approved | M | 2026-12-13 | [spec](DCI-275-twinkit-80-plus-efficiency-table.md) |
| DCI-276 | Draw the one cable's two budgets on DellThunderboltDock's DockView: power connectors as thick as their watts (314.5 W in at step 11, split 280 to the laptop, 16.5 downstream, 18 to the dock) under the adapter's 330 W line with the published 370.5 W ghosted past it, and the cable as a bundle of tunnels (96 Gb/s of displays, 10.8 PCIe, 2.5 Ethernet, 0.5 USB) inside lanes that flip from 80/80 to 120/40 when the third display arrives | Visual | P2 | Approved | M | 2026-12-13 | [spec](DCI-276-sd25tb5-dockview-watt-widths-and-tunnel-bundle.md) |
| DCI-277 | PowerEdge R5715 twin: the 2U one-socket box Dell tested as a backup target with twelve 20 TB drives in RAID 6, where the cheapest 8-core processor is enough and the disks set every clock: a night's new data lands in about 13 minutes, a 1 TB restore takes about an hour, and checking every stored chunk takes about a week (estimates) | New product | P2 | Approved | L | 2026-12-13 | [spec](DCI-277-poweredge-r5715-backup-box-the-disks-set-the-clock.md) |
| DCI-278 | Why a hard-drive backup store verifies about eight times slower than it streams: a positioning-time model for a 7,200 rpm drive (square-root seek curve, rotation, zoned transfer rate, shortest-positioning-time-first queueing) and a fork-join model of chunk reads across RAID 6 strips, which derives the ME5 twin's flat 80 IOPS from first principles and finds that a 2 MiB chunk store on twelve 20 TB drives verifies at about 236 MB/s with 64 KiB strips against 1.96 GB/s streaming, and that a 1 MiB strip more than doubles it (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 600k tokens) | 2026-12-13 | [spec](DCI-278-hdd-positioning-model-chunk-reads-on-raid6.md) |
| DCI-279 | Where DellProMaxGB300's 240-second model load comes from: 480 GB in 240 s is 2.0 GB/s, a page-fault loader's pace rather than the drives' (one Gen4 x4 drive reads it in about 69 s, four striped in about 17 s, estimates), so the twin names the loader and the drive layout as inputs, keeps 240 s as the default, and shows that with a parallel reader the 90 s boot, not the load, is the longest wait before the first token | Intelligence | P2 | Approved | M | 2026-12-13 | [spec](DCI-279-gb300-where-the-240-second-map-comes-from.md) |
| DCI-280 | Draw the seed and the nightly slug on DellPowerScaleAzure's HybridView: the WAN link as a 10 Gb/s pipe filled to the 8 Gb/s replication gets (2 Gb/s hatched as left to everything else), a 108 TB gauge on the Azure namespace that fills to 50 % at hour 15 and 100 % at hour 30, the nightly 2.16 TB drawn as a 36-minute slug on a 24-hour ring, and a lock on the Azure copy while it is read-only | Visual | P2 | Approved | M | 2026-12-13 | [spec](DCI-280-powerscale-azure-hybridview-the-pipe-and-the-seed.md) |
| DCI-281 | Draw the executions under NvidiaTriton's PipelineView: one block per GPU execution on a shared clock for both lanes, as wide as its run and as tall as its batch, so 19 executions do the work of 68 (72 ms of GPU time against 170 ms) and the batching-off queue stretches to a 70.5 ms wait | Visual | P2 | Approved | M | 2026-12-13 | [spec](DCI-281-triton-pipelineview-executions-strip.md) |
| DCI-282 | Dell 100W USB-C GaN Ultra Slim Adapter (492-BDNJ) in PhysicsClient: the brick's own heat, a load curve in place of the flat 90 %, and why it runs about 37 to 54 K above the room at 100 W but 13 to 19 K at a 45 W working load | New product | P2 | Approved | L | 2026-12-13 | [spec](DCI-282-gan-100w-adapter-the-bricks-own-heat.md) |
| DCI-283 | When the cooling stops in DellPowerEdgeR760Thermal's contained aisle: a lumped room model gives the minutes to 35 °C, about 1.7 if only the air took the heat, 7 with the metal, 14 with the coil's water and 51 when the fans and pumps ride the UPS | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-13 | [spec](DCI-283-r760thermal-room-ride-through-when-cooling-stops.md) |
| DCI-284 | What telemetry streaming costs in DellIDRAC: about 0.8 Mb/s a server at one report a second, under 4 % of a 1 GbE management uplink for 48 servers, while a 1,000-server collector parses 8.6 TB of JSON a day into about 48 GB of samples | Intelligence | P2 | Approved | M | 2026-12-13 | [spec](DCI-284-idrac-telemetry-streaming-budget.md) |
| DCI-285 | Where a DellVxRail rolling upgrade's hours go: evacuate by vMotion, reboot, resync; about 83 minutes for four nodes on 25 GbE with the reboot 72 % of it, so 100 GbE saves only about 9 minutes | Intelligence | P2 | Approved | M | 2026-12-13 | [spec](DCI-285-vxrail-rolling-upgrade-where-the-hours-go.md) |
| DCI-286 | Draw the engine comparison on PhysicsClient's LegTable: tok/s and tok/J bars on each engine's row, the platform's share hatched inside the efficiency bar (about half of the NPU's, under a quarter of the GPU's), and a "beaten by NPU" tag on the CPU row | Visual | P2 | Approved | M | 2026-12-13 | [spec](DCI-286-physicsclient-legtable-engine-bars-and-the-dominated-row.md) |
| DCI-287 | Dell Pro 14 Essential (PV14250) in PhysicsClient: sold without a charger and charging only at 27 to 53 W, so chargers above about 65 W buy nothing, a 30 W phone brick reaches 80 % in about 1.8 hours at a desk, and a 55 W turbo burst drains the pack on any charger | New product | P2 | Approved | L | 2026-12-13 | [spec](DCI-287-dell-pro-14-essential-the-charger-in-the-drawer.md) |
| DCI-288 | Corrosion life in PhysicsXR: Dell's ISA-71 Class G1 limits, the board's own humidity from the inlet and the server's heat, and a lognormal lifetime, so a spare left off in a humid cabinet corrodes about 37 times faster than a running one and a G2 site loses about 14 % of boards in five years (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-13 | [spec](DCI-288-xr-corrosion-humidity-and-the-server-left-off.md) |
| DCI-289 | How far the desktop can be from a DellThinClient desk: the 28 ms keystroke round trip as about 20 ms of fixed work and 8 ms of fibre (about 530 km), a 50 ms budget reaching about 1,670 km, and 30 fps costing about 530 km of reach (estimates) | Intelligence | P2 | Approved | M | 2026-12-13 | [spec](DCI-289-thinclient-how-far-the-desktop-can-be.md) |
| DCI-290 | Fingers, tries and the false-accept budget in DellSafeID: Microsoft's FAR limits times fingers enrolled times tries allowed (ten fingers, five tries, small sensor: about 1 in 1,000, worse than a four-digit PIN), and bad-finger days setting the PIN fallbacks | Intelligence | P2 | Approved | M | 2026-12-13 | [spec](DCI-290-safeid-fingers-tries-and-the-false-accept-budget.md) |
| DCI-291 | Per-link loads and pause marks on DellPowerSwitchSN6000's FabricView: eight leaf-spine links drawn by load (leaf 2 to spine 1 at 98 % in the congestion step), with the pause frames shown on the links that sent them | Visual | P2 | Approved | M | 2026-12-14 | [spec](DCI-291-sn6000-fabricview-link-loads-and-pause-marks.md) |
| DCI-292 | Dell Pro Max 14 Premium (MA14250) in PhysicsClient: a 7 % smaller, thinner shell than the Pro Max 14 caps the watts, so the wider RTX PRO 2000 beats the RTX PRO 1000 by about 17 % at the same power | New product | P2 | Approved | L | 2026-12-14 | [spec](DCI-292-dell-pro-max-14-premium-shell-sets-the-watts.md) |
| DCI-293 | The reorder timeout for packet spraying on the SN6000 fabric: skew quantiles from link loads, the timeout that must outlast a pause, and goodput for go-back-N against selective repeat | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-14 | [spec](DCI-293-sn6000-spraying-reorder-timeout.md) |
| DCI-294 | Weekly cleaning and Retention Lock overhang in PhysicsDataDomain: a weekly clean adds about 0.3 TB of peak on a branch DD3410, and a lock that outlives retention with no delete retry fills it in about 1.7 years | Intelligence | P2 | Approved | M | 2026-12-14 | [spec](DCI-294-datadomain-weekly-clean-and-lock-overhang.md) |
| DCI-295 | When the utility asks PhysicsAIFactory to shed load: a 20 % cut through the clock costs about 7 % of the hour's tokens, against 23 % plus restarts if GPUs are paused | Intelligence | P2 | Approved | M | 2026-12-14 | [spec](DCI-295-aifactory-utility-curtailment.md) |
| DCI-296 | Draw Dell's verdict on DellPowerEdgeR6725's ServerView: an inlet ruler with the room's class and the cell's ceiling (the 5 °C a `**` cell takes away hatched), each processor's watts against the store's 240 W heat-sink line, the fan wall tinted by fan tier, and the cold-plate path drawn as "needed" when the cell says Require DLC (the default 9755 order) | Visual | P2 | Approved | M | 2026-12-14 | [spec](DCI-296-r6725-serverview-verdict-on-the-map.md) |
| DCI-297 | Dell Pro Precision 7 T1 (PW7T1260) as DellProMaxTowerT2's 15-litre sibling: on the 360 W Platinum supply a 145 W RTX PRO 4000 Blackwell leaves the Core Ultra 9 285 about 125 W of its 182 W turbo, and the 260 W Bronze supply cannot carry that card at all (estimates, with the T2 twin's 90 W platform) | New product | P2 | Approved | L | 2026-12-14 | [spec](DCI-297-dell-pro-precision-7-t1-the-small-tower-budget.md) |
| DCI-298 | What a dead fan really costs in PhysicsXR: fan curves against the chassis's resistance, air flowing backwards through the stopped fan, and the starved zone behind it, so one dead fan in the XR8610t sled leaves that zone about 43 % of its air (not the 75 % today's model gives everyone), an empty slot 28 % and a back-flow flap 61 % (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-14 | [spec](DCI-298-xr-dead-fan-backflow-and-the-starved-socket.md) |
| DCI-299 | The nearest order Dell's table allows in DellPowerEdgeR6725: rank the changes that clear a Require DLC or Not supported cell by cores, drive bays and room temperature given up, read only from Tables 37 to 44, so the default 9755 is answered with the 9845 (32 more cores, same chassis, HPR Silver, room under 30 °C) | Intelligence | P2 | Approved | M | 2026-12-14 | [spec](DCI-299-r6725-the-nearest-order-the-table-allows.md) |
| DCI-300 | Bringing the rack back after an outage in PhysicsRackPower: every supply's inrush lands at once, so the breaker's instant trip decides how many may start together (k = 3, 2 or 1 for 20, 30 or 50 A a supply on a 16 A phase), per-outlet delays of a second or two clear it, and the boot surge only trips a phase already near 99 % of its rating (estimates) | Intelligence | P2 | Approved | M | 2026-12-14 | [spec](DCI-300-rackpower-restart-after-an-outage.md) |
| DCI-301 | Draw the boundary holding on DellDesksideAgenticAI's StackView: every tool call kept as a dart through the policy band (two allowed, one stopped at the edge), the desk's token tally beside the model (29,400 read, 3,300 generated), and the tokens two other configurations would have sent drawn dashed across the boundary at their real size (19,800 with outbound posts allowed, 29,400 with hosted inference) | Visual | P2 | Approved | M | 2026-12-14 | [spec](DCI-301-deskside-stackview-call-ledger-and-what-would-have-crossed.md) |
| DCI-302 | Dell Chromebook 14 (CC14260) twin: a 6 W N150 and a 45 Wh pack that ends a seven-hour school day at about 38 % new and 22 % at 80 % health, and a 30-unit cart on one 15 A circuit that can ExpressCharge the whole class at once (about 1.26 of 1.44 kW) but must stagger Boost (about 1.66 kW; 26 units at most) (estimates) | New product | P2 | Approved | L | 2026-12-14 | [spec](DCI-302-dell-chromebook-14-classroom-day-and-the-cart.md) |
| DCI-303 | Prefill in NvidiaTriton's in-flight batching, chunked or split: a 5.6 ms decode step hides about 175 prompt tokens of arithmetic, so prompts up to about 1,900 tokens cost nothing at full decode load; at 4,096 tokens one GPU doing both serves 8.0 requests/s at a 15.1 ms token gap, a split pool 5.0 per GPU at 10.1 ms, so splitting buys the token gap, not throughput (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-14 | [spec](DCI-303-triton-prefill-chunked-or-split.md) |
| DCI-304 | Fix the source, not the query, in DellDataLakehouse: rewriting the CSV `returns` table once as Iceberg partitioned by reason cuts it from 90 GB to about 0.5 GB a query, the query from 138.3 to about 48.8 GB and 70.5 to about 27.6 s, and pays back on the second run (estimates) | Intelligence | P2 | Approved | M | 2026-12-14 | [spec](DCI-304-lakehouse-rewrite-the-csv-table.md) |
| DCI-305 | One laptop charge model in twinkit, in pack-relative rates: PhysicsClient and DellAlienware push a fixed 90 W into any ExpressCharge pack, so a 68 Wh pack reaches 80 % in about 36 minutes instead of Dell's "about an hour"; one CC/CV model fitted to Dell's two stated points fixes both and serves the new laptop twins | Other | P2 | Approved | M | 2026-12-14 | [spec](DCI-305-twinkit-charge-model-in-c-rate.md) |
| DCI-306 | Draw the addresses the slot keeps on DellPowerEdgeMX7000's ChassisView: a four-line address card on every slot lane (two virtual MACs, two virtual WWPNs), lit while the fabrics see them and hollow while the bay is empty, with the replacement sled's own factory addresses drawn struck through under slot 3 | Visual | P2 | Approved | M | 2026-12-14 | [spec](DCI-306-mx7000-chassisview-slot-address-cards.md) |
| DCI-307 | Dell Pro Compact Silent Keyboard and Mouse (KM555) twin: "up to 36 months" is set by the hours the keyboard stays awake, not by typing (37.2 months at 8 h on weekdays, 27.5 left awake all week), while the mouse on one AA reaches 36 months only below about 28 minutes of movement a day and lasts about 12 months at two hours (estimates) | New product | P2 | Approved | L | 2026-12-14 | [spec](DCI-307-dell-pro-km555-keyboard-and-mouse-battery-years.md) |
| DCI-308 | A rate controller for NvidiaGeForceNOW on a changing path: detect the drop from queue delay (8 ms, false alarms about one in 263 s at 2 ms jitter), back off to 0.75 of the measured rate (10 late frames instead of the twin's 38), and climb back in steps bounded by the slack, so a path that stays bad loses no frames where jumping back to 4K loses 230 to 430 in 10 s (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-14 | [spec](DCI-308-geforce-now-rate-control-detect-back-off-climb.md) |
| DCI-309 | What DellAlienwareArea51's fans can really push: fan curves and filter resistance put full speed at about 6.8 Pa and 313 CFM instead of 16 Pa and 480, the 770 W exhaust rise at about 4.3 K instead of 2.8 K and about 7.1 K with loaded filters, while both layouts stay positive (estimates) | Intelligence | P2 | Approved | M | 2026-12-14 | [spec](DCI-309-area51-fan-curves-and-filling-filters.md) |
| DCI-310 | Retire the last port collision: DellPowerMax and DellPowerSwitchE3200 both serve on :8005 and :5178; move the E3200 to the next free pair and empty `knownCollisions` | Other | P2 | Approved | S | 2026-12-14 | [spec](DCI-310-retire-the-powermax-e3200-port-collision.md) |
| DCI-311 | Draw the 24 cages and the clock on DellPowerEdgeXR8720t's SledView: every SFP28 cage coloured by its job (18 fronthaul in three sector colours, 2 transport, 4 spare) and lit when its link is up, and a lock ring on the timing block that closes in two halves (SyncE, then PTP) before any sector badge turns "on air" | Visual | P2 | Approved | M | 2026-12-14 | [spec](DCI-311-xr8720t-sledview-port-cages-and-lock-ring.md) |
| DCI-312 | Dell S 34 USB-C Monitor (S3425DW) in PhysicsDisplay: the suite's first VA panel, 3,000:1 on axis, and why its 1800R curve matters more than an IPS panel's: at 70 cm the edge is seen 29.6° off axis flat and 18.4° curved, about 1,950:1 there instead of 1,250:1 (estimates) | New product | P2 | Approved | L | 2026-12-14 | [spec](DCI-312-dell-s34-s3425dw-va-panel-and-the-curve.md) |
| DCI-313 | Liquid-crystal response from the director equation, in twinkit: a VA panel's 0 → 63 grey takes 100.7 ms without help, one frame of overdrive at 120 Hz lands every rise but no fall into black (255 → 0 keeps 26 %), and the same table held for a 48 Hz frame flashes a 4.6 % grey to about 95 % of white (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-14 | [spec](DCI-313-lc-response-overdrive-and-the-vrr-floor.md) |
| DCI-314 | How fast DellPowerStoreElite's live rebalance may copy: the 85 % service floor caps the copy at 15 % of the prior array whatever the hosts' queue depth, and at that cap 300 TB of reduced data takes about 44 hours, not the trace's 5.8 (estimates) | Intelligence | P2 | Approved | M | 2026-12-14 | [spec](DCI-314-powerstore-elite-rebalance-pace-from-the-floor.md) |
| DCI-315 | Watch the prices the twins quote: `price_watch.json` and `scripts/price_watch.py` beside `status_watch.json`, seven twins to start, and the first drift it catches (dell.com lists the AW3926QW at $1,049.99; DellAlienwareOLED39 states $1,099.99 in nine places) | Other | P2 | Approved | S | 2026-12-14 | [spec](DCI-315-price-watch-for-quoted-shelf-prices.md) |
| DCI-316 | Draw the watts on NvidiaGraceCPU's NodeView: a watt tag on each LPDDR5X bank with the DIMM yardstick ghosted beside it (8 W against 40 W at full load), memory connections as wide as their bandwidth, a 468 / 32 / 100 W ledger strip on the module outline, and the rack strip marked at 33 and 27 nodes with the six-node, 864-core gap hatched | Visual | P2 | Approved | M | 2026-12-14 | [spec](DCI-316-grace-nodeview-watts-on-the-map-and-the-six-node-gap.md) |
| DCI-317 | Dell 16 Plus 2-in-1 (DB06250) in PhysicsClient: the hinge sets the power limit, so the same 17 W Core Ultra 5 226V holds base power on a desk or in tent mode, about 12 W on a lap and about 9 W held as a 2.05 kg tablet with both hands on its aluminium base cover, just above Intel's 8 W minimum assured power (estimates) | New product | P2 | Approved | L | 2026-12-14 | [spec](DCI-317-dell-16-plus-2-in-1-the-hinge-sets-the-power-limit.md) |
| DCI-318 | Will PhysicsCDU's pumps cavitate: suction head from the expansion tank, the coolant's vapour pressure, altitude and the strainer gives about 23 m at the design point, a lost tank charge at 1,600 m with a loaded strainer leaves 2.4 m, a pump failure then lifts each survivor's need to about 4.5 m so they cavitate, a tank on the discharge side cavitates at any temperature, and stopped pumps leave the rack's top 25 kPa below the room, drawing in air (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-14 | [spec](DCI-318-cdu-pump-suction-npsh-and-sub-atmospheric-high-points.md) |
| DCI-319 | How full DellPowerScaleF910's pools may get and still heal a lost node: at the twin's own +2d:1n bound an N-node pool re-protects only below (N − 2)/(N − 1) of usable space, so the four-node F600 pool must stay under 66.7 % (the trace starts at 81.4 %, 27.12 TB over) and the new three-node F910 pool under 50 % | Intelligence | P2 | Approved | M | 2026-12-14 | [spec](DCI-319-powerscale-heal-line-after-a-lost-node.md) |
| DCI-320 | One air in twinkit: density from the site's pressure and the inlet's temperature replaces six copies of 1.2 kg/m³, which put exhaust rises 4.5 % low at a 35 °C inlet, 10.4 % low at PhysicsXR's 55 °C and 18.5 % high at its −25 °C, while the 9 %-per-km rule understates the loss at a fixed inlet (26 % at 2,500 m, not 22.5 %) | Other | P2 | Approved | M | 2026-12-14 | [spec](DCI-320-twinkit-air-density-from-altitude-and-inlet.md) |
| DCI-321 | Draw who knows whom on DellConnectrixDCX7's FabricView: a four-rung login ladder on every device (address, registered, zoned, session), each port's 24-bit address once it has one, and a directory card on each host listing only the targets the name server told it about, with the probe's target struck through | Visual | P2 | Approved | M | 2026-12-15 | [spec](DCI-321-dcx7-fabricview-login-ladder-and-directory-cards.md) |
| DCI-322 | PowerEdge R7715 twin: one EPYC 9005 socket in 2U with 18 processors on Dell's menu, where a per-core licence picks the part: with no licence the 160-core 9845 does the most work per dollar, above about $550 per core per year the 16-core, 320 W 9175F does, and no winner fits the default 240 W heatsink (estimates) | New product | P2 | Approved | L | 2026-12-15 | [spec](DCI-322-poweredge-r7715-per-core-licences-pick-the-processor.md) |
| DCI-323 | Do DellPowerScaleH710's own fans slow its disks: a servo model of rotational vibration puts writes below 90 % between about 6,370 and 11,480 fan rpm (1.2 % at the carrier's resonance, 146 MB/s for the pool instead of 12,000) while reads stay above 99.9 %, and a skip band costs about 5.9 times the fan power to jump (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-15 | [spec](DCI-323-h710-fan-tones-and-the-disk-write-cliff.md) |
| DCI-324 | What zoning style costs DellConnectrixDCX7's director: on 384 ports one big zone sends 73,536 state-change notices in a boot storm and 766 per host link bounce, against 640 and 4 with single-initiator or peer zones | Intelligence | P2 | Approved | M | 2026-12-15 | [spec](DCI-324-dcx7-rscn-fan-out-by-zoning-style.md) |
| DCI-325 | Keep the READMEs' trace tables honest: `tools/check_readme_traces.py` checks the "## The trace" table in 14 twins' READMEs against `simulate()` through a small key file per twin | Other | P2 | Approved | M | 2026-12-15 | [spec](DCI-325-check-readme-trace-tables-against-the-engines.md) |
| DCI-326 | Draw the chunks on DellPowerFlex's ClusterView: a ten-slot shelf of copies in every node, the ten chunks left with one copy when node-6 dies, each survivor sending exactly two of them in a directed rebuild mesh, and twelve-slot shelves that show why the pool had to keep a sixth of its space free | Visual | P2 | Approved | M | 2026-12-15 | [spec](DCI-326-powerflex-chunk-shelves-and-directed-rebuild.md) |
| DCI-327 | Dell Pro 5 Wireless Speakerphone (SL525) twin: Dell lists a 98.4-inch (2.5 m) pickup range, but past about half a metre the room's echo is louder at the microphones than the talker, and in an untreated 6 × 4 m room a 128 ms echo canceller would leave the far end's voice only about 11 dB down (estimates) | New product | P2 | Approved | L | 2026-12-15 | [spec](DCI-327-dell-pro-5-wireless-speakerphone-sl525-the-room-sets-the-reach.md) |
| DCI-328 | How often DellPowerScaleMetadataIQ should export: the fixed cycle cost sets the floor (a 10 % job budget gives about 30 minutes), aligned schedules cut a fleet-wide answer's mean age from about 25.5 to 18.1 minutes while staggering makes it 28.1, and a recursive permission change on 420 M entries leaves the index 173 minutes old with the twin's "changes behind" about 486 times too low (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~300k to 500k tokens) | 2026-12-15 | [spec](DCI-328-metadataiq-export-cadence-staleness-and-bursts.md) |
| DCI-329 | Prove DellPrivateCloud's zero instead of typing it: a cutover planner that never puts two instances of a service in one wave, so a 40-VM tranche moves in three waves and about 109 minutes, with 0 minutes of service downtime and 43 minutes of planned restarts for its three single-instance VMs (estimates) | Intelligence | P2 | Approved | M | 2026-12-15 | [spec](DCI-329-privatecloud-cutover-wave-planner.md) |
| DCI-330 | What LPCAMM2's speed costs against what its upgrade saves, in DellProPrecision5: 8533 MT/s is at most 11.1 % slower than soldered 9600 and 14.3 % faster than the XPS 14's soldered 16 GB at 7467, while paging 24 GB makes each pass over the working set roughly 80 to 140 times slower (estimates) | Intelligence | P2 | Approved | M | 2026-12-15 | [spec](DCI-330-proprecision5-module-speed-against-paging.md) |
| DCI-331 | Draw each setup as it really is on CustomerSetup's gallery cards: a miniature generated from the page's own diagram in place of the hand-drawn rectangle sketch, dashed where the page is representative, and a basis bar counted from the page's sourced, inferred and representative tags (Isambard-3 reads 1, 0, 3) | Visual | P2 | Approved | M | 2026-12-15 | [spec](DCI-331-customersetup-gallery-real-thumbnails-and-basis-bar.md) |
| DCI-332 | Alienware Aurora (ACT1250) twin: Dell ships the RTX 5060 Ti build on a 500 W Platinum supply where NVIDIA asks for 600 W, and with the processor's own 182 W limit the budget closes at about 422 W, 84 % of the supply, while the RTX 5080 builds need about 602 W and cannot be on it (estimates) | New product | P2 | Approved | L | 2026-12-15 | [spec](DCI-332-alienware-aurora-act1250-what-500-w-covers.md) |
| DCI-333 | Will a desktop supply trip on the graphics card's millisecond spikes: spikes against a filtered over-power trip, bulk-capacitor hold-up and efficiency heat in `twinkit/psu.py`, so the Aurora's 500 W build trips about once in 5,600 hours while gaming but anywhere from once in 7 hours to once in 27,000 at both limits, on two settings no maker publishes (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 600k tokens) | 2026-12-15 | [spec](DCI-333-desktop-psu-excursions-opp-and-hold-up.md) |
| DCI-334 | Make CustomerSetup's gallery cards and README name every twin their page links: five cards leave out seven twins today (XE9680, Quantum-X800, NativeEdge, PowerStore, Exascale and PhysicsCDU), so generate the lists from the pages and test them | Other | P2 | Approved | S | 2026-12-15 | [spec](DCI-334-customersetup-cards-name-every-linked-twin.md) |
| DCI-335 | Check what Learn's tracks skip: 10 of 11 tracks leave out 26 prerequisite modules and two put a module before its own prerequisite (M5 before M4, M10 before M7), so test the order and open each skipped prerequisite with its prediction question | Intelligence | P2 | Approved | M | 2026-12-15 | [spec](DCI-335-learn-tracks-gate-skipped-prerequisites.md) |
| DCI-336 | Draw why one changed byte is enough on DellSafeBIOS's TrustView: the image as five block strips with the 54 altered bytes marked, and the measured and reference SHA-512 digests as two 128-cell strips, so 9.9 % of the image changed turns into 122 of 128 digest characters (260 of 512 bits) that no longer match | Visual | P2 | Approved | M | 2026-12-15 | [spec](DCI-336-safebios-trustview-digest-avalanche.md) |
| DCI-337 | Alienware 25 320Hz Gaming Monitor (AW2525HM) twin: Dell lists 320 Hz on DisplayPort but 255 Hz on HDMI, because HDMI's TMDS mode tops out at a 600 MHz pixel clock (255 Hz fits only with a blank of at most 96 lines) while DisplayPort 1.4 carries 320 Hz in 75 % of its payload at 8 bits and 94 % at 10 bits (estimates) | New product | P2 | Approved | L | 2026-12-15 | [spec](DCI-337-alienware-25-aw2525hm-where-each-hertz-comes-from.md) |
| DCI-338 | Which Multigig speed a Wi-Fi 7 access point needs on DellPowerSwitchE3200, from airtime: Bianchi's contention model with aggregation and the slow-client penalty puts one dual-radio AP at about 3.1 to 5.0 Gb/s, so 2.5 GbE always caps it, 5 GbE fits cells of 12 m or more, and small cells with 1,024-frame aggregation need 10 GbE; 48 APs overflow the 100 Gb/s of uplinks only if more than 21 to 32 peak at once (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 600k tokens) | 2026-12-15 | [spec](DCI-338-e3200-which-multigig-speed-a-wifi7-ap-needs.md) |
| DCI-339 | Derive NvidiaReflex's scanout from the monitor instead of a fixed 2 ms: under variable refresh the frame is drawn at the panel's top speed whatever the frame rate, so mid-screen comes 3.24 ms after the frame on a 144 Hz panel, 1.85 ms at 240 Hz and 1.33 ms on the AW2525HM's 320 Hz DisplayPort mode, a 1.9 ms spread against the 16.5 ms Reflex saves (estimates) | Intelligence | P2 | Approved | M | 2026-12-15 | [spec](DCI-339-reflex-scanout-from-the-monitors-timing.md) |
| DCI-340 | Flag components nothing imports in `tools/check_twins.py`: of 923 component files exactly five are dead, the identical ComparePanel.tsx in PhysicsData, PhysicsFabric, PhysicsFleet, PhysicsResilience and PhysicsStorage, whose backends already declare the A/B foil presets | Other | P2 | Approved | S | 2026-12-15 | [spec](DCI-340-check-twins-flags-unimported-components.md) |
| DCI-341 | Draw the lease and the evidence on DellFortZero's PillarView: a confidence strip beside the policy engine climbing 0, 45, 72, 88 with the pillars that raised it named, a lease bar on each granted pillar draining 300, 120, 0 s with one tick per verification (25 ticks in 180 s of monitoring), and an "inside, 0 reachable" badge on the network pillar at the breach, all inside the existing boxes so nothing becomes a perimeter | Visual | P2 | Approved | M | 2026-12-15 | [spec](DCI-341-fortzero-pillarview-lease-and-evidence.md) |
| DCI-342 | Alienware 16 Aurora (AC16250) as DellAlienware's third laptop: sold with a 130 W or 180 W adapter and a 60 or 96 Wh battery, so with the Core 7 240H at Intel's 45 W base power the 130 W brick leaves about 65 W for the graphics before the battery helps, and a 35 W shortfall takes a 96 Wh pack to the twin's 20 % hybrid floor in about 2.2 hours while plugged in (estimates) | New product | P2 | Approved | L | 2026-12-15 | [spec](DCI-342-alienware-16-aurora-ac16250-which-brick-covers-the-game.md) |
| DCI-343 | Where NvidiaJetsonOrinNanoSuper's tokens come from: a decode model of bytes over bandwidth plus work over each clock, fitted to NVIDIA's two published rates; the 25 W row raises the memory and GPU clocks by the same 1.50 times, so it writes about 41.3 tokens/s (1.50 times the 15 W row), not today's 39.2 (1.42), the processor's share is near zero, the gain splits about 65 % memory and 35 % GPU, and energy per token rises 11 %, not 17 % (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~300k to 500k tokens) | 2026-12-15 | [spec](DCI-343-jetson-decode-rate-from-bytes-and-clocks.md) |
| DCI-344 | One dead SuperNIC on DellPowerEdgeXE9780, run degraded or swap the GPU tray: two GPUs' traffic through one port slows a job with a 25 % communication share by 20 % when nothing overlaps, so a restart on a spare pays off after about 2.5 hours and a tray swap without one after about 22.5, while a job that overlaps loses nothing until communication passes a third of the step (estimates) | Intelligence | P2 | Approved | M | 2026-12-15 | [spec](DCI-344-xe9780-dead-supernic-run-degraded-or-swap-the-tray.md) |
| DCI-345 | A fan-stops failure scenario for NvidiaJetsonOrinNanoSuper: the engine's no-fan resistance, which only a test reads, puts the 25 W row at 106.6 °C steady, so it crosses 99 °C about 4.7 minutes after the fan stops and must shed to about 21.8 W, under its budget and still too hot, while the 15 W row settles at 74.3 °C (estimates from the twin's constants) | Intelligence | P2 | Approved | M | 2026-12-15 | [spec](DCI-345-jetson-fan-stops-in-the-25w-row.md) |
| DCI-346 | Put the two ledgers on NvidiaIGX's BoardView: each frame wire and stop wire carries its stage's milliseconds (8, 3, 3, 14, 4, 14 on the way to the display; 30, 1, 1, 10 on the way to the machine), a running total waits at each OUT edge (46 ms and 42 ms), and a travel ruler beside the machine grows 2 mm per millisecond while the island waits out its window, reaching 60 mm when the window ends and 84 mm when torque is gone | Visual | P2 | Approved | M | 2026-12-15 | [spec](DCI-346-igx-boardview-milliseconds-on-the-wires.md) |
| DCI-347 | Alienware Pro Wireless Gaming Mouse as the real mouse at the start of NvidiaReflex's click: Dell's two battery figures (32 h at 4 kHz, 120 h at 1 kHz) fix a straight line in report rate, so almost all the power goes on reports (about 92 % at 1 kHz), 4 kHz buys 0.375 ms of average wait for 3.75 times the drain, 8 kHz would last about 16 hours, which fits Dell offering it wired only, and at Dell's 650 IPS and 26,000 DPI any rate under about 516 Hz overflows a 16-bit report (estimates) | New product | P2 | Approved | L | 2026-12-15 | [spec](DCI-347-alienware-pro-wireless-mouse-what-4khz-costs.md) |
| DCI-348 | Which optic will take a PhysicsFabric link down, read from its laser: under automatic power control a wearing laser draws more current and the light stays put, so a slow wear-out shows up years early in the bias and almost never in the margin (once its current is at the ceiling it takes about 2.2 times its whole life again to lose 1 dB of light), the optics that do fail are the ones whose temperature-corrected bias curve bends upward, which a 28-day curvature test catches in about 7 of 10 cases with a median of about 4 weeks' warning when the corrected reading is steady to 0.5 %, and both ends' readings tell a laser from a dirty connector (estimates) | Intelligence | P2 | Approved | XL, **Deep reasoning** (~400k to 600k tokens) | 2026-12-15 | [spec](DCI-348-fabric-laser-bias-tells-which-optic-will-fail.md) |
| DCI-349 | The line DellSecureConnectGateway holds only stays held if something crosses the firewall more often than the firewall forgets: with a 60-second keep-alive no common idle timeout ever cuts it, but at 300 s behind a 4-minute cloud NAT about 28 % of Dell's requests land on a dead line and wait up to about 93 s, at 900 s about 74 % wait up to about 11.5 minutes, and the heartbeat on the other connection does not help, because the firewall keeps state per connection (estimates) | Intelligence | P2 | Approved | M | 2026-12-15 | [spec](DCI-349-scg-held-line-and-the-firewall-idle-timer.md) |
| DCI-350 | Show DellCloudIQ's "connected, but no data" outage on PlatformView itself: a pile of waiting batches on the customer's side of the break, one notch per five-minute batch (1 at the refusal, 3 when ingest starves, 24 when the score goes stale, 30 at the repair), an age tag on each cloud block ("newest data 120 min old"), and the 31 batches crossing the link at backfill, all read from fields the trace already carries but only the counters show | Visual | P2 | Approved | M | 2026-12-15 | [spec](DCI-350-cloudiq-platformview-backlog-pile-and-data-age.md) |
| DCI-351 | Draw what the manager last saw on DellSmartFabricManager's FabricView: on the recable step the two moved cables are drawn red at ports where they are now correct, so draw the reading as a faded red ghost at the port it was read on (leaf-3 Eth1/2 at spine-1 Eth1/4, leaf-4 Eth1/1 at spine-2 Eth1/3), the real cable in an "unverified" grey, a blueprint notch on every spine port, and a halo on the two leaves that sit one spine from isolation for the first five steps before anyone has read a cable | Visual | P2 | Proposed | M | 2026-12-16 | [spec](DCI-351-smartfabric-fabricview-stale-reading-ghosts.md) |
| DCI-352 | Alienware 27 4K QD-OLED (AW2725Q) as the real panel behind NvidiaDLSS's 1,990,656,000 pixels a second: against its QHD 280 Hz sibling (AW2725D) on the same 26.7-inch glass, it is 1.5 times finer standing still, finer in motion only below about 55 mm/s, about 17 % blurrier above 64 mm/s, asks the GPU for 1.93 times the pixels, and needs DSC on both its ports at 240 Hz (estimates) | New product | P2 | Proposed | L | 2026-12-16 | [spec](DCI-352-alienware-27-4k-qd-oled-aw2725q-pixels-or-hertz.md) |
| DCI-353 | Pacing generated frames when render times wobble, in NvidiaDLSS: the trace's 236 frames for 240 slots leave the pacer 1.7 % of headroom, so with a 10 % wobble in render time a pacer that shows every frame queues up to 33 ms of latency (twice the ideal 16.87 ms) and 8.3 ms of judder, about 32 pixels at one screen width a second on a 4K panel; capping output at 225 frames a second brings that to 18.5 ms and 1.5 ms, and Kingman's queueing formula predicts the backlog (estimates) | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-16 | [spec](DCI-353-dlss-frame-generation-pacing-near-the-panel-ceiling.md) |
| DCI-354 | What NvidiaDRIVEHyperion's 120 ms command hold costs, manoeuvre by manoeuvre: holding the last steering command is harmless (0.07 mm off line entering a motorway curve, 0.6 mm in the middle of a lane change), while holding cruise as the car ahead starts braking costs exactly the hold's length of following time, 0.12 s or 3.0 m of a 2 s, 50 m gap (5.0 m at the 200 ms budget), so the hold's price is paid in headway, not in lane position (estimates) | Intelligence | P2 | Proposed | M | 2026-12-16 | [spec](DCI-354-hyperion-what-the-120-ms-hold-costs-by-manoeuvre.md) |
| DCI-355 | Promote DellCircularDesign, the repo's only `partial` component, to `built`: two of the three gaps `docs/LIFECYCLE.md` gives are already closed (its trace prose is leveled and its spec says built), the third is a per-component CLAUDE.md file it never got, and its README's other gap (no CustomerSetup page) is not something `built` requires | Other | P2 | Proposed | S | 2026-12-16 | [spec](DCI-355-promote-dellcirculardesign-the-last-partial-twin.md) |
| DCI-356 | Draw the one question and the four pipes on DellExascale's PlatformView: a layout token that goes to the metadata server and back once, four stripe pipes as wide as each data server's share (3,000 Gb/s each at first stripe, 12,000 at full feed, 9,000 flowing the other way at the checkpoint), and a sum bar that meets Dell's 6 TB/s line at 48,000 Gb/s | Visual | P2 | Proposed | M | 2026-12-16 | [spec](DCI-356-exascale-platformview-stripe-pipes-and-the-one-question.md) |
| DCI-357 | Dell 15 (DC15250) twin: one memory module is one channel, so the build Dell sells with a single 16 GB stick runs its graphics as "Intel UHD" on 41.6 GB/s instead of "Iris Xe" on 83.2 GB/s, and the graphics' ridge point doubles from 24 to 48 operations a byte (estimates for everything past Intel's and Dell's figures) | New product | P2 | Proposed | L | 2026-12-16 | [spec](DCI-357-dell-15-dc15250-one-module-one-channel.md) |
| DCI-358 | When SHARP pays and who gets it, in DellQuantumX800: an α–β–γ model of ring, recursive halving-doubling and in-network all-reduce turns the trace's flat 1,600 → 2,900 into a function of endpoints and message size (SHARP's edge is 2.0x on large buckets and 7 to 16x on 64 KiB ones at 512 to 4,096 endpoints), shows the twin's 1.81x fits only about 8 endpoints, and allocates the switches' limited aggregation trees by an exact search that beats "biggest job first" by 48 % in a three-job example (estimates) | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-16 | [spec](DCI-358-quantum-x800-allreduce-alpha-beta-and-sharp-allocation.md) |
| DCI-359 | Which slot lets NvidiaConnectX8 reach 800 Gb/s: a PCIe Gen5 x16 link carries about 460 Gb/s of data, so the twin's 64 GB tensor takes about 1.11 s instead of 640 ms unless every link on the path is Gen6 x16 (about 890 Gb/s) or two Gen5 x16 links through the auxiliary connector (about 920 Gb/s) (estimates) | Intelligence | P2 | Proposed | M | 2026-12-16 | [spec](DCI-359-connectx8-which-slot-reaches-800-gbps.md) |
| DCI-360 | Open the tensor-core flash into a grid in the GPU twin: on each MMA step an R x C grid of multiply-accumulate cells where A's values march right and B's march down one cell a beat, so a 16 x 16 x 16 step takes 46 beats with the grid busy 34.8 % of them, and a double-buffered tile that streams four steps without refilling reaches 68.1 % (illustrative) | Visual | P2 | Proposed | M | 2026-12-16 | [spec](DCI-360-gpu-systolic-pe-grid-for-mma-steps.md) |
| DCI-361 | Draw where iDRAC's 80 seconds go on DellIDRAC's BlockView: a boot ribbon under the block map with one segment per step as wide as its seconds and as tall as its watts (568 J to ready, the Lifecycle Controller step alone 25 s or 31 %), and the management NIC's address marked at 62 s, so the reader sees a plugged-in server cannot be reached for three quarters of iDRAC's boot | Visual | P2 | Proposed | M | 2026-12-16 | [spec](DCI-361-idrac-blockview-boot-ribbon.md) |
| DCI-362 | Dell UltraSharp 49 Curved USB-C Hub Monitor (U4924DW) twin: one USB-C cable, two ways to spend its four pairs, so 5120 × 1440 at 60 Hz in 1.07 billion colours (about 13.9 Gb/s) takes all four DisplayPort lanes and leaves the hub, its 2.5 GbE port included, on USB 2.0 (about 0.3 Gb/s usable), while High Data Speed gives the hub its speed and the picture only room for 8-bit colour (about 11.1 Gb/s, 86 % of two lanes' 12.96) (estimates) | New product | P2 | Proposed | L | 2026-12-16 | [spec](DCI-362-ultrasharp-49-u4924dw-four-lanes-or-the-ethernet-port.md) |
| DCI-363 | When DellPERC13's supercapacitor stops covering the save: a cell ageing model (capacitance fade and resistance growth whose pace doubles about every 6.8 °C and every 0.2 V) turns the twin's flat 70 % into a date, and charging only as high as the save needs keeps write-back on for about 15 years at a 40 °C pack, against 6.8 years charged to full voltage and 8.7 at the best fixed voltage, 2.45 V a cell (estimates) | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-16 | [spec](DCI-363-perc13-supercap-ageing-and-charge-voltage-policy.md) |
| DCI-364 | Draw each pin's current on NvidiaGeForceRTX5090's CardView: six bars against the 9.2 A rating (7.82 A each when the contacts are even; 19.85 A on two and 1.80 A on four when they are not), each wire tinted by its I² heat (6.4 times the even share on the two hot wires, 2.2 times in total), and the card's one 46.92 A reading beside them, the same in both cases | Visual | P2 | Proposed | M | 2026-12-16 | [spec](DCI-364-rtx5090-cardview-pin-amps-and-wire-heat.md) |
| DCI-365 | An exact-packing check for DellPowerEdgeR570: a pattern search shows first-fit decreasing is already optimal in all 36 scenarios (the inference fleet on 800 W needs 6 servers where the volume bound says 4, because one 380 W service fills each 650 W budget), so pin it as a test oracle and show the volume bound beside the count | Other | P2 | Proposed | S | 2026-12-16 | [spec](DCI-365-r570-exact-packing-oracle.md) |
| DCI-366 | Draw the twelve memory channels as lanes on DellPowerEdgeR6715's ServerView: each lane as wide as its share of the bus (41.6 GB/s at 5,200 MT/s, 32.0 at 4,000), the one doubled channel that narrows all twelve ringed as the cause, and a sweep-time bar for reading every byte once (1.54 s at twelve 64 GB DIMMs, 4.0 s at sixteen, twenty or twenty-four, 3.08 s from twelve 128 GB modules) | Visual | P2 | Proposed | M | 2026-12-16 | [spec](DCI-366-r6715-serverview-channel-lanes-and-sweep-time.md) |
| DCI-367 | Dell Pro 7 Rechargeable Compact Keyboard and Mouse (KM746) twin: a keyboard on a supercapacitor, where Dell's "3 months" and "five seconds for a full day" fix about 0.2 Wh (about 223 F at 2.7 V), five seconds at 2 A add 1.3 days from the cut-off but nothing from an empty cell (about 112 s just to reach the cut-off), and the cell's own leakage takes about a sixth of the run time (estimates) | New product | P2 | Proposed | L | 2026-12-16 | [spec](DCI-367-dell-pro-7-km746-supercapacitor-keyboard-and-mouse.md) |
| DCI-368 | The odds behind DellPowerEdgeT160's scripted year: faults at any hour of the week make a next-business-day part 49 h on average (93 % wait longer than the twin's 23 h), the mirrored build expects 0.85 h of outage a year yet has a 7.5 % chance of a day-long outage over five years (4.0 % with a shelf spare, 0 with four-hour service), and the mirror's real risk is an unreadable sector during the rebuild (27 % for a 4 TB desktop-class drive by spec) rather than a second failure (about 1 in 10,000) (estimates) | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-16 | [spec](DCI-368-t160-outage-odds-by-service-level.md) |
| DCI-369 | What DellPowerEdgeT160's supplies lose below 20 % load: a fixed + I²R loss curve fitted to Dell's three published points gives 86.3 % for the 500 W Platinum at the twin's 60 W idle (the engine holds 90 %), so the larger supply saves about 39 kWh a year, not 59, and standby draws about 15 W at the wall, not 7 (estimates) | Intelligence | P2 | Proposed | M | 2026-12-16 | [spec](DCI-369-t160-psu-losses-below-20-percent.md) |
| DCI-370 | Draw what the index cannot see on DellPowerScaleMetadataIQ's IndexPathView: a wedge per cluster filling at its own change rate as the index ages (140, 224 and 56 thousand unseen changes on Amsterdam, Austin and Singapore when the answer comes 28 minutes after its snapshot), an age clock on the index, and the 310-minute first build as a bar Singapore sets | Visual | P2 | Proposed | M | 2026-12-16 | [spec](DCI-370-metadataiq-indexpathview-what-the-index-cannot-see.md) |
| DCI-371 | Draw the six seams on DellPowerProtectOne's PlatformView: a stitch between the two regions each seam joins, closed with a knot on the PowerProtect One map and open with a hand-off mark on the two-product map, so 6 open stitches by the steady step match cfHandoffs | Visual | P2 | Proposed | M | 2026-12-16 | [spec](DCI-371-powerprotect-one-platformview-seam-stitches.md) |
| DCI-372 | Dell Pro 5 Wireless ANC Headset (WL527) twin: a replaceable 750 mAh pack for up to 95 h (7.9 mA against the WL5024's 9.6), and a call-heavy week fades it to 80 % in about 4.6 years, more from age than charging (estimates) | New product | P2 | Proposed | L | 2026-12-16 | [spec](DCI-372-dell-pro-5-wireless-anc-headset-wl527-the-pack-is-a-part.md) |
| DCI-373 | Spread DellPowerProtectOne's weekly fulls across the nights: all on one night is 8.5 h on 16 streams, even bytes still leave 3.1 to 5.9 h nights because one 2.76 TB share runs on one stream, and splitting big jobs brings every night to 2.4 to 2.7 h, a floor set by the largest database (estimates) | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-16 | [spec](DCI-373-powerprotect-one-weekly-fulls-scheduler.md) |
| DCI-374 | Hold the rack or run the survivors in DellPowerEdgeXE9712: holding 72 GPUs through the 92-minute branch repair idles 110.6 GPU-h, and a 64-GPU job on 17 trays wins whenever moving back takes under about 82 minutes (80 GPU-h saved at 15 min) (estimates) | Intelligence | P2 | Proposed | M | 2026-12-16 | [spec](DCI-374-xe9712-hold-the-rack-or-run-the-survivors.md) |
| DCI-375 | A time-remaining figure that holds still in DellXPS14: charge over the draw right now drops from 9.9 to 1.4 h on a compile and climbs to 17.8 h on video, a 30-minute average reads 11.3, 10.1, 7.4 and 10.2 h, so show both and say which answers what (estimates) | Intelligence | P2 | Proposed | M | 2026-12-16 | [spec](DCI-375-xps14-time-remaining-that-holds-still.md) |
| DCI-376 | Draw the chassis wall on DellPowerEdgeXE9680's ChassisView: a fence around the eight GPUs and the NVSwitch that closes at the fuse step, one rail from each GPU to its own NIC lit when the NICs train, nine times thinner than the NVLink spokes (900 against 100 GB/s both ways), and a wall gauge of 7.2 TB/s inside against 0.8 TB/s out | Visual | P2 | Proposed | M | 2026-12-16 | [spec](DCI-376-xe9680-chassisview-the-chassis-wall.md) |
| DCI-377 | Dell Pro Precision 9 T2 (PW9T2260) twin: Xeon 6 at 150 to 250 W on 500, 750 or 1,500 W supplies, where Dell pairs the RTX PRO 6000 only as the 300 W Max-Q because two 600 W cards and a 250 W Xeon come to about 1,590 W against the 1,500 W supply, and two Max-Q cards to about 990 W (estimates) | New product | P2 | Proposed | L | 2026-12-16 | [spec](DCI-377-dell-pro-precision-9-t2-the-supply-picks-the-pair.md) |
| DCI-378 | Choose the delay-restore and the hour for DellPowerSwitchS5448F's leaf upgrade: the best timer balances a blackhole on an unready leaf against waiting on one leaf's 2.4 Tb/s (Dell's 90 s leaves about a 9 % blackhole chance; about 127 s is best at a 3 PM peak and longer at quiet hours), and 4 AM costs about 20,000 times less than 3 PM (estimates) | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-16 | [spec](DCI-378-s5448f-delay-restore-and-upgrade-window.md) |
| DCI-379 | Where DellPowerEdgeT560's evening 28 °C comes from: the idle server alone takes about 4.4 h to the 25.9 °C where its idle sound leaves category 1 and about 14 h to 28 °C, so the trace's two hours need about 370 W more from the building, while a job left running crosses category 1 in about 2.2 h (estimates) | Intelligence | P2 | Proposed | M | 2026-12-16 | [spec](DCI-379-t560-office-after-the-ac-stops.md) |
| DCI-380 | A check that every twin's JSON keys match its frontend types: pydantic's camelizer writes `pLoss5Y` and `meanAmps60S` where PhysicsME5's and PhysicsRackPower's `types.ts` read `pLoss5y` and `meanAmps60s`, so seven fields reach their panels as undefined; `tools/check_wire_keys.py` finds them and fails CI on the next | Other | P2 | Proposed | S | 2026-12-16 | [spec](DCI-380-wire-key-check-camelcase-contract.md) |
| DCI-381 | Draw the warm side and the fill on DellPowerSwitchSN6600's RackView: each branch graded from supply blue to a return colour set by the step's coolant rise (about 0.3 K in standby, 2.1 K with the network OS up, 7.9 K while links train, 9.0 K at full load), a fill front that climbs the supply manifold and walks into the eight branches during the long fill step, and a rise scale on the return manifold (estimates) | Visual | P2 | Proposed | M | 2026-12-17 | [spec](DCI-381-sn6600-rackview-warm-side-and-fill-front.md) |
| DCI-382 | Dell PowerSwitch N2248PX-ON twin: the wall outlet sets the PoE budget. One 1,600 W supply gives 1,274 W of PoE on 200 to 240 V but 624 W on 100 to 120 V, two reach the full 2,160 W only on the high line (1,479 W on the low line), so a 120 V closet on one supply reserves 60 W for just 10 of the 24 Type-3 ports, and losing a supply sheds 886 W by port priority | New product | P2 | Proposed | L | 2026-12-17 | [spec](DCI-382-powerswitch-n2248px-on-the-outlet-sets-the-poe-budget.md) |
| DCI-383 | How warm DellPowerEdgeXE9685L's coolant can be: a thermal chain from supply water to GPU die with the leakage feedback closed, so full clocks hold to about 47 °C supply, a leakage-blind model reads the die 4.3 K cool at 45 °C, the loop multiplies any extra watt by 1.5 near the 88 °C limit, a plate fouled to twice its convection resistance cuts the limit to about 33 °C, and the clock falls to 0.96 at 50 °C and 0.81 at 60 °C (estimates) | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-17 | [spec](DCI-383-xe9685l-how-warm-the-water-can-be.md) |
| DCI-384 | Draw the pair on DellPowerMax's ChassisView: a mirror seam between Node A and Node B with a tick per lit part on each side (all 13 powered steps light both directors alike, computed from the trace), each cache's path to its own vault flash on the vault step, the cache-mirroring link across the InfiniBand fabric from data services on, and 48 drive pips on the DME that light at discovery | Visual | P2 | Proposed | M | 2026-12-17 | [spec](DCI-384-powermax-chassisview-draw-the-pair.md) |
| DCI-385 | Bandwidth per core in DellPowerEdgeR9810: 16 channels at 12,800 MT/s give 1,638.4 GB/s, 8.53 GB/s per core against the R770's 4.76, so the twin's 160-thread workload (409.6 GB/s) loads memory to about 31 % where the R770 runs near 63 %, about 121 against 152 ns loaded latency, and no thread count at the twin's access rate saturates it (estimates) | Intelligence | P2 | Proposed | M | 2026-12-17 | [spec](DCI-385-r9810-bandwidth-per-core-and-loaded-latency.md) |
| DCI-386 | Draw the slice each step consumes on the GPU twin's MatrixPanels: on a compute step, A's columns and B's rows in `[k − r, k)` inside the active tiles get a bracket and a k tag, and the active C tile shows "+= rank-r" with the step's MAC count, so a one-rank CUDA step reads as one outer product and a 16-rank tensor step as sixteen at once | Visual | P2 | Proposed | M | 2026-12-17 | [spec](DCI-386-gpu-matrixpanels-rank-slice.md) |
| DCI-387 | Dell PowerSwitch Z9432F-ON twin: in 1U, the air's direction decides which optics fit. Dell allows 15 W in all 32 QSFP56-DD ports and four 20 W ports only with I/O-to-PSU airflow (reverse airflow takes no high-power optics), so optics alone reach 480 to 500 W of a 1,404 W maximum, and 5.2 Bpps holds line rate only from about 288-byte frames (estimate) | New product | P2 | Proposed | L | 2026-12-17 | [spec](DCI-387-powerswitch-z9432f-on-airflow-sets-the-optics.md) |
| DCI-388 | What the GPU twin's dtype does to the answer: replay the trace's own summation order with rounded arithmetic, so a bf16 accumulator shows 919 of 1,024 C cells wrong at N = 32 (worst 1.3 %) and 4,047 of 4,096 at N = 64 (worst 2.7 %) while fp16 stays exact below 2,048, prove K-tiling alone cannot change the error because C stays live across k-tiles, and show the √K blocking that does (fp16 at K = 4,096: 7.3 % running, 0.034 % blocked; estimates) | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-17 | [spec](DCI-388-gpu-accumulator-precision-and-summation-order.md) |
| DCI-389 | Which breaker opens on a short in PhysicsRackPower: a feed breaker above the PDU's and a loop-impedance fault, so a C16 under a C32 is selective only below 160 A, a short near a 0.35 Ω source draws about 590 A and opens both (the whole phase goes dark), and a D63 feed is what keeps the other servers up (estimates) | Intelligence | P2 | Proposed | M | 2026-12-17 | [spec](DCI-389-rackpower-which-breaker-opens-on-a-short.md) |
| DCI-390 | Hold the GPU twin's C panel to the engine's MAC count: move `cellDepths` into a tested module and check on real engine traces (serial, double-buffered, tensor, rectangular, ragged) that the per-cell depths sum to `macDone` at every cursor, so a schedule that reorders k cannot quietly make the C grid lie | Other | P2 | Proposed | S | 2026-12-17 | [spec](DCI-390-gpu-celldepths-macdone-contract-test.md) |
| DCI-391 | Draw the data path on DellPowerProtect's SiteView: arrows from the workloads through PPDM and the production Data Domain, across the gap to the vault, CyberSense and the clean room, lit only on the step that uses them, a logical-over-stored stack on each Data Domain (500 TB written, 25 TB kept, 20 : 1) and a Retention Lock badge from the `airgap` step on | Visual | P2 | Proposed | M | 2026-12-17 | [spec](DCI-391-powerprotect-siteview-data-path-and-dedupe-stack.md) |
| DCI-392 | Dell PowerSwitch S5224F-ON twin: 24 × 25 GbE down and only four 100 GbE ports up, so 1.5 : 1 alone becomes 3 : 1 once two of the four carry the VLT interconnect; 32 MB of shared buffer is about 0.43 ms per server port, and Dell lists 200 W typical against 455 W maximum | New product | P2 | Proposed | L | 2026-12-17 | [spec](DCI-392-powerswitch-s5224f-on-four-uplinks.md) |
| DCI-393 | Hash polarization in PhysicsFabric: when each spine is reached over a LAG that hashes like ECMP, a flow's spine fixes its member, so only 1 / gcd(S, m) of the wires carry traffic (half of them with 4 spines and 2-member LAGs), an initial-value or XOR seed on a CRC is no cure, and the worst wire carries 8.34 flows instead of 6.00 for 16 elephants per leaf (exact) | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~300k to 600k tokens) | 2026-12-17 | [spec](DCI-393-fabric-hash-polarization-ecmp-over-lag.md) |
| DCI-394 | What protection costs in DellPowerScale: at Dell's recommended +2d:1n four nodes store 6 + 2 (25 % overhead) and six store 10 + 2 (17 %), so 400 → 600 TB raw is 300 → 500 TB usable; the twin's 54 % after the expansion assumes files keep their four-node layout, and re-protecting them frees about 32 TB for a rewrite of about 292 TB (estimates where marked) | Intelligence | P2 | Proposed | M | 2026-12-17 | [spec](DCI-394-powerscale-protection-overhead-by-node-count.md) |
| DCI-395 | How long DellPowerProtect's air gap has to stay open: the twin's one-hour first copy of 25 TB needs about 56 Gb/s, a 10 GbE link takes about 6.2 hours, and the twin's own daily 1 TB of new unique data crosses in about 15 minutes, so the vault is reachable about 1 % of a normal day (estimates) | Intelligence | P2 | Proposed | M | 2026-12-17 | [spec](DCI-395-powerprotect-how-long-the-gap-stays-open.md) |
| DCI-396 | Draw the bytes on DellDataLakehouse's QueryPathView: each source's scan path as wide as the gigabytes it moves (48, 0.32 and 90 GB), a stay-home bar beside each source for what never left (4,752, 19.68 and 0 GB), and the 4,910 GB warehouse copy as a dashed bar that stays empty, so the CSV table's 65 % of the traffic from 1.8 % of the data reads at a glance | Visual | P2 | Proposed | M | 2026-12-17 | [spec](DCI-396-lakehouse-querypathview-pipes-as-wide-as-the-bytes.md) |
| DCI-397 | Dell UltraSharp 27 Monitor (U2724D) in PhysicsDisplay: a QHD 120 Hz IPS Black class on Dell's 23.9 W operating and 85 W maximum, and the contrast the viewer sees, so Dell's 2,000:1 is a dark-room number that 300 lux of room light cuts to about 310:1, where ordinary IPS would show about 270:1 (screen reflectance is an estimate) | New product | P2 | Proposed | L | 2026-12-17 | [spec](DCI-397-ultrasharp-27-u2724d-contrast-is-a-dark-room-number.md) |
| DCI-398 | Where DellDataLakehouse's join happens, and in what order: with no statistics on the CSV table the planner keeps the written order and a 400 M-row intermediate where most-selective-first leaves 5 M; Trino's 100 MB broadcast cap forces both plans to reshuffle the 48 GB orders side (46.2 against 36.7 GB on the wire), and a 2 GB cap cuts it to about 1.8 GB at 1.92 GB of hash table per worker (estimates where marked) | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~300k to 600k tokens) | 2026-12-17 | [spec](DCI-398-lakehouse-join-order-distribution-and-spill.md) |
| DCI-399 | Inherits and specializes in NvidiaOmniverse's resolver: one safety opinion on the robots' class reaches every robot and beats the CAD asset (1.0 over 2.0 m/s) but not a cell's own override (the first robot keeps 1.5 from sim.usda), while a specialized default loses to everything and shows only where nobody else authored | Intelligence | P2 | Proposed | M | 2026-12-17 | [spec](DCI-399-omniverse-inherits-and-specializes-one-rule-for-every-robot.md) |
| DCI-400 | What NvidiaBlueField3's hardware pipeline is worth in host cores: the three data-path tasks the twin prices at 0 cost about 21 host cores at 400 Gb/s of 1,518-byte packets and about 54 of 64 at a simple IMIX mix, and more than the host has at 64-byte packets, because a software data path scales with packets per second (per-core rates are estimates) | Intelligence | P2 | Proposed | M | 2026-12-17 | [spec](DCI-400-bluefield3-what-the-hardware-pipeline-is-worth-in-host-cores.md) |
| DCI-401 | Draw the adapter's budget on DellAlienware's PowerPathView: a fill gauge on the brick (280 of 280 W at full load, with the 27.2 W the pack adds drawn as an amber overflow), every flow as wide as its watts so the jack splits visibly into system, charge and pack, the charge squeezed from 90 to 52.8 W on the 360 W brick, and 220 W of the unrecognized 280 W brick hatched as withheld | Visual | P2 | Proposed | M | 2026-12-17 | [spec](DCI-401-alienware-powerpathview-budget-gauge-and-watt-wide-flows.md) |
| DCI-402 | Dell Pro Dual Monitor Arm (MDA20) twin: a counterbalance, not a shelf. Each arm's 2.2 to 10 kg is a 4.55 : 1 spring range, a monitor holds still only within about ±0.4 kg of the tension setting at mid-height, and two 10 kg monitors at full reach put about 119 N·m on the desk clamp (estimates where marked); the suite's U2724D (4.49 kg) fits, its 39- and 52-inch monitors do not | New product | P2 | Proposed | L | 2026-12-17 | [spec](DCI-402-pro-dual-monitor-arm-mda20-the-spring-sets-the-weight-range.md) |
| DCI-403 | What still reaches the room from DellPowerEdgeXE8812's fanless rack: the trays' air term stays 0, but the rack's power shelves, busbar and warm skin put about 0.5 to 0.9 kW into the room if the shelves are liquid-cooled and 8.6 to 13.9 kW if they are air-cooled, so one unpublished fact decides between about 0.15 % and 4.5 % of facility power (estimates where marked) | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~300k to 500k tokens) | 2026-12-17 | [spec](DCI-403-xe8812-what-still-reaches-the-room.md) |
| DCI-404 | A clock for DellAlienware's battery: on the 280 W brick at full load the m18 R2's 97 Wh pack covers the 27.2 W shortfall for about 2 hours 13 minutes from 85.4 % before the EC stops hybrid power at 20 % and trims processor and graphics by 9.6 %; today a draining step lasts 1.5 times as long as a charging one because percent changes are per step, not per minute | Intelligence | P2 | Proposed | M | 2026-12-17 | [spec](DCI-404-alienware-a-clock-for-the-battery.md) |
| DCI-405 | A mount record on every monitor twin: panel weight without stand, VESA pattern and Dell's source in one shared `twinkit` type, with a repo check that every monitor profile carries one (no monitor twin records either figure today) | Other | P3 | Proposed | S | 2026-12-17 | [spec](DCI-405-monitor-twins-mount-records.md) |
| DCI-406 | A page of its own that draws the PowerEdge R740, R750, R760 and R770 to one scale: the width and length of every part, the gaps between parts, and what moved (supplies 5 mm apart in the R740 and 271 mm in the R770; memory slots 9.2 to 7.5 mm apart), with every figure marked published, standard, measured or estimate | Visual | P2 | Proposed | M | 2026-12-22 | [spec](DCI-406-server-layouts-r740-to-r770.md) |
| DCI-001 | Die thermal network with leakage and throttling | Intelligence | — | Implemented (`8a5be8a`) | XL, **Deep reasoning** (~400k to 800k tokens) | 2026-12-04 | [spec](DCI-001-die-thermal-network.md) |
| DCI-002 | PowerEdge R6715 twin: one socket, 1U, and the second DIMM per channel | New product | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-002-poweredge-r6715-twin.md) |
| DCI-003 | Lane afterglow on the GPU die view | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-04 | [spec](DCI-003-lane-afterglow.md) |
| DCI-004 | Predictive fan and PSU failure in iDRAC | Intelligence | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-004-idrac-predictive-failure.md) |
| DCI-005 | Tile-size and double-buffer autotuner | Intelligence | — | Implemented (`8a5be8a`) | M | 2026-12-04 | [spec](DCI-005-tile-autotuner.md) |
| DCI-006 | PowerScale F910 twin: a denser node that cannot join the old pool | New product | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-006-powerscale-f910-twin.md) |
| DCI-007 | Per-node fill gauges in the PowerScale cluster view | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-04 | [spec](DCI-007-powerscale-node-fill-gauges.md) |
| DCI-009 | AI factory balancer for idle GPUs | Intelligence | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-009-ai-factory-balancer.md) |
| DCI-010 | Air heat field and on-map throttle margins for the R760 thermal map | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-04 | [spec](DCI-010-r760-heat-field.md) |
| DCI-011 | PowerEdge T160 twin: one of everything, so every fault is downtime | New product | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-011-poweredge-t160-twin.md) |
| DCI-012 | Synchronous-training pace model: the slowest GPU sets the step | Intelligence | — | Implemented (`8a5be8a`) | XL, **Deep reasoning** (~300k to 600k tokens) | 2026-12-04 | [spec](DCI-012-sync-training-pace-model.md) |
| DCI-013 | Spinning fans, loaded PSUs and wake rings on the PowerMax chassis view | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-04 | [spec](DCI-013-powermax-live-fans-and-psus.md) |
| DCI-014 | Operand fetch counter on the A and B panels | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-04 | [spec](DCI-014-operand-fetch-counter.md) |
| DCI-015 | Same product, same number: a cross-twin fact consistency check | Other | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-015-cross-twin-fact-check.md) |
| DCI-016 | Draw the roofline in the GPU twin's Counters panel | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-04 | [spec](DCI-016-gpu-roofline-chart.md) |
| DCI-017 | Dell Pro Plus Earbuds (EB525) twin: one pair of ears, eight hosts | New product | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-017-pro-plus-earbuds-twin.md) |
| DCI-018 | A real counterflow heat exchanger for PhysicsCDU, and the lessons re-derived on it | Intelligence | — | Implemented (`8a5be8a`) | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-04 | [spec](DCI-018-cdu-counterflow-heat-exchanger.md) |
| DCI-019 | Shared-memory bank conflicts and the one-column padding fix | Intelligence | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-019-shared-memory-bank-conflicts.md) |
| DCI-020 | Settle the eight NVIDIA traces their own sources undercut | Other | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-020-nvidia-trace-verdicts.md) |
| DCI-021 | Draw the credit ledger on the Quantum-X800 fabric map | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-04 | [spec](DCI-021-quantum-x800-credit-ledger.md) |
| DCI-022 | Dell Pro P 27 Conferencing Monitor (P2726DEB) twin: the call lives in the monitor | New product | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-022-pro-p27-conferencing-monitor-twin.md) |
| DCI-023 | Flash write amplification: why a full array writes slower and wears faster | Intelligence | — | Implemented (`8a5be8a`) | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-04 | [spec](DCI-023-flash-write-amplification.md) |
| DCI-024 | Wave quantization in the GPU twin: when the tiles do not fill the SMs | Intelligence | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-024-gpu-wave-quantization.md) |
| DCI-025 | Golden trace digests: a refactor cannot quietly change a twin's story | Other | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-025-golden-trace-digests.md) |
| DCI-026 | Phasor rose and neutral current in PhysicsRackPower's PhaseMeters | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-04 | [spec](DCI-026-rack-power-phasor-and-neutral.md) |
| DCI-027 | PowerEdge R570 twin: one Xeon 6 socket, and the binding constraint moves | New product | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-027-poweredge-r570-twin.md) |
| DCI-028 | Thermal-cycling fatigue: how a training job's stalls wear the GPU's solder | Intelligence | — | Implemented (`8a5be8a`) | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-04 | [spec](DCI-028-thermal-cycling-fatigue.md) |
| DCI-029 | An L2 cache and tile launch order in the GPU twin | Intelligence | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-029-gpu-l2-tile-order.md) |
| DCI-030 | Units that check themselves: dimensional analysis for the physics engines | Other | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-030-physics-units-check.md) |
| DCI-031 | Coupling gauges on PhysicsAIFactory's FactoryView: the lines carry the numbers | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-04 | [spec](DCI-031-factory-coupling-gauges.md) |
| DCI-032 | PowerEdge R960 twin: four sockets, one memory, and most of it is remote | New product | — | Implemented (`8a5be8a`) | L | 2026-12-04 | [spec](DCI-032-poweredge-r960-twin.md) |
| DCI-034 | What the Triton batch delay actually buys: GPU time per request against p99 | Intelligence | — | Implemented (`8a5be8a`) | M | 2026-12-04 | [spec](DCI-034-triton-batch-delay-frontier.md) |
| DCI-035 | A contrast check for text drawn on the diagrams' own fills | Other | — | Implemented (`15ddf9c5`) | M | 2026-12-04 | [spec](DCI-035-svg-label-contrast-check.md) |
| DCI-036 | Draw PhysicsCDU's heat exchanger as two counterflowing streams | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-05 | [spec](DCI-036-cdu-hx-counterflow-drawing.md) |
| DCI-037 | PowerEdge XE7740 twin: eight 600 W cards or sixteen 75 W ones, in one air-cooled 4U box | New product | — | Implemented (`8a5be8a`) | L | 2026-12-05 | [spec](DCI-037-poweredge-xe7740-twin.md) |
| DCI-038 | DCQCN and PFC: a fluid model that says when incast pauses the fabric | Intelligence | — | Implemented (`8a5be8a`) | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-05 | [spec](DCI-038-dcqcn-pfc-incast-model.md) |
| DCI-039 | NIM's KV cache from tokens: how much shorter "a shorter context" is | Intelligence | — | Implemented (`8a5be8a`) | M | 2026-12-05 | [spec](DCI-039-nim-kv-cache-context-fit.md) |
| DCI-040 | Pipeline-parallel training step on two dies: microbatches, the bubble and the slow stage | Intelligence | — | Implemented (`8a5be8a`) | L | 2026-12-05 | [spec](DCI-040-gpu-pipeline-parallel-mlp.md) |
| DCI-041 | Draw the two busbars' copper to scale in NvidiaKyber800VDC's PathView | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-05 | [spec](DCI-041-kyber-busbar-cross-section.md) |
| DCI-042 | PowerEdge R6725 twin: two 500 W processors in 1U, and the processor decides whether the box needs liquid | New product | — | Implemented (`8a5be8a`) | L | 2026-12-05 | [spec](DCI-042-poweredge-r6725-twin.md) |
| DCI-043 | Energy storage on the 800 V bus: a training job's power swing, and how much capacitor, supercapacitor and battery keeps it off the grid | Intelligence | — | Implemented (`8a5be8a`) | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-05 | [spec](DCI-043-dc-bus-storage-power-swing.md) |
| DCI-044 | Fused attention in the GPU twin: the score matrix that never leaves the chip, and when that saves traffic | Intelligence | — | Implemented (`8a5be8a`) | L | 2026-12-05 | [spec](DCI-044-gpu-fused-attention.md) |
| DCI-045 | Speculative decoding in the GPU twin: a draft model buys tokens with idle arithmetic | Intelligence | — | Implemented (`8a5be8a`) | L | 2026-12-05 | [spec](DCI-045-gpu-speculative-decoding.md) |
| DCI-046 | Draw the rebuild's reads on PhysicsME5's ArrayView: RAID 6 reads every drive, RAID 10 reads one | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-05 | [spec](DCI-046-me5-rebuild-read-fan-in.md) |
| DCI-047 | PowerScale H710 and A310 twin: the same sixty disks, half the processor, and the file keeps its path | New product | — | Implemented (`8a5be8a`) | L | 2026-12-05 | [spec](DCI-047-powerscale-h710-a310-twin.md) |
| DCI-048 | ECMP collisions from first principles: the fabric's three imbalance guesses become balls in bins | Intelligence | — | Implemented (`8a5be8a`) | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-05 | [spec](DCI-048-ecmp-collisions-from-first-principles.md) |
| DCI-049 | A MIG placement planner: which tenant mixes fit, and the request order that strands a GPU | Intelligence | — | Implemented (`8a5be8a`) | M | 2026-12-05 | [spec](DCI-049-mig-placement-planner.md) |
| DCI-050 | Which lessons hinge on a guess: a sensitivity sweep over every estimated constant | Other | — | Implemented (`8a5be8a`) | L | 2026-12-05 | [spec](DCI-050-estimate-sensitivity-sweep.md) |
| DCI-051 | Draw today's bytes through PhysicsDataDomain's PipelineView: the stream narrows where dedupe and compression remove it | Visual | — | Implemented (`8a5be8a`) | M | 2026-12-05 | [spec](DCI-051-datadomain-pipeline-byte-stream.md) |
| DCI-052 | PowerProtect Data Domain DD6410 in PhysicsDataDomain: the licence fills before the disks do | New product | — | Implemented (`8a5be8a`) | M | 2026-12-05 | [spec](DCI-052-powerprotect-dd6410-appliance.md) |
| DCI-053 | The fingerprint index from first principles: summary vector, locality cache and fragmentation replace PhysicsDataDomain's ingest knee | Intelligence | — | Implemented (`8a5be8a`) | XL, **Deep reasoning** (~400k to 700k tokens) | 2026-12-05 | [spec](DCI-053-datadomain-fingerprint-index-model.md) |
| DCI-054 | Who pays for PhysicsMX7000's fans: the shared fan watts billed to the sleds that caused them | Intelligence | — | Implemented (`8a5be8a`) | M | 2026-12-05 | [spec](DCI-054-mx7000-fan-bill-per-sled.md) |
| DCI-055 | Keep or replace: the carbon break-even for swapping a working laptop for a more efficient one, in PhysicsLifecycle | Intelligence | — | Implemented (`8a5be8a`) | M | 2026-12-05 | [spec](DCI-055-lifecycle-carbon-replacement-breakeven.md) |

Rows are in build order: items waiting to be built or finished first,
highest priority first (within a priority, Approved and In progress items
ahead of the Proposed ones), then the 53 Implemented items in ID order (52
from John's `8a5be8a`, and DCI-035 from his `15ddf9c5`). 406 items in all:
53 Implemented, 91 In progress (DCI-008, DCI-033 and the 89 items
`15ddf9c5` partly built; see the status note of 2026-12-12), 206
Approved and 56 Proposed (DCI-351 to DCI-406, waiting on John). Nothing is
Suspended or Declined.

## Next to build

The catalog's first 55 items are built on `add-ai-factory-twins`; build the
rest the same way, from that branch.

John approved every item then marked Proposed on 2026-12-09, again
(DCI-161 to DCI-200) on 2026-12-10, again (DCI-201 to DCI-230) on
2026-12-11, again (DCI-231 to DCI-245) on 2026-12-12, again
(DCI-246 to DCI-275) on 2026-12-13, and again (DCI-276 to DCI-350) on
2026-12-15. His `15ddf9c5` (2026-12-11, "WIP: new improvbements") then
partly built 89 of them, but the commit adds no files: every new module,
component and test it imports is missing from it, and the 16 new twins it
registers have no directory. So the first step for every In progress item
below is the same: **commit the missing files named in its line** (DCI-234
turns that into a check). After that, finish DCI-106, 109, 110, 107 and 108
first, then the rest in this order. DCI-234 is the only new P1 and can be
built at once.

- **DCI-106 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/linkGlyphs.ts (imported but not in the commit), then check what is left of the original step: add `gray_link_key` and emit `gray_link` and `link_queue_mult` from PhysicsFabric's engine with the three tests and `latencyUs` unchanged, write `linkGlyphs.ts` with its Vitest cases, then draw the beads, the hatched FEC link and the flow ticks in `FabricView`.
- **DCI-109 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/linkphy.py (imported but not in the commit), then check what is left of the original step: write `linkphy.drain_margin` with the six-row table pinned, then the `drain-gray` and `undrain-gray` events and `drain_advice` in PhysicsFabric, checked on `allreduce` (worst link to about 91.5 %) and `steady`.
- **DCI-110 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/restrictions.py (imported but not in the commit), then check what is left of the original step: write `twinkit/restrictions.py` and the three test helpers with negative tests, re-read the R6725 manual's Tables 27 to 29 for per-class altitude slopes, then wrap R6725's `MATRIX` behind its unchanged `verdict()`.
- **DCI-107 (In progress, partly in `15ddf9c5`):** commit the missing xr7620_rules.py (imported but not in the commit), then check what is left of the original step: re-read the XR7620 technical guide's Tables 49 and 55 from the PDF and each GPU's datasheet limit, then write `xr7620_rules.py` with the six-row ceiling table pinned (on DCI-110's type if it has landed) before the platform, card and optics fields in PhysicsXR.
- **DCI-108 (In progress, partly in `15ddf9c5`):** commit the missing ridethrough.py and spec_ride_through.md (imported but not in the commit), then check what is left of the original step: write `PhysicsCDU/spec_ride_through.md` with the corrected closed form, the Jensen proof and the three tables re-computed by `tools/cdu_ridethrough_tables.py`, find a chiller datasheet's restart time, then the `chiller-trip` and `utility-loss` events behind no change to existing traces.
- **DCI-056 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/shelf.ts (shelfSlots) (imported but not in the commit), then check what is left of the original step: emit `repo_shelf`, `vault_shelf` and `next_sync_in_h` from the lists PhysicsResilience's engine already keeps, with the four count and age invariants, then draw the shelves and the gate in `ResilienceView`.
- **DCI-061 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/scenes.ts (zonePeaks, pickDriven) and its tests (imported but not in the commit), then check what is left of the original step: write `PhysicsDisplay/frontend/src/scenes.ts` (four scenes, `zonePeaks()`, the monotone `pickDriven()`) with its Vitest cases, then paint the picture and halo layers in `MonitorView`.
- **DCI-066 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/nodeTiles.ts and its tests (imported but not in the commit), then check what is left of the original step: write `PhysicsFleet/frontend/src/nodeTiles.ts` with its four Vitest cases, then draw the tiles, stripe, dots and exposure bracket inside `FleetView`'s `nodes` region.
- **DCI-071 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/filterGrain.ts (imported but not in the commit), then check what is left of the original step: add `fan_power_clean_w` and `fan_ceiling` to PhysicsXR's `SimState` with the worked check pinned, then draw the grain, the saving label and the fan split bars in `ThermalChassisView`.
- **DCI-076 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/ribbons.ts, its test and the fan_bill fixture (imported but not in the commit), then check what is left of the original step: lift `billMode` into `App`, write `PhysicsMX7000/frontend/src/ribbons.ts` with its four Vitest cases, then draw the ribbons, need ticks and PSU load bars in `ChassisView`.
- **DCI-081 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/pipeLayout.ts and its test (imported but not in the commit), then check what is left of the original step: write `PhysicsData/frontend/src/pipeLayout.ts` with its four Vitest cases on the `find-the-bottleneck` frames, then draw the pipes, piles, crown and Little's-law caption in `DataView`.
- **DCI-086 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/kneeLayout.ts (imported but not in the commit), then check what is left of the original step: emit `service_ms`, `queue_factor`, `rebuild_factor`, `added_ms` and `rho_clamp` from PhysicsStorage's engine with the latency identity test, then write `kneeLayout.ts` with its four Vitest cases and draw the knee band in `ProductView`.
- **DCI-091 (In progress, partly in `15ddf9c5`):** commit the missing frontend ledgerBlocks.ts and regionPaint.ts (imported but not in the commit), then check what is left of the original step: write `PhysicsLifecycle/frontend/src/ledgerBlocks.ts` with its sum-invariant Vitest cases on both laptop presets, then draw the ledger bar in `LifecycleView`'s `ledger` region and the crisis strip in `device`.
- **DCI-096 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/seatGlyphs.ts (imported but not in the commit), then check what is left of the original step: emit `seat_inlet_c` and `seat_headroom_c` from PhysicsCompute's engine with the per-tick identity tests, write `seatGlyphs.ts` with its four `positional` Vitest cases, then draw the staircase, ticks and clock notches in `SystemView`; ask John whether GPU 5's "early seat" text or the engine's preheat order is right.
- **DCI-101 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/powerGlyphs.ts (imported but not in the commit), then check what is left of the original step: emit `boost_left_s` from PhysicsClient's engine with its two invariants, write `powerGlyphs.ts` on `ledgerflow/layout.ts` with its Vitest cases on the `undersized-charger` and `three-engines` frames, then draw the supply bar, engine watts and boost bar in `DeviceView`.
- **DCI-111 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/ghostLayout.ts (imported but not in the commit), then check what is left of the original step: add `cf_ghosts` and `unverified_mates` to the Vera Rubin engine with the ghost-count identity test and the golden note, write `ghostLayout.ts` with its Vitest cases, then draw the ghosts, mate states and legend chip in `TrayView`.
- **DCI-116 (In progress, partly in `15ddf9c5`):** commit the missing controllerGlyphs.ts, the backend change and tests (imported but not in the commit), then check what is left of the original step: write `DellPERC13/frontend/src/controllerGlyphs.ts` (`packGauge`, `ledgerSegments`) with its four Vitest cases on the engine's trace, then draw the joule gauge with the 384 J arming and 307 J save ticks, the save stroke and the write ledger in `ControllerView`.
- **DCI-121 (In progress, partly in `15ddf9c5`):** commit the missing frontend chunkPips.ts and ChunkOverlay.tsx (imported but not in the commit), then check what is left of the original step: emit `sample_chunk` (mirror nodes, fragment nodes, moved-from) from DellObjectScale's engine with its three placement tests, write `chunkPips.ts` with its four Vitest cases on steps 1, 4 and 9, then draw the pips, rings, hollow nodes and rebalance arcs through `ObjectPathView`'s `overlay`.
- **DCI-126 (In progress, partly in `15ddf9c5`):** commit the missing frontend portTicks.ts (imported but not in the commit), then check what is left of the original step: add `failed_osa`, `dark_ports` and `crossed_ports` to the Quantum-X Photonics engine with the three invariants, write `portTicks.ts` with its Vitest cases, then draw the ticks, ELS slots, the hatched OSA, the pluggable bracket and the loss bars in `LightpathView`.
- **DCI-131 (In progress, partly in `15ddf9c5`):** commit the missing sliceCells.ts and the backend change with tests (imported but not in the commit), then check what is left of the original step: write `NvidiaMIG/frontend/src/sliceCells.ts` (`cellsFor`, `idleUnits`, `queueBar`) with Vitest cases on the `running`, `saturate` and `fault` states (210 idle, 300 queued), then pass the demand and delivery arrays from `App` and draw the cells, hatching, queue wall and time-slicing outline in `GpuView`.
- **DCI-136 (In progress, partly in `15ddf9c5`):** commit the missing ringArcs.ts, TimeRing.tsx and its test (imported but not in the commit), then check what is left of the original step: write `NvidiaGeForceNOW/frontend/src/ringArcs.ts` (`ringScale`, `ringArcs`, `queueArc`, `slackTick`, `pointAt`) with Vitest cases on the trace fixture (photon arcs 1,000 / 10,000 / 7,000 / 3,000 / 13,500 / 3,000 / 5,000 µs, degrade at 3.03 laps), add `localLedgerUs` to `Arithmetic`, then draw the ring, hatch, tick, dot and tally in `LoopView`.
- **DCI-141 (In progress, partly in `15ddf9c5`):** commit the missing kitGlyphs.ts and the backend anatomy change (imported but not in the commit), then check what is left of the original step: write `NvidiaJetsonOrinNanoSuper/frontend/src/kitGlyphs.ts` (`clockBars`, `wattBucket`) with Vitest cases (the 25 W row's CPU bar shorter than the 15 W row's; step 5 bucket 3.5 / 14.0 / 3.5 / 3.0 W with 1.0 W headroom), then draw the bars in the mode rows and the bucket beside the module in `KitView`, with no change when no state is passed.
- **DCI-146 (In progress, partly in `15ddf9c5`):** commit the missing rackGlyphs.ts and its test (imported but not in the commit), then check what is left of the original step: write `DellPowerEdgeXE9712/frontend/src/rackGlyphs.ts` (`branchRungs`, `gpuPips`, `domainSeal`) with Vitest cases on nominal steps 3 and 6 and coolant-fault steps 3 and 12 (12 lit drawn pips, t3's rung faulted, seal at 0), then add the optional `state` prop and draw the ladder, pips and seal in `RackView` with no change when no state is passed.
- **DCI-151 (In progress, partly in `15ddf9c5`):** commit the missing threadLayout.ts and its Vitest (imported but not in the commit), then check what is left of the original step: write `DellPowerRack/frontend/src/threadLayout.ts` (`threadPath`, `rackLedger`) with Vitest cases on steps 0, 1 and 7 (20/36/14 at factory, 3/3/2 on site) and the synthetic on-site internal id, then add the `validated` prop and draw the threads, seals and ledger chips in `RackView` with no backend change.
- **DCI-156 (In progress, partly in `15ddf9c5`):** commit the missing nodeGlyphs.ts and its Vitest (imported but not in the commit), then check what is left of the original step: write `DellPowerEdgeXE9780/frontend/src/nodeGlyphs.ts` (`lanes`, `streaks`, `bankBar`) with Vitest cases on the trace fixture (eight lanes ending at ports with no slot hop; streaks 0, 0, 2, 3, 4, 4, 4, 6 per fan; bank 0.4375 at step 4 and 0.6771 at step 7), then add the optional `state` prop and draw the lanes, streaks and bank bar in `NodeView` with no change when no state is passed.
- **DCI-160 (In progress, partly in `15ddf9c5`):** commit the missing chassisGlyphs.ts and its Vitest (imported but not in the commit), then check what is left of the original step: add `data_on_elite_pct` (0, 66 at step 6 by the trace clock, 100 from step 7) and `serving_front_end` to DellPowerStoreElite's engine with their tests and a one-commit digest update, write `chassisGlyphs.ts` with Vitest cases (floor 0.92 and 0.98 at steps 6 and 7), then draw the bay fills, host arrows and floor strip in `ChassisView`.
- **DCI-033 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/linkphy.py (the app copy was deleted) and docs/spec_linkphy.md (imported but not in the commit), then check what is left of the original step: move `PhysicsFabric/backend/app/linkphy.py` into `twinkit`, then drive `DellPowerSwitchSN6000`'s symbol-error counts from margins with its hero number re-checked.
- **DCI-161 (Approved):** add `leaf_versions` to DellPowerSwitchS5448F's engine with its identity test and a `delayRestoreSeconds` anatomy stat, write `fabricGlyphs.ts` (`memberPips`, `restoreClock`, `versionBadges`, `capacityBar`) with Vitest cases on the trace (pips 2,2,2,1,1,1,1,2,2 on steps 4 to 12; ring 90 s at step 9, 0 s at step 10), then draw the four layers in `FabricView`.
- **DCI-166 (Approved):** write `DellPowerEdgeXE9785L/backend/app/patterns.py` with the four link-use patterns (the seven directed rings found by a seeded search and pinned), then the picker and the `linkUse` prop on `NodeView` with today's SVG byte-identical when no pattern is picked.
- **DCI-171 (Approved):** write `NvidiaDRIVEHyperion/frontend/src/authorityGlyphs.ts` (`chapters`, `holdStrip`, `shadowBar`) with Vitest cases on the trace (holders nobody, nobody, A, A, held, B, B, B; 3.0 m at 90 km/h and 120 ms; 5.0 m on the double fault), then add the optional `ledger` prop and draw the ribbon, hold strip and shadow track in `VehicleView` with today's SVG unchanged when no trace is passed.
- **DCI-176 (Approved):** dump `repair_ledger` for every region as a fixture, write `DellProPrecision5/frontend/src/ledgerGlyphs.ts` (`retireSet`, `attachMarks`, `memoryBars`, `lensTag`) with Vitest cases (any soldered part: 5 parts and the mainboard; `lpcamm2` alone; installed 64 / usable 0 during `fit` to `train`), then the `lens` and `upgrade` props on `BoardView` with today's SVG unchanged when neither is passed.
- **DCI-181 (Approved):** write `DellAlienwareArea51/frontend/src/airGlyphs.ts` (`bankArrows`, `exitArrows`, `pressureColumn`, `squareLaw`, `seamTicks`, `layoutBalance`) with Vitest cases on the trace (peak 132 / 84 / 72 in, 230 / 58 out, 5.8 Pa; `flipped` at -0.1 Pa with 40 CFM unfiltered), then the optional props and the layout chips on `TowerView` with today's SVG unchanged when none is passed.
- **DCI-060 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/ask_numbers.py (ground_answer) and its tests (imported but not in the commit), then check what is left of the original step: keep each step's figures in `AskContext` with the prompt bytes unchanged, then the classifier with the four-sentence `DellIR7000` fixture.
- **DCI-064 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/fancontrol.py, which PhysicsClient's engine imports (the fan-noise code itself is in), then check what is left of the original step: cite a fan-law source for `K`, then write `fan_noise_dba()` in PhysicsClient with the 15.05 dB-per-halving test.
- **DCI-065 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/hotSpare.ts, imported by three components, then check what is left of the original step: confirm the R760's own hot-spare thresholds on dell.com, then add `psu_mode` and the `spare_awake` state with the table pinned.
- **DCI-069 (In progress, partly in `15ddf9c5`):** commit the missing app/planner.py and PlanPanel.tsx (imported but not in the commit), then check what is left of the original step: write `PhysicsRackPower/backend/app/planner.py` and pin the LOPSIDED and HEAVY_PHASE frontiers, checked against the engine's `neutralAmps`.
- **DCI-070 (In progress, partly in `15ddf9c5`):** commit the missing app/tail.py, frontend tail.ts and TailPanel.tsx (imported but not in the commit), then check what is left of the original step: write `PhysicsStorage/backend/app/tail.py` with the M/M/1 exactness test and the seeded M/D/1 table, behind `queue_tail = "fixed"` by default.
- **DCI-074 (In progress, partly in `15ddf9c5`):** commit the missing app/spares.py, app/lesson.py, SparesPanel.tsx and tests (imported but not in the commit), then check what is left of the original step: cite fan, PSU and drive failure rates and the bearing-life rules, then write `PhysicsXR/backend/app/spares.py` with the worked table pinned.
- **DCI-075 (In progress, partly in `15ddf9c5`):** commit the missing twin-ui src/csv.ts, components/runtools and tools/export_unit_suffixes.py (imported but not in the commit), then check what is left of the original step: write `tools/export_unit_suffixes.py` and its staleness test, then `traceToCsv` in `packages/twin-ui` with its Vitest cases.
- **DCI-080 (In progress, partly in `15ddf9c5`):** commit the missing twin-ui src/shareLink.ts and components/runtools (imported but not in the commit), then check what is left of the original step: write `packages/twin-ui/src/shareLink.ts` with its size caps and Vitest cases, then the `ShareButton` and `#run=` handling in PhysicsMX7000 and PhysicsCDU.
- **DCI-084 (In progress, partly in `15ddf9c5`):** commit the missing app/dvfs.py (imported but not in the commit), then check what is left of the original step: move `clock_fraction` and `step_time` into `twinkit/dvfs.py`, then cap PhysicsAIFactory through the clock with the `warm-day` check (φ 0.9742) pinned and `cap_mode = "utilization"` keeping today's trace.
- **DCI-085 (In progress, partly in `15ddf9c5`):** commit the missing frontend forecastRange.ts and ForecastTile.tsx (imported but not in the commit), then check what is left of the original step: add the 24-hour check fit, range and status to PhysicsData's forecast, and restart the window on `expand-capacity`; confirm with John that the 999-day week is not deliberate before the digest changes.
- **DCI-090 (In progress, partly in `15ddf9c5`):** commit the missing app/restore.py, frontend restore.ts and RestoreStrip.tsx (imported but not in the commit), then check what is left of the original step: write `PhysicsResilience/backend/app/restore.py` (w/p order, largest-first, shared pipe, brute force up to 8 systems) with the four-row table pinned, then wire `attempt-restore` behind `systems = None`.
- **DCI-095 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/upsGlyph.ts and UpsDrawings.tsx (imported but not in the commit), then check what is left of the original step: write `PhysicsRackPower/frontend/src/upsGlyph.ts` with the `old-batteries` countdown test (13.9 and 10.6 min, both zero at 10.6), then draw the pack and the countdown in `UpsPanel`.
- **DCI-100 (In progress, partly in `15ddf9c5`):** commit the missing tests/test_claims.py and tools/claim_lint.py (imported but not in the commit), then check what is left of the original step: add `Claim` and `assert_claims` to `twinkit/testing.py` with toy-engine tests and `tools/claim_lint.py`, then attach PhysicsCompute's and PhysicsMX7000's claims and let the GPU 5 failure drive a reviewed fix.
- **DCI-104 (In progress, partly in `15ddf9c5`):** commit the missing checkpointing.py, checkpoint_day.py and CheckpointPanel.tsx (imported but not in the commit), then check what is left of the original step: add `CHECKPOINT_WRITE_MINUTES` and `M_b` as estimated constants, write `young_interval` and `waste_rate` with the table pinned, then `checkpoint_policy = "young"` in NvidiaRunAI with the `checkpointing` ledger term and today's trace unchanged under `fixed`.
- **DCI-105 (In progress, partly in `15ddf9c5`):** commit the missing frontend/src/feel.ts (imported but not in the commit), then check what is left of the original step: read IEC 62368-1's touch-temperature table, ISO 13732-1 and each preset product's shell material on Dell's pages, then `contact_temp_c` and `skin_cap_mode = "contact"` in PhysicsClient behind the surface default.
- **DCI-115 (In progress, partly in `15ddf9c5`):** commit the missing styles/motion.css and e2e/reduced_motion.check.mjs (imported but not in the commit), then check what is left of the original step: write `packages/twin-ui/src/styles/motion.css` with the reduced-motion outline, run the refusing codemod over the 118 `styles.css` copies, then add `e2e/reduced_motion.check.mjs` with its normal-motion counter-check.
- **DCI-120 (In progress, partly in `15ddf9c5`):** commit the missing acoustics.py and ListenerCard.tsx (imported but not in the commit), then check what is left of the original step: re-read the T560 guide's acoustics table and notes (Basic operating and both Hilltop cells disagree with the 1 m free-field check), cite the room equation, then write `twinkit/acoustics.py` with its tests and add the listener block to T560 behind unchanged defaults.
- **DCI-124 (In progress, partly in `15ddf9c5`):** commit the missing rebalance.py, RebalancePanel.tsx and rebalanceChart.ts (imported but not in the commit), then check what is left of the original step: write `DellObjectScale/backend/app/rebalance.py` (320 TB, 22.2 h at an illustrative 500 MB/s per node, exposure 15/16, 8/9 and 1/2) with the seeded 2,000-chunk check, then the three rebalance fields and the use-case card.
- **DCI-125 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/fluids.py, which five other twins also import, then check what is left of the original step: read Dow's full DOWFROST engineering guide for more rows and viscosity, write `twinkit/fluids.py` and `tools/fluid_audit.py` with their tests, then move the five engines one per commit and recalibrate PhysicsCDU's UA₀.
- **DCI-129 (In progress, partly in `15ddf9c5`):** commit the missing maintenance.py (imported but not in the commit), then check what is left of the original step: read Broadcom's vSAN 8 ESA pages for adaptive RAID-5, the 24-hour re-layout and the slack reserves, then write `DellVxRail/backend/app/maintenance.py` with the drain-line table pinned and the `maintenance` and `too-full` scenarios.
- **DCI-130 (In progress, partly in `15ddf9c5`):** commit the missing availability.py, resiliency.py, constants.py and ResiliencyPanel.tsx (imported but not in the commit), then check what is left of the original step: look for published pluggable, laser and co-packaged engine failure rates, then write `NvidiaQuantumXPhotonics/backend/app/availability.py` on the engine's count functions with the break-even table pinned and the `resiliency` step.
- **DCI-134 (In progress, partly in `15ddf9c5`):** commit the missing repartition.py, repartition_view.py and RepartitionPanel.tsx (imported but not in the commit), then check what is left of the original step: write `NvidiaMIG/backend/app/repartition.py` (`affected`, `delivered`, `options`, `advice`) with the option table pinned (A: +78, 322·T_d, round trip 6.05 T_d; B: +72, 368·T_d) and "wait" at a 10-minute drain and 30-minute backlog, then the `PlanPanel` table with a drain-time slider.
- **DCI-135 (In progress, partly in `15ddf9c5`):** commit the missing writeburst.py and WriteBurstLab.tsx (imported but not in the commit), then check what is left of the original step: look for Dell's NVRAM capacity and ingest figures in the PowerStore spec sheet, H18149 and H18157, then write `DellPowerStore/backend/app/writeburst.py` with the closed forms checked against an integrator and the three-row table pinned, and the write-burst lab with its degraded-node case.
- **DCI-139 (In progress, partly in `15ddf9c5`):** commit the missing buffer.py, bufferreport.py and BufferPanel.tsx (imported but not in the commit), then check what is left of the original step: write `PhysicsFabric/backend/app/buffer.py` (`shared_pool`, `static_xoff`, `dt_steady`, `dt_xoff`, `first_pause`, `victim_xoff`) with the α table pinned (static 9 senders, α = 1 24) and the S > P − 1/α property test, then the `buffer_policy` setting, the `dt-incast` preset and MODEL.md §2.5.
- **DCI-140 (In progress, partly in `15ddf9c5`):** commit the missing jitter.py (imported but not in the commit), then check what is left of the original step: write `NvidiaGeForceNOW/backend/app/jitter.py` (`late_probability`, `slack_for`, `expected_late`, `adaptive_slack`) with the four-row table and the 0.182 / 0.824 degrade terms pinned, then the `path` input with the default trace unchanged and the 68,167 µs `wifi-busy` round trip.
- **DCI-144 (In progress, partly in `15ddf9c5`):** commit the missing holdover.py and scenarios.py (imported but not in the commit), then check what is left of the original step: confirm the 1.5 µs budget from ITU-T G.8271 and 3GPP, write `DellPowerEdgeXR8720t/backend/app/holdover.py` with the five-row table pinned, then add the `timing-loss` scenario with `time_error_ns` and `holdover_left_s`.
- **DCI-145 (In progress, partly in `15ddf9c5`):** commit the missing split.py and SplitChoice.tsx (imported but not in the commit), then check what is left of the original step: add `tensor_seconds_per_token`, `break_even_crossing_s` and `layer_split_throughput` to DellProMaxGB10's engine with 13.5, 25.8, 7.6, 199 µs and 26.9 pinned, then the `split-choice` scenario.
- **DCI-149 (In progress, partly in `15ddf9c5`):** commit the missing app/heartbeat.py and WindowPanel.tsx (imported but not in the commit), then check what is left of the original step: read ISO 13855 for the distance formula and `K`, and ISO 13849-1 or IEC 61508 on watchdog credit, then write `NvidiaIGX/backend/app/heartbeat.py` with the six-row table pinned (5 ms × 4 at q = 10⁻³, 34.5 ms for 2 ms pauses) and the `WindowPanel` behind `window_mode = "fixed"`.
- **DCI-150 (In progress, partly in `15ddf9c5`):** commit the missing app/windows.py, PlanPanel.tsx and the window tests (imported but not in the commit), then check what is left of the original step: read the OME 4.8 user's guide on update-job concurrency, then write `DellOpenManageEnterprise/backend/app/windows.py` with today's 52 minutes, the 105/87 toy and the seeded 48-server table pinned, the 4/3 LPT property test and `down_allowed(2, 0.5) == 0`, then `/api/plan` and the `PlanPanel`.
- **DCI-154 (In progress, partly in `15ddf9c5`):** commit the missing placement.py and PlacementPanel.tsx (imported but not in the commit), then check what is left of the original step: write `DellProMaxGB300/backend/app/placement.py` (`place`, `decode_tps`, `model_items`) with the brute-force optimality test, zero context reproducing 12.0 / 3.0 GB and 64 tokens/s, and the context table pinned (128k: 52.3 against 14.4 tokens/s), then the `long-context` scenario and the stacked fills in `DeskView`.
- **DCI-155 (In progress, partly in `15ddf9c5`):** commit the missing app/window.py, app/scenarios.py and BlindWindowPanel.tsx (imported but not in the commit), then check what is left of the original step: re-read Dell's Trusted Device documentation for allowed intervals, whether the boot assessment verifies the BIOS and any retry after code 13, then write `DellSafeBIOS/backend/app/window.py` with the closed forms checked against the seeded table (12, 8.83, 22.29 h) and the `offline-laptop` scenario and `BlindWindowPanel`.
- **DCI-159 (In progress, partly in `15ddf9c5`):** commit the missing app/recable.py (plan_from_links) and its permutation tests (imported but not in the commit), then check what is left of the original step: write `DellSmartFabricManager/backend/app/recable.py` (`misplacement` from the reading, `decompose`, `plan`, `exposure`, brute-force start choice) with the trace's 2-cycle, the synthetic 3-cycle (start `l3-s1`), a chain case and the 40,320-permutation property test, then attach `plan` to the `recable` step and the table in `FabricTables`.
- **DCI-059 (In progress, partly in `15ddf9c5`):** commit the missing tourAnswers.ts and Learn/itemstats.js (imported but not in the commit), then check what is left of the original step: write `tourAnswers.ts` (first answer wins, question hash) with its Vitest cases, then the progress-file field.
- **DCI-079 (In progress, partly in `15ddf9c5`):** commit the missing app/economizer.py, climate_bins.json, tools/make_climate_bins.py and YearCard.tsx (imported but not in the commit), then check what is left of the original step: pick the weather dataset and stations, write `tools/make_climate_bins.py`, then `PhysicsCDU/backend/app/economizer.py` with the synthetic table pinned.
- **DCI-089 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/durability.py (the ADAPT MTTDL) (imported but not in the commit), then check what is left of the original step: re-read Dell's H19551 ADAPT rules live, then add `raid_level = "adapt"` to `capacity_ledger()` and the rebuild rate (n−1)·b/(k+1) with the capacity and rebuild tables pinned.
- **DCI-094 (In progress, partly in `15ddf9c5`):** commit the missing app/readcache.py (imported but not in the commit), then check what is left of the original step: read the ME5 guide's virtual-storage pages for the page size and promotion rule, then write `PhysicsME5/backend/app/readcache.py` with Che checked against a seeded LRU simulation, behind `read_cache_tb = 0`.
- **DCI-099 (In progress, partly in `15ddf9c5`):** commit the missing app/detect.py and tools/make_detector_tables.py (imported but not in the commit), then check what is left of the original step: write `tools/make_detector_tables.py` (seeded ARL₀ and detection-time tables), then `PhysicsData/backend/app/detect.py` with the noise and false-alarm tests, behind `noise_mode = "timetable"`.
- **DCI-114 (In progress, partly in `15ddf9c5`):** commit the missing protection.py, ProtectionPanel.tsx and a backend test (imported but not in the commit), then check what is left of the original step: re-read the PowerFlex 5.x technical overview for any rebuild-read statement, write `DellPowerFlex/backend/app/protection.py` with the table pinned, then the `scheme` and `nodes` parameters with today's six-node digest unchanged.
- **DCI-119 (In progress, partly in `15ddf9c5`):** commit the missing generate.py and GeneratePage.tsx (imported but not in the commit), then check what is left of the original step: re-read the TensorRT-LLM backend's batching pages, write `NvidiaTriton/backend/app/generate.py` (step model, run-to-completion and in-flight schedulers, KV admission) with the occupancy and seeded tables pinned, then the `generate` workload and slot strip with today's digest unchanged.
- **DCI-057:** re-read the HS5610 product page live (PCIe, PSUs, dimensions), its thermal restrictions page and the Open Server Manager guide, then scaffold with `scripts/new_twin.py`.
- **DCI-062 (In progress, partly in `15ddf9c5`):** commit the missing app/link.py (link_budget, inputs_for) (imported but not in the commit), then check what is left of the original step: re-read the U4025QW page and user's guide live to confirm the summarised figures, the backlight type and any DSC statement, then add the `u40_*` constants and per-class hub limits.
- **DCI-067:** read the R670 manual's system board, backplane and riser pages for the lane and socket map, then scaffold from `DellPowerEdgeR570`.
- **DCI-072:** re-read the RA02260 page live (US or UK), its owner's manual and Intel's 236V page for the figures the spec lists as unread, then scaffold `DellProRugged12Tablet`.
- **DCI-077:** re-read the FCM2250 page and owner's manual live (adapter per GPU, cooling, power limits) and Intel's and NVIDIA's pages for the chip powers, then scaffold `DellProMaxMicro` from `DellPro5Micro`.
- **DCI-082:** read the R470 technical guide's last 19,050 characters and the service manual's thermal tables for the missing cage rows, then scaffold `DellPowerEdgeR470` from `DellPowerEdgeR570` with the rule engine first.
- **DCI-087 (In progress, partly in `15ddf9c5`):** commit the missing app/tail.py, which PhysicsStorage's engine imports (the QLC code itself is in), then check what is left of the original step: re-read the 3200Q product page and spec sheet live to settle 93 versus 97 drives and the PBe basis, cite a QLC endurance figure, then add the `qlc` drive class and the two presets.
- **DCI-092:** re-read the WB726 page and user's guide live for sensor size, USB version and any binning statement, then scaffold `DellProWebcam7` with the ten-row SNR table pinned.
- **DCI-097:** re-read the R760xd2 technical guide's Tables 41 and 42 from the PDF and the service manual's layout and thermal pages, cite one 22 TB drive datasheet, then scaffold `DellPowerEdgeR760xd2` with the rule table first.
- **DCI-102:** re-read the R360 product page live and technical guide Rev. A03's Tables 6, 7, 18, 33 and 44 to 46 from the PDF, then scaffold `DellPowerEdgeR360` from `DellPowerEdgeR570` with the sourced rule table first and the closet model's closed-form test.
- **DCI-112:** re-read the R7615 technical guide for the channel count, the thermal restriction matrix and GPU wattages, then scaffold `DellPowerEdgeR7615` from `DellPowerEdgeR6715` with `rules.py` and its tests first.
- **DCI-117:** re-read the R760xs thermal restriction matrix live (the copy used was stored on 2026-10-18) and reconcile Table 1's two HPR rows, then scaffold `DellPowerEdgeR760xs` with `rules.py` and the six-build table pinned first (on DCI-110's type if it has landed).
- **DCI-122:** read the rest of the R7625 technical guide (Rev. A07) and its thermal restriction table from the PDF, and the service manual's riser pages for which slot is wired to which processor and whether Config 9's x16 slot is low profile, then scaffold `DellPowerEdgeR7625` from `DellPowerEdgeR7725` with `rules.py` and its tests first.
- **DCI-127:** re-read the R660xs product page live and the manual's thermal restriction Tables 1 to 4 and 12 from the manual itself, then scaffold `DellPowerEdgeR660xs` from `DellPowerEdgeR570` with `rules.py` (crossings 3,000, 3,042.9 and 3,087.5 m pinned) on DCI-110's matrix type.
- **DCI-132 (In progress, partly in `15ddf9c5`):** commit the missing als.py and frontend scenes.ts (imported but not in the commit), then check what is left of the original step: re-read the U2725QE's US dell.com page and Dell's own user's guide PDF (Table 22 power figures, Auto Brightness range levels, 28 V EPR), then add `ipsblack-27als` to PhysicsDisplay with `ambient_lux`, `auto_brightness` and the estimated sensor law behind defaults that keep every digest, and the `day-at-a-desk` scenario (15.0, 19.5, 25.5, 39.0 W) pinned; share the 140 W hub change with DCI-062.
- **DCI-137:** re-read the R770AP dell.com page, spec sheet and any technical guide live (TDP limits, DIMM speed at full population, MRDIMM support) and Intel's 6900P part list, then scaffold `DellPowerEdgeR770AP` from `DellPowerEdgeR770` with `memory.py` pinning 409.6 / 614.4 / 844.8 GB/s and 4.76 / 4.80 / 6.60 GB/s per core.
- **DCI-142:** scaffold `DellPowerSwitchS5212F/` from the generator, write `oversubscription`, `uplink_after_vlt` and `burst_absorb_ms` with tests (1.0, 1.5, about 1.02 ms), then the trace with `servers_down` 0 on every step and both Dell disagreements (880 against 440 Mpps, 1.08 Tbps) shown as open questions.
- **DCI-147:** find a DS-7710B hardware guide or spec sheet (power-and-fan unit FRUs, maximum watts, optics), then scaffold `DellConnectrixDS7710B` with `scripts/new_twin.py` and pin the three-build table and `pod_needed` before the trace and `SanView`.
- **DCI-152:** after DCI-110 and DCI-107, re-read the XR5610 technical guide's Tables 37 to 42 from the PDF cell by cell and the dell.com page live, settle the 4th against 5th Generation processor question, then scaffold `DellPowerEdgeXR5610` with `rules.py` (front and rear matrices, the four builds pinned, orientation cost 10 °C for the L4 build) first.
- **DCI-157 (In progress, partly in `15ddf9c5`):** commit the missing app/pm14.py and a test (imported but not in the commit), then check what is left of the original step: re-read the Pro Max 14 US page live (it showed "Unavailable" on 2026-12-08), the MC14250 owner's manual (adapter per configuration, GPU power, operating range) and Intel ARK for the 225H to 265H, then add `pm14-100w` and `pm14-130w` to PhysicsClient with sourced fields, the `pm14-burst` scenario with the 105 / 75 W deficit pinned and a re-derived 14-inch skin ceiling, keeping every digest.
- **DCI-008 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/durability.py, PowerScale app/protection.py and ProtectionPage.tsx (imported but not in the commit), then check what is left of the original step: lift `PhysicsME5/backend/app/durability.py` into `twinkit/durability.py` with its tests, then build the PowerScale protection explorer on it.
- **DCI-058 (In progress, partly in `15ddf9c5`):** commit the missing app/memhistory.py, the memfault model, MemFaultPanel.tsx and their tests (imported but not in the commit), then check what is left of the original step: write `DellIDRAC/spec_memfault.md` with the DDR5 device organisation, each platform's ECC coverage and the field-study rates cited, then `memfault.py` pinned to the spec's three tables.
- **DCI-063 (In progress, partly in `15ddf9c5`):** commit the missing app/aging.py and AgingPanel.tsx (imported but not in the commit), then check what is left of the original step: write `docs/spec_battery_aging.md` with the Schmalstieg 2014 forms and constants re-checked with page numbers, then `twinkit/battery_aging.py` with the closed-form check.
- **DCI-068 (In progress, partly in `15ddf9c5`):** commit the missing app/manifold.py, twinkit/fluids.py and ManifoldPanel.tsx (imported but not in the commit), then check what is left of the original step: write `PhysicsCDU/spec_manifold.md` with the network equations, the uniqueness argument and both tables re-computed independently, then `manifold.py` behind `manifold.enabled`.
- **DCI-073 (In progress, partly in `15ddf9c5`):** commit the missing app/ser.py and SoftErrorPanel.tsx (imported but not in the commit), then check what is left of the original step: write `PhysicsAIFactory/spec_soft_errors.md` with the JESD89A flux formula re-read and every table re-computed independently, then `ser.py` behind `soft_errors.enabled`.
- **DCI-078 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/aisle.py and frontend/src/aisle.ts (imported but not in the commit), then check what is left of the original step: write `DellPowerEdgeR760Thermal/spec_aisle.md` with the uniqueness and monotonicity proofs and the table re-computed independently, then `twinkit/aisle.py` behind `recirculation_mode = "aisle"`.
- **DCI-083 (In progress, partly in `15ddf9c5`):** commit the missing app/rollout.py and RolloutPanel.tsx (imported but not in the commit), then check what is left of the original step: write `PhysicsFleet/spec_rollout.md` with the derivation, the convexity argument and both tables re-computed independently, then `rollout.py` behind the all-at-once default.
- **DCI-088 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/harmonics.py and spec_harmonics.md (imported but not in the commit), then check what is left of the original step: write `PhysicsRackPower/spec_harmonics.md` with the three facts proved, the Class D table re-checked against the current IEC edition and both tables re-computed independently, then `twinkit/harmonics.py` behind `harmonics = "off"`.
- **DCI-093 (In progress, partly in `15ddf9c5`):** commit the missing app/battery.py and spec_battery.md (imported but not in the commit), then check what is left of the original step: write `PhysicsRackPower/spec_battery.md` with the KiBaM closed form re-derived and both tables re-computed independently, cite a VRLA datasheet and an APC runtime chart for the fit, then `battery.py` behind `battery_model = "linear"`.
- **DCI-098 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/fancontrol.py, app/fanloop.py, FanLoopPanel.tsx and fanLoop.ts (imported but not in the commit), then check what is left of the original step: write `docs/spec_fan_loop.md` with the det A = 1 − DT/τ proof, the margin table and the scheduling rule re-derived independently, then `twinkit/fancontrol.py` and R760Thermal's `fan_controller = "pi"` behind the `"integral"` default.
- **DCI-103 (In progress, partly in `15ddf9c5`):** commit the missing topology_day.py, TopologyPanel and tests (imported but not in the commit), then check what is left of the original step: write `NvidiaRunAI/spec_topology.md` with the all-reduce cost, the wait-or-split inequality and the H_m result re-derived, both tables re-computed by a seeded `tools/runai_frag_tables.py` and checked against an exact two-node Markov chain, then the `node` placement behind the `flat` default.
- **DCI-113 (In progress, partly in `15ddf9c5`):** commit the missing twinkit/breaker.py (imported but not in the commit), then check what is left of the original step: read IEC 60898-1's time-current table and one maker's C16 curve, write `twinkit/breaker.py` with the IEC checks, both monotonicity properties and the pulse table pinned, then `breaker_model = "thermal"` in PhysicsRackPower behind the `"i2t"` default.
- **DCI-118 (In progress, partly in `15ddf9c5`):** commit the missing pdn.py and DroopStrip.tsx (imported but not in the commit), then check what is left of the original step: write `GPU/spec_32_voltage_droop.md` with the ramp bound, damped peak and the stretcher result re-derived and the tables re-computed by `tools/gpu_pdn_tables.py`, then `GPU/backend/app/pdn.py` with its closed-form tests, behind `pdn = None` so every digest is unchanged.
- **DCI-123 (In progress, partly in `15ddf9c5`):** commit the missing inventory.py, LeakBench.tsx, spec_leak.md and leak_tables.json (imported but not in the commit), then check what is left of the original step: write `PhysicsCDU/spec_leak.md` with the closed forms and both tables re-computed by `tools/cdu_leak_tables.py`, add compliance, transit lag, sensor drift and degassing and re-run, then `inventory.py` and the day-scale `leak` lab with every existing digest unchanged.
- **DCI-128 (In progress, partly in `15ddf9c5`):** commit the missing power.py, power_day.py, PowerPanel.tsx and tests (imported but not in the commit), then check what is left of the original step: write `NvidiaRunAI/spec_power.md` with the three lemmas, the KKT theorem and both tables re-computed independently, then `power.py` (four policies, λ bisection) on `twinkit/dvfs.py` and the `power-cap` step with `wattsWastedAtBarriers`.
- **DCI-133 (In progress, partly in `15ddf9c5`):** commit the missing wearout.py (imported but not in the commit), then check what is left of the original step: read JEDEC JEP122 and one measurement per mechanism for the EM, TDDB and NBTI constants, write `GPU/spec_33_silicon_wear.md` with Lemma 1's composition, the quasi-static bound, the equal-marginal-wear theorem and the knee corollary, re-compute the tables with an independent `tools/gpu_wear_tables.py`, then `wearout.py` behind `wear = False` with the Counters line.
- **DCI-138 (In progress, partly in `15ddf9c5`):** commit the missing readtail.py and ReadTailPanel.tsx (imported but not in the commit), then check what is left of the original step: write `DellObjectScale/spec_readtail.md` with the order-statistic model, the 2·H_12 mean, the 13 − w width bound, the load fixed point and the three tables re-computed by an independent `tools/objectscale_hedge_tables.py`, read Dell's papers for the read path, then `readtail.py` and the `get-wide` step.
- **DCI-143 (In progress, partly in `15ddf9c5`):** commit the missing aging.py, years.py and AgingPanel.tsx (imported but not in the commit), then check what is left of the original step: write `DellAlienwareOLED39/AGING.md` with the stretched-exponential, power-law and compensation derivation and `tools/oled_aging_tables.py` re-computing the spec's tables, then `aging.py` with its property tests, keeping the session's light, watts and nit-hours unchanged.
- **DCI-148 (In progress, partly in `15ddf9c5`):** commit the missing slowdrain.py, credits_trace.py, SlowDrainPanel, spec_slowdrain.md and tools/dcx7_slowdrain_tables.py (imported but not in the commit), then check what is left of the original step: write `DellConnectrixDCX7/spec_slowdrain.md` with the first-hop lemma, the coupling theorem for FIFO and VOQ, the fixed-point bound and the remedy table, check every row with a seeded frame-level `tools/dcx7_slowdrain_tables.py`, read Fabric OS for the F_Port credits, edge hold time and zero-credit tick, then `slowdrain.py` behind `slowdrain_model = "constant"`.
- **DCI-153 (In progress, partly in `15ddf9c5`):** commit the missing restore.py, RestorePanel.tsx, spec_restore_point.md and tools/cyberdetect_tables.py (imported but not in the commit), then check what is left of the original step: write `DellCyberDetect/spec_restore_point.md` with the count model, the change-point posterior (independent and monotone), the decision rule with its R floor and the bisection argument, re-compute every table with an independent exact-Poisson `tools/cyberdetect_tables.py`, look for how CyberSense scores a snapshot, then `restore.py` behind `verdict_model = "fixed"` and the `slow-start` scenario.
- **DCI-158 (In progress, partly in `15ddf9c5`):** commit the missing thermal.py, ThermalPanel, spec_thermal.md and tools/z9964f_thermal_tables.py (imported but not in the commit), then check what is left of the original step: write `DellPowerSwitchZ9964F/spec_thermal.md` (intake closed form, exhaust convexity and the in-range condition for its minimiser, feasible interval), read Dell's Z9964F install guide, the OSFP MSA thermal section and one 1.6T module datasheet, re-compute the table with an independent grid-search `tools/z9964f_thermal_tables.py`, then `thermal.py` and the `ThermalPanel` behind an unchanged trace.
- **DCI-162 (Approved):** read the Dell Pro 24 All-in-One owner's manual for which internal supply (160 W Bronze or 240 W Platinum) ships with the 65W model, then add the `aio` form factor, `panel_w` and the two presets to PhysicsClient with the ledger test and golden digests unchanged.
- **DCI-163 (Approved):** read IEEE 802.3bt clause 145 and TIA TSB-184-A to settle whether the 12.5 Ω channel figure is a 20 °C or a hot value, write `DellPowerSwitchE3200/spec_poe.md` and `twinkit/poe.py` (closed form, fixed point, greedy planner checked against brute force) with `tools/poe_tables.py` pinning this spec's tables.
- **DCI-164 (Approved):** confirm Scout's 12 global / 36 chunked layers and whether the AI 100 runtime keeps a chunked cache, then write `DellProMaxPlus/backend/app/context.py` with 15,258 / 36,459 / 97,494 tokens and the decode table pinned.
- **DCI-165 (Approved):** find whether the deskside serving stack batches decode, then write `DellDesksideAgenticAI/backend/app/capacity.py` (M/D/1 closed form, seeded batched simulation) with the waits pinned and an opt-in load control.
- **DCI-167 (Approved):** read the R760xa manual's thermal restriction matrix, thermal air restrictions, system layout and PSU derating, then `scripts/new_twin.py DellPowerEdgeR760xa --template DellPowerEdgeR760` with `processorInletAboveRoomC` from the closed form.
- **DCI-168 (Approved):** write `NvidiaGeForceRTX5090/spec_contact.md` with Lemmas 1 and 2, Theorems 1 to 3 and the corollary proved and the tables re-computed by an independent `tools/rtx5090_contact_tables.py`, bound θ_s, θ_w, κ and E_a from cited measurements, then `contact.py` behind an unchanged trace.
- **DCI-169 (Approved):** read the SCG 5.x user guide for devices per gateway, collection throttling and duplicate suppression, then `storm.py` with the closed form as its test oracle and the `alert-storm` scenario.
- **DCI-170 (Approved):** take cores per server and a VxRail node's usable TB and bays from the two twins, then `planner.py` with the three-row table pinned and the five-year panel.
- **DCI-172 (Approved):** read the Pro Max Slim owner's manual for per-cooler processor limits, the board's power connectors (which rail feeds the processor) and each card's board power, then `scripts/new_twin.py DellProMaxSlim --template DellProMaxTowerT2` with the rail ledger and the 194.4 W one-rail cap pinned.
- **DCI-173 (Approved):** read Intel's Core Ultra 200S datasheet for the power-limit mechanism and default τ, write `spec_turbo.md` and `tools/turbo_tables.py`, then `twinkit/turbo.py` with t_b 36.53 / 54.72 s, the re-arm table and the 122.2 s heatsink handover pinned, adopted in DellProMaxTowerT2 and DellProPrecision7R1 behind unchanged defaults.
- **DCI-174 (Approved):** re-read the OpenUSD glossary and AOUSD Core Specification on variant selection and payload strength, then extend `NvidiaOmniverse`'s resolver with variant sets, selections and payloads, tested on the four behaviours (2.0, 0.25, `standard` after muting, unchanged speed after unload), in a new `variants-and-payloads` scenario.
- **DCI-175 (Approved):** look for Fort Zero's revocation and policy-engine figures, then write `DellFortZero/backend/app/ttl.py` with the five-row table and `storm_renewals(2000, 50, 0.5, 0.1, 120) == 7` pinned, the seeded check, and the `TtlPanel`.
- **DCI-177 (Approved):** read the R7725xd technical guide's last section for a block diagram and drive attachment, AMD's two-socket lane figure and a Dell-shipped Gen5 U.2 datasheet, then `scripts/new_twin.py DellPowerEdgeR7725xd --template DellPowerEdgeR7725` with `bandwidth.py` (15.75 GB/s per x4, ratio 3.36 under the stated estimate) and the lane gap recorded as open.
- **DCI-178 (Approved):** read Gen5 E3.S and U.2 datasheets for power and thermal-management thresholds, write `twinkit/spec_nvme_thermal.md` with Lemmas 1 and 2 and Theorems 1 and 2 and an independent `tools/nvme_thermal_tables.py`, then `twinkit/nvme_thermal.py` with the six-row table, the crossovers (18.25 W at 25 °C, 16.48 W at 35 °C) and the fixed point pinned, adopted in DellPowerEdgeR7725 behind an off-by-default block.
- **DCI-179 (Approved):** look for Dell's statement of PowerProtect One update duration and job behaviour during an update, then `DellPowerProtectOne/backend/app/window.py` with the three-row table, `invisible()` at 70 / 71 min and `uniform_expectation` 231.25 pinned, and the `update-window` scenario.
- **DCI-180 (Approved):** write `NvidiaReflex/backend/app/jitter.py` reusing `frame_timing`'s loop, with σ = 0 reproducing the deterministic timeline and the seeded table and `margin_for(0.10, 1.803) == 2.31` pinned, then the `jitter` scenario and panel.
- **DCI-182 (Approved):** re-read the DX13260 US page and owner's manual and Intel ARK for the Core 5 320 and Core Ultra 7 355, then `machines.py` and `claims.py` in DellXPS14 with draws 3.059 / 2.593 W pinned and the XPS 14 trace unchanged.
- **DCI-183 (Approved):** write `DellCloudIQ/spec_capacity.md` (first-passage law for any sign of drift, Var of the slope, predictive quadrature, CUSUM delay) and an independent `tools/cloudiq_capacity_tables.py`, then `capacity.py` with both tables pinned (seed 181) and the `capacity-forecast` scenario.
- **DCI-184 (Approved):** read Citrix's, Omnissa's and Microsoft's reconnect and logoff timer pages, then `DellThinClient/backend/app/drops.py` with the band shares pinned (seed 184) and `dropBand` on step 8.
- **DCI-185 (Approved):** read the Iceberg maintenance and Trino `optimize` pages, then `DellDataLakehouse/backend/app/compaction.py` with T* 1.614 h, J 743.6 and the 0.833 h latency cap pinned, and the opt-in `small-files` scenario.
- **DCI-186 (Approved):** write `DellSafeID/frontend/src/linkGlyphs.ts` (`linkLane`, `packetGlyphs`, `tally`) with Vitest cases on the trace (3 / 196 B in, 5 / 36 B out, 0 credential), then the optional `crossings` and `tally` props on `VaultView` with today's SVG unchanged when none is passed.
- **DCI-187 (Approved):** re-read the U3225QE dell.com page and download its user's guide for per-port USB power and KVM behaviour, then `DellUltraSharp52/backend/app/monitors.py` with the U52's constants moved unchanged and 3.68 W/MP, ratio 10.98 and the 180 W rest pinned.
- **DCI-188 (Approved):** write `DellPowerEdgeXR9700/spec_shell_balance.md` and an independent `tools/xr9700_shell_tables.py` reproducing both tables (A_c 2.24 m², 84.70 °C at 1 m/s with no sun), cite the convection, sky and clear-sky correlations, then `weather.py` behind `loop_point`.
- **DCI-189 (Approved):** read Dell's SyncIQ schedule documentation (minimum interval, run-on-change, overrun behaviour), then `DellPowerScaleAzure/backend/app/schedule.py` with the five-row table, the 5.25 min floor and the 1 TB burst pinned.
- **DCI-190 (Approved):** add `render_us(scene, pixels, fixed_share)` to NvidiaDLSS's engine with f = 0 reproducing every current number and the f = 0.4 row (x2.58 Performance, x3.73 Ultra Performance) pinned, then `speedup_vs_native` and the opt-in `fixed-share` scenario.
- **DCI-191 (Approved):** add `oldPerServer` and `oldPoweredPerServer` to `ConsolidateState` with sum tests (step 5 `[0] + [8] * 12`), write `nodeGlyphs.ts` with Vitest cases, then draw the pips, the 2 × 256 core grid (208 / 256 each at step 6), the dashed way-back row with its 3,250 W label and the rack-unit ruler in `NodeView`.
- **DCI-192 (Approved):** re-read the XE8640 US page and technical guide Rev. A05 (thermal, PSU, system board) and NVIDIA's HGX H100 4-GPU document, then `scripts/new_twin.py DellPowerEdgeXE8640 --template DellPowerEdgeXE9680` with the four ledger invariants, 8,400 W usable and 33 °C at 1,500 m pinned, and the four conflicts listed.
- **DCI-193 (Approved):** read Dell's PowerMax SPS, vault and write-pending documentation, write `DellPowerMax/spec_sps.md` and an independent `tools/powermax_sps_tables.py` (Gauss–Legendre) reproducing the four tables, then `sps.py` with `cutoff_soc` 0.227 new and the crossing times pinned, optional fields at the SPS step only.
- **DCI-194 (Approved):** write `DellPro14Premium/backend/app/fleet.py` with the share computed by enumerating `reachable()`, `rescue_minutes() == 37`, the two-row table (918 / 1,454 rescued, 46 / 73 rounds) and the 500-by-day-two cap pinned, then `/api/fleet` and `FleetPanel`.
- **DCI-195 (Approved):** write `DellPowerEdgeR9825/backend/app/fallback.py` with `best_hold` checked against a 0.1 h grid and the three-row table (T* 119.0 / 277.9 / 506.2 h) pinned, then `/api/fallback` and `FallbackPanel` with the trace's 168 h marker.
- **DCI-196 (Approved):** add `fanRequests`, `fanWinner`, `fanWattsWithoutWinner` and `supplyLoadPercent` to C6600's `PowerOnState` from `fan_percent_for` with the table pinned (75 % by sled 3 and 30 W without it at step 5), write `fanGlyphs.ts` with Vitest cases on steps 1, 5, 6 and 7, then draw the fan bar, ticks, ring, the step-6 chevrons and the supply bar in `ChassisView`.
- **DCI-197 (Approved):** re-read the T360 guide Rev. A06's Tables 18, 20 to 22, 30 and 42, and Rev. A03's category limits, then `scripts/new_twin.py DellPowerEdgeT360 --template DellPowerEdgeT560` with the category function shared, Dell's Category 5 and 4 reproduced, and the 700 W supply refused at 120 V.
- **DCI-198 (Approved):** read NVIDIA's Grace tuning and power-management guides for the real frequency range and capping interface, write `GraceCPU/spec_cap_or_count.md` with the three proofs and an independent `tools/grace_capcount_tables.py`, then `twinkit/capcount.py` with both tables pinned and the overlap model as a visible input.
- **DCI-199 (Approved):** write `NvidiaConnectX8/backend/app/regcache.py` with Che's approximation checked against a seeded LRU simulation, the six-row table and the 1.2 GB break-even pinned, then `/api/regcache` and `CachePanel`.
- **DCI-200 (Approved):** write `DellCircularDesign/backend/app/levers.py` with the six-row table pinned, derive `SECOND_PASS_RECYCLED_PERCENT` from `RECLAIMED_KG` at a labelled 0.543 yield (still 46, golden unchanged), then `/api/levers` and `LeversPanel`.
- **DCI-201 (Approved):** write `NvidiaBlueField3/frontend/src/attemptGlyphs.ts` (`channelTarget`, `attemptArrows`, `armCells`, `slowPathShare`) with Vitest cases on steps 8, 9, 10 and 13 (0, 5, 6 and 6 arrows, none crossing the link in Zero Trust), then the optional props on `DpuView` with today's SVG unchanged when none is passed.
- **DCI-202 (Approved):** read the WD25 user's guide's "Display bandwidth", resolution and power sections and its US dell.com page, move the SD25TB5 constants into `DellThunderboltDock/backend/app/docks.py` unchanged, then `display_fit` with the seven-row two-lane table pinned and a WD25 trace behind `/api/dock?model=wd25`.
- **DCI-203 (Approved):** read how GR00T N1.7 spaces and executes its 40 actions, write `NvidiaJetsonAGXThor/spec_chunking.md` with the three proofs and an independent `tools/thor_chunk_tables.py` (seed 203), then `chunking.py` with 3.07 % at σ = 0.04 and 101.54 / 72.80 W pinned, trace unchanged.
- **DCI-204 (Approved):** write `DellPowerEdgeM9825/backend/app/margins.py` over the engine's own functions with both tables pinned (84 / 88 nodes, 646 W, 102.2 L/min, 66 nodes at three usable shelves), then `/api/margins` and `MarginPanel`, the air row left unlimited until a rear-door figure is sourced.
- **DCI-205 (Approved):** write `DellPowerSwitchSN6600/backend/app/branches.py` with the five-row table for both pump modes and `tolerated_k` 2.04 / 3.31 pinned, then `/api/branches`, `BranchPanel` and the opt-in `starved-branch` scenario.
- **DCI-206 (Approved):** write `DellProRugged14/frontend/src/powerGlyphs.ts` (`splitSegments`, `busStroke`, `aloneSweep`, `ledgerSegments`, `crossesInstalledAt`) with Vitest cases on steps 2, 3, 5, 9 and 11, then the optional split, alone-clock and ledger props on `PowerMapView` with today's SVG unchanged when none is passed.
- **DCI-207 (Approved):** read the blog's battery footnotes and both product pages' footnotes for each claim's configuration, then `scripts/new_twin.py Dell14S --template DellXPS14` with both profiles, the six claim watts pinned (2.92, 3.89, 1.79, 5.00, 2.69, 2.41 W) and a closing pack ledger.
- **DCI-208 (Approved):** write `GPU/spec_moe.md` with Lemmas 1 and 2 and Theorems 1 to 3 and an independent `tools/gpu_moe_tables.py` (exact binomial, closed form, Monte Carlo seed 208), then `moe.py` with both tables pinned (20.80 % at s 0.5 and cf 1.0, cf 3.74 for 1 %, LPT 1.037) and an opt-in two-die `simulate_moe`.
- **DCI-209 (Approved):** write `DellPowerEdgeXE9685L/backend/app/sweep.py` over `heat_ledger` with the straight-line table pinned (61.7 % at u 0, 70.1 % at u 1, rack air 21.6 and 46.6 kW), look for the supply and fan curves in Dell's technical guide, then `/api/sweep` and `SharePanel`.
- **DCI-210 (Approved):** read Dell's NativeEdge / Distributed Private Cloud HA documentation for the quorum rule, then `DellNativeEdge/backend/app/availability.py` with the six-state chain and both tables pinned (6.9 site-h/yr, 2.3 at a 99.99 % witness link, 1.9 at 24 h repair), `/api/availability` and `AvailabilityPanel`.
- **DCI-211 (Approved):** add `spans_ms` to Reflex's `ModeRow`, write `frontend/src/clockStrip.ts` (`laneBars`, `gapBar`, `sumGhost`, `axisMax`) with Vitest cases (ends 23.5 and 40.0, overlaps 1.5 and 1.0, gap 10.5 to 26.5, ghosts 25 and 41, CPU-bound lanes both 19), then `ClickClockStrip.tsx` under the timeline table, trace unchanged.
- **DCI-212 (Approved):** read the Pro Max 18 Plus owner's manual for the 280 W adapter and undersized-adapter behaviour, then add `fan_count` and the `promax18-165` / `promax18-280` presets to PhysicsClient, the empty-pack rule (no draw from a pack at 0 %; 165 W pack empty at 4,395 s pinned) and the `adapter-in-the-box` scenario.
- **DCI-213 (Approved):** read Dell's Pro Micro Thin Client spec sheet and user guide for shell, vents and operating range, then write `twinkit/thermal/passive.py` (correlations, Bessel fin with a finite-difference check, chimney, transient) and an independent `tools/passive_tables.py`, both tables pinned (8.1 / 52.2 / 82.7 / 88.1 %; 7.66, 6.57, 4.16, 3.62 W), then `DellThinClient/backend/app/thermal.py` and the panel.
- **DCI-214 (Approved):** read the OME 4.x user's guide on inventory jobs and alert actions, then `DellOpenManageEnterprise/backend/app/staleness.py` with the table pinned (0.69, 2.77, 8.24, 18.95, 74.8 of 500; T* 170 / 76 / 38 h), a seeded Monte Carlo check (seed 214), `/api/staleness` and `StalenessPanel`.
- **DCI-215 (Approved):** look for any Dell PowerRack lead-time or test-duration figure, then `DellPowerRack/backend/app/factory.py` reading the engine's constants with the queue table pinned (27, 65, 216, 594 h; 327 h at 10 % retest; about 8 h with two bays), a seeded discrete-event check (seed 215), `/api/factory` and `FactoryPanel`.
- **DCI-216 (Approved):** add `limiter`, `linkUtilPermille` and `linkCeilingGbs` to the R960's `PlacementState` with a pytest on steps 5, 7 and 8 (interconnect / 1,000 / 160.0; channels / 235 / 1,200.0; channels / 352 / 800.0), write `frontend/src/accessGlyphs.ts` (`ringArcs`, `pairLinks`, `gauge`, `flipShare` 0.426) with Vitest cases, then the overlay in `NodeView.tsx`.
- **DCI-217 (Approved):** read the RA13250 owner's manual battery and airbay pages and look for a PR713260 dell.com page, then add a `model` switch and `second_bay` option to DellProRugged14 with the panel scaling (8.615 W, 18.115 / 8.256 W loads) and the shift pinned (119.59 Wh and 0 interruptions with two packs; 1 interruption at 16,499 s and 66.09 Wh unserved with the airbay).
- **DCI-218 (Approved):** read both rugged owner's manuals for battery temperature limits and any heater, write `DellProRugged14/spec_cold.md`, then `twinkit/battery/cold.py` and an independent RK4 `tools/rugged_cold_tables.py` pinning the three tables (15.7 W at −29 °C full; boot needs −21.5 °C; warm spare 2.00 h at 17 W; 31 / 59 min cooling), then the `cold-shift` scenario.
- **DCI-219 (Approved):** look for Diamond Rapids' SNC modes, then add the `snc` setting to DellPowerEdgeR9810 with `crossDomainAccessesM` and the latency pair pinned (2,240 / 2,624 / 3,360 / 3,744; 1.0525, 1.0615, 1.0788, 1.0877 against 1.075 and 1.1125 at r_d 1.15), `SncControl` and the break-even line.
- **DCI-220 (Approved):** write `twinkit/numa.py` and its tests pinning the R960 (1.525, 1.07, 160.0, 281.6, flip 0.426), R9810 (0, 35 %, 41 %) and R7725 (133, 105 ns) figures, port the three engines with golden digests unchanged, and add the R7725 two-socket question as a strict xfail (135 / 162.5 / 139.1 ns).
- **DCI-221 (Approved):** write `DellPowerEdgeXE8812/frontend/src/heatGlyphs.ts` (`riseTint`, `branchStroke`, `islandRings`, `fabricTicks`, `airChute`) with Vitest cases on steps 3, 5, 6, 7 and 9 (80 / 3,980 / 4,180 / 4,480 / 8,330 W; 0.1 / 4.9 / 5.2 / 5.5 / 10.3 °C; 4 rings and "× 9" from step 6; air fill 0 on all ten steps) and the four-GPUs-per-branch anatomy test, then `HeatOverlay` in `RackView`'s overlay slot.
- **DCI-222 (Approved):** read the PB14250 owner's and service manuals (memory module or not, Ethernet, vPro tier) and Intel's AMT wired power-state rules, then transcribe the 15 dell.com builds (10 vPro, 5 not; the 235U label conflict flagged), add `vpro` and `ethernet` to `reachable()` (wired out-of-band as a strict xfail until read), and the `model` / `config` parameters with the default golden unchanged.
- **DCI-223 (Approved):** write `DellCyberDetect/spec_intermittent.md` (mixture entropy, hypergeometric flag probability, threshold under a false-alarm budget, the pattern-independence proof for the changed-block scan) and an independent `tools/cyberdetect_intermittent_tables.py` (seed 223) pinning ρ* 0.4263, the sampled table (1,812 / 134 / 57 / 51 at m 8) and the changed-block 11, then `intermittent.py`, the `intermittent` scenario and `IntermittentPanel`.
- **DCI-224 (Approved):** write `NvidiaGSync/backend/app/blur.py` over the engine's `strobes()` with the PULSAR means pinned (5.550 held, 1.3875 strobed at 960 px/s), the 4f-equivalence property test and the 90 fps floor (2.667 px) against 89 fps held (10.79 px), then `blurPx` / `heldBlurPx`, the `blur-cliff` scenario and `BlurStrip`.
- **DCI-225 (Approved):** write `DellProPrecision7R1/backend/app/seats.py` reading the per-step rates from `simulate()` with the labelled time shares, pin mean 24.5 and the twelve table cells (15 / 24 / 36 on 1 GbE; 150 / 323 / 367 on 10 GbE), a seeded Monte Carlo check (seed 225), then `/api/seats` and `SeatsPanel`.
- **DCI-226 (Approved):** add the optional `timing` block to the incident response, write `DellPowerScaleCybersecurity/frontend/src/lossStrip.ts` (`cells`, `split`, `bracket`) with Vitest cases on the trace (cells 0, 0, 8, 32, 48, 64 for steps 0 to 5; split 48 / 16 at restore; ticks 40 and 60 s), then draw the strip, bracket and snapshot chips in `ClusterView` behind an optional `incident` prop.
- **DCI-234 (Approved):** write `scripts/check_tracked_imports.py` against `git ls-files`, drive its false positives on `15ddf9c5~1` to zero, then add the pre-commit hook and the CI job; its list on the current head is the checklist for the missing files.
- **DCI-227 (Approved):** read the S2725QS user's guide for supported timings, DSC, FRL rate, native bit depth and power conditions, then `scripts/new_twin.py Dell27Plus4K --template DellUltraSharp52` with `linkfit.py` pinning the five-row link table and the CTA-861 28.51 Gb/s row.
- **DCI-228 (Approved):** write `DellPowerScaleCybersecurity/spec_slow_attack.md` with the Panjer derivation and the sliding-window calibration, re-compute the tables with `tools/psc_slow_tables.py` (seed 228), then `slow.py` and the `attacker=slow` trace variant with every activity input labelled an estimate.
- **DCI-229 (Approved):** read the Policy Manager guide on approvers and request expiry, then write `DellSecureConnectGateway/backend/app/coverage.py` with the seeded table pinned and the `requestAt` / `coverage` query that leaves the default trace byte-identical.
- **DCI-230 (Approved):** move the 900 GB/s and 400 GbE figures into `DellPowerEdgeXE9680` engine constants, then write `collective.py` with the four-layout table pinned and the use-case chart labelled as a bandwidth-only lower bound.
- **DCI-231 (Approved):** add `exposed_regions` to DellPowerEdgeT160's `OfficeState` with the count invariant and a golden re-pin, write `exposedGlyphs.ts` with its Vitest cases, then draw the rings and the downtime band in `TowerView`.
- **DCI-232 (Approved):** re-read the S5200-ON spec sheet and the S5232F-ON installation guide, then scaffold `DellPowerSwitchS5232F` from `DellPowerSwitchS5448F` with `fabric.py` and the two-row spine table pinned.
- **DCI-233 (Approved):** write `DellProPlusEarbuds/spec_radio.md` with the level-crossing derivation, regenerate the dropout table with `tools/earbud_fade_tables.py` (seed 7, longer runs), then `radio.py` and `/api/radio` with `/api/day` unchanged.
- **DCI-235 (Approved):** write `DellPowerScaleH710/backend/app/curve.py` with both fits and the day-30 table pinned, then `/api/policy` and the "Policy as a bet" panel beside `CeilingSweep`.
- **DCI-236 (Approved):** add `sinkC` and `limitC` to DellPowerEdgeXR9700's `PowerOnState` with the two sum invariants and a golden re-pin, write `staircase.ts` with Vitest cases on the five pump-on steps, then draw the strip in `BoxView`.
- **DCI-237 (Approved):** read the U3425WE user's guide for its daisy-chain table, DSC and USB-A count, then scaffold `DellUltraSharp34` from `DellUltraSharp52` with `chain.py` pinning the stream table and choosing the link model that reproduces Dell's table.
- **DCI-238 (Approved):** write `NvidiaQuantumXPhotonics/spec_ring_lock.md` (slope maximum, asymmetric penalty, flip, self-heating stability, loop lag with a saturating heater), source every constant, pin the first-pass values with `tools/qxp_ring_tables.py`, then `ring.py`, `package_thermal.py`, `lock.py` and the `thermal` scenario with the happy-path hash unchanged.
- **DCI-239 (Approved):** source the 3GPP PRB table and the O-RAN 7.2x header sizes, write `DellPowerEdgeXR8720t/backend/app/fronthaul.py` pinning 1.682 Gb/s a stream at 9 bits, then derive `fronthaul_ports_needed` from it with the default site still at 18 ports and the golden unchanged.
- **DCI-240 (Approved):** write `DellPowerEdgeXR9700/backend/app/ridethrough.py` pinning the six times and two shed times, add `pumpStopSeconds` with a golden re-pin, then the `pump-stop` scenario where silicon never passes 95 °C.
- **DCI-241 (Approved):** add `gpu_zone_grid_a_watts` and `gpu_zone_grid_b_watts` to XE7740's `Budget` from the counts `budget()` already makes, with the min-equals-guaranteed invariant and a golden re-pin, write `gridBars.ts` with Vitest cases on the six steps, then draw the supply bars and the grid-loss strip in `ChassisView`.
- **DCI-242 (Approved):** re-read the R6615 manual's memory population guidelines and thermal restriction matrix from the pages themselves, then scaffold `DellPowerEdgeR6615` from `DellPowerEdgeR6715` with the flat 460.8 GB/s ceiling and the matrix as data.
- **DCI-243 (Approved):** write `DellPowerScaleF910/spec_move_schedule.md` (write amplification 1.5, the p99 law, the greedy-optimality argument, the exclusion-set assumption to confirm in Dell's Job Engine paper), then `move_plan.py` with the level table and the 6.94 h night pinned.
- **DCI-244 (Approved):** write `DellPowerEdgeXE7740/backend/app/airflow.py` with the six-row table and the 455 W cap pinned, then the three estimate fields beside the nameplate ones and the "What if" panel.
- **DCI-245 (Approved):** source Elastic's shard-size guidance, disk watermarks and replica rule, then write `DellPowerScaleMetadataIQ/backend/app/indexhost.py` and the `index-lost` scenario with the default trace unchanged.
- **DCI-246 (Approved):** commit `twinkit/fluids.py`, add `rise_k` to IR7000's `ThermalState` computed from the table with a golden re-pin, write `heatRibbons.ts` with Vitest cases (widths close the bar; shares 0.917, 0.913, 0.909; arrows without ribbons before load), then draw the overlay through `RackView`'s `overlay` prop.
- **DCI-247 (Approved):** re-read the DM5500 5.15.0.0 Installation Guide's storage-capacity page and Release Notes, look for the enclosure drive count and cache rule, then `scripts/new_twin.py DellPowerProtectDM5500 --template DellPowerProtectOne` with the slot map as anatomy and `capacity.py` pinning Dell's licence steps.
- **DCI-248 (Approved):** write `DellIR7000/spec_transient.md` (balance, linearisation, SIMC with flow-dependent dead time, the two bounds), regenerate both tables with `tools/ir7000_step_tables.py`, then `transient.py`, `/api/transient` and the "Load step" panel with `/api/thermal` unchanged.
- **DCI-249 (Approved):** confirm the cable IR-drop limit, the 5 A cable rule and the 20 V tolerance in the USB specifications and Dell's USB-C input figure, then write `DellPro5Micro/backend/app/usbc.py` with the four-row table pinned and the supply picker, barrel default unchanged.
- **DCI-250 (Approved):** look for NVIDIA figures on Q3400 buffering and reach, write `DellQuantumX800/backend/app/creditloop.py` with the seven-row table pinned, then add `length_m` to the links and derive the credit fill from it with a golden re-pin.
- **DCI-251 (Approved):** commit `app/acoustics.py` (DCI-120) so the T560 backend runs, write `socketLedger.ts` with Vitest cases (cords add to the wall watts on every step; cordpull 0 + 165 W; gauge under 15 A), then draw cords, socket gauge and supply bars through `TowerView`'s `overlay` prop with the trace unchanged.
- **DCI-252 (Approved):** read the R860 thermal restriction matrix and any technical guide, and Intel's sheets for the listed processors, then `scripts/new_twin.py DellPowerEdgeR860 --template DellPowerEdgeR960` with `supplies.py` pinning Dell's five-row table and the redundancy verdict by voltage.
- **DCI-253 (Approved):** write `DellPowerEdgeR960/spec_cap.md` (model, concavity proof, bisection) and `tools/r960_cap_tables.py`, then `powercap.py` on a shared `twinkit/dvfs.py` (with DCI-084) and `/api/cap`, `/api/placement` unchanged.
- **DCI-254 (Approved):** look for mating-cycle ratings of the MGX midplane connector and quick-disconnects, then write `NvidiaVeraRubinNVL72/backend/app/wear.py` from the existing mate events with the habit table pinned.
- **DCI-255 (Approved):** cite Sabine and absorption coefficients and search Dell's P2726DEB documents for any echo-canceller figure, then write `DellProP27Conferencing/backend/app/room.py` and `/api/room` with the two-room table pinned and `/api/desk` unchanged.
- **DCI-256 (Approved):** commit the missing twin-ui files from `15ddf9c5` so the R770 frontend builds, write `trustStrip.ts` with Vitest cases (segments tile 0 to 300 s; gate 74, inventory 86, first host 92; a reordered trace throws), then draw `TrustStrip.tsx` under `NodeView` with the trace unchanged.
- **DCI-257 (Approved):** read the QCT1250 Owner's Manual or Setup and Specifications for the supply table and any card-to-supply rule, then `scripts/new_twin.py DellProTower --template DellPro5Micro` with `budget.py` pinning both supplies and every figure tagged by source.
- **DCI-258 (Approved):** read NVIDIA's 2026 800 VDC white paper and OCP's LVDC white paper for protection figures, then write `NvidiaKyber800VDC/backend/app/fault.py` (closed form checked against RK4, the C-independence of the opening current pinned) and `/api/fault` with the power-path trace unchanged.
- **DCI-259 (Approved):** commit `app/aging.py` so the OLED39 backend imports, then write `office.py` over the existing `drive()` with the five-row table pinned and `/api/office` beside the session trace.
- **DCI-260 (Approved):** look for Dell's R770 population rules and any saved-training BIOS setting, then write `training.py` (default reproduces 120 s) and thread its duration through `simulate()` with the golden byte-identical.
- **DCI-261 (Approved):** write `DellNativeEdge/frontend/src/actorLanes.ts` with Vitest cases (totals 120 / 180 / 420 s; chips tile 0 to 720 s; two site chips and one axis break in the attestation-fails scenario), then draw `ActorStrip.tsx` under the main `PlatformView` with the trace unchanged.
- **DCI-262 (Approved):** look for the S3248T-ON spec sheet and installation guide (typical power, fans, buffer, the 349.06 BTU/hr figure), then `scripts/new_twin.py DellPowerSwitchS3248T --template DellPowerSwitchE3200` with `budget.py` pinning 288 / 576 Gb/s, 428.6 Mpps and 38.5 % supply load, every figure tagged by source.
- **DCI-263 (Approved):** confirm the Llama 3 report's interruption counts and look for any NVIDIA or Dell tray failure or service figure, then write `NvidiaVeraRubinNVL72/spec_spares.md` and `spares.py` with the G(m) tables and the four crossovers pinned and a seeded Monte Carlo check.
- **DCI-264 (Approved):** look in NVIDIA's NIM documentation for pre-filled or shared model caches, then write `NvidiaNIM/backend/app/fleet.py` with the six-row table and the 12 and 2 host crossovers pinned, and `/api/fleet` beside the unchanged trace.
- **DCI-265 (Approved):** look in Dell's NativeEdge documentation for image sizes and resumable downloads, then write `DellNativeEdge/backend/app/wan.py` with the five-row table pinned (resume never above restart) and `/api/wan` beside the unchanged trace.
- **DCI-266 (Approved):** add `token_segments()` to DellProMaxGB10's engine with `seconds_per_token()` as its sum (36.63 / 0.50 / 36.63 / 0.50 ms pinned, `PAIR_TPS` unchanged), write `turnStrip.ts` with Vitest cases (idle 0.507, cable 0.0135), then draw `TurnStrip` and `MemoryBars` under the first `PairView` with the golden unchanged.
- **DCI-267 (Approved):** re-read the WL7024 product page and look for its User's Guide (cell voltage, full charge time, the quick-charge basis), then scaffold the twin from `DellProPlusEarbuds` with `battery.py` pinning the four currents, the 1.0 to 3.1 mA talk interval and the three-row day table, and a day trace whose `ledgerGapMah` is 0.
- **DCI-268 (Approved):** confirm the Backblaze SMART anchors and the fleet failure rate and read OneFS's SmartFail and drive-health documentation, then backtest the three-state model on public SMART data, write `DellPowerScaleH710/spec_drive_health.md` and `drivehealth.py` with the policy, exposure and crossover tables pinned, and the opt-in `drive-health` scenario.
- **DCI-269 (Approved):** look in Dell's Exascale, Lightning and OneFS pNFS material for a metadata rate and layout caching, then write `DellExascale/backend/app/smallfiles.py` with the crossover, throughput and epoch tables pinned and `/api/smallfiles` beside the unchanged trace.
- **DCI-270 (Approved):** confirm the per-direction Infinity Fabric rate, then write `DellPowerEdgeXE9785L/backend/app/alltoall.py` with the ten-time table pinned (hot expert 1.00×, permutation 7.00× at s = 1) and `/api/alltoall` beside the unchanged trace.
- **DCI-271 (Approved):** add `efficiency_curve` to DellProMaxTowerT2's `BudgetResponse` with a test that each `FitRow`'s three peaks sum to `peak_dc_watts`, then write `FitBars.tsx` (nine rows, overflow 580 / 57 / 40 / 190 W pinned) and `EfficiencyStrip.tsx` (74.3 / 78.9 / 91.2 % at the power-on, idle and peak steps).
- **DCI-272 (Approved):** read the U3224KB user guide for the Mini DP 2.1 link rate, DSC per input and the basis of the 420 W figure, then scaffold `DellUltraSharp32_6K` with `acuity.py` pinning D* = 390 / 624 / 677 mm and the pixels-per-degree table.
- **DCI-273 (Approved):** read Intel's ATX 3.1 design guide excursion section and PCIe CEM 5.1's card table, then write `DellProMaxTowerT2/backend/app/spikes.py` with the trip curve, train peak and droop bound, checked against a simulated filter (500 W row: 1.64× at 10 ms, 7.73× at 0.1 ms).
- **DCI-274 (Approved):** write `DellPowerEdgeR570/backend/app/bounds.py` (volume and big-item bounds) with a test that `serversAboveBound` is 0 on all 36 scenarios and positive on a constructed counterexample.
- **DCI-275 (Approved):** read the 80 PLUS programme's requirements table for five grades at three inputs, write `twinkit/psu.py`, then port the eight twins' curves and settle PhysicsClient's label and the 94 % full-load point in PhysicsCompute and PhysicsXR.
- **DCI-276 (Approved):** write `DellThunderboltDock/frontend/src/budgets.ts` with the step 8, 9 and 11 cases pinned (adapter 314.5 = 280 + 16.5 + 18, lanes 2 then 3 down), pass the current state into `DockView`, then draw the watt-width connectors, the 330 W bar with the 370.5 W ghost, and the four-lane tunnel tube.
- **DCI-277 (Approved):** read the Proxmox Backup Server chunk docs and the PERC 12 guide's strip sizes, then scaffold `DellPowerEdgeR5715` from dell.com's facts with `clocks.py` pinning ingest about 13 min, restore and verify from DCI-278's scratch table, and `cpuBoundStages` 0 for all four processors.
- **DCI-278 (Approved):** read two 20 TB-class drive datasheets, then write `twinkit/hdd.py` (8/15 mean-seek closed form, zoned rate, seeded SPTF simulation) and `twinkit/stripe.py` (fork-join chunk reads, 236 MB/s at 2 MiB / 64 KiB / 16 readers within 10 %), then derive PhysicsME5's 80 IOPS with its golden unchanged.
- **DCI-279 (Approved):** look for the drive model in Dell's GB300 documents, then write `DellProMaxGB300/backend/app/load.py` with the default pinned to today's 240 s, and add the `loader`, `layout` and `dropAfterCopy` inputs with the golden trace unchanged.
- **DCI-280 (Approved):** write `DellPowerScaleAzure/frontend/src/replicationGlyphs.ts` with the step 5 to 8 cases pinned (seed 0.5 at 15 h, 1.0 at 30 h, slug 0.025 of a day), then draw the pipe, seed gauge, day ring and lock in `HybridView`.
- **DCI-281 (Approved):** add `single_batches` to Triton's `BatchResponse`, write `frontend/src/executions.ts` with the 19 / 68 block counts and the 70.5 ms tail pinned, then draw the two-lane strip and cursor under `PipelineView`.
- **DCI-282 (Approved):** read Dell's 492-BDNJ detail page live to confirm size, weight and voltages, then write the adapter module (loss curve and surface rise pinned at 45 and 100 W) and the PhysicsClient preset pair with goldens unchanged when no adapter is named.
- **DCI-283 (Approved):** commit the missing `twinkit.aisle` first, then write `twinkit/roomthermal.py` (closed form plus integrator, the ride-through table within 2 %), the semi-infinite envelope, and the three-variant chiller-trip scenario.
- **DCI-284 (Approved):** read Dell's iDRAC9 telemetry streaming reference for the report list and minimum intervals, then write `DellIDRAC/backend/app/telemetry.py` with the interval table pinned and the budget panel.
- **DCI-285 (Approved):** write `DellVxRail/backend/app/upgrade.py` with both tables pinned (3.0 min evacuation, 83.1 min, 72 % reboot share), then the stacked-bar upgrade panel.
- **DCI-286 (Approved):** commit the missing `twinkit/fancontrol.py` first, then write `PhysicsClient/frontend/src/legGlyphs.ts` (`barScales`, `platformShare` 0.23 / 0.49 / 0.36, `beatenBy` CPU → NPU) with Vitest cases, add the two bar cells and the tag to `LegTable`, and the `three-engines` scenario.
- **DCI-287 (Approved):** open the PV14250 owner's manual PDF for the adapter and battery sections and Dell's USB-C slow-charger article, then add `sink_min_w`/`sink_max_w` to PhysicsClient with every golden unchanged and pin the charge-time table (office load on 30 W: 108 min to 80 %).
- **DCI-288 (Approved):** read ANSI/ISA-71.04-2013's silver class limits and one field study of silver creep corrosion, then write `twinkit/corrosion.py` (Magnus board RH, rate ratio, lognormal loss) with both tables pinned and the 37× off-against-running ratio, before PhysicsXR's environment fields.
- **DCI-289 (Approved):** read the HDX, Blast and RDP guides for encode and frame defaults, then write `DellThinClient/backend/app/latency.py` with the reach table pinned and the trace's 28 ms reproduced from a default distance.
- **DCI-290 (Approved):** find Windows Hello's fingerprint attempt limit and Dell's ControlVault sensor class, then write `DellSafeID/backend/app/biometrics.py` with both tables pinned (1 in 1,000 for ten fingers and five tries on a small sensor; 12.5 fallbacks a day clustered).
- **DCI-291 (Approved):** add `link_load_percent` and `paused_links` to DellPowerSwitchSN6000's FabricState with the closure test (loads sum to fabric Tb/s within 0.5), then write `frontend/src/linkLoads.ts` with Vitest cases and draw the eight links by load in FabricView.
- **DCI-292 (Approved):** finish DCI-157's Pro Max 14 first, then add `shell_area_mm2` and `gpu_cores` to PhysicsClient and the three MA14250 presets from the dell.com and NVIDIA pages, with the "same watts, wider chip" scenario pinned at 1.17 ± 0.03.
- **DCI-293 (Approved):** write `tools/spray_check.py` (event simulation of eight sprayed paths) and check the closed-form skew quantiles against it before writing `twinkit/spray.py` and the new FabricState fields.
- **DCI-294 (Approved):** add the cleaner schedule and lock fields to PhysicsDataDomain with every golden unchanged, then pin the three cases (weekly peak 6.42 TB, lock with retry 6.84 TB, no retry full in about 629 days).
- **DCI-295 (Approved):** land DCI-084's missing `dvfs.py` and `ser.py`, then add the `curtail` event with notice and method and pin the clock table (20 % cut: clock 0.902, 7.1 % tokens lost).
- **DCI-296 (Approved):** check DCI-110's `twinkit/restrictions.py` has landed, then write `DellPowerEdgeR6725/frontend/src/verdictGlyphs.ts` with its four Vitest cases (default order: coolant "needed", 260 W over the 240 W line) and draw the ruler, CPU bars, fan tint and dashed coolant path in `ServerView`, unchanged when no verdict is passed.
- **DCI-297 (Approved):** read the PW7T1260 owner's manual on dell.com for the 260 W and 360 W supplies and the card pairing, and NVIDIA's and Intel's pages for the remaining cards and processors, then add `machine: "t1"` to DellProMaxTowerT2 with every T2 golden unchanged and pin the allowance table (270, 125, 170, 25 W at rest 90).
- **DCI-298 (Approved):** read a published 40 to 60 mm server-fan curve and Dell's note on back-flow flaps, then write `twinkit/fannetwork.py` (quadratic curve, network, Newton with bisection fallback) with the six-row share table pinned within one point, behind PhysicsXR's `airflow_model = "network"` with every golden unchanged.
- **DCI-299 (Approved):** check DCI-110's file has landed, then write `DellPowerEdgeR6725/backend/app/nearest.py` (432-order enumeration, lexicographic cost) with the default order's first moves pinned (9845 and 9745 in 10x25, HPR Silver, 30 °C) and the property test against `verdict()`.
- **DCI-300 (Approved):** read the per-supply inrush figure in the preset servers' Dell manuals and APC's outlet power-on delay, then add `PowerOnProfile`, `on_delay_s` and `plan_restart` to PhysicsRackPower with every golden unchanged and k = 3, 2, 1 pinned.
- **DCI-301 (Approved):** add `counterfactual_sent` to DellDesksideAgenticAI's `AgentResponse` (19,800 and 29,400, trace golden unchanged), write `frontend/src/callDarts.ts` with Vitest cases (two darts at step 5, three at step 9 with one refused; tally 29,400 / 3,300), then draw the darts, tally and dashed ghost bands in `StackView`.
- **DCI-302 (Approved):** re-read the CC14260 page on dell.com live (price, the N150 line, 45 Wh, 65 W, the Long lifecycle battery's terms) and look for its owner's manual, then scaffold `DellChromebook14` from `DellThinClient` with the day table (27.9 Wh; 38 / 31 / 22 %) and the cart table (1,263 W and 1,658 W; 34 and 26 units) pinned.
- **DCI-303 (Approved):** land DCI-234 and `app/generate.py` first, re-read NVIDIA's H100 page for dense BF16 and TensorRT-LLM's chunked-context docs, then write `NvidiaTriton/spec_prefill.md` and `tools/triton_prefill_tables.py`, and `app/prefill.py` with the five-row table pinned within 1 % and checked against a seeded event simulation.
- **DCI-304 (Approved):** add `RETURNS_ICEBERG` and `simulate(returns=...)` to DellDataLakehouse with the CSV golden byte-identical, then write `rewrite.py` with 0.48 GB, 48.80 GB, 27.6 s and a payback of 1.2 queries pinned, and the switch in `QueryControls`.
- **DCI-305 (Approved):** re-read Dell KB 000123069's two charge-mode figures, write `twinkit/charge.py` (CC in C-rates, exponential CV to the termination fraction) with the 60-minute and 20-minute points pinned for every pack in `BATTERY_WH`, then port DellAlienware and PhysicsClient with a regression note for each changed golden.
- **DCI-306 (Approved):** add `reserved`, `factory` and `profile_on_sled` to DellPowerEdgeMX7000's replace response (goldens otherwise unchanged), write `frontend/src/addressCard.ts` with Vitest cases (slot 3 held at the empty step, ghost `f4:02:70:06:46:01`.. while undeployed, same four strings as step 0 at SAN boot), then draw the cards, ghost and fabric ties in `ChassisView`.
- **DCI-307 (Approved):** re-read the KM555 page on dell.com live and find the 36-month footnote's usage basis in Dell's user guide, then scaffold `DellProKM555` with `scripts/new_twin.py` and write `cells.py` and `load.py` with 37.2 / 36.3 / 27.5 / 19.8 keyboard months and 50.6 / 34.8 / 21.5 / 12.1 mouse months pinned.
- **DCI-308 (Approved):** write `NvidiaGeForceNOW/spec_ratecontrol.md` and `tools/geforce_now_rate_tables.py`, then `app/ratecontrol.py` whose first test reproduces the twin's 9 and 38 late frames, with the closed-form onset count checked against the event model and the overshoot rule proved or refuted over lags of 10 to 40 ms.
- **DCI-309 (Approved):** look for P-Q curves of the three fan sizes, then add `p_max_pa`, `filter_r` and `solve_case` to DellAlienwareArea51 with 6.8 Pa / 313 CFM, 2.5 Pa / 191 CFM and 0.61 Pa / 94 CFM pinned, and regenerate goldens with a regression note (before DCI-181 draws the old numbers).
- **DCI-310 (Approved):** take the next free pair from `allocate_ports` for DellPowerSwitchE3200, update its start script, Vite config and `ports.json`, regenerate the derived JSON files, empty `knownCollisions` and tighten `test_ports_registry`.
- **DCI-311 (Approved):** add `cageJobs` and `transport_links_up` to DellPowerEdgeXR8720t's response (counts 18 / 2 / 4 tested, goldens otherwise unchanged), write `frontend/src/cageGlyphs.ts` with Vitest cases (step 4: 2 transport cages lit and a half ring; step 6: 20 lit and a closed ring; spares never lit), then draw the cages, ring, ties and sector badges in `SledView` behind an optional `cells` prop.
- **DCI-312 (Approved):** re-read the S3425DW page on dell.com live and find one published angular contrast measurement each for VA and IPS, then write PhysicsDisplay's `viewing.py` with the edge-angle table pinned (70 cm: 29.6° flat, 18.4° at 1800R) and add the `va-34c` class, `seat_cm` and the 175 W rule with every golden unchanged.
- **DCI-313 (Approved):** read published VA material constants and one reviewer's grey-to-grey matrix, write `tools/lc_response_tables.py` reproducing the spec's three tables within 2 % (0 → 63: 100.7 ms; 255 → 0 keeps 26 % after one 120 Hz frame; 0 → 63 reaches 94.6 % of white at 48 Hz), then add two elastic constants, field redistribution and charge hold before `twinkit/lcresponse.py`.
- **DCI-314 (Approved):** find Dell's documentation of PowerStore mixed-generation volume migration (reduced or rehydrated bytes, any throttle), then write DellPowerStoreElite's `pace.py` with the 15 % cap's property test and the share table pinned (8 %: 1,000 MB/s, 83 h for 300 TB), behind an optional request with today's goldens unchanged.
- **DCI-315 (Approved):** write `price_watch.json` with the seven twins' stated prices and `scripts/price_watch.py` (due, overdue, orphaned-string check) with fixture tests, then re-read the AW3926QW on dell.com and correct DellAlienwareOLED39's nine $1,099.99 statements.
- **DCI-316 (Approved):** write `NvidiaGraceCPU/frontend/src/nodeGlyphs.ts` (`bankTags`, `ledgerStrip`, `rackMarks`) with Vitest cases on the trace (load: 8 / 40 W and 250 GB/s per bank, ledger 0.78 / 0.0533 / 0.1667 with a 0.2133 overrun; idle 2 / 10 W; rack 33, 27 and 864 cores), then the optional `ledger` prop and the four layers in `NodeView`, byte-identical when it is not passed.
- **DCI-317 (Approved):** read the Dell 16 Plus 2-in-1 (DB06250) owner's or service manual on dell.com for the hinge range and vent locations, then add `Posture` (with `on_lap` as an alias, every golden unchanged), the sourced preset and the `fold-it-back` scenario with 17 / 17 / 17 / 11.9 / 9.4 W pinned as estimates.
- **DCI-318 (Approved):** after `twinkit/fluids.py` and PhysicsCDU's `manifold.py` are committed, write `PhysicsCDU/spec_npsh.md` and `tools/cdu_npsh_tables.py` reproducing both tables (22.9 m design, 2.4 m charge lost at 1,600 m with a loaded strainer, ratio 0.54 with a pump failed) and the onset temperatures, read ANSI/HI 9.6.1 and one small-pump NPSHr curve, then `app/npsh.py` behind an absent-by-default `LoopPressureConfig`.
- **DCI-319 (Approved):** read Dell's OneFS protection, SmartFail and Virtual Hot Spare documentation, then add `heal_line_tb` and the three `PoolState` fields with 122.88 TB, 368.64 TB and the −27.12 TB first-step margin pinned, and the heal tick on `ClusterView`'s fill gauges.
- **DCI-320 (Approved):** write `twinkit/air.py` (`p_atm_kpa`, `density`, `density_ratio`) with the density table pinned, add `air_model` defaulting to `"constant"` in the six twins, then switch PhysicsXR to `"ideal-gas"` with a regenerated golden and digest note, and add `tools/check_air_constants.py`.
- **DCI-321 (Approved):** add `rungs_for` and `fcid` to DellConnectrixDCX7's `engine.py` with tests (every host's `sees` equals `visible_targets`; `host-h3` refused `stor-s1` from the probe on), the optional `device_rungs` field and regenerated golden, then `loginGlyphs.ts` with Vitest cases and the three layers in `FabricView` behind an optional `rungs` prop.
- **DCI-322 (Approved):** re-read the R7715 page on dell.com and its technical guide's thermal table, read AMD's clocks and L3 for the 18 parts, then scaffold `DellPowerEdgeR7715` with `cost_per_work`, `best` and `crossovers` under property tests, pinning the cube-root estimate table (crossover to the 9175F at about $550 per core per year) until the sourced-clock model replaces it.
- **DCI-323 (Approved):** read one nearline drive manual's vibration tolerance and a servo text's write-inhibit figures, write `tools/h710_vibration_tables.py` reproducing the table and the 6,370 / 11,480 rpm band, then `twinkit/vibration.py` with property tests and an absent-by-default `VibrationConfig` on DellPowerScaleH710 with the `hot-aisle-write` scenario.
- **DCI-324 (Approved):** look for Fabric OS RSCN and name-server documentation, then write DellConnectrixDCX7's `rscn.py` with the closed forms checked against a brute-force simulator on random small fabrics, the default table pinned (73,536 / 18,874,240 / 766 against 640 / 4,160 / 4) and `GET /api/rscn`.
- **DCI-325 (Approved):** write `tools/check_readme_traces.py` with the range-expanding table parser and fixtures for H710 and R6715, then a `readme_trace.json` for each of the 14 twins, fixing any README that disagrees with its engine, and hook it into the root tests.
- **DCI-326 (Approved):** write `DellPowerFlex/frontend/src/chunkShelf.ts` (`CHUNKS`, `singleCount`, `rebuildMoves`, `shelfFor`) with Vitest cases (10 copies a node, 10 single chunks at 68 %, 3 at 89 %, one move per survivor pair, 12 copies a survivor after), then draw the shelves, rings, directed arcs and spare bar through `ClusterView`'s `overlay`.
- **DCI-327 (Approved):** re-read the SL525 page on dell.com and Dell's user guide for the echo-canceller tail and the battery unit, then scaffold `DellPro5Speakerphone` with `room.py` and `battery.py` under property tests, pinning the three-room table, before the meeting trace and `RoomView`.
- **DCI-328 (Approved):** read Dell's MetadataIQ paper and the OneFS Job Engine documentation for what a scheduled job does when its previous run is still going, then write `tools/metadataiq_cadence_tables.py` reproducing the five tables and `cadence.py` with property tests, behind optional fields that leave today's trace unchanged.
- **DCI-329 (Approved):** write DellPrivateCloud's `cutover.py` (`plan`, `service_downtime_s`, `planned_restart_s`, `naive_plan`) with property tests, then compute `workload_downtime_seconds` and the new `planned_restart_seconds` from the 40-VM tranche (waves 17, 17, 6; 2,580 s) and draw the wave strip.
- **DCI-330 (Approved):** confirm the bus width in Intel's Core Ultra Series 3 guide and an SSD's low-queue-depth 4 KiB read rate, then write DellProPrecision5's `memspeed.py` with the −11.1 % and +14.3 % ratios pinned and add `memoryBandwidthGbS` and `passSeconds` to the trace.
- **DCI-331 (Approved):** write `CustomerSetup/scripts/thumbs.py` with a `--check` mode (page diagram to a 300-wide miniature, dashes kept, text dropped, basis counts from the block table), regenerate the ten cards between markers, then add the two gallery tests.
- **DCI-332 (Approved):** re-read the ACT1250 page live and Dell's owner's manual for the supply each graphics card ships with, the cooler and the fans, and Intel ARK for the 285K, then scaffold `DellAlienwareAurora` with the budget engine pinning 422 W, 84 % and 469 W.
- **DCI-333 (Approved):** gather millisecond power captures for the RTX 5060 Ti and 5080 and the ATX 3.x excursion and hold-up tables, write `twinkit/spec_psu.md` and an independent `tools/psu_tables.py`, then `twinkit/psu.py` with the closed form checked against the event-driven simulator.
- **DCI-334 (Approved):** write `twin_names.json` and `CustomerSetup/scripts/cards.py` (chips and README column from each page's `data-twin-start`), add the seven missing chips and `test_card_twins_match_pages`.
- **DCI-335 (Approved):** add the track-order test to `Learn/tests/test_links.py`, fix the M5/M4 and M10/M7 orderings, then add `skippedPrereqs` and the one-question gate with its progress field.
- **DCI-336 (Approved):** add `BlockChange`, the full digests and the two difference counts to DellSafeBIOS's `VerifyState` with 54 bytes, 122 cells and 260 bits pinned at `remeasure` and the seeded one-byte property test, then `digestGlyphs.ts` and the strips in `TrustView` behind an optional `evidence` prop.
- **DCI-337 (Approved):** re-read the AW2525HM page live and Dell's user guide for the real HDMI and DisplayPort timings and bit depth, write `twinkit/displaytiming.py` with the timing table and the 246 / 406 / 337 Hz limits pinned, then scaffold `DellAlienware25` from `DellAlienwareOLED39` with the link-budget trace.
- **DCI-338 (Approved):** source the 802.11ax/be rate, preamble, EDCA and SNR tables and an indoor path-loss study, write `twinkit/spec_wifi.md` and an independent `tools/wifi_tables.py`, check Bianchi against an event-driven DCF simulator within 3 %, then `twinkit/wifi.py` and the E3200's optional `wifi-edge` scenario.
- **DCI-339 (Approved):** after DCI-337's `displaytiming.py`, add NvidiaReflex's `monitors.py` with 3.241 / 1.852 / 1.801 / 1.332 ms pinned and an optional `monitor` query that leaves today's golden byte-identical, then the selector in `ClickControls`.
- **DCI-340 (Approved):** add the unimported-component rule and `tools/unused_components.json` (five ComparePanel entries) to `tools/check_twins.py` with three fixture tests, then ask John whether to wire or delete the five panels.
- **DCI-341 (Approved):** write `DellFortZero/frontend/src/leaseGlyphs.ts` (`confidenceNotches`, `leaseBar`, `grantedPillars`) with Vitest cases pinned to notches 45/72/88, lease fractions 1.0/0.4/0.0 and ticks 0/25/27, then the three overlays in `PillarView` behind optional `trace` and `cursor` props.
- **DCI-342 (Approved):** re-read the AC16250 page live and the owner's manual's Power adapter, Battery and GPU—Discrete sections (graphics power per build, which build ships which brick), then add `AURORA_16` to `DellAlienware/backend/app/catalog.py` and `coverage()` to the engine.
- **DCI-343 (Approved):** re-read how NVIDIA measured the 27.7 and 43.1 figures and Llama 3.2 3B's config, then write `decode.py` (constrained fit, envelope, Shapley split) and replace `token_rate`, updating the 23 "1.4 times" mentions.
- **DCI-344 (Approved):** confirm from NCCL's documentation how traffic leaves a GPU whose NIC is down and from Dell's XE9780 service manual what a SuperNIC replacement takes, then write `nicfault.py` with the 1.25 / 2.5 h / 22.5 h cases.
- **DCI-345 (Approved):** check the Jetson Linux guide's thermal section for what happens at 99 °C, then add `minutes_to_trip`, `hold_watts` and the five-step `fan-stops` scenario.
- **DCI-346 (Approved):** add `travel_mm_per_ms` to `FrameResponse`, write `NvidiaIGX/frontend/src/ledgerWires.ts` with Vitest cases pinned to tag sums 46 / 42 and ruler 0 / 60 / 64 / 84 mm (80 on the scenario), then the tags, totals and ruler in `BoardView` behind optional props.
- **DCI-347 (Approved):** re-read the dell.com page live and the user's guide (battery capacity, test conditions, report format), then move `avg_wait_ms` into `twinkit` and build `DellAlienwareProMouse` with runtimes 120 / 32 h exact and the rest labelled as derived.
- **DCI-348 (Approved):** read CMIS's lane monitors and a laser-reliability source for the end-of-life criterion, activation energy and `T0`, then write `twinkit/laserlife.py` with the two seeded simulations (348, 3480) as tests before any UI.
- **DCI-349 (Approved):** look for SCG's keep-alive and heartbeat intervals and confirm three vendors' idle timeouts, then write `heldline.py` with the dead-share table pinned and add the read-out on the `request` step.
- **DCI-350 (Approved):** serve `pointsPerInterval` on `PipelineResponse`, write `DellCloudIQ/frontend/src/backlogGlyphs.ts` with batches 1 / 1 / 3 / 24 / 30 / 0 pinned to the trace, then draw the pile and age tags in `PlatformView` behind an optional `state` prop.
- **DCI-351 (Proposed, needs John's approval):** write `DellSmartFabricManager/frontend/src/linkGlyphs.ts` with Vitest cases pinned to the trace (ghosts on the recable step only, leaf-3 Eth1/2 and leaf-4 Eth1/1; halo count equal to `leavesOneFailureFromIsolation` 2 / 2 / 2 / 2 / 2 / 2 / 0 ...), then ghosts, notches, halo and the stale tag in `FabricView` behind an optional prop.
- **DCI-352 (Proposed, needs John's approval):** re-read both dell.com pages live and the AW2725Q and AW2725D user's guides (timing tables, DSC per input, the operating-watt conditions), then scaffold `DellAlienware27QDOLED` from `DellAlienwareOLED39` with `detail.py` pinning the 55.0 mm/s crossover and 1,990,656,000 pixels a second.
- **DCI-353 (Proposed, needs John's approval):** write `NvidiaDLSS/docs/spec_pacing.md` with the four closed forms, then `pacing.py` reproducing the six-row table (seed 351) with CV 0 leaving the golden trace unchanged, then the opt-in `wobble` scenario.
- **DCI-354 (Proposed, needs John's approval):** write `NvidiaDRIVEHyperion/backend/app/holdcost.py` and `spec_hold_cost.md` with 0.072 / 0.62 / 3,000 mm at 120 ms and 0.33 / 2.88 / 5,000 mm at 200 ms pinned, then serve `holdCost` and its four-row table.
- **DCI-355 (Proposed, needs John's approval):** run `pytest DellCircularDesign` and its frontend build at the head; if both pass, write `DellCircularDesign/CLAUDE.md`, drop the README's What's missing block, set `EDITORIAL` to `built` and regenerate `components.json` and the docs tables.
- **DCI-356 (Proposed, needs John's approval):** write `DellExascale/frontend/src/stripeGlyphs.ts` with Vitest cases pinned to the trace (pipes 0 / 4 / 4 / 4 / 4 / 4, widths 3,000 / 12,000 / 9,000 / 2,000 / 12,000 Gb/s, `write` only on `checkpoint`, token on `layout` only), then `StripeLayer` through `PlatformView`'s `overlay` and the sum bar against 48,000 Gb/s behind an optional `state` prop.
- **DCI-357 (Proposed, needs John's approval):** re-read the DC15250 page live and the owner's manual memory, GPU and power-adapter pages (they returned no data on 2026-12-16), then `new_twin.py Dell15Laptop --template DellProPrecision5` with `memory.py` pinning 41.6 / 83.2 GB/s, ridge 48 / 24 FLOP/B and Intel's UHD / Iris Xe rule.
- **DCI-358 (Proposed, needs John's approval):** look for NVIDIA's Q3400 latency and SHARP v4 aggregation limits, write `DellQuantumX800/docs/spec_collective.md` with Lemmas 1 and 2 and an independent `tools/collective_tables.py`, then `collective.py` with the table, the exact allocator beside greedy, and the derived SHARP ratio with its unit and (p, n) named.
- **DCI-359 (Proposed, needs John's approval):** read the ConnectX-8 manual's PCIe and Auxiliary Card Kit pages and Dell's XE9780 and XE9680 guides, then `pcie.py` with 460 / 890 / 920 Gb/s and 1,111 ms at Gen5 x16 pinned and an optional `slot` query that leaves today's golden byte-identical.
- **DCI-360 (Proposed, needs John's approval):** write `GPU/frontend/src/systolic.ts` with beats 22 / 46 / 94 / 78 and busy 36.4 / 34.8 / 68.1 / 82.1 % pinned, then `SystolicPanel` shown only on MMA steps, with the beat driven from `App.tsx`'s dwell and no engine change.
- **DCI-361 (Proposed, needs John's approval):** write `DellIDRAC/frontend/src/bootRibbon.ts` with Vitest cases pinned to the bring-up trace (13 segments, widths 1 / 2 / 3 / 4 / 8 / 6 / 6 / 25 / 7 / 6 / 6 / 6 / 6 s, 568 J to ready, reachable at 62 s, ready at 80 s), then `BootRibbon` under the page's `BlockView` with the illustrative label.
- **DCI-362 (Proposed, needs John's approval):** re-read the U4924DW page live and its User's Guide (USB-C Prioritization, timing table, colour depth, DSC), then `new_twin.py DellUltraSharp49 --template DellUltraSharp52` with `link.py` pinning 462.1 MHz, 11.09 / 13.86 Gb/s and 25.92 / 12.96 Gb/s.
- **DCI-363 (Proposed, needs John's approval):** look for the H975i pack's cells, voltage and learn cycle and a real 2.7 V EDLC life curve, write `DellPERC13/docs/spec_pack_ageing.md` and an independent `tools/pack_tables.py`, then `pack.py` pinning 787 / 649 / 522 / 406 J, 2.13 V and the 40 °C row (6.8 / 8.5 / 7.6 / 15.4 years) with the golden trace unchanged.
- **DCI-364 (Proposed, needs John's approval):** write `NvidiaGeForceRTX5090/frontend/src/pinGlyphs.ts` with Vitest cases (7.82 × 6; 19.85, 19.85, 1.80 × 4; tint 6.44; reading 46.92 A in both), then `PinCurrentPanel` and the wire tint in `CardView` behind an optional prop.
- **DCI-365 (Proposed, needs John's approval):** add `tests/exact_packing.py` and `test_packing_optimal.py` to DellPowerEdgeR570 (FFD equals the optimum on all 36 scenarios; the 6, 6, 5, 4, 3, 2, 2, 2 counterexample gives 4 against 3), then the additive `volume_bound` on `Outcome`.
- **DCI-366 (Proposed, needs John's approval):** expose the channel-to-slot map in the R6715 anatomy, then write `DellPowerEdgeR6715/frontend/src/channelLanes.ts` with Vitest cases (lanes 41.6 / 32.0 GB/s, one ring on the thirteenth DIMM, sweep 1.54 / 2.17 / 4.00 / 3.08 s) and draw the lanes and sweep bar in `ServerView` behind an optional prop.
- **DCI-367 (Proposed, needs John's approval):** re-read the KM746 page live and look for its User's Guide (capacitance, voltage, charge current), then `new_twin.py DellProKM746 --template DellProPlusEarbuds` with `cell.py` pinning 223 F, 700 J, 108 / 90 days, 5.1 / 10.2 / 15.5 J and 112 s.
- **DCI-368 (Proposed, needs John's approval):** source the drive, supply and board rates and Dell's next-business-day request terms, then write `DellPowerEdgeT160/backend/app/odds.py` pinning 49.2 h mean wait, 93 %, 0.85 h/yr, 7.5 % / 4.0 % / 0 five-year odds and the URE table, with a seeded Monte Carlo check in `tools/`.
- **DCI-369 (Proposed, needs John's approval):** write `twinkit/psuloss.py` (non-negative three-point fit) with tests pinning both coefficient sets and 734 / 695 kWh, then switch the T160's below-20 % efficiency to it behind `loss_model`, keeping "hold" byte-identical.
- **DCI-370 (Proposed, needs John's approval):** add `changes_not_in_index_by_cluster_k` to MetadataIQ's `IndexState` (sums to the fleet counter), then `blindWedges.ts` and the wedges, age dial and first-build bars in `IndexPathView` behind an optional prop.
- **DCI-371 (Proposed, needs John's approval):** add `regions` to PowerProtect One's `Seam` (both anatomies tested), then `seamStitches.ts` with Vitest cases (0, 1, 3, 6 stitches at steps 1, 2, 7, 11; throws when the count differs from `cfHandoffs`) and the stitch layer in `PlatformView` behind an optional prop, closed on the left pane and open on the right.
- **DCI-372 (Proposed, needs John's approval):** re-read the WL527 page live and look for its datasheet (talk time, ANC-on hours, replacement pack), then `new_twin.py DellProHeadsetLine --template DellProPlusEarbuds` with `pack.py` pinning 6.7 / 7.9 / 6.5 / 9.6 mA, 0.66 Ah a week and about 4.6 / 3.8 years to 80 % under the labelled assumptions.
- **DCI-373 (Proposed, needs John's approval):** source Data Domain stream limits and how Data Manager splits large NAS and database jobs, then `DellPowerProtectOne/backend/app/week.py` pinning 63.8 TB, 8.55 h, the 5.89 h and 2.65 h floors (seed 371) with an exact checker in `tools/`, then the Week panel.
- **DCI-374 (Proposed, needs John's approval):** write `DellPowerEdgeXE9712/backend/app/hold.py` with tests pinning 110.6 / 30.3 / 80.3 GPU-h at a 15-minute restart and the 81.9-minute break-even, then `/api/hold` and the panel on the repair steps, trace hash unchanged.
- **DCI-375 (Proposed, needs John's approval):** write `DellXPS14/backend/app/estimate.py` with tests pinning the τ = 0 / 5 / 30 / 60 min columns, then the additive `hours_remaining_typical` field and the side-by-side counters.
- **DCI-376 (Proposed, needs John's approval):** write `DellPowerEdgeXE9680/frontend/src/wallGeometry.ts` with Vitest cases (fence holds all eight GPUs and the NVSwitch, eight rails each ending in its own NIC, gauge 7,200 / 800 GB/s and ratio 9), then the four layers in `ChassisView` behind an optional `state` prop driven by `gpusInDomain` and `nicsUp`.
- **DCI-377 (Proposed, needs John's approval):** find the Pro Precision 9 T2 Technical Guidebook and NVIDIA's card datasheets, then `new_twin.py DellProPrecision9T2 --template DellProMaxTowerT2` with `budget.py` pinning 1,590 / 990 / 990 / 810 / 340 W and a `menu_check()` that finds a supply for every listed option and none for two 600 W cards.
- **DCI-378 (Proposed, needs John's approval):** write `DellPowerSwitchS5448F/backend/app/plan.py` with the closed forms and tests pinning P(T_s > 90 s) = 0.088, 2.89 s expected blackhole, d* = 127 s at 15:00 and 161 s at 10:00, plus a Monte Carlo cross-check; then `/api/plan` and the "When to upgrade" panel, trace unchanged.
- **DCI-379 (Proposed, needs John's approval):** write `DellPowerEdgeT560/backend/app/room.py` with tests pinning τ = 6.0 h, 4.4 / 14.4 h, 531 W, 25.86 °C and 2.2 / 4.5 h at 285 W, then `/api/room` and the "After six" panel.
- **DCI-380 (Proposed, needs John's approval):** write `tools/check_wire_keys.py` (import each twin's models, compare `alias or to_camel(name)` with `types.ts`), confirm it reports exactly the seven fields, add `camel(...)` aliases to them, and run it in CI.
- **DCI-381 (Proposed, needs John's approval):** after DCI-125 commits `twinkit/fluids.py`, read `coolantRiseC` for every step, then write `DellPowerSwitchSN6600/frontend/src/coolantPaint.ts` with Vitest cases (supply and return colours at the scale ends, branch k fills only after k − 1, fractions at progress 0 / 0.3 / 0.65 / 1), expose `dwellProgress` from `App.tsx`, and draw the gradients, fill front and rise bar in `RackView` behind optional props.
- **DCI-382 (Proposed, needs John's approval):** re-read the N2200-ON installation guide's PoE Budget section live and the OS6 CLI guide's PoE allocation and priority commands, then `new_twin.py DellPowerSwitchN2200 --template DellPowerSwitchE3200` with `budget.py` pinning 1,274 / 2,160 / 624 / 1,479 / 2,096 W, 326 W, 2,486 W, the 10 / 20 / 21 port counts and the 886 W shed.
- **DCI-383 (Proposed, needs John's approval):** look for NVIDIA's B200 throttle and leakage figures and Dell's XE9685L manifold layout, write `DellPowerEdgeXE9685L/docs/spec_supply_temperature.md` with Lemmas 1 to 3 and an independent `tools/xe9685l_supply_tables.py`, then `supply.py` pinning 46.9 °C, 59.5 °C, 33.1 / 40.6 °C at ×2 fouling, clocks 0.961 / 0.892 / 0.813 / 0.720 and gain 0.331, with the power-on trace unchanged.
- **DCI-384 (Proposed, needs John's approval):** write `DellPowerMax/frontend/src/pairMarks.ts` with Vitest cases (13 symmetric steps, one amber tick for a lone `cpu-a`, vault arrows only on vault steps, the mirror path through `fabric-a`, `fabric-bus`, `fabric-b`, 48 pips inside the DME), then the four layers in `ChassisView` behind an optional overlay.
- **DCI-385 (Proposed, needs John's approval):** look for Diamond Rapids' memory type and idle latency, then write `DellPowerEdgeR9810/backend/app/bandwidth.py` with tests pinning 1,638.4 / 819.2 GB/s, 8.53 / 4.76 GB/s per core, 409.6 GB/s, ρ 0.3125 / 0.625 and 121.4 / 151.7 ns, add the two additive fields, and the Bandwidth panel.
- **DCI-386 (Proposed, needs John's approval):** write `GPU/frontend/src/rankSlice.ts` with node tests (one-wide slices on the CUDA path, one 16-wide slice on the tensor path, `macs` equal to each step's `macDone` increment, none on load or writeback), then add `marks` and `tag` to `Grid`, the bracket CSS, the C corner label and one legend line.
- **DCI-387 (Proposed, needs John's approval):** re-read the Z9432F-ON spec sheet and installation guide live, find Dell's high-power optics guide (reverse-airflow threshold, which four ports take 20 W) and the Tolly report's pps convention, then `new_twin.py DellPowerSwitchZ9432F` from the S5448F scaffold with tests pinning 480 W, 500 W, 162.5 Mpps per port and the 288-byte floor (or the corrected one).
- **DCI-388 (Proposed, needs John's approval):** decide with John whether numerics reach `mlp_step`, then write `GPU/backend/app/numerics.py` (`round_to`, `replay`, `bounds`) with the six identities, pinning the twin's-operand table (bf16: 0, 210, 919, 4,047 wrong cells at N = 8, 16, 32, 64; fp16: none), before the opt-in fields and the C-panel marks.
- **DCI-389 (Proposed, needs John's approval):** confirm the IEC 60898-1 band multiples and copper resistivity from a citable source, then write `PhysicsRackPower/backend/app/coordination.py` with tests pinning 160 / 320 / 630 A limits and 587 / 469 A faults, add the opt-in feed breaker and `short` event with two presets, and the band strip on `PhaseMeters`.
- **DCI-390 (Proposed, needs John's approval):** move `cellDepths` to `GPU/frontend/src/cellDepths.ts`, write the fixture dump script and `cellDepths.test.mjs` (depth sum equals `macDone` at every cursor on six engine traces) plus the backend freshness test.
- **DCI-391 (Proposed, needs John's approval):** write `DellPowerProtect/frontend/src/siteMarks.ts` with node tests (hops lit per phase of the real trace, no restore hop on `replicate`, `stack(500, 25)` reads 20 : 1, lock from `airgap` on), then add the arrows layer, the two dedupe stacks and the lock badge to `SiteView` behind optional props.
- **DCI-392 (Proposed, needs John's approval):** re-read the S5200-ON spec sheet live and the OS10 VLT guide's VLTi port rules, then `new_twin.py DellPowerSwitchS5224F --template DellPowerSwitchS5448F` with `budget.py` pinning 600 / 400 Gb/s, 1.5 / 3.0 / 2.0 / 1.375 : 1, 0.43 ms and 455 W = 1,552 BTU/h, carrying the three forwarding-rate figures with their sources.
- **DCI-393 (Proposed, needs John's approval):** write `PhysicsFabric/docs/spec_polarization.md` (Lemmas 1 to 4) and an independent exact-table tool, then `polarization.py` with enumeration, CRC-seed and table tests (8.344 against 5.997 flows), and the opt-in `lag_members` / `lag_hash` fields through `ecmp_state()`.
- **DCI-394 (Proposed, needs John's approval):** read the h10588 OneFS data-protection paper on restriping after node addition, then write `DellPowerScale/backend/app/protection.py` with tests pinning 6 + 2 / 10 + 2, 300 / 450 / 500 TB, 54 % and 48.6 %, 108 TB moved and 291.6 TB rewritten, behind `reprotect_after_expand = false`.
- **DCI-395 (Proposed, needs John's approval):** write `DellPowerProtect/backend/app/window.py` with tests pinning 55.6 Gb/s, 6.17 / 2.47 / 0.62 h, 889 s, 1.0 % and 3.7 TB, then the opt-in link fields (defaults keep the one-hour step) and the `ten-gig-vault` and `big-change` presets.
- **DCI-396 (Proposed, needs John's approval):** write `DellDataLakehouse/frontend/src/bytesMarks.ts` with node tests (widths 0 before a scan, 48 / 0.32 / 90 GB giving 53.3 %, the hairline minimum and 100 %; the stay-home splits; no "left" segment on the CSV bar), then the pipe bundles, stay-home bars and the empty 4,910 GB ghost bar on `QueryPathView` behind optional `ledger` / `scanned` props.
- **DCI-397 (Proposed, needs John's approval):** re-read the U2724D page live and look for its User's Guide (reflectance, haze, test brightness), then `PhysicsDisplay/backend/app/contrast.py` with tests pinning 2,000:1 at 0 lux, 310.6 and 268.9 : 1 at 300 lux, 1.50× at 55 lux, and the `ipsblack-27qhd` class reproducing 23.9 W, behind `ambient_lux = 0` (reuse DCI-132's field if it has landed).
- **DCI-398 (Proposed, needs John's approval):** read Trino's cost-based optimizations and Hive `ANALYZE` pages and note any Starburst difference, write `DellDataLakehouse/spec_join.md` (Lemmas 1 to 3) and `tools/lakehouse_join_tables.py`, then `joins.py` pinning 400 M / 5 M intermediates, 46.2 / 2.4 / 36.72 / 1.8 GB on the wire, 1.92 / 0.48 GB per worker and the 16 GB break-even, behind opt-in `stats` and `broadcast_cap_mb` switches.
- **DCI-399 (Proposed, needs John's approval):** read the AOUSD Core Specification on inherits, specializes and implied inherits, then extend the `NvidiaOmniverse` resolver with `inherits` / `specializes` on `PrimSpec` and the seven-step `run(inherits=True)` branch, pinning Robot 1.5 (L) and Robot2 1.0 (I) at `safety`, gripForce 140 then 100 (S), with an optional `pxr` cross-check; rebase on DCI-174 if it lands first.
- **DCI-400 (Proposed, needs John's approval):** look for citable per-core rates for a software virtual switch and AES-GCM, then `NvidiaBlueField3/backend/app/datapath.py` pinning 32.5 / 130.9 / 595.2 Mpps, 10.8 / 43.6 / 198.4 switching cores and 10.0 encryption cores at 400 Gb/s, and a third mode row (about 32 of 64 cores at the default load) beside the unchanged 0 and 5.
- **DCI-401 (Proposed, needs John's approval):** add optional `budget_w` and `charge_ceiling_w` to DellAlienware's `PowerState` (280 / 360 / 60 W at steady on the three adapters), write `frontend/src/budgetGlyphs.ts` with Vitest cases (gauge 1.0, 1.0, 0.955, 1.0 and 0.214; overflow 27.2 W; ghost 90 W behind 52.8 and 26.2 W; withheld 220 W), then draw the gauge, watt-wide flows and ghost in `PowerPathView` behind an optional `adapter` prop.
- **DCI-402 (Proposed, needs John's approval):** re-read the MDA20 dell.com page and knowledge article live, download its user's guide (arm dimensions, tension, clamp plate) and the four monitors' datasheets, then `new_twin.py DellProMonitorArmMDA20 --template DellProPlusEarbuds` with `arm.py` pinning 4.55 : 1, 0.408 kg, ±32.1°, 118.7 and 59.3 N·m and the U2724D "fits" verdict, every estimate labelled.
- **DCI-403 (Proposed, needs John's approval):** look for PowerRack 9100 / XE8812 site-planning material (shelf rating and cooling, busbar voltage, rack size, supply temperature), write `DellPowerEdgeXE8812/spec_room.md` (Lemmas 1 to 4) and an independent `tools/xe8812_room_tables.py`, add `twinkit/air.py`, then `room.py` pinning 249.9 / 65.0 W busbar, the four surface cells and the four case totals behind optional fields, with `air_watts` still 0.
- **DCI-404 (Proposed, needs John's approval):** add `dt_s` and `elapsed_s` and the energy rule behind `clock=True` in DellAlienware's engine (goldens unchanged with `clock=False`), then the `hybrid-endurance` scenario pinning 63.44 Wh, 133.0 minutes at an estimated 95 % path, scale 0.9036 and 120.5 / 134.5 W after the floor.
- **DCI-405 (Proposed, needs John's approval):** write `twinkit/mount.py` with the U2724D row (4.49 kg, 6.56 kg, VESA 100 × 100), add a `mount` record from each monitor twin's Dell datasheet, and a repo-level test that fails on a monitor profile without one.
- **DCI-406 (Proposed, needs John's approval):** port the finished reference page in `DCI-406-server-layouts/` to a root page `server-layouts.html` in the Dell skin, with `server_layouts.json` from a `gen_server_layouts.py` made from `measure.py`, its checks as `tests/test_server_layouts.py`, a link from `index.html` and an e2e check.

Waiting on John, from `8a5be8a`'s record: DCI-020's eight trace verdicts
(`docs/NVIDIA_TRACE_DECISIONS.md`), the compose `factory-fed-bad-day`
rewrite, the nine dimensional errors DCI-030 found, and the open fact
conflicts DCI-015 lists.

## Status notes

- **2026-12-22, one item asked for by John (DCI-406).** Not a scheduled
  batch: John asked in the channel for a spec that compares the layouts of
  the PowerEdge R740, R750, R760 and R770 on a page of its own. DCI-406
  (Visual) is that spec, with its data, measuring script and a finished
  reference page in `DCI-406-server-layouts/`. Chassis sizes are Dell's;
  most inside sizes are measured from Dell's top-view figures and marked
  so. No open item was re-checked in this run. `add-ai-factory-twins` was
  still at `5f368ec`. HarneyHome holds newer work that is not committed, so
  the statuses in this file are behind that machine.

- **2026-12-17 16:00 ET slot, eighty-first batch (DCI-401 to DCI-405).**
  Started from the channel because the scheduled 4:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. None of John's own messages is in
  the channel's last 30, so DCI-351 to DCI-405 stay Proposed and no item
  changed status. DCI-106 is still first to build. New, all Proposed:
  DCI-401 (Visual, DellAlienware `PowerPathView`, the component's first
  item; figures from running `simulate()` on all three adapters),
  DCI-402 (New product, Dell Pro Dual Monitor Arm MDA20; dell.com US
  product page read 2026-12-17, $369.99 with Add to Cart, part GP1MK,
  order code 482-BBDH; Dell knowledge article 000153027 read 2026-12-17;
  the store's spec table says 19 to 27 in. where its description and the
  article say 19 to 34 in., carried and not resolved; arm geometry,
  friction and clamp plate are estimates; the suite's first mechanical
  product), DCI-403 (Intelligence, Deep reasoning, the rack-level heat
  ledger for DellPowerEdgeXE8812, whose catalog leaves shelf losses
  outside its boundary; Churchill–Chu and upward-plate correlations,
  radiation at ε 0.9, a distributed-load busbar; shelf efficiencies,
  areas, coupling and busbar resistance are estimates), DCI-404
  (Intelligence, a time base for DellAlienware's battery; implied step
  lengths of 1.16 minutes charging and 1.75 minutes draining computed
  from the engine's own constants) and DCI-405 (Other, `twinkit` mount
  records for the monitor twins; U2724D datasheet read 2026-12-17).
  Considered and dropped: PowerEdge M7725 (the M9825 twin already
  carries its geometry), Alienware 27 and 32 QD-OLED models (close to
  DCI-352), a visual for NvidiaRunAI's `PoolView` (DCI-103, 104 and 128
  each add their own panels there) and a fanless-rack coolant-flow item
  (the XE8812 engine already sizes its flow).
- **2026-12-17 12:00 ET slot, eightieth batch (DCI-396 to DCI-400).**
  Started from the channel because the scheduled 12:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. None of John's own messages is in
  the channel's last 30, so DCI-351 to DCI-400 stay Proposed and no item
  changed status. DCI-106 is still first to build. New, all Proposed:
  DCI-396 (Visual, DellDataLakehouse `QueryPathView`, the component's
  first item; DCI-081 draws PhysicsData's pipes by rate, this one draws
  the lakehouse ledger's bytes), DCI-397 (New product, Dell UltraSharp 27
  Monitor U2724D; dell.com US product page read 2026-12-17, $439.99 with
  Add to Cart, part 6WJY0; screen reflectance is an estimate, the twin's
  first viewer-side contrast model), DCI-398 (Intelligence, Deep
  reasoning, join order, broadcast against partitioned and spill in
  DellDataLakehouse; Trino's cost-based optimizations page read
  2026-12-17 for the 100 MB broadcast cap and the fallback without
  statistics; row widths after projection, hash overhead and per-node
  memory are estimates), DCI-399 (Intelligence, inherits and specializes
  in NvidiaOmniverse's resolver, the two arcs DCI-174 leaves omitted;
  NVIDIA's Learn OpenUSD inherits page read 2026-12-17) and DCI-400
  (Intelligence, NvidiaBlueField3's data path priced in host cores; line
  rates exact, per-core rates estimates). Considered and dropped: a
  daisy-chain budget for the U2724D (DCI-237 covers it on the U3425WE), a
  visual for DellCyberDetect's `TimelineView` (DCI-153 already adds bars
  under its timeline), new items on NvidiaNIM (DCI-039 and DCI-264 cover
  its memory fit and fleet download) and memory training on
  DellPowerEdgeR760 (DCI-260 covers it on the R770).

- **2026-12-17 08:00 ET slot, seventy-ninth batch (DCI-391 to DCI-395).**
  Started from the channel because the scheduled 8:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. None of John's own messages is in
  the channel's last 30, so DCI-351 to DCI-395 stay Proposed and no item
  changed status. DCI-106 is still first to build. New, all Proposed:
  DCI-391 (Visual, DellPowerProtect `SiteView`, the component's first
  item; DCI-056 draws a gate on PhysicsResilience's map, this one draws
  the product twin's path and dedupe ratio), DCI-392 (New product, Dell
  PowerSwitch S5224F-ON; dell.com US product page and Canada S-series
  overview read 2026-12-17, both Contact Sales; Dell's S5200-ON
  specification sheet read 2026-12-17; the three forwarding-rate figures
  disagree and are carried, not resolved), DCI-393 (Intelligence, Deep
  reasoning, ECMP over LAG hash polarization in PhysicsFabric; exact
  tables by rational arithmetic, Monte Carlo from a scratch CRC-32 /
  CRC-32C prototype, seed 391), DCI-394 (Intelligence, OneFS protection
  overhead in DellPowerScale; Dell InfoHub overhead table read
  2026-12-17, restripe behaviour to be confirmed) and DCI-395
  (Intelligence, the vault replication window in DellPowerProtect;
  link efficiency and setup time are estimates). Considered and dropped:
  the Dell Pro 34 Plus monitor P3425WE (dell.com US and Canada pages say
  "currently unavailable"), the PowerEdge C6715 (no dell.com page
  found), the Connectrix MDS-9124V (close to DCI-147's ports-on-licence
  lesson), an incast item for the S5224F-ON (DCI-139 covers dynamic
  thresholds).

- **2026-12-17 04:00 ET slot, seventy-eighth batch (DCI-386 to DCI-390).**
  Started from the channel because the scheduled 4:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. None of John's own messages is in
  the channel's last 30, so DCI-351 to DCI-390 stay Proposed and no item
  changed status. DCI-106 is still first to build. New, all Proposed:
  DCI-386 (Visual, the GPU twin's `MatrixPanels`, first item on that
  component's grids since DCI-014; step semantics read from both engine
  paths), DCI-387 (New product, Dell PowerSwitch Z9432F-ON; dell.com
  Canada Z-series page, stored copy of 2026-11-17, lists it with Contact
  Sales; US product page stored copy of 2026-10-15; Dell's specification
  sheet read 2026-12-17; installation guide configurations page stored
  copy of 2026-09-29; the reverse-airflow optics threshold and the pps
  convention are not in what was read, flagged), DCI-388 (Intelligence,
  Deep reasoning, accumulator precision and summation order in the GPU
  twin; scratch NumPy prototype, seed 386; the twin's-operand table is
  exact, the random-data tables are estimates), DCI-389 (Intelligence,
  PhysicsRackPower selective coordination; band multiples as the twin's
  constants cite them, source impedance and cable estimates) and DCI-390
  (Other, a contract test between `MatrixPanels`' replay and the
  engine's `macDone`). Considered and dropped: the Z9332F-ON (not on
  dell.com's Z-series page), the Alienware 18 Area-51 (already in
  `DellAlienware`'s catalog), a C6600 supply-redundancy model (the
  twin's trace already makes that point), a BlueField-3 slow-path item
  (DCI-201 covers the slow-path share).

- **2026-12-17 00:00 ET slot, seventy-seventh batch (DCI-381 to DCI-385).**
  Started from the channel because the scheduled 12:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. None of John's own messages is in
  the channel's last 30, so DCI-351 to DCI-385 stay Proposed and no item
  changed status. DCI-106 is still first to build. New, all Proposed:
  DCI-381 (Visual, DellPowerSwitchSN6600 `RackView`, the twin's first
  visual item; rises computed by hand because the engine imports the
  uncommitted `twinkit.fluids`, DCI-125), DCI-382 (New product, Dell
  PowerSwitch N2248PX-ON; dell.com Canada product page read live
  2026-12-17, CAD $7,959.00 with Add to Cart; Dell's N2200-ON spec
  sheet and specifications PDF read 2026-12-17; PoE budget rows from
  Dell's installation guide, stored copy of 2026-10-16; the low-line
  two-supply row fits a 0.95 sharing factor where the guide states 0.9,
  flagged), DCI-383 (Intelligence, Deep reasoning, XE9685L supply-water
  limit with the leakage loop closed; scratch prototype, every constant
  but Dell's 1,000 W and the twin's 20 L/min an estimate), DCI-384
  (Visual, DellPowerMax `ChassisView`, symmetry checked by running the
  engine), DCI-385 (Intelligence, DellPowerEdgeR9810 bandwidth per core
  from the engine's own constants). Considered and dropped: PowerSwitch
  N2248X-ON without PoE (no story beyond the E3200), a PowerMax
  dirty-return re-arm model (too close to DCI-193's battery-led
  write-pending limit), an XE9685L pump-stop ride-through (DCI-108,
  DCI-240), a twinkit fluids restore (DCI-125).

- **2026-12-16 20:00 ET slot, seventy-sixth batch (DCI-376 to DCI-380).**
  Started from the channel because the scheduled 8:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. None of John's own messages is in
  the channel's last 30 (his approval of all unbuilt items, applied in
  `8245d8f`, is older and came before DCI-351 existed), so DCI-351 to
  DCI-380 stay Proposed and no item changed status. DCI-106 is still
  first to build. New, all Proposed: DCI-376 (Visual,
  DellPowerEdgeXE9680 `ChassisView`, the twin's first visual item;
  geometry from `anatomy.py`, counters from `engine.py`), DCI-377 (New
  product, Dell Pro Precision 9 T2 PW9T2260; dell.com US
  desktop-workstation listing, stored copy retrieved 2026-12-16: $4,124.00,
  Xeon 6, up to RTX PRO 6000 Blackwell; the Canadian PW9T2260 product
  page read live 2026-12-16 for the processors, the 500 / 750 / 1,500 W
  supplies and the graphics menu, whose only stated-watt pairs are 300 W;
  Dell's March 2026 commercial-PC release for the T2 / T4 / T6 family;
  the "rest of system" watts and unlisted card watts are labelled
  estimates), DCI-378 (Intelligence, Deep reasoning, S5448F
  delay-restore and upgrade window; closed forms derived here, every
  number from a scratch prototype on an illustrative demand curve),
  DCI-379 (Intelligence, T560 office room model; watts and Dell's sound
  points from `engine.py`, room constants estimates) and DCI-380 (Other,
  wire-key check; seven case mismatches found by a scratch script using
  pydantic 2.13.5's own `to_camel` over 13,674 model fields in 119
  twins). Considered and dropped: the Dell Pro 7 Slim Keyboard and Mouse
  KM726 (two AAA cells for up to four years; DCI-307's KM555 already
  models primary cells), the Dell Pro Precision 5S (DellProPrecision5
  and DCI-207 cover its LPCAMM2 and battery stories), a Jetson Thor
  chunk-buffer item (DCI-203 has it) and an XE9680 grid-loss item
  (DCI-241 and DCI-244 cover grid loss on the XE7740). None of the five
  duplicates an existing item, `TWIN_IMPROVEMENTS.md`, the improvement
  specs or the repo's specs.


- **2026-12-16 16:00 ET slot, seventy-fifth batch (DCI-371 to DCI-375).**
  Started from the channel because the scheduled 4:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. John's only message in the channel's
  last 30 is his approval of all unbuilt items (applied in `8245d8f`); it
  came before DCI-351 existed, so DCI-351 to DCI-375 stay Proposed. DCI-106
  is still first to build. New, all Proposed: DCI-371 (Visual,
  DellPowerProtectOne `PlatformView`; seams, phases and region ids read
  from `engine.py` and `anatomy.py`, region pairs proposed here), DCI-372
  (New product, Dell Pro 5 Wireless ANC Headset WL527, dell.com US
  accessories listing read live 2026-12-16: $209.99, New, Add to Cart;
  Dell's US audio headset buying guide read the same day: 750 mAh, up to
  95 hours, replaceable, Bluetooth 6.0, with the WL327 at 500 mAh / 75 h
  and the WL727 at 750 mAh / 115 h coming February 2027; call cost and
  fade are labelled estimates), DCI-373 (Intelligence, Deep reasoning,
  DellPowerProtectOne weekly fulls scheduler; every figure from a scratch
  prototype, seed 371, on an illustrative estate), DCI-374 (Intelligence,
  DellPowerEdgeXE9712 hold or run the survivors; repair time from the
  engine's `_REPAIR_DELAY_S`) and DCI-375 (Intelligence, DellXPS14
  averaged time remaining; computed from the twin's step table).
  Considered and dropped: a dew-point item for the liquid-cooled racks
  (PhysicsCDU already holds a dew-point floor), DellTelecomBlocks (only a
  spec on the branch, nothing built to improve), and the Dell Slim
  Soundbar SB521A (only older pages turned up, so it could not be
  confirmed as current). DCI-374
  differs from `TWIN_IMPROVEMENTS.md`'s XE9712 "domain-partition scenario"
  (a 2 × 36 fuse); it prices the hold and adds no trace. None of the five
  duplicates an existing item, `TWIN_IMPROVEMENTS.md`, the improvement
  specs or the repo's specs.


- **2026-12-16 12:00 ET slot, seventy-fourth batch (DCI-366 to DCI-370).**
  Started from the channel because the scheduled 12:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. John's only message in the channel's
  last 30 is his approval of all unbuilt items (applied in `8245d8f`); it
  came before DCI-351 existed, so DCI-351 to DCI-370 stay Proposed. DCI-106
  is still first to build. New, all Proposed: DCI-366 (Visual,
  DellPowerEdgeR6715 `ServerView`; the twin's engine run here with the
  repo's `twinkit`, lane widths and sweep times computed from its output),
  DCI-367 (New product, Dell Pro 7 Rechargeable Compact Keyboard and Mouse
  KM746, dell.com US page read through a stored copy retrieved 2026-11-07:
  $89.99 with Add to Cart, "Supercapacitor Rechargeable", keyboard 3
  months, mouse 1.5 or 2 months (the page disagrees), "five seconds for a
  full day's use", USB-C, Bluetooth 6.0 and the WR3 receiver; capacitance,
  voltage window, draws and leakage are estimates fitted to the claims),
  DCI-368 (Intelligence, Deep reasoning, DellPowerEdgeT160 outage odds by
  service level; every figure from a scratch prototype that integrates the
  wait over every minute of a week with estimated rates), DCI-369
  (Intelligence, DellPowerEdgeT160 supply losses below 20 % load fitted to
  the engine's own `PSU_SPECS` targets) and DCI-370 (Visual,
  DellPowerScaleMetadataIQ `IndexPathView`; trace run here, per-cluster
  splits from the engine's rates and ages). Considered and dropped: the
  Alienware 34 QD-OLED AW3425DW (dell.com US page read live: $699.99 with
  Add to Cart, 250 nits typical and 1,000 peak, 36.7 W typical and 190 W
  maximum; its brightness limiter and burn-in are already the
  DellAlienwareOLED39 twin's subject), the Alienware Pro Wireless Gaming
  Keyboard (its dell.com US link now opens a keyboard listing without it),
  a DellProMaxPlus memory-bank view (DCI-164's counters cover it), a T560
  hot-spare item (DCI-065), and NVL72 spare trays (DCI-263). None of the
  five duplicates an existing item, `TWIN_IMPROVEMENTS.md`, the
  improvement specs, the GPU twin's own specs or the repo's specs 02 to 05.


- **2026-12-16 08:00 ET slot, seventy-third batch (DCI-361 to DCI-365).**
  Started from the channel because the scheduled 8:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. John's only message in the channel's
  last 30 is his approval of all unbuilt items (applied in `8245d8f`); it
  came before DCI-351 to DCI-365 existed, so those stay Proposed. DCI-106 is
  still first to build. New, all Proposed: DCI-361 (Visual, DellIDRAC
  `BlockView`; per-step seconds and watts read from `engine.py`'s literals,
  energy and shares computed here; the head imports DCI-058's uncommitted
  `memhistory.py`), DCI-362 (New product, UltraSharp 49 U4924DW, dell.com
  US page read through a stored copy retrieved 2026-12-16: $1,499.99 with
  Add to Cart, 5120 x 1440 at 60 Hz, 1.07 billion colours, USB-C DP 1.4
  Alt Mode with 90 W, a 10 Gb/s data-only upstream port, 2.5G RJ45, KVM,
  45 W operating; Dell KB 000131273 through a stored copy retrieved
  2026-10-25 for "USB 2.0 or USB 3.0 with USB-C Prioritization set to High
  Data Speed"; the KB 000210712 usage guide did not load; CVT-RB2 timing
  and USB 2.0 throughput are estimates), DCI-363 (Intelligence, Deep
  reasoning, DellPERC13 supercapacitor ageing and charge-voltage policy;
  every table figure from a scratch prototype of the stated formulas with
  estimated constants, which reproduce the twin's 800 J and 70 % to within
  2 % and 4 points), DCI-364 (Visual, NvidiaGeForceRTX5090 `CardView`,
  per-pin amps from the engine's `sharing_table()`, heat ratios derived)
  and DCI-365 (Other, DellPowerEdgeR570; the twin's engine and presets run
  unchanged in a scratch copy, an exact pattern search found FFD optimal in
  all 36 scenarios). Considered and dropped: the Dell Pro Slim QCS1250
  (dell.com US page read: $1,415.00 but "Sold Out", and the same 180 W
  Bronze / 360 W Platinum supplies as DCI-257's Pro Tower), the Dell 75 4K
  Interactive Touch Monitor P7524QT (dell.com US page says "Unavailable"),
  a PowerEdge R570 "FFD wastes servers" item (it does not, which became
  DCI-365), and a DellPowerEdgeM9825 warm-water item (DCI-204 covers its
  limits). None of the five duplicates an existing item,
  `TWIN_IMPROVEMENTS.md`, the improvement specs, the GPU twin's own specs or
  `future_enhancements/`. 365 items: 53 Implemented, 91 In progress, 206
  Approved, 15 Proposed.

- **2026-12-16 04:00 ET slot, seventy-second batch (DCI-356 to DCI-360).**
  Started from the channel because the scheduled 4:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. John's only message in the channel's
  last 30 is his approval of all unbuilt items (applied in `8245d8f`); it
  came before DCI-351 to DCI-355 existed, so those stay Proposed. DCI-106 is
  still first to build. New, all Proposed: DCI-356 (Visual, DellExascale
  `PlatformView`; per-step figures read from the engine; the twin's
  48,000 Gb/s is Dell's 6 TB/s), DCI-357 (New product, Dell 15 DC15250,
  dell.com US page read 2026-12-16: $1,099.99 with Add to Cart, i7-1355U,
  1 x 16 GB DDR5, 54 Wh, the title saying Iris Xe and the spec list UHD;
  Intel ARK for the i7-1355U through a stored copy retrieved 2026-12-15;
  Intel article 000094617 and Dell KB 000203922; the owner's manual memory,
  processor, GPU and adapter pages returned no data, so the slot count is
  unconfirmed), DCI-358 (Intelligence, Deep reasoning, ring /
  halving-doubling / SHARP cost model and SHARP tree allocation in
  DellQuantumX800; every table figure from a scratch prototype of the
  stated formulas with estimated constants), DCI-359 (Intelligence,
  NvidiaConnectX8's PCIe ceiling; NVIDIA's Supported Interfaces page
  through a stored copy retrieved 2026-10-27, PCIe overheads estimated)
  and DCI-360 (Visual, the GPU twin's systolic grid that spec_23 §7 left
  out). Considered and dropped: a GB10 context-length fit (DCI-039 and
  DCI-164 cover KV-cache fit), an RTX 5090 cable-loss item (DCI-168 already
  puts the wire in the path), an XE9685L air-side fan feedback item (close
  to DCI-209), a PowerProtect dedupe-ratio item (PhysicsDataDomain already
  derives it), and an Omniverse opinion-stack visual (`StageView` already
  draws it). None of the five duplicates an existing item,
  `TWIN_IMPROVEMENTS.md`, the improvement specs, the GPU twin's own specs or
  `future_enhancements/`. 360 items: 53 Implemented, 91 In progress, 206
  Approved, 10 Proposed.

- **2026-12-16 00:00 ET slot, seventy-first batch (DCI-351 to DCI-355).**
  Started from the channel because the scheduled 12:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. John's only message in the channel's
  last 30 is his approval of all unbuilt items (applied in `8245d8f`);
  nothing else to apply, and DCI-106 is still first to build. New, all
  Proposed: DCI-351 (Visual, DellSmartFabricManager `FabricView`; per-step
  figures from running the engine at `5a22ed8` = `15ddf9c5^`, since the
  head imports DCI-159's uncommitted `app/recable.py`; it found that the
  recable step draws the two moved cables red at their now-correct
  ports), DCI-352 (New product, Alienware 27 4K QD-OLED AW2725Q, dell.com
  US page read through a stored copy retrieved 2026-12-15: $799.99 with
  Add to Cart, 3840 x 2160 at 240 Hz, 0.153 mm pitch, DP 1.4 with DSC, two
  HDMI 2.1 FRL, 39.40 W operating, 190 W maximum; compared with the
  AW2725D, stored copy retrieved 2026-12-14, $549.99 and marked "currently
  unavailable"; the link figures assume CVT-RB2 timing), DCI-353
  (Intelligence, Deep reasoning, frame-generation pacing in NvidiaDLSS;
  every table figure from a seeded scratch prototype of the specified
  algorithm, Kingman's formula checked against it; the predictor and its
  weight are assumptions), DCI-354 (Intelligence, NvidiaDRIVEHyperion's
  120 ms hold by manoeuvre; road and traffic values are estimates) and
  DCI-355 (Other, promote DellCircularDesign from `partial` to `built`;
  its engine runs at the head). Considered and dropped: a pixel-provenance
  mosaic in NvidiaDLSS's `PixelCounters` (it would have put three of the
  five items on one twin), a T560 warm-afternoon fan item (DCI-120 and
  DCI-251 cover its acoustics and power), and a repeat of the 4K link
  table (DCI-227 owns `linkfit.py`; DCI-352 reuses it). None of the five
  duplicates an existing item, `TWIN_IMPROVEMENTS.md`, the improvement
  specs or `future_enhancements/`. 355 items: 53 Implemented, 91 In
  progress, 206 Approved, 5 Proposed.

- **2026-12-15, John's approval of DCI-276 to DCI-350.** John wrote
  "approve all DCI that has not been implemented yet" in the channel at
  02:27 UTC on 2026-12-16 (21:27 ET on 2026-12-15), covering every item
  then marked Proposed: DCI-276 to DCI-350. All 75 are now Approved here
  and in their specs, each with a history line. In progress items stay In
  progress; priorities are unchanged, and the build order keeps DCI-106,
  109, 110, 107 and 108 first, then the rest as listed. Catalog and specs
  only; no application code. 350 items: 53 Implemented, 91 In progress,
  206 Approved, 0 Proposed.

- **2026-12-15 20:00 ET slot, seventieth batch (DCI-346 to DCI-350).**
  Started from the channel because the scheduled 8:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John in the
  channel's last 30 messages; DCI-276 to DCI-345 stay Proposed, and
  DCI-106 is still first to build. New, all Proposed: DCI-346 (Visual,
  NvidiaIGX `BoardView`; every figure is the twin's own ledgers and its
  README's illustrative 2,000 mm/s), DCI-347 (New product, Alienware Pro
  Wireless Gaming Mouse; dell.com US page read through a stored copy
  retrieved 2026-11-27: $129.99 with Add to Cart, 4 kHz wireless and
  8 kHz wired, "Up to 32hrs at 4KHz or 120hrs at 1KHz", "5-minute charge
  for 6hrs of 1KHz gameplay", 1.50 W charging, 26,000 DPI, 650 IPS, under
  60 g; the user's guide refused the fetch, so capacity is bounded from
  the fast-charge figure and the 16-bit report width is an assumption),
  DCI-348 (Intelligence, Deep reasoning, laser wear-out and localization
  from both ends' diagnostics; both tables from seeded scratch
  simulations, every laser constant an estimate, and the point that a
  0.05 dB/day margin fall is about 60 times faster than gradual laser
  wear), DCI-349 (Intelligence, the gateway's held MQTT line against a
  firewall's idle timeout; idle-timeout defaults recalled, to confirm)
  and DCI-350 (Visual, DellCloudIQ `PlatformView`; every figure from the
  `connected-no-data` scenario's own constants). Considered and dropped:
  a VxRail repair-delay item (close to DCI-285's resync stage), a second
  visual for NvidiaOmniverse's `StageView` (it already lists the opinion
  stack top to bottom), and building DellMDR from its `initial_spec.md`
  (the repo's own spec). DellMDR and DellTelecomBlocks were the two twins
  no item had mentioned; DellMDR has only its spec and DellTelecomBlocks
  has no directory on either branch. None of the five duplicates an
  existing item, `TWIN_IMPROVEMENTS.md`, the improvement specs or
  `future_enhancements/`. 350 items: 53 Implemented, 91 In progress, 131
  Approved, 75 Proposed.
- **2026-12-15 16:00 ET slot, sixty-ninth batch (DCI-341 to DCI-345).**
  Started from the channel because the scheduled 4:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John in the
  channel's last 30 messages; DCI-276 to DCI-340 stay Proposed, and
  DCI-106 is still first to build. New, all Proposed: DCI-341 (Visual,
  DellFortZero `PillarView`; every figure read from the twin's own trace),
  DCI-342 (New product, Alienware 16 Aurora AC16250; dell.com US page read
  through a stored copy retrieved 2026-12-15: $1,599.99 shown with Add to
  Cart, though the same copy also shows "Sold Out" and a technical-issue
  note; Core 7 240H, RTX 5050 / 5060 / 5070 / 4050, 96 Wh, 130 W and 180 W
  adapters, 16" 2560 x 1600 120 Hz; the owner's manual lists a 60 Wh pack
  too; Intel's 240H page gives 45 W base and 115 W turbo; Dell states no
  graphics power, so the coverage table is swept over it), DCI-343
  (Intelligence, Deep reasoning, the Jetson's decode rate from bytes and
  clocks; fit and tables from a scratch script, the KV sizes to be
  re-read), DCI-344 (Intelligence, XE9780 NIC-fault decision; every input
  an estimate, the rerouting assumption to confirm first) and DCI-345
  (Intelligence, a Jetson fan-stop scenario from the twin's own
  constants). Considered and dropped: a Jetson throttled-rate item (folded
  into DCI-345 once DCI-343 lands), a perimeter overlay on FortZero's map
  (`TWIN_IMPROVEMENTS.md` already proposes a separate counterfactual view,
  and the map's test forbids a perimeter), and the Alienware 34 QD-OLED
  monitor (PhysicsDisplay already has many monitor items). None of the
  five duplicates an existing item, `TWIN_IMPROVEMENTS.md`, the
  improvement specs or `future_enhancements/`. 345 items: 53
  Implemented, 91 In progress, 131 Approved, 70 Proposed.
- **2026-12-15 12:00 ET slot, sixty-eighth batch (DCI-336 to DCI-340).**
  Started from the channel because the scheduled 12:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John in the
  channel's last 30 messages; DCI-276 to DCI-335 stay Proposed, and
  DCI-106 is still first to build. New, all Proposed: DCI-336 (Visual,
  DellSafeBIOS `TrustView`; 54 / 544 bytes, 122 / 128 cells and 260 / 512
  bits computed by running the twin's own image and SHA-512 functions),
  DCI-337 (New product, Alienware 25 320Hz Gaming Monitor AW2525HM;
  dell.com US page read through a stored copy dated 2026-12-11: $249.99
  with Add to Cart, Fast IPS 24.5" 1920 x 1080, 320 Hz on DisplayPort 1.4
  and 255 Hz on HDMI "TMDS ... as per specified in HDMI 2.1", 0.5 / 1 ms
  GtG, 400 nits, 1,000:1, 18.10 W operating and 65 W maximum, 3.69 kg
  without stand; timing figures are estimates from CVT-RB v2 and the
  port ceilings), DCI-338 (Intelligence, Deep reasoning, Wi-Fi 7 airtime
  on the E3200's Multigig ports; every radio and protocol constant is an
  estimate; tables from a scratch script, the Bianchi results to be
  checked by an event simulator), DCI-339 (Intelligence, NvidiaReflex
  scanout derived from the monitor's line rate, reusing DCI-337's timing
  module) and DCI-340 (Other, an unimported-component rule for
  `tools/check_twins.py`, found by scanning all 119 frontends; only the
  five ComparePanel copies fail). Considered and dropped: a motion-blur
  item for the AW2525HM (DCI-224 covers blur in NvidiaGSync), its
  overdrive (DCI-313), and wiring the five ComparePanels directly (V8 in
  `physics_specs/VISUAL_IMPROVEMENTS.md` already proposes compare mode,
  so DCI-340 only adds the check and leaves the choice to John). None of
  the five duplicates an existing item, `TWIN_IMPROVEMENTS.md`, the
  improvement specs or `future_enhancements/`.
- **2026-12-15 08:00 ET slot, sixty-seventh batch (DCI-331 to DCI-335).**
  Started from the channel because the scheduled 8:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John in the
  channel's last 30 messages; DCI-276 to DCI-330 stay Proposed, and
  DCI-106 is still first to build. New, all Proposed: DCI-331 (Visual,
  CustomerSetup's gallery cards in `index.html`; thumbnails today are
  hand-typed hex rectangles, basis counts read from each page's block
  table), DCI-332 (New product, Alienware Aurora ACT1250; dell.com US
  page read through a stored copy dated 2026-12-09: from $2,329.99 with
  Add to Cart but a "Sold Out" notice, 265F or 285K, RTX 5060 Ti, 5070
  or 5080, base build on a "500W Platinum Rated PSU" with an air cooler,
  418.00 × 197.00 × 458.40 mm, 15.37 kg; no supply listed for the 5070
  and 5080 builds; NVIDIA's 180 W / 600 W and 360 W / 850 W and Intel's
  65 W / 182 W read the same day; rest-of-system and VRM figures are
  estimates), DCI-333 (Intelligence, Deep reasoning, desktop supply
  spikes, OPP filter and hold-up; every spike and protection parameter
  is an estimate; closed form checked by a 200,000-draw Monte Carlo),
  DCI-334 (Other, seven twins missing from five gallery cards, found by
  comparing `data-twin-start` with the card spans) and DCI-335
  (Intelligence, Learn tracks; table computed from `course.js`).
  Considered and dropped: a visual for NvidiaGeForceRTX5090's CardView
  (DCI-168 covers the connector), DellSafeBIOS's check cadence (DCI-155's
  blind window) and building DellMDR or DellTelecomBlocks from their
  specs (dropped before). None of the five duplicates an existing item,
  `TWIN_IMPROVEMENTS.md`, the improvement specs or `future_enhancements/`.
- **2026-12-15 04:00 ET slot, sixty-sixth batch (DCI-326 to DCI-330).**
  Started from the channel because the scheduled 4:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John in the
  channel's last 30 messages; DCI-276 to DCI-325 stay Proposed, and
  DCI-106 is still first to build. New, all Proposed: DCI-326 (Visual,
  DellPowerFlex's `ClusterView`; a 30-chunk teaching layout whose single-
  copy count is derived from the trace's `protectedPercent`, and a regular
  tournament on the five survivors for the directed rebuild), DCI-327
  (New product, Dell Pro 5 Wireless Speakerphone SL525; dell.com US page
  read 2026-12-15, $189.99 with Add to Cart, 4 omni microphones, 98.40 in
  pickup, 8 W RMS 60 mm speaker, 12 h talk / 9 h music, Bluetooth 5.3,
  2 of 8 paired devices at once, Teams and Zoom certified; the battery's
  "3200" has no unit on the page, and every room figure is an estimate),
  DCI-328 (Intelligence, Deep reasoning, MetadataIQ export cadence from
  the twin's own `c₀` and export rate; hot-set sizes, ingest rate and the
  skip-on-busy rule are estimates to confirm; fleet ages by seeded Monte
  Carlo checked against `D + nP/(n+1)`), DCI-329 (Intelligence,
  DellPrivateCloud cutover waves; tranche, deltas and rates are
  estimates) and DCI-330 (Intelligence, DellProPrecision5; ratios from
  the twins' own 8533, 9600 and 7467 MT/s, bandwidths assume a 128-bit
  bus, paging rate an estimate). Considered and dropped: PowerEdge R6625
  (dropped before as close to the R6725 twin), Dell UltraSharp 24 USB-C
  Hub Monitor U2424HE (close to DCI-062, 132, 187 and 237), and a
  PowerFlex rebuild-throttle model (close to DCI-114's rebuild budget and
  loss table). None of the five duplicates an existing item,
  `TWIN_IMPROVEMENTS.md`, the improvement specs or `future_enhancements/`.
- **2026-12-15 00:00 ET slot, sixty-fifth batch (DCI-321 to DCI-325).**
  Started from the channel because the scheduled 12:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John since
  his approval of DCI-246 to DCI-275 (applied in `8bc2bb5`); DCI-276 to
  DCI-320 stay Proposed, and DCI-106 is still first to build. New, all
  Proposed: DCI-321 (Visual, DellConnectrixDCX7's `FabricView`; rungs and
  directory lines from the twin's `ZONES`, `visible_targets` and `PROBE`;
  the address numbering is a stated illustration), DCI-322 (New product,
  PowerEdge R7715; dell.com US page, stored copy 2026-12-11, from
  $11,899.01 with Add to Cart, 18 processors with cores and TDP as listed,
  DDR5-6400, default heatsink for CPUs up to 240 W, liquid +$851.96, PSUs
  800 to 3,200 W; 24 DIMM slots and up to 160 cores from the Installation
  and Service Manual; the per-core clock rule and $20,000 hardware figure
  are estimates), DCI-323 (Intelligence, Deep reasoning, fan blade-pass
  vibration and HDD write inhibits in DellPowerScaleH710; every structural
  and servo constant an estimate; closed form checked against a seeded
  wedge simulation), DCI-324 (Intelligence, RSCN fan-out by zoning style
  in DellConnectrixDCX7; closed forms, query rate an estimate) and DCI-325
  (Other, README trace-table checker; H710 and R6715 tables match their
  engines today). Considered and dropped: Dell 14 Portable Monitor P1424H
  (dell.com US "Temporarily Out of Stock"), Dell Pro Webcam WB5023 (close
  to DCI-092), Dell Pro 13 Premium (close to the DellPro14Premium twin),
  PowerSwitch N3248TE-ON (same hardware family as DellPowerSwitchE3200)
  and S5296F-ON (dell.com lists no figures beyond 96 ports and 4.8 Bpps).
  None of the five duplicates an existing item, `TWIN_IMPROVEMENTS.md`,
  the improvement specs or `future_enhancements/`.
- **2026-12-14 20:00 ET slot, sixty-fourth batch (DCI-316 to DCI-320).**
  Started from the channel because the scheduled 8:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John since
  his approval of DCI-246 to DCI-275 (applied in `8bc2bb5`); DCI-276 to
  DCI-315 stay Proposed, and DCI-106 is still first to build. New, all
  Proposed: DCI-316 (Visual, NvidiaGraceCPU's `NodeView`; every figure
  from its `engine.py` and `WattsState`), DCI-317 (New product, Dell 16
  Plus 2-in-1 DB06250; dell.com US page, stored copy 2026-12-13, from
  $1,429.99 with Add to Cart, the Ultra 9 builds Out of Stock, 64 Wh,
  2.05 kg, aluminium base cover, plastic palmrest; the page lists no
  adapter, pen, vent locations or hinge angle; processor figures 17 / 37
  / 8 W from Intel's Core Ultra 5 226V page; posture factors other than
  the twin's 0.70 are estimates), DCI-318 (Intelligence, Deep reasoning,
  pump suction head and air ingress in PhysicsCDU; standard atmosphere
  and Antoine constants are published, every pump, strainer and tank
  figure an estimate, and it waits on the uncommitted `twinkit/fluids.py`
  and `manifold.py`), DCI-319 (Intelligence, PowerScale heal line, from
  the F910 twin's own `usable_fraction`) and DCI-320 (Other, air density
  in twinkit; six constants found on the branch). Considered and dropped:
  the Dell 32 Plus 4K QD-OLED Monitor S3225QC and the Dell Pro 24 Plus
  Touch USB-C Hub Monitor P2424HT (both dell.com US pages say "currently
  unavailable"), a DRAM fault item for Grace (DCI-058), an IGX heartbeat
  item (DCI-149), an Exascale straggler item (DCI-138 and DCI-269), and
  the PowerSwitch Z9864F-ON (already the radix class in
  `DellPowerSwitchZ9964F`). None of the five duplicates an existing item,
  `TWIN_IMPROVEMENTS.md`, the improvement specs or `future_enhancements/`.
- **2026-12-14 16:00 ET slot, sixty-third batch (DCI-311 to DCI-315).**
  Started from the channel because the scheduled 4:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John since
  his approval of DCI-246 to DCI-275 (applied in `8bc2bb5`); DCI-276 to
  DCI-310 stay Proposed, and DCI-106 is still first to build. New, all
  Proposed: DCI-311 (Visual, DellPowerEdgeXR8720t's `SledView`; port
  counts and lock steps from the twin's `engine.py`, cage order a drawing
  choice), DCI-312 (New product, Dell S 34 USB-C Monitor S3425DW; read on
  dell.com's US page on 2026-12-14: $419.99, VA, 1800R, 3,000:1, 48 to
  120 Hz, 65 W USB-C, 31 W operating, 175 W maximum; the page's "31 kW"
  per 1000 hours is noted as printed; a second dell.com URL names it "Dell
  34 Plus USB-C Monitor"; geometry exact, contrast-against-angle curves
  estimates), DCI-313 (Intelligence, Deep reasoning, a liquid-crystal
  director model; tables from an explicit finite-difference solver on
  estimated material constants, converged at 24 and 48 layers), DCI-314
  (Intelligence, DellPowerStoreElite's copy pace; trace figures from its
  engine, array capacity, copy cost and reduction ratio are estimates) and
  DCI-315 (Other, a price watch; the AW3926QW at $1,049.99 on dell.com's
  US 4K monitor listing read 2026-12-14). Considered and dropped: the Dell
  86 4K Interactive Touch Monitor C8621QT (dell.com US page says
  "Unavailable"), the Dell Pro P 32 4K USB-C Hub Monitor P3225QE (close to
  DCI-187's U3225QE), PowerEdge R7815, R7825, XE5845 and XE7845 (announced
  for 2027, not in the current catalog), a PoE budget for a campus switch
  (DellPowerSwitchE3200 and DCI-163 cover it) and a PowerFlex durability
  item (DCI-114 is built). None of the five duplicates an existing item,
  `TWIN_IMPROVEMENTS.md`, the improvement specs or `future_enhancements/`.
- **2026-12-14 12:00 ET slot, sixty-second batch (DCI-306 to DCI-310).**
  Started from the channel because the scheduled 12:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John since
  his approval of DCI-246 to DCI-275 (applied in `8bc2bb5`); DCI-276 to
  DCI-305 stay Proposed, and DCI-106 is still first to build. New, all
  Proposed: DCI-306 (Visual, DellPowerEdgeMX7000's `ChassisView`;
  addresses from the twin's `pool_identities` and `factory_identities`),
  DCI-307 (New product, Dell Pro Compact Silent Keyboard and Mouse KM555;
  read on dell.com's US page, stored copy of 2026-10-05: $34.99, 2 x AAA
  and 1 x AA, "up to 36 months", RF 2.4 GHz and Bluetooth 5.1, up to 4,020
  DPI; the page's "up to 64 %" recycled plastic differs from its table's
  70 % and 54 %, noted; cell capacities and currents are estimates),
  DCI-308 (Intelligence, Deep reasoning, rate control in NvidiaGeForceNOW;
  a frame-level model that reproduces the twin's 9 and 38 late frames,
  then a closed-form onset count, a jitter threshold table and a climb
  rule bounded by the slack; lag and jitter are estimates), DCI-309
  (Intelligence, DellAlienwareArea51 fan curves and filters; fan pressure
  limits and filter resistance are estimates) and DCI-310 (Other, the one
  remaining `knownCollisions` entry in `ports.json`). Considered and
  dropped: the Dell Pro 24 Plus USB-C Hub Monitor P2425HE (its
  DisplayPort-lane arithmetic is close to DCI-202's), an RTX 5090 boost
  clock and leakage model (close to DCI-001, DCI-173 and DCI-198), an
  MX7000 spares model (close to DCI-074 and DCI-263) and drawing pin
  currents on the RTX 5090's `CardView` (part of DCI-168). None of the five
  duplicates an existing item, `TWIN_IMPROVEMENTS.md` or
  `future_enhancements/`.
- **2026-12-14 08:00 ET slot, sixty-first batch (DCI-301 to DCI-305).**
  Started from the channel because the scheduled 8:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John since
  his approval of DCI-246 to DCI-275 (applied in `8bc2bb5`); DCI-276 to
  DCI-300 stay Proposed, and DCI-106 is still first to build. New, all
  Proposed: DCI-301 (Visual, DellDesksideAgenticAI's `StackView`; token
  figures from running `engine.run` under the three policies), DCI-302
  (New product, Dell Chromebook 14 CC14260; read on dell.com's US page,
  stored copy of 2026-12-02, $570 with the N150, 45 Wh, 65 W adapter and
  1.72 kg; the page's "up to .8 GHz" heading conflicts with its 3.60 GHz
  spec line and is noted; day watts, efficiencies and the 15 A cart circuit
  are estimates; ExpressCharge and Boost figures as the Alienware twin
  cites Dell KB 000123069), DCI-303 (Intelligence, Deep reasoning, prefill
  in NvidiaTriton; the twin's README constants plus NVIDIA's sparse BF16
  figure halved and an estimated 60 % utilisation; the hidden-prompt limit
  is a bisection with the cache read growing with the prompt), DCI-304
  (Intelligence, DellDataLakehouse; today's figures from running the
  engine, bytes a row after the rewrite and Parquet size are estimates)
  and DCI-305 (Other, a shared charge model; the table from the two twins'
  constants and PhysicsClient's `BATTERY_WH`). Considered and dropped:
  Dell's USB-C Laptop Power Bank Plus PW7018LC (its dell.com pages now
  redirect, so not in the current catalog), a dew-point item for PhysicsCDU
  (the twin already holds supply above dew point + 2 K), a flow-band view
  of the lakehouse's sources (close to `future_enhancements/` item 10's
  `LedgerFlow`), and a fan-bearing life model (close to DCI-074's
  bearing-life rules). None of the five duplicates an existing item,
  `TWIN_IMPROVEMENTS.md` or `future_enhancements/`.
- **2026-12-14 04:00 ET slot, sixtieth batch (DCI-296 to DCI-300).**
  Started from the channel because the scheduled 4:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John since
  his approval of DCI-246 to DCI-275 (applied in `8bc2bb5`); DCI-276 to
  DCI-295 stay Proposed, and DCI-106 is still first to build. New, all
  Proposed: DCI-296 (Visual, DellPowerEdgeR6725's `ServerView`; verdict
  cells read from `matrix.py`'s Table 37 rows), DCI-297 (New product, Dell
  Pro Precision 7 T1 PW7T1260; read on dell.com's US product page, with the
  260 W Bronze and 360 W Platinum supplies and the card list from a
  reseller's copy of Dell's data sheet, to be re-read on dell.com because
  Dell's manual pages refused a fetch; 182 W from intel.com, 145 W from
  nvidia.com; the allowance table uses the T2 twin's 90 W platform
  estimate), DCI-298 (Intelligence, Deep reasoning, dead-fan back-flow in
  PhysicsXR; the share table is from solving the proposed network with
  normalized estimated constants), DCI-299 (Intelligence, nearest allowed
  R6725 order; table read from `matrix.py`) and DCI-300 (Intelligence,
  PhysicsRackPower restart; arithmetic on the twin's own breaker
  constants, inrush figures left as inputs to read).
- **2026-12-14 00:00 ET slot, fifty-ninth batch (DCI-291 to DCI-295).**
  Started from the channel because the scheduled 12:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John since
  his approval of DCI-246 to DCI-275 (applied in `8bc2bb5`); DCI-276 to
  DCI-290 stay Proposed, and DCI-106 is still first to build. New, all
  Proposed: DCI-291 (Visual, DellPowerSwitchSN6000's FabricView; trace
  values from running the engine, per-link splits are estimates that
  close on its fabric totals), DCI-292 (New product, Dell Pro Max 14
  Premium MA14250, read on dell.com's US page, stored copy of 2026-12-09,
  with NVIDIA's RTX PRO Blackwell laptop compare page for the GPU power
  ranges and core counts; the 1.17 ratio is from the twin's own power law),
  DCI-293 (Intelligence, Deep reasoning, spraying reorder timeout; PFC
  pause quanta and go-back-N goodput from PhysicsFabric's MODEL.md, every
  other constant an estimate), DCI-294 (Intelligence, PhysicsDataDomain;
  steady-state figures from running the engine, cleaning cadence from the
  Dell knowledge-base articles cited in DellPowerProtect's `cleaning.py`)
  and DCI-295 (Intelligence, PhysicsAIFactory curtailment; table from the
  engine's own constants, restart time an estimate).
- **2026-12-13 20:00 ET slot, fifty-eighth batch (DCI-286 to DCI-290).**
  Started from the channel because the scheduled 8:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John since
  his approval of DCI-246 to DCI-275 (applied in `8bc2bb5`); DCI-276 to
  DCI-285 stay Proposed, and DCI-106 is still first to build. New, all
  Proposed: DCI-286 (Visual, PhysicsClient's `LegTable`; numbers from
  running the engine at `5a22ed8`, because `15ddf9c5` is missing
  `twinkit/fancontrol.py` and the current branch's engine cannot be
  imported), DCI-287 (New product, Dell Pro 14 Essential PV14250; read on
  dell.com's UK page, which sells it from £1,022.21 with "This device
  charges at 27 - 53W" and no charger, while the US page lists it as
  Unavailable; Intel's page gives the Core 7 150U's 15 W base and 55 W
  turbo; charge times are estimates from the engine's own rules),
  DCI-288 (Intelligence, Deep reasoning, corrosion life in PhysicsXR from
  the XR8000 technical guide's Tables 29 and 30 and its humidity tables;
  every other constant an estimate, silver class limits above G1 to be
  re-read from the standard), DCI-289 (Intelligence, DellThinClient's
  latency budget as distance; all parts estimates) and DCI-290
  (Intelligence, DellSafeID's false-accept and fallback rates from
  Microsoft's Windows Hello biometric requirements page; fleet constants
  estimates).
- **2026-12-13 16:00 ET slot, fifty-seventh batch (DCI-281 to DCI-285).**
  Started from the channel because the scheduled 4:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented, and no new message from John since
  his approval of DCI-246 to DCI-275 (applied in `8bc2bb5`); DCI-276 to
  DCI-280 stay Proposed. New, all Proposed: DCI-281 (Visual, an
  executions strip under NvidiaTriton's PipelineView, numbers from
  running the unchanged engine; the response already carries the
  records and no component draws them), DCI-282 (New product, Dell 100W
  USB-C GaN Ultra Slim Adapter, part 492-BDNJ at $69.99 on dell.com's
  US search page; the detail page rendered only as the accessories
  category, so size, weight and voltages are from a reseller-hosted Dell
  sheet and flagged to confirm; loss curve and temperatures are
  estimates), DCI-283 (Intelligence, Deep reasoning, a lumped room
  ride-through model for DellPowerEdgeR760Thermal when the cooling
  plant stops; every constant an estimate, the engine itself could not
  be run because `twinkit.aisle` is missing from `15ddf9c5`), DCI-284
  (Intelligence, DellIDRAC telemetry streaming budget; report size and
  metric count are estimates) and DCI-285 (Intelligence, DellVxRail
  rolling-upgrade duration; all rates estimates). Considered and
  dropped: PowerVault ML3 tape library and LTO-9 drive (their dell.com
  shop pages now redirect to the home page, so they could not be
  confirmed as current), PowerEdge XE9785 (close to the XE9780 twin's
  air-cooled B300 story), a visual for DellPowerSwitchZ9964F's
  FabricView (its compare view already draws both fabrics), and another
  fabric-congestion item for DellPowerSwitchSN6000 (DCI-038, DCI-139).
  None of the five duplicates an existing item, `TWIN_IMPROVEMENTS.md`
  or `future_enhancements/`. 285 items: 53 Implemented, 91 In progress,
  131 Approved, 10 Proposed.

- **2026-12-13 12:00 ET slot, fifty-sixth batch (DCI-276 to DCI-280).**
  Started from the channel because the scheduled 12:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), so no
  item was newly found implemented. John's only new message is the
  approval of DCI-246 to DCI-275, already applied in `8bc2bb5`; no other
  status or priority changes. New, all Proposed: DCI-276 (Visual, watt
  widths and a tunnel bundle on DellThunderboltDock's DockView, numbers
  from running the unchanged engine), DCI-277 (New product, PowerEdge
  R5715, read on dell.com's R5715 product page and Dell's InfoHub
  article on the R4715 and R5715, launched March 2026; Dell's own test
  is Proxmox Backup Server on twelve 20 TB drives in RAID 6), DCI-278
  (Intelligence, Deep reasoning, a hard-drive positioning model and
  fork-join chunk reads on RAID 6; every figure from a scratch
  implementation, drive constants marked as estimates), DCI-279
  (Intelligence, where DellProMaxGB300's 240 s model load comes from;
  drive read rate an estimate, the default trace unchanged) and DCI-280
  (Visual, the seed and nightly transfer on DellPowerScaleAzure's
  HybridView). Considered and dropped: the PowerEdge R4715 as the new
  product (it is the R6715's 1U one-socket EPYC 9005 lesson again, and
  DCI-137 and DCI-242 already teach memory channels), the PowerEdge
  XR4000 (its US product page did not open, so it could not be
  confirmed as current), a lane strip on NvidiaGSync's ChainView
  (FrameCounters' `Lanes` already draws tears and waits), a fourth
  display through DSC on the dock (DCI-202 covers DSC), and a G-SYNC
  stutter measure (the result hinges on how a game times its frames,
  which the twin does not model). 280 items: 53 Implemented, 91 In
  progress, 131 Approved, 5 Proposed.

- **2026-12-13, John's approval of DCI-246 to DCI-275.** John wrote
  "Approve all improvements that haven't been approved so far" in the
  channel at 17:40 UTC (12:40 ET) on 2026-12-13, covering every item then
  marked Proposed: DCI-246 to DCI-275. All 30 are now Approved here and in
  their specs, each with a history line; priorities are unchanged, and the
  build order keeps DCI-106, 109, 110, 107 and 108 first, then the rest as
  listed. Catalog and specs only; no application code. 275 items:
  53 Implemented, 91 In progress, 131 Approved, 0 Proposed.

- **2026-12-13 08:00 ET slot, fifty-fifth batch (DCI-271 to DCI-275).**
  Started from the channel because the scheduled 8:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), and no
  new message from John since his approval of DCI-231 to DCI-245; no
  status changes. DCI-246 to DCI-270 are still Proposed. New, all
  Proposed: DCI-271 (Visual, DellProMaxTowerT2's FitMatrix table as
  stacked bars against each supply's rating, and an efficiency strip
  under TowerView; the twin's idle step is 85 W, not the 40 W power-on
  step, and the spec uses both), DCI-272 (New product, Dell UltraSharp
  32 6K Monitor U3224KB, read on dell.com's US product page; its
  "typical 420 Watt" line conflicts with 56.73 W on mode and is flagged,
  and the Mini DP 2.1 link rate is not published), DCI-273
  (Intelligence, Deep reasoning, a filtered over-power-protection model
  and the ATX 3.1 excursion envelope for the Tower T2's builds; the
  200 % / 100 µs point read in Tom's Hardware, the 180 / 160 / 120 %
  points in Seasonic's summary of the ATX guides, the OPP threshold and
  filter are estimates swept over), DCI-274 (Intelligence, a lower bound
  for DellPowerEdgeR570's packing, from a scratch re-implementation of
  the engine's rules over all 36 scenarios) and DCI-275 (Other, one
  80 PLUS table in twinkit; curves read from eight twins, Gold's and
  Titanium's 115 V rows recalled and marked to read). Considered and
  dropped: a visual for NvidiaGeForceRTX5090's CardView (DCI-168 already
  draws the six pins there), a GB300 batching item (DCI-165 teaches
  users per box), the Tower T2's idle cost on an oversized supply as its
  own item (folded into DCI-271's strip), and the UltraSharp 32 6K's
  cable bandwidth as the main lesson (DCI-227, DCI-202 and DCI-237 teach
  cables). 275 items: 53 Implemented, 91 In progress, 101 Approved,
  30 Proposed.
- **2026-12-13 04:00 ET slot, fifty-fourth batch (DCI-266 to DCI-270).**
  Started from the channel because the scheduled 4:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), and no
  new message from John since his approval of DCI-231 to DCI-245; no
  status changes. DCI-246 to DCI-265 are still Proposed. New, all
  Proposed: DCI-266 (Visual, a turn strip and memory bars under
  DellProMaxGB10's PairView, from the engine's own constants), DCI-267
  (New product, Dell Pro Premium Wireless ANC Headset WL7024, read on
  dell.com's US product page; currents are Dell's capacity over Dell's
  run times, and only the 3.7 V cell voltage is an estimate), DCI-268
  (Intelligence, Deep reasoning, a SMART-based retirement policy for the
  H710's sixty drives; the Backblaze anchors are quoted from memory and
  marked to confirm, and the second crossover was checked against a
  per-drive watch-for-growth comparison), DCI-269 (Intelligence,
  Exascale's metadata ceiling for small files, with the metadata rate an
  input) and DCI-270 (Intelligence, which MoE imbalance the XE9785L
  mesh punishes, against a hypothetical switch of equal bandwidth).
  Considered and dropped: PowerSwitch N2200 again (set aside on
  2026-12-09 beside the E3200), a KV-cache context item for the GB10
  pair (DCI-154, DCI-164 and DCI-039 teach it), a DIMM-failure predictor
  (DCI-058), and building DellTelecomBlocks from its own spec. 270 items:
  53 Implemented, 91 In progress, 101 Approved, 25 Proposed.
- **2026-12-13 00:00 ET slot, fifty-third batch (DCI-261 to DCI-265).**
  Started from the channel because the scheduled 12:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), and no
  new message from John since his approval of DCI-231 to DCI-245; no
  status changes. DCI-246 to DCI-260 are still Proposed. New, all
  Proposed: DCI-261 (Visual, NativeEdge PlatformView who-acted lanes,
  from the trace's phases and times), DCI-262 (New product, PowerSwitch
  S3248T-ON, read on dell.com: the en-us product page and Dell's blog on
  out-of-band management; the page's 349.06 BTU/hr does not match its
  212 W maximum and is flagged, not resolved), DCI-263 (Intelligence,
  Deep reasoning, spare trays in the Vera Rubin NVL72 domain as a
  repairable k-out-of-18 system; failure rate anchored on Meta's Llama 3
  report and marked to confirm), DCI-264 (Intelligence, NIM fleet cold
  start against a shared cache, from the twin's own constants) and
  DCI-265 (Intelligence, NativeEdge provision over a WAN with outages,
  resume against restart). Considered and dropped: a NIM-style shared
  cache item for NativeEdge (same lesson as DCI-264) and an MX7000 spare
  sled item (same lesson as DCI-263). 265 items: 53 Implemented, 91 In
  progress, 101 Approved, 20 Proposed.
- **2026-12-12 20:00 ET slot, fifty-second batch (DCI-256 to DCI-260).**
  Started from the channel because the scheduled 8:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), and no
  new message from John since his approval of DCI-231 to DCI-245; no
  status changes. DCI-246 to DCI-255 are still Proposed. New, all
  Proposed: DCI-256 (Visual, R770 NodeView trust-gate strip, from the
  trace's own fields read in `engine.py`), DCI-257 (New product, Dell Pro
  Tower QCT1250, read on dell.com: the en-us product page and Dell's Pro
  Tower brochure (Intel), 2026-12-13; card powers and supply efficiency
  points are not on those pages and are marked to confirm), DCI-258
  (Intelligence, Deep reasoning, a bolted fault on the Kyber 800 V bus
  against solid-state and moulded-case breakers; every circuit value an
  estimate, tables from a deterministic scratch integration checked
  against the closed form), DCI-259 (Intelligence, OLED39 office day,
  light against dark theme, with the twin's limiter re-implemented
  because the head is missing `app/aging.py`) and DCI-260 (Intelligence,
  R770 memory training from the DIMM population; constants are estimates
  fitted to the trace's 120 s). Considered and dropped: PowerEdge R7715
  (already a catalog option in `DellPowerEdgeR7725`) and converting the
  Lakehouse CSV source to Iceberg (already a use case in
  `DellDataLakehouse`). 260 items: 53 Implemented, 91 In progress, 101
  Approved, 15 Proposed.
- **2026-12-12 16:00 ET slot, fifty-first batch (DCI-251 to DCI-255).**
  Started from the channel because the scheduled 4:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), and no
  new message from John since his approval of DCI-231 to DCI-245; no
  status changes. DCI-246 to DCI-250 are still Proposed. New, all
  Proposed: DCI-251 (Visual, T560 TowerView cords and socket gauge, from
  the trace's own fields; per-step values from running the T560 engine
  at `15ddf9c5^`, since the head is missing `app/acoustics.py`), DCI-252
  (New product, PowerEdge R860, read on dell.com: the en-us product page
  and the R860 Installation and Service Manual's PSU and environmental
  pages, stored copies; processor TDPs, build wattage and redundancy
  modes are not on those pages), DCI-253 (Intelligence, Deep reasoning,
  R960 power cap split across sockets; power, clock and compute-share
  constants are estimates, tables from a deterministic scratch
  computation), DCI-254 (Intelligence, Vera Rubin NVL72 midplane mating
  cycles; rating and replacement rate are estimates, mate counts from
  running the twin) and DCI-255 (Intelligence, P2726DEB echo tail from
  Sabine's equation; room and tail figures are estimates). Considered and
  dropped: a T560 closet heat-up item (close to DCI-102's R360 closet)
  and a T560 hot-spare efficiency item (DCI-065 covers hot spare). 255
  items: 53 Implemented, 91 In progress, 101 Approved, 10 Proposed.
- **2026-12-12 12:00 ET slot, fiftieth batch (DCI-246 to DCI-250).**
  Started from the channel because the scheduled 12:45 PM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`), and
  John's only message since then is his approval of DCI-231 to DCI-245,
  already applied in `79fa037`; no other status changes. The missing
  files from `15ddf9c5` still block the 89 In progress items, and one
  of them, `twinkit/fluids.py` (already listed under DCI-125), is also
  needed by DCI-246 and DCI-248. New, all Proposed: DCI-246
  (Visual, IR7000 heat ribbons and rise gauge, from the engine's own
  loads and flows), DCI-247 (New product, PowerProtect Data Manager
  Appliance DM5500, confirmed in Dell's 5.15.0.0 Installation Guide and
  Release Notes on dell.com/support; RAID layout and the raw-to-usable
  reason are not published there), DCI-248 (Intelligence, Deep reasoning,
  IR7000 load-step transient; loop volume, pipe volume, pump lag,
  telemetry delay and the 15 K limit are estimates, tables from a
  deterministic scratch simulation), DCI-249 (Intelligence, Pro 5 Micro
  USB-C cable and contract; the IR-drop allowance and voltage tolerance
  are working figures to confirm in the USB specifications) and DCI-250
  (Intelligence, Quantum-X800 credit loop from cable length; processing
  time, buffer and link lengths are estimates). Considered and dropped:
  PowerEdge C6615 (already modeled inside `DellPowerEdgeC6600`), a
  PowerEdge XR8000 item (the XR8720t twin models a sled of it), and an
  RTX 5090 connector visual (DCI-168 covers the connector). 250 items:
  53 Implemented, 91 In progress, 101 Approved, 5 Proposed.
- **2026-12-12, John's approval of DCI-231 to DCI-245.** John wrote
  "approve all" in the channel at 17:03 UTC (12:03 ET) on 2026-12-12, in
  reply to the 08:00 ET slot report, covering every item then marked
  Proposed: DCI-231 to DCI-245. All 15 are now Approved here and in their
  specs, each with a history line; priorities are unchanged, and the build
  order keeps DCI-106, 109, 110, 107 and 108 first, then the rest as
  listed. Catalog and specs only; no application code. 245 items:
  53 Implemented, 91 In progress, 101 Approved, 0 Proposed.
- **2026-12-12 08:00 ET slot, forty-ninth batch (DCI-241 to DCI-245).**
  Started from the channel because the scheduled 8:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`) and no
  new message from John, so every status stays as it was: DCI-231 to
  DCI-240 stay Proposed, and the missing files from `15ddf9c5` still
  block the 89 In progress items. New, all Proposed: DCI-241 (Visual,
  XE7740 grid-loss bars, re-deriving the README's six headroom values),
  DCI-242 (New product, PowerEdge R6615, confirmed on dell.com and in
  its Installation and Service Manual; the thermal matrix's columns must
  be re-read from the page before building), DCI-243 (Intelligence,
  Deep reasoning, F910 SmartPools move schedule; every rate, impact share
  and service time is an assumption, Dell publishes none), DCI-244
  (Intelligence, XE7740 cube-law fan power; the air limit, minimum fan
  speed and calibration are assumptions) and DCI-245 (Intelligence,
  MetadataIQ index host sizing and recovery; bytes per document and the
  restore rate are assumptions, Elastic's defaults to be confirmed).
  Considered and dropped: a Kyber 800 V item (DCI-041 and DCI-043 cover
  it) and a MetadataIQ schedule item (set aside twice already). 245
  items: 53 Implemented, 91 In progress, 86 Approved, 15 Proposed.
- **2026-12-12 04:00 ET slot, forty-eighth batch (DCI-236 to DCI-240).**
  Started from the channel because the scheduled 4:45 AM run could not
  start. No new commits on either branch since the last slot
  (`add-ai-factory-twins` head `5f368ec`, `main` head `651374e`) and no
  new message from John, so every status stays as it was: DCI-231 to
  DCI-235 stay Proposed, and the missing files from `15ddf9c5` still
  block the 89 In progress items. New, all Proposed: DCI-236 (Visual,
  XR9700 temperature staircase, worked from the engine's constants),
  DCI-237 (New product, U3425WE daisy chain, confirmed on dell.com; the
  stream rates are CVT-RB2 estimates and the user guide decides the link
  model), DCI-238 (Intelligence, Deep reasoning, micro-ring lock model
  for Quantum-X Photonics; every number is a first-pass estimate from
  textbook formulas and assumed constants), DCI-239 (Intelligence,
  XR8720t fronthaul bandwidth per link, an O-RAN 7.2x estimate) and
  DCI-240 (Intelligence, XR9700 pump-stop ride-through, a two-node
  estimate with two assumed heat capacities). The XR9700 engine could
  not be run from a clone because `twinkit` is not committed on that
  branch. 240 items: 53 Implemented, 91 In progress, 86 Approved,
  10 Proposed.
- **2026-12-12 00:00 ET slot, forty-seventh batch (DCI-231 to DCI-235).**
  Started from the channel because the scheduled 12:45 AM run could not
  start. No new message from John since his approval of DCI-201 to DCI-230.
  New on `add-ai-factory-twins`: John's `15ddf9c5` ("WIP: new
  improvbements", 2026-12-11 23:26 ET, 857 files changed) and the merge of
  this branch into it. The commit adds no files and deletes two
  (`PhysicsFabric/backend/app/linkphy.py` and
  `PhysicsME5/backend/app/durability.py`) and moves `test_linkphy.py` into
  `twinkit/tests`. It edits engines, views,
  registries and tests for most open items, but every new module, component
  and test those edits import, about 130 of them, is missing, and 16 twins
  it registers in `components.json` (DellConnectrixDS7710B, DellPowerEdgeHS5610,
  R360, R470, R660xs, R670, R760xd2, R760xs, R7615, R7625, R770AP, XR5610,
  DellPowerSwitchS5212F, DellPro7Webcam, DellProMaxMicro,
  DellProRugged12Tablet) have no directory, so the branch does not run from
  a clone. The `CLAUDE.md` there says 50 items were built on 12-09 and
  12-10, but the implementation notes it names are not in the commit
  either. Statuses from the code, not that file: DCI-035 is
  **Implemented** (`15ddf9c5`: `svg_contrast.json` covers the GPU view and
  the smoke test checks every component with a reasons list). 89 items are
  now **In progress** (the ids from DCI-056 to DCI-160 whose code is partly
  in the commit, DCI-064 and DCI-087 included because their engines import
  a missing module); each line in Next to build names its missing files.
  DCI-008 and DCI-033 stay In progress. The registered-only twins (DCI-057,
  067, 072, 077, 082, 092, 097, 102, 112, 117, 122, 127, 137, 142, 147, 152)
  and DCI-161 to DCI-230 stay Approved. New, all Proposed: DCI-231 (Visual,
  T160 single points of failure), DCI-232 (New product, PowerSwitch
  S5232F-ON spine, from dell.com and Dell's S5200-ON spec sheet), DCI-233
  (Intelligence, Deep reasoning, earbud dropouts; the margins and ranges are
  estimates from a Monte Carlo run and an assumed link budget), DCI-234
  (Other, P1, a tracked-imports check that would have caught this commit)
  and DCI-235 (Intelligence, H710 policy days; both read curves are fitted
  to two points, so the waits are estimates). 235 items: 53 Implemented,
  91 In progress, 86 Approved, 5 Proposed.
- **2026-12-11, John's approval of DCI-201 to DCI-230.** John wrote
  "approve all new features" in the channel at 04:17 UTC on 2026-12-12
  (23:17 ET on 2026-12-11), covering every item then marked Proposed:
  DCI-201 to DCI-230. All 30 are now Approved here and in their specs, each
  with a history line; priorities are unchanged, and the build order keeps
  DCI-106, 109, 110, 107 and 108 first, then the rest as listed. Catalog
  and specs only; no application code.

- **2026-12-11 20:00 ET slot, forty-sixth batch (DCI-226 to DCI-230).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` (head 651374e) and `add-ai-factory-twins`
  (head `5a22ed8`) are unchanged since the last run, so no item was started,
  finished or suspended, and DCI-008, DCI-033 and DCI-035 stay In progress.
  John has posted nothing in the channel since "Approve all" (already
  recorded), so DCI-201 to DCI-225 stay Proposed and the build order is
  unchanged. The five new items are Proposed. DCI-226 and DCI-228 are the
  first items for DellPowerScaleCybersecurity: DCI-226 draws only values
  the engine already emits; DCI-228's owner activity profile, budgets and
  file reach are labelled estimates, and its tables come from exact
  compound-Poisson (Panjer) sums with a seeded sliding-window check that
  showed the non-overlapping approximation undercounts false lockouts
  about 2.2 times. DCI-227 is the first Dell 27 Plus 4K (S2725QS) item on
  either branch: Dell's US product page (read 2026-12-11) lists 120 Hz,
  "1.07 Billion Colors", DisplayPort 1.4 and two HDMI 2.1 (FRL) inputs,
  25.20 W operating and 67.40 W maximum, and $299.99; it does not state
  DSC, the FRL rate or the EDID timing, so the blanking is a CVT-RB2
  estimate and a page filter's 144 Hz is not used. DCI-229 uses the
  twin's illustrative 18-minute reply with estimated coverage presets and
  uniform arrivals (seed 229). DCI-230 uses the twin's 900 GB/s and
  400 GbE figures with a 1 GB payload and no latency term (estimates).
  Considered and dropped: a MetadataIQ export-interval item (DCI-189 and
  the 2026-12-10 note already set it aside), an XE7745 twin (already
  specced on the twins branch) and a Dell Pro 16 Premium twin (not
  confirmed on dell.com this run; the search found only the Dell Pro 16
  PC16250).

- **2026-12-11 16:00 ET slot, forty-fifth batch (DCI-221 to DCI-225).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` (head 651374e) and `add-ai-factory-twins`
  (head `5a22ed8`) are unchanged since the last run, so no item was started,
  finished or suspended, and DCI-008, DCI-033 and DCI-035 stay In progress.
  John has posted nothing in the channel since "Approve all" (already
  recorded), so DCI-201 to DCI-220 stay Proposed and the build order is
  unchanged. The five new items are Proposed. DCI-221 is the first visual
  item for DellPowerEdgeXE8812 (the map draws 4 of its 36 boards, so the
  rings carry a "× 9"). DCI-222 is the first Dell Pro 14 Plus anywhere on
  either branch: Dell's US product page (stored copy 2026-12-11) lists 15
  builds, 10 with a vPro label; one 235U build's card and spec block
  disagree on vPro, and the page names no AMT tier, adapter or memory
  form, so those wait on the manuals. DCI-223 is the catalog's first
  intermittent-encryption model; its file model, per-block false-flag rate,
  churn and damage rule are labelled estimates, and every table comes from
  exact hypergeometric and binomial sums. DCI-224 and DCI-225 read only the
  unchanged engines' constants and per-step rates (DCI-225's time shares
  are estimates). Considered and dropped: another PowerFlex durability item
  (DCI-114 covers it), Data Domain cleaning (DellPowerProtect already has
  `cleaning.py`), a print handout (twin-ui already has print styles).

- **2026-12-11 12:00 ET slot, forty-fourth batch (DCI-216 to DCI-220).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` (head 651374e) and `add-ai-factory-twins`
  (head `5a22ed8`) are unchanged since the last run, so no item was started,
  finished or suspended, and DCI-008, DCI-033 and DCI-035 stay In progress.
  John has posted nothing in the channel since "Approve all" (already
  recorded), so DCI-201 to DCI-215 stay Proposed and the build order is
  unchanged. The five new items are Proposed. DCI-216 is the first visual
  item for DellPowerEdgeR960, DCI-219 the first item that changes
  DellPowerEdgeR9810, DCI-217 the first Dell Pro Rugged 13 anywhere on
  either branch, and DCI-218 the catalog's first cold-weather model.
  DCI-216, DCI-219 and DCI-220 belong together: DCI-220's shared module
  can carry DCI-219's sub-NUMA clustering. Every engine figure in DCI-216,
  DCI-217, DCI-219 and DCI-220 comes from running the unchanged engines or
  their own functions. DCI-217: Dell's US product page for the RA13250
  (stored copy 2026-11-19) and its New Zealand page (airbay cover option)
  read 2026-12-11; the PR713260 "Extreme" refresh and its −29 to 63 °C
  range are StorageReview's report of Dell's 1 October 2026 launch,
  labelled as reported; the panel watts are an estimate scaled by nits and
  area. DCI-218: cell resistance, activation energy, cutoff, pack mass and
  thermal paths are estimates with a sensitivity table; the boot verdict
  at −29 °C holds in every row. DCI-219: the SNC modes and the on-die
  far-domain ratio are labelled to confirm and illustrative. Considered and
  dropped: an Alienware 16X Aurora laptop (PhysicsClient already models
  the Alienware 16 and 18), the PowerEdge C6615 (already a sled in the
  C6600 twin), an XE8812 coolant-flow item (its engine already sizes the
  flow), and a PowerEdge R7715 (close to DCI-002's R6715). None of the five
  duplicates an existing item, `TWIN_IMPROVEMENTS.md` or
  `future_enhancements/`.

- **2026-12-11 08:00 ET slot, forty-third batch (DCI-211 to DCI-215).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` (head 651374e) and `add-ai-factory-twins`
  (head `5a22ed8`) are unchanged since the last run, so no item was started,
  finished or suspended, and DCI-008, DCI-033 and DCI-035 stay In progress.
  John has posted nothing in the channel since "Approve all" (already
  recorded), so DCI-201 to DCI-210 stay Proposed and the build order is
  unchanged. The five new items are Proposed. DCI-211 is the first visual
  item for NvidiaReflex, DCI-213 the first thermal item for
  DellThinClient, and DCI-214 and DCI-215 the second items for
  DellOpenManageEnterprise and DellPowerRack. DCI-211 and DCI-212: every
  engine figure from running the unchanged engines (DCI-212 also found
  that PhysicsClient keeps drawing from an empty pack while plugged in to
  an undersized adapter). DCI-212: the Dell Pro Max 18 Plus from Dell's
  spec sheet (read 2026-12-11) and US configuration page (stored copy
  2026-12-09), Intel ARK for the Core Ultra 9 285HX, and StorageReview's
  review for the 175 W GPU limit and the battery test, labelled as a
  reviewer's reading. DCI-213: Intel ARK for the N150 (6 W, 105 °C); the
  shell, pad, vents, internal resistance and touch limit are estimates,
  and the fin's Bessel closed form was checked against finite
  differences. DCI-214 and DCI-215: drift rate, inventory cost, arrival
  pattern and retest figures are estimates; tables from deterministic
  scratch scripts. Considered and dropped: a G-SYNC low framerate
  compensation item (the twin already models it), a Jetson Orin Nano
  Super energy-per-token item (its README already pins tokens per joule),
  and another UltraSharp monitor or a PowerEdge R6625 as the new product
  (close to DCI-062, 132 and 187, and to the R6725 twin). None of the five
  duplicates an existing item, `TWIN_IMPROVEMENTS.md` or
  `future_enhancements/`.

- **2026-12-11 04:00 ET slot, forty-second batch (DCI-206 to DCI-210).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` (head 651374e) and `add-ai-factory-twins`
  (head `5a22ed8`) are unchanged since the last run, so no item was started,
  finished or suspended, and DCI-008, DCI-033 and DCI-035 stay In progress.
  John has posted nothing in the channel since "Approve all" (already
  recorded), so DCI-201 to DCI-205 stay Proposed and the build order is
  unchanged. The five new items are Proposed. DCI-206 is the first item
  for DellProRugged14's views; DCI-209 and DCI-210 are the first that
  change DellPowerEdgeXE9685L and DellNativeEdge. DCI-206 and DCI-209:
  every figure from running the unchanged engines. DCI-207: the Dell 14S
  and 16S from Dell's blog (14 May 2026) and both US product pages
  (stored copies dated 2026-12-10 and 2026-12-11); claim watts are exact
  (70 Wh ÷ hours), every power coefficient is left to a fit labelled as
  the twin's. DCI-208: the router skew is a labelled Zipf knob; tables
  from a deterministic scratch script, the closed form checked against a
  seeded Monte Carlo (seed 208) to 0.01 points. DCI-210: Dell KB 000457924
  confirms NativeEdge two-node clusters use a witness node; the 2-of-3
  quorum rule, MTBF, repair time and witness availability are estimates.
  Considered and dropped: a catalog consistency checker (tooling for the
  catalog, not the twins), an Exascale stripe-count
  item (the twin's four drawn servers each outrun a client, so stripe
  width never binds), and the RTX 5090 pin imbalance (DCI-168). None of
  the five duplicates an existing item, `TWIN_IMPROVEMENTS.md` or
  `future_enhancements/`.

- **2026-12-11 00:00 ET slot, forty-first batch (DCI-201 to DCI-205).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` (head 651374e) and `add-ai-factory-twins`
  (head `5a22ed8`) are unchanged since the last run, so no item was started,
  finished or suspended, and DCI-008, DCI-033 and DCI-035 stay In progress.
  The channel's only new message from John is "Approve all", already
  recorded below (DCI-161 to DCI-200 Approved in `0c3c59e`). The five new
  items are Proposed. DCI-201, DCI-203, DCI-204 and DCI-205 are the first
  items for NvidiaBlueField3, NvidiaJetsonAGXThor, DellPowerEdgeM9825 and
  DellPowerSwitchSN6600 beyond a mention (DCI-020, DCI-125). DCI-201:
  per-step figures from running the unchanged engine; it leaves the ghost
  DPU-mode and NIC-mode arrows to the planned `compare` adoption. DCI-202:
  the Dell Pro Dock WD25 from Dell's Docking Solutions Family Brochure
  (read 2026-12-11); the two-lane reading is this slot's inference from
  Dell's own resolution table, to be checked against the user's guide,
  whose sections did not load. DCI-203: stage times and watts from the
  engine; the spread σ, the action spacing and the clock-scaled 120W time
  are estimates; tables from a deterministic scratch script with a seeded
  check (seed 203). DCI-204 and DCI-205: constants from the engines;
  rise limits and pump behaviour in DCI-205 are estimates. Considered and
  dropped: PowerEdge M7725 as a second sled (the M9825 twin already
  carries its geometry), a BlueField-3 slow-path capacity item (one
  BlueField-3 item per slot), an SN6600 optics-power item (close to the
  Quantum-X Photonics and Z9964F twins), and PowerSwitch Z9864F-ON
  (already a row in the Z9964F twin). None of the five duplicates an
  existing item, `TWIN_IMPROVEMENTS.md` or `future_enhancements/`.

- **2026-12-10, John's approval of DCI-161 to DCI-200.** John wrote
  "Approve all" in the channel at 03:25 UTC on 2026-12-11 (22:25 ET on
  2026-12-10), covering every item then marked Proposed: DCI-161 to
  DCI-200. All 40 are now Approved here and in their specs, each with a
  history line; priorities are unchanged, and the build order keeps
  DCI-106, 109, 110, 107 and 108 first, then the rest as listed. Catalog
  and specs only; no application code.

- **2026-12-10 20:00 ET slot, fortieth batch (DCI-196 to DCI-200).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` (head 651374e) and `add-ai-factory-twins`
  (head `5a22ed8`) are unchanged since the last run, so no item was started,
  finished or suspended, and DCI-008, DCI-033 and DCI-035 stay In progress.
  The channel's last 30 messages hold nothing new from John; DCI-161 to
  DCI-195 stay Proposed. All five are the first items for their twins:
  DellPowerEdgeC6600, NvidiaGraceCPU, NvidiaConnectX8 and
  DellCircularDesign had no catalog row; "T360" appeared only as a source
  in DCI-120 and the T560 twin. DCI-196: per-step figures from running the
  unchanged engine with its own `fan_percent_for`; it complements the
  adopted sled-band visual rather than repeating it. DCI-197: the T360
  Technical Guide Rev. A06 (March 2025) and dell.com's US page (stored copy
  retrieved 2026-12-10, from $4,229.00); categories from the T560 twin's
  function reproduce Dell's own Category 5 and Category 4; four conflicts
  recorded, including that Rev. A06 carries no category-limit table.
  DCI-198: node ledger and budget from the twin; the V/f curve, slot
  count and prices are estimates; tables from a deterministic scratch
  script. DCI-199: constants from the engine; the buffer mix is
  illustrative; Che's values checked against a seeded LRU simulation.
  DCI-200: constants from the engine; second-life years and feedstock
  yield are estimates. Considered and dropped: a C6600 counter for air
  (it would change the twin's thesis, so DCI-196 only draws it), Dell Pro
  Max 18 Plus (close to the existing Pro Max Plus twin), a MetadataIQ
  schedule item (close to DCI-189's SyncIQ schedule), and a BlueField-3
  core-sizing item (its mode table already carries the counterfactual).
  None of the five duplicates an existing item, `TWIN_IMPROVEMENTS.md` or
  `future_enhancements/` (DCI-199 complements spec 51's
  `registration-fails` scenario).
- **2026-12-10 16:00 ET slot, thirty-ninth batch (DCI-191 to DCI-195).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` (head 651374e) and `add-ai-factory-twins`
  (head `5a22ed8`) are unchanged since the last run, so no item was started,
  finished or suspended, and DCI-008, DCI-033 and DCI-035 stay In progress.
  The channel's last 30 messages hold nothing new from John; DCI-161 to
  DCI-190 stay Proposed. DCI-191 and DCI-195 are the first items for
  DellPowerEdgeR9825, DCI-193 the first intelligence item for DellPowerMax,
  DCI-194 the first for DellPro14Premium. DCI-191: per-step figures from
  running the unchanged engine and `plans()`. DCI-192: "XE8640" matches
  nothing on either branch; dell.com's US page (stored copy retrieved
  2026-09-30, refreshed 09/19/2026, Contact Sales) and the technical guide
  Rev. A05 (December 2024) give the GPUs, LAAC with no facility water, 3+1
  PSUs and the A2 derate; memory maximum, processor generation, the "SXM4"
  label and the NVLink topology are recorded as open. DCI-193: tables from a
  deterministic scratch script; every battery, vault and policy constant
  is an estimate. DCI-194: S = 37 min from the trace; fleet shares are
  estimates. DCI-195: idle watts and soak hours from the trace; costs and
  the discovery law are estimates. Considered and dropped: PowerEdge HS5620
  (close to DCI-057's HS5610), an SN6600 RackView visual (its heat ledger
  and coolant flow are already adopted per `visual_adoption.json`), an
  M9825 warm-water item (its answer rested almost wholly on an unknown
  cold-plate resistance), and a Jetson AGX Thor power-mode item (the twin
  already has `power_modes()`). None of the five duplicates an existing
  item, `TWIN_IMPROVEMENTS.md` (DCI-193 complements its PowerMax "Vault
  drill") or `future_enhancements/`.
- **2026-12-10 12:00 ET slot, thirty-eighth batch (DCI-186 to DCI-190).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` (head 651374e) and `add-ai-factory-twins`
  (head `5a22ed8`) are unchanged since the last run, so no item was started,
  finished or suspended, and DCI-008, DCI-033 and DCI-035 stay In progress.
  John has written nothing new in the channel since "are the specs there?";
  DCI-161 to DCI-185 stay Proposed. All five new items go to twins the
  catalog had never extended (SafeID, UltraSharp 52 through the new 32-inch
  monitor, PowerEdge XR9700, PowerScale for Azure, DLSS). DCI-186: crossing
  totals from running the unchanged engine. DCI-187: "U3225QE" and
  "UltraSharp 32 4K" match nothing on either branch; dell.com's US page
  (stored copy retrieved 2026-12-09, $1,029.99, Add to Cart shown) gives
  the panel, ports, 140 W and 15 W Thunderbolt power and the 30.5 / 335 /
  0.5 W figures; per-port USB power is still to read from the user's
  guide. DCI-188: tables from a deterministic scratch script (quasi-steady,
  transient checked with Euler, tau about 407 s); every constant is a
  textbook correlation or an illustration, calibrated to the twin's
  0.05 K/W. DCI-189: closed form on the engine's constants; the 80 % / 10 h
  change profile and 5-minute job cost are estimates. DCI-190: computed
  from the engine's constants; the fixed share is an illustration.
  Considered and dropped: Dell Pro 13 Premium (close to the Pro 14 Premium
  twin and to last slot's XPS 13 second-machine pattern), PowerEdge R260
  (close to the T160 and R360 items), an LFC repeat-placement item for
  NvidiaGSync (the twin already models LFC), and a SafeID fingerprint
  false-accept item (kept SafeID to one item this slot). None of the five
  duplicates an existing item, `TWIN_IMPROVEMENTS.md` or
  `future_enhancements/`.
- **2026-12-10 08:00 ET slot, thirty-seventh batch (DCI-181 to DCI-185).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` (head 651374e) and `add-ai-factory-twins`
  (head `5a22ed8`) are unchanged since the last run, so no item was started,
  finished or suspended, and DCI-008, DCI-033 and DCI-035 stay In progress.
  John has written nothing new in the channel since "are the specs there?";
  DCI-161 to DCI-180 stay Proposed. All five new items go to twins the
  catalog had never extended (Alienware Area-51 desktop, XPS 14 through the
  new XPS 13, CloudIQ, Thin Client, Data Lakehouse). DCI-181: per-step and
  per-layout figures from running the unchanged engine; the vent constant
  120 is implied by the engine's 480 CFM at 16.0 Pa. DCI-182: "DX13260" and
  "XPS 13 (2026)" match nothing on either branch; dell.com's US page
  (stored copy retrieved 2026-12-09, $749.99, Add to Cart shown with a
  Sold Out / technical-issue notice) and Dell's blog of 31 May 2026 give
  the battery, panel, ports, weight, prices and the 17 h streaming claim
  with its conditions; the two sources differ on ports by processor and on
  price by date; the Core 5 320's power figures are still to read from
  Intel. DCI-183: tables from a seeded scratch script (seed 181, 600 paths
  steady, 400 with the growth step); every rate is an estimate. DCI-184:
  shares from a seeded simulation checked against the lognormal closed
  form; the timers are commonly documented defaults to confirm. DCI-185:
  closed form with every rate an estimate. Considered and dropped:
  PowerStore 5200Q (close to DCI-087's 3200Q), UltraSharp 32 6K (its DSC
  link lesson is DCI-062's), Alienware 16 Area-51 (the DellAlienware
  twin's power path), PowerEdge R7715 (close to DCI-002 and the R7725
  twins), an SRDF/Metro view and a PowerMax vault drill (both in
  `TWIN_IMPROVEMENTS.md`). None of the five duplicates an existing item,
  `TWIN_IMPROVEMENTS.md` or `future_enhancements/`.

- **2026-12-10 04:00 ET slot, thirty-sixth batch (DCI-176 to DCI-180).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` (head 651374e) and `add-ai-factory-twins`
  (head `5a22ed8`) are unchanged since the last run, so no item was started,
  finished or suspended, and DCI-008, DCI-033 and DCI-035 stay In progress.
  John has written nothing new in the channel since "are the specs there?";
  DCI-161 to DCI-175 stay Proposed. Four of the five new items go to twins
  the catalog had never touched (Pro Precision 5, PowerProtect One, Reflex
  as an item of its own, and the new R7725xd). DCI-176: per-region ledger
  and per-step memory figures from running the unchanged engine; it stops
  at the real machine and leaves the soldered ghost to the `compare` plan
  in `visual_adoption.json`. DCI-177: "R7725xd" is only mentioned as a host
  in `DellExascale` and `DellObjectScale`; dell.com's US page (stored copy
  2026-12-04, refreshed 12/03/2026, Contact Sales, no price) gives the
  processors, memory, 24 U.2 and 40 E3.S bays, slots, supplies and size;
  the technical guide Rev. A03 gives "up to 128 lanes", the riser table
  and the ambient limits, lists only the 24-drive storage layout, and its
  last 12,553 characters are still to read; the drive rate (14 GB/s) is an
  estimate. DCI-178: table, crossovers and fixed point from a scratch
  script; ρc_p is physics, KIOXIA's EDSFF E3 page gives the 25 W and 40 W
  E3.S limits, every other constant is an estimate. DCI-179: table from a
  minute-level scratch search with all durations and RPOs illustrative.
  DCI-180: closed form checked against a seeded simulation; jitter
  magnitudes are estimates and no NVIDIA source describes a margin.
  Considered and dropped: building DellMDR from its spec (covered by
  `future_enhancements/48`), a laptop skin item (DCI-105), an R7725xd lane
  ledger on its own (DCI-067's idea). None of the five duplicates an
  existing item, `TWIN_IMPROVEMENTS.md` or `future_enhancements/`.

- **2026-12-10 00:00 ET slot, thirty-fifth batch (DCI-171 to DCI-175).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` is unchanged (head 651374e) and
  `add-ai-factory-twins` is unchanged since the last run (head `5a22ed8`,
  John's merge of this branch and a `CLAUDE.md` note); no application code
  changed, so no item was started, finished or suspended, and DCI-008,
  DCI-033 and DCI-035 stay In progress. John's newest channel messages
  ("which ones have I not approved?", "how long will it take to build",
  "are the specs there?") are questions and change no status; DCI-161 to
  DCI-170 stay Proposed. Four of the five new items go to twins the catalog
  had never touched (DRIVE Hyperion, Pro Precision 7 R1 through DCI-173,
  Omniverse, Fort Zero). DCI-171: per-step holders and durations from
  running the unchanged engine (742,120 ms; 120 ms hold, 3.0 m;
  660,120 ms shadow); the car length is illustrative. DCI-172: "Pro Max
  Slim" and "FCS1250" match nothing on either branch; dell.com's US page
  (read 2026-12-10, $1,575.00, Add to Cart shown with a technical-issue
  notice) gives the processors, 360 W Platinum supply, cooler and card
  options, slots and size; the owner's manual's power-ratings page (stored
  copy 2026-09-29) gives the 12VA / 12VB / 12VC rails of 18, 18 and 13 A
  and a 260 W Bronze unit the US configurator does not list; Intel ARK
  gives the 285K's 125 / 250 W. Which rail feeds the processor, the rest
  of system watts and the 90 % regulator efficiency are open or estimates.
  DCI-173: closed forms checked against a scratch simulation (dt 0.05 s);
  τ, every thermal resistance and capacitance, idle power and leakage are
  estimates, and reading a cooler's name as its steady state is stated as
  circular. DCI-174: behaviours derived from OpenUSD's LIVERPS ordering as
  the twin's own docstring states it; the selection-resolution rule is to
  re-read. DCI-175: the table is the closed forms with S, μ and D as
  estimates. Considered and dropped: Dell 14 Plus and Dell Pro 16 Plus
  laptops (close to DCI-157 and PhysicsClient's presets), PowerSwitch
  N2200 (an older campus line beside the modeled E3200), a SafeID
  fingerprint false-accept ledger (no Dell figure for the match rate).
  None of the five duplicates an existing item, `TWIN_IMPROVEMENTS.md` or
  `future_enhancements/`.

- **2026-12-09 20:00 ET slot, thirty-fourth batch (DCI-166 to DCI-170).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check: `main` is unchanged (head 651374e).
  `add-ai-factory-twins` moved to `5a22ed8`, but its two new commits are
  John's merge of this branch (`2079cb6`) and a `CLAUDE.md` note naming
  this catalog as the live backlog; no application code changed, so no
  item was started, finished or suspended, and DCI-008, DCI-033 and
  DCI-035 stay In progress. John has written nothing new in the channel
  since "ok i approve all 100 of those new items" (applied in `9637f8c`);
  DCI-161 to DCI-165 stay Proposed. Four of the five new items go to twins
  the catalog had never touched (XE9785L, RTX 5090, Secure Connect
  Gateway, Private Cloud). DCI-166: link counts and the K8 decompositions
  (Walecki: 3 Hamiltonian cycles and a perfect matching; Tillson: 7
  directed Hamiltonian cycles) are standard; per-link figures are the
  twin's. DCI-167: "R760xa" matches nothing on either branch; dell.com's
  US product page gives the processors, 2U air-cooled build, front bays and
  the 2800 W Titanium and 2400 W Platinum supplies, with no price; the
  Installation and Service Manual's expansion-card guidelines give the
  front "FH DW" and "FH SW" risers, their processor mapping and card
  counts; the thermal matrix is still to read, so the 17 K inlet example
  is an estimate. DCI-168: every figure from a scratch script under
  stated estimates (θ_s, θ_m, θ_w, κ, E_a); Lemma 1, the crowding table and
  the runaway current are closed forms; the aging dates are uncalibrated
  and only their ratios are claimed. DCI-169: the table is the closed
  form with S = 12 MB (the twin's own illustrative size), D and c
  estimates. DCI-170: the table is from a scratch script with server
  cores, node TB, bay headroom and storage increment as estimates.
  Considered and dropped: PowerEdge XE9640 (only a mention in
  CustomerSetup, but its current availability on dell.com was not
  confirmed), Dell Pro Precision 7 R1 latency budget (close to DCI-140's
  jitter buffer), PowerProtect One backup window (PhysicsDataDomain
  already models the window). None of the five duplicates an existing
  item, `TWIN_IMPROVEMENTS.md` or `future_enhancements/`.

- **2026-12-09 16:00 ET slot, thirty-third batch (DCI-161 to DCI-165), and
  John's approval of 100 items.** This slot's scheduled run could not
  start, so the channel started this run. John wrote "ok i approve all 100
  of those new items" in the channel at 21:46 UTC, answering a list of the
  100 items then marked Proposed (DCI-056 to DCI-160, leaving out the
  five already Approved, DCI-106 to DCI-110, and the In progress DCI-008,
  DCI-033 and DCI-035). All 100 are now Approved here and in their specs,
  each with a history line; priorities are unchanged, and the build order
  keeps DCI-106, 109, 110, 107 and 108 first, then the rest as listed.
  This run's five new items stay Proposed, since his approval covered the
  existing list only. Carry-over check: neither branch has moved
  (`main` head 651374e, `add-ai-factory-twins` head `8a5be8a`), so no item
  was started, finished or suspended. Four of the five go to twins the
  catalog had never touched. DCI-161: every step and figure is from
  running the unchanged S5448F engine (bonds on one member on steps 7 to
  10, delay-restore from 3,990 s to 4,080 s, capacity 9,600 / 4,800 Gb/s);
  it draws the pair's own state and leaves the planned single-switch
  CompareView ghost alone. DCI-162: "QC24250" and "Pro 24" match nothing on
  either branch; dell.com's US page (stored copy 2026-12-07, $1,768.00,
  "Sold Out" with a technical-issue notice) gives the processors, panel,
  ports, size and weight; Dell's brochure (v2 04/2025) lists 160 W Bronze
  and 240 W Platinum internal supplies without saying which model takes
  which; Intel ARK gives the Ultra 5 235's 65 W base and 121 W turbo.
  Panel, platform and efficiency watts are estimates. DCI-163: the Type 4
  identity (90 = 71.3 + 18.7 W at 1.73 A through 6.25 Ω) closes exactly;
  every bundle figure is from a scratch script under the "hot channel"
  reading of 12.5 Ω, and under the other reading a warm 100 m Class 8 link
  exceeds 1.73 A, so the standard has to be read first; k_eff and h are
  estimates that move the answer by 2.6 times. DCI-164: Scout's shape is
  from the Transformers config docs; the 12-global / 36-chunked split and
  the runtime's cache mode are to confirm. DCI-165: S = 68.3 s from the
  trace; waits from the M/D/1 closed form and a seeded simulation; the
  batching cost c is an estimate. Considered and dropped: PowerEdge
  XR4000 (already modeled in PhysicsXR), R6615 (close to R6715),
  PowerSwitch S5248F-ON (close to DCI-142's S5212F-ON). None of the five
  duplicates an existing item, `TWIN_IMPROVEMENTS.md` or
  `future_enhancements/`.

- **2026-12-09 12:00 ET slot, thirty-second batch (DCI-156 to DCI-160).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check first: neither branch has moved since the
  thirty-first batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. John has
  written nothing new in the channel's last 30 messages since "Approve
  DCI-106, 107 108 109 110" (applied in `b518d31`); those five stay
  Approved at the top in the order 106, 109, 110, 107, 108, then DCI-056.
  Four new items go to twins the catalog had never touched. DCI-156 and
  DCI-160 go in at P1 after DCI-151. DCI-156: running the XE9780 engine
  gives power 0 to 13,000 W, fans 1,600 W at 90 % on step 7, ports up 8
  from step 6 and 0 slots on every GPU's path; the 19,200 W bank is the
  engine's six 3,200 W supplies and its step-7 narration. DCI-160: the
  Elite engine has no data-location field, so 66 % at step 6 is the
  trace's own clock (720 s to 21,600 s) under a constant-rate assumption
  the spec states; IOPS 230k and 245k against the test's 85 % floor.
  DCI-157: "Pro Max 14" and "MC14250" match nothing on either branch;
  dell.com's US page (stored copy retrieved 2026-12-08, marked
  "Unavailable" with a technical-issue notice, no price) gives the
  processors, RTX PRO 500 Blackwell, 72 Wh, 1.79 kg and ports; the spec
  sheet gives the 100 W and 130 W USB-C adapters and 28 W base power;
  NVIDIA's comparison page gives 35 to 75 W graphics power. The
  configured GPU power and the US page's "45W" against 28 W are open.
  DCI-158: every table cell is from a scratch script; only Dell's
  4,987 W and 4,207 W and the 64 cages are sourced, module power, fan
  wall, airflow and case resistance are estimates, and the 772 W
  exhaust fan bill at 35 °C landing near Dell's 780 W gap is reported as
  a consistency check, not a calibration. DCI-159: the 2-cycle and
  3-cycle results come from a scratch script over the twin's anatomy;
  the engine's `cables_moved` (2) matches the plan's move count. The
  RTX 5090 connector, PowerStore Elite rebalance throttle and Secure
  Connect Gateway alert-delay ideas were considered and dropped (the
  first is already in the twin's `sharing` table; the other two rest
  almost wholly on estimates). None of the five duplicates an existing
  item, `TWIN_IMPROVEMENTS.md` or `future_enhancements/`.

- **2026-12-09 08:00 ET slot, thirty-first batch (DCI-151 to DCI-155).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check first: neither branch has moved since the
  thirtieth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed; the old `claude/project-thread-h6u8jy`
  branch is still the 2026-12-04 first five specs), so no item was
  started, finished or suspended; DCI-008, DCI-033 and DCI-035 stay In
  progress. John has written nothing new in the channel's last 30
  messages since "Approve DCI-106, 107 108 109 110" (applied in
  `b518d31`); those five stay Approved at the top in the order 106, 109,
  110, 107, 108, then DCI-056. All five new items go to twins the catalog
  had never touched or to a new twin. DCI-151 goes in at P1 after DCI-146
  (a layout helper and layers in an existing map, no engine change);
  running the PowerRack engine gives 78 connections (70 internal: compute
  20, networking 36, storage 14; 8 site landings 3/3/2), all 70 made at
  step 1, `racksValidated` 3 from step 2 and site landings 3, 5, 8 at
  steps 5 to 7; `RackView` already takes `made` but draws only the site
  landings. DCI-152, "XR5610" appears only in `DellNativeEdge`'s catalog
  and `CLAUDE.md`; dell.com's UK page (stored copy retrieved 2026-11-11,
  "Last Refreshed on 11/10/2026", Contact Sales, no price) and the
  technical guide Rev. A02 (December 2024) give the specifications and
  the front/rear split; the thermal matrix was read through a summary and
  must be re-read cell by cell, and the guide's Xeon Silver 4514Y against
  the page's "4th Generation" is an open question. The PowerProtect
  DD9910F was considered first and dropped because `DellPowerProtect`
  already lists it in its catalog and anatomy; the item is kept distinct
  from DCI-107 by its lesson (chassis direction, not card size).
  DCI-153, every table is from a scratch script (Poisson counts, normal
  approximation in the seeded comparison, log-uniform prior on the
  corrupted fraction); N = 10⁶ files, α = 10⁻⁴, β = 0.99, the ramp and
  the onset prior are estimates, and the spec requires an exact-Poisson
  independent re-computation. DCI-154, the engine's 12 + 3 GB split is
  reproduced by a Zipf router with s ≈ 0.312; dense 8 GB, 256 experts and
  0.1 MB of KV per token are estimates. DCI-155, the interval, the
  15-minute assessment and code 13 are the engine's sourced constants;
  boot rate and offline share are estimates, and whether the boot
  assessment verifies the BIOS is to be confirmed. None of the five
  duplicates an existing item, `TWIN_IMPROVEMENTS.md` or
  `future_enhancements/`.

- **2026-12-09 04:00 ET slot, thirtieth batch (DCI-146 to DCI-150).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check first: neither branch has moved since the
  twenty-ninth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. John has
  written nothing new in the channel's last 30 messages since "Approve
  DCI-106, 107 108 109 110" (applied in `b518d31`); those five stay
  Approved at the top in the order 106, 109, 110, 107, 108, then DCI-056.
  Four new items go to twins the catalog had never touched and one is a
  new twin. DCI-146
  goes in at P1 after DCI-141 (a layout helper and layers in an existing
  map, no engine change); running the XE9712 engine gives nominal
  branches 0, 0, 18 … and domain 72 from step 6, and coolant-fault
  step 12 at 17 branches, 68 powered, 0 in the domain with t3 failed;
  `visual_adoption.json` already charts these counts, so the item draws
  place (which tray, which branch), not count. DCI-147, "DS-77" appears
  nowhere on either branch; Dell's US page for the Connectrix DS-7710B
  (metadata "Last Refreshed on 12/08/2026", stored copy retrieved
  2026-12-08, Contact Sales, no price) gives 8 to 24 ports in kits of 8,
  8/16/32/64G, 57.8 Gb/s line rate, 1U, 4.24 kg, 0 to 40 °C, and "a
  single integrated power and fan unit" beside a heading of "Three
  integrated fans"; the page metadata's 8-to-32 ports and both fan
  statements are open questions, and H18424.7 (DS-7720B and DS-7730B
  only) supplies family figures labelled as such. DCI-148, every table
  is from a scratch script with a seeded frame-level simulator (FIFO and
  VOQ, 8 and 64 credits, 2.95 to 3.02 Gb/s against 3.0 closed form); the
  engine's `VICTIM_STALL_MICROS = 700_000` matches a 3 Gb/s drain, not
  its own `SLOW_GBPS = 1.0`; F_Port credits, the 220 ms edge hold time,
  the 2.5 µs zero-credit tick and proportional interleave are estimates.
  DCI-149, IGX's ledger is 30 + 1 + 1 + 10 = 42 ms (`stopLatencyMs` is
  cumulative, 32 at the output); `q`, pause rate and mean are estimates
  and ISO 13855 is to be read. DCI-150, the six-server trace gives 52
  minutes under every rule, the 48-server table is from a seeded scratch
  fleet and the 90 % survivor ceiling is an estimate. None of the five
  duplicates an existing item, `TWIN_IMPROVEMENTS.md` or
  `future_enhancements/`; the PowerScale PA110 accelerator node was
  considered for the new product and dropped because no Dell page read
  today gave its specifications.

- **2026-12-09 00:00 ET slot, twenty-ninth batch (DCI-141 to DCI-145).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check first: neither branch has moved since the
  twenty-eighth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. John has
  written nothing new in the channel's last 30 messages since "Approve
  DCI-106, 107 108 109 110" (applied in `b518d31`); those five stay
  Approved at the top in the order 106, 109, 110, 107, 108, then DCI-056.
  This batch goes to five twins the catalog had never touched. DCI-141
  goes in at P1 after DCI-136 (a layout helper and layers in an existing
  map, no engine change); running the Jetson engine gives the 15 W row
  at 14.5 W module (3.0 / 7.5 / 2.0 / 2.0) with 0.5 W headroom and the
  25 W row at 24.0 W (3.5 / 14.0 / 3.5 / 3.0) with 1.0 W, and the
  README's table has the 25 W row's CPU cap at 1,344 MHz against
  1,497.6 in the 15 W row. DCI-142, "S5212" appears nowhere on either
  branch; Dell's US product page (read 2026-12-09, no price) gives
  half-width 1U, 880 Mpps, 0 to 45 °C, and the S5200-ON spec sheet (no
  date shown) gives 12 SFP28 and 3 QSFP28, 1.08 Tbps, 440 Mpps, 906 ns,
  32 MB, 140 W typical and 304 W maximum, fixed fans and supplies, and a
  tandem tray; the two packet rates and the 1.08 Tbps against 1.2 Tbps
  of port arithmetic are recorded as open questions, and how many ports
  the VLT pair link takes is an estimate the twin exposes as a control.
  DCI-143, every table is from a scratch script calibrated to the
  twin's own 3,000,000 nit-hour budget (10,000 h at 300 nits), with
  β = 0.6, n = 1.7 (swept 1.5 to 1.9), headroom 15 %, E_a 0.4 eV and a
  2 % visibility threshold all estimates; the engine's 862.7 nit-hour
  HUD zone and 627.7 spread were re-read from a run. DCI-144, the
  twin's catalog option quotes "four or eight hours of holdover" from a
  reseller's copy of Dell's guide and says the trace models no outage;
  every oscillator figure is an estimate and the 1.5 µs budget is to be
  confirmed from ITU-T and 3GPP. DCI-145, all constants are the GB10
  engine's own except the 94 layers and the 10 µs tensor-split crossing,
  both estimates. None of the five duplicates an existing item,
  `TWIN_IMPROVEMENTS.md` or `future_enhancements/`; a Z9964F switch
  waffle on `FabricView` was considered first and dropped because the
  twin's adopted charts already draw the same switch and optics counts.

- **2026-12-08 20:00 ET slot, twenty-eighth batch (DCI-136 to DCI-140).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check first: neither branch has moved since the
  twenty-seventh batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed; the old `claude/project-thread-h6u8jy`
  branch is still the 2026-12-04 first five specs), so no item was
  started, finished or suspended; DCI-008, DCI-033 and DCI-035 stay In
  progress. John's only new message in the channel's last 30 is "Approve
  DCI-106, 107 108 109 110", already applied in `b518d31`; those five stay
  Approved at the top in the order 106, 109, 110, 107, 108, then DCI-056.
  DCI-136 goes in at P1 after DCI-131 (a layout helper and layers in an
  existing map, one additive arithmetic field). New items checked against
  the code: DCI-136, `LoopView.tsx` takes no `StreamState`; running the
  GeForce NOW engine gives photon 42,500 µs (uplink 10,000, downlink
  13,500), degrade 128,583 µs with 75,000 µs of queue wait and 9 late of
  133, adapt 43,250 µs and 38 late of 241, which is why the ring's lap is
  the photon round trip and longer trips spiral outward;
  `future_enhancements/assets/visual_adoption.json` marks this twin's flow
  visual "na", and the DellThunderboltDock flow visual (considered first)
  is already "planned" there, so it was not proposed. DCI-137, "R770AP"
  appears only in DellPERC13's catalog; dell.com's US page (read
  2026-12-09, Contact Sales, no price) and the spec sheet give 6900-series
  P-cores up to 128, 24 RDIMM slots up to 6400 MT/s, 3 TB, air cooling;
  Intel's 6980P page (stored copy retrieved 2026-12-08) gives 12 channels,
  500 W and MRDIMM 8800, which Dell's sheet does not list, so the MRDIMM
  row is a labelled ghost. DCI-138, DellObjectScale has no read latency
  (only `PAGE_MS`); every table is from a scratch script on M/M/1 nodes
  with a slow-node mixture, with T_s, s, m and ρ estimates, and hedging is
  framed as a design option the 12 + 4 code allows, not documented
  ObjectScale behaviour. DCI-139, `PhysicsFabric/MODEL.md` §2.3 lists
  dynamic thresholds as left out; the table re-uses MODEL.md's `q_peak`
  and constants and its static row reproduces the documented 9 senders.
  DCI-140, `SLACK_US = 16_000` is illustrative and no jitter term exists;
  jitter means per path are estimates. None of the five duplicates an
  existing item, `TWIN_IMPROVEMENTS.md` or `future_enhancements/`.

- **2026-12-08, John's approval of DCI-106 to DCI-110 (not a scheduled
  batch).** John wrote in the channel at 23:31 UTC (18:31 ET), "Approve
  DCI-106, 107 108 109 110". This adds Approved to the status list, between
  Proposed and In progress, meaning John has approved the item for
  building. The five are set to Approved at P1 and moved to the top of the
  table and of Next to build, ahead of DCI-056, in this build order:
  DCI-106 and DCI-109 first, both in PhysicsFabric (the gray link drawn,
  then the drain decision on it); DCI-110 next, because DCI-107 builds its
  XR7620 rules on DCI-110's restriction-matrix type; then DCI-107; then
  DCI-108, the XL deep-reasoning item, last. Nothing else changed: no item
  was started, finished, suspended or declined, and no application code
  was touched. The 2026-12-07 "Approve DCI-041" to "Approve DCI-045" stay
  as the twenty-second batch recorded them (already Implemented). Later
  runs should keep these five at the top until they move to In progress.

- **2026-12-08 16:00 ET slot, twenty-seventh batch (DCI-131 to DCI-135).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check first: neither branch has moved since the
  twenty-sixth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. John's messages
  in the channel's last 30 hold nothing new ("Run this slot now" and the
  2026-12-07 approvals already recorded in the twenty-second batch), so
  nothing was approved, suspended, declined or reprioritised. DCI-056 stays
  first. DCI-131 goes in at P1 after DCI-126: one layout helper and four
  layers in an existing map, with no backend change. New items checked
  against the code: DCI-131, `GpuView.tsx` takes `instancePhases` only;
  running the engine gives `saturate` demand [122, 500, 140, 28],
  delivered [122, 200, 140, 28], time-slicing [96, 480, 96, 28] and 30.0 %
  stranded, which is the 210 idle units the item hatches. DCI-132,
  "U2725QE" appears on neither branch; dell.com's UK page (stored copy
  retrieved 2026-12-08, part 210-BQTL, £599.40 with Add to Basket) gives
  the panel, sensor, power and 140 W EPR figures, and the user's guide's
  Table 22 (Pon 27.5 W, TEC 92 kWh) was read through a manuals.plus mirror,
  so both are marked to re-read from Dell; the lux-to-brightness law and
  the class's watts are estimates. DCI-133, no silicon wear mechanism
  appears on either branch; the tables come from a script on the
  H100-SXM profile's own power and thermal constants, with every wear
  constant (activation energies, exponents, weights, the 5-year design
  life) an estimate and the TDDB exponent and EM activation energy swept.
  DCI-134, both candidate layouts pass `planner.fits` (checked by running
  it); the drain time is an estimate. DCI-135, DellPowerStore has no rate
  model; Dell's 5:1 guarantee is from the twin's own sources, and every
  rate and capacity in the table is an estimate. None of the five
  duplicates an existing item, `TWIN_IMPROVEMENTS.md` or
  `future_enhancements/`; DCI-135 is the rate-and-level complement of
  `TWIN_IMPROVEMENTS.md`'s single-write "Write-path workload" for
  PowerStore, and its spec says how the two fit.

- **2026-12-08 12:00 ET slot, twenty-sixth batch (DCI-126 to DCI-130).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check first: neither branch has moved since the
  twenty-fifth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. John's messages
  in the channel's last 30 are unchanged ("Run this slot now" and the
  2026-12-07 "Approve DCI-041" to "Approve DCI-045", left as recorded in the
  twenty-second batch), so nothing was approved, suspended, declined or
  reprioritised. DCI-056 stays first. DCI-126 goes in at P1 after DCI-121.
  New items checked against the code: DCI-126, `LightpathView` draws
  nothing inside `mpo` or `els-bank`, and the trace already carries
  `portsDown`, `cfPortsDown`, `failedEls` and `slotEmptyMinutes`; the
  port-to-ELS and port-to-OSA mapping is the twin's reading. DCI-127,
  "R660xs" appears on neither branch; dell.com's US product page (metadata
  generated 12/08/26) shows $20,024.59 with Add to Cart, while a second US
  configurator page (stored 12/07/26) shows its default build out of stock
  with its only processor no longer available; the manual's environmental
  tables (stored copy retrieved 2026-09-23) give the three slopes, and the
  thermal restriction tables were read through a page summarizer, so every
  cell is marked to re-read from the manual; the crossings and 3,048 m
  limits are by hand and by script. DCI-128, NvidiaRunAI has no power,
  clock or watt anywhere; the step-4 allocation (7 workloads, 32 GPUs) was
  taken by running the engine, and the four-policy and eviction tables
  come from a script with every m, u and Pmax an estimate. DCI-129,
  DellVxRail computes no capacity or layout; the adaptive RAID-5 rule and
  24-hour figure are from Duncan Epping's Yellow Bricks post (15 November
  2022), to be confirmed in Broadcom's documentation. DCI-130, the counts
  are the engine's; all failure rates and repair times are estimates, and
  the break-even table is from a script. None of the five duplicates an
  existing item, `future_enhancements/` (51 lists the photonics laser
  failure scenario, which DCI-126 draws without changing) or
  `TWIN_IMPROVEMENTS.md` (its VxRail entries are node-add, stretched
  cluster and ESA-versus-OSA).

- **2026-12-08 08:00 ET slot, twenty-fifth batch (DCI-121 to DCI-125).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check first: neither branch has moved since the
  twenty-fourth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. John's messages
  in the channel's last 30 are the same as last slot ("Run this slot now"
  and the 2026-12-07 "Approve DCI-041" to "Approve DCI-045", left as
  recorded in the twenty-second batch), so nothing was approved, suspended,
  declined or reprioritised. DCI-056 stays first. DCI-121 goes in at P1
  after DCI-116: one engine field, one layout helper and an overlay in an
  existing map. New items checked against the code: DCI-121, the engine
  run gives 8 nodes until step 9, 16 after, and `fragments_moved(c, 8, 16)`
  = 8 for every chunk; `ObjectPathView` draws no placement, and its node
  description already says each of the first eight nodes holds two.
  DCI-122, "R7625" appears on neither branch; confirmed on dell.com (US
  product page, stored copy generated 12/04/26, "Starting at $12,198.99"
  with Add to Cart, default one 9124 in the 12 x 3.5-inch 1CPU chassis
  with Riser Config 9) and the technical guide Rev. A07 (July 2026), whose
  Table 13 makes Config 9 the only one-processor riser (2 x8 + 1 x16, all
  on CPU 1) and which rules GPUs out of 12 x 3.5-inch builds; the guide's
  last 13,863 characters and its thermal rows are marked to re-read, and
  Config 9's x16 slot being low profile is inferred from dell.com's
  wording. DCI-123, PhysicsCDU has no tank, pressure or leak; density from
  Dow's DOWFROST data sheet (30 % by volume, three rows), the state and
  margin tables from a closed-form script, and the detector table from a
  seeded one-minute simulation (eight leak-free years per threshold, 20
  leaks per cell); every tank, alarm and sensor figure is an estimate, and
  the best detector's numbers are a lower bound because the simulated
  truth uses the detector's own model. DCI-124, the 320 TB and the
  exposure fractions 15/16, 8/9 and 1/2 checked against the engine's
  placement and a 2,000-chunk Monte Carlo (0.892 for random order); the
  rebalance rate is illustrative. DCI-125, the six twins' coolant figures
  read from their engines and page copy; Dow's rows give ρ·c_p 3.950,
  3.979 and 3.989 kJ/(L·K) at 10, 40 and 65 °C.

- **2026-12-08 04:00 ET slot, twenty-fourth batch (DCI-116 to DCI-120).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check first: neither branch has moved since the
  twenty-third batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. John's messages
  in the channel's last 30 are the same as last slot ("Run this slot now"
  and the 2026-12-07 "Approve DCI-041" to "Approve DCI-045", left as
  recorded in the twenty-second batch), so nothing was approved, suspended,
  declined or reprioritised. DCI-056 stays first. DCI-116 goes in at P1
  after DCI-111: one frontend helper and three layers in an existing map,
  with no backend change. New items checked against the code: DCI-116,
  `ControllerView.tsx` brightens active regions only and draws no value
  from `WriteState`; the save energy (307.2 J), arming line (384 J) and aged
  ceiling (560 J) recomputed from the engine's constants. DCI-117, "R760xs"
  appears on neither branch; confirmed on dell.com (US product page,
  "Starting at $15,956.82" with Add to Cart, generated 12/08/26), the spec
  sheet (April 2023), the manual's memory page (live) and its thermal
  restriction matrix (stored copy of 2026-10-18); the six-build table
  applies Dell's "most restrictive component" rule to Table 3, and Table 1's
  two HPR rows are marked to reconcile. DCI-118, the edge powers come from
  running the unchanged GPU engine on every profile (largest teaching-size
  rise 96 W on H100, full-die edge 549 W); the ladder results from an exact
  discretisation (matrix exponential, first-order hold) with a bisection
  for the 184 ns ramp, and the damped single-stage estimate (336 mV)
  checked against the simulation (343 mV); every ladder constant and the
  0.8 V rail are illustrative, and the stretcher trap is marked to
  re-derive with an event-driven integrator. DCI-119, NvidiaTriton has no
  token-length notion; NVIDIA's TensorRT-LLM backend model-configuration
  page gives `batching_strategy`, `batch_scheduler_policy` and the KV
  settings; both tables from a seeded script, occupancy checked against the
  closed form. DCI-120, T560 judges sound power only; the 1 m free-field
  relation reproduces 8 of the 10 transcribed bystander figures exactly,
  with Basic operating and both Hilltop cells marked to re-read.

- **2026-12-08 01:00 ET slot, twenty-third batch (DCI-111 to DCI-115).**
  This slot's scheduled run could not start, so the channel started this
  run. Carry-over check first: neither branch has moved since the
  twenty-second batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. John's messages
  in the channel's last 30 are the same as last slot ("Run this slot now"
  and the 2026-12-07 "Approve DCI-041" to "Approve DCI-045", left as
  recorded there), so nothing was approved, suspended, declined or
  reprioritised. DCI-056 stays first. DCI-111 goes in at P1 after DCI-106:
  two derived engine fields, one layout helper and a layer in an existing
  map. New items checked against the code: DCI-111, `TrayView.tsx` draws
  blind-mate marks and edge lines only, while the engine already counts the
  cabled design (10 cables, 10 hoses). DCI-112, "R7615" appears on no
  branch; confirmed on dell.com (US product page, stored copy with build
  stamp 11/26/26, $10,098.99 with Add to Cart) and the Installation and
  Service Manual's memory and GPU pages, which give the 4800 MT/s clock-down
  and the GPU rules; the channel count is inferred and marked to confirm.
  DCI-113, PhysicsRackPower's accumulator reproduced tick for tick (it gives
  the `breaker-math` trip at t = 197 s, the narration's t + 78 s) and shown
  to trip at 110 % in 285 s, against IEC 60898-1's 1.13 In for an hour
  (Schneider FAQ FA369327); the two-body model's tables come from 0.1 s and
  0.01 s simulations checked against the closed forms, and the standard's
  2.55 In row is marked to read. DCI-114, the PowerFlex engine has no
  protection-scheme parameter; Dell's 5.0 technical overview gives 2+2 and
  8+2 minimums, usable fractions and the 64 KiB strip; read volumes follow
  from the stripe layout and speeds are illustrative. DCI-115, counted with
  `git grep`: 118 copied `region-pulse` keyframes, at least 81 twins with no
  reduced-motion rule reaching them.

- **2026-12-08 00:00 ET slot, twenty-second batch (DCI-106 to DCI-110).**
  Run at John's request ("Run this slot now"), because the scheduled runs
  since the twenty-first batch could not start. Carry-over check first:
  neither branch has moved (`main` head 651374e, `add-ai-factory-twins`
  head `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. John's messages
  in the channel's last 30: "Run this slot now", and on 2026-12-07 "Approve
  DCI-041" to "Approve DCI-045". Those five are already Implemented in
  `8a5be8a`, the catalog has no Approved status, and his intent was not
  confirmed, so their status is left as is. Nothing was suspended, declined
  or reprioritised. DCI-056 stays first. DCI-106 goes in at P1 after
  DCI-101: two engine fields, one layout helper and drawing inside the
  existing link group. New items checked against the code: DCI-106,
  `FabricView.tsx` colours links by load only and reads neither
  `linkHealth` nor `ecmp`, and the engine records no key for the gray link;
  loads and goodput factors from running the unchanged engine on
  `sn6000-static`. DCI-107, "XR7620" appears on neither branch except as an
  example endpoint in `DellNativeEdge`; confirmed on dell.com (US product
  page, stored copy refreshed 11/26/2026, Contact Sales) and the technical
  guide Rev. A03 of December 2024, read in full in two parts; Table 49's
  columns did not survive extraction and are marked to re-read, and three
  disagreements (Table 48 against Table 49, and two between page and guide)
  are recorded. DCI-108, PhysicsCDU has a stored-heat loop but no outage
  event or facility volume; every table computed from the twin's own
  constants with a two-node script and checked against a 50 ms Euler
  simulation (the naive closed form was 0.4 to 0.8 min short; the corrected
  one matches). DCI-109, the drain lines by bisection on the engine's own
  goodput function; the engine's discontinuous queue rule is kept apart from
  the smooth reasoning. DCI-110, R6725's `matrix.py` applies one 300 m
  altitude slope to A2, A3 and A4, while the XR7620 guide gives four
  per-class slopes; the R6725 manual's Tables 27 to 29 are marked to re-read,
  not assumed wrong.

- **2026-12-07 04:00 ET slot, twenty-first batch (DCI-101 to DCI-105).**
  This slot's scheduled run could not start, so this run was started
  separately. Carry-over check first: neither branch has moved since the
  twentieth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. The channel's
  last 30 messages contain none from John, so nothing was approved,
  suspended, declined or reprioritised. DCI-056 stays first. DCI-101 goes
  in at P1 after DCI-096: one engine field, one helper on the existing
  `ledgerflow` layout and a drawing inside `DeviceView`. New items checked
  against the code: DCI-101, `DeviceView.tsx` paints temperature only; the
  table comes from running `undersized-charger` and `three-engines` on the
  unchanged engine (supply identity holds to 0.1 W on every row). DCI-102,
  "R360" appears on neither branch; confirmed on dell.com (US product page,
  stored copy modified 12/04/26, "Starting at $4,399.00"), the spec sheet
  and technical guide Rev. A03 (all 110,856 characters); the guide's two
  internal inconsistencies are recorded; the R360's power draw is not
  published, so the closet model is illustrative. DCI-103, running
  NvidiaRunAI's engine shows every 8-GPU gang straddling two nodes under
  all three policies; the steady-state and consolidation tables come from
  a seeded event simulation, and the node-aware day was worked by hand.
  DCI-104, the engine's checkpoint writes are free and intervals fixed;
  Young's table computed with a short script from PhysicsAIFactory's
  50,000 h default. DCI-105, no shell material anywhere in PhysicsClient;
  contact temperatures computed from textbook properties, with the
  standards' limit tables left to be read rather than assumed.

- **2026-12-07 00:00 ET slot, twentieth batch (DCI-096 to DCI-100).**
  This slot's scheduled run could not start, so this run was started
  separately. Carry-over check first: neither branch has moved since the
  nineteenth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. The channel's
  last 30 messages contain none from John, so nothing was approved,
  suspended, declined or reprioritised. DCI-056 stays first. DCI-096 goes
  in at P1 after DCI-091: two engine fields that exist as locals, one
  layout helper and a drawing inside eight existing regions. New items
  checked against the code: DCI-096, `SystemView.tsx` paints by
  temperature only, and running `positional` showed the two throttled
  seats painting cooler than GPU 6; reading `anatomy.py` against
  `engine.py` found GPU 5 described as an early, coolest seat while the
  engine preheats it 4.4 °C. DCI-097, "R760xd2" appears on neither branch;
  confirmed on dell.com (US product page, stored copy with metadata
  2026-12-03, Contact Sales only) and the technical guide Rev. A07 of June
  2026 (first 100,000 of 102,835 characters) for the fans, PSUs, 185 W
  ceiling and the A2 to A4 rules; Table 41 extracted garbled and is marked
  to re-read; drive power and limits are left to a cited drive datasheet.
  DCI-098, the same `rpm + fan_kp · err` update is in five engines; the
  baseline and PI tables come from running R760Thermal's seven guided
  scenarios on the engine and on a patched copy, and the poles and margins
  from short scripts using the engine's own steady-state formula.
  DCI-099, PhysicsData books false alarms every `48 · k` hours; the twin's
  table comes from running `tune-the-detector` at five values of k, and the
  detector tables from seeded simulations. DCI-100, ordering words found in
  13 backends' text; nothing checks them against a trace.

- **2026-12-06 20:00 ET slot, nineteenth batch (DCI-091 to DCI-095).**
  This slot's scheduled run could not start, so this run was started
  separately. Carry-over check first: neither branch has moved since the
  eighteenth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. The channel's
  last 30 messages contain none from John, so nothing was approved,
  suspended, declined or reprioritised. DCI-056 stays first. DCI-091 goes
  in at P1 after DCI-086: one frontend helper and a drawing inside an
  existing region. New items checked against the code: DCI-091,
  `LifecycleView.tsx` paints the ledger region with `min(100, kg per
  useful-year)` as a load percent (55 % for serviceable, clamped to a
  "SATURATED" 100 % for sealed's 231 kg); the event table comes from
  running the engine on both laptop presets for 2,920 days. DCI-092,
  "WB726", "Pro 7 Webcam" and "shot noise" appear on neither branch;
  confirmed on dell.com (US product page read live, metadata last modified
  2026-12-06, $199.99 with Add to Cart) and Dell's blog of 2026-06-10; the
  page gives no sensor size, pixel pitch, USB version or binning, so the
  spec labels those illustrative and forbids inventing them; the SNR table
  was computed with a short script. Kept clear of `DellProP27Conferencing`,
  whose camera lesson is USB host switching. DCI-093, PhysicsRackPower's
  runtime is linear in 1/load and its README lists internal resistance and
  generator interaction as not modelled; the KiBaM fit, both tables, the
  power limits and the recovery runs were computed with short scripts and
  every battery constant is illustrative until cited. DCI-094, PhysicsME5
  lists the SSD read cache as not modelled; Dell's ME5 Administrator's
  Guide pages on read cache were read the same day (one live, one stored
  copy of 2026-09-22); page size and promotion rule are not on them and
  stay illustrative; both tables were computed with a short script.
  DCI-095, `UpsPanel.tsx` shows the truth gap as text only; the table
  comes from running `old-batteries`, `self-test-truth` and
  `chemistry-choice`.

- **2026-12-06 16:00 ET slot, eighteenth batch (DCI-086 to DCI-090).**
  This slot's scheduled run could not start, so this run was started
  separately. Carry-over check first: neither branch has moved since the
  seventeenth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. The channel's
  last 30 messages contain none from John, so nothing was approved,
  suspended, declined or reprioritised. DCI-056 stays first. DCI-086 goes
  in at P1 after DCI-081: five engine fields that already exist as locals,
  one layout helper and one band on the map. New items checked against the
  code: DCI-086, `ProductView.tsx` paints load only and nothing draws the
  knee; the failover and find-the-knee figures come from running both
  scenarios. DCI-087, "QLC" and "3200Q" appear on neither branch;
  confirmed on dell.com (US product page, stored copy of 2026-11-25) and
  Dell's blog of 2026-01-13; the spec lists the figures Dell does not
  publish (endurance, IOPS, rebuild rates) and two that do not reconcile
  (93 drives against 97 slots, and the 5.90 PBe basis), and forbids
  inventing them. DCI-088, the twin's README names harmonics as unmodelled;
  the Class D table was read from the Wikipedia article on IEC 61000-3-2
  (old-edition caveat recorded), both tables were computed with a short
  script and the √3 bound was checked with rectangular pulses. DCI-089,
  ADAPT is listed as not modelled in the ME5 README and `MODEL.md`; the
  rules come from Dell's H19551 paper and support article 000426601.
  DCI-090, the restore table was computed with a short script and brute
  force over every order confirmed the w/p order.

- **2026-12-06 12:00 ET slot, seventeenth batch (DCI-081 to DCI-085).**
  This slot's scheduled run could not start, so this run was started
  separately. Carry-over check first: neither branch has moved since the
  sixteenth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. The channel's
  last 30 messages contain none from John, so nothing was approved,
  suspended, declined or reprioritised. DCI-056 stays first. DCI-081 goes in
  at P1 after DCI-076: no engine change, one layout helper and one map. New
  items checked against the code: DCI-081, `DataView.tsx` paints the
  pipeline by load colour with one flow line while the engine already emits
  rates, backlogs, bottleneck and limiter; the six-frame table comes from
  running `find-the-bottleneck`. DCI-082, "R470" appears on neither branch
  except as a server some PERC 13 controllers do not support; confirmed on
  dell.com (US product page, stored copy of 2026-12-04, $8,229.01 with Add
  to Cart), with the spec sheet and the technical guide Rev. A07 (first
  100,000 of 119,050 characters) for the heatsink, fan and drive-cage rules;
  the spec lists what was not read and forbids inventing it, and keeps clear
  of the R570 twin's memory-per-core lesson. DCI-083, PhysicsFleet has no
  rollout order, soak or stop rule; the closed form was checked against
  numerical integration and both tables computed with a short script.
  DCI-084, PhysicsAIFactory caps by utilization while PhysicsCompute
  already models the clock (`dvfs_exponent` 2.5); the `warm-day` figures
  come from running that scenario. DCI-085, running `days-to-full` showed
  the 168-hour forecast reading 999 days for the week after
  `expand-capacity` (error 975 to 982 days); the 24-hour column was fitted
  from the same trace.

- **2026-12-06 08:00 ET slot, sixteenth batch (DCI-076 to DCI-080).**
  This slot's scheduled run could not start, so this run was started
  separately. Carry-over check first: neither branch has moved since the
  fifteenth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. The channel's
  last 30 messages contain none from John, so nothing was approved,
  suspended, declined or reprioritised. DCI-056 stays first. DCI-076 goes in
  at P1 after DCI-071: no engine change, one layout helper and one map. New
  items checked against the code: DCI-076, `ChassisView.tsx` colours by
  temperature only while the bill and PSU load are text in `Instruments`;
  the figures (two sleds at 156.65 W each by need, 70.14 W by power; six
  PSUs at 18.1 % load and 0.8962 efficiency) come from running the engine
  on the `fan-bill` scenario. DCI-077, "FCM2250" and "Pro Max Micro" appear
  on neither branch; confirmed on dell.com (US product page, stored copy of
  2026-12-04, $1,417.00 shown for the default configuration); the spec
  lists what the page does not state (cooling, power sharing, which GPUs
  ship with the 180 W adapter) and forbids inventing it, and keeps clear of
  `DellPro5Micro`'s single-source ledger story by making the lesson the
  sharing between two chips. DCI-078, the only recirculation model on
  either branch is R760Thermal's `recirculation_pct` dial; the table was
  computed with a short script from illustrative constants and the closed
  form checked by hand on one row. DCI-079, PhysicsCDU's README lists
  economizer dynamics as not modelled and no weather data exists; the
  worked table uses a labelled synthetic climate, and real cities must come
  from a cited dataset. DCI-080, the Physics apps' hashes carry only
  `#scenario=` and `#lab=`; the static build already runs unbaked bodies
  in Pyodide, so a shared link needs no server.

- **2026-12-06 04:00 ET slot, fifteenth batch (DCI-071 to DCI-075).**
  This slot's scheduled run could not start, so this run was started
  separately. Carry-over check first: neither branch has moved since the
  fourteenth batch (`main` head 651374e, `add-ai-factory-twins` head
  `8a5be8a`, already reviewed), so no item was started, finished or
  suspended; DCI-008, DCI-033 and DCI-035 stay In progress. John's recent
  messages in the channel ask whether the specs live only on this branch;
  they approve, suspend, decline or reprioritise none, so nothing else
  moved. DCI-056 stays first. DCI-071 goes in at P1 after DCI-066: one
  derived engine field and a drawing on one map. New items checked against
  the code: DCI-071, PhysicsXR's `ThermalChassisView` shows fouling only as
  a darker fill and a rotated percent, while the engine's fan watts go with
  rpm cubed; the worked check (10.4 W of 15.6 W is dust at 12 months of
  moderate dust) was computed from the twin's constants. DCI-072, RA02260
  and "Rugged 12" appear on neither branch; confirmed on dell.com (UK
  product page, stored copy of 2026-12-04, £3,451.20 with Buy Now and Add
  to Basket shown beside a technical-issue notice); the US and Canada URLs
  redirected to the store home page on 2026-12-06, so the spec lists what
  was not read and forbids inventing it. Kept clear of `DellProRugged14`'s
  hot-swap story. DCI-073, no soft-error, cosmic-ray or silent-corruption
  code exists on either branch; the flux reference and the Los Alamos and
  Guangzhou figures were read in arXiv:2212.07770; the JESD89A altitude
  constant is recalled and marked to re-read; every table was computed with
  a short script while writing the spec, using illustrative per-structure
  rates. DCI-074, PhysicsXR has no failure rates, spares or visit interval;
  the stock-out table was computed exactly from Poisson tails. DCI-075, the
  only CSV export in the repo is the GPU twin's live-session events; the
  units come from `twinkit/units.py`'s `OUTPUT_SUFFIXES`.

- **2026-12-06 00:00 ET slot, fourteenth batch (DCI-066 to DCI-070).**
  This slot's scheduled run could not start, so this run was started
  separately. Carry-over check first: `main` has not moved (head 651374e).
  `add-ai-factory-twins` moved to `8a5be8a` (John, Dec 5 22:56 ET,
  "Implement the DCI catalog (DCI-001 to DCI-055)", 1,461 files), which
  carries its own record, `duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`.
  Every file that record names was checked to exist on the branch, and the
  named functions of the frontend items were found in code (`useLaneHeat`,
  `roofline_points`, `node_used_tb`, `link_states`, `neutral_amps`,
  `hxStreams`, the Kyber cross-section, `rebuild_reads`,
  `todays_unique_logical_tb`, `dd6410`, FactoryView's couplings, the
  PowerMax fan glyphs). **52 items are newly Implemented**: DCI-001 to
  DCI-007, DCI-009 to DCI-032, DCI-034 and DCI-036 to DCI-055, including
  DCI-025, which was In progress. Each spec's status history copies what
  the record says differs from the spec. DCI-020's eight verdicts are the
  spec's suggestions, carried out, and still await John. **Three are In
  progress**: DCI-008 (ME5 only, no shared module or PowerScale explorer),
  DCI-033 (PhysicsFabric only; the SN6000 criterion is unmet) and DCI-035
  (enforced for listed components; GPU still fails). DCI-056 to DCI-065
  were searched for by their named functions and model numbers and are not
  built (`psu_mode` exists only in the R6725 twin's thermal verdict, not the
  R760 hot spare). Nothing is Suspended or Declined. John's recent messages
  in the channel ask whether the items are built and where to build them;
  they approve, suspend, decline or reprioritise none, so nothing else
  moved. DCI-056 is now first. New items checked against the code: DCI-066,
  `FleetView.tsx` paints all nodes as one health block while `SimState`
  carries version currency, drift and exposure every tick. DCI-067, the
  R670 is named only in `DellPERC13`'s support matrix; confirmed on dell.com
  (US product page, $25,798.99 with Add to Cart, metadata last modified
  10/26/26, read from a stored copy as a summary) and Intel's 6787P page
  (88 PCIe 5.0 lanes); bay-to-socket wiring is unpublished on the page and
  the spec forbids inventing it. DCI-068, PhysicsCDU gives every bank the
  loop's flow and fits parallel pumps with `k^0.65`; both worked tables, the
  U and Z coefficients and the pump-curve ratios were computed with an
  independent Newton solver while writing the spec. DCI-069,
  PhysicsRackPower has no assignment search; both frontiers were computed
  exhaustively from the twin's constants. DCI-070, PhysicsStorage's p99 is a
  flat 3 × the mean; the M/D/1 and M/M/1 rows were simulated with a seeded
  Lindley recursion.

- **2026-12-05 20:00 ET slot, thirteenth batch (DCI-061 to DCI-065).**
  This slot's scheduled run could not start, so this run was started
  separately. Carry-over check first: neither branch has moved since the
  twelfth batch (`main` head 651374e, `add-ai-factory-twins` head
  `dd881af`, already reviewed), so no item was started, finished or
  suspended; DCI-025 stays In progress. John's recent messages in the
  channel ask whether the items are built and where to build them; they
  approve, suspend, decline or reprioritise none, so nothing else moved.
  DCI-003 stays first. DCI-061 goes in at P1 after DCI-056: a pure frontend
  change to one map. New items checked against the code: DCI-061,
  `MonitorView.tsx` picks lit zones with a sine hash, so which zones light
  carries no meaning; the README lists halo as not modelled, so the spec
  draws it as a labelled illustration only. DCI-062, the U4025QW is named
  nowhere on either branch; confirmed on dell.com the same day (US product
  page, $1,749.99 with Add to Cart, metadata last modified 12/05/2026, read
  half verbatim and half as a summary, with the summarised figures marked
  to re-read); `PhysicsDisplay` caps the hub at 90 W, and the link budget
  arithmetic is computed, not taken from Dell. Kept clear of
  `DellUltraSharp52`'s KVM story. DCI-063, no battery-aging code exists on
  either branch and PhysicsClient's battery health is a bare slider; the
  worked table and the closed-form check were computed while writing the
  spec with constants recalled from Schmalstieg 2014 and marked
  illustrative until re-read. DCI-064, PhysicsClient's noise is a quadratic
  in decibels; the fan-law table was computed from its own constants.
  DCI-065, the R760 thermal twin always shares load across its 1+1 PSUs and
  its anatomy text says sharing is "often more efficient"; Dell's R7525
  hot-spare manual page (50 % wake, 20 % sleep) and KB 000202926 were read
  the same day; the table was computed from the twin's own efficiency
  curve.

- **2026-12-05 16:00 ET slot, twelfth batch (DCI-056 to DCI-060).** This
  slot's scheduled run could not start, so this run was started separately.
  Carry-over check first: `main` has not moved (head 651374e).
  `add-ai-factory-twins` moved to `dd881af` (John, "The last ten specs:
  labs, glossary, tour questions, progress, ask, levels, tests": future
  enhancements 27 to 32, 38 to 40 and 50, 667 files). Searched it for every
  open item's named functions and files and read the parts nearest the
  open items: the Triton lab "spare-the-lone-request" lets the reader set
  the batch delay on one fixed arrival script, with no sweep or
  recommendation, so DCI-034 stays Proposed; the MIG lab
  "stranded-by-memory" is about one memory-heavy tenant, not request order
  or NVIDIA's supported layouts, so DCI-049 stays Proposed; the Kyber labs
  leave `PathView` untouched (DCI-041); spec 38's Hypothesis property tests
  check engine identities, not which lessons hinge on estimated constants
  (DCI-050); the glossary checks that no term is defined two ways, not
  that product figures agree across twins (DCI-015); `check_budgets.py`
  limits bundle and trace sizes and is not a trace digest (DCI-025 stays In
  progress at `bf67a14`'s scope). Nothing is newly Implemented, In progress
  or Suspended. John's recent messages in the channel ask whether the items
  are built and where to build them; they approve, suspend, decline or
  reprioritise none, so nothing else moved. DCI-003 stays first. DCI-056
  goes in at P1 after DCI-051: three fields projected from lists the engine
  already keeps, plus a drawing on one map. New items checked against the
  code: DCI-056, `ResilienceView.tsx` paints copy blocks with the load
  colour and a count while the engine holds per-copy `(timestamp, clean)`
  lists it never emits. DCI-057, the HS5610 is named nowhere on either
  branch; confirmed on dell.com the same day (product page "PowerEdge
  HS5610 cloud scale server" with Contact Sales, refreshed 10/02/2026, read
  from a stored copy; the InfoHub cold-aisle blind-mate rail article, read
  verbatim, whose install step 3 still sends the technician to the hot
  aisle; the manual's thermal restrictions page, read only as a summary and
  marked to re-read). The spec forbids inventing the cold-aisle build's
  network cabling or any iDRAC9 versus OpenBMC difference. The MX7000's
  Dynamic Power Supply Engagement was considered for an item and dropped:
  Dell documents it for the M1000e and VRTX, and no MX7000 page confirming
  it was found. DCI-058, no CE, fault-mode, post-package-repair or CE-to-UE
  model exists on either branch; the overlap probabilities were checked
  against a seeded Monte Carlo, and both risk tables and the posterior table
  were computed while writing the spec, with illustrative rates the spec
  requires replacing with field-study figures. DCI-059, `TourPlayer` keeps
  tour answers in component state only and the progress file carries none.
  DCI-060, `check_answer` checks citation ids and the word "illustrative"
  but never the quoted number; the worked example uses `DellIR7000`'s
  default trace, run while writing the spec.

- **2026-12-05 12:00 ET slot, eleventh batch (DCI-051 to DCI-055).** This
  slot's scheduled run could not start, so this run was started separately.
  Carry-over check first: `main` (head 651374e) and `add-ai-factory-twins`
  (head bf67a14) have not moved since the tenth batch, so no item was
  started, finished or suspended; DCI-025 stays In progress. John's recent
  messages in the channel ask whether the items are built and where to
  build them; they approve, suspend, decline or reprioritise none, so
  nothing else moved. DCI-003 stays first. DCI-051 goes in at P1 after
  DCI-046: two fields the engine already computes, plus a drawing on one
  map. New items checked against the code: DCI-051, `PipelineView.tsx`
  computes an arrow width `w` it never uses and draws every stage arrow at
  0.5, and the engine discards the after-dedupe and stranded bytes.
  DCI-052, the DD6410 is named on neither branch outside two image captions
  in `RESEARCH_ASSETS.md`; confirmed on dell.com the same day (product page
  last refreshed 2026-11-26, Contact Sales; InfoHub article; white paper
  H04492.1, March 2026; family datasheet), whose logical capacity, cloud
  tier and reduction figures disagree, and the spec says how. DCI-053, the
  ingest knee rests on three estimated constants; the miss-rate closed form
  was checked against a seeded discrete simulation while writing the spec
  (within 4 % for the large-cache form). DCI-054, PhysicsMX7000 books fan
  watts to the chassis only; the table was computed from its own constants.
  DCI-055, PhysicsLifecycle has no break-even or refresh calculation; the
  table was computed from its own constants.

- **2026-12-05 08:00 ET slot, tenth batch (DCI-046 to DCI-050).** This
  slot's scheduled run could not start, so this run was started separately.
  Carry-over check first: `main` (head 651374e) and `add-ai-factory-twins`
  (head bf67a14, already reviewed in the ninth batch) have not moved, so no
  item was started, finished or suspended; DCI-025 stays In progress. John's
  recent messages in the channel ask whether the items are built and where
  to build them; they approve, suspend, decline or reprioritise none, so
  nothing else moved. DCI-003 stays first. DCI-046 goes in at P1 after
  DCI-041: a drawing on one twin's map plus three bookkeeping fields. New
  items checked against the code: DCI-046, `ArrayView.tsx` paints each drive
  by state with a progress strip and no link between drives, and the engine
  never records which failed slot a spare replaces. DCI-047, the H710 and
  A310 are named nowhere on either branch; `DellPowerScale` mentions hybrid
  and archive tiers only in catalog prose; confirmed on dell.com the same
  day (US product pages refreshed 2026-11-19 and 2026-12-03, Contact Sales);
  the pages do not say what the cache SSDs do, disagree on form factor
  wording and carry a template line ("All-flash, all-NVMe NAS") that
  contradicts the H710's drive table, so the spec forbids inventing those.
  DCI-048, PhysicsFabric's three hash-imbalance constants and
  `adaptive_residual` are flagged estimates that ignore the spine count; the
  exact evaluator, its Monte Carlo check and the table were computed while
  writing the spec, and they show the all-to-all guess about eight times too
  high at two spines and the elephant guess about half the computed value at
  eight. DCI-049, NvidiaMIG holds `PROFILES` and `PLACEMENTS` but decides
  nothing with them; 78 maximal layouts were enumerated under the twin's own
  rules, and the spec requires NVIDIA's supported list before any is shown
  as valid. DCI-050, about 377 constants are `estimated=True` across the
  physics twins and eighteen components have graded labs; nothing measures
  which outcomes depend on a guess.

- **2026-12-05 04:00 ET slot, ninth batch (DCI-041 to DCI-045).** This
  slot's scheduled run could not start, so this run was started separately.
  Carry-over check first: `main` has not moved (head 651374e).
  `add-ai-factory-twins` moved to `bf67a14` (John, "Failure scenarios for the
  NVIDIA twins; pilot visuals on every twin they fit": spec 51 scenarios on
  twenty NVIDIA twins, spec 52 charts and ledgers on 91 components). Searched
  it for every open item's named functions, files and model names
  (`useLaneHeat`, `roofline_points`, `node_used_tb`, `link_states`,
  `neutral_amps`, `hxStreams`, `couplings(`, `max_context_tokens`,
  `fetchCounts`, `scan_facts`, `units.py`, `golden.py`, `tune.py`,
  `balance.py`, `smem.py`, `waves.py`, `l2.py`, `frontier.py`,
  `pipeline.py`, rainflow, write amplification, MTTDL, and the new products'
  model numbers) and read its diffs for the Quantum-X800, PowerScale,
  PowerMax, iDRAC, Triton and NIM twins. **DCI-025 is now In progress**: the
  NVIDIA twins' happy paths are pinned by sha256 in their
  `test_scenarios.py` (28 files), which is the item's mechanism on part of
  the repo, without the shared tool, store, diff or full coverage. No other
  item is built: the new `viz.py` charts are whole-trace series
  (`packetsSentWithoutCredit`, `usedPercent`, `fanPercent`), not the
  per-link ledger, per-node gauges or fan drawing that DCI-021, DCI-007 and
  DCI-013 propose; Triton's counterfactual is batching on or off, not
  DCI-034's delay sweep; NIM's `no-profile-fits` scenario keeps the flat
  KV cache DCI-039 replaces. Those four specs have a status line saying so.
  John's recent messages in the channel ask whether the items are built and
  where to build them; they approve, suspend, decline or reprioritise none,
  so nothing else moved. DCI-003 stays first. DCI-041 goes in at P1 after
  DCI-036: a drawing on one twin's map from fields already in its trace.
  New items checked against the code: DCI-041, `PathView.tsx` draws the two
  busbars as strips 0.6 and 8.9 units wide and `PathCounters.tsx` prints the
  cross-sections; the loss figures come from the engine's own
  `busbar_loss_watts` formula, computed while writing the spec. DCI-042,
  the R6725 is named only in `DellPERC13`'s host lists; confirmed on dell.com
  the same day (UK store "Starting at £26,926.21" with Add to Basket, the
  installation manual's configuration, memory and GPU pages, the 17G
  portfolio article); the manual's thermal restriction matrix was not read
  and its memory table has a "6.14 GB" typo, so the spec forbids inventing
  the DLC cut-off or the maximum. The PowerEdge XE8712 was considered first
  and dropped: `DellPowerEdgeXE8812` already teaches the four-GPU NVLink
  island at 144 GPUs per rack. The Dell Pro Max 16 Premium was also
  considered and dropped, because the Alienware, Thunderbolt dock and
  PhysicsClient twins already cover its adapter, Thunderbolt 5 and shared
  thermal budget lessons. DCI-043, the Kyber twin's energy-storage catalog
  is prose only; the τ identity, the closed forms and both tables were
  derived and checked against an Euler simulation while writing the spec.
  DCI-044, `llm.py` runs S, softmax and P·V as separate ops and `GpuProfile`
  has no shared-memory size; the traffic table was computed while writing
  the spec. DCI-045, no draft model or acceptance logic exists; the speedup
  table was computed while writing the spec. DCI-044 and DCI-045 both extend
  `llm.py` but behind separate default-off knobs.

- **2026-12-05 00:00 ET slot, eighth batch (DCI-036 to DCI-040).** Carry-over
  check first: `main` (head 651374e) and `add-ai-factory-twins` (head 41255e5)
  have not moved since the last batch, so no item was started, finished or
  suspended. John's recent messages in the channel (latest: he merged the
  catalog into `add-ai-factory-twins`) give no instruction on any item.
  DCI-003 stays first. DCI-036 goes in at P1 after DCI-031: a self-contained
  drawing in one component that needs no backend change. New items checked
  against the code: DCI-036, `LoopView.tsx` fills the `hx` region with the
  mean of both sides; the four terminal temperatures are already in
  `SimState`; checked against `future_enhancements/10` and `11` and DCI-018.
  DCI-037, the XE7740 is named only as a source link in
  `DellPowerEdgeXE9685L`; confirmed on dell.com the same day (US product page
  refreshed 2026-12-02 with Contact Sales, the May 2025 spec sheet, the
  installation manual); the pages disagree on maximum memory and state no PSU
  redundancy scheme, CPU TDP or NVLink bridging, so the spec forbids
  inventing them. DCI-038, PhysicsFabric's lossless branch pauses on any
  overload through `pause_spread_factor`; no DCQCN, ECN profile, XOFF or
  headroom exists; the peak-queue table was computed with a discrete per-CNP
  simulation and an Euler integration of the fluid model; it supplies the
  fields `TWIN_IMPROVEMENTS.md`'s SN6000 congestion micro-view asks for
  without building that panel. DCI-039, NvidiaNIM's `KV_CACHE_GB = 20` is
  flat and its docstring says weights fitting stands in for "a shorter
  context"; the fit table was computed with an illustrative 30B GQA shape and
  keeps every existing pin. DCI-040, spec_27 refuses `mlp_step` on two dies
  and defers pipeline parallelism; no bubble or microbatch model exists.
  A lockfile item was considered and dropped because
  `docs/IMPROVEMENT_SPEC_2026-09-22.md` item 9 already proposes it.

- **2026-12-04 20:00 ET slot, seventh batch (DCI-031 to DCI-035).** Carry-over
  check first. `main` has not moved (head 651374e). `add-ai-factory-twins`
  moved to 41255e5: John merged this catalog in and added the Visual set
  commit aef1dbd ("Implements future_enhancements 09-24": dark mode, accessible
  maps, shared palette, pan and zoom, posters, thumbnails, TraceCharts, flow
  particles and Sankeys on pilot twins). Searched it for every open item's
  named functions, files and terms (`useLaneHeat`, `roofline_points`,
  `node_used_tb`, `link_states`, `neutral_amps`, `tune.py`, `balance.py`,
  `smem.py`, `waves.py`, `l2.py`, `fetchCounts`, `scan_facts`, `golden.py`,
  `units.py`, rainflow, write amplification, MTTDL, the new products' model
  names) and read its diffs of `DieView`, `FabricView`, `PhaseMeters`,
  `ClusterView`, `ChassisView` and `ThermalChassisView`: it builds none of the
  30 items, so none is marked Implemented or In progress. It does lift every
  "wait for the in-flight Visual set" note, and changes the components that
  DCI-003, 007, 010, 013, 016, 021 and 026 will build on; each of those specs
  has a status line saying how. John's recent messages in the channel give no
  instruction on any item. DCI-003 stays first. New items checked against the
  code: DCI-031, `FactoryView.tsx` draws its couplings as fixed grey lines and
  tints every installed rack alike; its labels fall to 2.18:1 contrast on the
  busy green (computed). DCI-032, the R960 is named nowhere on either branch;
  confirmed on Dell Canada's product page the same day (listed with Contact
  Sales, no online price); the manual's processor page was read through a
  summary and is marked to re-read. DCI-033, no FEC, BER or link-margin model
  exists; the SN6000 gray link's hand-set 40 and 9,000 symbol errors per second
  work out to pre-FEC BERs of about 2e-11 and 5e-9, far from where RS(544,514)
  fails; the chain and table were computed while writing the spec. DCI-034,
  ran the Triton twin's own `run_schedule` over seeded Poisson arrivals while
  writing the spec; complements `future_enhancements/27`'s Triton lab, does not
  build it. DCI-035, `e2e/smoke.spec.ts` fails on axe violations only and
  ignores incomplete results; no check measures SVG text against SVG fills.

- **2026-12-04 16:00 ET slot, sixth batch (DCI-026 to DCI-030).** Carry-over
  check first: `main` (head 651374e) and `add-ai-factory-twins` (head 9c607f4)
  have not moved since the last batch, so no item was started, finished or
  suspended, and John's recent messages in the channel give no instruction on
  any item. DCI-003 stays first. DCI-026 goes in at P1 after DCI-021: its
  backend field and tests can be built now, its drawing waits for the
  in-flight Visual set. New items checked against the code: DCI-026,
  `PhysicsRackPower/frontend/src/components/PhaseMeters.tsx` shows bars and an
  imbalance percentage only, and no neutral current exists on either branch;
  the constants state a 230 V L-N wye feed, so the closed form is exact for
  the twin's single power factor. DCI-027, the R570 appears only in
  `DellPERC13`'s support text; confirmed on dell.com the same day (US store
  page "Starting at $8,599.01" with Add to Cart, the Malaysia overview's spec
  table, the support overview); part of the US page was read through a
  summary and those rows are marked to re-read. DCI-028, no rainflow,
  Coffin–Manson, Norris–Landzberg or thermal-cycling model anywhere; the
  closed-form swing, a rainflow check and the worked-number table were
  computed while writing the spec. DCI-029, the GPU engine charges every
  operand load at memory bandwidth and visits tiles row-major only; no L2
  behaviour, swizzle or tile order exists in specs 02 to 31 or
  `future_enhancements/`; the LRU table was simulated while writing the
  spec. DCI-030, every physics constant has a free-text unit that nothing
  reads, and PhysicsCDU and PhysicsCompute hold water's specific heat in
  different prefixes; no units library or dimension check exists.

- **2026-12-04 12:00 ET slot, fifth batch (DCI-021 to DCI-025).** Carry-over
  check first: `main` (head 651374e) and `add-ai-factory-twins` (head 9c607f4)
  have not moved since the last batch, so no item was started, finished or
  suspended, and John's recent messages in the channel give no instruction on
  any item. DCI-003 stays first. DCI-021 goes in at P1 after DCI-007: a
  self-contained visual change to one twin's own component. New items checked
  against the code: DCI-021, `DellQuantumX800/frontend/src/components/FabricView.tsx`
  draws every link alike and `FabricState` has no per-link data; no
  improvement list names the twin. DCI-022, no conferencing monitor on either
  branch; confirmed on dell.com the same day (US$599.99 on Dell's store page);
  part of the page was read through a summary, and the page itself disagrees on
  the camera (5 MP in its description, 4 MP reported in its table), so the
  spec marks every such row to re-check. DCI-023, no flash wear or write
  amplification anywhere (the only garbage collection modelled is Data
  Domain's cleaning); the closed form and a greedy-cleaning simulation were
  computed while writing the spec. DCI-024, `analyze()` divides total MACs by
  the whole die's rate although `mapping.py` keeps each tile on one SM; no
  wave or stream-K model exists, and spec_10's Gantt covers live CUDA runs
  only. DCI-025, `assert_deterministic` compares two runs in one process and
  `build_static.py`'s snapshots are never committed, so nothing compares
  outputs across commits; checked against `future_enhancements/33`, `34`,
  `36`, `38` and `40`.

- **2026-12-04 08:00 ET slot, fourth batch (DCI-016 to DCI-020).** Carry-over
  check first: `main` (head 651374e) and `add-ai-factory-twins` (head 9c607f4)
  have not moved since the last batch, so no item was started, finished or
  suspended, and John's recent messages in the channel give no instruction on
  any item. DCI-016 goes in at P1 second, because it is small and its own card
  says the chart is missing; the rest go in at P2. DCI-018 sits at the top of
  the P2s because it fixes a defect CLAUDE.md and `future_enhancements/35`
  already record as open. New items checked against the code: DCI-016, the
  Roofline card in `GPU/frontend/src/components/Counters.tsx` says in its
  help text that it does not draw the graph, and spec_15 anticipated a chart.
  DCI-017, no earbuds or EB525 on either branch; confirmed on dell.com the same
  day (Dell's blog, and a store listing at US$168.99 under the name "Dell Pro 5
  Earbuds - EB525", which differs from the blog's "Pro Plus"); Dell's pages
  give no battery or codec figures, so the spec forbids inventing them. The
  PowerCool eRDHx was considered first and dropped, because `DellIR7000/`
  already models it. DCI-018 replaces PhysicsCDU's `UA = 7 kW/K` lump (31 K
  approach) with ε-NTU, calibrated to 3 K (UA_0 about 47 kW/K), and shows that
  the flagship lesson's 30 °C threshold moves to about 59 °C, so the lesson
  needs a new home; `compose/` couples PhysicsCDU and must be re-pinned.
  DCI-019, no shared-memory bank model in the GPU twin (searched specs 02 to
  31 and `future_enhancements/`). DCI-020 turns CLAUDE.md's "open decision" on
  eight NVIDIA traces into verdicts; distinct from DCI-015 and
  `future_enhancements/42`.

- **2026-12-04 04:00 ET slot, third batch (DCI-011 to DCI-015).** Carry-over
  check first: `main` (head 651374e) and `add-ai-factory-twins` (head 9c607f4)
  have not moved since the last batch, so no item was started, finished or
  suspended, and John's recent messages in the channel give no instruction on
  any item. The table is now in build order with a next step for each P1.
  This slot's scheduled run could not start its working session, so this run
  was started separately. New items checked against the code: DCI-011, the T160
  is named nowhere on either branch and was confirmed on dell.com the same
  day (the manual and the configurator disagree on its memory speed); it is
  framed against the T560 twin's redundant PSUs. DCI-012 targets
  `mean_clamp` in `PhysicsCompute/backend/app/engine.py`, which averages
  clamps for what `constants.py` calls a training-throughput proxy; checkpoint
  intervals (PhysicsAIFactory) and the Exascale storage straggler in
  `TWIN_IMPROVEMENTS.md` were checked and do not overlap. DCI-013 and DCI-014
  were checked against `future_enhancements/11` and `24` and the
  `TWIN_IMPROVEMENTS.md` PowerMax list. DCI-015 was checked against
  `tools/check_twins.py`, `scripts/gen_sources.py` and `compose/`. DCI-012,
  DCI-013 and DCI-014 touch frontends in the in-flight Visual set's no-touch
  zone and say to wait for it.

- **2026-12-04, second batch (DCI-006 to DCI-010).** Carry-over check first:
  DCI-001 to DCI-005 are all still Proposed. `add-ai-factory-twins` has not
  moved since the first batch (head 9c607f4), so nothing was started,
  finished or suspended. These five rebuild a scheduled run at 05:45 UTC that
  could not save its files. Code check adjustments: DCI-010 was narrowed,
  because the R760 thermal map already colours each part by temperature and
  already shows throttle-margin bars; it now covers the air between parts,
  margins drawn on the map, and moving two hard-coded limits into the backend.
  DCI-008 replaces PhysicsME5's index, which its own preset calls "not P(loss),
  not AFR-derived". DCI-009 was checked against NvidiaRunAI (job scheduling,
  not factory sizing) and does not overlap. The F910 facts in DCI-006 come
  mostly from a summary of Dell's InfoHub article and are flagged for
  re-reading.
- **2026-12-04, first run.** No earlier items existed, so nothing was carried
  over. An earlier run at 01:45 UTC proposed these same five items but could not
  push them; this run rebuilt them against the code.
- **Where the code is.** Active work lives on the `add-ai-factory-twins` branch
  (115 components, the GPU twin under `GPU/`). `main` holds the older
  single-twin layout (`backend/`, `frontend/` at the root). Specs cite the
  `add-ai-factory-twins` paths and note the `main` equivalent where it exists.
- **Relation to `future_enhancements/`.** That branch already carries fifty
  specs (`future_enhancements/01`–`50`). Each item here was checked against
  them and does not duplicate one. Where an item touches a file that the
  in-flight Visual set (specs 09–24) is editing, its spec says to wait for that
  work to land first.
- **What was checked against the code this run.** DCI-001: the GPU twin has a
  power model (`GPU/spec_25_power_model.md`, `state_power_watts` in
  `GPU/backend/app/models.py`) but no temperature. DCI-002: the R6715 appears
  only as a name in `DellPERC13`'s support list. DCI-003: `DieView.tsx` paints
  each lane from the current state only. DCI-004: `DellIDRAC` has bring-up and
  firmware-rollback scenarios; `DellPowerEdgeR760Thermal` kills fans and PSUs
  outright but never degrades them. DCI-005: no sweep or tuner exists; spec_11's
  diff mode compares two hand-picked configurations.
