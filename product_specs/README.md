# Product specs: 430 more Dell products

One file per product, written with the skill in [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md) from 2026-12-25 on. 211 are built and 219 are proposed, as the table says. Numbers 36 and up were added in batches of five, from 2026-12-27.

None of them was a twin, an archived spec or an item in `duet_claw_improvements/CATALOG.md` when it was added.

**The ten that are built** share one chassis library, `twinkit/poweredge.py`, with its tour beats in `twinkit/poweredge_tour.py` and its tests in `twinkit/poweredge_checks.py`. A change there reaches all ten, so rerun their suites and `scripts/golden.py --check`.

**Before building one of numbers 11 to 35:** no Dell page was opened for them. Each spec's table says which facts are from memory and which must be checked, and its last section says what would change the idea. Settle those first.

**Before building one of numbers 36 and up:** Dell's pages were read through a tool that summarises them, and each table says which. What is inferred or still to check is marked, and the last section says what would sink the idea.

## The one-idea twins

More products were specified after the table below: 30 were built on 2026-12-29 and 170 on 2026-12-30. They share `twinkit/oneidea.py`, its checks in `twinkit/oneidea_checks.py` and the `IdeaTwin` page in `packages/twin-ui`, so each twin is data. Start another with `scripts/idea_twins.py --new`. A change to a shared part reaches all of them, so rerun their suites, `scripts/idea_twins.py --check` and `scripts/golden.py --check`.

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
- [Dell Pro Active Pen (PN526)](DellProActivePenPN526.md), client: speaks five languages because every screen listens for only one. `one-pen-every-screen`
- [XPS 16 Creator Edition](DellXPS16CreatorEdition.md), client: has one memory where other fast laptops have two, a gift at 128 GB and a squeeze at 32. `one-memory-for-everybody`
- [Dell AIOps Incident Management](DellAIOpsIncidentManagement.md), management: folds 1,700 messages into 3 tickets, and with a careless rule folds two troubles into one. `fewer-is-not-better`
- [PowerEdge R8815](DellPowerEdgeR8815.md), server: holds 4.9 petabytes in one rack unit, so that one dead box is a day of copying. `one-lid-five-petabytes`
- [Enterprise SONiC Distribution by Dell](DellEnterpriseSONiC.md), network: restarts one part of a switch while the traffic runs on, except for the three parts that hold the chip's table. `the-chip-keeps-its-map`
- [OpenManage Ansible Modules](DellOpenManageAnsible.md), management: ask for a state and not for a step, so that running it twice changes nothing. `twice-is-the-same-as-once`
- [Alienware 25 560Hz QD-OLED (AW2527HX)](DellAlienware25QDOLED.md), client: makes the target a third wider by showing less of the world. `wider-target-narrower-world`
- [PowerSwitch SN5400](DellPowerSwitchSN5400.md), network: keeps its cables full even with very small packets, where a switch of the same size runs out of breath. `the-other-number`
- [Dell Pro Precision 9 T6](DellProPrecision9T6.md), client: has room for five graphics cards, and an ordinary wall outlet feeds three. `the-wall-counts-the-cards`
- [PowerProtect Data Domain Virtual Edition](DellDataDomainVirtualEdition.md), resilience: is full when its index is full, with half of its cheap storage still empty. `the-list-is-full-first`
- [OpenManage Enterprise Integration for VMware vCenter](DellOpenManageVMware.md), management: updates a whole cluster and stops no machine, if there is one server's worth of room to spare. `one-glass-at-a-time`
- [Dell Optimizer](DellOptimizer.md), client: locks the laptop a minute after you leave, and sometimes when you have only turned your head. `no-face-is-not-gone`
- [Dell Chromebook 11 (C1126M)](DellChromebook11.md), client: has its last day fixed before the first is sold, and buying late buys less. `the-clock-runs-in-the-box`
- [Dell TechDirect](DellTechDirect.md), management: sends the spare part after three minutes of typing, and takes your word for what is broken. `three-minutes-if-you-know`
- [Dell SafeData with Absolute](DellSafeDataAbsolute.md), resilience: grows back after the disk has been wiped, provided somebody has planted it. `the-seed-has-to-be-planted`
- [PowerScale A3100](DellPowerScaleA3100.md), storage: lets you pull out four disks to change one, because no two of the four belong together. `one-of-each-colour`
- [PowerCool eRDHx](DellPowerCoolERDHx.md), facility: lets a rack breathe its own warm air in a circle, and so gets by without cold water. `warm-water-is-enough`
- [Dell Pro 5 Wired Fingerprint ESS Mouse (MS526C)](DellMouseMS526C.md), client: is let in where other plug-in fingerprint readers are turned away. `the-reader-shows-its-papers`
- [PowerProtect Cloud Snapshot Manager](DellCloudSnapshotManager.md), resilience: protects machines that did not exist when the rule was written, and passes over one with a spelling mistake. `born-with-the-right-word`
- [SmartFabric Storage Software](DellSmartFabricStorageSoftware.md), network: gives sixty servers one address to ask, and tells each only about the storage it may use. `ask-once-get-your-list`
- [OpenManage Mobile](DellOpenManageMobile.md), management: talks to a server that is on no network yet, if you stand in front of it and press a button. `within-one-metre`
- [Storage Resource Manager](DellStorageResourceManager.md), storage: asks both ends of the cable, and finds the storage that was given away and never used. `given-is-not-used`
- [Dell Data Search Engine](DellDataSearchEngine.md), platform: searches in notes thirty times shorter than the originals, and then opens thirty originals to make sure. `thirty-from-the-cellar`
- [APEX PC as a Service](DellPCaaS.md), lifecycle: takes the laptop back while somebody else still wants it. `back-while-it-is-wanted`
- [Storage Direct Protection for PowerStore](DellStorageDirect.md), resilience: sends the nightly backup from the array straight to the vault, past the server that used to carry it. `no-porter`
- [Dell Pro 24 Monitor (E2426H)](DellE2426H.md), client: has a socket on which the picture arrives without pixels, and must guess where each one begins. `where-a-pixel-begins`
- [Dell Universal Dock D6000S](DellUniversalDockD6000S.md), client: gives any laptop three screens through a plain USB socket, by having the processor paint them. `only-what-moved`
- [Dell CloudLink](DellCloudLink.md), resilience: lets an encrypted machine start only if it asks from the right place. `asked-from-the-right-place`
- [SupportAssist for Business PCs](DellSupportAssistBusiness.md), management: sends for the repairer while the laptop still works, and is sometimes wrong. `a-sign-is-not-a-certainty`
- [Unisphere for PowerMax](DellUnispherePowerMax.md), storage: keeps its promise to one program by making another wait. `somebody-has-to-wait`
- [XC Core XC770](DellXCCoreXC770.md), server: keeps a machine's data in the server where it runs, and lets it follow when the machine moves. `the-data-comes-after`
- [Dell Repository Manager](DellRepositoryManager.md), management: packs a suitcase of updates for servers that may never go online. `only-what-fits`
- [Dell 27 240Hz Monitor (SE2726HGS)](DellSE2726HGS.md), client: shows 240 pictures a second, and in one of its settings none of them is ever finished. `never-quite-there`
- [Wyse Management Suite](DellWyseManagementSuite.md), management: lets six voices speak about every setting, and the last one wins. `nearest-voice-wins`
- [Dell Pro Precision 5 16S (PW516260)](DellProPrecision516S.md), client: runs twice as long as its bigger sister on a smaller battery, because it leaves the hungry parts out. `the-smaller-battery-lasts`
- [Dell Data Protection Advisor](DellDataProtectionAdvisor.md), management: finds the machines that no backup ever failed on, because no backup was ever asked. `no-failure-because-no-attempt`
- [Dell Data Processing Engine](DellDataProcessingEngine.md), platform: keeps nineteen workers waiting for the one that got the big pile. `the-last-pile-sets-the-time`
- [Dell Display and Peripheral Manager](DellDisplayPeripheralManager.md), client: passes your keyboard to the next computer over the network, and loses it when that computer has not started yet. `nobody-there-to-type`
- [Dell Pro AI Studio](DellProAIStudio.md), platform: asks for a model by name and gets a different file on every kind of laptop. `one-name-three-files`
- [PowerProtect Backup Services](DellPowerProtectBackupServices.md), resilience: keeps a mailbox alive after the company has stopped paying for it. `day-thirty-one`
- [PowerScale PA110](DellPowerScalePA110.md), storage: joins a storage cluster without bringing a single drive, and helps only with what has been asked for before. `nothing-underneath`
- [Dell 280W USB-C GaN Adapter](DellUSBCAdapter280W.md), client: has forty watts more than its plug is allowed to promise, and only its own laptops ask for them. `forty-watts-off-the-book`
- [Dell Command Secure BIOS Configuration](DellCommandSecureBIOS.md), management: changes a thousand PCs below Windows, and none of them holds anything worth stealing. `the-found-letter-opens-nothing`
- [PowerEdge XE9785](DellPowerEdgeXE9785.md), server: stands ten units tall so that air can cool it, and leaves half the rack empty because the power has run out. `room-but-no-power`
- [Dell Avamar](DellAvamar.md), resilience: backs up everything every night and sends almost nothing, and has to send all of it when you want it back. `do-you-know-this-one`
- [Dell Trusted Update Experience](DellTrustedUpdateExperience.md), management: holds a finished repair back until the second Tuesday, so that it comes together with all the others. `twelve-parcels-one-restart`
- [Virtual Storage Integrator](DellVirtualStorageIntegrator.md), storage: tells the storage array what VMware has thrown away, and can't know what Windows has. `two-books-one-shelf`
- [Latitude 7350 Detachable](DellLatitude7350Detachable.md), client: is quicker standing on a table than in your hands, with the same chip and the same work. `two-hands-cost-a-third`
- [ProSupport for Infrastructure](DellProSupportInfrastructure.md), management: starts its four hours when the talking ends, so the talking is the part you can shorten. `the-clock-waits-for-the-talk`
- [Dell Data Orchestration Engine](DellDataOrchestrationEngine.md), platform: asks people only about what it is unsure of, and so never hears where it is surely wrong. `sure-and-wrong-goes-to-nobody`
- [Dell Pro 24 Plus Touch Monitor (P2424HT)](DellMonitorP2424HT.md), client: takes the picture in by one cable and sends your finger out by another, which may end at a different computer. `one-way-out`
- [Keep Your Hard Drive](DellKeepYourHardDrive.md), lifecycle: leaves the broken drive with you, because it can't be wiped any more and mustn't be smashed. `cannot-wipe-must-not-smash`
- [PowerSwitch S4348T-ON](DellPowerSwitchS4348T.md), network: keeps the copper that is already in the walls, and pays for it in watts at every plug. `no-hole-drilled`
- [SupportAssist OS Recovery with BIOSConnect](DellSupportAssistOSRecovery.md), resilience: repairs a PC from a room on its own drive, and sends for itself when that room is gone too. `the-toolbox-was-in-the-same-house`
- [InsightIQ](DellInsightIQ.md), storage: remembers how high a peak was, and forgets after a day how long it lasted. `how-high-but-not-how-long`
- [Dell Enterprise Hub](DellEnterpriseHub.md), platform: counts only the answers that come in time, so the same server is good for 1,024 people or for 128. `late-does-not-count`
- [Dell Pro 24 Plus 16:10 Monitor (P2425E)](DellMonitorP2425E.md), client: gives a page 120 lines more, and gives a film two black bars. `menus-pay-once`
- [OpenManage Integration with ServiceNow](DellOpenManageServiceNow.md), management: keeps one fault from living in three lists that don't agree. `three-boards-one-word`
- [Dell Integrated Rack 5000](DellIntegratedRack5000.md), facility: keeps the width that all your other servers have, and pays for it in height and in waiting for the newest chips. `nothing-left-that-does-not-fit`
- [Alienware Pro Wireless Gaming Keyboard](DellAlienwareProKeyboard.md), client: spends nine tenths of its battery on being looked at, and one tenth on what you type. `the-wide-pipe-is-the-light`
- [SmartFabric Services](DellSmartFabricServices.md), network: does 99 of 100 network settings by itself, and in return takes away the keyboard for the last one. `nothing-typed-today`
- [Logistics Online Inventory Solution](DellLogisticsOnlineInventory.md), management: puts the spare part on your own shelf, so you do the waiting after the repair and not before. `the-van-drives-to-the-cupboard`
- [Dell SafeSupply Chain](DellSafeSupplyChain.md), lifecycle: seals the box so that you can see it was opened, and leaves the looking to you. `one-seal-inside-the-other`
- [Dell Pro 7 Conferencing Soundbar (SB725)](DellSoundbarSB725.md), client: keeps the office out of your call, and doesn't keep your call out of the office. `one-guard-two-doors`
- [PowerEdge Cable Management Arm](DellCableManagementArm.md), server: lets a running server be pulled out with its cables on, and then stands in the way of everything behind it. `open-and-still-running`
- [Dell Connected Provisioning](DellConnectedProvisioning.md), lifecycle: loads a company's programs in the factory, and then the laptop mustn't lie on a shelf for half a year. `seven-gigabytes-before-the-door`
- [PowerScale CloudPools](DellPowerScaleCloudPools.md), storage: sends old files to the cloud and leaves a slip that still looks like the file when the cloud is gone. `gone-and-still-listed`
- [PowerSwitch S5296F-ON](DellPowerSwitchS5296F.md), network: serves two racks from one box, and so one restart silences both. `the-neighbour-goes-dark-too`
- [Dell Incident Recovery Retainer](DellIncidentRecoveryRetainer.md), resilience: hires the fire brigade before the fire, and after a quiet year the hours are gone. `nobody-had-to-be-found`
- [Dell Accidental Damage Service](DellAccidentalDamage.md), lifecycle: forgives one mishap a year, and doesn't let you save them up. `four-left-and-none-for-today`
- [PowerSwitch E3224F-ON](DellPowerSwitchE3224F.md), network: reaches the gatehouse that copper can't, and brings it no electricity. `a-line-and-no-light`
- [Alienware 32 4K 165Hz OLED Monitor (AW3226Q)](DellAlienwareAW3226Q.md), client: leaves out the pictures that the graphics card wouldn't have drawn anyway. `the-same-forty-on-both`
- [Dell Pro Slim Plus XE5](DellProSlimPlusXE5.md), lifecycle: stays the same for five years, so that others have to test only once. `nothing-happened-and-that-was-it`
- [Virtual Edge Platform 1400](DellVirtualEdgePlatform1400.md), edge: becomes a router or a firewall by loading a program, and has sixteen cores for all of them together. `it-came-through-the-cable`
- [Dell FPM185 rack console](DellRackConsoleFPM185.md), management: is the only screen for sixteen servers, and shows one of them. `one-at-a-time`
- [Dell 100GbE to 4x25GbE breakout cable](DellBreakoutCable100To25.md), network: joins four servers to one port, and to one plug that must not be pulled. `one-plug-four-servers`
- [Dell Rugged Control Center](DellRuggedControlCenter.md), client: makes a laptop vanish with one key, but only as far as someone ticked the list beforehand. `the-list-not-the-key`
- [Data Domain Retention Lock](DellDataDomainRetentionLock.md), resilience: keeps a backup even from its owner, so a box locked full can only wait. `nobody-means-nobody`
- [PowerStore 500T](DellPowerStore500T.md), storage: gives all 25 of its slots to data, because it keeps the newest writes in memory and on a battery. `all-twenty-five`
- [PERC S160](DellPERCS160.md), server: is a RAID controller without a controller, and has to wait for the drives because it cannot remember. `never-believes-more-than-is-true`
- [Dell Management Portal](DellManagementPortal.md), management: gives every PC a password of its own, and puts all of them into one list. `one-leak-one-pc`
- [Dell Pro 3 Smartcard Keyboard (KB813)](DellProSmartcardKeyboardKB813.md), client: locks the PC when its owner takes the badge along, once somebody has told Windows to. `the-door-does-the-reminding`
- [PowerScale SyncIQ](DellPowerScaleSyncIQ.md), storage: copies a folder to another town so faithfully that it copies the mistakes too. `it-copies-the-deleting-too`
- [zDP for PowerMax](DellMainframeZDP.md), resilience: takes a picture of a mainframe's disks every few minutes, and the closer together the pictures, the sooner the oldest is forgotten. `half-the-gap-half-the-past`
- [Dell 100GbE SR1.2 transceiver](DellTransceiver100GSR12.md), network: sends light both ways through each fibre, so the glass already in the building carries six links and not one. `six-links-in-the-same-glass`
- [Dell Data Destruction service](DellDataDestruction.md), lifecycle: gives a list of every drive it shredded, and can't know of the one that nobody brought. `the-three-nobody-brought`
- [Dell Client Device Manager](DellClientDeviceManager.md), management: lets a few PCs meet a new update first, so that a bad one breaks six and not a hundred and twenty. `six-and-not-a-hundred-and-twenty`
- [Dell Migrate](DellMigrate.md), lifecycle: carries your files to the new PC and leaves every program behind, which matters most on the day the old PC is wiped. `everything-moved-nothing-runs`
- [Dell Image Assist](DellImageAssist.md), management: builds one Windows for twenty kinds of PC by leaving the drivers out, and trusts the factory to put them in. `fits-everywhere-because-it-lacks-something`
- [SmartFabric OS10 Zero-Touch Deployment](DellOS10ZeroTouch.md), network: lets forty switches set themselves up by doing what the first answer on the network tells them. `nobody-was-there`
- [Dell Pro Rugged 10 Tablet](DellProRugged10Tablet.md), client: has one hole for four kinds of plug, so what it can do outdoors is decided on the order form. `the-rain-closes-the-other-holes`
- [Dell Creator Edition Desktop](DellCreatorEditionDesktop.md), client: puts Windows and a 100 GB model in one small box, and gives up the socket for a second box. `no-socket-for-the-second`
- [Dell metro node](DellMetroNode.md), storage: stands between the servers and their storage, so that a whole array can be swapped at noon. `the-old-array-leaves-at-noon`
- [PowerScale SnapshotIQ](DellPowerScaleSnapshotIQ.md), resilience: keeps for a week whatever you delete, so clearing out a full cluster frees nothing today. `deleted-is-not-gone`
- [iDRAC Server Configuration Profile](DellServerConfigurationProfile.md), management: makes twenty servers alike with one file, and the same file empties a server that is already at work. `the-file-does-not-ask`
- [Dell SFP+ 10GBASE-T transceiver](DellTransceiver10GBaseT.md), network: gives a fibre switch a copper socket, with an arm a third as long as a real one. `thirty-metres-not-a-hundred`
- [Dell Pro P 43 Huddle Monitor (P4326QEB)](DellHuddleMonitorP4326QEB.md), client: shows the far end everyone at the table, and is only built to hear those within three metres. `larger-is-not-louder`
- [PowerEdge static rails](DellPowerEdgeStaticRails.md), server: carry the server in racks where no other rail fits, and never let it be opened there. `everything-fits-nothing-opens`
- [iDRAC System Lockdown Mode](DellIDRACLockdown.md), management: tells even the administrator no, so the next security update has to wait for somebody with the key. `the-lock-does-not-ask-why`
- [PowerMax data reduction](DellPowerMaxDataReduction.md), storage: leaves the busiest fifth of the data as it is, and packs what nobody has touched for a month a second time. `ten-terabytes-for-speed`
- [Data Domain Instant Access](DellDataDomainInstantAccess.md), resilience: starts lost machines straight out of the backup, and then they are living in the vault. `running-from-the-vault`
- [PowerScale F210](DellPowerScaleF210.md), storage: sets one box in three aside as insurance, and still only one when there are eight. `the-fourth-box-is-all-yours`
- [Dell Pro 7 13 2-in-1 (P703260)](DellPro13TwoInOne.md), client: asks on the day you buy it how much memory you will need in its last year. `open-and-nothing-to-add`
- [Dell QSA adapter](DellQSAAdapter.md), network: lets a small plug into a large port, and puts three quarters of the port to sleep. `one-lane-costs-four`
- [PowerScale SmartLock compliance mode](DellPowerScaleSmartLockCompliance.md), resilience: throws the cluster's master key away on the first day, and nobody can ever ask for it back. `the-key-is-in-the-ditch`
- [iDRAC Virtual Media](DellIDRACVirtualMedia.md), management: puts a disc into a server a thousand miles away, and then the server hangs on your laptop. `the-disc-is-on-the-kitchen-table`
- [Dell Long Life Cycle battery](DellLongLifeBattery.md), client: doesn't give a minute more on the first day, and two or three hours more in the third year. `same-size-other-years`
- [Dell Mixed Use SSD](DellMixedUseDrive.md), storage: shows you 640 gigabytes less, and lives two and a half times as long on them. `less-on-the-label`
- [PowerEdge TPM 2.0 module](DellTPMModule.md), resilience: binds itself for life to the first board it is plugged into, and when the board dies the server doesn't know itself. `a-repair-looks-like-a-theft`
- [iDRAC shared network port](DellIDRACSharedPort.md), management: saves one cable for each server, and goes quiet together with the server it is there to help. `the-same-door`
- [Dell Pro Plus Compact Keyboard (KB740)](DellCompactKeyboardKB740.md), client: types into any of three computers, and leaves it to you to know which. `hands-and-eyes-apart`
- [Dell Pro 5 Webcam 2K (WB526)](DellWebcamWB526.md), client: bows to show the paper on your desk, and can't see you while it does. `straight-but-not-sharper`
- [PowerVault ME5 automated tiering](DellME5AutoTiering.md), storage: carries what you use now to the fast discs, sixteen megabytes a second, and arrives the next morning. `fast-the-next-morning`
- [PowerEdge Fault Resilient Memory](DellFaultResilientMemory.md), server: keeps a second copy of the one program that would take all the others down with it. `the-house-not-the-guests`
- [PowerEdge cooling for third-party cards](DellForeignCardCooling.md), management: turns the fans up for a card it doesn't know, because it can't ask how warm the card is. `loud-because-unsure`
- [Dell Pro 3 Wired Speakerphone (SP325)](DellSpeakerphoneSP325.md), client: is never empty, and seats whoever has the laptop in the middle of the table. `change-seats`
- [PowerScale Small File Storage Efficiency](DellOneFSSmallFiles.md), storage: packs small files into one box, because alone each of them has to be stored three times. `nothing-smaller-more-room`
- [PowerEdge HBA465i](DellHBA465i.md), server: hands you the drives just as they are, and all the care for them as well. `the-same-nothing-is-now-right`
- [Dell Onsite Diagnosis](DellOnsiteDiagnosis.md), lifecycle: sends someone who looks before anybody knows what is broken, and so comes without the part. `nobody-has-to-kneel`
- [Dell Telecom Infrastructure Automation Suite](DellTelecomAutomationSuite.md), edge: puts every server back to the plan, the one included that somebody saved by hand last night. `mend-the-plan`
- [Alienware Pro Wireless Gaming Headset](DellAlienwareProHeadset.md), client: plays the game or the phone and never both, and is so good at silence that you don't hear the phone buzz. `one-door`
- [PowerScale SmartPools transfer limits](DellOneFSTransferLimits.md), storage: stops clearing up when the archive is nine tenths full, and leaves the old files where they are in the way. `stops-with-the-trolley-half-full`
- [Dell Controlled Turbo](DellControlledTurbo.md), server: takes away the processor's fastest moments, so that no moment is a slow one. `the-load-changes-and-the-clock-does-not`
- [PowerEdge chassis intrusion detection](DellChassisIntrusion.md), resilience: notices that the lid was opened even with the plug pulled out, as long as a coin cell is still alive. `the-plug-was-out`
- [PowerSwitch Uplink Failure Detection](DellUplinkFailureDetection.md), network: switches off healthy ports, because the way behind them is dead and the servers can't see it. `forty-lights-out-on-purpose`
- [Dell SafeShutter](DellSafeShutter.md), client: shuts the camera's eye by itself after each call, so that nobody has to remember it, and opens it by itself as well. `nobody-had-to-remember`
- [PERC Patrol Read](DellPERCPatrolRead.md), storage: reads every disk once a week from end to end, because a bad spot is harmless until the day another disk dies. `found-while-everyone-is-well`
- [PowerSwitch storm control](DellStormControl.md), network: lets the first thousand cries through each second and throws the rest away, without listening to who is crying. `the-cable-is-still-in`
- [PowerEdge matched power supplies](DellMatchedPowerSupplies.md), server: refuses the stronger one, because it isn't the same as the one beside it. `plugged-in-and-turned-off`
- [Dell Ownership Transfer](DellOwnershipTransfer.md), lifecycle: hands over the repair contract with the laptop, if somebody remembers whose laptop it was. `one-line-on-a-form`
- [Dell Premium Panel Exchange](DellPremiumPanelExchange.md), client: takes a monitor back for one bright dot, and leaves you with five dark ones. `one-lit-dot-goes-back`
- [PowerSwitch LACP fallback](DellLACPFallback.md), network: lets a server without an operating system in by one of its two cables, and chooses that cable only once. `one-door-chosen-once`
- [PowerScale access zones](DellPowerScaleAccessZones.md), storage: give two companies one storage cluster, because employee number 1001 works at both. `one-number-two-people`
- [PowerEdge Prepare to Remove](DellNVMePrepareToRemove.md), server: asks a fast drive to finish before you pull it, and needs a helper inside the operating system to do the asking. `blink-means-now`
- [Dell Extended Battery Service](DellExtendedBatteryService.md), lifecycle: replaces a worn battery once, and with that the cover is over, however long you paid for. `cover-ends-with-the-battery`
- [iDRAC inlet temperature history](DellIDRACHeatAllowance.md), management: gives a server 876 warm hours a year, and counts how many of them are used. `no-hour-was-forbidden`
- [PowerSwitch sFlow](DellSFlow.md), network: looks at one packet in 32,768, and that is enough to know who fills the line, but not who knocked. `one-in-32768-is-enough`
- [Dell ComfortView Plus](DellComfortViewPlus.md), client: takes almost a third off one blue and leaves the page white, and is judged by the mix and not by the amount. `the-blue-steps-aside`
- [PERC capacity expansion](DellPERCCapacityExpansion.md), storage: adds a disk to an array that is in use, and has to move everything on it to do so. `every-stripe-is-carried`
- [Data Domain low-bandwidth optimization](DellDataDomainLowBandwidth.md), resilience: halves what goes over a slow line, and makes a fast one slower. `send-only-the-word`
- [PowerVault ME5284](DellPowerVaultME5284.md), storage: keeps 84 drives in two drawers, and changing one means pulling out 42 that are still working. `forty-two-move-and-none-stop`
- [Precision 7960 Tower](DellPrecision7960Tower.md), client: keeps the project on drives that slide out of the front, so the work can be locked in a safe and the workstation left on the desk. `the-project-goes-in-the-safe`

