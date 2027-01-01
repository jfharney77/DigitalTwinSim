# Product specs: 35 more Dell products

One file per product, written with the skill in [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md) on 2026-12-25. The first ten are built. The other 25 are proposed.

None of the 35 was a twin, an archived spec or an item in `duet_claw_improvements/CATALOG.md` when the list was made.

**The ten that are built** share one chassis library, `twinkit/poweredge.py`, with its tour beats in `twinkit/poweredge_tour.py` and its tests in `twinkit/poweredge_checks.py`. A change there reaches all ten, so rerun their suites and `scripts/golden.py --check`.

**Before building one of the 25:** no Dell page was opened for them. Each spec's table says which facts are from memory and which must be checked, and its last section says what would change the idea. Settle those first.

## The one-idea twins

More products were specified after the table below: 30 were built on 2026-12-29 and 28 on 2026-12-30. They share `twinkit/oneidea.py`, its checks in `twinkit/oneidea_checks.py` and the `IdeaTwin` page in `packages/twin-ui`, so each twin is data. Start another with `scripts/idea_twins.py --new`. A change to a shared part reaches all of them, so rerun their suites, `scripts/idea_twins.py --check` and `scripts/golden.py --check`.

Each line gives the idea and the tour's signature step.

- [Connectrix MDS-9396V](DellConnectrixMDS9396V.md), network: divides one box into networks that never meet, and moves a port to the other side without anyone touching a cable. `the-border-is-a-number`
- [PowerSwitch N1108EP-ON](DellPowerSwitchN1108EP.md), network: has no power cord if you like, lives off the switch above it, and feeds others with what is left. `fed-and-feeding`
- [PowerSwitch N3248TE-ON](DellPowerSwitchN3248TE.md), network: joins up to twelve switches into one with a single name, and needs a last cable back to the first so that they stay one. `the-cable-that-seems-to-do-nothing`
- [PowerSwitch SN5610](DellPowerSwitchSN5610.md), network: lends one jammed port far more than its share of the buffer, and takes it back when more ports jam. `one-tank-for-every-port`
- [PowerSwitch Z9864F-ON](DellPowerSwitchZ9864F.md), network: runs out of ports before it runs out of speed, so cutting every cage into eighths leaves 24 of 64 dark. `ports-run-out-first`
- [Disk Library for mainframe DLm8700](DellDiskLibraryDLm8700.md), storage: plays the part of a tape library so faithfully that a tape you have thrown away still takes up room. `thrown-away-and-still-there`
- [ObjectScale X560](DellObjectScaleX560.md), storage: holds a third more on the same disks when they stand in three places and not two. `a-third-place-makes-room`
- [PowerPath](DellPowerPath.md), storage: benches a path that fails one time in a hundred, because a path that is nearly fine hurts more than a dead one. `nearly-fine-is-worse`
- [PowerScale SmartConnect](DellPowerScaleSmartConnect.md), storage: sends every caller to a different door under one name, and four nodes need twelve doors to fail gently. `three-ways-and-not-one`
- [PowerScale SmartQuotas](DellPowerScaleSmartQuotas.md), storage: promises 500 terabytes out of 200, and can be full while nobody has taken too much. `full-with-nobody-over`
- [PowerStore 1200T](DellPowerStore1200T.md), storage: keeps one volume in two sites at once, and has settled beforehand which site gives way. `who-gives-way`
- [Data Domain Cloud Tier](DellDataDomainCloudTier.md), resilience: sends sixty terabytes of old backups to the cloud and gets fifteen back at home. `sixty-up-fifteen-free`
- [PowerProtect DD9410](DellPowerProtectDD9410.md), resilience: pays for a second controller that does nothing all year, so that a dead one costs ten minutes and not the night. `ten-minutes-not-the-night`
- [RecoverPoint for Virtual Machines](DellRecoverPointForVMs.md), resilience: winds a machine back to the minute before the mistake, and a busy day shortens how far back that goes. `the-minute-before`
- [SRDF/A for PowerMax](DellSRDFAsynchronous.md), resilience: throws away half a parcel, so that the far copy is a little old and never torn. `half-a-parcel-in-the-bin`
- [PowerEdge R260](DellPowerEdgeR260.md), server: gave up ten centimetres of its length to fit a cabinet on the wall, and its big disks no longer slide out. `the-door-closes`
- [PowerEdge Smart Flow](DellPowerEdgeSmartFlow.md), server: gives up the two best drive bays so that its processors can breathe. `the-gap-is-the-part`
- [PowerEdge XE7100](DellPowerEdgeXE7100.md), server: puts 800 disks into one rack, and then the rack may stand where it is but not be rolled anywhere. `the-seventh-one-stays-for-good`
- [PowerEdge XR8610t](DellPowerEdgeXR8610t.md), edge: gives up two of three card slots so that twice as many servers fit in the box. `slots-traded-for-servers`
- [Dell Pro P 55 4K Monitor (P5525QC)](DellConferenceMonitorP5525QC.md), client: carries the meeting room's computer in its own back and gives it power, so one mains lead feeds the room. `one-lead-to-the-wall`
- [Dell 86 4K Interactive Touch Monitor (P8624QT)](DellMonitorP8624QT.md), client: has pixels to spare for the whole class, and the last row still cannot read a worksheet. `the-letter-not-the-pixel`
- [Dell Peak Shift](DellPeakShift.md), client: takes a plugged-in laptop off the mains in the dearest hours, and hands it back half empty. `plugged-in-and-not-drawing`
- [Dell Pro 14 Portable Monitor (P1425)](DellPortableMonitorP1425.md), client: has no power of its own, so it lives on the laptop's battery or takes a cut of the charger. `the-screen-takes-its-cut`
- [Dell Pro 14 (PC14250)](DellPro14.md), client: holds its USB-C ports on with screws, so a broken port costs a small part and not a mainboard, which still has to come out to reach it. `three-screws-more-and-the-board-stays`
- [Dell Lifecycle Controller](DellLifecycleController.md), management: makes a new part behave like the dead one, and to do so makes it older. `the-new-one-turns-old`
- [Live Optics](DellLiveOptics.md), management: adds up the same minute on every server, and asks for a quarter of what everybody's worst minutes add up to. `the-same-minute-everywhere`
- [OpenManage Enterprise Power Manager](DellPowerManager.md), management: puts twenty servers behind a fuse made for thirteen, by promising each one less. `promise-less-fit-more`
- [PowerEdge System Erase](DellSystemErase.md), lifecycle: empties ninety terabytes in seconds by forgetting a key, and nobody can change their mind. `the-letters-stay-and-the-key-goes`
- [AX-770 for Azure Local](DellAX770.md), platform: keeps running with one server gone and a drive dead in the other, and pays with three of every four terabytes. `the-last-copy-has-a-twin`
- [Container Storage Modules](DellContainerStorageModules.md), platform: moves an application off a dead server only after asking the storage whether the server is really dead. `the-array-knows`
- [PowerProtect Data Domain All-Flash Ready Node](DellPowerProtectDDReadyNode.md), resilience: comes in one size, so growing means a second one that stores again what the first already knows. `the-second-box-knows-nothing`
- [Dell Pro Smart Dock (SD25)](DellProSmartDock.md), client: has a Wi-Fi radio of its own, so a building full of docks can be updated while the laptops are at home. `updated-with-nobody-there`
- [Latitude 7455](DellLatitude7455.md), client: runs programs written for another kind of processor by translating them as they go, and cannot do that for a driver. `no-translation-for-a-driver`
- [Dell Pro Webcam (WB5023)](DellProWebcamWB5023.md), client: keeps you in the middle by cutting the picture smaller, and past 1.33 times zoom it has to make up the pixels it lost. `the-first-zoom-is-free`
- [Dell Pro 24 All-in-One Plus (QB24250)](DellPro24AllInOnePlus.md), client: lends its screen to a visitor's laptop at the press of a button, and keeps its keyboard to itself. `one-press-and-it-is-yours`
- [Precision 7875 Tower](DellPrecision7875Tower.md), client: gives its smallest processor every slot the largest one gets, so a machine built for cards need not pay for cores. `same-slots-eight-times-the-cores`
- [Alienware 27 4K Dual-Resolution (AW2725QF)](DellAlienware27DualResolution.md), client: gives up three quarters of its picture to show it twice as often. `four-dots-act-as-one`
- [Secured Component Verification](DellSecuredComponentVerification.md), resilience: proves the server that arrived is the one that left the factory, and cannot tell a thief from your own technician. `the-list-was-closed-at-the-factory`
- [PowerEdge R4715](DellPowerEdgeR4715.md), server: does nine tenths of its best database work with three quarters of its cores. `the-last-eight-cores`
- [UltraSharp 32 4K QD-OLED (U3226Q)](DellUltraSharp32QDOLED.md), client: checks its own colours at night with a meter that folds out of its frame. `checked-while-nobody-watched`
- [Dell Pro Education 11 (PE11260)](DellProEducation11.md), client: changes a picked-apart keyboard with no more screws than it takes to open the case. `out-through-the-top`
- [PowerVault MD2424](DellPowerVaultMD2424.md), storage: holds 24 drives for one server and no other, so when that server dies the data is whole and nobody can read it. `whole-and-out-of-reach`
- [OpenManage Secure Enterprise Key Manager](DellSecureEnterpriseKeyManager.md), resilience: keeps the keys to a server's drives in another building, so a stolen server cannot be read, and neither can your own if the keys are out of reach when it starts. `nobody-answers-in-the-garage`
- [Dell Pro Precision 9 T4](DellProPrecision9T4.md), client: runs a large model nearly three times as fast with a second graphics card, because only then does the model fit. `now-it-fits`
- [Dell 32 Plus 4K QD-OLED (S3225QC)](DellS3225QC.md), client: aims its sound at one head and follows it, so the best seat moves with you and there is only one. `the-spot-follows-you`
- [PowerSwitch SN5600D](DellPowerSwitchSN5600D.md), network: has no power supply of its own, so it is lighter and simpler, and goes dark with everything else on the same bar. `nothing-of-its-own`
- [PowerFlex for Public Cloud](DellPowerFlexPublicCloud.md), platform: keeps a third of its disks empty, so that every block can get its second copy back after a whole zone goes dark. `the-room-kept-for-the-bad-day`
- [Dell Pro 7-in-1 Travel Hub (DA326)](DellProTravelHubDA326.md), client: takes its own share of the charger first, so a 100 watt charger is an 85 watt one. `the-hub-eats-first`
- [Connectrix MP-7850B](DellConnectrixMP7850B.md), network: answers "may I send" on this side of the ocean, so a far write takes one journey and not two. `the-question-stays-home`
- [NetWorker](DellNetWorker.md), resilience: runs the backup without carrying it, because each machine sends its own new data straight to the store. `carries-nothing-cannot-be-missed`
- [Alienware 34 QD-OLED (AW3426DW)](DellAlienware34QDOLED.md), client: sets its red, green and blue side by side, so black letters lose their pink and green edges. `three-lamps-in-a-row`
- [Dell Pro 5 Collaboration Keyboard (KB525C)](DellProKB525C.md), client: has four meeting keys that work only while two other programs listen, and one of them stopped. `the-key-only-asks`
- [Integrated Rack Controller](DellIntegratedRackController.md), management: lets a leak drip for up to five minutes, so that the servers can be shut down before their water is cut off. `dry-floor-or-clean-stop`
- [PowerProtect Data Manager](DellPowerProtectDataManager.md), resilience: copies a virtual machine without making it stand still, until an upgrade underneath takes that away. `copied-without-a-pause`
- [PowerEdge R9815](DellPowerEdgeR9815.md), server: makes you choose between twice the memory and 1.6 times the speed, and the wrong one is the slower. `big-or-fast-never-both`
- [Connectrix DS-8820B](DellConnectrixDS8820B.md), network: goes twice as fast with the newest optics, and those optics cannot talk to the oldest servers. `three-speeds-back-no-further`
- [Dell Pro 5 Wired ANC Headset (WH527)](DellPro5HeadsetWH527.md), client: silences the fan it can predict and lets through the colleague it cannot. `the-gap-is-where-words-are`
- [Connectrix DS-7730B](DellConnectrixDS7730B.md), network: puts two links into one hole, so that 128 fit where 112 would, and one pull takes out both. `two-links-one-hole`

