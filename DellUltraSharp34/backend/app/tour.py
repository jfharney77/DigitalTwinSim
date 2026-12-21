"""The narrated tour: one cable, then a second monitor on it. Pure data
(``twinkit.tour``); the frontend player owns the clock.

The signature beat, ``one-cable-forty-gigabits``, is pinned to the trace step
where both pictures hold their share of the cable and the hub's USB copy
gives way.

Layers: 0 the laptop, the cables and what is on the desk, 1 the monitors'
ports, hub and power, 2 the picture path.
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import LinkAnatomy

SIGNATURE_STEP_ID = "one-cable-forty-gigabits"


def layer_map(anatomy: LinkAnatomy) -> dict[str, int]:
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.zone in {"desk", "cable"}:
            layers[region.id] = 0
        elif region.kind in {"scaler", "panel"}:
            layers[region.id] = 2
        else:
            layers[region.id] = 1
    return layers


def build_tour(anatomy: LinkAnatomy) -> Tour:
    def frame(*ids: str, pad: float = 3.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    def beat(sid: str, title: str, ids: list[str], layer: int, cursor: int, camera: CameraTarget,
             standard: str, novice: str, expert: str, question: TourQuestion | None = None,
             ms: int = 24_000) -> TourStep:
        return TourStep(
            id=sid, title=title, script=L(standard=standard, novice=novice, expert=expert),
            camera=camera, region_ids=ids, layer_reveal=layer, trace_cursor=cursor,
            duration_ms=ms, question=question,
        )

    question = TourQuestion(
        prompt=L(
            standard="Both pictures are on the cable and the USB drive starts copying again. What gives way?",
            novice="Both screens are running and the USB drive starts copying files again. There is not room on the cable for everything. What do you think slows down?",
            expert="34.56 Gb/s reserved, hub asks 12.5. What yields?",
        ),
        choices=[
            TourChoice(text=L(
                standard="The USB copy slows; both pictures stay at 120 Hz",
                novice="The file copy gets slower, and both screens carry on as before",
                expert="USB bulk",
            ), correct=True),
            TourChoice(text=L(
                standard="The second monitor drops to 60 Hz",
                novice="The second screen drops to half speed",
                expert="Secondary to 60 Hz",
            ), correct=False),
            TourChoice(text=L(
                standard="Nothing: 40 Gb/s is enough for all of it",
                novice="Nothing. The cable has room for all of it",
                expert="Nothing",
            ), correct=False),
        ],
        explanation=L(
            standard="Each picture's connection is reserved. The hub gets what is left, 5.44 Gb/s at most, so the copy slows to 2.94 Gb/s on the twin's sharing rule.",
            novice="Each picture has a lane set aside that nothing else can use. The USB sockets and the network share whatever is left, which is 5.44. So the copy slows down, to 2.94 by this page's rule.",
            expert="Tunnels are reserved; USB gets 2.94 of 5.44 Gb/s unreserved.",
        ),
    )

    steps = [
        beat("one-cable", "One cable on the laptop", [], 0, 0, whole_map(anatomy),
             "A laptop, one Thunderbolt 4 cable, and two UltraSharp 34 monitors, the second plugged into the first. Count the cables on the laptop as this goes: there is one, and it stays one. What changes is how its 40 Gb/s is shared.",
             "Here is a laptop with one cable, and two wide screens. The second screen plugs into the first, not into the laptop. Keep an eye on the laptop: it has one cable now and will still have one at the end. What changes is how much of that cable each thing uses.",
             "TB4 host, two U3425WE in a chain. 40 Gb/s."),
        beat("one-picture", "What one picture takes", ["cable-1", "tb-in-a", "scaler-a", "panel-a"], 2, 1,
             frame("laptop", "cable-1", "tb-in-a", "panel-a"),
             "One monitor at 3440 x 1440 and 120 Hz is a 15.99 Gb/s picture. Inside the cable it has its own DisplayPort connection, and the narrowest that fits reserves 17.28 Gb/s. That leaves 22.72 of the 40.",
             "One screen, redrawn 120 times a second, needs 15.99 gigabits every second. The picture gets its own lane inside the cable. Lanes come in fixed sizes and the smallest that fits is 17.28. That leaves 22.72 of the cable's 40.",
             "15.99 Gb/s on HBR2 x4: 17.28 reserved."),
        beat("the-hub-shares", "The hub rides the same cable", ["hub-a", "usb-drive", "rj45", "lan"], 2, 2,
             frame("usb-drive", "lan", "hub-a", "tb-in-a"),
             "A USB drive copying at 10 Gb/s and a busy 2.5GbE port ask for 12.5 Gb/s between them. There are 22.72 to spare, so both run at full speed.",
             "The screen has USB sockets and a network socket. A drive copying files and a busy network together want 12.5 gigabits a second. There are 22.72 spare, so both get all they want.",
             "USB 10 + 2.5GbE = 12.5 of 22.72 Gb/s."),
        beat("the-second-monitor", "The second monitor arrives", ["tb-out-a", "cable-2", "tb-in-b", "panel-b"], 2, 3,
             frame("tb-out-a", "cable-2", "tb-in-b", "panel-b"),
             "The second monitor plugs into the first with a Thunderbolt 4 cable. Dell's guide lists both at 120 Hz when the Thunderbolt Daisy Chain setting is on Optimized. Two connections of 17.28 reserve 34.56 Gb/s.",
             "The second screen plugs into the back of the first with a Thunderbolt cable. Dell's guide says both then run 120 times a second, once a menu setting is switched to Optimized. Two lanes of 17.28 set aside 34.56 of the cable.",
             "Two HBR2 x4 tunnels: 34.56 Gb/s. Guide: 120/120, Optimized.",
             question=question),
        beat(SIGNATURE_STEP_ID, "One cable, 40 Gb/s", ["cable-1", "panel-a", "panel-b", "hub-a", "usb-drive"], 2, 4,
             whole_map(anatomy),
             "This is the cost of one cable. The two pictures hold 34.56 Gb/s of the 40, so the hub has 5.44 at most. The network keeps its 2.5 and the USB copy gets 2.94 of the 10 it asks for. Both panels stay at 120 Hz. The share-out between network and USB is the twin's rule, not Dell's.",
             "This is what one cable costs. The two pictures hold 34.56 of the cable's 40, which leaves 5.44 for the sockets on the screen. The network keeps its 2.5, and the file copy gets 2.94 when it wanted 10. Both screens look exactly the same. The copy just takes longer. How the leftover is split between network and USB is this page's own rule, not Dell's.",
             "34.56 of 40 Gb/s reserved; USB 2.94 of 10. Panels unaffected.",
             ms=30_000),
        beat("three-displays-ninety-watts", "Three displays, 90 W back", ["panel-a", "scaler-a", "psu-a", "laptop"], 2, 6,
             frame("laptop", "cable-1", "panel-a", "psu-a"),
             "Two more things ride the cable. Split in two, the first panel makes three displays for the laptop. And the monitor sends the laptop up to 90 W. With its own 31.5 W that is at least 121.5 W from the wall, against a 250 W maximum.",
             "Two more things use the same cable. The first screen can act as two, so the laptop sees three screens. And the screen charges the laptop with up to 90 watts. Add the 31.5 the screen uses itself and it draws at least 121.5 from the wall. Dell's limit is 250.",
             "iMST: three sinks. PD 90 W + 31.5 W of 250 W."),
        beat("not-from-usb-c", "Not from every USB-C port", ["laptop", "cable-1", "tb-in-a", "tb-out-a", "cable-2"], 1, 7,
             whole_map(anatomy),
             "The plug is the same shape on a laptop without Thunderbolt, and Dell's guide lists the second monitor as not supported there. One DisplayPort link ends at the first monitor. That row of the guide is why this twin draws two connections inside the cable and not one link split in two. Before buying a second monitor, check the laptop's port.",
             "Some laptops have a USB-C socket that looks the same and is not Thunderbolt. Dell's guide says the second screen is not supported from one of those. The single picture lane stops at the first screen. So before buying a second screen, check that the laptop's socket has the Thunderbolt lightning mark.",
             "DP alt mode host: secondary not supported (guide). Hence tunnels, not MST."),
    ]

    return Tour(
        id="u3425we-tour",
        title="The daisy-chain budget",
        intro=L(
            standard="A narrated walk through one cable taking on two monitors and a hub. Pause to explore; Resume tour brings the camera back.",
            novice="A guided walk through what one cable has to carry when two screens and their sockets all hang off it. Watch it play, or pause and click anything to look closer.",
            expert="Narrated Thunderbolt link budget for a two-monitor chain.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: LinkAnatomy) -> TourResponse:
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
