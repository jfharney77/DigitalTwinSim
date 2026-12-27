"""Chassis-anatomy data: an annotated floorplan of the PowerEdge R760xa.

Front of the chassis at x=0 (left), rear at x=100. The front-to-back order
(GPU risers at the front sides with the drive bay between them, then the fans,
then processors and memory, then rear risers and supplies) is put together
from the manual's parts list for "Inside the system", its note that the fans'
airflow arrow faces the rear, Dell's spec sheet ("front-facing accelerators")
and a launch article. Dell's layout drawing was not seen, so shapes, sizes and
which side each processor sits on are stylized.

The map depends on the build: a double-width configuration has four front card
positions, a single-width one eight, and the twelve-card build also fills the
four rear slots.
"""

from __future__ import annotations

from .builds import BUILDS, DEFAULT_BUILD, Build
from .leveling import L
from .models import ChassisAnatomy, ChassisRegion, SourceLink, Stat

WIDTH = 100
HEIGHT = 46

#: (y, height) of each front slot's strip. Processor 1's riser is drawn at the
#: top, the same side as processor 1.
_DW_STRIPS = {36: (0.5, 7.5), 38: (8.4, 7.5), 31: (30.1, 7.5), 33: (38.0, 7.5)}
_SW_STRIPS = {
    35: (0.5, 3.7), 36: (4.4, 3.7), 37: (8.3, 3.7), 38: (12.2, 3.7),
    31: (30.1, 3.7), 32: (34.0, 3.7), 33: (37.9, 3.7), 34: (41.8, 3.7),
}
_REAR_STRIPS = {1: (9.5, 4.6), 2: (14.5, 4.6), 7: (27.0, 4.6), 8: (32.0, 4.6)}


def card_region_id(slot: int) -> str:
    return f"gpu-{slot}"


def front_card_regions(build: Build) -> list[str]:
    return [card_region_id(f.slot) for f in build.fitted if f.front]


def rear_card_regions(build: Build) -> list[str]:
    return [card_region_id(f.slot) for f in build.fitted if not f.front]


def _box(rid: str, kind: str, label: str, x: float, y: float, w: float, h: float,
         description: str, z: float = 1.0, height: float = 3.0) -> ChassisRegion:
    return ChassisRegion(id=rid, kind=kind, label=label, x=x, y=y, w=w, h=h,
                         description=description, z=z, height=height)


def _card_text(slot: int, riser: str, cpu: int, fitted: bool, front: bool, card: str) -> str:
    if not fitted:
        return L(
            novice=(
                f"Card position {slot}, empty in this build. A card plugged in "
                f"here would talk to processor {cpu}, because that is where the "
                "wires from this position go."
            ),
            standard=(
                f"Slot {slot} on riser {riser}, empty in this build. Its PCIe "
                f"lanes belong to processor {cpu}."
            ),
            expert=f"Slot {slot}, {riser}, CPU {cpu}: empty.",
        )
    if front:
        return L(
            novice=(
                f"A graphics processor card in position {slot}, at the front of "
                "the server. It takes the cold air first and warms it for "
                f"everything behind. It talks to processor {cpu}. A card in this "
                "server cannot be pulled out while the power is on."
            ),
            standard=(
                f"{card} in slot {slot}, riser {riser}, on processor {cpu}'s "
                "PCIe lanes. It sits ahead of the fans and processors, and the "
                "slot is not hot-swappable."
            ),
            expert=f"{card}; slot {slot}, {riser}, CPU {cpu}. Front, not hot-swap.",
        )
    return L(
        novice=(
            f"A graphics card in position {slot}, at the back of the server. It "
            "sits behind the processors in the air stream, so its heat leaves "
            f"the case without warming them. It talks to processor {cpu}."
        ),
        standard=(
            f"{card} in rear slot {slot}, riser {riser}, on processor {cpu}. "
            "Downstream of the processors, so its watts are not part of their "
            "inlet rise."
        ),
        expert=f"{card}; rear slot {slot}, {riser}, CPU {cpu}. Not in the inlet term.",
    )