**Left out after a check on 2026-12-30.** [Dell's list of network products](https://www.dell.com/en-us/lp/networking-warranty) gives an end of sale of 2023-12-29 for the PowerSwitch N3208PX-ON and of 2021-12-31 for the S4148U-ON. Dell's release notes call Open Server Manager end of life. The same list gives 2023-12-29 for the N1108EP-ON and, by operating system, 2023 to 2025 for the N3248TE-ON; both twins were built before that was read, and both are still supported.

## The first 35

| # | Product | Family | Status | The one idea | Signature step |
|---|---|---|---|---|---|
| 1 | [PowerEdge R750](DellPowerEdgeR750.md) | server | built | The boot drives are in a card that slides out of the back, so replacing one costs no time off | `boot-drive-out-the-back` |
| 2 | [PowerEdge R740](DellPowerEdgeR740.md) | server | built | The boot card is on a riser under the lid, so replacing a boot drive costs a shutdown, an open lid and a second power-on | `boot-drive-under-the-lid` |
| 3 | [PowerEdge R740xd](DellPowerEdgeR740xd.md) | server | built | Drives go in three places, and the four over the processors are the ones the fans answer for | `drives-in-three-places` |
| 4 | [PowerEdge R640](DellPowerEdgeR640.md) | server | built | The R740's processors in half the height: twenty servers house forty processors in 20U, and give up a hundred slots | `half-the-rack-fewer-slots` |
| 5 | [PowerEdge R650](DellPowerEdgeR650.md) | server | built | The RAID controller sits at the front beside the drives and uses none of the three card slots | `raid-without-a-slot` |
| 6 | [PowerEdge R660](DellPowerEdgeR660.md) | server | built | Two 350 W processors in one rack unit: every watt is in the ledger, and the fans' row grows fastest | `seven-hundred-watts-in-one-u` |
| 7 | [PowerEdge R7515](DellPowerEdgeR7515.md) | server | built | One processor's 128 PCIe lanes feed 24 NVMe drives and two full-width cards | `one-socket-pays-for-everything` |
| 8 | [PowerEdge R7525](DellPowerEdgeR7525.md) | server | built | The same connectors carry a link between the processors or drives: give up one link of four and 32 more lanes reach the devices | `a-link-or-a-drive` |
| 9 | [PowerEdge R6525](DellPowerEdgeR6525.md) | server | built | Firmware can present each processor as one, two or four memory neighbourhoods; the sixteen channels never change | `one-socket-four-neighbourhoods` |
| 10 | [PowerEdge R940](DellPowerEdgeR940.md) | server | built | Processors 3 and 4, and half the memory slots, are on a module that lies over the first two | `two-more-sockets-on-a-second-floor` |
| 11 | [PowerEdge R6515](DellPowerEdgeR6515.md) | server | proposed | Has more PCIe lanes than places to plug anything in | `lanes-with-nowhere-to-go` |
| 12 | [PowerEdge R6625](DellPowerEdgeR6625.md) | server | proposed | Has one memory slot on each channel, so every memory upgrade is a replacement | `nothing-to-add-only-replace` |
| 13 | [PowerEdge R750xa](DellPowerEdgeR750xa.md) | server | proposed | Gives its front to the GPUs, so they get the coldest air and the drives get what is left | `the-gpus-breathe-first` |
| 14 | [PowerEdge R750xs](DellPowerEdgeR750xs.md) | server | proposed | Has half the memory slots of the R750 and the same memory bandwidth | `half-the-slots-all-the-bandwidth` |
| 15 | [PowerEdge R550](DellPowerEdgeR550.md) | server | proposed | Can be bought with one processor, and half of what is on the board stays dark until the second arrives | `half-the-board-is-dark` |
| 16 | [PowerEdge R450](DellPowerEdgeR450.md) | server | proposed | Puts one of its two power supplies to sleep, because one at half load wastes less than two at a quarter | `one-supply-sleeps` |
| 17 | [PowerEdge R350](DellPowerEdgeR350.md) | server | proposed | Carries eight extra bits with every sixty-four, and one flipped bit is put right before anyone sees it | `the-ninth-chip` |
| 18 | [PowerEdge R840](DellPowerEdgeR840.md) | server | proposed | Shares its fast drives out among four processors, so a read is quick only if the right processor asks | `the-right-processor-asks` |
| 19 | [PowerEdge T550](DellPowerEdgeT550.md) | server | proposed | Is a tower that can lie down in a rack, where it takes more than twice the shelves of a rack server | `stands-up-then-lies-down` |
| 20 | [PowerEdge T350](DellPowerEdgeT350.md) | server | proposed | Has a second of almost everything, and the row that is left says what it does not have | `a-second-of-almost-everything` |
| 21 | [PowerEdge XE8545](DellPowerEdgeXE8545.md) | server | proposed | Runs the same GPU at 500 watts instead of 400, and the last hundred buy less than the first | `the-last-hundred-watts` |
| 22 | [PowerEdge XE9640](DellPowerEdgeXE9640.md) | server | proposed | Swaps tall heat sinks for cold plates and fits four GPUs in half the height, once there is water to feed it | `water-buys-back-the-height` |
| 23 | [PowerEdge XE2420](DellPowerEdgeXE2420.md) | edge | proposed | Does everything from its front, so it can stand in a cabinet with a wall behind it | `nothing-behind-it` |
| 24 | [PowerEdge XR12](DellPowerEdgeXR12.md) | edge | proposed | Can be ordered with its air going either way, and the heat is the same while the ports swap sides of it | `air-goes-either-way` |
| 25 | [PowerEdge XR4000](DellPowerEdgeXR4000.md) | edge | proposed | Keeps the third vote in the same box as the two servers that need it | `the-third-vote-is-in-the-box` |
| 26 | [PowerEdge C6525](DellPowerEdgeC6525.md) | server | proposed | Slows four servers down for a moment so that one power supply can carry them all | `four-share-one-supply` |
| 27 | [PowerEdge C4140](DellPowerEdgeC4140.md) | server | proposed | Joins four GPUs to its processors by one road or by four, and the cable plan decides which | `one-road-for-four` |
| 28 | [PowerEdge MX760c](DellPowerEdgeMX760c.md) | server | proposed | Uses drives that are in the sled next door | `drives-from-next-door` |
| 29 | [PowerSwitch MX9116n](DellPowerSwitchMX9116n.md) | network | proposed | Is the only switch in a row of ten chassis, because the others hold a part that does not switch | `a-switch-that-is-not-there` |
| 30 | [PowerVault ME5084](DellPowerVaultME5084.md) | storage | proposed | Keeps 84 drives in two drawers, and changing one means pulling out 42 that are still working | `forty-two-move-and-none-stop` |
| 31 | [Unity XT 480](DellUnityXT480.md) | storage | proposed | Moves busy data to faster drives overnight, so today's speed is a bet on yesterday | `warm-data-climbs-at-night` |
| 32 | [PowerVault ML3](DellPowerVaultML3.md) | storage | proposed | Takes a minute or two to find the first byte and then reads faster than a disk | `the-wait-before-the-stream` |
| 33 | [PowerProtect DD3300](DellPowerProtectDD3300.md) | resilience | proposed | Sends a branch's nightly backup over a thin line by sending only what the other end has never seen | `only-what-is-new-travels` |
| 34 | [PowerSwitch S5248F-ON](DellPowerSwitchS5248F.md) | network | proposed | Offers its servers half as much again as it can carry away, and joining it to a partner makes that three to one | `three-to-one` |
| 35 | [Precision 7960 Tower](DellPrecision7960Tower.md) | client | proposed | Keeps the project on drives that slide out of the front, so the work can be locked in a safe and the workstation left on the desk | `the-project-goes-in-the-safe` |
