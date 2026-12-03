"""Block map for the Dell PERC H975i (PERC 13) RAID controller, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 56 coordinate space that the frontend renders as SVG. The
subject is a subsystem, so the geometry is a functional block diagram, a
mental model of where a write goes and what keeps it, not a board layout
(project scope guardrail; the iDRAC twin set the idiom).

The drawing makes the twin's argument in space. A write travels left to right
along one row: the host, the PCIe link, the RAID-on-chip, the backplane, the
drives. Everything that makes an early acknowledgement honest is inside the
controller's outline and off that row: the cache above the chip, the flash
beside the cache, the energy pack below. The server's power and its
management controller are outside the outline, on the left. So when the
server's power fails, the picture shows what the trace says: everything
outside the outline goes dark, and the save path, cache to flash, is a short
hop that never leaves the controller and never touches a drive.
"""

from __future__ import annotations

from .leveling import L
from .models import ControllerAnatomy, ControllerRegion, SourceLink, Stat, Photo

#: A licensed photograph, locked in ``photos.lock.json`` (docs/IMAGE_PIPELINE.md).
PHOTO_PERC_4E_DC_BBU = Photo(
    url="/photos/perc-4e-dc-bbu-1600.webp",
    caption="A Dell PERC 4e/DC from 2004, a distant ancestor of PERC 13 and not the card this twin models. The cache memory sits on the daughterboard across the top, with a battery backup unit to hold it through a power cut; current PERCs save the cache to flash on stored energy instead.",
    credit="© Raimond Spekking / CC BY-SA 4.0 (via Wikimedia Commons) · CC BY-SA 4.0 · Wikimedia Commons",
)

_UNIFIED = (
    "https://www.dell.com/support/manuals/en-ca/perc-h965i-mx/"
    "perc_hba_unified_guide/"
)


def _drive(n: int, y: float) -> ControllerRegion:
    return ControllerRegion(
        id=f"drive-{n}", kind="drive", label=f"NVMe drive {n}", zone="drives",
        x=78, y=y, w=20, h=10,
        description=(
            "One of the array's NVMe solid-state drives. The map draws four "
            "of the sixteen NVMe drives Dell lists per H975i, enough for the "
            "RAID 5 group in the trace. The H975i is NVMe-only in Dell's "
            "guide (PCIe Gen 3, 4 and 5 drives, at most two lanes each); "
            "SAS and SATA drives belong to other PERC models. A write "
            "counts as on the drives in the twin's ledger only when its "
            "whole stripe, data and parity, has been written. The drives "
            "take their power from the server, so in a power cut they stop "
            "with it, wherever the flush had got to."
        ),
    )


