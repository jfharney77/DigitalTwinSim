"""The Latitude 7455 with its bottom off, and beside it the software as layers.

The left half is the machine, the right half is not something one can touch. The
outlines were traced by eye on Dell's exploded picture on 2026-12-30.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("fan", "fan", "Fan", (2, 2, 10, 10), dict(
        novice="It blows the warmth out of the laptop.", standard="The one fan, at the end of the heat sink.", expert="Single fan.")),
    _r("heat-sink", "heatsink", "Heat sink", (14, 2, 13, 10), dict(
        novice="A metal piece that carries the processor's warmth to the fan.", standard="It lies on the processor and leads its heat to the fan.", expert="Heat pipe and sink over the SoC.")),
    _r("mobile-card", "slot", "Mobile data card", (29, 2, 10, 10), dict(
        novice="In some of these laptops there is a card for mobile data, like the one in a phone.",
        standard="The mobile data card, only in builds that have it.", expert="WWAN card, optional.")),
    _r("battery", "battery", "Battery", (2, 14.5, 37, 9.5), dict(
        novice="The battery fills most of the front of the laptop.", standard="A battery of 54 Wh, held inside. Dell's shop page gives no running time.", expert="3-cell, 54 Wh.")),
    _r("board", "board", "System board", (2, 26.5, 37, 27.5), dict(
        novice="The main board. The processor and the memory are fixed to it.", standard="The system board, with the processor and the memory fixed to it.", expert="Mainboard, SoC and LPDDR5X on board.")),
    _r("ssd", "storage", "SSD", (4, 30.5, 14, 8.5), dict(
        novice="Where programs and files are kept. The pieces that Windows has translated are kept here too.",
        standard="The drive. Windows keeps its store of translated blocks here, as it does all its files.", expert="M.2 SSD, holds the translation cache."), parent="board"),
    _r("memory", "memory", "Memory", (4, 41.5, 14, 10.5), dict(
        novice="What the laptop has at hand while it works. It is soldered on and can't be added to later.", standard="32 GB of memory on the board itself.", expert="32 GB LPDDR5X-8448, onboard."), parent="board"),
    _r("processor", "processor", "Arm processor", (21, 38, 16, 14), dict(
        novice="The part that carries out programs. It understands one set of orders, called Arm. Programs written for Intel or AMD use a different set.",
        standard="Snapdragon X Elite, 12 cores, an Arm design. It carries out Arm instructions and no others. Dell's picture gives it no number of its own; it sits on the system board.",
        expert="Snapdragon X1E-80-100, 12 cores, ARM64 only."), parent="board"),
    _r("native", "programs", "Built for Arm", (44, 2, 14, 18), dict(
        novice="Programs whose makers have made a version for this kind of processor. They run directly.",
        standard="Programs with an Arm version. Windows runs them directly.", expert="ARM64 applications."), grid=[6, 5]),
    _r("foreign", "programs", "Built for Intel or AMD", (62, 2, 21, 18), dict(
        novice="Programs written for the other kind of processor. They run here because Windows translates them on the way.",
        standard="Programs that exist only for Intel and AMD processors. They run through the translator.", expert="x64 and x86 user-mode applications."), grid=[9, 4]),
    _r("needs-driver", "programs", "Bring a driver", (87, 2, 11, 18), dict(
        novice="Programs that need to place a piece of their own inside Windows, and whose maker has made that piece only for the other kind of processor.",
        standard="Programs that install a driver of their own with no Arm version. The program could be translated; its driver can't.",
        expert="Applications with x64-only kernel drivers."), grid=[2, 3]),
    _r("translator", "engine", "Translator", (62, 24.5, 9.5, 11.5), dict(
        novice="A part of Windows that reads a program a piece at a time and rewrites each piece for this processor. It works above Windows, where programs live.",
        standard="Windows' translator, which Microsoft calls Prism. It turns blocks of Intel instructions into Arm ones as they are reached, for programs only.",
        expert="Prism: per-block JIT, user mode.")),
    _r("block-store", "cache", "Finished blocks", (75.5, 24.5, 9.5, 11.5), dict(
        novice="Every translated piece is kept here, so that it doesn't have to be done again tomorrow.",
        standard="The store of translated blocks. A service keeps them for the next start.", expert="Per-module translation cache."), gauge="up"),
    _r("windows", "software", "Windows 11", (44, 39, 54, 15), dict(
        novice="Windows, in a version made for this kind of processor. Programs stand on top of it. Drivers go inside it.",
        standard="Windows 11 Pro, the ARM64 build. Everything inside this frame has to be built for Arm.", expert="Windows 11 Pro ARM64.")),
    _r("windows-core", "os", "Runs the programs", (45.5, 42.5, 38, 9.5), dict(
        novice="The main part of Windows. It hands each program's orders to the processor, as long as they are orders the processor understands.",
        standard="Windows gives programs their turn on the processor. By the time code arrives here it is Arm code, built or translated.", expert="ARM64 kernel and user-mode host."), parent="windows"),
    _r("driver", "driver", "Driver", (87, 42.5, 9.5, 9.5), dict(
        novice="A small piece of software that works inside Windows, to run a printer or watch the network, for example. It must be written for this processor. Nothing here will translate it.",
        standard="Kernel code from outside Microsoft, such as a VPN's or a measuring device's. It has to be compiled for Arm.", expert="Kernel-mode component. ARM64 only."), parent="windows"),
]

#: When the picture was last looked at, and its edges on that screen.
PICTURES_SEEN = "2026-12-30"
_FRAME = (390, 0, 1050, 813)

LIVE_PICTURES = [
    LivePicture(
        id="major-components", label="All parts",
        image_url="https://dl.dell.com/content/guides/public/Html/latitude-7455-owners-manual/images/GUID-6238856B-AD0F-4B7F-B73C-C8A499BFEB69-low.jpg",
        page_url="https://www.dell.com/support/manuals/en-ng/latitude-14-7455-laptop/latitude-7455-owners-manual/major-components-of-latitude-7455-computers-shipped-with-wwan-support?guid=guid-79d29656-0277-4392-998e-11734214be47&lang=en-us",
        page_label="Major components, Latitude 7455 Owner's Manual", width=1950, height=2400, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="The Latitude 7455 taken apart, bottom of the laptop up, in the build with mobile data. The software half of the map has no picture.",
        hotspots=[outline("heat-sink", (620, 206, 933, 367), _FRAME, 3, "Heat sink"),
                  outline("board", (672, 262, 931, 450), _FRAME, 4, "System board"),
                  outline("processor", (757, 328, 797, 361), _FRAME, None, None, "Dell gives the processor no number. This is the square chip on the system board."),
                  outline("ssd", (895, 401, 934, 431), _FRAME, 7, "Solid state drive (SSD)"),
                  outline("battery", (686, 528, 933, 670), _FRAME, 9, "Battery"),
                  outline("fan", (507, 249, 635, 349), _FRAME, 20, "Fan"),
                  outline("mobile-card", (507, 239, 558, 276), _FRAME, 21, "WWAN card")]),
]

ANATOMY = IdeaAnatomy(
    id="lat7455", name="Latitude 7455", tagline="A business laptop with an Arm processor",
    height=56, left_caption="The laptop, from below", right_caption="The software, in layers",
    kind_labels={"fan": "fan", "heatsink": "heat sink", "slot": "mobile data card", "battery": "battery", "board": "system board", "storage": "drive", "memory": "memory",
                 "processor": "processor", "programs": "the company's programs", "engine": "translator", "cache": "store of translated blocks", "software": "Windows",
                 "os": "Windows itself", "driver": "drivers"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="This is a laptop for office work whose processor speaks a different language from the one most Windows programs were written in. Windows translates those programs while they run, and for "
               "most of them that is enough. It can't translate a driver, a small piece of software that works inside Windows itself. So a company that moves to this laptop has three piles of programs: "
               "ones made for it, ones that are translated, and ones that don't work until their maker brings out a new driver.",
        plain="A business laptop with an Arm processor. Programs made for Intel are translated as they run. Drivers can't be translated, so a program that needs an old driver doesn't work until its maker "
              "makes a new one.",
        standard="The Latitude 7455 is a business laptop with an Arm processor, a Snapdragon X Elite. Windows translates programs built for Intel and AMD block by block and keeps the result. Drivers run inside "
                 "Windows and have to be built for Arm. The programs that depend on one may be few, and they decide when a company can move.",
        technical="Snapdragon X1E-80-100 on ARM64 Windows 11. x86 and x64 user-mode code runs through Prism with a per-module cache; kernel-mode drivers need ARM64 builds. Plan a migration by its drivers.",
        expert="WoA laptop. User mode emulates, kernel mode does not. Driver inventory gates the rollout."),
    stats=[Stat(label="Processor", value="Snapdragon X Elite, 12 cores"), Stat(label="Memory", value="32 GB, on the board"), Stat(label="Battery", value="54 Wh"),
           Stat(label="Windows", value="11 Pro, ARM64 build"), Stat(label="Price", value="from $2,258, page of 2026-11-30")],
)