def _cards(build: Build) -> list[ChassisRegion]:
    fitted = {f.slot: f for f in build.fitted}
    slots = build.slots
    strips = _DW_STRIPS if build.config == "dw" else _SW_STRIPS
    out = []
    for slot, (y, h) in strips.items():
        riser, cpu = slots[slot]
        f = fitted.get(slot)
        name = "350 W DW" if build.card.watts == 350 else "A2"
        label = f"slot {slot} · {name if f else 'empty'} · CPU {cpu}"
        out.append(_box(card_region_id(slot), "gpu", label, 4, y, 24, h,
                        _card_text(slot, riser, cpu, f is not None, True, build.card.name),
                        z=1, height=4))
    return out


def _rear(build: Build) -> list[ChassisRegion]:
    fitted = {f.slot: f for f in build.fitted if not f.front}
    if fitted:
        out = []
        for slot, (y, h) in _REAR_STRIPS.items():
            riser, cpu = build.slots[slot]
            out.append(_box(card_region_id(slot), "gpu", f"slot {slot} · A2 · CPU {cpu}",
                            78, y, 21.5, h,
                            _card_text(slot, riser, cpu, slot in fitted, False, build.card.name),
                            z=2, height=3))
        return out
    return [
        _box("r1v", "expansion", "riser R1V · slots 1, 2", 78, 9.5, 21.5, 9.6, L(
            novice=(
                "A rear card holder on processor 1's side, for two cards such as "
                "network adapters. Behind the processors, so whatever sits here "
                "does not warm them."
            ),
            standard=(
                "Rear riser R1V, slots 1 and 2 on processor 1: full-height, "
                "half-length x16 cards, typically networking."
            ),
            expert="R1V, slots 1-2, CPU 1.",
        ), z=2, height=3),
        _box("r4t", "expansion", "riser R4T · slots 7, 8", 78, 27.0, 21.5, 9.6, L(
            novice=(
                "The matching rear card holder on processor 2's side, for two "
                "more cards such as network adapters."
            ),
            standard="Rear riser R4T, slots 7 and 8 on processor 2.",
            expert="R4T, slots 7-8, CPU 2.",
        ), z=2, height=3),
    ]