ANATOMY = ControllerAnatomy(
    id="perc-h975i",
    name="Dell PERC H975i Front · PERC 13",
    vendor="Dell Technologies",
    form_factor="Front controller on the drive backplane of 17th-generation PowerEdge servers (R670, R770, R6715, R6725, R7715, R7725)",
    generation="PERC 13, Broadcom SAS5132W RAID-on-chip, PCIe Gen 5, NVMe only",
    year=2025,
    width=100,
    height=56,
    overview=L(
        novice=(
            "A RAID controller is a card inside a server that makes a group "
            "of drives behave like one drive that is both faster and safer "
            "than any of them alone. This one is Dell's PERC H975i. When "
            "the computer saves something, the controller can answer 'done' "
            "as soon as the data is in the controller's own memory, before "
            "it has reached the drives. That makes saving much quicker. It "
            "also sounds like a lie, because memory forgets everything the "
            "moment the power goes. This twin is about why it is not a "
            "lie. Next to the controller sits a small store of energy, a "
            "supercapacitor. If the power fails, that store keeps the "
            "controller alive for the few seconds it takes to copy its "
            "memory into a flash chip, the kind of memory that keeps data "
            "with no power. When the power returns, the controller reads "
            "the data back and finishes writing it to the drives. And if "
            "the energy store is not charged, the controller refuses to "
            "answer early at all. On the map, a save travels along the "
            "middle from left to right, and the three parts that keep the "
            "promise sit inside the controller's outline, above and below "
            "that path."
        ),
        plain=(
            "The PERC H975i is the hardware RAID controller for Dell's "
            "17th-generation PowerEdge servers. It sits at the front of "
            "the server on the drive backplane, connects to the host over "
            "16 lanes of PCIe Gen 5, and runs up to sixteen NVMe drives. "
            "In write-back mode it acknowledges a write as soon as the "
            "data is in its cache, before the drives have it. The cache is "
            "volatile, so that acknowledgement is backed by an energy "
            "pack, a supercapacitor on this generation: if server power "
            "fails, the pack runs the controller long enough to copy the "
            "cache to on-board flash, where Dell says it stays "
            "indefinitely, and the data is written to the drives after "
            "the next power-on. If the pack is missing, failed or below "
            "its charge threshold, the controller falls back to "
            "write-through and waits for the drives. Dell publishes no "
            "cache size or pack capacity for the H975i; the twin's "
            "figures are illustrative."
        ),
        standard=(
            "The PERC H975i (PERC 13) is Dell's hardware RAID controller "
            "for 17th-generation PowerEdge servers. Dell's guide gives its "
            "outline: a front controller that mounts on the drive "
            "backplane, a Broadcom SAS5132W RAID-on-chip, a 16-lane PCIe "
            "Gen 5 host interface, NVMe drives only (sixteen per "
            "controller), RAID 0, 1, 5, 6, 10, 50 and 60, an integrated "
            "RAID cache, and a supercapacitor as its energy pack where "
            "the PERC 12 H965i used a battery. The twin follows one idea: "
            "an acknowledged write survives a power cut. In write-back "
            "mode the controller signals completion when its cache has "
            "the data, so for a moment an acknowledged write exists only "
            "in volatile memory. That is honest because of what stands "
            "behind it. If power fails, the energy pack runs the chip, "
            "the cache and the flash for the seconds it takes to copy the "
            "cache into non-volatile flash, where Dell says it remains "
            "indefinitely; at the next power-on the preserved writes are "
            "flushed to the drives. And when the pack cannot cover that "
            "save (missing, failed, or below its charge threshold) the "
            "controller moves to write-through on its own, which is "
            "slower and is the honest cost. The map draws the data path "
            "along one row and puts the cache, the flash and the energy "
            "pack inside the controller's outline, off that row. Dell "
            "publishes no cache size for the H975i (the 8 GB in some "
            "listings is the H965i's), no pack capacity and no save time, "
            "so the twin's sizes, joules, latencies and timings are "
            "illustrative."
        ),
        technical=(
            "PERC H975i Front (PERC 13), per Dell's guide: Broadcom "
            "SAS5132W RAID-on-chip; host x16 PCIe Gen 5; NVMe only, Gen "
            "3/4/5 at up to x2 per drive, 16 drives per controller; RAID "
            "0/1/5/6/10/50/60; 64 KB strip; 'Integrated RAID cache' with "
            "no published size (the H965's is 8 GB DDR4); non-volatile "
            "cache via flash offload; energy pack is a supercapacitor "
            "(H965: battery). Policies: write-back (default), "
            "write-through, force write-back; write-back requires the "
            "pack present and in good condition, and virtual disks drop "
            "to write-through below the charge threshold. Asserted by the "
            "twin: acknowledged = on drives + in cache + in flash on "
            "every step; no acknowledgement from cache unless the pack "
            "holds a full save's energy with margin; the save runs on the "
            "pack alone with host and drives dark; save energy < pack "
            "energy, new and aged; the acknowledged count never falls. "
            "All sizes, joules and times are illustrative."
        ),
        expert=(
            "H975i: SAS5132W, x16 Gen 5 host, 16 NVMe, integrated cache, "
            "supercap pack, NAND offload. Write-back needs the pack above "
            "threshold; else write-through. Ledger acked = drives + cache "
            "+ flash closes every step. Sizes and joules illustrative."
        ),
    ),
    regions=[
        ControllerRegion(
            id="idrac", kind="management", label="iDRAC", zone="server",
            x=2, y=4, w=14, h=9,
            description=(
                "The server's management controller (iDRAC, the integrated "
                "Dell Remote Access Controller). It does not sit in the "
                "data path; it watches. Dell's guide says the energy pack's "
                "status is reported in iDRAC as charging, degraded or "
                "ready, with alerts such as energy pack failed and write "
                "policy changed to write-through, and advises waiting for "
                "ready before production load. It is drawn outside the "
                "controller's outline because it shares the server's fate "
                "in a power cut: the report of the pack's health is not "
                "part of what keeps the promise. This repo's DellIDRAC "
                "twin follows its own bring-up."
            ),
        ),
        ControllerRegion(
            id="host", kind="host", label="Host server", zone="server",
            x=2, y=17, w=14, h=22,
            description=(
                "The server's processors and operating system, where "
                "writes come from: a PowerEdge R770 in the trace, one of "
                "the 17th-generation servers Dell lists for this "
                "controller (this repo's DellPowerEdgeR770 twin follows "
                "its power-on). The host sees a virtual disk, not drives. "
                "What it relies on is the acknowledgement: once the "
                "controller says a write is complete, a database above it "
                "may tell a customer the transaction is done. A write "
                "that was never acknowledged is different. The host knows "
                "it did not finish and will retry it or report an error, "
                "so losing one breaks no promise."
            ),
        ),
        ControllerRegion(
            id="server-power", kind="power", label="Server power", zone="server",
            x=2, y=43, w=14, h=9,
            description=(
                "The server's power supplies and the rail that feeds the "
                "controller, the backplane and the drives. In normal "
                "running it powers everything on the map and charges the "
                "energy pack. It is drawn outside the controller's "
                "outline, at the far side from the drives, because the "
                "trace takes it away: when it fails, the host, the "
                "drives and iDRAC stop together, and the controller has "
                "only what is inside its own outline."
            ),
        ),
        ControllerRegion(
            id="host-link", kind="link", label="PCIe x16 Gen 5", zone="link",
            x=18, y=26.5, w=10, h=3,
            description=(
                "The link between the host and the controller: 16 lanes of "
                "PCIe Gen 5, per Dell's guide. The H975i is a front "
                "controller, mounted on the drive backplane at the front "
                "of the server instead of in a rear card slot. Writes "
                "arrive across this link and acknowledgements go back "
                "across it. The twin's promise is about what has crossed "
                "it in the return direction: an acknowledgement, once "
                "sent, is never taken back."
            ),
        ),
        ControllerRegion(
            id="cache", kind="cache", label="Cache memory", zone="controller",
            x=30, y=5, w=15, h=13,
            description=(
                "The controller's cache: fast, volatile memory. In "
                "write-back mode a write is acknowledged as soon as it is "
                "here. Dell's guide describes the H975i's cache only as an "
                "integrated RAID cache and gives no size; Broadcom says "
                "the chip's cache is fully integrated and needs no "
                "separate memory devices on the board. The 8 GB DDR4 "
                "figure in some listings is the PERC 12 H965i's. The twin "
                "assumes 8 GB for its energy sum, as a worst case, and "
                "says so wherever the number appears. Volatile means "
                "exactly this: with no power, the contents are gone, "
                "which is why the two blocks beside and below it exist."
            ),
        ),
        ControllerRegion(
            id="flash", kind="flash", label="Backup flash", zone="controller",
            x=49, y=5, w=17, h=13,
            description=(
                "Non-volatile NAND flash on the controller, the "
                "destination of the save. Dell's guide calls the result "
                "the non-volatile cache: in a power outage the cache data "
                "is transferred to flash storage, where it remains until "
                "power is restored and the system is started, and data "
                "written there is stored indefinitely. Flash is too slow "
                "to stand in for the cache in normal running, and it "
                "wears, so it is written only in an emergency. It is "
                "drawn at least as large as the cache because it has to "
                "hold all of it, and directly beside the cache because "
                "the save is a short copy that never leaves the "
                "controller. Its size and write rate in the twin are "
                "illustrative."
            ),
        ),
        ControllerRegion(
            id="roc", kind="roc", label="RAID-on-chip · SAS5132W", zone="controller",
            x=30, y=22, w=36, h=12,
            description=(
                "The controller's processor: a Broadcom SAS5132W "
                "RAID-on-chip, per Dell's guide (the H965 used the "
                "SAS4116W). It terminates the host link, decides where "
                "each write goes, computes parity, drives the NVMe "
                "drives, and applies the cache policy. It is drawn across "
                "the whole width of the controller on the row a write "
                "travels, with the link on its left and the backplane on "
                "its right. It is also the one block that works in both "
                "lives of the controller: on server power it moves writes "
                "to the drives, and on the energy pack it does one job "
                "only, copying the cache to flash."
            ),
        ),
        ControllerRegion(
            id="energy-pack", photo=PHOTO_PERC_4E_DC_BBU, kind="energy", label="Energy pack",
            zone="controller",
            x=38, y=40, w=20, h=11,
            description=(
                "The energy pack. On the H975i it is a supercapacitor, "
                "where the PERC 12 H965i used a lithium-ion battery "
                "(Dell's guide). Its purpose, in Dell's words, is only to "
                "transfer cached data to flash during a sudden power "
                "loss, which takes seconds, so it needs to deliver a "
                "little energy quickly and not to store much. Dell says "
                "it typically recharges within a few minutes and "
                "discharges within hours to days when the server is off, "
                "which is harmless once the data is in flash. A learn "
                "cycle that measures it runs after every cold boot and "
                "every 24 hours and takes 5 to 10 minutes. The controller "
                "uses write-back only while the pack is present, healthy "
                "and above its charge threshold. Dell publishes no "
                "capacity; the twin's 800 J is illustrative. On Dell's "
                "card the pack sits in a holder in the server and is "
                "cabled to the controller; the map draws it inside the "
                "outline because it belongs to the controller's side of "
                "a power cut."
            ),
        ),
        ControllerRegion(
            id="backplane", kind="backplane", label="Backplane", zone="drives",
            x=70, y=5, w=4, h=46,
            description=(
                "The drive backplane: the board the drives plug into, and "
                "on this generation the board the controller mounts on. "
                "It carries PCIe to each NVMe drive and the server's "
                "power to all of them. Everything to the right of it is "
                "outside the controller's protection in a power cut. The "
                "save never crosses it."
            ),
        ),
        _drive(1, 5),
        _drive(2, 17),
        _drive(3, 29),
        _drive(4, 41),
    ],
    stats=[
        Stat(label="RAID-on-chip (Dell)", value="Broadcom SAS5132W"),
        Stat(label="Host interface (Dell)", value="16-lane PCIe Gen 5"),
        Stat(label="Drives (Dell)", value="NVMe only, Gen 3 / 4 / 5, 16 per controller"),
        Stat(label="RAID levels (Dell)", value="0, 1, 5, 6, 10, 50, 60"),
        Stat(label="Cache (Dell)", value="Integrated RAID cache; size not published"),
        Stat(label="Energy pack (Dell)", value="Supercapacitor; capacity not published"),
        Stat(label="Pack recharge (Dell)", value="Typically within a few minutes"),
        Stat(label="Learn cycle (Dell)", value="Every cold boot and every 24 h; 5 to 10 minutes"),
        Stat(label="Preserved cache retention (Dell)", value="Indefinitely, in flash"),
        Stat(label="Write policies (Dell)", value="Write-back (default), write-through, force write-back"),
        Stat(label="Cache size, joules, latencies and timings in the trace", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label="Dell — PERC and HBA Controllers Unified User's Guide: technical specifications of H965 and H975 series (chip, host interface, drive types, cache, energy pack)",
            url=_UNIFIED + "technical-specifications-of-h965-and-h975-series-controllers?guid=guid-1f38aebb-21cf-449c-8a02-d61cc3cfcb1d&lang=en-us",
        ),
        SourceLink(
            label="Dell — Unified User's Guide: features of H975i Front (connectors, energy pack)",
            url=_UNIFIED + "features-of-h975i-front?guid=guid-e44a7308-4f50-454b-a6cc-eb295dde59f6&lang=en-us",
        ),
        SourceLink(
            label="Dell — Unified User's Guide: conditions under which write-back is used",
            url=_UNIFIED + "conditions-under-which-write-back-is-used?guid=guid-c4c432ea-487c-44ac-ace5-50c5e548c6ba&lang=en-us",
        ),
        SourceLink(
            label="Dell — Unified User's Guide: conditions under which forced write-back with no energy pack is used",
            url=_UNIFIED + "conditions-under-which-forced-write-back-with-no-energy-pack-is-used?guid=guid-4d4bdefb-e3cd-4933-9d06-24e794365eec&lang=en-us",
        ),
        SourceLink(
            label="Dell — Unified User's Guide: cache preservation with non-volatile cache",
            url=_UNIFIED + "cache-preservation-with-nonvolatile-cache?guid=guid-ff7fbf7f-d72b-4039-90fe-5aa2b5d53988&lang=en-us",
        ),
        SourceLink(
            label="Dell — Unified User's Guide: energy pack transparent learn cycle",
            url=_UNIFIED + "energy-pack-transparent-learn-cycle?guid=guid-cc9e4f4b-4ef0-47a0-bd55-686acda803a4&lang=en-us",
        ),
        SourceLink(
            label="Dell — Unified User's Guide: frequently asked questions (supercapacitor recharge and discharge, iDRAC status, switch to write-through)",
            url=_UNIFIED + "frequently-asked-questions?guid=guid-bb37df23-c636-40e3-b59e-0307c2d3aea0&lang=en-us",
        ),
        SourceLink(
            label="Dell — Unified User's Guide: support matrices for 17G and 16G PowerEdge servers",
            url=_UNIFIED + "perc-and-hba465-series-controller-support-matrices-for-17g-and-16g-poweredge-servers?guid=guid-c4a929ec-bae6-418c-a07c-ce20b07032e8&lang=en-us",
        ),
        SourceLink(
            label="Dell PERC13 and PERC12 User's Guide, June 2025, Rev. A00 (read from a third-party mirror; the dell.com copy did not load)",
            url="https://cdn.accentuate.io/10191978463544/8155358527573/dell-perc13-h975i-v1758740413326.pdf",
        ),
        SourceLink(
            label="Dell — PowerEdge R770 spec sheet (lists Front PERC H975i)",
            url="https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r770-spec-sheet.pdf",
        ),
        SourceLink(
            label="Dell KB 000131648 — list of PERC types (the H965i's 8 GB DDR4 flash-backed cache)",
            url="https://www.dell.com/support/kbdoc/en-us/000131648/list-of-poweredge-raid-controller-perc-types-for-dell-emc-systems",
        ),
        SourceLink(
            label="Broadcom — SAS5132W product brief (fully integrated RAID cache; ONFI flash backup at power fail)",
            url="https://docs.broadcom.com/doc/SAS5132W-PB",
        ),
        SourceLink(
            label="StorageReview — Dell PERC13 review, September 2025 (hands-on; performance figures are StorageReview's)",
            url="https://www.storagereview.com/review/dell-perc13",
        ),
    ],
)


