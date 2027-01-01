"""What the Fault Resilient Memory twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The part of the memory that the copy takes, as Dell lets one choose it.
SHARES = (0.125, 0.25)
#: Memory modules for each processor with which the setting works on the R960.
MODULES_ALLOWED = (8, 16)

#: The server in the story.
PROCESSORS = 2
MODULES = 8
MODULE_GB = 32
MACHINES = 40
MACHINE_GB = 9
SHARE = SHARES[0]

_RAS = ("Dell EMC PowerEdge YX4X Server Memory RAS white paper", "https://dl.dell.com/manuals/common/dellemc_poweredge_yx4x_memoryras_v1_1.pdf")
_RAS5 = ("Dell EMC PowerEdge YX5X memory RAS white paper", "https://dl.dell.com/manuals/common/dellemc_poweredge_yx5x_memoryras.pdf")
_SET = ("Dell PowerEdge R960 Installation and Service Manual, Memory Settings",
        "https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/memory-settings?guid=guid-a00c86b4-1194-430a-8de6-0d5f19118c1f&lang=en-us")
_RULES = ("Dell PowerEdge R960 Installation and Service Manual, General memory module installation guidelines",
          "https://www.dell.com/support/manuals/en-us/poweredge-r960/per960_ism_pub/general-memory-module-installation-guidelines?guid=guid-841ca5c9-cf8d-4c22-9ea0-761296b8c5d7&lang=en-us")
_FILM = ("Dell support video, How to enable and configure Fault Resilient Memory",
         "https://www.dell.com/support/contents/en-ca/videos/videoplayer/how-to-enable-and-configure-fault-resilient-memory-for-os/6079804660001")
_VMWARE = ("Broadcom, Virtual machine powered off after a recoverable machine check", "https://knowledge.broadcom.com/external/article/404366/virtual-machine-powered-off-with-error-v.html")
_LENOVO = ("Lenovo Press, Using Memory Mirroring and Address Range Mirroring in ESXi", "https://lenovopress.lenovo.com/lp1877.pdf")

FACTS = [
    from_dell("The setting keeps a part of the memory twice, \"specifically for hypervisors\". One can choose \"12.5% or 25% memory redundancy\". Keeping everything twice would cost 50%.", *_RAS, "2026-12-30"),
    from_dell("The hypervisor puts its critical work there, and faults \"that might normally crash the system should be otherwise averted\". It is off when the server is delivered.", *_RAS, "2026-12-30"),
    from_dell("On the R960 the protected zone starts at the lowest memory address, and the size is set as a percentage. A second mode makes a zone at each processor.", *_SET, "2026-12-30"),
    from_dell("\"Fault Resilient Memory supports only eight and sixteen DIMMs per processor.\" A DIMM is a memory module.", *_RULES, "2026-12-30"),
    from_dell("On the generation that Dell calls YX5X, keeping all of the memory twice was dropped, and this setting stayed.", *_RAS5, "2026-12-30"),
    from_dell("It is turned on under Memory Operating Mode, and the server starts again. VMware's side of it needs a vSphere Enterprise or Enterprise Plus license.", *_FILM, "2026-12-30"),
    from_other("When a bad spot is caught in time, VMware ESXi 7 and 8 shut down \"the Virtual Machine consuming that page\", and the server stays up. Other servers can then start the machine again.", *_VMWARE, "2026-12-30"),
    from_other("In a test by Lenovo with the same technique, a bad spot outside the protected part stopped the whole server. Of 128 GB with 25% kept twice, 96 can be used. Single machines can be let into the protected part.",
               *_LENOVO, "2026-12-30"),
    worked_out("The copy takes 12.5% of 512 GB, which is 64. The part it copies is another 64, and that can still be used. So 384 GB are ordinary and 448 can be used."),
    illustrative("A server with two processors and sixteen modules of 32 GB, forty machines of 9 GB each, and the two buyers."),
]

#: What was built differently from product_specs/DellFaultResilientMemory.md, and why.
CHANGES = [
    "The spec doubted its own sum, because the split came from Lenovo. Dell's white paper settles it: the share that is chosen is what the copy costs, 12.5% or 25%, against 50% for everything.",
    "The spec's three houses side by side are one house that changes from step to step.",
    "A sixth step was added for what it costs every day, so that the step about the guests is followed by the price.",
    "The spec asked what happens today when a spot breaks in a guest. VMware shuts down that one machine if the fault is caught in time. In Lenovo's test the whole server stopped. The twin says 39 at best.",
    "Whether the newest servers, such as the R770, still have the setting was not found. The pages read are for the R960 and older ones.",
]