def _fixed() -> list[ChassisRegion]:
    out = [
        _box("ear-left", "management", "panel", 0.5, 0.5, 3, 8, L(
            novice="A small panel of buttons and lights on one front corner, used by the person standing at the rack.",
            standard="Control panel on one rack ear; the manual shows panels at both.",
            expert="Ear control panel.",
        ), z=0, height=4),
        _box("ear-right", "management", "panel", 0.5, 37.5, 3, 8, L(
            novice="The other front corner panel, with more buttons and ports for the person at the rack.",
            standard="Control panel on the other rack ear.",
            expert="Second ear panel.",
        ), z=0, height=4),
        _box("backplane", "storage", "drive bay · 8 x 2.5 in", 4, 17.0, 18, 12, L(
            novice=(
                "Slots for up to eight small drives, between the two sets of "
                "graphics cards. Drives keep data when the power is off. Some "
                "versions of this server hold six of a different shape instead."
            ),
            standard=(
                "The front drive cage between the GPU risers: up to 8 x 2.5-inch "
                "SAS, SATA or NVMe, or 6 x 2.5-inch NVMe, or 6 x E3.S."
            ),
            expert="8x2.5 SAS/SATA/NVMe, 6x2.5 NVMe or 6xE3.S.",
        ), z=0, height=3),
    ]
    for i in range(6):
        out.append(_box(f"fan-{i}", "cooling", f"fan {i + 1}", 31, 0.5 + i * 7.55, 7, 7.1, L(
            novice=(
                "One of six fans across the middle of the case. They pull air in "
                "past the graphics cards and push it over the processors. All "
                "six must be fitted, and there is only one kind of fan for this "
                "server."
            ),
            standard=(
                "One of six standard (STD) hot-plug fans. The manual requires all "
                "six in every configuration and lists no other fan type."
            ),
            expert="STD fan, 1 of 6, mandatory.",
        ), z=0, height=5))
    cpu_text = {
        1: L(
            novice=(
                "The first main processor, under a metal heat sink. The air it "
                "gets has already passed the graphics cards. Half the card "
                "positions are wired to it."
            ),
            standard=(
                "Processor 1, a 4th or 5th generation Intel Xeon Scalable, behind "
                "the fans. Slots 1, 2 and the RF1 riser hang off it, and it "
                "breathes air the front cards have warmed."
            ),
            expert="CPU 1; owns RF1x and R1V. Preheated inlet.",
        ),
        2: L(
            novice=(
                "The second main processor. The other half of the card positions "
                "are wired to it, so a card on one side reaches a card on the "
                "other only through the link between the two processors."
            ),
            standard=(
                "Processor 2. Slots 7, 8 and the RF2 riser hang off it, so traffic "
                "to processor 1's cards crosses the processor interconnect."
            ),
            expert="CPU 2; owns RF2x and R4T.",
        ),
    }
    out.append(_box("cpu1", "cpu", "processor 1", 45, 9, 18, 10.5, cpu_text[1], z=0, height=4))
    out.append(_box("cpu2", "cpu", "processor 2", 45, 26.5, 18, 10.5, cpu_text[2], z=0, height=4))
    dimm = L(
        novice=(
            "A row of eight memory sticks beside a processor. Memory holds what "
            "the server is working on. These rows sit in the same warmed air as "
            "the processors."
        ),
        standard=(
            "Eight of the 32 DDR5 RDIMM slots. They share the processors' "
            "preheated air, and Dell limits 96 GB modules to a 30 or 35 degree "
            "room depending on how they are populated."
        ),
        expert="8 of 32 DDR5 RDIMM slots; 96 GB carries its own inlet limit.",
    )
    for rid, label, y, h in (
        ("dimm-a1", "DIMMs · CPU 1", 0.5, 8), ("dimm-a2", "DIMMs · CPU 1", 20, 2.8),
        ("dimm-b1", "DIMMs · CPU 2", 23.2, 2.8), ("dimm-b2", "DIMMs · CPU 2", 37.5, 8),
    ):
        out.append(_box(rid, "memory", label, 45, y, 18, h, dimm, z=0, height=2))
    out += [
        _box("board", "board", "system board", 65, 9, 11, 16, L(
            novice="The main circuit board that everything plugs into or connects to.",
            standard="The system board and its chipset.",
            expert="System board.",
        ), z=0, height=1),
        _box("idrac", "management", "iDRAC9", 65, 27, 11, 10, L(
            novice=(
                "The small management computer that stays on whenever the server "
                "has power, so it can be checked and controlled from far away."
            ),
            standard="iDRAC9, the management controller, awake on standby power.",
            expert="iDRAC9 BMC.",
        ), z=0, height=2),
        _box("psu1", "power", "PSU 1", 78, 0.5, 21.5, 8.5, L(
            novice=(
                "One of two power supplies. With two, one can fail or be swapped "
                "while the server runs, as long as the other alone is big enough."
            ),
            standard=(
                "Hot-swap supply: 3200 W, 2800 W or 2400 W. A 2400 W unit delivers "
                "only 1400 W on 100 to 120 V."
            ),
            expert="PSU 1; 2400 W derates to 1400 W at low line.",
        ), z=0, height=4),
        _box("ocp", "expansion", "OCP network", 78, 19.5, 21.5, 3.5, L(
            novice="A slot for the server's main network card.",
            standard="The OCP 3.0 network card slot.",
            expert="OCP 3.0.",
        ), z=0, height=2),
        _box("boss", "storage", "BOSS-N1", 78, 23.2, 21.5, 3.5, L(
            novice="Two small drives set aside to hold the operating system, so the front drives stay free for data.",
            standard="Optional BOSS-N1 boot module: two M.2 NVMe drives for the operating system.",
            expert="BOSS-N1, optional.",
        ), z=0, height=2),
        _box("psu2", "power", "PSU 2", 78, 37, 21.5, 8.5, L(
            novice="The second power supply, a twin of the first.",
            standard="The second hot-swap supply.",
            expert="PSU 2.",
        ), z=0, height=4),
    ]
    return out


