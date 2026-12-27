"""Workstation-anatomy data: the Dell Pro Max with GB300, drawn as a block map.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. The drawing is a
logical map, not a photograph of the board — favor a correct mental model
over millimetres (project scope guardrail).

Read it top to bottom. Across the top runs one band: the coherent address
space. Beneath it sit the two memories that form it — 496 GB of LPDDR5X over
the Grace CPU on the left, 252 GB of HBM3e over the Blackwell Ultra GPU on
the right — and between the two chips, the NVLink-C2C link that makes them
one. Below the superchip runs the PCIe row: storage, a small display card,
the network card. Three geometry lessons, all pinned by tests: the address
space is the only shape spanning both memories; the memories are drawn in
proportion to their capacity (the fast pool is the small one); and PCIe sits
below the superchip, never between the CPU and the GPU — it is not the path
the model's bytes take.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import DeskAnatomy, DeskRegion, Photo, SourceLink, Stat

# The only shipped visual is a self-contained schematic drawn for this
# project — not a Dell or NVIDIA product image — with an honest credit line.
DESK_ILLO = Photo(
    url="/gb300-unified-memory.svg",
    caption=(
        "The GB300 desktop superchip, schematically: LPDDR5X over the Grace "
        "CPU, HBM3e over the Blackwell Ultra GPU, NVLink-C2C between them, "
        "and one address space spanning both."
    ),
    credit="Schematic illustration by this project — not a Dell or NVIDIA product image",
)

# Memory capacities as shipped (Dell's March 2026 release and NVIDIA's DGX
# Station page). The March 2025 announcement quoted up to 288 GB of HBM3e
# and 784 GB in total; the shipping figure is 252 GB and 748 GB.
LPDDR_GB = 496
HBM_GB = 252
COHERENT_GB = LPDDR_GB + HBM_GB  # 748

ANATOMY = DeskAnatomy(
    id="promax-gb300",
    name="Dell Pro Max with GB300 · deskside AI workstation",
    vendor="Dell Technologies + NVIDIA",
    form_factor="Deskside tower, 569 × 232 × 611 mm, up to 38.7 kg",
    generation="NVIDIA GB300 Grace Blackwell Ultra Desktop Superchip",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "This is a computer that sits on the floor beside a desk and runs "
            "AI models big enough that, until recently, only a data center "
            "could hold them. Inside it are two main chips on one package: a "
            "general-purpose processor (the CPU) with a large, slower bank of "
            "memory, and an AI processor (the GPU) with a smaller, much faster "
            "bank. In most computers those two memories are separate "
            "countries: data has to be copied across a border, the PCIe slot, "
            "before the GPU can use it, and anything too big for the GPU's own "
            "memory has to be shuttled back and forth. Here a short, very fast "
            "link joins the two chips so that both memories behave like one "
            "748 GB space. A model too big for the GPU's memory simply lives "
            "in both, and the GPU reads whatever it needs with no copying "
            "step. The honest catch: the GPU's own memory is still about "
            "eighteen times faster, so where each piece of the model sits "
            "changes how fast it runs, even though it no longer decides "
            "whether it runs at all."
        ),
        plain=(
            "The Dell Pro Max with GB300 is a deskside workstation built on "
            "NVIDIA's GB300 desktop superchip: a 72-core Grace CPU with 496 GB "
            "of LPDDR5X memory and a Blackwell Ultra GPU with 252 GB of HBM3e, "
            "joined by NVLink-C2C, a chip-to-chip link fast enough and smart "
            "enough to keep both memories consistent. The result is one "
            "748 GB address space: the GPU can read a byte in the CPU's memory "
            "with an ordinary load, no copy first. So a model bigger than the "
            "GPU's memory loads once and runs, with part of it in each pool. "
            "The HBM is still roughly eighteen times faster than the LPDDR5X, "
            "so placement decides speed; it no longer decides fit. Dell "
            "quotes up to 20 petaFLOPS of 4-bit AI compute and models up to "
            "a trillion parameters."
        ),
        standard=(
            "The Dell Pro Max with GB300 puts NVIDIA's GB300 Grace Blackwell "
            "Ultra Desktop Superchip under a desk: a 72-core Grace CPU (Arm "
            "Neoverse V2) with 496 GB of LPDDR5X, and a Blackwell Ultra GPU "
            "with 252 GB of HBM3e, joined by NVLink-C2C (chip-to-chip, "
            "900 GB/s, cache-coherent). The two memories form one 748 GB "
            "coherent address space, which is the whole idea: a model larger "
            "than the GPU's HBM is mapped once and runs, with no explicit "
            "host-to-device copy and no PCIe crossing between CPU memory and "
            "GPU memory. It is the counterpoint to the Pro Max Plus twin, "
            "whose weights cross a PCIe link exactly once into a discrete "
            "card's memory, and to any PCIe GPU workstation, which must "
            "stream whatever does not fit. Honesty about what coherence buys: "
            "HBM3e (7.1 TB/s) is still about eighteen times faster than "
            "LPDDR5X (396 GB/s), so placement matters for speed, not for "
            "correctness or fit. Dell quotes up to 20 petaFLOPS of FP4, "
            "models up to a trillion parameters, ConnectX-8 networking at "
            "2 × 400 Gb/s, a 1,600 W supply and its MaxCool liquid loop; "
            "Dell began shipping it to select customers in March 2026."
        ),
        technical=(
            "GB300 desktop superchip: Grace 72C Neoverse V2 + 496 GB LPDDR5X "
            "(SOCAMM, 396 GB/s) and Blackwell Ultra + 252 GB HBM3e "
            "(7.1 TB/s), NVLink-C2C at 900 GB/s with hardware coherence, so "
            "the GPU dereferences CPU-attached memory directly: 748 GB in one "
            "address space. Asserted: explicitCopiesGb = 0 on every step; "
            "the model (~480 GB, illustrative) exceeds HBM yet is resident "
            "across both pools from the map phase on; it is read from NVMe "
            "exactly once; placement never changes; PCIe is idle while "
            "tokens flow; the map (a disk read) holds the max dwell. Geometry "
            "pinned: one band spans both memories, memory areas scale with "
            "capacity, PCIe sits below the superchip. 20 PF FP4 (Dell), "
            "ConnectX-8 2 × 400G, 1,600 W."
        ),
        expert=(
            "GB300 desktop: Grace + 496 GB LPDDR5X, Blackwell Ultra + 252 GB "
            "HBM3e, C2C 900 GB/s coherent, 748 GB one space. Zero explicit "
            "H2D copies; HBM:LPDDR bandwidth ~18:1, so placement is a speed "
            "knob, not a fit constraint."
        ),
    ),
    regions=[
        DeskRegion(
            id="address-space", kind="addressspace",
            label="One coherent address space · 748 GB",
            x=6, y=2, w=88, h=6,
            description=L(
                standard=(
                    "Not a chip: the single range of addresses that both "
                    "processors share. Every byte of the 496 GB of LPDDR5X and "
                    "the 252 GB of HBM3e has one address in it, and either "
                    "processor can load or store any of them; the hardware keeps "
                    "their caches consistent. That is what 748 GB of coherent "
                    "memory means. Drawn as one band spanning both memories "
                    "because that is what it is: there is no second copy of the "
                    "model on the other side of a border, because there is no "
                    "border. (NVIDIA's March 2025 announcement quoted 784 GB with "
                    "up to 288 GB of HBM3e; the shipping figure is 748 GB.)"
                ),
                novice=(
                    "This is not a physical part. It is the single numbered list "
                    "of memory locations that both processors share. An address "
                    "is the number that identifies one location in memory. Every "
                    "byte of the CPU's 496 GB and the GPU's 252 GB has one "
                    "address in this list. Either processor can read or write any "
                    "of them, and the hardware makes sure the two never disagree "
                    "about what is stored. That is what 748 GB of coherent memory "
                    "means. It is drawn as one strip across both memories because "
                    "that is what it is. There is no second copy of the model on "
                    "the far side of a border, because there is no border. (When "
                    "NVIDIA announced the chip in March 2025 it quoted 784 GB, "
                    "with up to 288 GB of the fast memory. The figure for the "
                    "machine as shipped is 748 GB.)"
                ),
                expert=(
                    "The shared address space: every byte of the 496 GB LPDDR5X "
                    "and 252 GB HBM3e has one address, loadable and storable by "
                    "either processor, caches kept consistent in hardware. 748 GB "
                    "coherent; no border and no second copy. (Announced in March "
                    "2025 as 784 GB with up to 288 GB HBM3e; ships at 748 GB.)"
                ),
            ),
        ),
        DeskRegion(
            id="lpddr5x", kind="cpumemory", label="LPDDR5X · 496 GB · 396 GB/s",
            x=6, y=10, w=40, h=10,
            description=L(
                standard=(
                    "The big pool: 496 GB of LPDDR5X (low-power DDR5X, the memory "
                    "type phones use, here with error correction) on SOCAMM "
                    "modules attached to the Grace CPU, at about 396 GB/s. It "
                    "holds the operating system, the applications, and whatever "
                    "share of the model does not fit in the GPU's HBM. The GPU "
                    "reads it directly across NVLink-C2C. Drawn about twice the "
                    "area of the HBM because it holds about twice as much."
                ),
                novice=(
                    "The large pool of memory: 496 GB, attached to the Grace CPU. "
                    "It is a low-power type called LPDDR5X, the same type phones "
                    "use, here with the ability to correct its own errors, and it "
                    "comes on small modules called SOCAMM. It can deliver about "
                    "396 GB of data per second. It holds the operating system, "
                    "the programs, and whatever part of the AI model does not fit "
                    "in the GPU's own memory. The GPU reads from it directly "
                    "across the NVLink-C2C link. It is drawn at about twice the "
                    "size of the GPU's memory because it holds about twice as "
                    "much."
                ),
                expert=(
                    "496 GB LPDDR5X with ECC on SOCAMM, attached to Grace, about "
                    "396 GB/s. Holds the OS, applications and the model share "
                    "that does not fit in HBM; read directly by the GPU over "
                    "NVLink-C2C."
                ),
            ),
        ),
        DeskRegion(
            id="hbm3e", kind="gpumemory", label="HBM3e · 252 GB · 7.1 TB/s",
            x=66.8, y=10, w=20.4, h=10,
            description=L(
                standard=(
                    "The fast pool: 252 GB of HBM3e (high-bandwidth memory, DRAM "
                    "dies stacked beside the GPU on the same package) at about "
                    "7.1 TB/s, roughly eighteen times the LPDDR5X's bandwidth. "
                    "It holds the parts of the model read on every token, plus "
                    "the KV cache (the running memory of the conversation). It is "
                    "drawn smaller than the LPDDR5X because it is smaller: the "
                    "fast memory is the scarce one, which is why placement is "
                    "the performance question on this machine."
                ),
                novice=(
                    "The fast pool of memory: 252 GB, belonging to the GPU. It is "
                    "a type called HBM3e, made of memory chips stacked beside the "
                    "GPU inside the same package. It delivers about 7.1 TB of "
                    "data per second, roughly eighteen times as much as the large "
                    "pool. It holds the parts of the model that are read for "
                    "every token, each piece of a word the model produces, and "
                    "the model's running memory of the conversation, called the "
                    "KV cache. It is drawn smaller than the large pool because it "
                    "is smaller. The fast memory is the scarce one. That is why, "
                    "on this machine, the question that decides speed is what to "
                    "put where."
                ),
                expert=(
                    "252 GB HBM3e on package, about 7.1 TB/s, roughly eighteen "
                    "times LPDDR5X. Holds every-token layers and the KV cache. "
                    "The fast memory is the scarce one, so placement is the "
                    "performance question."
                ),
            ),
        ),
        DeskRegion(
            id="grace-cpu", kind="cpu", label="Grace CPU · 72 cores",
            x=6, y=22, w=40, h=14,
            description=L(
                standard=(
                    "The NVIDIA Grace CPU: 72 Arm Neoverse V2 cores. It boots the "
                    "operating system, runs the developer tools, reads the model "
                    "from disk into memory, and drives the PCIe devices. Once "
                    "tokens are flowing its cores are mostly idle while its "
                    "memory keeps working: the GPU is reading the LPDDR5X "
                    "through the CPU's memory controllers without asking the "
                    "cores for anything."
                ),
                novice=(
                    "The NVIDIA Grace CPU, the machine's general-purpose "
                    "processor, with 72 cores of the Arm Neoverse V2 design. It "
                    "starts the operating system, runs the developer's tools, "
                    "reads the model from the drives into memory, and looks after "
                    "the devices connected over PCIe. Once the model is producing "
                    "text, the CPU's cores have little to do, but its memory is "
                    "kept busy. The GPU is reading that memory through the CPU's "
                    "memory circuits without asking the cores for anything."
                ),
                expert=(
                    "Grace, 72 Arm Neoverse V2 cores: boots the OS, runs tools, "
                    "reads the model from disk, drives PCIe. During decode the "
                    "cores idle while the GPU reads LPDDR5X through the CPU's "
                    "memory controllers."
                ),
            ),
        ),
        DeskRegion(
            id="nvlink-c2c", kind="c2c", label="NVLink-C2C · 900 GB/s",
            x=48, y=22, w=10, h=14,
            description=L(
                standard=(
                    "NVLink chip-to-chip: the link between the Grace CPU and the "
                    "Blackwell Ultra GPU, 900 GB/s and cache-coherent. Coherent "
                    "means "
                    + term(
                        "cache-coherent",
                        "a cache line written on one side is seen correctly on the "
                        "other without software flushing or copying anything"
                    )
                    + ". This link, not raw speed, is what turns two memories into "
                    "one address space. It sits between the two chips in the "
                    "drawing; PCIe does not."
                ),
                novice=(
                    "NVLink chip-to-chip is the link between the Grace CPU and "
                    "the Blackwell Ultra GPU. It carries 900 GB per second and it "
                    "is coherent. Each chip keeps recently used data close at "
                    "hand in a small private store called a cache. Coherent means "
                    "that when one chip changes some data, the other chip sees "
                    "the change correctly, and no software has to copy anything "
                    "or tell either chip to update. It is this property, more "
                    "than the speed, that turns two memories into a single shared "
                    "space. In the drawing the link sits between the two chips. "
                    "PCIe, the usual connection for add-in cards, does not."
                ),
                expert=(
                    "NVLink-C2C between Grace and Blackwell Ultra: 900 GB/s, "
                    "cache-coherent, so a line written on one side is seen "
                    "correctly on the other with no software flush or copy. "
                    "Coherence, not raw speed, makes one address space. PCIe is "
                    "not between the chips."
                ),
            ),
        ),
        DeskRegion(
            id="blackwell-gpu", kind="gpu", label="Blackwell Ultra GPU",
            x=60, y=22, w=34, h=14,
            description=L(
                standard=(
                    "The Blackwell Ultra GPU, with fifth-generation Tensor Cores "
                    "and 4-bit floating-point (NVFP4) support; Dell quotes up to "
                    "20 petaFLOPS of FP4 AI compute for the machine. It is not a "
                    "PCIe card: it shares a package-level link with the CPU, so "
                    "it reads weights in the LPDDR5X with ordinary memory loads "
                    "rather than waiting for them to be copied into its HBM."
                ),
                novice=(
                    "The Blackwell Ultra GPU, the processor that does the "
                    "arithmetic of AI. It has the fifth generation of NVIDIA's "
                    "circuits for that arithmetic, called Tensor Cores, and it "
                    "can calculate with numbers stored in only 4 bits, a format "
                    "called NVFP4. Dell quotes up to 20 petaFLOPS of AI computing "
                    "in that format for the machine. It is not a card in a PCIe "
                    "slot. It is joined to the CPU by a link inside the same "
                    "package. So it can read the parts of the model that sit in "
                    "the CPU's memory just as it reads any memory, without "
                    "waiting for them to be copied into its own."
                ),
                expert=(
                    "Blackwell Ultra: fifth-generation Tensor Cores, NVFP4; Dell "
                    "quotes up to 20 petaFLOPS of FP4 for the machine. Not a PCIe "
                    "card: it reads weights in LPDDR5X with ordinary loads over "
                    "the package-level link."
                ),
            ),
        ),
        DeskRegion(
            id="pcie-lanes", kind="pcie", label="PCIe · peripherals",
            x=6, y=38, w=64, h=2,
            description=L(
                standard=(
                    "The PCIe lanes that carry the peripherals: storage, the "
                    "display card, the network card. In a conventional AI "
                    "workstation the GPU itself hangs off PCIe and every byte of "
                    "model crosses it. Here PCIe runs below the superchip and "
                    "never between its two halves; it carries the model once, "
                    "from the disks, and is otherwise quiet while tokens flow. "
                    "Stylized: the drawing does not claim a particular lane map."
                ),
                novice=(
                    "PCIe is the standard set of connections inside a computer "
                    "for add-on devices. Here it serves the drives, the graphics "
                    "card for the monitors, and the network card. In an ordinary "
                    "AI workstation the AI graphics processor is itself one of "
                    "those add-on devices, and every byte of the model has to "
                    "cross PCIe to reach it. Here PCIe runs underneath the "
                    "superchip and never between its two halves. It carries the "
                    "model once, on its way in from the drives, and is otherwise "
                    "quiet while the model is producing text. The drawing is a "
                    "simplification. It does not claim to show which connections "
                    "really go where."
                ),
                expert=(
                    "PCIe for storage, the display card and the NIC. On a "
                    "conventional AI workstation the GPU hangs off PCIe and the "
                    "whole model crosses it; here PCIe sits below the superchip, "
                    "carries the model once from disk and is otherwise quiet. "
                    "Stylized, with no claimed lane map."
                ),
            ),
        ),
        DeskRegion(
            id="nvme", kind="storage", label="4× NVMe · 16 TB",
            x=6, y=42, w=20, h=8,
            description=L(
                standard=(
                    "Four M.2 NVMe SSDs, 4 TB each (PCIe Gen5, self-encrypting) "
                    "in the configuration Dell lists. The model lives here at "
                    "rest. Reading a few hundred gigabytes off these drives is "
                    "the longest stage in the trace, and coherent memory does "
                    "nothing to shorten it: it removes the copy after the read, "
                    "not the read."
                ),
                novice=(
                    "Four solid-state drives of 4 TB each, which encrypt what "
                    "they hold, in the configuration Dell lists. The model is "
                    "kept here when it is not in use. Reading a few hundred "
                    "gigabytes off these drives is the longest stage in the "
                    "trace. The shared memory does nothing to shorten it. What "
                    "the shared memory removes is the copying that would normally "
                    "come after the read. The read itself still has to happen."
                ),
                expert=(
                    "Four 4 TB M.2 NVMe SSDs (PCIe Gen5, self-encrypting) per "
                    "Dell's configuration. The read is the trace's longest stage; "
                    "coherent memory removes the copy after the read, not the "
                    "read."
                ),
            ),
        ),
        DeskRegion(
            id="display-gpu", kind="display", label="RTX PRO 2000 · display",
            x=28, y=42, w=18, h=8,
            description=L(
                standard=(
                    "An NVIDIA RTX PRO 2000 Blackwell card (16 GB GDDR7, 75 W) in "
                    "a PCIe slot, listed in Dell's configuration for graphics and "
                    "the monitors. It is the one GPU in this machine that is a "
                    "PCIe card, and it is not the one doing the AI work."
                ),
                novice=(
                    "An ordinary graphics card, an NVIDIA RTX PRO 2000 Blackwell "
                    "with 16 GB of its own memory and a power draw of 75 W. It "
                    "sits in a PCIe card slot, and Dell's configuration lists it "
                    "for graphics and for driving the monitors. It is the one "
                    "graphics processor in this machine that is a plug-in card, "
                    "and it is not the one doing the AI work."
                ),
                expert=(
                    "RTX PRO 2000 Blackwell (16 GB GDDR7, 75 W) in a PCIe slot "
                    "for graphics and monitors. The one PCIe GPU here, and not "
                    "the one doing AI."
                ),
            ),
        ),
        DeskRegion(
            id="supernic", kind="network", label="ConnectX-8 · 2× 400G",
            x=48, y=42, w=22, h=8,
            description=L(
                standard=(
                    "An NVIDIA ConnectX-8 SuperNIC with two QSFP112 ports at "
                    "400 Gb/s (up to 800 Gb/s total), plus ordinary 10 GbE and "
                    "1 GbE ports beside it. Data-center-class networking on a "
                    "desk: two stations can be linked, or the machine can pull "
                    "datasets from shared storage at fabric speed. It sits in "
                    "the PCIe row; it is idle during the single-machine run the "
                    "trace shows."
                ),
                novice=(
                    "A very fast network card, the NVIDIA ConnectX-8 SuperNIC. It "
                    "has two ports that each carry 400 gigabits per second, up to "
                    "800 in total, with ordinary 10-gigabit and 1-gigabit network "
                    "ports next to it. This is the kind of networking a data "
                    "centre uses, put in a machine by a desk. Two of these "
                    "machines can be connected together, or one can fetch large "
                    "sets of data from shared storage at data centre speeds. The "
                    "card sits in the row of PCIe devices. It is idle during the "
                    "run shown in the trace, which uses a single machine."
                ),
                expert=(
                    "ConnectX-8 SuperNIC: two QSFP112 ports at 400 Gb/s (up to "
                    "800 Gb/s total), plus 10 GbE and 1 GbE. Links two stations "
                    "or pulls datasets at fabric speed. In the PCIe row; idle in "
                    "the single-machine trace."
                ),
            ),
        ),
        DeskRegion(
            id="maxcool", kind="cooling", label="MaxCool liquid loop",
            x=74, y=38, w=20, h=12,
            description=L(
                standard=(
                    "Dell's MaxCool cooling: a custom liquid loop (ethylene "
                    "glycol coolant, as HotHardware reported from the show floor) "
                    "that carries the superchip's heat to a radiator. Dell claims "
                    "it removes heat up to five times more efficiently; that is "
                    "Dell's figure. The pump runs from the moment the supply "
                    "energizes, before any silicon draws real power."
                ),
                novice=(
                    "Dell's cooling system for this machine, which it calls "
                    "MaxCool. A liquid goes round a specially made loop, picking "
                    "up heat from the superchip and carrying it to a radiator, "
                    "where the heat passes into the air. The website HotHardware "
                    "reported from the show floor that the liquid is of the "
                    "ethylene glycol type. Dell claims the system removes heat up "
                    "to five times more efficiently. That is Dell's figure. The "
                    "pump starts running as soon as the power supply comes on, "
                    "before any chip is drawing real power."
                ),
                expert=(
                    "MaxCool: a custom liquid loop (ethylene glycol, per "
                    "HotHardware) carrying the superchip's heat to a radiator. Up "
                    "to five times more efficient is Dell's claim. The pump runs "
                    "from supply energization, before silicon draws real power."
                ),
            ),
        ),
        DeskRegion(
            id="psu", kind="power", label="1,600 W PSU",
            x=6, y=52, w=30, h=6,
            description=L(
                standard=(
                    "A 1,600 W power supply. That is what it delivers to the "
                    "parts; at that load it takes about 1,740 W from the wall "
                    "(at an estimated 92% efficiency). A 15 A, 120 V circuit "
                    "carries 1,440 W continuously, which is why NVIDIA's DGX "
                    "Station specification asks for a 20 A circuit, and Dell's "
                    "store lists a US power cord rated 20 A. The trace's "
                    "wattages are illustrative and count what the supply "
                    "delivers."
                ),
                novice=(
                    "A power supply rated at 1,600 W. That is the most it can "
                    "hand to the parts inside. It has to take more from the "
                    "wall, about 1,740 W at full load, because some is lost as "
                    "heat (the size of the loss is our estimate). An ordinary "
                    "North American 15 amp circuit is good for 1,440 W hour "
                    "after hour, which is less. So NVIDIA's specification for "
                    "this class of machine, DGX Station, asks for a 20 amp "
                    "circuit, and Dell's store lists a US power cord rated for "
                    "20 amps. The wattages in the trace are examples."
                ),
                expert=(
                    "1,600 W output; about 1,739 W and 14.5 A at 120 V from the "
                    "wall at an estimated 92%, over a 15 A circuit's 1,440 W "
                    "continuous limit. DGX Station specifies 20 A; Dell's store "
                    "lists a 125 V, 20 A US cord. Trace wattages are "
                    "illustrative DC load."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Superchip", value="NVIDIA GB300 Grace Blackwell Ultra Desktop Superchip"),
        Stat(label="CPU", value="NVIDIA Grace, 72 Arm Neoverse V2 cores"),
        Stat(label="CPU memory", value="496 GB LPDDR5X (SOCAMM, ECC), 396 GB/s"),
        Stat(label="GPU memory", value="252 GB HBM3e, 7.1 TB/s (announced as up to 288 GB)"),
        Stat(label="Coherent memory", value="748 GB over NVLink-C2C at 900 GB/s (announced as 784 GB)"),
        Stat(label="AI compute", value="Up to 20 PFLOPS FP4 (Dell's figure)"),
        Stat(label="Networking", value="ConnectX-8 SuperNIC, 2× QSFP112 400 Gb/s; 10 GbE + 1 GbE RJ45"),
        Stat(label="Storage", value="4× 4 TB M.2 NVMe (16 TB) as configured"),
        Stat(label="Power and cooling", value="1,600 W PSU (20 A circuit); Dell MaxCool liquid loop"),
        Stat(label="Software", value="Ubuntu Pro 24.04 LTS with NVIDIA AI Developer Tools"),
        Stat(label="Availability", value="Announced March 2025; shipping to select customers since March 2026"),
    ],
    photo=DESK_ILLO,
    sources=[
        SourceLink(
            label="Dell — Dell Pro Max with NVIDIA AI developer page (748 GB, 20,000 TFLOPS FP4, up to 1T parameters, MaxCool)",
            url="https://www.dell.com/en-us/learn/lp/dell-pro-max-nvidia-ai-dev",
        ),
        SourceLink(
            label="Dell — Dell Pro Max with GB300 (FCT6263) configuration and tech specs",
            url="https://www.dell.com/en-us/shop/desktop-computers/spd/dellpromaxwithgb300fct6263",
        ),
        SourceLink(
            label="Dell newsroom — first to ship an NVIDIA GB300 desktop (March 16, 2026)",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~03~dell-technologies-first-to-ship-nvidia-gb300-desktop-for-autonomous-ai-agents-with-nvidia-openshell.htm",
        ),
        SourceLink(
            label="Dell newsroom — announcement at GTC (March 18, 2025; quoted 784 GB, up to 288 GB HBM3e)",
            url="https://investors.delltechnologies.com/news-releases/news-release-details/dell-technologies-accelerates-enterprise-ai-innovation-pc-data",
        ),
        SourceLink(
            label="NVIDIA — DGX Station (GB300): 252 GB HBM3e, 496 GB LPDDR5X, NVLink-C2C 900 GB/s, 1,600 W",
            url="https://www.nvidia.com/en-us/products/workstations/dgx-station/",
        ),
        SourceLink(
            label="Dell — Dell Pro Max with GB300 (FCT6263) store page, Canada (US power cord C19, 125 V, 20 A)",
            url="https://www.dell.com/en-ca/shop/cty/pdp/spd/dell-pro-max-fct6263-desktop",
        ),
        SourceLink(
            label="EEPower — National Electrical Code basics: branch circuits and the 125% continuous-load rule (80%)",
            url="https://eepower.com/technical-articles/national-electrical-code-basics-sizing-and-protecting-branch-circuit-conductors/",
        ),
        SourceLink(
            label="HotHardware — Dell Pro Max GB300 hands-on (72-core Grace, ConnectX-8, 1,600 W, custom liquid loop)",
            url="https://hothardware.com/news/dell-pro-max-gb300-hands-on",
        ),
        SourceLink(
            label="ServeTheHome — DGX Station systems available (HBM3e cut from 288 GB to 252 GB; 1.6 kW)",
            url="https://www.servethehome.com/nvidia-dgx-station-systems-available-at-last-gb300-gb200-workstations-for-your-desktop/",
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
# --- Flow paths (future_enhancements/11) -----------------------------------
# The GPU's reads of the weights that live in LPDDR5X: out of the CPU-side
# memory, through the NVLink-C2C link, into the GPU. One path, the same
# polyline the map already draws dashed on those steps, and its rate is the
# trace's ``c2c_gbps``: zero until the first token is computed.
from twinkit.flow import FlowPath  # noqa: E402


def _centre(region) -> tuple[float, float]:
    return (region.x + region.w / 2, region.y + region.h / 2)


def _flow_paths() -> list[FlowPath]:
    by_kind = {r.kind: r for r in ANATOMY.regions}
    mem, link, gpu = (_centre(by_kind[k]) for k in ("cpumemory", "c2c", "gpu"))
    return [
        FlowPath(
            id="c2c-loads",
            kind="data",
            label="GPU reads of weights held in LPDDR5X, over NVLink-C2C",
            points=[mem, (link[0], mem[1]), link, gpu],
            rate_field="c2c_gbps",
            rate_key="c2cGbps",
            unit="GB/s",
        )
    ]


ANATOMY = ANATOMY.model_copy(update={"flow_paths": _flow_paths()})

INFERENCE_INTRO_TITLE = L(
    novice="What happens when this workstation runs a model bigger than its AI chip's memory",
    plain="Running a model bigger than the GPU's memory, with nothing copied",
    standard="One coherent memory: a model larger than HBM, mapped once",
    technical="GB300 desktop: power-on, map into 748 GB coherent, prefill, decode",
    expert="GB300 desktop inference trace",
)

INFERENCE_INTRO = L(
    novice=(
        "Switch the machine on and its two memories wake up together: a big, "
        "slower one beside the ordinary processor and a small, very fast one "
        "beside the AI chip. A fast link between the two chips lets them act "
        "as one space. Then an AI model far too large for the fast memory "
        "alone is read from the disks, once, and laid out across both. The "
        "AI chip starts answering without anything being copied from one "
        "memory to the other. Watch the counter for copied gigabytes: it "
        "never leaves zero. Watch the speed too, because the parts of the "
        "model kept in the slower memory are what set the pace."
    ),
    plain=(
        "Power on, and firmware trains both memories and the NVLink-C2C link "
        "between the chips, producing one 748 GB coherent space. The "
        "operating system boots, then a model of about 480 GB (illustrative), "
        "nearly twice the GPU's 252 GB of HBM, is read from the NVMe drives "
        "once and placed across both pools. The GPU then runs it, reading "
        "the LPDDR5X share directly over the link. The explicit-copy counter "
        "stays at zero throughout. Play the trace and watch each stage light "
        "the part of the machine doing the work."
    ),
    standard=(
        "Power on, and firmware trains the LPDDR5X, the HBM3e and the "
        "NVLink-C2C link between them: from that step on the GPU can address "
        "748 GB. The OS boots from NVMe. Then an illustrative ~480 GB model, "
        "nearly twice the HBM, is mapped once into the unified space, hot "
        "layers in HBM and cold experts in LPDDR5X, and runs with no explicit "
        "host-to-device copy: explicitCopiesGb stays at zero on every step. "
        "What coherence does not change is physics. The LPDDR5X share is "
        "read over the C2C link at LPDDR5X speed, and it, not the HBM, sets "
        "the token rate. Play the trace and watch each stage light the "
        "hardware it runs on."
    ),
    technical=(
        "Firmware trains both pools and C2C (coherentMemoryGb 0 to 748), the "
        "OS boots from NVMe, a ~480 GB model is mapped across HBM (220 GB) and "
        "LPDDR5X (260 GB) in the longest stage, prefill peaks power, decode "
        "streams tokens with the LPDDR5X share read over C2C. "
        "explicitCopiesGb = 0 throughout; storage is read once; PCIe is idle "
        "during generation."
    ),
    expert=(
        "Train pools + C2C, boot, map 480 GB across 748 GB coherent, prefill, "
        "decode. Zero H2D copies; LPDDR5X share bounds tok/s."
    ),
)
