# One new improvement for each twin (2026-12-12)

142 specs, one per runnable component, written as proposals and then built on the same day: see [`IMPLEMENTATION_2026-12-12.md`](IMPLEMENTATION_2026-12-12.md) for what each one got. TI-114 was not built and TI-033 only partly. They are kept apart from `duet_claw_improvements/`, whose catalog and numbering a scheduled run owns.

Priority: P1 38, P2 101, P3 3. Category: Intelligence 56, Scenario 53, Correctness 23, Visual 10. Effort: M 96, S 40, L 6.

Many rest on product behaviour that nobody has read in a vendor document yet. Each spec lists those under "Sources to confirm".

## P1

| ID | Component | The idea | Category | Effort |
|---|---|---|---|---|
| [TI-002](TI-002-nvidiadlss-multiplier-costs-input-rate.md) | NvidiaDLSS | turning frame generation on lowers how often the game reads your mouse, and a multiplier past what the panel needs lowers it for nothing | Intelligence | S |
| [TI-006](TI-006-dellalienware-hybrid-power-clock.md) | DellAlienware | hybrid power has a clock, and the twin's own watts empty the pack far faster than its "about 5% an hour" | Correctness | S |
| [TI-008](TI-008-dellalienwareoled39-compensation-never-runs.md) | DellAlienwareOLED39 | cut the monitor's power every night and compensation never runs, so a static HUD shows in months instead of years | Scenario | S |
| [TI-009](TI-009-dellpro14premium-bitlocker-recovery-key.md) | DellPro14Premium | reaching the laptop is half the repair, because removing an update from Windows Recovery asks for the BitLocker key | Scenario | M |
| [TI-011](TI-011-dellpro7webcam-mains-flicker.md) | DellPro7Webcam | under 50 Hz lighting the flicker-free exposure at 60 fps is 10 ms, not 16.7, and the camera loses 40% of its light | Intelligence | M |
| [TI-014](TI-014-dellpromaxmicro-what-280w-buys.md) | DellProMaxMicro | for rendering alone the 280 W adapter buys a few seconds in ten minutes; it earns its price when the ports are loaded | Intelligence | S |
| [TI-022](TI-022-dellprorugged12tablet-turn-it-out-of-the-sun.md) | DellProRugged12Tablet | tilting the screen about 32 degrees away from the sun gives back everything the skin limit took | Visual | M |
| [TI-024](TI-024-dellthinclient-a-video-call-brings-the-work-back.md) | DellThinClient | a video call is the one job that cannot live in the datacentre, so the endpoint has to encode and decode it itself | Scenario | L |
| [TI-029](TI-029-nvidiageforcertx5090-the-600-watt-limit-is-an-average.md) | NvidiaGeForceRTX5090 | the 600 W sense limit is a sustained figure, and a supply sized to the average can still shut the PC off on a sub-millisecond peak | Scenario | M |
| [TI-033](TI-033-compose-a-failed-storage-node-costs-no-tokens.md) | compose | the storage-to-GPU seam cannot show a failed storage node, because the Exascale engine's bandwidth ignores the failure | Correctness | M |
| [TI-035](TI-035-dellpoweredgexr5610-one-failed-supply-lowers-the-ceiling.md) | DellPowerEdgeXR5610 | losing one power supply leaves the server running but takes away its permission to run at 55 C | Scenario | S |
| [TI-038](TI-038-nvidiadrivehyperion-silent-wrong-fault.md) | NvidiaDRIVEHyperion | two computers can notice that they disagree, but two cannot vote on which one is wrong | Scenario | L |
| [TI-039](TI-039-nvidiaigx-torque-off-is-not-standstill.md) | NvidiaIGX | removing torque is not stopping, and the safety distance must count the coast | Correctness | M |
| [TI-041](TI-041-nvidiajetsonorinnanosuper-tokens-follow-memory.md) | NvidiaJetsonOrinNanoSuper | a small language model's token rate follows the memory clock, so the GPU clock is the wrong ruler | Intelligence | M |
| [TI-043](TI-043-dellir7000-leak-power-before-valve.md) | DellIR7000 | when a branch leaks, cut the bay's power before closing its valve | Scenario | M |
| [TI-046](TI-046-physicsrackpower-ab-feed-failover.md) | PhysicsRackPower | with two feeds, 62% on each looks healthy and is 125% the moment one dies | Intelligence | L |
| [TI-048](TI-048-physicslifecycle-second-life-threshold.md) | PhysicsLifecycle | a 50% chance of a second life is drawn as a certainty, which halves carbon per year with one checkbox | Correctness | M |
| [TI-055](TI-055-physicsdata-health-worst-and-mean.md) | PhysicsData | A health score must say whether it is the worst component or the average, and today the console's "worst" is a weighted average and its "mean" is made up | Correctness | S |
| [TI-059](TI-059-dellpowerswitchs5212f-one-to-one-still-drops.md) | DellPowerSwitchS5212F | Non-blocking is a statement about totals, and one 100 Gb/s sender into one 25 Gb/s port still fills the buffer | Intelligence | M |
| [TI-061](TI-061-dellpowerswitchsn6000-pause-storm-and-the-watchdog.md) | DellPowerSwitchSN6000 | A lossless fabric's worst failure is silence, where one stuck receiver pauses the whole fabric and the cure is to drop packets on purpose | Scenario | M |
| [TI-066](TI-066-nvidiaconnectx8-the-slot-sets-the-rate.md) | NvidiaConnectX8 | An 800 Gb/s port behind a Gen5 x16 link moves about 500, so both the adapter's slot and the GPU's own link have to be checked | Intelligence | M |
| [TI-070](TI-070-delldesksideagenticai-a-path-prefix-is-not-a-boundary.md) | DellDesksideAgenticAI | A policy that matches path text instead of the resolved path lets "../" walk out, and the audit reads zero | Correctness | S |
| [TI-076](TI-076-nvidiatriton-mixed-input-shapes-break-the-batch.md) | NvidiaTriton | the dynamic batcher only joins requests of the same shape, so two alternating input sizes leave no batch at all | Intelligence | M |
| [TI-077](TI-077-physicsfleet-per-site-availability.md) | PhysicsFleet | a failed node in one store cannot take another store's spare, and today the engine adds the two faults together | Correctness | M |
| [TI-084](TI-084-dellcyberdetect-snapshot-flooding.md) | DellCyberDetect | retention counted in copies can be spent by the attacker, who only has to take seven more snapshots | Scenario | M |
| [TI-092](TI-092-physicsresilience-the-vault-copies-what-it-is-given.md) | PhysicsResilience | an air gap isolates copies, it does not inspect them, so the vault can fill with bad ones | Correctness | M |
| [TI-097](TI-097-dellpoweredger470-warm-room-verdicts-ignore-their-own-conditions.md) | DellPowerEdgeR470 | an A3 "supported" is only true with small DIMMs, no GPU and two supplies, and the validator asks about none | Correctness | S |
| [TI-098](TI-098-dellpoweredger570-survive-one-server-before-counting-servers.md) | DellPowerEdgeR570 | the fleet that packs into four servers needs five to survive losing one | Intelligence | M |
| [TI-100](TI-100-dellpoweredger670-a-second-card-does-not-stop-the-crossing-placement-does.md) | DellPowerEdgeR670 | a second network card stops bytes crossing the processors only if each card serves its own socket's drives | Correctness | M |
| [TI-106](TI-106-dellpoweredger760xd2-the-rear-module-spends-the-fan-redundancy.md) | DellPowerEdgeR760xd2 | with rear disks fitted at 35 C, one dead fan leaves a disk over its limit even at full speed | Scenario | S |
| [TI-107](TI-107-dellpoweredger760xs-best-change-must-not-remove-the-drives.md) | DellPowerEdgeR760xs | the recommended fix for a storage server is often to remove all its storage, and it should not be | Correctness | S |
| [TI-112](TI-112-dellpoweredger7725-tiering-for-latency-strands-cxl-bandwidth.md) | DellPowerEdgeR7725 | the placement that gives the lowest latency is not the one that scans memory fastest | Intelligence | M |
| [TI-116](TI-116-dellpoweredger9825-one-board-stops-104-workloads.md) | DellPowerEdgeR9825 | after 13-to-1 a single fault stops all 104 workloads, and the second server that fixes it needs the memory as well as the cores | Scenario | M |
| [TI-122](TI-122-dellpoweredgexe9680-three-supplies-cannot-carry-eleven-kilowatts.md) | DellPowerEdgeXE9680 | six supplies are not N+N at this load, because three of 2,800 W give 8.4 kW against the twin's own 11 kW | Correctness | S |
| [TI-126](TI-126-nvidiagracecpu-above-four-gb-a-core-the-fleet-advantage-reverses.md) | NvidiaGraceCPU | Grace's extra nodes stop helping when a job needs more than about 4 GB a core | Intelligence | S |
| [TI-127](TI-127-physicscompute-rack-trays-are-fed-in-parallel.md) | PhysicsCompute | rack trays hang side by side between a supply and a return manifold, so tray 18 gets the same cold water as tray 1, not water warmed by the other seventeen | Correctness | M |
| [TI-131](TI-131-dellperc13-the-saved-writes-live-on-the-card.md) | DellPERC13 | the saved writes are on the controller, not on the drives, so swapping a dead card before replay loses 20,480 writes the host was told were safe | Scenario | M |
| [TI-141](TI-141-physicsme5-write-through-has-to-cost-something.md) | PhysicsME5 | losing a controller turns off write-back, so writes wait for the disks, but today the scenario says so and only adds 0.5 ms | Correctness | M |