**Left out after a check on 2026-12-30.** [Dell's list of network products](https://www.dell.com/en-us/lp/networking-warranty) gives an end of sale of 2023-12-29 for the PowerSwitch N3208PX-ON and of 2021-12-31 for the S4148U-ON. Dell's release notes call Open Server Manager end of life. [Dell's security-support article](https://www.dell.com/support/kbdoc/en-us/000208328) lists AppSync among products that can no longer be ordered. Three more are left out on the word of others, because Dell's own lifecycle list could not be opened: the PowerVault LTO-9 drive ([a distributor](https://www.arrow.com/globalecs/na/arrow-channel-advisor/dell-exits-lto-tape-market/) says that Dell stopped selling tape on 2025-05-01), the Connectrix MDS-9148V and the AX-4510c (lifecycle sites give ends of sale in June and July 2026). The same list gives 2023-12-29 for the N1108EP-ON and, by operating system, 2023 to 2025 for the N3248TE-ON; both twins were built before that was read, and both are still supported. The security-support article also names PowerPath, without a date and with security updates until 2027-07-31. Two of the next batch are left out too: the Networking MX5108n (end of sale 2026-07-30 in Dell's list, like the MX7116n, MX8116n and MX9116n) and Data Domain Smart Scale, which [Dell calls deprecated](https://www.dell.com/support/kbdoc/en-ie/000328634/ddmc-8-3-8-4-releases-do-not-allow-adding-dd-system-which-does-not-support-smart-scale-service-in-the-datacenter) from DDMC 8.6 on.

**The older specs, numbers 11 to 35,** were held against Dell's shop on 2026-12-30. Sixteen of the products are no longer in its lists of servers and storage: the PowerEdge R6515, R750xa, R750xs, R550, R450, R350, R840, T550, T350, XE9640, XE2420, XR12, XR4000, C6525 and C4140 and the PowerProtect DD3300. Dell publishes no end-of-sale dates for PowerEdge, so for the servers that is a reading of its lists and not its word. The PowerVault ML3 goes with the tape drives, and the MX9116n with the MX switches above. Three are still sold and would tell a story that a twin tells already: the R6625 (`DellPowerEdgeR6615`), the Unity XT 480 (`DellME5AutoTiering`) and the S5248F-ON (`DellPowerSwitchS5224F`). The MX760c rests on a pairing with a storage sled that no Dell page confirms.

Dell's list of network products also gives an end of sale of 2026-06-08 for the S5200-ON, S5400-ON, S3248T-ON, E3200, Z9432F-ON and Z9664F-ON with OS10, except to the American government and some large firms. The same switches with Enterprise SONiC have no such date, so their twins stand, and so do the twins of what OS10 does (`DellOS10ZeroTouch`, `DellLACPFallback`, `DellUplinkFailureDetection`, `DellStormControl`, `DellSFlow`). It gives 2023-12-30 for the N2200 series, which the older twin `DellPowerSwitchN2248PX` belongs to.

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
| 21 | [PowerEdge XE8545](DellPowerEdgeXE8545.md) | server | built | Runs the same GPU at 500 watts instead of 400, and the last hundred buy less than the first | `the-last-hundred-watts` |
| 22 | [PowerEdge XE9640](DellPowerEdgeXE9640.md) | server | proposed | Swaps tall heat sinks for cold plates and fits four GPUs in half the height, once there is water to feed it | `water-buys-back-the-height` |
| 23 | [PowerEdge XE2420](DellPowerEdgeXE2420.md) | edge | proposed | Does everything from its front, so it can stand in a cabinet with a wall behind it | `nothing-behind-it` |
| 24 | [PowerEdge XR12](DellPowerEdgeXR12.md) | edge | proposed | Can be ordered with its air going either way, and the heat is the same while the ports swap sides of it | `air-goes-either-way` |
| 25 | [PowerEdge XR4000](DellPowerEdgeXR4000.md) | edge | proposed | Keeps the third vote in the same box as the two servers that need it | `the-third-vote-is-in-the-box` |
| 26 | [PowerEdge C6525](DellPowerEdgeC6525.md) | server | proposed | Slows four servers down for a moment so that one power supply can carry them all | `four-share-one-supply` |
| 27 | [PowerEdge C4140](DellPowerEdgeC4140.md) | server | proposed | Joins four GPUs to its processors by one road or by four, and the cable plan decides which | `one-road-for-four` |
| 28 | [PowerEdge MX760c](DellPowerEdgeMX760c.md) | server | proposed | Uses drives that are in the sled next door | `drives-from-next-door` |
| 29 | [PowerSwitch MX9116n](DellPowerSwitchMX9116n.md) | network | proposed | Is the only switch in a row of ten chassis, because the others hold a part that does not switch | `a-switch-that-is-not-there` |
| 30 | [PowerVault ME5084](DellPowerVaultME5084.md) | storage | built as [ME5284](DellPowerVaultME5284.md) | Keeps 84 drives in two drawers, and changing one means pulling out 42 that are still working | `forty-two-move-and-none-stop` |
| 31 | [Unity XT 480](DellUnityXT480.md) | storage | proposed | Moves busy data to faster drives overnight, so today's speed is a bet on yesterday | `warm-data-climbs-at-night` |
| 32 | [PowerVault ML3](DellPowerVaultML3.md) | storage | proposed | Takes a minute or two to find the first byte and then reads faster than a disk | `the-wait-before-the-stream` |
| 33 | [PowerProtect DD3300](DellPowerProtectDD3300.md) | resilience | proposed | Sends a branch's nightly backup over a thin line by sending only what the other end has never seen | `only-what-is-new-travels` |
| 34 | [PowerSwitch S5248F-ON](DellPowerSwitchS5248F.md) | network | proposed | Offers its servers half as much again as it can carry away, and joining it to a partner makes that three to one | `three-to-one` |
| 35 | [Precision 7960 Tower](DellPrecision7960Tower.md) | client | built | Keeps the project on drives that slide out of the front, so the work can be locked in a safe and the workstation left on the desk | `the-project-goes-in-the-safe` |
| 36 | [PowerSwitch Z9864F-ON](DellPowerSwitchZ9864F.md) | network | built | Runs out of ports before it runs out of speed, so cutting every cage into eighths leaves 24 of 64 dark | `ports-run-out-first` |
| 37 | [PowerProtect Data Domain All-Flash Ready Node](DellPowerProtectDDReadyNode.md) | resilience | built | Comes in one size, so growing means a second one that stores again what the first already knows | `the-second-box-knows-nothing` |
| 38 | [Dell Pro 14 (PC14250)](DellPro14.md) | client | built | Holds its USB-C ports on with screws, so a broken port costs a small part and not a mainboard, which still has to come out to reach it | `three-screws-more-and-the-board-stays` |
| 39 | [Dell Pro 14 Portable Monitor (P1425)](DellPortableMonitorP1425.md) | client | built | Has no power of its own, so it lives on the laptop's battery or takes a cut of the charger | `the-screen-takes-its-cut` |
| 40 | [Dell Pro Smart Dock (SD25)](DellProSmartDock.md) | client | built | Has a Wi-Fi radio of its own, so a building full of docks can be updated while the laptops are at home | `updated-with-nobody-there` |
| 41 | [Latitude 7455](DellLatitude7455.md) | client | built | Runs programs written for another kind of processor by translating them as they go, and cannot do that for a driver | `no-translation-for-a-driver` |
| 42 | [Dell Pro Webcam (WB5023)](DellProWebcamWB5023.md) | client | built | Keeps you in the middle by cutting the picture smaller, and past 1.33 times zoom it has to make up the pixels it lost | `the-first-zoom-is-free` |
| 43 | [Disk Library for mainframe DLm8700](DellDiskLibraryDLm8700.md) | storage | built | Plays the part of a tape library so faithfully that a tape you have thrown away still takes up room | `thrown-away-and-still-there` |
| 44 | [Dell Pro P 55 4K Monitor (P5525QC)](DellConferenceMonitorP5525QC.md) | client | built | Carries the meeting room's computer in its own back and gives it power, so one mains lead feeds the room | `one-lead-to-the-wall` |
| 45 | [Dell Pro 24 All-in-One Plus (QB24250)](DellPro24AllInOnePlus.md) | client | built | Lends its screen to another computer at the press of a button, so the screen need not retire with the computer behind it | `one-press-and-it-is-yours` |
| 46 | [PowerSwitch SN5610](DellPowerSwitchSN5610.md) | network | built | Lends one jammed port far more than its share of the buffer, and takes it back when more ports jam | `one-tank-for-every-port` |
| 47 | [ObjectScale X560](DellObjectScaleX560.md) | storage | built | Holds a third more on the same disks when they stand in three places and not two | `a-third-place-makes-room` |
| 48 | [Precision 7875 Tower](DellPrecision7875Tower.md) | client | built | Gives its smallest processor every slot the largest one gets, so a machine built for cards need not pay for cores | `same-slots-eight-times-the-cores` |
| 49 | [PowerEdge R260](DellPowerEdgeR260.md) | server | built | Gave up ten centimetres of its length to fit a cabinet on the wall, and its big disks no longer slide out | `the-door-closes` |
| 50 | [Alienware 27 4K Dual-Resolution (AW2725QF)](DellAlienware27DualResolution.md) | client | built | Gives up three quarters of its picture to show it twice as often | `four-dots-act-as-one` |
| 51 | [Secured Component Verification](DellSecuredComponentVerification.md) | resilience | built | Proves the server that arrived is the one that left the factory, and cannot tell a thief from your own technician | `the-list-was-closed-at-the-factory` |
| 52 | [PowerEdge R4715](DellPowerEdgeR4715.md) | server | built | Does nine tenths of its best database work with three quarters of its cores | `the-last-eight-cores` |
| 53 | [UltraSharp 32 4K QD-OLED (U3226Q)](DellUltraSharp32QDOLED.md) | client | built | Checks its own colours at night with a meter that folds out of its frame | `checked-while-nobody-watched` |
| 54 | [Dell Pro Education 11 (PE11260)](DellProEducation11.md) | client | built | Changes a picked-apart keyboard with no more screws than it takes to open the case | `out-through-the-top` |
| 55 | [PowerVault MD2424](DellPowerVaultMD2424.md) | storage | built | Holds 24 drives for one server and no other, so when that server dies the data is whole and nobody can read it | `whole-and-out-of-reach` |
| 56 | [RecoverPoint for Virtual Machines](DellRecoverPointForVMs.md) | resilience | built | Winds a machine back to the minute before the mistake, and a busy day shortens how far back that goes | `the-minute-before` |
| 57 | [OpenManage Secure Enterprise Key Manager](DellSecureEnterpriseKeyManager.md) | resilience | built | Keeps the keys to a server's drives in another building, so a stolen server cannot be read, and neither can your own if the keys are out of reach when it starts | `nobody-answers-in-the-garage` |
| 58 | [Dell Pro Precision 9 T4](DellProPrecision9T4.md) | client | built | Runs a large model nearly three times as fast with a second graphics card, because only then does the model fit | `now-it-fits` |
| 59 | [Dell 32 Plus 4K QD-OLED (S3225QC)](DellS3225QC.md) | client | built | Aims its sound at one head and follows it, so the best seat moves with you and there is only one | `the-spot-follows-you` |
| 60 | [PowerSwitch SN5600D](DellPowerSwitchSN5600D.md) | network | built | Has no power supply of its own, so it is lighter and simpler, and goes dark with everything else on the same bar | `nothing-of-its-own` |
| 61 | [PowerPath](DellPowerPath.md) | storage | built | Benches a path that fails one time in a hundred, because a path that is nearly fine hurts more than a dead one | `nearly-fine-is-worse` |
| 62 | [PowerFlex for Public Cloud](DellPowerFlexPublicCloud.md) | platform | built | Keeps a third of its disks empty, so that every block can get its second copy back after a whole zone goes dark | `the-room-kept-for-the-bad-day` |
| 63 | [PowerSwitch N3208PX-ON](DellPowerSwitchN3208PX.md) | network | proposed | Can power two hungry devices by itself and all eight with two bricks beside it | `the-bricks-are-the-budget` |
| 64 | [Open Server Manager](DellOpenServerManager.md) | management | proposed | Can be swapped for iDRAC and back again, but only on a server that left the factory with the part for it | `chosen-on-the-order-form` |
| 65 | [Dell Pro 7-in-1 Travel Hub (DA326)](DellProTravelHubDA326.md) | client | built | Takes its own share of the charger first, so a 100 watt charger is an 85 watt one | `the-hub-eats-first` |
| 66 | [PowerEdge XR8610t](DellPowerEdgeXR8610t.md) | edge | built | Gives up two of three card slots so that twice as many servers fit in the box | `slots-traded-for-servers` |
| 67 | [Connectrix MP-7850B](DellConnectrixMP7850B.md) | network | built | Answers "may I send" on this side of the ocean, so a far write takes one journey and not two | `the-question-stays-home` |
| 68 | [AX-770 for Azure Local](DellAX770.md) | platform | built | Keeps running with one server gone and a drive dead in the other, and pays with three of every four terabytes | `the-last-copy-has-a-twin` |
| 69 | [NetWorker](DellNetWorker.md) | resilience | built | Runs the backup without carrying it, because each machine sends its own new data straight to the store | `carries-nothing-cannot-be-missed` |
| 70 | [Alienware 34 QD-OLED (AW3426DW)](DellAlienware34QDOLED.md) | client | built | Sets its red, green and blue side by side, so black letters lose their pink and green edges | `three-lamps-in-a-row` |
| 71 | [Dell Pro 5 Collaboration Keyboard (KB525C)](DellProKB525C.md) | client | built | Has four meeting keys that work only while another company's program listens, and for one of the two that ended on a date | `the-key-only-asks` |
| 72 | [Dell 86 4K Interactive Touch Monitor (P8624QT)](DellMonitorP8624QT.md) | client | built | Has pixels to spare for the whole class, and the last row still cannot read a worksheet | `the-letter-not-the-pixel` |
| 73 | [Integrated Rack Controller](DellIntegratedRackController.md) | management | built | Lets a leak drip for up to five minutes, so that the servers can be shut down before their water is cut off | `dry-floor-or-clean-stop` |
| 74 | [PowerProtect Data Manager](DellPowerProtectDataManager.md) | resilience | built | Copies a virtual machine without making it stand still, until an upgrade underneath takes that away | `copied-without-a-pause` |
| 75 | [Container Storage Modules](DellContainerStorageModules.md) | platform | built | Moves an application off a dead server only after asking the storage whether the server is really dead | `the-array-knows` |
| 76 | [PowerEdge R9815](DellPowerEdgeR9815.md) | server | built | Makes you choose between twice the memory and 1.6 times the speed, and the wrong one is the slower | `big-or-fast-never-both` |
| 77 | [PowerStore 1200T](DellPowerStore1200T.md) | storage | built | Keeps one volume in two sites at once, and has settled beforehand which site gives way | `who-gives-way` |
| 78 | [PowerProtect DD9410](DellPowerProtectDD9410.md) | resilience | built | Pays for a second controller that does nothing all year, so that a dead one costs ten minutes and not the night | `ten-minutes-not-the-night` |
| 79 | [Connectrix DS-8820B](DellConnectrixDS8820B.md) | network | built | Goes twice as fast with the newest optics, and those optics cannot talk to the oldest servers | `three-speeds-back-no-further` |
| 80 | [Dell Pro 5 Wired ANC Headset (WH527)](DellPro5HeadsetWH527.md) | client | built | Silences the fan it can predict and lets through the colleague it cannot | `the-gap-is-where-words-are` |
| 81 | [Connectrix DS-7730B](DellConnectrixDS7730B.md) | network | built | Puts two links into one hole, so that 128 fit where 112 would, and one pull takes out both | `two-links-one-hole` |
| 82 | [Dell Pro Active Pen (PN526)](DellProActivePenPN526.md) | client | built | Speaks five languages because every screen listens for only one | `one-pen-every-screen` |
| 83 | [XPS 16 Creator Edition](DellXPS16CreatorEdition.md) | client | built | Has one memory where other fast laptops have two, a gift at 128 GB and a squeeze at 32 | `one-memory-for-everybody` |
| 84 | [Live Optics](DellLiveOptics.md) | management | built | Adds up the same minute on every server, and asks for a quarter of what everybody's worst minutes add up to | `the-same-minute-everywhere` |
| 85 | [Dell AIOps Incident Management](DellAIOpsIncidentManagement.md) | management | built | Folds 1,700 messages into 3 tickets, and with a careless rule folds two troubles into one | `fewer-is-not-better` |
| 86 | [PowerEdge R8815](DellPowerEdgeR8815.md) | server | built | Holds 4.9 petabytes in one rack unit, so that one dead box is a day of copying | `one-lid-five-petabytes` |
| 87 | [Enterprise SONiC Distribution by Dell](DellEnterpriseSONiC.md) | network | built | Restarts one part of a switch while the traffic runs on, except for the two parts everything leans on | `the-chip-keeps-its-map` |
| 88 | [Dell AppSync](DellAppSync.md) | storage | proposed | Asks the database to hold still once, and makes all further copies from the copy | `hold-still-once` |
| 89 | [OpenManage Ansible Modules](DellOpenManageAnsible.md) | management | built | Ask for a state and not for a step, so that running it twice changes nothing | `twice-is-the-same-as-once` |
| 90 | [Alienware 25 560Hz QD-OLED (AW2527HX)](DellAlienware25QDOLED.md) | client | built | Makes the target a third wider by showing less of the world | `wider-target-narrower-world` |
| 91 | [PowerSwitch SN5400](DellPowerSwitchSN5400.md) | network | built | Keeps its cables full even with very small packets, where a switch of the same size runs out of breath | `the-other-number` |
| 92 | [Dell Pro Precision 9 T6](DellProPrecision9T6.md) | client | built | Has room for five graphics cards, and an ordinary wall outlet feeds three | `the-wall-counts-the-cards` |
| 93 | [PowerProtect Data Domain Virtual Edition](DellDataDomainVirtualEdition.md) | resilience | built | Is full when its index is full, with half of its cheap storage still empty | `the-list-is-full-first` |
| 94 | [OpenManage Enterprise Integration for VMware vCenter](DellOpenManageVMware.md) | management | built | Updates a whole cluster and stops no machine, if there is one server's worth of room to spare | `one-glass-at-a-time` |
| 95 | [Dell Optimizer](DellOptimizer.md) | client | built | Locks the laptop a minute after you leave, and sometimes when you have only turned your head | `no-face-is-not-gone` |
| 96 | [Networking MXG610s](DellNetworkingMXG610s.md) | network | proposed | Is a switch that says it is not one, so that sixty chassis fit into a network with 56 seats | `takes-no-seat` |
| 97 | [Dell Chromebook 11 (C1126M)](DellChromebook11.md) | client | built | Has its last day fixed before the first is sold, and buying late buys less | `the-clock-runs-in-the-box` |
| 98 | [Dell TechDirect](DellTechDirect.md) | management | built | Sends the spare part after three minutes of typing, and takes your word for what is broken | `three-minutes-if-you-know` |
| 99 | [Dell SafeData with Absolute](DellSafeDataAbsolute.md) | resilience | built | Grows back after the disk has been wiped, provided somebody has planted it | `the-seed-has-to-be-planted` |
| 100 | [PowerScale A3100](DellPowerScaleA3100.md) | storage | built | Lets you pull out four disks to change one, because no two of the four belong together | `one-of-each-colour` |
| 101 | [PowerCool eRDHx](DellPowerCoolERDHx.md) | facility | built | Lets a rack breathe its own warm air in a circle, and so gets by without cold water | `warm-water-is-enough` |
| 102 | [OpenManage Enterprise Power Manager](DellPowerManager.md) | management | built | Puts twenty servers behind a fuse made for thirteen, by promising each one less | `promise-less-fit-more` |
| 103 | [Dell Pro 5 Wired Fingerprint ESS Mouse (MS526C)](DellMouseMS526C.md) | client | built | Is let in where other plug-in fingerprint readers are turned away | `the-reader-shows-its-papers` |
| 104 | [PowerProtect Cloud Snapshot Manager](DellCloudSnapshotManager.md) | resilience | built | Protects machines that did not exist when the rule was written, and passes over one with a spelling mistake | `born-with-the-right-word` |
| 105 | [SmartFabric Storage Software](DellSmartFabricStorageSoftware.md) | network | built | Gives sixty servers one address to ask, and tells each only about the storage it may use | `ask-once-get-your-list` |
| 106 | [OpenManage Mobile](DellOpenManageMobile.md) | management | built | Talks to a server that is on no network yet, if you stand in front of it and press a button | `within-one-metre` |
| 107 | [Storage Resource Manager](DellStorageResourceManager.md) | storage | built | Asks both ends of the cable, and finds the storage that was given away and never used | `given-is-not-used` |
| 108 | [Dell Data Search Engine](DellDataSearchEngine.md) | platform | built | Searches in notes thirty times shorter than the originals, and then opens thirty originals to make sure | `thirty-from-the-cellar` |
| 109 | [APEX PC as a Service](DellPCaaS.md) | lifecycle | built | Takes the laptop back while somebody else still wants it | `back-while-it-is-wanted` |
| 110 | [Storage Direct Protection for PowerStore](DellStorageDirect.md) | resilience | built | Sends the nightly backup from the array straight to the vault, past the server that used to carry it | `no-porter` |
| 111 | [Dell Pro 24 Monitor (E2426H)](DellE2426H.md) | client | built | Has a socket on which the picture arrives without pixels, and must guess where each one begins | `where-a-pixel-begins` |
| 112 | [Dell Universal Dock D6000S](DellUniversalDockD6000S.md) | client | built | Gives any laptop three screens through a plain USB socket, by having the processor paint them | `only-what-moved` |
| 113 | [PowerSwitch S4148U-ON](DellPowerSwitchS4148U.md) | network | proposed | Has 24 sockets that can belong to either of two networks, and the choice costs a restart | `either-or-in-fours` |
| 114 | [Dell CloudLink](DellCloudLink.md) | resilience | built | Lets an encrypted machine start only if it asks from the right place | `asked-from-the-right-place` |
| 115 | [SupportAssist for Business PCs](DellSupportAssistBusiness.md) | management | built | Sends for the repairer while the laptop still works, and is sometimes wrong | `a-sign-is-not-a-certainty` |
| 116 | [Unisphere for PowerMax](DellUnispherePowerMax.md) | storage | built | Keeps its promise to one program by making another wait | `somebody-has-to-wait` |
| 117 | [XC Core XC770](DellXCCoreXC770.md) | server | built | Keeps a machine's data in the server where it runs, and lets it follow when the machine moves | `the-data-comes-after` |
| 118 | [Dell Repository Manager](DellRepositoryManager.md) | management | built | Packs a suitcase of updates for servers that may never go online | `only-what-fits` |
| 119 | [Dell 27 240Hz Monitor (SE2726HGS)](DellSE2726HGS.md) | client | built | Shows 240 pictures a second, and in one of its settings none of them is ever finished | `never-quite-there` |
| 120 | [Wyse Management Suite](DellWyseManagementSuite.md) | management | built | Lets six voices speak about every setting, and the last one wins | `nearest-voice-wins` |
| 121 | [Dell Pro Precision 5 16S (PW516260)](DellProPrecision516S.md) | client | built | Runs twice as long as its bigger sister on a smaller battery, because it leaves the hungry parts out | `the-smaller-battery-lasts` |
| 122 | [Dell Data Protection Advisor](DellDataProtectionAdvisor.md) | management | built | Finds the machines that no backup ever failed on, because no backup was ever asked | `no-failure-because-no-attempt` |
| 123 | [Dell Data Processing Engine](DellDataProcessingEngine.md) | platform | built | Keeps nineteen workers waiting for the one that got the big pile | `the-last-pile-sets-the-time` |
| 124 | [Dell Display and Peripheral Manager](DellDisplayPeripheralManager.md) | client | built | Passes your keyboard to the next computer over the network, and loses it when that computer has not started yet | `nobody-there-to-type` |
| 125 | [Alienware 500Hz Gaming Monitor (AW2524H)](DellAlienwareAW2524H.md) | client | proposed | Times the whole way from click to light, because both ends pass through it | `both-ends-in-one-hand` |
| 126 | [Dell Pro AI Studio](DellProAIStudio.md) | platform | built | Asks for a model by name and gets a different file on every kind of laptop | `one-name-three-files` |
| 127 | [PowerProtect Backup Services](DellPowerProtectBackupServices.md) | resilience | built | Keeps a mailbox alive after the company has stopped paying for it | `day-thirty-one` |
| 128 | [PowerScale PA110](DellPowerScalePA110.md) | storage | built | Joins a storage cluster without bringing a single drive, and helps only with what has been asked for before | `nothing-underneath` |
| 129 | [Dell 280W USB-C GaN Adapter](DellUSBCAdapter280W.md) | client | built | Has forty watts more than its plug is allowed to promise, and only its own laptops ask for them | `forty-watts-off-the-book` |
| 130 | [Dell Edge Gateway 3200](DellEdgeGateway3200.md) | edge | proposed | Restarts itself when it stops showing a sign of life, and can't tell a sign of life from work | `nobody-pressed-the-button` |
| 131 | [PowerVault LTO-9 Tape Drive](DellPowerVaultLTO9.md) | storage | proposed | Has to get to know every new cartridge, for up to two hours, before it writes the first byte | `the-new-tape-takes-the-night` |
| 132 | [Connectrix MDS-9148V](DellConnectrixMDS9148V.md) | network | proposed | Reads the envelope of every request that passes, and can say whose fault the waiting is without asking anyone | `found-by-subtracting` |
| 133 | [Dell Command Secure BIOS Configuration](DellCommandSecureBIOS.md) | management | built | Changes a thousand PCs below Windows, and none of them holds anything worth stealing | `the-found-letter-opens-nothing` |
| 134 | [AX-4510c for Azure Local](DellAX4510c.md) | edge | proposed | Runs where there is no internet, and after thirty days without it stops accepting anything new | `the-fifth-chair-is-roped-off` |
| 135 | [PowerEdge XE9785](DellPowerEdgeXE9785.md) | server | built | Stands ten units tall so that air can cool it, and leaves half the rack empty because the power has run out | `room-but-no-power` |
| 136 | [Dell Avamar](DellAvamar.md) | resilience | built | Backs up everything every night and sends almost nothing, and has to send all of it when you want it back | `do-you-know-this-one` |
| 137 | [PowerSwitch N1108EP-ON](DellPowerSwitchN1108EP.md) | network | built | Has no power cord if you like, lives off the switch above it, and feeds others with what is left | `fed-and-feeding` |
| 138 | [Dell Trusted Update Experience](DellTrustedUpdateExperience.md) | management | built | Holds a finished repair back until the second Tuesday, so that it comes together with all the others | `twelve-parcels-one-restart` |
| 139 | [Virtual Storage Integrator](DellVirtualStorageIntegrator.md) | storage | built | Tells the storage array what VMware has thrown away, and can't know what Windows has | `two-books-one-shelf` |
| 140 | [Latitude 7350 Detachable](DellLatitude7350Detachable.md) | client | built | Is quicker standing on a table than in your hands, with the same chip and the same work | `two-hands-cost-a-third` |
| 141 | [ProSupport for Infrastructure](DellProSupportInfrastructure.md) | management | built | Starts its four hours when the talking ends, so the talking is the part you can shorten | `the-clock-waits-for-the-talk` |
| 142 | [Dell Data Orchestration Engine](DellDataOrchestrationEngine.md) | platform | built | Asks people only about what it is unsure of, and so never hears where it is surely wrong | `sure-and-wrong-goes-to-nobody` |
| 143 | [Dell Pro 24 Plus Touch Monitor (P2424HT)](DellMonitorP2424HT.md) | client | built | Takes the picture in by one cable and sends your finger out by another, which may end at a different computer | `one-way-out` |
| 144 | [Connectrix MDS-9396V](DellConnectrixMDS9396V.md) | network | built | Divides one box into networks that never meet, and moves a port to the other side without anyone touching a cable | `the-border-is-a-number` |
| 145 | [Keep Your Hard Drive](DellKeepYourHardDrive.md) | lifecycle | built | Leaves the broken drive with you, because it can't be wiped any more and mustn't be smashed | `cannot-wipe-must-not-smash` |
| 146 | [PowerSwitch S4348T-ON](DellPowerSwitchS4348T.md) | network | built | Keeps the copper that is already in the walls, and pays for it in watts at every plug | `no-hole-drilled` |
| 147 | [SupportAssist OS Recovery with BIOSConnect](DellSupportAssistOSRecovery.md) | resilience | built | Repairs a PC from a room on its own drive, and sends for itself when that room is gone too | `the-toolbox-was-in-the-same-house` |
| 148 | [InsightIQ](DellInsightIQ.md) | storage | built | Remembers for years how high the peak was, and forgets after a day how long it lasted | `how-high-but-not-how-long` |
| 149 | [Dell Enterprise Hub](DellEnterpriseHub.md) | platform | built | Counts only the answers that come in time, so a server that lets five hundred people in serves far fewer | `late-does-not-count` |
| 150 | [Dell Pro 24 Plus 16:10 Monitor (P2425E)](DellMonitorP2425E.md) | client | built | Gives a page 120 lines more, and gives a film two black bars | `menus-pay-once` |
| 151 | [OpenManage Integration with ServiceNow](DellOpenManageServiceNow.md) | management | built | Keeps one fault from living in three lists that don't agree | `three-boards-one-word` |
| 152 | [PowerVault RD1000](DellPowerVaultRD1000.md) | storage | proposed | Holds a copy that is newest while it is plugged in, and safe only when it isn't | `newest-or-safe` |
| 153 | [PowerSwitch N3248TE-ON](DellPowerSwitchN3248TE.md) | network | built | Joins up to twelve switches into one with a single name, and needs a last cable back to the first so that they stay one | `the-cable-that-seems-to-do-nothing` |
| 154 | [Dell Integrated Rack 5000](DellIntegratedRack5000.md) | facility | built | Keeps the width that all your other servers have, and pays for it in height and in waiting for the newest chips | `nothing-left-that-does-not-fit` |
| 155 | [Alienware Pro Wireless Gaming Keyboard](DellAlienwareProKeyboard.md) | client | built | Spends nine tenths of its battery on being looked at, and one tenth on what you type | `the-wide-pipe-is-the-light` |
| 156 | [PowerEdge XE7100](DellPowerEdgeXE7100.md) | server | built | Puts 800 disks into one rack, and then the rack may stand where it is but not be rolled anywhere | `the-seventh-one-stays-for-good` |
| 157 | [SmartFabric Services](DellSmartFabricServices.md) | network | built | Does 99 of 100 network settings by itself, and in return takes away the keyboard for the last one | `nothing-typed-today` |
| 158 | [Logistics Online Inventory Solution](DellLogisticsOnlineInventory.md) | management | built | Puts the spare part on your own shelf, so you do the waiting after the repair and not before | `the-van-drives-to-the-cupboard` |
| 159 | [Dell SafeSupply Chain](DellSafeSupplyChain.md) | lifecycle | built | Seals the box so that you can see it was opened, and leaves the looking to you | `one-seal-inside-the-other` |
| 160 | [Dell Pro 7 Conferencing Soundbar (SB725)](DellSoundbarSB725.md) | client | built | Keeps the office out of your call, and doesn't keep your call out of the office | `one-guard-two-doors` |
| 161 | [PowerEdge Cable Management Arm](DellCableManagementArm.md) | server | built | Lets a running server be pulled out and opened with its cables on, and then stands in the way of everything behind it | `open-and-still-running` |
| 162 | [Dell Lifecycle Controller](DellLifecycleController.md) | management | built | Makes a new part behave like the dead one, and to do so makes it older | `the-new-one-turns-old` |
| 163 | [Dell Connected Provisioning](DellConnectedProvisioning.md) | lifecycle | built | Loads a company's programs in the factory, and then the laptop mustn't lie on a shelf for half a year | `seven-gigabytes-before-the-door` |
| 164 | [PowerScale CloudPools](DellPowerScaleCloudPools.md) | storage | built | Sends old files to the cloud and leaves a slip that still looks like the file when the cloud is gone | `gone-and-still-listed` |
| 165 | [UltraSharp 32 8K Monitor UP3218K](DellUltraSharpUP3218K.md) | client | proposed | Gets its picture in two halves by two cables, and now and then wakes up with only one of them | `each-cable-its-half` |
| 166 | [PowerSwitch S5296F-ON](DellPowerSwitchS5296F.md) | network | built | Serves two racks from one box, and so one restart silences both | `the-neighbour-goes-dark-too` |
| 167 | [Dell Incident Recovery Retainer](DellIncidentRecoveryRetainer.md) | resilience | built | Hires the fire brigade before the fire, and after a quiet year the hours are gone | `nobody-had-to-be-found` |
| 168 | [Dell Accidental Damage Service](DellAccidentalDamage.md) | lifecycle | built | Forgives one mishap a year, and doesn't let you save them up | `four-left-and-none-for-today` |
| 169 | [PowerScale SmartQuotas](DellPowerScaleSmartQuotas.md) | storage | built | Promises 500 terabytes out of 200, and can be full while nobody has taken too much | `full-with-nobody-over` |
| 170 | [Dell Peak Shift](DellPeakShift.md) | client | built | Takes a plugged-in laptop off the mains in the dearest hours, and hands it back half empty | `plugged-in-and-not-drawing` |
| 171 | [PowerSwitch E3224F-ON](DellPowerSwitchE3224F.md) | network | built | Reaches the gatehouse that copper can't, and brings it no electricity | `a-line-and-no-light` |
| 172 | [PowerEdge System Erase](DellSystemErase.md) | lifecycle | built | Empties ninety terabytes in seconds by forgetting a key, and nobody can change their mind | `the-letters-stay-and-the-key-goes` |
| 173 | [PowerScale SmartConnect](DellPowerScaleSmartConnect.md) | storage | built | Sends every caller to a different door under one name, and four nodes need twelve doors to fail gently | `three-ways-and-not-one` |
| 174 | [Dell Pro Premium Mouse MS900](DellPremiumMouseMS900.md) | client | proposed | Finds its way on a glass table by what is lying on it | `stars-in-the-glass` |
| 175 | [Alienware 32 4K 165Hz OLED Monitor (AW3226Q)](DellAlienwareAW3226Q.md) | client | built | Leaves out the pictures that the graphics card wouldn't have drawn anyway | `the-same-forty-on-both` |
| 176 | [Dell Pro 17 Monitor (E1715S)](DellMonitorE1715S.md) | client | proposed | Is still nearly square, because the program it shows will never be rewritten | `both-columns-say-yes` |
| 177 | [Dell Pro Slim Plus XE5](DellProSlimPlusXE5.md) | lifecycle | built | Stays the same for five years, so that others have to test only once | `nothing-happened-and-that-was-it` |
| 178 | [Virtual Edge Platform 1400](DellVirtualEdgePlatform1400.md) | edge | built | Becomes a router or a firewall by loading a program, and has sixteen cores for all of them together | `it-came-through-the-cable` |
| 179 | [SRDF/A for PowerMax](DellSRDFAsynchronous.md) | resilience | built | Throws away half a parcel, so that the far copy is a little old and never torn | `half-a-parcel-in-the-bin` |
| 180 | [PowerEdge 4820 Rack Enclosure](DellPowerEdge4820Rack.md) | facility | proposed | Holds six servers more, and doesn't get through the door standing up | `everything-out-again` |
| 181 | [PowerEdge Smart Flow](DellPowerEdgeSmartFlow.md) | server | built | Gives up the two best drive bays so that its processors can breathe | `the-gap-is-the-part` |
| 182 | [Dell FPM185 rack console](DellRackConsoleFPM185.md) | management | built | Is the only screen for sixteen servers, and shows one of them | `one-at-a-time` |
| 183 | [Data Domain Cloud Tier](DellDataDomainCloudTier.md) | resilience | built | Sends sixty terabytes of old backups to the cloud and gets fifteen back at home | `sixty-up-fifteen-free` |
| 184 | [Dell 100GbE to 4x25GbE breakout cable](DellBreakoutCable100To25.md) | network | built | Joins four servers to one port, and to one plug that must not be pulled | `one-plug-four-servers` |
| 185 | [Dell Rugged Control Center](DellRuggedControlCenter.md) | client | built | Makes a laptop vanish with one key, but only as far as someone ticked the list beforehand | `the-list-not-the-key` |
| 186 | [Data Domain Retention Lock](DellDataDomainRetentionLock.md) | resilience | built | Keeps a backup even from its owner, so a box locked full can only wait | `nobody-means-nobody` |
| 187 | [PowerStore 500T](DellPowerStore500T.md) | storage | built | Gives all 25 of its slots to data, because it keeps the newest writes in memory and on a battery | `all-twenty-five` |
| 188 | [PERC S160](DellPERCS160.md) | server | built | Is a RAID controller without a controller, and has to wait for the drives because it cannot remember | `never-believes-more-than-is-true` |
| 189 | [Dell Management Portal](DellManagementPortal.md) | management | built | Gives every PC a password of its own, and puts all of them into one list | `one-leak-one-pc` |
| 190 | [Dell Pro 3 Smartcard Keyboard (KB813)](DellProSmartcardKeyboardKB813.md) | client | built | Locks the PC when its owner takes the badge along, once somebody has told Windows to | `the-door-does-the-reminding` |
| 191 | [PowerScale SyncIQ](DellPowerScaleSyncIQ.md) | storage | built | Copies a folder to another town so faithfully that it copies the mistakes too | `it-copies-the-deleting-too` |
| 192 | [zDP for PowerMax](DellMainframeZDP.md) | resilience | built | Takes a picture of a mainframe's disks every few minutes, and the closer together the pictures, the sooner the oldest is forgotten | `half-the-gap-half-the-past` |
| 193 | [Dell 100GbE SR1.2 transceiver](DellTransceiver100GSR12.md) | network | built | Sends light both ways through each fibre, so the glass already in the building carries six links and not one | `six-links-in-the-same-glass` |
| 194 | [Dell Data Destruction service](DellDataDestruction.md) | lifecycle | built | Gives a list of every drive it shredded, and can't know of the one that nobody brought | `the-three-nobody-brought` |
| 195 | [Dell Client Device Manager](DellClientDeviceManager.md) | management | built | Lets a few PCs meet a new update first, so that a bad one breaks six and not a hundred and twenty | `six-and-not-a-hundred-and-twenty` |
| 196 | [Dell Migrate](DellMigrate.md) | lifecycle | built | Carries your files to the new PC and leaves every program behind, which matters most on the day the old PC is wiped | `everything-moved-nothing-runs` |
| 197 | [Dell Image Assist](DellImageAssist.md) | management | built | Builds one Windows for twenty kinds of PC by leaving the drivers out, and trusts the factory to put them in | `fits-everywhere-because-it-lacks-something` |
| 198 | [Data Domain Smart Scale](DellDataDomainSmartScale.md) | resilience | proposed | Gives several backup boxes one name, so that a full one can be emptied while nobody has to be told | `moved-and-nobody-told` |
| 199 | [SmartFabric OS10 Zero-Touch Deployment](DellOS10ZeroTouch.md) | network | built | Lets forty switches set themselves up by doing what the first answer on the network tells them | `nobody-was-there` |
| 200 | [Dell Pro Rugged 10 Tablet](DellProRugged10Tablet.md) | client | built | Has one hole for four kinds of plug, so what it can do outdoors is decided on the order form | `the-rain-closes-the-other-holes` |
| 201 | [Dell Creator Edition Desktop](DellCreatorEditionDesktop.md) | client | built | Puts Windows and a 100 GB model in one small box, and gives up the socket for a second box | `no-socket-for-the-second` |
| 202 | [Dell metro node](DellMetroNode.md) | storage | built | Stands between the servers and their storage, so that a whole array can be swapped at noon | `the-old-array-leaves-at-noon` |
| 203 | [PowerScale SnapshotIQ](DellPowerScaleSnapshotIQ.md) | resilience | built | Keeps for a week whatever you delete, so clearing out a full cluster frees nothing today | `deleted-is-not-gone` |
| 204 | [iDRAC Server Configuration Profile](DellServerConfigurationProfile.md) | management | built | Makes twenty servers alike with one file, and the same file empties a server that is already at work | `the-file-does-not-ask` |
| 205 | [Dell SFP+ 10GBASE-T transceiver](DellTransceiver10GBaseT.md) | network | built | Gives a fibre switch a copper socket, with an arm a third as long as a real one | `thirty-metres-not-a-hundred` |
| 206 | [Dell Pro P 43 Huddle Monitor (P4326QEB)](DellHuddleMonitorP4326QEB.md) | client | built | Shows the far end everyone at the table, and is only built to hear those within three metres | `larger-is-not-louder` |
| 207 | [PowerEdge static rails](DellPowerEdgeStaticRails.md) | server | built | Carry the server in racks where no other rail fits, and never let it be opened there | `everything-fits-nothing-opens` |
| 208 | [iDRAC System Lockdown Mode](DellIDRACLockdown.md) | management | built | Tells even the administrator no, so the next security update has to wait for somebody with the key | `the-lock-does-not-ask-why` |
| 209 | [PowerMax data reduction](DellPowerMaxDataReduction.md) | storage | built | Leaves the busiest fifth of the data as it is, and packs what nobody has touched for a month a second time | `ten-terabytes-for-speed` |
| 210 | [Data Domain Instant Access](DellDataDomainInstantAccess.md) | resilience | built | Starts lost machines straight out of the backup, and then they are living in the vault | `running-from-the-vault` |
| 211 | [PowerScale F210](DellPowerScaleF210.md) | storage | built | Sets one box in three aside as insurance, and still only one when there are eight | `the-fourth-box-is-all-yours` |
| 212 | [Dell Pro 7 13 2-in-1 (P703260)](DellPro13TwoInOne.md) | client | built | Asks on the day you buy it how much memory you will need in its last year | `open-and-nothing-to-add` |
| 213 | [Dell QSA adapter](DellQSAAdapter.md) | network | built | Lets a small plug into a large port, and puts three quarters of the port to sleep | `one-lane-costs-four` |
| 214 | [PowerScale SmartLock compliance mode](DellPowerScaleSmartLockCompliance.md) | resilience | built | Throws the cluster's master key away on the first day, and nobody can ever ask for it back | `the-key-is-in-the-ditch` |
| 215 | [iDRAC Virtual Media](DellIDRACVirtualMedia.md) | management | built | Puts a disc into a server a thousand miles away, and then the server hangs on your laptop | `the-disc-is-on-the-kitchen-table` |
| 216 | [Dell Long Life Cycle battery](DellLongLifeBattery.md) | client | built | Doesn't give a minute more on the first day, and two or three hours more in the third year | `same-size-other-years` |
| 217 | [Dell Mixed Use SSD](DellMixedUseDrive.md) | storage | built | Shows you 640 gigabytes less, and lives two and a half times as long on them | `less-on-the-label` |
| 218 | [PowerEdge TPM 2.0 module](DellTPMModule.md) | resilience | built | Binds itself for life to the first board it is plugged into, and when the board dies the server doesn't know itself | `a-repair-looks-like-a-theft` |
| 219 | [iDRAC shared network port](DellIDRACSharedPort.md) | management | built | Saves one cable for each server, and goes quiet together with the server it is there to help | `the-same-door` |
| 220 | [Dell Pro Plus Compact Keyboard (KB740)](DellCompactKeyboardKB740.md) | client | built | Types into any of three computers, and leaves it to you to know which | `hands-and-eyes-apart` |
| 221 | [Dell Pro 5 Webcam 2K (WB526)](DellWebcamWB526.md) | client | built | Bows to show the paper on your desk, and can't see you while it does | `straight-but-not-sharper` |
| 222 | [Networking MX5108n](DellNetworkingMX5108n.md) | network | proposed | Has one port for each of the eight servers in its chassis, and none for the ninth | `eight-and-not-nine` |
| 223 | [PowerVault ME5 automated tiering](DellME5AutoTiering.md) | storage | built | Carries what you use now to the fast discs, sixteen megabytes a second, and arrives the next morning | `fast-the-next-morning` |
| 224 | [PowerEdge Fault Resilient Memory](DellFaultResilientMemory.md) | server | built | Keeps a second copy of the one program that would take all the others down with it | `the-house-not-the-guests` |
| 225 | [PowerEdge cooling for third-party cards](DellForeignCardCooling.md) | management | built | Turns the fans up for a card it doesn't know, because it can't ask how warm the card is | `loud-because-unsure` |
| 226 | [Dell Pro 3 Wired Speakerphone (SP325)](DellSpeakerphoneSP325.md) | client | built | Is never empty, and seats whoever has the laptop in the middle of the table | `change-seats` |
| 227 | [PowerScale Small File Storage Efficiency](DellOneFSSmallFiles.md) | storage | built | Packs small files into one box, because alone each of them has to be stored three times | `nothing-smaller-more-room` |
| 228 | [PowerEdge HBA465i](DellHBA465i.md) | server | built | Hands you the drives just as they are, and all the care for them as well | `the-same-nothing-is-now-right` |
| 229 | [Dell Onsite Diagnosis](DellOnsiteDiagnosis.md) | lifecycle | built | Sends someone who looks before anybody knows what is broken, and so comes without the part | `nobody-has-to-kneel` |
| 230 | [Dell Telecom Infrastructure Automation Suite](DellTelecomAutomationSuite.md) | edge | built | Puts every server back to the plan, the one included that somebody saved by hand last night | `mend-the-plan` |
| 231 | [Alienware Pro Wireless Gaming Headset](DellAlienwareProHeadset.md) | client | built | Plays the game or the phone and never both, and is so good at silence that you don't hear the phone buzz | `one-door` |
| 232 | [PowerScale SmartPools transfer limits](DellOneFSTransferLimits.md) | storage | built | Stops clearing up when the archive is nine tenths full, and leaves the old files where they are in the way | `stops-with-the-trolley-half-full` |
| 233 | [Dell Controlled Turbo](DellControlledTurbo.md) | server | built | Takes away the processor's fastest moments, so that no moment is a slow one | `the-load-changes-and-the-clock-does-not` |
| 234 | [PowerEdge chassis intrusion detection](DellChassisIntrusion.md) | resilience | built | Notices that the lid was opened even with the plug pulled out, as long as a coin cell is still alive | `the-plug-was-out` |
| 235 | [PowerSwitch Uplink Failure Detection](DellUplinkFailureDetection.md) | network | built | Switches off healthy ports, because the way behind them is dead and the servers can't see it | `forty-lights-out-on-purpose` |
| 236 | [Dell SafeShutter](DellSafeShutter.md) | client | built | Shuts the camera's eye by itself after each call, so that nobody has to remember it, and opens it by itself as well | `nobody-had-to-remember` |
| 237 | [PERC Patrol Read](DellPERCPatrolRead.md) | storage | built | Reads every disk once a week from end to end, because a bad spot is harmless until the day another disk dies | `found-while-everyone-is-well` |
| 238 | [PowerSwitch storm control](DellStormControl.md) | network | built | Lets the first thousand cries through each second and throws the rest away, without listening to who is crying | `the-cable-is-still-in` |
| 239 | [PowerEdge matched power supplies](DellMatchedPowerSupplies.md) | server | built | Refuses the stronger one, because it isn't the same as the one beside it | `plugged-in-and-turned-off` |
| 240 | [Dell Ownership Transfer](DellOwnershipTransfer.md) | lifecycle | built | Hands over the repair contract with the laptop, if somebody remembers whose laptop it was | `one-line-on-a-form` |
| 241 | [Dell Premium Panel Exchange](DellPremiumPanelExchange.md) | client | built | Takes a monitor back for one bright dot, and leaves you with five dark ones | `one-lit-dot-goes-back` |
| 242 | [PowerSwitch LACP fallback](DellLACPFallback.md) | network | built | Lets a server without an operating system in by one of its two cables, and chooses that cable only once | `one-door-chosen-once` |
| 243 | [PowerScale access zones](DellPowerScaleAccessZones.md) | storage | built | Give two companies one storage cluster, because employee number 1001 works at both | `one-number-two-people` |
| 244 | [PowerEdge Prepare to Remove](DellNVMePrepareToRemove.md) | server | built | Asks a fast drive to finish before you pull it, and needs a helper inside the operating system to do the asking | `blink-means-now` |
| 245 | [Dell Extended Battery Service](DellExtendedBatteryService.md) | lifecycle | built | Replaces a worn battery once, and with that the cover is over, however long you paid for | `cover-ends-with-the-battery` |
| 246 | [iDRAC inlet temperature history](DellIDRACHeatAllowance.md) | management | built | Gives a server 876 warm hours a year, and counts how many of them are used | `no-hour-was-forbidden` |
| 247 | [PowerSwitch sFlow](DellSFlow.md) | network | built | Looks at one packet in 32,768, and that is enough to know who fills the line, but not who knocked | `one-in-32768-is-enough` |
| 248 | [Dell ComfortView Plus](DellComfortViewPlus.md) | client | built | Takes almost a third off one blue and leaves the page white, and is judged by the mix and not by the amount | `the-blue-steps-aside` |
| 249 | [PERC capacity expansion](DellPERCCapacityExpansion.md) | storage | built | Adds a disk to an array that is in use, and has to move everything on it to do so | `every-stripe-is-carried` |
| 250 | [Data Domain low-bandwidth optimization](DellDataDomainLowBandwidth.md) | resilience | built | Halves what goes over a slow line, and makes a fast one slower | `send-only-the-word` |
| 251 | [PERC Replace Member](DellPERCReplaceMember.md) | server | proposed | Copies a disk while it is still alive, so the array never stands without protection | `copied-while-it-still-lives` |
| 252 | [PowerSwitch port security](DellPortSecurity.md) | network | proposed | Lets each socket know one device, and can't tell that device from another that uses its name | `a-badge-is-not-a-face` |
| 253 | [PowerStore import](DellPowerStoreImport.md) | storage | proposed | Moves a volume while it is being used, and keeps the old one up to date so that you can still turn back | `the-old-one-still-counts` |
| 254 | [Dell Auto On Time](DellAutoOnTime.md) | client | proposed | Starts the computers before anybody comes, and knows neither holidays nor how to turn them off | `it-only-knows-how-to-wake` |
| 255 | [iDRAC Automatic Certificate Enrollment](DellIDRACCertificateEnrollment.md) | management | proposed | Renews the identity papers of a thousand servers, until the office that issues them is closed | `nobody-renews-anything` |
| 256 | [iDRAC video capture](DellIDRACVideoCapture.md) | management | proposed | Films the last three starts and the last crash, and keeps the starts only in its own short memory | `the-line-nobody-saw` |
| 257 | [PowerSwitch 802.1X](DellPortSignIn.md) | network | proposed | Asks each device who it is before it may say anything else, and waits 90 seconds for printers that can't answer | `the-printer-says-nothing` |
| 258 | [PowerStore volume group](DellPowerStoreVolumeGroup.md) | resilience | proposed | Takes the picture of five volumes in the same instant, because five good pictures don't make a good one | `one-shutter-for-five` |
| 259 | [OneFS writable snapshots](DellOneFSWritableSnapshots.md) | storage | proposed | Give ten testers ten terabytes each out of the same ten, and hold on to the old state until the last has gone | `a-whole-library-and-three-sheets` |
| 260 | [Dell USB-C hub monitor](DellMonitorOffCharging.md) | client | proposed | Goes dark when you turn it off, and goes on feeding the laptop all night | `dark-is-not-off` |
| 261 | [PowerStore Write Protect Mode](DellPowerStoreWriteProtect.md) | storage | proposed | Stops every write when the last space is gone, and needs a little space before it can win any back | `the-last-write-stops-them-all` |
| 262 | [PowerSwitch DHCP snooping](DellDHCPSnooping.md) | network | proposed | Believes an address only if it comes through the right door, and so can lock out the real office that gives them | `trust-the-door-not-the-voice` |
| 263 | [PowerEdge drive blank](DellDriveBlank.md) | server | proposed | Closes an empty slot with a piece of plastic, because air takes the easy way and forgets the drives | `a-part-for-what-is-missing` |
| 264 | [Data Domain encryption](DellDataDomainEncryption.md) | resilience | proposed | Locks what comes in from now on, and leaves the old backups open until somebody sends the cleaners round | `on-means-from-now-on` |
| 265 | [Dell Wireless Radio Control](DellWirelessRadioControl.md) | client | proposed | Turns off the Wi-Fi as soon as a cable is in, and doesn't ask whether the cable leads anywhere | `never-in-two-networks` |
| 266 | [PERC fast initialization](DellPERCInitialization.md) | storage | proposed | Hands over a new array after a minute, and goes on making it for days while you use it | `open-before-it-is-done` |
| 267 | [PowerSwitch port mirroring](DellPortMirroring.md) | network | proposed | Copies a line into a port of the same speed, and a line is two lines | `two-lanes-up-one-ramp` |
| 268 | [OneFS SMB encryption](DellOneFSSMBEncryption.md) | resilience | proposed | Seals the line for every computer that can, and then has to say what becomes of the ones that can't | `the-lamp-is-green-and-eight-are-open` |
| 269 | [Dell BIOS update](DellBIOSUpdateBitLocker.md) | client | proposed | Opens as usual or stops at a 48-digit number, depending on who delivered it | `nobody-told-the-lock` |
| 270 | [Dell cable lock](DellCableLock.md) | client | proposed | Holds the laptop and falls out of the monitor, because the two slots aren't the same | `as-many-locks-as-things` |
| 271 | [PowerEdge NIC partitioning](DellNICPartitioning.md) | server | proposed | Shares out what a server sends, and has no say in what it is sent | `no-gate-on-the-way-in` |
| 272 | [PowerSwitch MTU](DellSwitchMTU.md) | network | proposed | Lets every small packet through and drops the big ones without a word, at the one switch that nobody set | `the-ping-works-and-the-file-does-not` |
| 273 | [OneFS SmartFlash](DellOneFSSmartFlash.md) | storage | proposed | Remembers what the memory has just forgotten, so on its first day it knows nothing | `empty-on-the-first-day` |
| 274 | [Dell Wake-on-LAN](DellWakeOnLAN.md) | client | proposed | Calls a sleeping computer over the network, and the setting that lets it sleep best also puts its ear to sleep | `told-to-listen-and-deaf` |
| 275 | [Dell desktop dust filter](DellDesktopDustFilter.md) | client | proposed | Reminds you by the calendar and not by the dust, even if there is no filter | `the-same-day-for-everyone` |
| 276 | [Dell USB PowerShare](DellUSBPowerShare.md) | client | proposed | Feeds your phone from a sleeping laptop, and stops at a line so that something is left for itself | `enough-is-left-for-me` |
| 277 | [PowerSwitch spanning tree](DellSpanningTree.md) | network | proposed | Holds a good cable back on purpose, so that the ring isn't a ring | `whole-lit-and-empty` |
| 278 | [OneFS SmartDedupe](DellOneFSSmartDedupe.md) | storage | proposed | Finds the doubles long after they were written, so the space comes back weeks later or not at all | `back-after-twenty-five-nights` |
| 279 | [PowerEdge power-loss throttle](DellPowerLossThrottle.md) | server | proposed | Brakes the processors the moment a cord is out, and with an early firmware went on braking when it was back in | `both-lights-green-and-the-brake-is-on` |
| 280 | [Dell Dynamic Backlight Control](DellDynamicBacklightControl.md) | client | proposed | Turns down the lamp behind a dark picture and opens the picture wider, so that nobody should notice | `same-picture-half-the-lamp` |
| 281 | [PowerEdge coin cell](DellCoinCell.md) | server | proposed | Keeps the clock while the plugs are out, and since a firmware update an empty one is a note in a log and no longer an alarm | `ten-alarms-gone-and-no-cell-better` |
| 282 | [PowerEdge Logical Processor setting](DellLogicalProcessor.md) | server | proposed | Gives every core two names, so a server that says half busy is nearly full | `half-empty-says-the-board` |
| 283 | [PowerSwitch voice VLAN](DellVoiceVLAN.md) | network | proposed | Gives a phone a lane of its own on a cable it shares with a PC, as long as the phone wears the right label | `without-its-label-a-phone-is-a-computer` |
| 284 | [PowerStore performance policy](DellPowerStorePerformancePolicy.md) | storage | proposed | Ranks volumes as high, medium or low, and changes nothing until somebody agrees to be low | `everybody-is-high` |
| 285 | [Dell ambient light sensor](DellAmbientLightSensor.md) | client | proposed | Sets the screen by the light that falls on it, and can't see the bright window you are looking at | `it-looks-at-you-and-not-with-you` |
| 286 | [Dell laptop screen self-test](DellScreenSelfTest.md) | client | proposed | Shows five plain colours without Windows, so that one knows whether the screen is ill or what is sent to it | `the-plates-are-clean` |
| 287 | [iDRAC secure default password](DellIDRACDefaultPassword.md) | resilience | proposed | Gives every server a password of its own, and hangs it on a tag at the front | `the-key-hangs-beside-the-door` |
| 288 | [OneFS Job Engine](DellOneFSJobEngine.md) | storage | proposed | Has three places for housekeeping, and leaves two of them empty if the work is all of one kind | `two-keys-on-the-hook-and-two-at-the-door` |
| 289 | [PowerSwitch FEC setting](DellFECSetting.md) | network | proposed | Lets both ends of a cable mend broken bits, and turns the light off if they don't mend them in the same way | `the-better-setting-puts-out-the-lights` |
| 290 | [Dell RTC reset](DellRTCReset.md) | client | proposed | Brings back a laptop that seems dead if you hold its power button for half a minute, and does nothing if you let go too early or too late | `twenty-three-seconds-longer` |
| 291 | [OS10 transaction mode](DellOS10Transaction.md) | network | proposed | Collects a switch's changes in a draft until you say go, but there is only one draft for everybody | `half-a-sentence-goes-live` |
| 292 | [Dell BIOS password](DellBIOSPassword.md) | client | proposed | Can be undone by Dell if you prove that the PC is yours, unless you have forbidden even that | `the-bolt-shuts-dell-out-too` |
| 293 | [Dell swollen laptop battery](DellSwollenBattery.md) | client | proposed | First shows itself as a touchpad that sticks up, and has to be run empty before anybody takes it out | `empty-it-before-you-open-it` |
| 294 | [PowerEdge F1/F2 prompt](DellF1Prompt.md) | server | proposed | Holds a server at the door over a small fault until somebody presses a key, even at 2 AM with nobody there | `whole-and-warm-and-waiting` |
| 295 | [OneFS SmartThrottling](DellOneFSSmartThrottling.md) | storage | proposed | Lets housekeeping work as hard as it likes until people begin to wait, and listens to the people instead of the disks | `the-broom-listens-to-the-clock` |
| 296 | [Dell dock Update on Disconnect](DellDockUpdateOnDisconnect.md) | client | proposed | Gets its new firmware while you work, and changes over only when you pull the cable and walk away | `the-coat-changes-when-you-leave` |
| 297 | [PowerSwitch IGMP snooping](DellIGMPSnooping.md) | network | proposed | Sends a video only to those who asked for it, and has to go on asking them all the time | `nobody-asked-who-is-watching` |
| 298 | [PowerEdge 512e drives](DellSector512e.md) | storage | proposed | Say that their pages are small although they are eight times as large, and pay for it with every note that is out of line | `one-strip-too-low` |
| 299 | [PowerEdge exhaust temperature limit](DellExhaustLimit.md) | server | proposed | Keeps the air behind the server cool for the people there, and does it only by blowing more of it | `cooler-air-more-heat` |
| 300 | [VxRail satellite node](DellVxRailSatelliteNode.md) | edge | proposed | Is one server alone in a shop, looked after by a cluster hundreds of miles away that can't stand in for it | `the-flag-turns-grey-the-light-burns-on` |
| 301 | [Data Domain fastcopy](DellDataDomainFastcopy.md) | resilience | proposed | Makes a second copy of forty terabytes in moments, and it is the same forty terabytes | `eighty-by-the-cards-forty-on-the-shelf` |
| 302 | [PowerSwitch access list](DellOS10AccessList.md) | network | proposed | Ends with a line that nobody wrote, so forbidding one thing forbids everything | `the-line-nobody-wrote` |
| 303 | [PowerEdge slot bifurcation](DellSlotBifurcation.md) | server | proposed | Splits one wide slot into four narrow ones, and if nobody says so, three of four drives aren't there | `three-lit-houses-nobody-rings` |
| 304 | [Dell keyboard backlight](DellKeyboardBacklight.md) | client | proposed | Comes on when you press a key, which is just after you needed it to find one | `the-light-comes-after-the-key` |
| 305 | [PowerStore file extension filtering](DellPowerStoreFileFilter.md) | storage | proposed | Turns away films and known ransomware by the last letters of their names, and never looks inside | `a-pen-on-a-string` |
| 306 | [PERC RAID puncture](DellRAIDPuncture.md) | storage | proposed | Goes on with two holes in the data so that the rest is safe again, and no new disk ever closes them | `five-new-balls-two-old-knots` |
| 307 | [Dell multipack](DellLaptopMultipack.md) | lifecycle | proposed | Brings six laptops in one box, and is thrifty only as long as all six go to the same place | `one-egg-without-a-carton` |
| 308 | [OneFS antivirus](DellOneFSAntivirus.md) | storage | proposed | Remembers which files are clean, and has to forget it all every time it learns something new | `the-stamps-turn-grey` |
| 309 | [Dell monitor with HDR on](DellMonitorHDRDesktop.md) | client | proposed | Makes the whole desktop look pale, because it saves its brightest light for a film that isn't running | `room-for-a-sun-in-a-spreadsheet` |
| 310 | [PowerSwitch native VLAN](DellNativeVLAN.md) | network | proposed | Puts everything that arrives without a label into one network, and each end of the cable decides alone which | `one-sign-changed-two-networks-joined` |
| 311 | [PowerSwitch BPDU guard](DellBPDUGuard.md) | network | proposed | Turns a desk's port off as soon as another switch speaks on it, and takes the people behind it off the network too | `one-sentence-shuts-the-door` |
| 312 | [Alienware hybrid graphics](DellAlienwareHybridGraphics.md) | client | proposed | Lets the big graphics chip sleep by sending its pictures the long way round, and the long way is slower | `same-chip-shorter-road` |
| 313 | [PowerEdge one-time boot](DellOneTimeBoot.md) | server | proposed | Is a wish the server forgets after one start, so that it is installed once and not every time | `the-slip-falls-into-the-basket` |
| 314 | [PowerVault tape cleaning](DellTapeCleaning.md) | storage | proposed | Is best left to the drive, because every cleaning wears the head and uses one of fifty | `forty-times-for-nothing` |
| 315 | [Dell BIOS downgrade](DellBIOSDowngrade.md) | client | proposed | Works until one update closes a hole, and that update shuts every older version out for good | `nine-ways-back-gone-at-once` |
| 316 | [OneFS clock skew](DellOneFSClockSkew.md) | storage | proposed | Turns away the right password when the clock is five minutes off, so a wrong time looks like a wrong password | `eight-hundred-right-passwords-refused` |
| 317 | [PowerSwitch DHCP relay](DellDHCPRelay.md) | network | proposed | Carries a new computer's call for an address to a distant office, and the sender on the envelope decides which drawer it gets one from | `the-sender-picks-the-drawer` |
| 318 | [Dell uniformity compensation](DellUniformityCompensation.md) | client | proposed | Makes the screen even by darkening the good places, and does it by a chart from the factory that never grows older | `everything-as-dark-as-the-darkest` |
| 319 | [PowerEdge with its cover off](DellOpenCoverLimit.md) | server | proposed | Allows five minutes, so the new fan has to be in your hand before the lid is | `the-part-before-the-lid` |
| 320 | [iDRAC IP blocking](DellIDRACIPBlocking.md) | management | proposed | Shuts out the address after a few wrong passwords, and with it everybody else who comes from there | `nine-shut-out-with-one` |
| 321 | [PowerScale NFS groups](DellNFSSixteenGroups.md) | storage | proposed | Hears only sixteen of the groups you belong to, because that is all your computer may say | `four-keys-in-the-drawer` |
| 322 | [Dell laptop diagnostic light](DellLaptopBlinkCodes.md) | client | proposed | Counts its trouble out in amber and white when there is no screen, and says how far it got, not what is broken | `it-stops-at-the-first-door` |
| 323 | [PowerEdge system ID light](DellServerIDLight.md) | server | proposed | Blinks blue at the front and at the back at once, so that you come round the rack to the same server | `the-same-box-on-both-sides` |
| 324 | [PowerSwitch Energy Efficient Ethernet](DellEnergyEfficientEthernet.md) | network | proposed | Puts a port to sleep between two packets, and waking it takes longer than sending the packet | `the-carpet-is-longer-than-the-packet` |
| 325 | [Dell PC storage mode](DellStorageControllerMode.md) | client | proposed | Makes Windows lose its own disk when one word in the BIOS is changed, though nothing on the disk has changed | `the-other-key-is-inside-the-drawer` |
| 326 | [PowerEdge virtual AC cycle](DellVirtualACCycle.md) | server | proposed | Pulls the server's plug from another city, because switching it off leaves some of it on | `two-lamps-before-the-switch` |
| 327 | [OneFS file names](DellOneFSFilenameCase.md) | storage | proposed | Keep Report and report apart for Linux, and then Windows opens one of the two and can't say which | `two-folders-one-name` |
| 328 | [PowerSwitch MAC address table](DellMACAddressAging.md) | network | proposed | Forgets whoever has been silent for a while, and then shouts their mail through the whole house | `only-speaking-turns-the-glass` |
| 329 | [Dell monitor sRGB mode](DellMonitorSRGBMode.md) | client | proposed | Gives up a quarter of its colours on purpose, so that the rest are right | `the-lid-on-the-outermost-pots` |
| 330 | [PowerProtect DD security officer](DellDataDomainSecurityOfficer.md) | resilience | proposed | Lets nobody destroy the backups alone, as long as the two keys aren't on one ring | `the-first-key-turns-and-nothing-happens` |
| 331 | [PowerEdge SR-IOV](DellSRIOV.md) | server | proposed | Gives a virtual machine a piece of the network card for itself, and ties it to the server that holds the card | `at-the-end-of-the-chain` |
| 332 | [PowerSwitch VRRP](DellVRRP.md) | network | proposed | Lets two switches share one address that belongs to neither, and asks only whether the other one is alive | `three-strokes-and-the-coat-changes` |
| 333 | [OneFS permissions](DellOneFSChmod.md) | storage | proposed | Say "done" when Linux closes a folder that Windows has written a list for, and leave it open | `six-clicks-and-nobody-looks-up` |
| 334 | [Dell's 99.5 Wh laptop battery](DellAirlineBatteryLimit.md) | client | proposed | Stops half a watt-hour below the line that airlines draw, so a longer day can only come from using less | `a-hair-before-the-green-line` |
| 335 | [iDRAC remote syslog](DellIDRACRemoteSyslog.md) | management | proposed | Keeps a second diary in another house, and never notices when nobody there is writing | `the-second-book-across-the-street` |
| 336 | [PowerVault tape encryption](DellTapeEncryption.md) | resilience | proposed | Can lock the only copy of its own keys on a tape that needs those keys | `the-key-is-in-the-locked-box` |
| 337 | [Dell monitor Auto Select](DellMonitorAutoSelect.md) | client | proposed | Follows the computer that makes a noise, not the one you are working on | `dark-because-the-other-one-slept` |
| 338 | [Dell fiber connectors](DellFiberCleaning.md) | network | proposed | Pass their dirt on, so trying one cable in every port spoils the ports | `the-test-spreads-the-fault` |
| 339 | [PowerEdge USB port lock](DellFrontUSBPorts.md) | server | proposed | Shuts out a stranger's stick, and the repairer's laptop with it until the server is switched off | `the-helper-needs-the-lights-out` |
| 340 | [Dell laptop eSIM](DellLaptopESIM.md) | client | proposed | Has no card to lose, so the phone plan can't be moved to the spare laptop either | `the-plan-stays-in-the-broken-one` |
| 341 | [Dell laptop lid sensor](DellLidMagnet.md) | client | proposed | Takes another laptop's magnet for its own lid and turns off a screen that is wide open | `dark-with-the-lid-wide-open` |
| 342 | [OneFS password upgrade](DellOneFSPasswordUpgrade.md) | storage | proposed | Makes stored passwords safer, and locks out just the people who chose an unusual one | `right-password-refused` |
| 343 | [PowerEdge mixed memory speeds](DellMixedMemorySpeed.md) | server | proposed | Can make a server slower by replacing a dead module than by leaving it out | `whole-again-and-slower` |
| 344 | [PowerSwitch ping](DellSwitchPing.md) | network | proposed | Answers late for itself while it passes everybody else's traffic on time | `slow-to-answer-quick-to-pass` |
| 345 | [Dell rack stabilizer feet](DellRackStabilizer.md) | facility | proposed | Keep a half-empty rack from falling on the person who pulls out the second server | `the-second-one-tips-it` |
| 346 | [PowerProtect Cyber Recovery schedule](DellVaultClockChange.md) | resilience | proposed | Counts 24 hours and not days, so after the clocks go back the vault opens before the backups are ready | `the-hourglass-does-not-know-autumn` |
| 347 | [iDRAC session limit](DellIDRACSessionLimit.md) | management | proposed | Seats eight visitors, and keeps the chair for everybody who left without saying goodbye | `full-and-nobody-there` |
| 348 | [PowerSwitch minimum links](DellPortChannelMinLinks.md) | network | proposed | Shuts a bundle with one good cable left, so that the traffic takes the other bundle and arrives | `fewer-cables-more-arrives` |
| 349 | [PowerEdge boot mode](DellServerBootMode.md) | server | proposed | One word in the settings decides whether a server finds its own system, which lies there untouched | `asleep-and-not-at-home` |
| 350 | [Dell wireless mouse receiver](DellWirelessReceiverNoise.md) | client | proposed | Goes deaf beside a fast USB stick, and hears again at the end of a short cable | `two-good-things-side-by-side` |
| 351 | [Rugged touch modes](DellRuggedTouchModes.md) | client | proposed | Take raindrops for fingers until somebody tells the screen that it is raining, and then sometimes miss the finger | `still-set-to-yesterdays-rain` |
| 352 | [iDRAC host name check](DellIDRACNameCheck.md) | management | proposed | Turns away whoever calls it by a name it doesn't know, though they stand at the right door with the right password | `wrong-name-right-door` |
| 353 | [PowerSwitch OS10 licence](DellOS10TrialLicense.md) | network | proposed | Goes when a switch's system is installed anew, and nobody misses it for 120 days | `quiet-until-day-120` |
| 354 | [PowerEdge power button](DellServerPowerButton.md) | server | proposed | Once it is disabled, still switches the server on, and no longer off, not even when somebody means it | `the-moon-stays-dark` |
| 355 | [OneFS and the company directory](DellOneFSDirectoryOutage.md) | storage | proposed | One node that restarted at the wrong moment knows nobody, while the other three let the same people in | `the-third-porter-has-no-card` |
| 356 | [Dell laptop Fn lock](DellFnLock.md) | client | proposed | Swaps the two jobs of twelve keys with one press, and whoever types next finds out by muting the meeting | `the-lever-was-thrown-yesterday` |
| 357 | [iDRAC console keyboard](DellIDRACConsoleKeyboard.md) | management | proposed | Passes on which key was pressed and not which letter was meant, so a right password arrives wrong behind a row of stars | `twelve-stars-four-of-them-wrong` |
| 358 | [PowerSwitch startup configuration](DellSwitchStartupConfig.md) | network | proposed | A change works at once and for months, and is gone at the next restart if nobody saved it | `the-book-is-from-march` |
| 359 | [Data Domain security clock](DellDataDomainClockDrift.md) | resilience | proposed | Books every day the store stands still as if somebody had been at the clock, and shuts it after two weeks | `it-cannot-know-it-slept` |
| 360 | [PERC foreign disks](DellPERCForeignDisk.md) | storage | proposed | Two fell out of the array, both call themselves foreign, and only the one that left last still knows today's data | `green-lights-and-six-wrong` |
| 361 | [Headset mute and meeting mute](DellHeadsetMute.md) | client | proposed | Are two locks on one door, and each shows only its own state | `the-lamp-is-on-and-nobody-hears` |
| 362 | [PowerEdge network port names](DellServerNICName.md) | server | proposed | Carry the slot in them, so a card that is moved comes up sound and nameless, and the next card in its old slot gets its settings | `the-new-tenant-opens-the-post` |
| 363 | [Avamar and NetWorker log backups](DellSQLLogChain.md) | resilience | proposed | A well-meant extra copy takes one link out of the chain, and the hours after it can't be brought back | `twice-as-safe-and-ten-hours-gone` |
| 364 | [PowerScale root squash](DellOneFSRootSquash.md) | storage | proposed | Turns the all-powerful administrator into a nobody at the door, so that a nightly copy job leaves out just the private files | `six-hundred-look-like-all` |
| 365 | [PowerSwitch OS10 cluster certificate](DellOS10ClusterCertificate.md) | network | proposed | Ran out on a day in July, and a pair of switches stayed a pair until one of them was restarted | `together-with-nothing-to-show` |
| 366 | [Dell monitor duty cycle](DellMonitorDutyCycle.md) | client | proposed | Counts the hours of light and not the years, so a lobby screen that is never off is used up in half the time | `more-than-half-for-an-empty-floor` |
| 367 | [Micron drives in PowerEdge servers](DellSSDHourCounter.md) | server | proposed | Slow down when their hour counter is full, and a server's drives are all full in the same hour | `twenty-four-and-none-of-them-broken` |
| 368 | [PowerStore volume numbers](DellPowerStoreLUNMismatch.md) | storage | proposed | Call the same disk by another number on the third server, and all goes well until the servers talk about it by number | `number-three-is-not-number-three` |
| 369 | [Data Domain replication](DellDataDomainStaleReplication.md) | resilience | proposed | Goes on keeping what the other site hasn't fetched yet, even when the other site has been sold | `thirty-thrown-after-seventy` |
| 370 | [PowerScale moving addresses](DellGratuitousARP.md) | network | proposed | The storage calls out that an address has a new door, and a careful network takes the unasked call for a trick | `the-call-stops-at-the-gate` |
| 371 | [PowerSwitch port groups](DellSwitchPortGroup.md) | network | proposed | Give four neighboring sockets one speed between them, so making room for one old server turns three new ones away | `one-old-guest-turns-three-away` |
| 372 | [PowerScale long file names](DellOneFSLongFilenames.md) | storage | proposed | Count a name in bytes and not in letters, so a limit that English never meets stops a Japanese name at 85 | `counted-in-bytes-not-letters` |
| 373 | [Data Domain physical capacity measurement](DellDataDomainCapacityMeasurement.md) | resilience | proposed | Gives each department a true bill, and the bills don't add up to the disk | `both-bills-are-right-the-sum-is-not` |
| 374 | [A new Dell laptop's built-in programs](DellFirstStartOffline.md) | client | proposed | Come partly in name only, until the laptop has once been online | `there-in-name-only` |
| 375 | [iDRAC pending settings](DellIDRACPendingSettings.md) | management | proposed | Wait for the next restart like a sealed letter, and until then no second one is accepted | `the-letter-is-already-sealed` |
| 376 | [PowerSwitch management network](DellSwitchManagementVRF.md) | network | proposed | Gets an address book of its own, and every program has to be told which book to open | `the-right-name-in-the-wrong-book` |
| 377 | [PowerVault ME52 controller](DellVaultMemoryStepDown.md) | storage | proposed | Falls once, gets up and walks more slowly from then on, so that it won't fall again | `the-slower-pace-is-the-repair` |
| 378 | [PowerScale security scan](DellSecurityScanLabel.md) | resilience | proposed | Reads the label on the door and not the lock, so a hole that was mended long ago is reported every night | `twelve-again-tomorrow` |
| 379 | [Latitude touchpad border](DellTouchpadBorder.md) | client | proposed | A strip at the edge that feels like the rest and does nothing, because palms come from there | `the-strip-cannot-tell-a-finger` |
| 380 | [PowerEdge access control between cards](DellPCIeAccessControl.md) | server | proposed | Makes two neighbors write to each other by way of the head office, for safety and at a price | `neighbors-by-way-of-the-head-office` |
| 381 | [PowerSwitch private VLAN](DellPrivateVLAN.md) | network | proposed | Lets twenty hotel rooms out to the internet and not to each other, until somebody goes round by the front desk | `the-clerk-hands-it-back` |
| 382 | [A server SSD in a cupboard](DellSSDShelfStorage.md) | storage | proposed | Remembers only as long as somebody switches it on now and then, so the safest place is the wrong one | `nothing-happened-to-them` |
| 383 | [BoostFS](DellBoostFSMount.md) | resilience | proposed | Makes a backup vault look like a drive in Windows, and when the vault restarts Windows stands still with it | `waiting-for-what-lies-beside-them` |
| 384 | [A laptop's Service Tag](DellLaptopServiceTag.md) | client | proposed | Lives on the system board, so a repaired laptop has no name until somebody types the old one in, once | `asks-who-it-is` |
| 385 | [OpenManage Enterprise inventory](DellOMEInventoryRefresh.md) | management | proposed | Knows what it did itself, and goes on reporting old firmware on servers that somebody else updated last night | `true-on-sunday` |
| 386 | [Secure Boot certificates of 2011](DellSecureBootCertificate.md) | resilience | proposed | Ran out in the summer of 2026, and every PC started the next morning as if nothing had happened | `the-gate-stands-open-as-before` |
| 387 | [PowerSwitch static bundle](DellStaticPortChannel.md) | network | proposed | Trusts every cable that has a light on, and sends a quarter of the traffic to the wrong switch | `four-lamps-and-a-quarter-missing` |
| 388 | [Dell monitors and HDCP](DellMonitorHDCP.md) | client | proposed | Everything between the film and the screen has to know the same secret, and the oldest device decides what you see | `the-oldest-hand-decides` |
| 389 | [A server SSD's reserve](DellSSDHoldUpPower.md) | storage | proposed | Says "saved" before it has saved, because it carries enough power for the last sentence, until the reserve itself fails | `the-candle-is-burned-down` |
| 390 | [PowerEdge power budget](DellFanPowerBudget.md) | server | proposed | Can't read its fans any more, reckons them at full speed, and declares a good spare supply useless | `the-blind-is-down` |
| 391 | [PowerSwitch policy routing in a pair](DellSwitchPolicyRouting.md) | network | proposed | Two switches with the same clever rule send a packet back and forth until it dies | `sixty-four-times-correct` |
| 392 | [PowerScale opportunistic locks](DellOneFSOplocks.md) | storage | proposed | Lend a file to whoever is alone with it, and ring them up when somebody else is at the door | `the-shelf-has-the-old-copy` |
| 393 | [Backup multiplexing into a Data Domain](DellDataDomainMultiplexing.md) | resilience | proposed | Shuffles four servers into one stream for the sake of a tape that isn't there, and the vault recognizes nothing | `every-word-known` |
| 394 | [A Thunderbolt dock before sign-in](DellDockBeforeSignIn.md) | client | proposed | Stays silent until you have signed in, and the keyboard you wanted to sign in with hangs on it | `the-key-is-behind-the-door` |
| 395 | [PowerEdge confidential virtual machine](DellConfidentialVM.md) | server | proposed | Lives in a house whose owner can't look into its room, and for that it can no longer be carried out asleep | `noise-to-the-landlord` |
| 396 | [PowerSwitch route table](DellRouteTableFull.md) | network | proposed | Learns 40,000 ways and has room in its chip for 32,768, so it knows the rest and can't use them | `in-the-atlas-not-on-the-card` |
| 397 | [Seeding a Data Domain copy](DellReplicationSeeding.md) | storage | proposed | Sends the first hundred terabytes by truck, because the line would need three months for what the truck does in two days | `faster-than-the-line` |
| 398 | [PowerEdge GPU row remapping](DellGPURowRemap.md) | server | proposed | Has spare rows for bad memory, puts them in only at a reset, and throws the card out with 504 of them unused | `the-plan-is-right-and-not-in-force` |
| 399 | [Dell P3424WEB and a Dell Pro laptop](DellMonitorPowerTalk.md) | client | proposed | A cable that should bring power, two ends that don't finish talking, and a battery that runs down on the plug | `two-hours-on-the-mains-two-hours-lighter` |
| 400 | [Changed block tracking](DellChangedBlockTracking.md) | platform | proposed | Keeps a list of what has changed, tears it up after a power cut, and reads everything again because it can't be sure | `nine-hundred-eighty-to-be-safe` |
| 401 | [PowerSwitch route dampening](DellRouteDampening.md) | network | proposed | Gives a road that comes and goes a bad mark, and stays away from it for half an hour after it is sound again | `mended-and-still-avoided` |
| 402 | [PowerEdge PCIe link check](DellPCIeLinkDowngrade.md) | server | proposed | Counts the lanes once at the start, and doesn't look up when the road is halved an hour later | `checked-at-seven` |
| 403 | [PowerStore and PowerVault volume reservation](DellVolumeReservation.md) | storage | proposed | Lets in only the hosts on a list, and lets in nobody when the list is gone and the lock has stayed | `nobody-on-the-list-and-locked` |
| 404 | [Dell laptop battery calibration](DellBatteryCalibration.md) | client | proposed | Runs the battery empty once so that the gauge learns the truth, and gives not one minute more | `twenty-percent-of-nothing` |
| 405 | [Dell parts return](DellPartsReturn.md) | lifecycle | proposed | Sends the new part first, on trust, and makes the dead one worth its full price if it is forgotten on a shelf | `everything-runs-and-four-are-owed` |
| 406 | [PowerVault ME5 quarantine](DellME5Quarantine.md) | storage | proposed | Locks a group of disks that isn't all there, and waits for the rest before it believes that they are dead | `locked-and-nothing-lost` |
| 407 | [NetWorker bootstrap](DellNetWorkerBootstrap.md) | resilience | proposed | Saves its own catalog among the backups it lists, and mails you the number, because without the catalog nobody could find it | `all-there-and-nothing-to-be-found` |
| 408 | [Dell BIOS recovery](DellBIOSRecovery.md) | client | proposed | Wakes a dead PC with a spare copy from its own disk, unless somebody has tidied the disk | `tidied-away-with-the-rest` |
| 409 | [PowerSwitch and foreign optics](DellThirdPartyOptics.md) | network | proposed | Turns off a plug it doesn't know, and lets it shine if you say that you will answer for it | `whole-and-dark` |
| 410 | [VxRail express patch](DellVxRailExpressPatch.md) | platform | proposed | Closes an urgent hole before the tested parcel is ready, and carries a red mark until the parcel comes | `red-and-safer` |
| 411 | [PowerStore and PowerMax acclimation](DellHardwareAcclimation.md) | facility | proposed | Has to stand in the room for up to sixteen hours before anyone may switch it on | `paid-for-the-question-mark` |
| 412 | [PowerSwitch cable test](DellCopperCableTest.md) | network | proposed | Calls into a dead copper cable and hears from the echo how many meters away the break is | `the-break-is-the-mirror` |
| 413 | [PowerScale netgroups](DellOneFSNetgroups.md) | storage | proposed | Goes on letting in guests from a list that was switched off, until the next restart turns them all away | `nothing-broke-because-nobody-asked` |
| 414 | [Dell DisplayPort monitor at night](DellMonitorWindowShuffle.md) | client | proposed | Says nothing when it goes dark, and the PC takes it for gone and carries your windows away | `both-are-back-and-the-order-is-not` |
| 415 | [PowerProtect DD3300 cache battery](DellDataDomainWriteBattery.md) | resilience | proposed | Slows down a whole backup night when a small battery tires, and uses the same alarm for a health check | `honest-and-slow` |
| 416 | [PowerEdge filter bezel](DellFilterBezel.md) | edge | proposed | Blows all its fans at full speed for a moment, because only then can it feel how dirty its filter is | `asleep-between-two-breaths` |
| 417 | [Data Domain DD Boost user](DellDDBoostPassword.md) | resilience | proposed | Lets the backup program's password run out after ninety days, and gives the warning only to people | `the-notice-hangs-at-the-other-door` |
| 418 | [Dell laptop Wi-Fi roaming](DellWiFiRoaming.md) | client | proposed | Holds on to the access point it knows, while you sit right under a better one | `two-meters-below-the-better-one` |
| 419 | [Connectrix optics readings](DellConnectrixSFPReadings.md) | network | proposed | Measures the light at both ends, and finds the guilty part by moving one plug there and back | `the-third-reading-turns-it-round` |
| 420 | [PowerStore first replication](DellPowerStoreFirstSync.md) | storage | proposed | Begins with its oldest snapshot, and begins again each time that one runs out on the way | `eight-hours-and-as-empty-as-before` |
| 421 | [Dell fiber links](DellFiberPolarity.md) | network | proposed | Light up only if the two strands change sides an odd number of times on the way | `every-piece-is-good` |
| 422 | [PowerFlex maintenance modes](DellPowerFlexMaintenance.md) | platform | proposed | Lets a server step out in a moment and goes without a second copy, or copies for hours first | `the-thread-between-these-two` |
| 423 | [Dell laptop on a monitor](DellMonitorSound.md) | client | proposed | Sends its sound along with the picture, also to a screen that has no speakers | `played-in-full-and-heard-by-no-one` |
| 424 | [PERC dedicated hot spare](DellDedicatedHotSpare.md) | storage | proposed | Waits for one array only, and stays seated when the neighbor has none left | `seated-and-ready-for-someone-else` |
| 425 | [Avamar backup helper](DellBackupProxyDisk.md) | resilience | proposed | Borrows a machine's disk for the night, forgets to give it back, and the machine writes on a slip that grows | `three-where-there-should-be-two` |
| 426 | [Connectrix domain number](DellConnectrixDomainID.md) | network | proposed | Keeps a new switch outside with its lamp lit, because somebody in the fabric already has its number | `green-lamp-shut-gate` |
| 427 | [Dell monitor with several USB-C sockets](DellMonitorUSBCPorts.md) | client | proposed | Takes a picture at one of them, and the others that look just like it only know mice | `three-cables-in-the-same-hole` |
| 428 | [PowerStore restore](DellPowerStoreRestore.md) | storage | proposed | Takes a picture of the broken state before it goes back, so that going back can be undone as well | `somebody-asks-about-one-o-clock` |
| 429 | [PowerEdge Secure Boot with its own policy](DellCardFirmwareTrust.md) | server | proposed | Stops at its own RAID card after an update, because the list of stamps wasn't updated with it | `success-with-something-left-out` |
| 430 | [Avamar checkpoint](DellAvamarCheckpoint.md) | resilience | proposed | Keeps the old state while the cleaning is done, so a big cleaning makes the store fuller first | `less-inside-and-more-taken` |