SOURCES = [
    SourceLink(
        label="Dell: PowerEdge R760xa product page (processors, drive bays, 12 PCIe slots, 2800 W and 2400 W supplies, air cooled)",
        url="https://www.dell.com/en-us/shop/ipovw/poweredge-r760xa",
    ),
    SourceLink(
        label="Dell: R760xa Installation and Service Manual, Expansion card installation guidelines (risers, slots, processors, maximum cards)",
        url="https://www.dell.com/support/manuals/en-us/poweredge-r760xa/r760xa_ism_pub/expansion-card-installation-guidelines?guid=guid-ac875fab-425e-40d6-9f84-e1ad4c8784b1&lang=en-us",
    ),
    SourceLink(
        label="Dell: same manual, Thermal restriction matrix (35 degrees C, six STD fans, 96 GB DIMM limits)",
        url="https://www.dell.com/support/manuals/en-us/poweredge-r760xa/r760xa_ism_pub/thermal-restriction-matrix?guid=guid-b571fa4a-72cb-4908-922f-bd96e1fa33cc&lang=en-us",
    ),
    SourceLink(
        label="Dell: same manual, Thermal air restrictions (A2, A3 and A4)",
        url="https://www.dell.com/support/manuals/en-us/poweredge-r760xa/r760xa_ism_pub/thermal-air-restrictions?guid=guid-4dcc861a-ca7a-4604-a042-879517a107eb&lang=en-us",
    ),
    SourceLink(
        label="Dell: same manual, Environmental specifications (class ranges and altitude derating)",
        url="https://www.dell.com/support/manuals/en-us/poweredge-r760xa/r760xa_ism_pub/environmental-specifications?guid=guid-c75a7625-3df5-48d0-aa6f-dd5b45018d3b&lang=en-us",
    ),
    SourceLink(
        label="Dell: same manual, PSU specifications (3200, 2800 and 2400 W; 1400 W at low line)",
        url="https://www.dell.com/support/manuals/en-us/poweredge-r760xa/r760xa_ism_pub/psu-specifications?guid=guid-2ebf92fd-db27-464f-b853-d8b7b93e8ec1&lang=en-us",
    ),
    SourceLink(
        label="Dell: same manual, Inside the system (parts list; the drawing itself was not seen)",
        url="https://www.dell.com/support/manuals/en-us/poweredge-r760xa/r760xa_ism_pub/inside-the-system?guid=guid-9cb209e8-f68e-419d-b445-12cc6104a3dd&lang=en-us",
    ),
    SourceLink(
        label="Dell: PowerEdge R760xa spec sheet, mirror copy (up to 4 double-width or 12 single-width cards, 32 DIMM slots)",
        url="https://cdn.shopify.com/s/files/1/0587/2150/1393/files/poweredge-r760xa-spec-sheet.pdf",
    ),
    SourceLink(
        label="StorageReview: Dell PowerEdge R760xa released, May 2023 (GPU bays at the front sides, ahead of six fans)",
        url="https://www.storagereview.com/news/dell-poweredge-r760xa-released",
    ),
]

_OVERVIEW = L(
    novice=(
        "A look down into the server with its lid off, front on the left. The "
        "graphics processor cards sit at the very front, on both sides of the "
        "drive bay, where the air reaches them straight from the room. Behind them is a row of six "
        "fans, then the two main processors with their memory, and at the back "
        "the power supplies and spare card positions. So the air the processors "
        "breathe has already been warmed by the graphics cards. Each card is "
        "also wired to only one of the two processors, which matters when the "
        "cards need to pass data to each other."
    ),
    standard=(
        "The R760xa from above, front on the left: GPU risers at the front "
        "corners with the drive cage between them, six fans, two processors and "
        "their DIMMs, then rear risers and supplies. The cards breathe first, so "
        "the processors and memory get preheated air. Each riser belongs to one "
        "processor, so some card-to-card traffic has to cross between sockets."
    ),
    expert=(
        "Front-GPU 2U, 2S. GPUs, fans, CPUs/DIMMs, rear risers, PSUs. RF1x on "
        "CPU 1, RF2x on CPU 2."
    ),
)


def anatomy_for(build_id: str = DEFAULT_BUILD) -> ChassisAnatomy:
    build = BUILDS[build_id]
    return ChassisAnatomy(
        id=f"r760xa-{build.id}",
        name="Dell PowerEdge R760xa",
        vendor="Dell Technologies",
        form_factor="2U rack server",
        generation="16th generation PowerEdge",
        year=2023,
        width=WIDTH,
        height=HEIGHT,
        regions=[*_fixed(), *_cards(build), *_rear(build)],
        stats=[
            Stat(label="Processors", value="up to 2 x Intel Xeon Scalable, 4th or 5th gen, to 64 cores"),
            Stat(label="Memory", value="32 DDR5 RDIMM slots"),
            Stat(label="Accelerators", value="up to 4 double-width or 12 single-width"),
            Stat(label="Fans", value="6 standard, all required"),
            Stat(label="Power supplies", value="2 hot-swap: 3200, 2800 or 2400 W"),
            Stat(label="Card slots", value="not hot-swappable"),
        ],
        sources=SOURCES,
        overview=_OVERVIEW,
    )


ANATOMY = anatomy_for()