## P2

| ID | Component | The idea | Category | Effort |
|---|---|---|---|---|
| [TI-001](TI-001-gpu-host-link-second-roof.md) | GPU | a matmul whose operands start on the host is bound by the PCIe link long after it stops being bound by HBM | Intelligence | M |
| [TI-003](TI-003-nvidiamig-shared-power-cap-neighbour.md) | NvidiaMIG | MIG walls off memory and SMs but not watts, so a hot neighbour can slow all four tenants | Scenario | M |
| [TI-004](TI-004-dell14s-your-mix-harmonic.md) | Dell14S | the hours for a mix of work are 70 divided by the mixed watts, which is less than the average of Dell's hours | Intelligence | S |
| [TI-005](TI-005-dell27plus4k-422-text-fringe.md) | Dell27Plus4K | 4:2:2 fits 120 Hz and 10 bits by halving colour resolution across the screen, which shows on coloured text and hardly on film | Visual | S |
| [TI-007](TI-007-dellalienwarearea51-clogged-filter.md) | DellAlienwareArea51 | a clogged filter in a positive-pressure case costs airflow, not cleanliness, and the case stays "positive" while it does | Scenario | M |
| [TI-010](TI-010-dellpro5micro-monitor-as-brick.md) | DellPro5Micro | power the desktop from its monitor and the monitor's USB-C rating becomes the budget | Intelligence | S |
| [TI-012](TI-012-dellpromaxgb10-one-failure-domain.md) | DellProMaxGB10 | two boxes make one node and also one failure domain, so losing either stops the big model | Scenario | M |
| [TI-013](TI-013-dellpromaxgb300-the-outlet.md) | DellProMaxGB300 | a 1,600 W supply does not fit a 15 A office outlet, and the twin's wording suggests it does | Correctness | S |
| [TI-015](TI-015-dellpromaxplus-120b-does-not-fit.md) | DellProMaxPlus | by the twin's own size per weight, the "up to 120 billion" model does not fit in 64 GB | Correctness | S |
| [TI-016](TI-016-dellpromaxslim-260w-supply.md) | DellProMaxSlim | on the 260 W supply the label does bind, holding every processor to 100 W beside a 70 W card | Intelligence | S |
| [TI-018](TI-018-dellprop27conferencing-wired-only-call-drops.md) | DellProP27Conferencing | if the laptop's network is the monitor's Ethernet port, switching the monitor drops the call itself | Scenario | S |
| [TI-019](TI-019-dellproplusearbuds-one-tank-two-ratings.md) | DellProPlusEarbuds | Dell's 8 hours is music and its 5 hours is talk, and a working day spends both from one battery, so an hour of calls costs 1.6 hours of music | Intelligence | S |
| [TI-020](TI-020-dellproprecision5-capacity-buys-fit-not-speed.md) | DellProPrecision5 | the 64 GB module lets a 40 GB model fit in memory but leaves the memory bus at 136.5 GB/s, so capacity buys fit and not speed | Intelligence | M |
| [TI-021](TI-021-dellproprecision7r1-the-rack-runs-out-of-watts-first.md) | DellProPrecision7R1 | a rack of 1U workstations runs out of power and cooling long before it runs out of units | Intelligence | M |
| [TI-023](TI-023-dellprorugged14-the-charger-sizes-the-spare-pool.md) | DellProRugged14 | hot swap keeps one shift alive, but round-the-clock work is limited by how fast the charger refills the packs that come out | Intelligence | M |
| [TI-025](TI-025-dellthunderboltdock-pixels-leave-the-drive-what-remains.md) | DellThunderboltDock | the monitors take their share of the link first, and the external drive gets only what is left | Visual | S |
| [TI-026](TI-026-dellultrasharp52-the-outer-quarters-are-smaller-to-the-eye.md) | DellUltraSharp52 | one 52-inch panel is not four equal monitors to the person in front of it, because text at the outer edge looks about two thirds as wide as text at the centre | Visual | M |
| [TI-027](TI-027-dellxps14-the-bag-that-did-not-sleep.md) | DellXPS14 | a closed lid is not off, and a laptop that keeps waking in a bag spends tomorrow's battery overnight | Scenario | M |
| [TI-028](TI-028-nvidiagsync-overdrive-tuned-for-one-hold-time.md) | NvidiaGSync | a pixel boost tuned for a 2.8 ms frame overshoots when variable refresh holds the frame for 21 ms, so overdrive must follow the frame time | Intelligence | M |
| [TI-030](TI-030-nvidiareflex-cap-under-the-refresh-ceiling.md) | NvidiaReflex | when the GPU can outrun a G-SYNC display, capping just under the refresh rate gives up 16 frames a second to delete a 5 ms wait | Scenario | M |
| [TI-031](TI-031-physicsclient-the-fan-reads-speed-not-air.md) | PhysicsClient | a dust-clogged laptop spins its fans at the right speed and moves less air, so it gets louder first and slower afterwards | Scenario | M |
| [TI-032](TI-032-physicsdisplay-hdr-peak-is-a-window-figure.md) | PhysicsDisplay | an HDR peak belongs to a small window, and the model currently lets a mini-LED hold it across the whole screen at 137.5 W of backlight | Correctness | M |
| [TI-034](TI-034-dellnativeedge-the-device-arrives-before-its-voucher.md) | DellNativeEdge | zero touch depends on head office having registered ownership before the crate is opened, and a device that arrives first can only wait | Scenario | M |
| [TI-036](TI-036-dellpoweredgexr8720t-fibre-length-bounds-the-site.md) | DellPowerEdgeXR8720t | one sled can serve a cell site only if its radios are close enough, because light in fibre spends about 5 microseconds a kilometre of a fixed fronthaul delay budget | Intelligence | M |
| [TI-037](TI-037-dellpoweredgexr9700-preheat-leak.md) | DellPowerEdgeXR9700 | a heater in a sealed box at -40 °C only works if the warm parts are insulated from the shell | Correctness | M |
| [TI-040](TI-040-nvidiajetsonagxthor-second-model-share.md) | NvidiaJetsonAGXThor | a second model fits in 128 GB but not in 3.1 ms of slack | Intelligence | M |
| [TI-042](TI-042-physicsxr-dc-battery-cable.md) | PhysicsXR | on a -48 V battery the cable strands the last minutes, because a server draws more current as voltage falls | Intelligence | M |
| [TI-044](TI-044-nvidiakyber800vdc-dc-fault-speed.md) | NvidiaKyber800VDC | a short on an 800 V DC bus must be opened in microseconds, or every rack on the row feels it | Intelligence | L |
| [TI-045](TI-045-physicscdu-strainer-or-exchanger.md) | PhysicsCDU | a clogging strainer and a fouled exchanger raise the same alarm, and different gauges tell them apart | Intelligence | L |
| [TI-047](TI-047-dellcirculardesign-material-ledger.md) | DellCircularDesign | every gram of cobalt and gold could be lost and the mass ledger would still read 95% recovered | Intelligence | M |
| [TI-049](TI-049-dellcloudiq-false-alarms-fleet.md) | DellCloudIQ | a three-sigma baseline over a fleet flags thousands of healthy samples a day | Intelligence | M |
| [TI-050](TI-050-dellidrac-power-cap-floor.md) | DellIDRAC | a power cap is a request with a floor, and a budget below the floor is not met | Intelligence | M |
| [TI-051](TI-051-dellopenmanageenterprise-canary-size.md) | DellOpenManageEnterprise | a two-server canary usually misses a defect that hits one server in sixteen | Intelligence | M |
| [TI-052](TI-052-dellsecureconnectgateway-lost-trap.md) | DellSecureConnectGateway | an alert sent while the gateway is down can vanish, depending on how it was sent | Scenario | M |
| [TI-053](TI-053-dellsmartfabricmanager-hand-fix-drift.md) | DellSmartFabricManager | a fix typed into a switch at night survives only until the next push | Scenario | M |
| [TI-054](TI-054-nvidiarunai-reclaim-thrash.md) | NvidiaRunAI | if the owner comes back more often than the borrower saves, the borrowed GPUs produce nothing | Scenario | M |
| [TI-056](TI-056-dellconnectrixdcx7-zone-size-blast-radius.md) | DellConnectrixDCX7 | A zone is also a notification list, so one big zone lets hosts address each other and makes every port flap everyone's problem | Intelligence | M |
| [TI-057](TI-057-dellconnectrixds7710b-the-unzoned-second-path.md) | DellConnectrixDS7710B | Two fabrics are only redundant if both were configured, and a host missed on fabric B looks healthy until fabric A stops | Scenario | M |
| [TI-058](TI-058-dellpowerswitche3200-reload-is-a-power-cut.md) | DellPowerSwitchE3200 | On a PoE switch a software reload can be a power cut to every phone and access point on it | Scenario | M |
| [TI-060](TI-060-dellpowerswitchs5448f-the-pair-link-fails.md) | DellPowerSwitchS5448F | The dangerous failure of a switch pair is losing the link between two healthy switches, and the heartbeat is what decides who steps back | Scenario | M |
| [TI-062](TI-062-dellpowerswitchsn6600-no-flow-ride-through.md) | DellPowerSwitchSN6600 | A switch with no fans has no fallback, so a stopped pump gives it seconds where an air-cooled switch losing a fan keeps running | Scenario | M |
| [TI-063](TI-063-dellpowerswitchz9964f-fewer-parts-fewer-interruptions.md) | DellPowerSwitchZ9964F | A bigger radix means fewer parts to fail and more endpoints behind each one, and which matters depends on whether the job spans the fabric | Intelligence | M |
| [TI-064](TI-064-dellquantumx800-the-manager-is-gone-until-something-breaks.md) | DellQuantumX800 | Losing the subnet manager stops nothing, which is why nobody notices until a cable fails and no one repairs the routes | Scenario | M |
| [TI-065](TI-065-nvidiabluefield3-offload-depends-on-flow-length.md) | NvidiaBlueField3 | The hardware pipeline carries long connections, and short ones land every first packet on the Arm cores | Intelligence | M |
| [TI-067](TI-067-nvidiaquantumxphotonics-count-the-dark-ports.md) | NvidiaQuantumXPhotonics | With no module to swap, the number of ports that fail together is the first clue to which part failed | Scenario | M |
| [TI-068](TI-068-physicsfabric-job-placement-sets-the-uplink-load.md) | PhysicsFabric | Where the scheduler puts a job decides how much of it crosses the spine, from nothing to most of it | Intelligence | M |
| [TI-069](TI-069-delldatalakehouse-the-join-moves-data-again.md) | DellDataLakehouse | The network ledger stops at the engine's door, and the join then moves rows between workers, how many depending on the join plan | Intelligence | M |
| [TI-071](TI-071-dellprivatecloud-swing-hosts-for-the-switch.md) | DellPrivateCloud | Changing hypervisor needs empty hosts before the first virtual machine moves, and a full estate has none | Intelligence | M |
| [TI-072](TI-072-dellvxrail-two-nodes-need-a-third-vote.md) | DellVxRail | A two-node site survives losing either node or the witness, but not two of those three, in either order | Scenario | M |
| [TI-073](TI-073-nvidiageforcenow-data-cap-planner.md) | NvidiaGeForceNOW | the stream is also a data bill, and 100 hours of 4K at 120 fps is about 1.9 TB | Intelligence | S |
| [TI-074](TI-074-nvidianim-startup-probe-budget.md) | NvidiaNIM | a cold start takes minutes, so an orchestrator with a short startup budget kills the container before it is ever ready | Scenario | M |
| [TI-075](TI-075-nvidiaomniverse-flatten-loses-the-layers.md) | NvidiaOmniverse | flattening the stage keeps today's values and throws away the ability to change them back or update beneath them | Scenario | S |
| [TI-079](TI-079-dellpoweredgexe8812-one-board-fails.md) | DellPowerEdgeXE8812 | with four-GPU domains, losing a board costs four GPUs and the other 35 domains carry on | Scenario | M |
| [TI-080](TI-080-dellpoweredgexe9712-a-feed-is-half-the-shelves.md) | DellPowerEdgeXE9712 | surviving the loss of a power feed takes about twice the shelves that carrying the load does | Intelligence | S |
| [TI-081](TI-081-dellpowerrack-recheck-finds-a-loose-link.md) | DellPowerRack | the site recheck exists to catch what transit broke, and one reseated cable inside a rack ends the zero | Scenario | M |
| [TI-082](TI-082-nvidiaverarubinnvl72-midplane-fault.md) | NvidiaVeraRubinNVL72 | the part that replaced the cables cannot be replaced alone, and swapping it disturbs all ten joins | Scenario | S |
| [TI-083](TI-083-physicsaifactory-spares-are-not-free.md) | PhysicsAIFactory | a failed GPU recovers at once only while a spare exists, and today the spare pool is infinite and free | Correctness | M |
| [TI-085](TI-085-dellfortzero-policy-engine-outage.md) | DellFortZero | when nothing is trusted by default, the policy engine going down stops all access within one grant lifetime | Scenario | M |
| [TI-086](TI-086-dellpowerprotect-encrypted-backups-fill-the-appliance.md) | DellPowerProtect | encrypted source data does not deduplicate, so the night after an attack can cost more capacity than a month of backups | Scenario | M |
| [TI-087](TI-087-dellpowerprotectone-retention-change-takes-60-days.md) | DellPowerProtectOne | extending retention from 30 to 60 days does not give 60 days of history until 60 days have passed | Visual | S |
| [TI-088](TI-088-dellpowerscalecybersecurity-stolen-administrator.md) | DellPowerScaleCybersecurity | locking a user does not protect the snapshots from an administrator, and the restore depends on them | Scenario | M |
| [TI-089](TI-089-dellsafebios-replayed-measurement.md) | DellSafeBIOS | deciding off the host is only half the guarantee, because a host that owns the measuring agent can send yesterday's measurement | Scenario | M |
| [TI-090](TI-090-dellsafeid-decommissioning-ledger.md) | DellSafeID | wiping the drive does not remove the fingerprint template, because it was never on the drive | Intelligence | S |
| [TI-091](TI-091-physicsdatadomain-restore-slows-as-the-chain-ages.md) | PhysicsDataDomain | the backup that gets slower to take also gets slower to get back, because restore pays for the same fragmentation | Intelligence | M |
| [TI-093](TI-093-dellpoweredgec6600-the-shared-board-takes-all-four.md) | DellPowerEdgeC6600 | a sled fault takes one server, a fault in what they share takes four | Scenario | M |
| [TI-094](TI-094-dellpoweredgehs5610-a-psu-swap-is-where-cold-aisle-service-costs.md) | DellPowerEdgeHS5610 | cold-aisle service wins on a DIMM swap and pays for it on a power supply swap | Scenario | S |
| [TI-095](TI-095-dellpoweredgemx7000-moving-a-sled-turns-it-into-another-server.md) | DellPowerEdgeMX7000 | move a healthy sled to another slot to test it and it becomes that slot's server | Scenario | M |
| [TI-096](TI-096-dellpoweredger360-the-cheapest-ride-through-is-an-open-door.md) | DellPowerEdgeR360 | when the closet's cooling stops, ventilation buys more time than any part you can choose | Intelligence | S |
| [TI-099](TI-099-dellpoweredger660xs-room-first-grid-of-what-may-still-be-ordered.md) | DellPowerEdgeR660xs | at your room temperature and altitude, show which of the 88 builds are still orderable | Visual | M |
| [TI-101](TI-101-dellpoweredger6715-upgrade-path-keep-the-dimms-or-throw-them-out.md) | DellPowerEdgeR6715 | the upgrade from 768 GB has a cheap path that loses bandwidth and a wasteful one that keeps it | Intelligence | M |
| [TI-102](TI-102-dellpoweredger6725-show-the-second-table-when-dells-tables-disagree.md) | DellPowerEdgeR6725 | where Dell's two thermal tables disagree, "Require DLC" is one reading and the card should show both | Correctness | S |
| [TI-103](TI-103-dellpoweredger760-a-warm-reboot-skips-most-of-the-power-on.md) | DellPowerEdgeR760 | a patch reboot is not a cold boot, and a DIMM change turns it back into one | Scenario | M |
| [TI-104](TI-104-dellpoweredger760thermal-fans-spend-the-power-cap-first.md) | DellPowerEdgeR760Thermal | under a power cap the fans are paid first, so a warm aisle takes speed from the processors | Intelligence | M |
| [TI-105](TI-105-dellpoweredger760xa-the-bridge-buys-nothing-until-the-exchange-knows-about-it.md) | DellPowerEdgeR760xa | two bridged pairs speed up a flat four-card ring by nothing, and a pair-first exchange by about two times | Intelligence | M |
| [TI-108](TI-108-dellpoweredger7615-one-dead-dimm-costs-two-slots-of-bandwidth.md) | DellPowerEdgeR7615 | with one DIMM per channel, a failed module costs capacity, a channel, and possibly its partner | Scenario | M |
| [TI-109](TI-109-dellpoweredger7625-the-upgrade-that-keeps-both-risers.md) | DellPowerEdgeR7625 | of the fifteen two-processor riser sets, only one keeps both risers a one-processor order shipped with | Intelligence | M |
| [TI-110](TI-110-dellpoweredger770-a-dead-board-no-longer-takes-the-manager.md) | DellPowerEdgeR770 | when the processor board dies, the management controller and the BIOS stay with the server | Scenario | M |
| [TI-111](TI-111-dellpoweredger770ap-the-ridge-does-not-move.md) | DellPowerEdgeR770AP | the AP socket is about 1.5 times an R770 socket for every kind of work, because its roofline ridge does not move | Visual | S |
| [TI-113](TI-113-dellpoweredger7725xd-a-write-crosses-the-wire-twice.md) | DellPowerEdgeR7725xd | with two copies kept on different nodes, a node takes writes at half the rate it serves reads | Intelligence | M |
| [TI-114](TI-114-dellpoweredger960-mirrored-memory-and-the-database-no-longer-fits.md) | DellPowerEdgeR960 | protecting the memory by mirroring it halves 16 TB to 8 TB, and the 12 TB database no longer fits | Intelligence | M |
| [TI-117](TI-117-dellpoweredget160-a-second-supply-would-not-help-a-power-cut.md) | DellPowerEdgeT160 | the single point the counter leaves out is the wall, and no spare part on the shelf shortens a power cut | Scenario | M |
| [TI-118](TI-118-dellpoweredget360-the-category-margin-is-inside-the-uncertainty.md) | DellPowerEdgeT360 | the capped card misses the general-use category by 0.1 bel, less than the 0.4 uncertainty the figures carry | Visual | S |
| [TI-119](TI-119-dellpoweredget560-the-office-is-the-heat-sink.md) | DellPowerEdgeT560 | with the air conditioning off the office is the heat sink, and the GPU build needs ten times the heat escape of the quiet one | Intelligence | M |
| [TI-120](TI-120-dellpoweredgexe7740-most-card-pairs-cross-the-processor-link.md) | DellPowerEdgeXE7740 | eight cards sit four to a processor, so sixteen of the twenty-eight card pairs talk across the link between processors | Visual | S |
| [TI-121](TI-121-dellpoweredgexe8640-thin-air-needs-more-of-it.md) | DellPowerEdgeXE8640 | at altitude the same watts need more cubic feet of air, and the twin's airflow figure does not move | Correctness | S |
| [TI-123](TI-123-dellpoweredgexe9685l-losing-a-feed-halves-the-gpu-budget.md) | DellPowerEdgeXE9685L | in 3+3 a lost feed leaves 9,000 W for a 12,980 W server, which caps each GPU near 500 W | Scenario | M |
| [TI-124](TI-124-dellpoweredgexe9780-one-dead-port-costs-more-than-an-eighth.md) | DellPowerEdgeXE9780 | one dead on-board port can halve a collective's cross-server speed, and no slot card can stand in | Scenario | M |
| [TI-125](TI-125-dellpoweredgexe9785l-half-the-gpus-get-three-sevenths.md) | DellPowerEdgeXE9785L | split the node into two four-GPU jobs and each GPU can use only three of its seven links | Intelligence | S |
| [TI-128](TI-128-physicsmx7000-an-open-bay-steals-air.md) | PhysicsMX7000 | an empty bay without its blank is a hole the shared fans blow through, and every other sled pays for it at the cube of the speed | Scenario | M |
| [TI-129](TI-129-dellexascale-checkpoint-pause-is-bytes-over-bandwidth.md) | DellExascale | a checkpoint pause is bytes divided by write rate, and the trace's 60-second stage at 4.5 TB/s would write 270 TB | Correctness | S |
| [TI-130](TI-130-dellobjectscale-deleting-objects-frees-no-space.md) | DellObjectScale | deleting a quarter of the objects at random frees no chunk at all, while deleting the oldest quarter frees 160 TB | Intelligence | M |
| [TI-132](TI-132-dellpowerflex-the-second-node-a-week-later.md) | DellPowerFlex | the first node loss spends the spare, so whether a second one is repaired in full depends on a fill level chosen months earlier | Scenario | M |
| [TI-133](TI-133-dellpowermax-metro-needs-a-third-opinion.md) | DellPowerMax | with SRDF/Metro, losing the link and losing the preferred site look the same to the other array, so without a witness a site fire can stop both | Scenario | L |
| [TI-134](TI-134-dellpowerscale-small-files-are-mirrored.md) | DellPowerScale | a 4 KB file is not erasure coded but mirrored, so the same cluster that stores large files at 83 % efficiency stores it at about 17 % | Intelligence | M |
| [TI-135](TI-135-dellpowerscaleazure-failover-is-quick-getting-home-is-not.md) | DellPowerScaleAzure | failover moves no data, but getting home moves whatever the failure destroyed, from 36 minutes of changes to 30 hours and an egress bill | Scenario | M |
| [TI-136](TI-136-dellpowerscalef910-draw-what-the-fourth-node-buys.md) | DellPowerScaleF910 | in the minimum pool of three a third of the raw space is protection, so a fourth node adds 369 TB usable, its entire raw size | Visual | S |
| [TI-137](TI-137-dellpowerscaleh710-without-access-time-the-busy-file-looks-cold.md) | DellPowerScaleH710 | an "unread for 180 days" rule only works if the cluster records reads, and with access-time tracking off a file in daily use is demoted | Scenario | M |
| [TI-138](TI-138-dellpowerscalemetadataiq-size-the-index-before-the-first-build.md) | DellPowerScaleMetadataIQ | 1.61 billion documents on the example's 8 shards is about 200 million per shard, so the index host is a sizing job, not a 20 GB virtual machine | Intelligence | M |
| [TI-139](TI-139-dellpowerstore-protection-level-is-chosen-once.md) | DellPowerStore | how many drive failures the pool survives is chosen at initialization, and past about 19 drives the double-parity choice costs no capacity | Intelligence | M |
| [TI-140](TI-140-dellpowerstoreelite-volumes-cut-over-one-at-a-time.md) | DellPowerStoreElite | a volume's host paths should move when that volume moves, not at one later cutover, because one appliance does not serve another's data | Correctness | M |
| [TI-142](TI-142-physicsstorage-one-thread-cannot-use-a-bigger-array.md) | PhysicsStorage | an application that waits for each write gets one over latency per second, so 100 km of synchronous distance cuts a log writer from about 15,000 commits to 940 | Intelligence | M |

## P3

| ID | Component | The idea | Category | Effort |
|---|---|---|---|---|
| [TI-017](TI-017-dellpromaxtowert2-price-of-headroom.md) | DellProMaxTowerT2 | spare supply headroom costs about a dozen watts at idle and almost nothing under load | Intelligence | S |
| [TI-078](TI-078-dellpoweredgem9825-idle-rack-and-packing.md) | DellPowerEdgeM9825 | a booted, idle rack already draws 47 % of its full load, so packing work saves nothing unless the emptied sleds are powered off | Intelligence | S |
| [TI-115](TI-115-dellpoweredger9810-what-the-zero-is-worth-depends-on-sharing.md) | DellPowerEdgeR9810 | the value of having nothing to cross is set by how much data the threads share | Intelligence | S |
