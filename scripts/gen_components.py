#!/usr/bin/env python3
"""Generate components.json from what is actually on disk.

CLAUDE.md listed the components in prose, and the prose drifted. This reads
the directories, ports.json, and each backend's main.py, and writes the
machine-readable index that scripts/dev.sh, the CI table generator and the
CustomerSetup link tests all read instead.

Editorial fields — the one-line description, the hardware family, and the
status — are held in the table below, because no amount of reading the source
tells you whether a component is the pattern others follow or an experiment
nobody finished. Everything else is scanned.

    python3 scripts/gen_components.py           # rewrite components.json
    python3 scripts/gen_components.py --check    # fail if it would change
"""

from __future__ import annotations

import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# name -> (family, status, one-line description)
#
# status: reference (the pattern others follow) | built | partial | scaffold |
#         archived. See docs/LIFECYCLE.md.
EDITORIAL: dict[str, tuple[str, str, str]] = {
    # --- the reference implementations ---------------------------------------
    "GPU": ("accelerator", "reference",
            "Matmul on a GPU die: the pure-engine + SimState trace pattern every other component follows."),
    "DellPowerEdgeR760": ("server", "reference",
            "A 2U rack server from AC to operating system — the chassis-twin pattern."),
    "DellPowerEdgeR760Thermal": ("server", "reference",
            "The same R760 while it runs: configuration to power to heat to fan response — the physics-sim pattern."),

    # --- storage --------------------------------------------------------------
    "DellPowerStore": ("storage", "built",
            "An all-NVMe appliance whose two controller nodes bring up in lockstep."),
    "DellPowerStoreElite": ("storage", "built",
            "A next-generation appliance joining a live cluster: modernization with zero downtime."),
    "DellPowerMax": ("storage", "built",
            "Rack-scale scale-out storage: drives hang off an InfiniBand fabric, not a director's bus."),
    "DellPowerScale": ("storage", "built",
            "Scale-out NAS with one namespace: growing is adding a node, never a migration."),
    "DellPowerFlex": ("storage", "built",
            "Software-defined block storage: delete the controller and every node rebuilds."),
    "DellExascale": ("storage", "built",
            "A parallel file system where metadata leaves the data path."),
    "DellPowerProtect": ("resilience", "built",
            "Backup, dedupe, and an air gap the attack cannot cross."),
    "DellCyberDetect": ("resilience", "built",
            "Byte-level ransomware detection: which snapshot is the last clean one?"),

    # --- compute --------------------------------------------------------------
    "DellPowerEdgeXE9680": ("server", "built",
            "Eight HGX GPUs fused by NVSwitch — and the NVLink domain stops at the chassis wall."),
    "DellPowerEdgeXE9712": ("rack", "built",
            "A GB200 NVL72 rack whose fabric fuses 72 GPUs into one domain."),
    "DellProMaxPlus": ("client", "built",
            "A discrete NPU whose weights cross the PCIe link exactly once and never leave."),
    "DellAlienware": ("client", "built",
            "A gaming laptop's AC power path: adapter handshake, budget, charge, hybrid supplement."),

    # --- fabric and network ---------------------------------------------------
    "DellPowerSwitchE3200": ("network", "built",
            "A campus switch booting through ONIE into a disaggregated network OS."),
    "DellPowerSwitchSN6000": ("network", "built",
            "A leaf/spine Ethernet AI fabric proving losslessness under congestion."),
    "DellQuantumX800": ("network", "built",
            "InfiniBand: lossless by construction, because no sender transmits without a credit."),

    # --- facility -------------------------------------------------------------
    "DellIR7000": ("facility", "built",
            "A liquid-cooling loop commissioned and ramped: heat in equals heat out, exactly."),

    # --- platform and software ------------------------------------------------
    "DellIDRAC": ("management", "built",
            "The BMC's own firmware bring-up, with the host powered off throughout."),
    "DellCloudIQ": ("management", "built",
            "AIOps observability: the life of one batch of telemetry becoming an insight."),
    "DellNativeEdge": ("edge", "built",
            "Zero-touch edge onboarding: one human action, and it never increments again."),
    "DellVxRail": ("platform", "built",
            "A hyperconverged cluster's first run, ending in one vSAN datastore."),
    "DellPrivateCloud": ("platform", "built",
            "Disaggregated pools under one control plane, with the hypervisor a swappable layer."),
    "DellFortZero": ("resilience", "built",
            "Zero trust: a decision architecture with a centre and no inside."),
    "DellCircularDesign": ("lifecycle", "built",
            "A product's material ledger, which closes rather than ends."),

    # --- the physics suite ----------------------------------------------------
    "PhysicsClient": ("client", "built",
            "Client-device physics: PL2 burst, shared thermal budget, skin cap, tokens per joule."),
    "PhysicsCompute": ("server", "built",
            "AI-compute physics across XE7745, XE9680 and a liquid-cooled XE9712."),
    "PhysicsStorage": ("storage", "built",
            "Capacity and performance physics: the queueing knee and the rebuild inversion."),
    "PhysicsFabric": ("network", "built",
            "Flow and congestion physics, including the gray failure that reads green."),
    "PhysicsFleet": ("platform", "built",
            "Fleet operations on a daily tick: admin hours, branch recovery, consumption crossover."),
    "PhysicsResilience": ("resilience", "built",
            "Attack timelines: blast radius, decision time, and the air gap holding."),
    "PhysicsData": ("management", "built",
            "A data pipeline whose constraint relocates, graded against planted ground truth."),
    "PhysicsLifecycle": ("lifecycle", "built",
            "Telecom and sustainability on a daily tick, with a carbon ledger that closes."),
    "PhysicsMX7000": ("server", "built",
            "A modular chassis where nothing belongs to a sled: shared fans, pooled PSUs."),
    "PhysicsXR": ("edge", "built",
            "The R760 thermal engine with the environment unlocked to hostile ranges."),
    "PhysicsME5": ("storage", "built",
            "Classic RAID with nothing in the way: write penalty and the rebuild window."),
    "PhysicsDataDomain": ("resilience", "built",
            "Deduplication as arithmetic: the ratio is emergent, never configured."),
    "PhysicsCDU": ("facility", "built",
            "A coolant distribution unit making three numbers equal, and the controller that decides what gives."),
    "PhysicsRackPower": ("facility", "built",
            "Rack PDUs and UPS: phase balance, breaker curves, and the runtime a faded pack really delivers."),
    "PhysicsDisplay": ("client", "built",
            "Display physics, small on purpose: backlight, local dimming, and embodied carbon."),
    "PhysicsAIFactory": ("rack", "built",
            "The capstone: six coupled subsystems, and GPUs idle because data did not arrive."),

    # --- built September 2026: five recent products ---------------------------
    "DellProMaxGB300": ("client", "built",
            "A deskside superchip whose two memories are one address space, so a model bigger than the GPU's runs with nothing copied."),
    "DellPowerEdgeXE9785L": ("server", "built",
            "Eight AMD GPUs wired pair by pair, 28 links and no switch — and 2.3 TB of HBM in one box."),
    "DellPowerEdgeXE8812": ("rack", "built",
            "A fanless Vera Rubin NVL4 rack: every watt leaves in liquid, and the NVLink domain stops at four GPUs."),
    "DellPowerSwitchZ9964F": ("network", "built",
            "A 512-port switch that builds in two tiers what a 256-port switch needs three for."),
    "DellXPS14": ("client", "built",
            "A thin laptop's day on battery: the big cores sleep, and the low-power island carries the light work."),

    # --- the composition layer ------------------------------------------------
    "compose": ("composition", "built",
            "Two engines at once: one twin's trace becomes another's scenario, with an identity asserted across the seam."),

    # --- specced, not built ---------------------------------------------------
    "DellAIDataPlatform": ("management", "archived",
            "Archived spec: the AI data platform pipeline."),
    "DellAPEX": ("platform", "archived",
            "Archived spec: consumption-model infrastructure."),
    "DellAutomationStudio": ("management", "archived",
            "Archived spec: infrastructure automation."),
    "DellMDR": ("resilience", "scaffold", "Spec only: managed detection and response."),
    "DellObjectScale": ("storage", "built",
            "An object's life in a bucket with no directories: the whole key is hashed once at 1 object and at 120 million, listing reads every key a thousand at a time, and a metadata search reads only what matches."),
    "DellPowerEdgeXE7745": ("server", "archived",
            "Archived spec: the PCIe-GPU AI server."),
    "DellTelecomBlocks": ("network", "scaffold", "Spec only: telecom infrastructure blocks."),
    # --- the November 2026 ten ------------------------------------------------
    "DellPowerEdgeR770": ("server", "built",
            "A 2U Xeon 6 server built from standard modules: the management card wakes alone and verifies the firmware before the processor board gets power."),
    "DellPowerEdgeM9825": ("rack", "built",
            "A CPU-only liquid-cooled rack: 36,864 cores online only because the power shelves and the coolant can both pay for them."),
    "DellPowerEdgeC6600": ("server", "built",
            "Four sleds in 2U that share two power supplies and four fans and nothing else — one faults, and three never notice."),
    "DellPowerProtectOne": ("resilience", "built",
            "A protection policy written once on one control plane: it makes its own storage, and nobody carries a setting between two consoles."),
    "DellDataLakehouse": ("platform", "built",
            "A federated query that travels to the data: two sources filter for themselves, one ships everything, and nothing is copied first."),
    "DellConnectrixDCX7": ("network", "built",
            "A Fibre Channel director where a host must log in before it can speak, and may speak only to what it was zoned with."),
    "DellThunderboltDock": ("client", "built",
            "A Thunderbolt 5 dock's single plug-in: one cable, and the handshake on it decides whether the laptop gets 100, 240 or 300 W."),
    "DellProMaxTowerT2": ("client", "built",
            "A tower's power supply is chosen at purchase, and its rating decides which graphics cards the machine can ever run."),
    "DellThinClient": ("client", "built",
            "A thin client's session from power on to power cut: the work is kept across the link, and the device holds nothing of yours."),
    "DellPowerScaleAzure": ("storage", "built",
            "OneFS on Azure virtual machines: the same file system with the hardware deleted, and a first sync the link decides."),
    # --- the November 2026 second ten -----------------------------------------
    "DellPowerEdgeXR9700": ("edge", "built",
            "A sealed outdoor server at the cell site: no outside air ever passes through it, and the weather is its only heat sink."),
    "DellPowerEdgeXR8720t": ("edge", "built",
            "A Cloud RAN distributed unit in one sled: the accelerator is in the processor, the fronthaul ports are on its face, and no sector goes on air before the clock locks."),
    "DellPowerEdgeXE9780": ("server", "built",
            "An air-cooled 8-GPU server whose per-GPU network ports sit on the GPU board, so no PCIe slot is spent on GPU networking."),
    "DellPowerEdgeR7725": ("server", "built",
            "A 2U AMD server whose 24 DIMM slots are full: CXL cards add memory the OS sees as a processor-less node, and placement decides speed, not fit."),
    "DellProMaxGB10": ("client", "built",
            "Two small workstations on one cable run a model neither can hold alone: the pool doubles, the address spaces stay two, and the pair is slower per token."),
    "DellDesksideAgenticAI": ("platform", "built",
            "An agent's task on a workstation under policy: a tool call is refused, no token goes to a cloud, and the queue is the price."),
    "DellProRugged14": ("client", "built",
            "A rugged laptop's shift on hot-swapped batteries: either pack can be pulled while the other carries the load, and the machine never turns off."),
    "DellAlienwareOLED39": ("client", "built",
            "An OLED monitor's session: every pixel is its own light, black costs nothing, and each pixel wears with the light it has emitted."),
    "DellOpenManageEnterprise": ("management", "built",
            "A firmware baseline's life across a fleet: drift is computed from inventory, staged, and closed at a reboot window somebody chose."),
    "DellPERC13": ("storage", "built",
            "A RAID controller's write through a power cut: acknowledged from cache, saved to flash on stored energy, and replayed when power returns."),
    # --- the November 2026 twenty ----------------------------------------------
    "DellPowerEdgeR9825": ("server", "built",
            "One 3U server takes over a row of thirteen: the sum is checked first, every workload restarts once, and no old server is switched off until it is empty."),
    "DellPowerEdgeR9810": ("server", "built",
            "A single-socket 2U server, announced for 2027: sixteen memory channels and every card hang off one processor, so no memory access can cross a socket boundary."),
    "DellPowerEdgeXE9685L": ("server", "built",
            "A 4U liquid-cooled 8-GPU server for a standard 19-inch rack: cold plates take 70% of the heat, twelve fans take the rest, and twelve of them still leave about 47 kW in air."),
    "DellPowerEdgeT560": ("server", "built",
            "A two-socket tower beside a desk for one office day: one wall socket and a person within earshot are the limits, and the quiet build asks nothing else of the building."),
    "DellProPrecision7R1": ("client", "built",
            "A 1U rack workstation's session from a desk somewhere else: only pixels and input cross the link, and the GPU, the project data, the watts and the fan noise stay in the rack."),
    "DellPowerEdgeMX7000": ("server", "built",
            "A sled is replaced in a running modular chassis: the profile and its MAC addresses and WWNs belong to the slot, so the new sled logs in as the old one and nothing is re-entered."),
    "DellPowerRack": ("rack", "built",
            "Three factory-integrated racks from order to production: every connection inside a rack is made and tested at the factory, and the site lands only power, coolant and uplinks at the rack's edge."),
    "DellPowerSwitchSN6600": ("network", "built",
            "A rack of eight fanless switches on the coolant loop: the pipes are flooded and checked before the busbar goes live, links come up last, and every watt leaves in liquid."),
    "DellPowerSwitchS5448F": ("network", "built",
            "A pair of top-of-rack leaves that every server sees as one switch: either can be reloaded for an upgrade and no server's bond goes down, at the price of half the rack's capacity while it is out."),
    "DellSmartFabricManager": ("management", "built",
            "A fabric intent's life on a SONiC fabric manager: nine values become every switch's configuration, the cabling is checked against the blueprint, and a crossed pair is caught before anything is pushed."),
    "DellPowerScaleMetadataIQ": ("storage", "built",
            "A metadata index built off the cluster: three PowerScale clusters export what changed on a schedule, and a question about a billion files is answered without opening a directory on any of them."),
    "DellPowerScaleCybersecurity": ("resilience", "built",
            "One ransomware incident on a live scale-out NAS: the stolen account is denied on every share while everyone else keeps working, and the files it encrypted before the lock are counted."),
    "DellSecureConnectGateway": ("management", "built",
            "One failed drive's path to Dell support and back: every connection across the customer's firewall is opened by the gateway, and a remote session rides a tunnel the gateway dialled after the customer's policy approved it."),
    "DellSafeBIOS": ("resilience", "built",
            "A PC's firmware checked from outside the PC: the device measures its BIOS, Dell's cloud holds the reference and decides, and a tampered image that reports itself healthy still fails."),
    "DellSafeID": ("resilience", "built",
            "A fingerprint sign-in on a PC with a separate security chip: the template is stored and matched off the host, the operating system gets only an answer, and malware that owns the host finds no credential."),
    "DellUltraSharp52": ("client", "built",
            "A 52-inch 6K monitor that is the desk's hub: four computers share one panel and one keyboard with no dock, and the regions always sum to the panel's 15,728,640 pixels."),
    "DellAlienwareArea51": ("client", "built",
            "A full-tower gaming desktop whose seven fans all blow in: the case is pressurised, heated air leaves through fanless rear vents, and intake equals exhaust on every step."),
    "DellPro14Premium": ("client", "built",
            "A commercial laptop repaired where it sits: Windows will not boot, and IT reaches the management engine over home Wi-Fi to power it on, see the screen below the OS and fix it — on AC and known Wi-Fi only, never over the 5G modem."),
    "DellPro5Micro": ("client", "built",
            "A litre-sized desktop built from laptop parts: the power supply is a brick outside the box, its 90 W rating is the budget for everything including the USB ports, and one blower holds sustained work to 95% of burst."),
    "DellProPrecision5": ("client", "built",
            "A mobile workstation's memory upgrade: the LPDDR5X is on a screwed-down LPCAMM2 module beside the processor, so the module comes out and the mainboard stays."),
    # --- the November 2026 NVIDIA twenty --------------------------------------
    "NvidiaGeForceRTX5090": ("client", "built",
            "A graphics card fed by one 16-pin connector: two sense pins state the cable's limit before the card draws through it, the connector never carries more than that, and nothing on the card checks how six 12 V pins share the load."),
    "NvidiaJetsonAGXThor": ("edge", "built",
            "A robot's control cycle as a time ledger: sensors in, a vision-language-action model on the module's own GPU, commands out, all inside one 50 ms period with no network hop — and the same cycle offloaded to a faster remote GPU finishes late."),
    "NvidiaJetsonOrinNanoSuper": ("edge", "built",
            "An edge AI kit whose \"Super\" upgrade was a software update: one command moves the same module from a 15 W to a 25 W power mode, the same model runs faster on an unchanged parts list, and the 8 GB of shared memory still decides which models fit."),
    "NvidiaDRIVEHyperion": ("edge", "built",
            "A driverless car's two computers on one drive: the one in charge faults at 90 km/h, the other was already computing and takes over after a 120 ms hold, and it stops the car instead of finishing the trip."),
    "NvidiaIGX": ("edge", "built",
            "An industrial and medical edge computer follows one video frame from camera to display, then its AI stack hangs: a safety island on the same chip and a separate safety microcontroller stop the machine anyway, at the price of a heartbeat timeout."),
    "NvidiaBlueField3": ("network", "built",
            "A bare-metal tenant's life on a server whose network card is a second computer: the DPU boots first, the operator's policy lives on its Arm cores and hardware pipeline, and root on the host makes six attempts on it and changes nothing — in Zero Trust mode, not in the mode the card ships in."),
    "NvidiaConnectX8": ("network", "built",
            "A network adapter's one transfer between two GPU servers: the kernel pins the memory and builds the connection, then steps aside, and 64 GB goes from GPU memory to GPU memory with no copy through host RAM and no system call per message."),
    "NvidiaQuantumXPhotonics": ("network", "built",
            "A co-packaged-optics switch with nothing plugged into its front: the optical engine sits beside the ASIC, the lasers stay in the faceplate, and the one repair that used to be a module swap is now inside the chassis."),
    "NvidiaGraceCPU": ("server", "built",
            "A CPU-only server processor whose memory is on the module: no DIMM slots and a fifth of the memory watts by NVIDIA's claim, so 33 nodes fit a rack budget that holds 27 with DIMMs, and in the twin's what-if a memory fault costs the whole module."),
    "NvidiaKyber800VDC": ("facility", "built",
            "One megawatt's path from the grid to a GPU at 800 V DC, announced and not yet in volume service: the only AC-to-DC conversion is in the facility, the rack busbar carries 1,250 A where 54 V would need about 18,519 A, and every stage's loss is a ledger row that closes exactly."),
    "NvidiaVeraRubinNVL72": ("rack", "built",
            "One compute tray of NVIDIA's Vera Rubin NVL72 rack, assembled and then serviced: every module blind-mates to a midplane for signals and for liquid, no cable is inside the tray, and the same five modules wired the older way would need at least 10 cables and 10 hoses."),
    "NvidiaGSync": ("client", "built",
            "A stretch of 68 uneven frames shown three ways: a fixed refresh tears them or makes them wait, variable refresh does neither inside the panel's range, and below the minimum the display repeats frames while above the maximum the old trade returns."),
    "NvidiaDLSS": ("accelerator", "built",
            "One second of 4K at 240 Hz as an exact pixel ledger: a quarter of the pixels in a quarter of the frames are rendered, the other fifteen sixteenths are inferred, and input is still read only once per rendered frame."),
    "NvidiaReflex": ("client", "built",
            "One mouse click's journey to photons as a timeline on one clock: when the GPU is the bottleneck Reflex makes the CPU wait before it samples input, so the frame never stands in the render queue, and the frame rate does not rise."),
    "NvidiaGeForceNOW": ("platform", "built",
            "A cloud-gaming stream followed one click at a time: seven stages from input to photon sum exactly to the round trip, the network spends more than half of it, and when the path narrows the stream gives up resolution to keep its frames on time."),
    "NvidiaMIG": ("accelerator", "built",
            "One H100 cut into four GPU instances in hardware: one tenant saturates its slice and then faults, the other three never change, and the idle capacity next door cannot be lent — shown beside the same demand under time-slicing."),
    "NvidiaNIM": ("platform", "built",
            "One model's container from `docker run` to ready on two hosts: the image carries a manifest and no weights, picks a profile after it sees the GPUs, downloads it once into a host cache, and the application's request never changes."),
    "NvidiaTriton": ("platform", "built",
            "One arrival sequence served two ways from one model: the dynamic batcher holds a request up to 2 ms so several run as one batch, nothing is dropped and no request is held past the delay, and a lone request pays the wait for nothing."),
    "NvidiaRunAI": ("management", "built",
            "One day on a GPU pool shared by three teams: idle quota is lent to interruptible work and reclaimed within a minute when its owner asks, no GPU sits idle while a job that fits waits, and the borrower loses what it did since its last checkpoint."),
    "NvidiaOmniverse": ("platform", "built",
            "An OpenUSD stage composed from three tools' layers and a reviewer's override: the stronger opinion wins when the stage is read, no weaker file is rewritten, and muting the override brings the earlier value back."),

    "DellPowerEdgeR6715": ("server", "built",
            "A 1U one-socket AMD server whose second DIMM on a channel doubles that channel's capacity and slows the whole memory bus: 24 DIMMs hold twice the memory of 12 and carry a lower bandwidth ceiling."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeT560: write the description ---
    "DellPowerEdgeT160": ("server", "built",
            "A small tower with one power supply and one processor and no second of either, so its ledger is hours of downtime, not watts."),

    # --- generated by scripts/new_twin.py from DellPowerScale: write the description ---
    "DellPowerScaleF910": ("storage", "built",
            "A cluster grows one node pool at a time: three denser F910 nodes join a running F600 cluster but not its pool, form a second pool because three like nodes are the minimum, and take one directory's data by policy while the namespace stays one."),

    # --- generated by scripts/new_twin.py from DellThunderboltDock: write the description ---
    "DellProPlusEarbuds": ("client", "built",
            "One pair of earbuds and up to eight paired hosts: two hold a link at once, and only one is ever heard, so a call on the laptop takes the audio from the phone's music."),

    # --- generated by scripts/new_twin.py from DellUltraSharp52: write the description ---
    "DellProP27Conferencing": ("client", "built",
            "One video call on a shared desk: the camera, microphones and speakers sit behind the monitor's USB hub, so switching the hub to another computer takes all three from the call at once, and closing the shutter blanks the image while the camera stays connected."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR770: write the description ---
    "DellPowerEdgeR570": ("server", "built",
            "A one-socket 2U Xeon 6 server sized for a fleet: the core type sets the memory ceiling (1 TB on E-cores, 4 TB on P-cores), so it decides whether cores or memory run out first, and on Dell's default single 800 W supply one lost feed takes the whole fleet dark."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR9825: write the description ---
    "DellPowerEdgeR960": ("server", "built",
            "A four-socket 4U server: one memory image, and most of it is remote to whichever core asks."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeXE9680: write the description ---
    "DellPowerEdgeXE7740": ("server", "built",
            "An air-cooled 4U PCIe accelerator server filled two ways: eight 600 W cards or sixteen 75 W ones, and the same supply failure leaves the GPU zone 2,360 W short with the first and 1,240 W spare with the second."),

    "DellPowerEdgeR6725": ("server", "built",
            "A 1U two-socket server whose processor pick is also its cooling pick: Dell's own thermal tables send the 500 W EPYCs to liquid in four of eight drive chassis, and every other order to a named fan and room temperature."),

    # --- generated by scripts/new_twin.py from DellPowerScale: write the description ---
    "DellPowerScaleH710": ("storage", "built",
            "A hybrid and an archive node on the same sixty disks: half the processor, and the file keeps its path."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR6715: write the description ---
    "DellPowerEdgeHS5610": ("server", "built",
            "A 1U cloud-scale server serviced two ways: on blind-mate power rails a DIMM swap never sends the technician into the hot aisle, and the one hot-aisle trip left is the first power-on that Dell's own procedure still asks for."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR6725: write the description ---
    "DellPowerEdgeR760xd2": ("server", "built",
            "A 2U storage server with 24 hard drives standing in front of its processors: the air crosses two rows of disks first, Dell stops the processors at 185 W and bars 185 W at 45 \u00b0C, and a disk, not a processor, can be what sets the fans."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR6715: write the description ---
    "DellPowerEdgeR770AP": ("server", "built",
            "A two-socket 2U Xeon 6 server with twelve memory channels a socket and one DIMM on each: it buys 1.5 times the bandwidth per socket, and because the cores grow with the channels, bandwidth per core stays where the R770 left it."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR6725: write the description ---
    "DellPowerEdgeR360": ("server", "built",
            "A 1U one-socket server for a room that is not a data hall: a 95 W processor, a BOSS-N1 boot card or an A2 GPU each hold it to the A2 room, the 700 W supply refuses a 120 V outlet, and when the closet's cooling stops the class it bought decides how long it has."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR6725: write the description ---
    "DellPowerEdgeXR5610": ("edge", "built",
            "A 1U short-depth edge server ordered front- or rear-accessed for good: the same L4 is supported to 50 \u00b0C cabled from the front and 40 \u00b0C from the back, so which way it faces is a thermal choice made on the order form."),

    # --- generated by scripts/new_twin.py from DellPowerSwitchS5448F: write the description ---
    "DellPowerSwitchS5212F": ("network", "built",
            "A half-width 25GbE top-of-rack switch whose twelve server ports and three uplinks both add to 300 Gb/s, so one switch is non-blocking: two share one rack unit as a VLT pair, the pair link spends a third of each switch's uplink, and a fan fault that replaces a whole switch takes no server down."),

    # --- generated by scripts/new_twin.py from DellConnectrixDCX7: write the description ---
    "DellConnectrixDS7710B": ("network", "built",
            "An 8-to-24-port 64G Fibre Channel switch in 1U with one power-and-fan unit: the switch is not redundant, the SAN is, so two switches on fabrics that never meet leave every host a path when one stops, and a ninth device's port stays dark until a Ports on Demand kit is applied."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeHS5610: write the description ---
    "DellPowerEdgeR670": ("server", "built",
            "A 1U two-socket Xeon 6 server with up to twenty-two E3.S drives: every drive, slot and network card is wired to one processor's PCIe lanes, the drives can read about seven times what one network card sends, and a second card on the other socket stops the bytes crossing only if each card serves its own socket's drives."),

    # --- generated by scripts/new_twin.py from DellProRugged14: write the description ---
    "DellProRugged12Tablet": ("client", "built",
            "A sealed rugged tablet in the sun: with no open air path every watt leaves through the shell, so the processor, the 1,200-nit backlight and the sunlight on its face share one heat budget, and in direct summer sun either the brightness or the clock gives way."),

    # --- generated by scripts/new_twin.py from DellPro5Micro: write the description ---
    "DellProMaxMicro": ("client", "built",
            "A three-litre workstation with a 70 W card and a desktop processor on one external adapter: on the 280 W adapter both chips get what they ask, and on the 180 W option the twin's sharing rule takes back the processor's burst to keep the card fed."),

    "DellPro7Webcam": ("client", "built",
            "A 4K webcam through one evening call: each frame keeps only the light that lands on a pixel during its exposure, 60 fps caps that at 16.7 ms, and as the room darkens 4K at 60 fps shows more noise than 1080p at 30."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR670: write the description ---
    "DellPowerEdgeR470": ("server", "built",
            "A 1U one-socket Xeon 6 server whose front decides its back: Dell's thermal table runs a 250 W processor on standard fans behind eight E3.S drives but asks for the silver fans behind ten 2.5-inch drives, and 350 W needs the remote heatsink and the silver fans together."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR360: write the description ---
    "DellPowerEdgeR7625": ("server", "built",
            "A 2U two-socket AMD server sold with one socket filled: Riser Config 9's three slots, twelve of the 24 DIMM slots and no GPU are what the empty socket costs, and a warm room then takes the 64 GB DIMMs, the GPUs and every processor over 200 W."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR360: write the description ---
    "DellPowerEdgeR660xs": ("server", "built",
            "A 1U Xeon server whose A3 and A4 ratings are worth nothing at the top of its altitude range: Dell's three class slopes meet near 3,000 m, so the five degrees a 150 W processor buys at sea level shrink to 3.3 in Denver and to none at 3,000 m."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR760xd2: write the description ---
    "DellPowerEdgeR7615": ("server", "built",
            "A one-socket 2U AMD server whose 5600 and 6400 MT/s DIMMs all run at 4800, because the 4th-generation EPYC sets the memory speed, and whose GPU rules refuse the 12 x 3.5-inch chassis and rear drives and want HPR Gold fans and L-type heat sinks."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR7615: write the description ---
    "DellPowerEdgeR760xs": ("server", "built",
            "The cheaper 2U Xeon server whose room-temperature limit is the lowest number in its row of Dell's table: the 12 x 3.5-inch cage, a boot card or a 75 W GPU can set it, not the processor."),

        "DellPowerEdgeR760xa": ("server", "built",
            "Four double-width GPUs at the front of a 2U server, so the processors breathe what the cards have warmed, and each riser belongs to one processor: four of the six card pairs cross between sockets, bridge or no bridge."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeT560: write the description ---
    "DellPowerEdgeT360": ("server", "built",
            "A one-socket tower that is a table-top office machine in every build Dell tested but one: adding a 60 W NVIDIA A2 takes the same chassis to 7.5 bels, Dell's unattended data center category, and capping the card buys one category back."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeXE9680: write the description ---
    "DellPowerEdgeXE8640": ("server", "built",
            "Four 700 W H100 GPUs cooled by liquid that never leaves the box: every watt still leaves as air, no facility water, on 3+1 power supplies."),

    # --- generated by scripts/new_twin.py from DellXPS14: write the description ---
    "Dell14S": ("client", "built",
            "Two consumer laptops, one 70 Wh pack and six battery claims from 14 to 39 hours: each claim is an average draw, 70 Wh over the hours, and Dell's named configurations do not explain why the 16S streams longer than the 14S."),

    # --- generated by scripts/new_twin.py from DellProMaxTowerT2: write the description ---
    "DellProMaxSlim": ("client", "built",
            "A 95 mm workstation whose 360 W supply is not its first limit: the slot picks the card, the cooler picks the watts a long job gets, and one 18 A rail may cap the burst."),

    "Dell27Plus4K": ("client", "built",
            "A $299.99 27-inch 4K monitor whose cable decides what the panel shows: on DisplayPort 1.4, 120 Hz at 8 bits or 60 Hz at 10 bits, by the twin's arithmetic."),

    "DellPowerEdgeR7725xd": ("server", "built",
            "A 2U storage server whose 24 NVMe drives can read about three times what its network can carry: the wire is the limit, the spare drive bandwidth rebuilds a lost drive without touching it, and Dell's lane count for the drives and slots does not add up, so that wiring is not drawn."),

    "DellProMonitorArmMDA20": ("client", "built",
            "A dual monitor arm whose weight range is a spring range: each arm balances 2.2 to 10 kg, a monitor more than about 0.4 kg off the tension setting drifts at mid-height, and two 10 kg monitors at full reach put about 119 N\u00b7m on the desk clamp, on the twin's estimates of the arm's geometry."),

    # --- generated by scripts/new_twin.py from DellPowerSwitchS5212F: write the description ---
    "DellPowerSwitchS5224F": ("network", "built",
            "A 1U 25GbE top-of-rack switch with 24 server ports and only four 100 GbE ports up: 1.5:1 alone becomes 3:1 when two of the four carry the VLT pair link, so the uplink count, not the speed, sets the rack's way out, and redundancy is paid for out of it."),

    # --- generated by scripts/new_twin.py from DellPowerSwitchS5224F: write the description ---
    "DellPowerSwitchZ9432F": ("network", "built",
            "A 1U 400GbE spine where the fans' direction decides which optics fit: Dell allows 15 W in all 32 ports and four 20 W ports only with I/O-to-PSU airflow, so the optics alone can reach 480 to 500 W, and a reverse-airflow switch refuses every high-power optic."),

    # --- generated by scripts/new_twin.py from DellPowerSwitchS5224F: write the description ---
    "DellPowerSwitchN2248PX": ("network", "built",
            "A 48-port multigigabit PoE campus switch whose wall outlet sets its PoE budget: one 1,600 W supply gives 1,274 W for devices on a 200 to 240 V circuit and 624 W on 100 to 120 V, and losing a supply under full load is a choice of which ports go dark."),

    # --- generated by scripts/new_twin.py from DellProMaxTowerT2: write the description ---
    "DellProPrecision9T2": ("client", "built",
            "A Xeon 6 tower whose option list is the evidence for a power limit: Dell sells the 600 W RTX PRO 6000 alone and pairs it only as the 300 W Max-Q, and two 600 W cards beside the 250 W Xeon would leave 50 W of the 1,500 W supply for everything else."),

    # --- generated by scripts/new_twin.py from DellProPlusEarbuds: write the description ---
    "DellPro5WirelessHeadset": ("client", "built",
            "An office headset whose battery is a part you change: Dell's four run times become four currents on one 750 mAh pack, and on the twin's fade estimate a call-heavy week takes the pack to 80% in about four and a half years, more from age than from charging."),

    # --- generated by scripts/new_twin.py from DellProPlusEarbuds: write the description ---
    "DellProKM746": ("client", "built",
            "A keyboard and mouse that run on supercapacitors, not batteries: Dell's three months fixes about 0.2 Wh in the keyboard's cell on the twin's estimates, five seconds of charge buy a day only from the cut-off voltage, and the cell's own leakage takes about a sixth of the run time."),

    # --- generated by scripts/new_twin.py from Dell27Plus4K: write the description ---
    "DellUltraSharp49": ("client", "built",
            "A 49-inch dual-QHD monitor on one USB-C cable whose four fast pairs are spent two ways: Dell's guide lists 8-bit colour over USB-C under either USB-C Prioritization setting, a DisplayPort 1.2 laptop must choose between 60 Hz and a USB 3 hub, and the 10-bit picture with a full-speed 2.5GbE port takes a DisplayPort cable and a second USB-C cable."),

    # --- generated by scripts/new_twin.py from Dell14S: write the description ---
    "Dell15Laptop": ("client", "built",
            "A 15.6-inch laptop sold with one 16 GB memory module in two slots: one module is one channel, so the graphics are named Intel UHD and read 41.6 GB/s where two modules would be named Iris Xe and read 83.2, and Dell's manual lists no two-module DDR5 build."),

    # --- generated by scripts/new_twin.py from DellUltraSharp49: write the description ---
    "DellAlienware27QDOLED": ("client", "built",
            "Two 26.7-inch QD-OLED gaming monitors on one pan that speeds up: the 4K 240 Hz AW2725Q shows 1.5 times finer detail standing still, the QHD 280 Hz AW2725D shows more above about 55 mm/s, and the 4K panel asks the GPU for 1.93 times the pixels a second."),

    # --- generated by scripts/new_twin.py from DellProKM746: write the description ---
    "DellAlienwareProMouse": ("client", "built",
            "A wireless gaming mouse whose two battery figures, 32 hours at 4 kHz and 120 at 1 kHz, fix a line in report rate: 4 kHz saves 0.375 ms of average wait for 3.75 times the drain, and Dell's 0.25 ms is the whole report interval, not the average wait."),

    # --- generated by scripts/new_twin.py from Dell27Plus4K: write the description ---
    "DellAlienware25": ("client", "built",
            "A 320 Hz monitor that runs at 255 Hz over HDMI: the port's ceiling on the pixel clock sets the refresh rate, and the refresh rate sets how fast the picture is drawn, on the twin's estimate of the timing."),

    # --- generated by scripts/new_twin.py from DellPro5WirelessHeadset: write the description ---
    "DellPro5WirelessSpeakerphone": ("client", "built",
            "A battery speakerphone for a meeting table whose 2.5 m pickup range is not its reach: in three estimated rooms every seat past about half a metre is heard mostly as room echo, and an echo canceller with an assumed 128 ms filter leaves the far end's own voice about 11 dB down in an untreated room."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR7615: write the description ---
    "DellPowerEdgeR7715": ("server", "built",
            "One AMD EPYC 9005 socket in 2U with 18 processors on Dell's menu, where a per-core software licence picks the part: on AMD's all-core clocks and Dell's listed prices the 160-core 9845 is cheapest per unit of work with no licence, the 64-core 9575F from about $268 per core per year, and the 16-core 9175F only above about $12,600 (the twin's model)."),

    # --- generated by scripts/new_twin.py from Dell14S: write the description ---
    "DellChromebook14": ("client", "built",
            "A classroom Chromebook with a 45 Wh pack and a 30-unit charging cart on one 15 A circuit: on the twin's estimated school day the pack ends at 38% new and 22.5% at 80% health, ExpressCharge on all 30 draws 1,263 W of the 1,440 W the circuit carries at 80%, and Boost on all 30 asks 1,658 W for up to 20 minutes, over that figure and under the breaker's 1,800 W."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR7715: write the description ---
    "DellPowerEdgeR5715": ("server", "built",
            "A 2U one-socket backup target with twelve 20 TB hard drives in RAID 6: the 8-core processor is enough and the disks set three clocks, about 12 minutes to land a night's new data, about an hour and a half to restore 1 TB and about a week to check every stored chunk, on the twin's drive estimates."),

    # --- generated by scripts/new_twin.py from DellAlienwareArea51: write the description ---
    "DellAlienwareAurora": ("client", "built",
            "A mid-size gaming desktop sold with an RTX 5060 Ti on a 500 W supply where NVIDIA's page asks for 600 W: on the twin's estimates the known build closes at 422 W of the 500, and Dell lists no supply for the RTX 5070 and 5080 builds."),

    # --- generated by scripts/new_twin.py from DellAlienware25: write the description ---
    "DellUltraSharp326K": ("client", "built",
            "A 32-inch 6K monitor whose pixels stop being separable at 390 mm from the eye, against 624 mm for a 32-inch 4K panel: at a desk both pass the 20/20 line, so 6K pays as a 3072 x 1728 workspace drawn four pixels to the dot, and the same picture is compressed on the Thunderbolt 4 cable and not on Mini DisplayPort at UHBR13.5."),

    "DellProPremiumHeadset": ("client", "built",
            "A boomless office headset whose 80-hour and 26-hour run times are one 750 mAh battery at different currents: a call costs about 16 to 17 mA more than music and noise cancelling about 3, and Dell's fifteen minutes on the dock puts back 112.5 mAh, two thirds of a working day."),

    # --- generated by scripts/new_twin.py from DellProKM746: write the description ---
    "DellProKM555": ("client", "built",
            "A keyboard on two AAA cells and a mouse on one AA under one battery claim: Dell's up to 36 months is about 42 \u00b5A from the keyboard and 95 \u00b5A from the mouse on the twin's cell estimates, the keyboard's life is set by the hours it stays awake and not by typing, and the mouse runs out first once it moves more than about half an hour a day."),

    # --- generated by scripts/new_twin.py from DellUltraSharp326K: write the description ---
    "DellUltraSharp34": ("client", "built",
            "Two 34-inch monitors, a 2.5GbE port and a USB hub on one Thunderbolt 4 cable: Dell's guide lists the second monitor at 120 Hz only from a Thunderbolt host and only with the Optimized setting, and on the twin's arithmetic two 8-bit streams take 32 of the link's 40 Gb/s, so the hub's USB gives way and neither panel does."),

    # --- generated by scripts/new_twin.py from DellPowerSwitchS5224F: write the description ---
    "DellPowerSwitchS3248T": ("network", "built",
            "A 1GbE out-of-band management switch whose ports run out before its bandwidth: Dell's port speeds add to 288 Gb/s, half its 576 Gb/s fabric figure, 39 management ports from three racks leave nine free, and every iDRAC still answers while the data fabric is down."),

    # --- generated by scripts/new_twin.py from DellPowerSwitchS5224F: write the description ---
    "DellPowerSwitchS5232F": ("network", "built",
            "A 1U 100GbE spine whose 32 ports are the size of the fabric: two spines hold 16 leaves and four hold 32 at the same 3:1, losing one spine takes half a leaf's uplink with two and a quarter with four, and Dell's pages print three packet rates for the one switch."),

    # --- generated by scripts/new_twin.py from DellProMaxSlim: write the description ---
    "DellProTower": ("client", "built",
            "A 14.6-litre business tower sold with a 180 W Bronze or a 360 W Platinum supply: the same order is built on both, the smaller one leaves about 80 W for a graphics card and refuses a 145 W one, and at the same DC load the Bronze supply keeps more of the wall's watts as heat."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR960: write the description ---
    "DellPowerEdgeR860": ("server", "built",
            "Four sockets and 64 DIMMs folded into 2U on two power supplies instead of four: redundant means one supply carries the whole box, a build that fits one 2,400 W supply at 200 to 240 V does not fit it at 100 to 120 V, and Dell rates the 1,800 W and 2,800 W supplies for 200 to 240 V only."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR7615: write the description ---
    "DellPowerEdgeR6615": ("server", "built",
            "A 1U one-socket AMD server with twelve DIMM slots on twelve channels: 192 GB and 3 TB have the same 460.8 GB/s ceiling, so module size is the only capacity choice, and because no slot is ever spare, growing a full board means taking every module out."),

    # --- generated by scripts/new_twin.py from DellPowerSwitchS3248T: write the description ---
    "DellPowerProtectDM5500": ("resilience", "built",
            "A 2U backup appliance with three capacities that differ: drives fitted, terabytes Dell allows and terabytes licensed. Ten more drives are worth nothing until a 3.84 TB cache SSD is in slot 3, and the last licence step is 16 TB because 256 does not divide by 12."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR6615: write the description ---
    "DDR5DIMM": ("server", "built",
            "One DDR5 registered DIMM from slot power to its first cache line: the board hands it 12 V and its own PMIC makes the 1.1 V rails, the module is two independent 40-bit subchannels sharing one RCD, each returns a whole 64-byte cache line in one 16-beat burst, and two of them double the requests in flight, not the 44.8 GB/s peak a DDR5-5600 module shares with any 64-bit channel at that rate."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR760xs: write the description ---
    "DellPowerEdgeXE8545": ("server", "built",
            "A 4U air-cooled server with four NVIDIA A100 SXM4 GPUs on NVLink and no switch, sold with 40 GB 400 W or 80 GB 500 W modules: the 80 GB build doubles the GPU memory to 320 GB and adds 400 W of GPU heat, and Dell's thermal table takes its room from ASHRAE A2's 35 \u00b0C to 28 \u00b0C, where iDRAC also moves its warning from 38 \u00b0C."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeXE8545: write the description ---
    "NvidiaA100": ("accelerator", "built",
            "One FP32 matrix multiply on an NVIDIA A100, run on the FP32 cores and on the TF32 Tensor Cores: TF32 rounds every input from 24 significant bits to 11, multiplies exactly and adds in FP32, for 156 TFLOPS against 19.5, and on the twin's exact arithmetic the default matmul's error grows about 140 times; whether a program gets it is a library default, which PyTorch turned off for matmuls in version 1.12."),

    # --- generated by scripts/new_twin.py from DellPowerEdgeR760: write the description ---
    "DellPowerEdgeR750": ("server", "built",
            "A 2U two-socket server that loses a boot drive and never stops: the BOSS-S2 card slides out of the back, so the same repair that takes its predecessor down costs no time off."),

    "DellPowerEdgeR740": ("server", "built",
            "A 2U two-socket server that has to be switched off to change a boot drive: the BOSS card is on a riser under the lid, so the repair costs a shutdown, an open lid and a second power-on."),

    "DellPowerEdgeR740xd": ("server", "built",
            "The same 2U server with drives in three places: twelve at the front, four over the processors and two at the back, and the four in the middle are the ones the fans have to answer for."),

    "DellPowerEdgeR640": ("server", "built",
            "The R740's processors and memory in half the height: twenty of them house forty processors in 20U instead of 40U, and give up a hundred card slots to do it."),

    "DellPowerEdgeR650": ("server", "built",
            "A 1U server with three card slots and a RAID controller that uses none of them: the controller sits at the front beside the drives, so all three slots stay for the network."),

    "DellPowerEdgeR660": ("server", "built",
            "Two 350 W processors in one rack unit: under full load the ledger of watts closes on every step, and the fans' own share grows fastest of all."),

    "DellPowerEdgeR7515": ("server", "built",
            "A one-socket 2U AMD server that feeds 24 NVMe drives from one processor: 128 PCIe lanes, 96 for the drives, 32 for the cards, and none stranded on a second socket."),

    "DellPowerEdgeR7525": ("server", "built",
            "A two-socket 2U AMD server where the same connectors carry either a link between the processors or drives: give up one link of four and 32 more lanes reach the devices."),

    "DellPowerEdgeR6525": ("server", "built",
            "A 1U two-socket AMD server whose firmware can cut each processor into one, two or four memory neighbourhoods: the sixteen channels never change, only how far each core has to reach."),

    "DellPowerEdgeR940": ("server", "built",
            "A 3U server that grows from two processors to four by adding a floor: an expansion module with two more sockets and 24 more memory slots sits on top of the first two."),

    # The one-idea twins: shared parts in twinkit/oneidea.py, started by scripts/idea_twins.py --new.
    "DellPowerSwitchZ9864F": ("network", "built",
            "A 2U switch with 64 cages of 800 Gb/s that runs out of ports before it runs out of speed: it can count 320, so splitting every cage into eight leaves 24 cages and 19.2 of the 51.2 Tb/s dark, and leaving 28 whole lights them all."),

    "DellPowerSwitchSN5610": ("network", "built",
            "A 64-port 800GbE switch with one 160 MB buffer for every port: one jammed port may hold 80 MB of it, twice what a divided buffer could give, and each further port that jams shrinks that share, on the twin's sharing rule."),

    "DellPowerSwitchN3248TE": ("network", "built",
            "A 48-port campus switch that joins up to twelve into one with a single name: seven cables join eight switches, and the eighth, from the last back to the first, is what keeps them one when a cable in the middle fails."),

    "DellPowerSwitchN1108EP": ("network", "built",
            "An eight-port switch that needs no socket: it runs on power from the cable to the switch above it, passes on what is left to a phone, a radio or a camera, and goes dark whenever that switch does."),

    "DellConnectrixMDS9396V": ("network", "built",
            "A 96-port Fibre Channel switch divided by number into networks that never meet: production grows by eight ports without a cable moving, a wrong cable becomes a wrong number, and both networks still stop with the one box."),

    "DellPowerPath": ("storage", "built",
            "Multipathing software that benches a path which fails one request in a hundred: nothing reports such a path as broken, a quarter of the traffic keeps meeting it, and three good paths carry all 36,000 requests a second better than four."),

    "DellDiskLibraryDLm8700": ("storage", "built",
            "Disk storage that answers a mainframe as 3,072 tape drives and holds none: a tape marked scratch frees no room until space runs low or its time is up, which is also why one scratched by mistake can still come back."),

    "DellObjectScaleX560": ("storage", "built",
            "Object storage whose third site makes room: the same 24 nodes hold 864 TB in two places and 1,152 TB in three, because the third keeps the other two mixed together, and reading a lost site then means asking two."),

    "DellPowerStore1200T": ("storage", "built",
            "Two storage arrays that keep one volume in two buildings and have settled beforehand which one gives way: when the preferred side burns and there is no witness, everything stops beside a complete copy of the data."),

    "DellPowerScaleSmartConnect": ("storage", "built",
            "One name that sends 600 callers to four storage nodes: with one address a node, a failure puts all 150 callers on one neighbour, and with three addresses a node they go three ways."),

    "DellPowerScaleSmartQuotas": ("storage", "built",
            "Folder limits that promise 500 TB out of 200: nobody ever goes over a limit, and the cluster can still be full for everyone, so the number that matters is the alarm at 75% and the time left after it."),

    "DellRecoverPointForVMs": ("resilience", "built",
            "A copy of a virtual machine that can be wound back to the minute before a mistake: the journal of writes has a fixed size, so one day of heavy writing cuts four days of history to one while it still reads full."),

    "DellPowerProtectDD9410": ("resilience", "built",
            "A backup store with a second controller that does nothing on every good night: when the first dies, about ten minutes are lost and not the night, but only for backup programs that can wait that long."),

    "DellSRDFAsynchronous": ("resilience", "built",
            "Replication that sends writes to a far site in whole sets of about fifteen seconds: when the first site is lost with a set half sent, the half is thrown away, so the far copy is a little old and never torn."),

    "DellDataDomainCloudTier": ("resilience", "built",
            "Old backups moved from a deduplicating store to the cloud: 60 TB go up and 15 TB come free at home, because the rest of their pieces are shared with last night's backup and have to stay."),

    "DellPowerEdgeR260": ("server", "built",
            "A small server 102 mm shorter than the one before it, so a 600 mm wall cabinet closes over its cables: what went with the length is the big disks that slid out, and changing one now means switching the server off."),

    "DellPowerEdgeSmartFlow": ("server", "built",
            "A server front that gives two of ten drive places to the air, so that two 350 W processors can run without liquid in a room of 30 °C: covering the two places is not enough, they have to be open."),

    "DellPowerEdgeXE7100": ("server", "built",
            "Servers of 100 disks and 143 kg, eight to a rack: the rack may stand with all eight, but with its switches and power strips in it the seventh server makes it too heavy to be rolled."),

    "DellPowerEdgeXR8610t": ("edge", "built",
            "A half-height server sled for the 2U XR8000 box: four fit where two tall ones did, with the same processor socket and memory slots, and two of its three card slots are what it gave up."),

    "DellPro14": ("client", "built",
            "A laptop whose USB-C ports are on a small module held by three screws: a worn port costs the module and not the system board, and the board still has to come out to reach it, 34 screws in all."),

    "DellPortableMonitorP1425": ("client", "built",
            "A 14-inch travel monitor with no battery and no power supply: a 65 W charger plugged in through it gives the laptop 45 W, although the screen uses at most 7 of the other 20."),

    "DellConferenceMonitorP5525QC": ("client", "built",
            "A 55-inch meeting-room monitor that carries the room's computer in a holder in its back and powers it: one mains lead feeds the room where there were two, and that one lead then stops everything."),

    "DellMonitorP8624QT": ("client", "built",
            "An 86-inch classroom touch monitor with pixels to spare: a whole worksheet is readable from five of 30 seats, because a letter's height and not its sharpness is what the back row runs out of."),

    "DellPeakShift": ("client", "built",
            "A laptop setting that runs the machine from its battery through the dearest three hours while the cable stays in: a third of the day's energy leaves the afternoon, and whoever unplugs at five leaves with half a battery."),

    "DellPowerManager": ("management", "built",
            "Power limits that put twenty servers behind a 12 kW fuse planned for thirteen: each is promised less, nothing is created, and at month end ten of them ask for 900 W and get 600."),

    "DellLiveOptics": ("management", "built",
            "A free collector that adds up the same minute on every server: 344 virtual machines whose worst minutes add up to 4,454 operations a second need 1,219 together, and the answer is only as good as the week it watched."),

    "DellLifecycleController": ("management", "built",
            "The program on a PowerEdge board that gives a replaced card its predecessor's settings at the next start, and by default its predecessor's firmware too, even when the new card came with a newer version."),

    "DellSystemErase": ("lifecycle", "built",
            "Erasing 90 TB in seconds by making each self-encrypting disk forget its key: the data stays where it was as noise, an old disk still takes hours to overwrite, and nobody can change their mind."),

    "DellContainerStorageModules": ("platform", "built",
            "A Kubernetes add-on that moves databases off a silent server only after asking the storage array whether that server still writes: if not, it is cut off first; if so, nothing moves and a person must look."),

    "DellAX770": ("platform", "built",
            "Two servers that keep every piece of data four times, so that one can be off for an update while a drive dies in the other: the work goes on, and of four terabytes bought one holds something."),

    "DellPowerProtectDDReadyNode": ("resilience", "built",
            "A backup store on an ordinary 2U server that comes in one size, 220 TB: a second box starts knowing nothing, so whatever both of them meet is stored twice, and which jobs go where decides how much."),

    "DellProSmartDock": ("client", "built",
            "A dock with a Wi-Fi radio of its own: a building full of them takes an update at two in the morning with no laptop attached, once each has been introduced by one cable, to a registered PC or a prepared network."),

    "DellLatitude7455": ("client", "built",
            "A business laptop with an Arm processor that runs programs built for Intel by translating them as they go, which cannot be done for a driver: a company's forty programs fall into three piles, and the smallest sets the date."),

    "DellProWebcamWB5023": ("client", "built",
            "A webcam that follows a face by cutting the picture smaller: up to 1.33 times zoom every pixel of a 1080p call is still from the lens, and at 4 times only one in nine is."),

    "DellPro24AllInOnePlus": ("client", "built",
            "An all-in-one PC that lends its screen to a laptop with one cable and one press: the picture changes hands, the keyboard, mouse and camera do not, and nobody promises that the screen works once its own computer has failed."),

    "DellPrecision7875Tower": ("client", "built",
            "A Threadripper PRO tower whose 12-core processor lights up every slot the 96-core one does: the dearest processor adds cores and cache, and not one lane."),

    "DellAlienware27DualResolution": ("client", "built",
            "A 4K monitor that turns into a 1080p one at 360 Hz with a joystick: four dots then act as one, the graphics card draws half as much a second, and the processor gets half the time for each picture."),

    "DellSecuredComponentVerification": ("resilience", "built",
            "A signed list of a server's parts, closed at the factory and compared on arrival: it proves the journey changed nothing, and a year later it cannot tell a thief from your own technician."),

    "DellPowerEdgeR4715": ("server", "built",
            "A 1U one-socket AMD server that stops at 32 cores: on one measured database 24 cores did nine tenths of the 32-core's work, and the last eight cores brought a tenth, or almost a fifth when the data was on the drives."),

    "DellUltraSharp32QDOLED": ("client", "built",
            "A studio monitor with a colour meter in its lower edge that measures and corrects itself at night: the colours are no better than a careful person would get, but nobody has to remember to do it."),

    "DellProEducation11": ("client", "built",
            "A school laptop whose keyboard comes out through the top: nine screws that stay in their holes and one cable, where the mainboard takes 23. One missing key is still a whole keyboard, and Dell's manual lists it as a technician's part."),

    "DellPowerVaultMD2424": ("storage", "built",
            "A shelf of 24 drives with no controller of its own: when its one server dies the data is whole and nobody can reach it until somebody moves two cables to a spare."),

    "DellSecureEnterpriseKeyManager": ("resilience", "built",
            "The keys to a server's drives kept on another machine: a stolen server asks at every cold start and is not answered, and neither is your own when the key server is still dark."),

    "DellProPrecision9T4": ("client", "built",
            "A workstation that runs a 129 GB model 2.8 times as fast with a second 96 GB graphics card: the card adds little speed of its own, and takes away the part that waited in ordinary memory."),

    "DellS3225QC": ("client", "built",
            "A monitor that finds your head and aims five loudspeakers at it, so that a sound can seem to come from beside you: the best seat moves with you, and there is only one."),

    "DellPowerSwitchSN5600D": ("network", "built",
            "A 64-port 800GbE switch with no power supply of its own, fed from the rack's 48 V bar: it is lighter and has fewer parts to fail, and four of them go dark together when the bar does."),

    "DellPowerFlexPublicCloud": ("platform", "built",
            "Block storage on rented servers in three zones of a cloud region: a whole zone can go dark without a restore, because a third of what is rented is kept empty for the new copies."),

    "DellProTravelHubDA326": ("client", "built",
            "A travel hub with no supply of its own that keeps at least 15 W of the charger before the laptop is asked: 100 W becomes up to 85 W, which nobody notices until the charger is a small one."),

    "DellConnectrixMP7850B": ("network", "built",
            "A box at each end of a long storage line that answers \"may I send\" on the near side: a write to a city 1,000 km away takes one journey instead of two, and the second cannot be saved."),

    "DellNetWorker": ("resilience", "built",
            "Backup software whose machine in the middle no longer carries the data: each server sends only what the store lacks, straight to it, and the machine that has almost nothing to do still cannot be missed."),

    "DellAlienware34QDOLED": ("client", "built",
            "A QD-OLED monitor that sets its red, green and blue in a row and not in a triangle: small black letters lose their pink and green edges, with no pixel added."),

    "DellProKB525C": ("client", "built",
            "A keyboard with four meeting keys that only ask: a press passes through Dell's program on the PC and then Zoom or Teams, and since Microsoft closed its way in on 30 June 2026 the keys do nothing in Teams."),

    "DellIntegratedRackController": ("management", "built",
            "A controller that lets a leak in a water-cooled rack drip for up to five minutes: the servers can be shut down before their water is cut, and the price is counted in litres on the floor."),

    "DellPowerProtectDataManager": ("resilience", "built",
            "Backup software that copies a running virtual machine without making it stand still, through a small piece in the host: after an upgrade underneath it falls back to the old way by itself, and nothing turns red."),

    "DellPowerEdgeR9815": ("server", "built",
            "A one-socket server whose sixteen memory slots take the big modules or the fast ones: 4 TB, or 1.6 times the speed and 2 TB, and work that does not fit makes the fast ones the slower choice."),

    "DellConnectrixDS8820B": ("network", "built",
            "A 128G Fibre Channel switch whose optics speak three speeds each: the newest reach back to 32G and leave a 16G server dark, so the part in each port has to match what is at the other end."),

    "DellPro5HeadsetWH527": ("client", "built",
            "An office headset that silences the fan and lets the colleague through: electronics take the low bands, the cushion takes the high ones, and speech is clearest in the gap between them. Dell gives no figures, so the numbers come from similar headsets."),

    "DellConnectrixDS7730B": ("network", "built",
            "A Fibre Channel switch that carries 128 links through 112 holes, because sixteen holes take an optic with two links in it: more fits on the same front, and one repair darkens both."),

    "DellProActivePenPN526": ("client", "built",
            "A pen that sends five kinds of signal because every laptop screen listens for one: a pen of the wrong kind leaves no mark and no message, and on one of the five the battery lasts eight months instead of twelve."),

    "DellXPS16CreatorEdition": ("client", "built",
            "A laptop with one soldered memory for processor and graphics, divided by a setting: at 128 GB it holds a language model no laptop graphics card could, and at 32 GB it has less room than an ordinary laptop with a card."),

    "DellAIOpsIncidentManagement": ("management", "built",
            "A service that folds one night's 1,700 messages into three tickets: rules decide what counts as alike, and a rule that is too loose folds two troubles into one, which is worse than a ticket too many."),

    "DellPowerEdgeR8815": ("server", "built",
            "A 1U server for 4.9 petabytes in twenty drives: the space is saved every day, and on the day the box dies the others need more than a day of full network to give every piece a second home again."),

    "DellEnterpriseSONiC": ("network", "built",
            "Switch software made of ten separate parts around one small database: seven can be restarted while the chip forwards from the table it has, and three stop the traffic because the table is written anew."),

    "DellOpenManageAnsible": ("management", "built",
            "Modules that are told how 200 servers should be and not what to do: running the same file twice changes nothing the second time, and a mistake in the file reaches all 200 just as surely."),

    "DellAlienware25QDOLED": ("client", "built",
            "A gaming monitor, announced for early 2027, with a button that stretches an almost square picture across the screen: every target gets a third wider, and sixteen degrees of the world at the edges are gone."),

    "DellPowerSwitchSN5400": ("network", "built",
            "A 64-port 400GbE switch that can look at 33.3 billion packets a second: it keeps its cables full down to packets of about 76 bytes, where a switch with the same ports needs about 300."),

    "DellProPrecision9T6": ("client", "built",
            "A tower with room for five 300 W graphics cards and a supply that gives its 2,400 W only from 200 V up: at an American office's 120 V it gives 1,500 W, which feeds three of the five."),

    "DellDataDomainVirtualEdition": ("resilience", "built",
            "A backup store in the cloud that keeps data on cheap storage and its list on fast disks: the better the data squeezes, the sooner the list is full, with half of the cheap storage still empty."),

    "DellOpenManageVMware": ("management", "built",
            "A cluster of eight servers updated one at a time while the virtual machines move out of the way: nobody notices, as long as the other seven have room for the eighth one's work."),

    "DellOptimizer": ("client", "built",
            "A laptop that locks a minute after its camera sees no face: far better than a timer when you leave, and wrong when you have only turned your head."),

    "DellChromebook11": ("client", "built",
            "A school laptop whose last update is fixed at June 2036 whenever you buy it: the ten years run in the shop and the store room too, so buying late buys less."),

    "DellTechDirect": ("management", "built",
            "A form that orders a spare part in up to three minutes where a call takes 27 on average: nobody checks your guess, so it suits the faults you have seen before, and a wrong part costs at least another day."),

    "DellSafeDataAbsolute": ("resilience", "built",
            "A watching program that comes back after the disk is wiped or replaced, because a small part of it sleeps in the firmware: it wakes only if somebody installed the program once before the laptop was lost."),

    "DellPowerScaleA3100": ("storage", "built",
            "A storage box whose disks lie four to a drawer: pulling a drawer to change one disk takes four away, but each belongs to a different group, so every group misses one, can bear another, and all files stay readable."),

    "DellPowerCoolERDHx": ("facility", "built",
            "A rack that breathes its own air in a circle through a cooler in its door: the air may stay near 40 degrees, so water of 34 is cold enough, and there is no room to help out when the door stops."),

    "DellMouseMS526C": ("client", "built",
            "A mouse with a fingerprint reader that Windows' strictest sign-in accepts, because it compares the finger itself and carries a certificate from the factory: at another desk you are back to your PIN."),

    "DellCloudSnapshotManager": ("resilience", "built",
            "Cloud backup by label: a machine made on Tuesday with the right word is saved that night, and one with a spelling mistake is passed over while the nightly report shows no errors."),

    "DellSmartFabricStorageSoftware": ("network", "built",
            "A register for storage over Ethernet: sixty servers ask one address and each gets its own list, instead of 480 entries typed by hand, but it gives out addresses and guards no door."),

    "DellOpenManageMobile": ("management", "built",
            "A phone that sets up a server with no network address yet, over a short-range radio that wakes only when somebody presses a button on the front: whoever ordered the server without the radio fetches the trolley."),

    "DellStorageResourceManager": ("storage", "built",
            "A program that asks the array and the server about the same terabyte: one knows what was given away, the other what is used, and between the two answers lies the space nobody missed."),

    "DellDataSearchEngine": ("platform", "built",
            "A search by meaning over a hundred million passages that keeps notes 29 times shorter than the originals in memory, and opens thirty originals from disk to put ten answers in order; very large collections need more."),

    "DellPCaaS": ("lifecycle", "built",
            "Laptops that are rented for three years and go back while somebody else still wants them: the same machine works longer in all, and one forgotten in a drawer goes on costing rent."),

    "DellStorageDirect": ("resilience", "built",
            "A backup that goes from the array straight to the backup store with no server in between: volumes no longer need the porter, and file shares still do."),

    "DellE2426H": ("client", "built",
            "An office monitor that still has a VGA socket, on which the picture arrives without pixels: the monitor must guess where each of 1,920 begins, and a guess two too long leaves upright bands of blur."),

    "DellUniversalDockD6000S": ("client", "built",
            "A dock that puts three screens on any USB socket by having the laptop's processor squeeze and send only what changed: nearly free for office work, and not for a film on every screen."),

    "DellCloudLink": ("resilience", "built",
            "Keys for encrypted virtual machines that are handed out only to a call from an approved network: a stolen copy stays noise, and your own machines wait too if you change their addresses."),

    "DellSupportAssistBusiness": ("management", "built",
            "A program that sends for the spare disk while the laptop still works, because the signs look bad: a strict rule misses some disks and a lenient one replaces healthy ones, and no line gets rid of both."),

    "DellUnispherePowerMax": ("storage", "built",
            "The screen that gives each group of volumes on a PowerMax a rank: a full array can't work harder, so it keeps the top rank quick by making the lower ones wait, and the lowest wait a little even when it is idle."),

    "DellXCCoreXC770": ("server", "built",
            "A server for a Nutanix cluster that keeps a virtual machine's data on its own disks: when the machine moves, the data stays behind and only what is asked for follows, once."),

    "DellRepositoryManager": ("management", "built",
            "A program that packs firmware for servers that may never go online: of thousands of packages it takes the few dozen that fit, and the suitcase is right only on the day it is packed."),

    "DellSE2726HGS": ("client", "built",
            "A monitor that shows a new picture every 4.17 ms while its Fast setting needs 5 ms to turn a point: all 240 pictures are there, and not one of them is ever finished."),

    "DellWyseManagementSuite": ("management", "built",
            "Settings for a thousand thin clients spoken in six layers, from the whole company to one person: where two layers differ the nearest one wins, and an old exception wins over a new rule."),

    "DellProPrecision516S": ("client", "built",
            "A workstation whose 70 Wh battery outlasts its 96 Wh sister's by 13 hours of office work, with a thrifty processor and no graphics card, OLED screen or second drive: until a scene has to be drawn, which takes 2.7 times as long."),

    "DellDataProtectionAdvisor": ("management", "built",
            "A program that lays the list of machines beside the list of backups: a machine nobody ever told the backup about has no failures in any report, because no backup was ever tried."),

    "DellDataProcessingEngine": ("platform", "built",
            "An engine that cuts a large table into pieces for twenty workers: one customer with a hundred times the orders makes one piece huge, and nineteen workers wait for it unless the engine notices that piece and cuts it again."),

    "DellDisplayPeripheralManager": ("client", "built",
            "A free program that passes one keyboard to a second computer over the office network: it works while a copy runs at the other end, and is gone while that computer restarts and waits for a key."),

    "DellProAIStudio": ("platform", "built",
            "One name for a language model on laptops with three makers' chips: each fetches the file made for its own chip, and where the shelf has none for that chip the same name brings nothing."),

    "DellPowerProtectBackupServices": ("resilience", "built",
            "A copy of a company's mail in another cloud: Microsoft deletes a leaver's mailbox 30 days after the licence goes, and the copy doesn't care who still has a licence, as long as its own subscription is paid."),

    "DellPowerScalePA110": ("storage", "built",
            "A box without drives that joins a storage cluster to answer from memory: it is quick with what somebody has asked for before, and only one more pair of hands with everything else."),

    "DellUSBCAdapter280W": ("client", "built",
            "A USB-C charger with 40 W more than the plug's rules allow: any device gets up to 240 W, only Dell's own large machines get all 280, and another maker's best charger is at least 40 W short for them at full load."),

    "DellCommandSecureBIOS": ("management", "built",
            "Signed orders for the settings below Windows: a thousand PCs hold a pattern that checks the seal and cannot make one, so what is stolen from any of them opens nothing."),

    "DellPowerEdgeXE9785": ("server", "built",
            "An air-cooled server with eight graphics chips that stands ten units tall: two of them use up an ordinary rack's power, so the height costs nothing until the room gets more."),

    "DellAvamar": ("resilience", "built",
            "A backup that asks headquarters about each piece before sending it: a branch's terabyte is saved in full every night over a thin line, and has to come back whole when you need it."),

    "DellTrustedUpdateExperience": ("management", "built",
            "Dell's updates for a PC come together on one known day a month: twelve repairs cost one restart, and a repair that is finished early waits for the date while the hole it closes stays open."),

    "DellVirtualStorageIntegrator": ("storage", "built",
            "A plug-in that lets VMware's administrator hand deleted space back to the array at once: 4 TB are free in one book and in use in the other until somebody reads it out, and what Windows deletes on a thick disk stays unseen."),

    "DellLatitude7350Detachable": ("client", "built",
            "A tablet with its processor behind the glass that works faster on a table than in your hands: a back that is fine for a table is too hot for a palm, so the chip is held back."),

    "DellProSupportInfrastructure": ("management", "built",
            "A repair contract whose four hours start when the fault has been found on the telephone and not when the server stops: a machine that reports itself shortens the part that nobody promised."),

    "DellDataOrchestrationEngine": ("platform", "built",
            "Software that lets a half-trained program sort ten thousand pictures and asks people only where it hesitates: they see far fewer, and never the ones where it is sure and wrong."),

    "DellMonitorP2424HT": ("client", "built",
            "A touch monitor that takes its picture in by one road and sends your finger out by another: over HDMI the second road is a cable of its own, and it may end at a different computer."),

    "DellKeepYourHardDrive": ("lifecycle", "built",
            "A paid right to keep a broken drive: it can no longer be wiped, it mustn't be smashed if it has to go back, and once it stays with you, looking after it is yours too."),

    "DellPowerSwitchS4348T": ("network", "built",
            "A switch that gets ten gigabits out of the copper cables already in the walls: no hole is drilled, and a chip at each plug works hard all day, so it draws nearly twice what the fibre version does."),

    "DellSupportAssistOSRecovery": ("resilience", "built",
            "A repair system in a room of its own on a PC's drive: when the drive itself is dying the firmware fetches the same helper from Dell over the network, and your files are not in it."),

    "DellInsightIQ": ("storage", "built",
            "A program that records how a storage cluster is doing and presses ten minutes into one entry after a day: it remembers how high a peak was, and can no longer say how long it lasted."),

    "DellEnterpriseHub": ("platform", "built",
            "A site that gives a model, a server and tested settings, and counts only answers that come in time: the same server is good for 1,024 people with short questions and 128 with long texts."),

    "DellMonitorP2425E": ("client", "built",
            "An office monitor with 1,200 lines where its sister has 1,080: menus take the same number of lines on both, so all of the extra goes to the page, and a film gets two black bars."),

    "DellOpenManageServiceNow": ("management", "built",
            "A link that turns server faults and Dell's support cases into help-desk tickets every 15 minutes: without it three lists about one broken disk soon disagree, and when its password runs out an empty list looks like a good week."),

    "DellIntegratedRack5000": ("facility", "built",
            "An AI rack that keeps the usual 19 inches: every switch and ordinary server still fits beside the graphics servers, and the price is height, because the same eight cards stand 174 mm tall instead of 140."),

    "DellAlienwareProKeyboard": ("client", "built",
            "A wireless keyboard that runs 798 hours with its lights off and 72 with them on, by Dell's figures: about nine tenths of the battery goes into being looked at."),

    "DellSmartFabricServices": ("network", "built",
            "Switches that find each other and make over 99% of a rack's settings by themselves, by Dell's claim: in return only a short list of commands works, and leaving the mode deletes everything they set."),

    "DellLogisticsOnlineInventory": ("management", "built",
            "A cupboard of spare parts on your own site: the repair happens in minutes and the waiting comes afterward, for the shelf, as long as somebody scans every part out."),

    "DellSafeSupplyChain": ("lifecycle", "built",
            "Tape on the box and a seal on the pallet that remember being opened: they lock nothing, and they tell you nothing if nobody at the door looks."),

    "DellSoundbarSB725": ("client", "built",
            "A speaker bar under the monitor that keeps the office's noise out of your call: the far end thinks you are alone, while four of twelve colleagues can now follow both sides."),

    "DellCableManagementArm": ("server", "built",
            "A folding arm that lets a running server be pulled out with all its cables on, so nothing is unplugged to reach the lid; in return it hangs in front of whatever is changed from the back."),

    "DellConnectedProvisioning": ("lifecycle", "built",
            "A laptop that gets its company's programs in the factory, so only half a gigabyte is left for the first morning, unless the box has waited more than six months and everything may have to be loaded again."),

    "DellPowerScaleCloudPools": ("storage", "built",
            "Old files sent to cheaper storage in the cloud, with a slip of 8 KB left under the same name: the folder looks complete, also on the day when the cloud can't be reached."),

    "DellPowerSwitchS5296F": ("network", "built",
            "A 96-port switch that can serve two racks from one box: one thing to buy and to name, and one restart that silences both racks unless every server is also plugged into a second."),

    "DellIncidentRecoveryRetainer": ("resilience", "built",
            "Hours of an incident team bought before anything happens: on the bad morning nobody has to be found and no contract signed, and after a quiet year what wasn't used is gone."),

    "DellAccidentalDamage": ("lifecycle", "built",
            "Cover for coffee and stairs that forgives one mishap a year: five years are five vouchers, and an unused one doesn't help in a clumsy year."),

    "DellPowerSwitchE3224F": ("network", "built",
            "A switch with 24 sockets for glass fibre that reaches a gatehouse kilometres away, where copper ends after 100 m: it brings the network there and no electricity."),

    "DellAlienwareAW3226Q": ("client", "built",
            "A 4K gaming monitor that stops at 165 pictures a second where Dell's dearer one shows 240: in the heaviest games the graphics card draws about 40, and both screens show the same 40."),

    "DellProSlimPlusXE5": ("lifecycle", "built",
            "A desktop that stays the same for up to five years, for makers who build it into a device that was approved with exactly this PC: what it sells is time in which nothing changes."),

    "DellVirtualEdgePlatform1400": ("edge", "built",
            "A small box that becomes a router or a firewall by loading a program: a shop changes its trade from afar, and up to sixteen cores have to be enough for all of them together."),

    "DellRackConsoleFPM185": ("management", "built",
            "A screen and keyboard in a drawer one unit high for sixteen servers that have none: it needs no network, and it shows one of them at a time."),

    "DellBreakoutCable100To25": ("network", "built",
            "A cable that turns one 100G switch port into four 25G links for four servers: each has a port of its own, but one damaged wire means pulling the plug that all four share."),

    "DellRuggedControlCenter": ("client", "built",
            "A key that makes a rugged laptop go dark, silent and off the air while it works on: it switches off what is ticked in a list, and nothing that somebody forgot to tick."),

    "DellDataDomainRetentionLock": ("resilience", "built",
            "A lock on backups that knows no password: until its date nobody deletes them, not a thief, not the administrator, so a store that was locked full by mistake can only wait."),

    "DellPowerStore500T": ("storage", "built",
            "The smallest PowerStore gives all 25 front slots to data: it keeps the newest writes in memory guarded by a battery, where its larger sisters spend four slots on special drives."),

    "DellPERCS160": ("server", "built",
            "RAID made by a program on the server's own processor: every write goes to two drives with no card to buy, and as delivered it says done only when the drives have it, because its memory forgets in a power cut."),

    "DellManagementPortal": ("management", "built",
            "Every PC gets a BIOS password of its own that nobody has to know: one leaked password opens one PC and not a hundred, and the passwords stay in the PCs even when the list that knows them is gone."),

    "DellProSmartcardKeyboardKB813": ("client", "built",
            "A keyboard with a slot for the badge that also opens the canteen door: whoever leaves takes it along, and the PC locks, once somebody has told Windows to do that."),

    "DellPowerScaleSyncIQ": ("storage", "built",
            "A program that makes a folder in another town match this one at set times: it brings new files over and carries out deletions just as faithfully, mistakes included."),

    "DellMainframeZDP": ("resilience", "built",
            "Pictures of a mainframe's disks every few minutes in up to 1,024 fields: halving the gap between them halves how far back they reach, unless you give them more fields."),

    "DellTransceiver100GSR12": ("network", "built",
            "A transceiver that sends light both ways through each of two fibres: twelve strands already in the building carry six 100G links, where the usual kind uses up all twelve for one."),

    "DellDataDestruction": ("lifecycle", "built",
            "A service that shreds a room full of old drives and lists each one: the list proves what was destroyed, and only a list the company wrote itself beforehand can show the drive nobody brought."),

    "DellClientDeviceManager": ("management", "built",
            "A program that shows most PCs only updates older than fourteen days, while a small group takes each at once: a bad one breaks six PCs and not a hundred, and an urgent repair waits just as long."),

    "DellMigrate": ("lifecycle", "built",
            "A program that carries ten years of files and settings to a new PC over the home network: the programs themselves stay behind, and the old PC may already be wiped when you notice."),

    "DellImageAssist": ("management", "built",
            "One finished Windows for every model in the company, built on a PC that has no real parts: it fits everywhere because the drivers are missing, so somebody has to add them at the end."),

    "DellOS10ZeroTouch": ("network", "built",
            "New switches that ask the network for their settings and follow the answer: forty are ready with nobody there, a wrong digit in the file reaches all forty, and a stranger's laptop can answer too."),

    "DellProRugged10Tablet": ("client", "built",
            "A small rugged tablet with one bay for a scanner, a network socket or nothing: every other socket is behind a cover, so in the rain it can do only what is in the bay."),

    "DellCreatorEditionDesktop": ("client", "built",
            "A small Windows desktop whose 128 GB are shared by a language model and every other program: its Linux sister has fast sockets for joining a second box, and this one has none, so a model larger than its memory is refused."),

    "DellMetroNode": ("storage", "built",
            "A pair of servers between the hosts and the storage, so that an old array can be swapped for a new one at noon: one last interruption lets them in, and every byte goes through them from then on."),

    "DellPowerScaleSnapshotIQ": ("resilience", "built",
            "Snapshots that keep hold of what somebody deletes: a mistake can be undone for a week, and whoever clears out 40 TB to make room gets none of it back until the last snapshot that holds it runs out."),

    "DellServerConfigurationProfile": ("management", "built",
            "One server's settings in a file that makes nineteen others like it: written as a clone, the file also resets the disks, so a server that has been working for months comes back set right and empty."),

    "DellTransceiver10GBaseT": ("network", "built",
            "A small module that gives a fibre switch an ordinary network socket: it looks like the one in the wall and carries 10 Gb/s over 30 m, where a socket built into a switch does 100."),

    "DellHuddleMonitorP4326QEB": ("client", "built",
            "A meeting-room monitor with camera, microphones and speakers built in: the picture of the far end of the table can be made larger, and the microphones still reach only the three metres Dell tested."),

    "DellPowerEdgeStaticRails": ("server", "built",
            "Rails that hold a server like a shelf and not like a drawer: they are the only ones that fit a rack with two posts, and every repair under the lid means taking the server out."),

    "DellIDRACLockdown": ("management", "built",
            "A lock on a server's settings and firmware that stops even its administrator until it is taken off: it stops the mistake at two in the morning, and the urgent update just as well."),

    "DellPowerMaxDataReduction": ("storage", "built",
            "Storage that leaves the busiest data unpacked and packs the quiet data twice: it gives away room for speed, and loses the bet on the day the old books are opened."),

    "DellDataDomainInstantAccess": ("resilience", "built",
            "Virtual machines that start straight from their backup while the storage is being repaired: nothing is copied back first, but there are only 64 places, and they are lent for seven days."),

    "DellPowerScaleF210": ("storage", "built",
            "A cluster of small file-storage boxes that sets one box's worth of room aside for a failure, whether there are three boxes or nine: a third of the room with three, a quarter with four, an eighth with eight."),

    "DellPro13TwoInOne": ("client", "built",
            "A thin laptop with its memory soldered on: enough today and too little in year four, when nothing can be added, while its USB-C sockets come out with screws."),

    "DellQSAAdapter": ("network", "built",
            "A metal sleeve that lets a small plug into a large switch port: it uses one of the port's four lanes, and the other three stay dark for as long as it is in."),

    "DellPowerScaleSmartLockCompliance": ("resilience", "built",
            "File storage that gives up its all-powerful administrator for good while it is being set up, so that nobody can delete a locked file early; an owner who changes their mind needs a second cluster."),

    "DellIDRACVirtualMedia": ("management", "built",
            "A disc on your laptop that a server in another city takes for its own drive: every file crosses your home line, and closing the lid pulls the disc out."),

    "DellLongLifeBattery": ("client", "built",
            "A second laptop battery for $20 more that holds no more than the ordinary one: nothing to notice in the first year, and in the third it still lasts a working day, on figures that are only partly Dell's."),

    "DellMixedUseDrive": ("storage", "built",
            "A server drive that shows 3.2 TB of the flash its sister sells as 3.84: the hidden part keeps it from wearing out, so what you buy is years and not room."),

    "DellTPMModule": ("resilience", "built",
            "A small card that ties a server's secrets to one board: a thief gets nothing, and after an honest repair the server asks for a number that somebody had to write down."),

    "DellIDRACSharedPort": ("management", "built",
            "A server's repair computer sharing the server's own network socket: it saves a cable on every ordinary day, and on the day the network fails both are out of reach."),

    "DellCompactKeyboardKB740": ("client", "built",
            "One small keyboard for a PC, a laptop and a tablet: it saves the space of two, and sooner or later a sentence is typed into the wrong one."),

    "DellWebcamWB526": ("client", "built",
            "A webcam that bends down to show the paper on your desk and pulls the slanted picture straight: the far edge gets bigger and no sharper, and you are gone meanwhile."),

    "DellME5AutoTiering": ("storage", "built",
            "Storage that carries busy data to its fast disks by itself, at 16 MB a second at most: a new project understood by first coffee has fast disks the next morning."),

    "DellFaultResilientMemory": ("server", "built",
            "A setting that keeps an eighth of a server's memory twice, for the one program that forty virtual machines stand on: a bad spot there stops nothing, and the forty themselves are as exposed as before."),

    "DellForeignCardCooling": ("management", "built",
            "A server that blows hard at a card it doesn't recognise, because it can't know what the card needs: the noise can be turned off slot by slot, and then nobody is watching that card."),

    "DellSpeakerphoneSP325": ("client", "built",
            "A speakerphone that never runs empty because it hangs on a laptop by 75 cm of cable: where the laptop's owner sits decides who at the table is heard."),

    "DellOneFSSmallFiles": ("storage", "built",
            "A nightly job that packs many small files into large boxes, because a small file is kept three times and a box needs only about a quarter extra for protection: no file gets smaller, and there is more room."),

    "DellHBA465i": ("server", "built",
            "A card that hands sixteen disks to the server just as they are: right for software that keeps its own copies, and without such software each disk stands alone and nobody says so."),

    "DellOnsiteDiagnosis": ("lifecycle", "built",
            "A service that sends somebody to find the fault, so that nobody in the branch has to open the server: it saves the hours on the telephone and often costs a second visit."),

    "DellTelecomAutomationSuite": ("edge", "built",
            "A program that keeps ten thousand servers as the plan says and doesn't ask why one is different: a repair made at night is undone in the morning unless the plan is changed too."),

    "DellAlienwareProHeadset": ("client", "built",
            "A gaming headset with two radios that listens to one at a time: while it plays the game the telephone doesn't exist for it, and its noise cancelling takes away the buzzing on the table."),

    "DellOneFSTransferLimits": ("storage", "built",
            "A mark at which the nightly job that moves old files to the archive stops: no file ends up where nobody would look, and what didn't fit stays on the fast disks until somebody notices."),

    "DellControlledTurbo": ("server", "built",
            "A setting that gives up the processor's top speed so that its clock stops changing: the best answer comes a little later, and the late ones no longer come late."),

    "DellChassisIntrusion": ("resilience", "built",
            "A switch under a server's lid that remembers being opened, even with the plug out: it lives on a coin cell, and once that is flat such an opening leaves no trace, while the log still looks complete."),

    "DellUplinkFailureDetection": ("network", "built",
            "A switch that puts out forty good lights when its own way up is dead, so that the servers take their other cable: it helps only if the other switch still has a way out."),

    "DellSafeShutter": ("client", "built",
            "A laptop shutter that closes by itself when the call is over: the lens is really covered all day with nobody thinking of it, and it opens for any program that is allowed to ask."),

    "DellPERCPatrolRead": ("storage", "built",
            "A weekly reading of every disk that finds bad spots while the other disks can still mend them: the same spot found after a disk has died can't be put right any more."),

    "DellStormControl": ("network", "built",
            "A counter that drops a flood of broadcast calls after a set number a second: the network lives, a few honest questions are thrown away too, and the wrong cable is still in."),

    "DellMatchedPowerSupplies": ("server", "built",
            "Two power supplies that have to be alike: a stronger spare blinks five times and is turned off by the server, and pulling the old one to make a new pair can leave it dark."),

    "DellOwnershipTransfer": ("lifecycle", "built",
            "A repair contract that stays with the laptop while its paper names the old owner: five minutes on the day of the sale, or two paid years that wait for a form."),

    "DellPremiumPanelExchange": ("client", "built",
            "A promise that changes a monitor for a single dot that is always lit and keeps one with several that are always dark: it counts what a fault does to the eye."),

    "DellLACPFallback": ("network", "built",
            "A switch that opens one of two joined cables for a server too new to speak: after 15 silent seconds it makes an exception, so that the server can fetch the system that will speak."),

    "DellPowerScaleAccessZones": ("storage", "built",
            "A wall through one storage cluster so that number 1001 is one person again: two firms with their own lists of people share the disks and never each other's files."),

    "DellNVMePrepareToRemove": ("server", "built",
            "A button that asks the operating system to let go of a fast drive before you pull it: a lamp blinks when it is safe, if the drive is idle and a small helper program was ever installed."),

    "DellExtendedBatteryService": ("lifecycle", "built",
            "A cover that pays for a worn-out laptop battery once and ends on the day the new one arrives: a battery that fails early uses up years that were already paid for."),

    "DellIDRACHeatAllowance": ("management", "built",
            "A server that keeps a book of the last year's warm hours: one hour in ten may be warmer than usual and one in a hundred hotter still, and no single hour is ever the mistake."),

    "DellSFlow": ("network", "built",
            "A switch that shows a counting computer one packet in 32,768: enough to know within half a minute who fills a busy line, and almost never enough to show a visitor who sent only a few."),

    "DellComfortViewPlus": ("client", "built",
            "A monitor that moves its blue light out of one narrow band and doesn't turn it down: the page stays white, so nobody switches it off, and the certificate measures a share and not an amount."),

    "DellPERCCapacityExpansion": ("storage", "built",
            "A disk added to a full array while people work: every stripe is picked up and laid down again over four disks, and it all takes longer than anybody expects."),

    "DellDataDomainLowBandwidth": ("resilience", "built",
            "A setting for a very thin line between two backup stores: it finds a stored page that is nearly the same and sends only what changed, which halves the load on a thin line and costs time on a fast one."),

    "DellPowerVaultME5284": ("storage", "built",
            "A storage box with 84 disks standing in two drawers: to change one, 42 slide out together and the healthy ones go on working, but the drawer has to be shut again within two minutes."),

    "DellPrecision7960Tower": ("client", "built",
            "A workstation whose project lives on drives that slide out of its front: at night they go in a safe, and what may stay on the desk is the copies that programs left on the system drive."),

    "DellPERCReplaceMember": ("server", "built",
            "A RAID card that copies a failing disk while it still runs: one disk is read and not three, the array never stands without protection, and if the old disk dies halfway everything has to be worked out after all."),

    "DellPortSecurity": ("network", "built",
            "A switch socket that lets in one device by its address and turns away the next: it stops the box somebody brought from home, and can't tell a stranger who uses the same address."),

    "DellPowerStoreImport": ("storage", "built",
            "A volume that moves to a new storage array while programs go on using it: both arrays get every write until somebody says done, so until then you can still turn back."),

    "DellAutoOnTime": ("client", "built",
            "A BIOS setting that starts a room full of computers before anybody comes: it knows the time and the day of the week, not the holidays, and nothing about turning them off again."),

    "DellIDRACCertificateEnrollment": ("management", "built",
            "A thousand servers that renew their own certificates before they run out: nobody types one by hand any more, and if the office that issues them closes, nothing stops for two weeks, until the certificates run out one after the other."),

    "DellIDRACVideoCapture": ("management", "built",
            "A server's management chip that films its last three starts and its last crash: in the morning you can read what the screen said at night, unless a fourth start has taped over the first or somebody restarted the chip before looking."),

    "DellPortSignIn": ("network", "built",
            "A switch that asks each device who it is before it may say anything else: a printer that can't answer waits about 90 seconds and is then looked up by its address, and if the sign-in server is down nobody gets in."),

    "DellPowerStoreVolumeGroup": ("resilience", "built",
            "Five volumes of one database photographed in the same instant: five good pictures taken one after another don't fit together, and a group gives one picture that does."),

    "DellOneFSWritableSnapshots": ("storage", "built",
            "Ten testers who each get ten terabytes of their own out of the same ten: only what they change takes room, and the old state can't be thrown away until the last of them has finished."),

    "DellMonitorOffCharging": ("client", "built",
            "A monitor that goes dark when you press its button and goes on charging the laptop: handy overnight, and the one button doesn't turn off everything behind it."),

    "DellPowerStoreWriteProtect": ("storage", "built",
            "A storage array that refuses every write, from every server, when its last space is gone: everything can still be read, and deleting helps only hours later, once the deleted space has been collected."),

    "DellDHCPSnooping": ("network", "built",
            "A switch that believes an offer of a network address only if it comes through a door marked as trusted: a stranger's box is ignored, and so is the real server if nobody marked its door."),

    "DellDriveBlank": ("server", "built",
            "A piece of plastic that closes an empty drive slot: air takes the easiest way, so open slots draw it away from the drives, and even fans at twice the speed don't make up for it in this simple model."),

    "DellDataDomainEncryption": ("resilience", "built",
            "A backup store that encrypts what arrives from now on: the old backups stay readable on the disks until somebody orders a cleaning run that writes them all again."),

    "DellWirelessRadioControl": ("client", "built",
            "A laptop that turns off its Wi-Fi as soon as a network cable is in: it is never on two networks at once, and it doesn't ask whether the cable leads anywhere."),

    "DellPERCInitialization": ("storage", "built",
            "A new disk array that can be used after a minute because only its beginning has been cleared: the rest is done behind your back for days, while you already work on it."),

    "DellPortMirroring": ("network", "built",
            "A switch that sends a copy of one line to a watching computer: a busy line carries traffic both ways, the copy has one way to go, and what doesn't fit is missing from the recording and not from the line."),

    "DellOneFSSMBEncryption": ("resilience", "built",
            "File storage that encrypts the line to every computer that can do it: one switch then decides whether old computers that can't are let in unsealed or turned away."),

    "DellBIOSUpdateBitLocker": ("client", "built",
            "A firmware update that looks to the lock on the disk like a break-in: delivered one way the lock is paused first, and delivered another way the PC stops and asks for 48 digits."),

    "DellCableLock": ("client", "built",
            "One kind of cable lock bought for a whole office: it holds the laptops and falls out of the monitors, because the two have slots of different shapes."),

    "DellNICPartitioning": ("server", "built",
            "One network port that shows a server four, each with a share that nobody can take from it: the shares hold for what the server sends, and a guest moved in from another server still pushes its disks aside."),

    "DellSwitchMTU": ("network", "built",
            "Two switches between a server and its storage, replaced and never set for large packets: the ping comes back, the disk is visible, and every file vanishes, because all that was tested is small."),

    "DellOneFSSmartFlash": ("storage", "built",
            "Flash in a storage node that catches what its memory has just dropped: on its first day it is empty and nothing is faster, after some days repeated reading is, and it outlives a restart that empties the memory."),

    "DellWakeOnLAN": ("client", "built",
            "A call over the network that starts a sleeping PC at two in the morning: the network chip has to stay a little awake to hear it, and the setting that saves the most power puts that to sleep too."),

    "DellDesktopDustFilter": ("client", "built",
            "A PC that reminds you to clean its dust filter by counting days: it doesn't measure dust, so a clean office and a workshop get the same note, and so does a PC with no filter in it."),

    "DellUSBPowerShare": ("client", "built",
            "A laptop that charges your phone from its own battery while it sleeps and stops at a line you set; shut down and without its charger, it gives the phone nothing."),

    "DellSpanningTree": ("network", "built",
            "Switches joined in a ring that leave one good cable unused on purpose: used, it would let messages circle for ever, and when another cable breaks it opens, within milliseconds if the break is plain."),

    "DellOneFSSmartDedupe": ("storage", "built",
            "A job that finds data stored twice long after it was written: the first round takes weeks, the space comes back only then, and not at all while an old snapshot holds the blocks."),

    "DellPowerLossThrottle": ("server", "built",
            "A server that brakes its processors the moment one power cord is out, so that the other supply isn't overloaded: it slows down for a while, and with one early firmware it stayed slow after the cord was back."),

    "DellDynamicBacklightControl": ("client", "built",
            "A laptop screen that turns down the lamp behind a dark picture and opens the picture wider, so it looks the same: one small white window needs the whole lamp again, and the screen seems to breathe."),
}

#: Former directory names. scripts/dev.sh and scripts/smoke.sh accept them, so a
#: link or a habit formed before a rename still lands on the component.
ALIASES: dict[str, list[str]] = {
    "NvidiaVeraRubinNVL72": ["NvidiaVeraRubinNVL144"],
    "NvidiaQuantumXPhotonics": ["NvidiaSpectrumXPhotonics"],
    "DellPowerScaleAzure": ["DellAPEXFileAzure"],
}

#: Every scaffold and every archived spec carries a dated decision, so a row in
#: the table is never a spec nobody has looked at since it was written.
#: name -> (date decided, decision, why). Decisions: build | keep | archive.
SCAFFOLD_DECISIONS: dict[str, tuple[str, str, str]] = {
    "DellObjectScale": ("2026-11-25", "build",
        "Object storage is the one storage idea no built twin carries; built from its spec in November 2026."),
    "DellTelecomBlocks": ("2026-11-25", "keep",
        "PhysicsLifecycle carries its numbers and the XR8720t and XR9700 twins its hardware, but no narrative twin "
        "tells the Open RAN block story. Build when a telecom round is planned."),
    "DellMDR": ("2026-11-25", "keep",
        "PhysicsResilience has an MDR personality, but a managed service's hand-off between customer and "
        "analyst has no narrative twin. Build after DellSecureConnectGateway's pattern."),
    "DellPowerEdgeXE7745": ("2026-11-25", "archive",
        "Covered by the XE7745 personality in PhysicsCompute and by the XE9680, XE9780 and XE9785L twins."),
    "DellAIDataPlatform": ("2026-11-25", "archive",
        "DellDataLakehouse is the product Dell now titles AI Data Platform, and PhysicsData carries the pipeline."),
    "DellAPEX": ("2026-11-25", "archive",
        "The consumption crossover is PhysicsFleet's APEX personality; DellPowerScaleAzure is the built APEX-era twin."),
    "DellAutomationStudio": ("2026-11-25", "archive",
        "PhysicsFleet carries its arithmetic, and DellOpenManageEnterprise and DellSmartFabricManager are the "
        "built declared-intent twins."),
}

SKIP = {"future_enhancements", "CustomerSetup", "physics_specs", "tools", "packages", "scripts", "twinkit", "docs", "archive", "duet_claw_improvements"}

#: Where archived components live. Nothing is there yet; see docs/LIFECYCLE.md
#: and DEFERRED_ACTIONS.md.
ARCHIVE = ROOT / "archive"


def lifecycle_problems(components: list[dict]) -> list[str]:
    """The two lifecycle rules docs/LIFECYCLE.md makes checkable.

    A ``partial`` component says what it is missing at the top of its README,
    and an ``archived`` one lives under archive/ — so the top level only shows
    live work and the archive is labeled rather than silently rotting.
    """
    problems = []
    for c in components:
        in_archive = c["directory"].startswith("archive/")
        if c["status"] == "archived" and not in_archive:
            problems.append(f"{c['name']} is archived but not under archive/")
        if in_archive and c["status"] != "archived":
            problems.append(f"{c['name']} is under archive/ but marked {c['status']}")
        if c["status"] in ("scaffold", "archived") and c["name"] not in SCAFFOLD_DECISIONS:
            problems.append(f"{c['name']} is {c['status']} with no dated entry in SCAFFOLD_DECISIONS")
        want = {"archived": {"archive"}, "scaffold": {"keep", "build"}}.get(c["status"])
        if want and c["name"] in SCAFFOLD_DECISIONS and SCAFFOLD_DECISIONS[c["name"]][1] not in want:
            problems.append(f"{c['name']} is {c['status']} but its decision is {SCAFFOLD_DECISIONS[c['name']][1]}")
        if c["status"] == "partial":
            readme = ROOT / c["directory"] / "README.md"
            head = readme.read_text().splitlines()[:6] if readme.exists() else []
            if "## What's missing" not in head:
                problems.append(
                    f"{c['name']} is partial but its README does not open with a "
                    "\"## What's missing\" block"
                )
    return problems


#: Twins whose trace route the scan below cannot pick out: the route answers
#: more than one shape (no single ``*Response`` model), or a later route has one.
TRACE_ENDPOINTS = {
    # Their trace route declares a union or no response_model, for scenarios.
    "DellAlienwareArea51": "/api/airflow",
    "DellPowerEdgeR7725xd": "/api/bandwidth",
    "DellPowerEdgeT160": "/api/office",
    "DellPowerScaleH710": "/api/namespace",
    "DellProP27Conferencing": "/api/desk",
    "DellPowerSwitchE3200": "/api/boot",
    "DellThunderboltDock": "/api/dock",
    "NvidiaOmniverse": "/api/compose",
    "NvidiaReflex": "/api/click",
    "DellProRugged14": "/api/shift",
    "NvidiaJetsonAGXThor": "/api/loop",
    "Dell27Plus4K": "/api/link",
    # /api/contrast (DCI-397) is declared first and has a *Response model too.
    "PhysicsDisplay": "/api/simulate",
}


def trace_endpoint(directory: pathlib.Path) -> str | None:
    """The route a component serves its trace on.

    Every component names that route for its own domain — /api/poweron,
    /api/boot, /api/thermal, /api/join, /api/namespace — which is part of what
    the component is rather than boilerplate, so it is scanned rather than
    assumed. The trace route is the one whose response model is the
    component's ``*Response``; /api/anatomy and /api/catalog return their own
    shapes and are not it.
    """
    if directory.name in TRACE_ENDPOINTS:
        return TRACE_ENDPOINTS[directory.name]
    main = directory / "backend" / "app" / "main.py"
    if not main.exists():
        return None
    routes = [
        (path, model)
        for path, model in re.findall(
            r'@app\.(?:get|post)\(\s*"(/api/[a-z_-]+)"(?:,\s*response_model=(\w+))?',
            main.read_text(),
        )
        # /api/tour returns the shared TourResponse (narrated tour mode), not
        # the component's trace.
        if path not in ("/api/health", "/api/levels", "/api/tour")
    ]
    for path, model in routes:
        if model and model.endswith("Response"):
            return path
    return routes[0][0] if routes else None


def thumbnail(directory: pathlib.Path) -> dict | None:
    """The small picture the landing page shows for a component, if it has one.

    A locked photograph where the component has one (the first entry of its
    ``photos.lock.json``, at its narrowest width, with the lock's credit line),
    otherwise the anatomy-map icon ``scripts/gen_thumbnails.py`` drew. Computed
    here on every run, so a component that gains a photo changes kind the next
    time this is run and nothing has to be told. ``src`` is relative to the
    repository root, which is also how the hosted site lays it out.
    """
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from twinkit import images

    lay = images.layout(ROOT, directory)
    if lay.lock.exists():
        for e in images.load_lock(lay).get("images", []):
            files = sorted(e.get("files", []), key=lambda f: f["width"])
            credit = (e.get("credit") or "").strip()
            if files and credit and (directory / files[0]["path"]).is_file():
                return {
                    "kind": "photo",
                    "src": (directory / files[0]["path"]).relative_to(ROOT).as_posix(),
                    "credit": credit,
                }
    drawn = directory / "frontend" / "public" / "thumb.svg"
    if drawn.is_file():
        return {"kind": "map", "src": drawn.relative_to(ROOT).as_posix()}
    return None


#: Reader-facing names for what has no page of its own, or whose page title does
#: not say which product it is.
DISPLAY = {
    "DellAIDataPlatform": "Dell AI Data Platform",
    "DellAPEX": "Dell APEX",
    "DellAutomationStudio": "Dell Automation Studio",
    "DellExascale": "Dell Exascale Storage",
    "DellIR7000": "IR7000 and PowerCool",
    "DellMDR": "Dell Managed Detection and Response",
    "DellPowerEdgeR760Thermal": "PowerEdge R760 Power & Thermal Simulator",
    "DellPowerEdgeT560": "PowerEdge T560",
    "DellPowerEdgeXE7745": "PowerEdge XE7745",
    "DellTelecomBlocks": "Dell Telecom Infrastructure Blocks",
    "compose": "Composed Twins",
}


def display_name(name: str, directory: pathlib.Path) -> str:
    """The product's name for a reader: the page's own <title>, without the words
    that say it is a twin."""
    if name in DISPLAY:
        return DISPLAY[name]
    page = directory / "frontend" / "index.html"
    found = re.search(r"<title>(.*?)</title>", page.read_text(), re.S) if page.is_file() else None
    if not found:
        raise SystemExit(f"{name}: no page title to take a name from; add it to DISPLAY in scripts/gen_components.py")
    title = re.sub(r"(: a digital twin| Digital Twin| Inside)$", "", html.unescape(found.group(1)).strip()).replace(" · ", ": ")
    # Some titles say "Dell PowerEdge" and some "PowerEdge"; one form keeps a line together when sorted.
    title = re.sub(r"^Dell (?=Power)", "", title)
    # What the twin shows of the product, not part of its name.
    return re.sub(r" (Two Fabrics|VLT Pair|Leaf Pair|Intent|Baseline|Control Plane|Scheduling|(?<=-LD )Rack|(?<=-ON )Fabric)$", "", title)


def build() -> dict:
    ports = json.loads((ROOT / "ports.json").read_text())["twins"]
    components = []
    unknown = []
    entries = sorted(ROOT.iterdir())
    if ARCHIVE.is_dir():
        entries += sorted(ARCHIVE.iterdir())
    for entry in entries:
        if not entry.is_dir() or entry.name.startswith(".") or entry.name in SKIP:
            continue
        if not (entry / "backend").exists() and not list(entry.glob("*spec*.md")):
            continue
        editorial = EDITORIAL.get(entry.name)
        if editorial is None:
            unknown.append(entry.name)
            continue
        family, status, description = editorial
        port = ports.get(entry.name, {})
        components.append({
            "name": entry.name,
            "displayName": display_name(entry.name, entry),
            "directory": str(entry.relative_to(ROOT)),
            "family": family,
            "status": status,
            "description": description,
            "backendPort": port.get("backend"),
            "frontendPort": port.get("frontend"),
            "traceEndpoint": trace_endpoint(entry),
            "aliases": ALIASES.get(entry.name, []),
            "decision": (
                dict(zip(("date", "decision", "why"), SCAFFOLD_DECISIONS[entry.name]))
                if entry.name in SCAFFOLD_DECISIONS else None
            ),
            "spec": next((str(p.relative_to(ROOT)) for p in sorted(entry.glob("*spec*.md"))), None),
        })
        thumb = thumbnail(entry)
        if thumb:
            components[-1]["thumbnail"] = thumb
    if unknown:
        raise SystemExit(
            "components.json has no entry for: " + ", ".join(unknown) +
            "\nAdd it to EDITORIAL in scripts/gen_components.py."
        )
    problems = lifecycle_problems(components)
    if problems:
        raise SystemExit("lifecycle rules broken:\n  " + "\n  ".join(problems))
    return {
        "_comment": (
            "Generated by scripts/gen_components.py — do not hand-edit. "
            "Ports come from ports.json, trace endpoints from each backend's main.py, "
            "and the family/status/description from the EDITORIAL table in that script; displayName is the page's title. "
            "The optional thumbnail is a locked photo (photos.lock.json) or the map icon "
            "scripts/gen_thumbnails.py draws. "
            "Statuses are documented in docs/LIFECYCLE.md."
        ),
        "statuses": ["reference", "built", "partial", "scaffold", "archived"],
        "components": components,
    }


def main() -> int:
    target = ROOT / "components.json"
    payload = json.dumps(build(), indent=2) + "\n"
    if "--check" in sys.argv:
        current = target.read_text() if target.exists() else ""
        if current != payload:
            print("components.json is stale — run python3 scripts/gen_components.py")
            return 1
        print("components.json is current")
        return 0
    target.write_text(payload)
    print(f"wrote {target.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