WRITE_INTRO_TITLE = L(
    novice="The controller says “done” early, and here is why that is honest",
    plain="One burst of writes, carried through a power cut",
    standard="An acknowledged write survives a power cut",
    technical="H975i write-back trace: ack, cut, flash offload, replay",
    expert="H975i write-back through power loss",
)

WRITE_INTRO = L(
    novice=(
        "Follow some data from the moment a computer saves it. First the "
        "controller is careful: its small energy store is empty, so it "
        "will not say 'done' until the drives really have the data. Once "
        "the store is charged, it starts answering early, as soon as the "
        "data is in its own memory. Then the power fails with the job "
        "half finished. Watch the controller carry on alone for twenty "
        "seconds, copy its memory into a chip that needs no power, and "
        "sit dark for three days. When the power comes back it finishes "
        "the job. One counter matters: acknowledged writes lost. It is "
        "worked out at every step from where the data is, and it should "
        "never leave zero."
    ),
    plain=(
        "Follow one burst of writes. The controller starts in "
        "write-through because its energy pack is empty, switches to "
        "write-back once the pack is charged, and acknowledges the burst "
        "from cache. Power fails mid-flush. The pack runs the controller "
        "while the cache is copied to flash, the server stays dark for "
        "three days, and after power returns the preserved writes are "
        "flushed to the drives. Watch the ledger: acknowledged equals on "
        "drives plus in cache plus in flash, on every step."
    ),
    standard=(
        "Follow one burst of writes through a power cut. The controller "
        "comes up in write-through, because its energy pack is below "
        "threshold, and pays for that on the first writes. Once the pack "
        "holds enough for a save it arms write-back and acknowledges a "
        "2 GiB burst from cache. Server power fails with the flush half "
        "done; on stored energy alone the cache is copied to flash; "
        "nothing is powered for three days; power returns and the "
        "preserved writes are flushed. A ledger runs beside the map: "
        "acknowledged = on drives + in cache + in flash, and the "
        "difference, acknowledged writes lost, is computed on every step. "
        "The table underneath runs the same cut under three policies. "
        "The policy rule and the flash-backed save are Dell's documented "
        "behaviour; sizes, joules, latencies and timings are "
        "illustrative."
    ),
    technical=(
        "Trace: cold boot in write-through (pack below threshold), charge, "
        "arm write-back, 32,768 x 64 KiB acknowledged from cache, partial "
        "flush, power loss, cache-to-NAND offload on the supercapacitor, "
        "72 h dark, restore, replay. Ledger acked = drives + cache + "
        "flash closes each step. Figures illustrative."
    ),
    expert=(
        "Write-through until armed; ack from cache; cut; offload; dark; "
        "replay. Ledger closes, lost = 0."
    ),
)
