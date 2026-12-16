"""The narrated tour of two PowerSwitch S5212F-ON switches in a tandem tray — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats from
two dark half-width switches, through the 1:1 sum on one faceplate (the
signature beat), the uplink the pair link spends, a burst the buffer takes,
a fan fault that replaces a whole switch, and back to the whole room. The
frontend player owns the clock; nothing here knows about time, IO or the
web (AST-checked in ``tests/test_tour.py``).

Every claim the scripts make is one the engine or the anatomy already
makes; the trace index named in each beat is the step whose description
says the same thing.

Layers (region id -> layer):

    0  the boxes: upstream, uplinks, switches, their power, tray, servers
    1  what joins the pair: the pair link and the heartbeat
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
from .models import FabricAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "non-blocking-on-the-faceplate"

_BOXES = 0
_PAIRING = 1

_PAIRING_KINDS = {"interconnect", "backup"}
_SWITCHES = ["switch-a", "switch-b"]
_SERVERS = [f"server-{i:02d}" for i in range(1, 13)]


def layer_map(anatomy: FabricAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind."""
    return {
        r.id: (_PAIRING if r.kind in _PAIRING_KINDS else _BOXES)
        for r in anatomy.regions
    }


def build_tour(anatomy: FabricAnatomy) -> Tour:
    """The S5212F-ON tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    tray_frame = frame("power-a", *_SWITCHES, "power-b", "tray")
    room_frame = frame("uplinks", *_SWITCHES, *_SERVERS)

    steps = [
        TourStep(
            id="two-in-one-tray",
            title="Two half-width switches in one rack unit",
            script=L(
                novice=(
                    "This is a small server room. At the top are two "
                    "bigger switches that lead to the rest of the network. "
                    "In the middle, on one shelf, are two small Dell "
                    "PowerSwitch S5212F-ON switches. Each is half the "
                    "width of the rack, so the two together take a single "
                    "slot. At the bottom are twelve servers, and each has "
                    "two cables: one to each small switch. Everything is "
                    "switched off. The tour is about two sums you can do "
                    "from the front of the switch."
                ),
                standard=(
                    "A small room, top to bottom: two upstream switches, "
                    "the routed 100 GbE uplinks, two half-width "
                    "PowerSwitch S5212F-ON in one tandem tray, and twelve "
                    "servers with one 25 GbE cable to each switch. Dark. "
                    "The tour does the faceplate arithmetic, then shows "
                    "what a pair spends and what it buys."
                ),
                expert="2 x S5212F-ON in a tandem tray, 12 dual-homed hosts. Dark.",
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_BOXES,
            trace_cursor=0,
            duration_ms=22_000,
        ),
        TourStep(
            id="fixed-supplies-and-fans",
            title="Supplies and fans that do not come out",
            script=L(
                novice=(
                    "These end blocks are each switch's power supplies and "
                    "fans. On large switches you can slide out a broken fan "
                    "and slide in a new one while everything runs. Here "
                    "they are built in. If one breaks, the whole switch is "
                    "the spare part. Keep that in mind: it is the reason "
                    "people buy two."
                ),
                standard=(
                    "Each switch's two supplies (AC or DC) and its fans "
                    "are fixed, per Dell's S5200-ON sheet (as quoted in the "
                    "spec; the sheet refused this project, so unverified). "
                    "A fixed part has no field swap: the replaceable unit "
                    "is the switch."
                ),
                expert="Fixed PSUs/fans (unverified): FRU = switch.",
            ),
            camera=tray_frame,
            region_ids=["power-a", "power-b"],
            layer_reveal=_BOXES,
            trace_cursor=1,
            duration_ms=22_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "Next the ports come up. Each switch has twelve "
                        "server ports at 25 gigabits per second and three "
                        "upward ports at 100. If all twelve servers sent out "
                        "of the room at full speed at the same moment, how "
                        "much of that traffic would have to wait at the "
                        "switch?"
                    ),
                    standard=(
                        "12 x 25 GbE down, 3 x 100 GbE up, one switch on its "
                        "own. With every server sending north at full rate, "
                        "how much has to wait?"
                    ),
                    expert="Standalone, all hosts at line rate north: excess?",
                ),
                choices=[
                    TourChoice(correct=True, text=L(
                        novice=(
                            "None of it. Both sides add up to 300 gigabits, "
                            "so the uplinks are not the bottleneck"
                        ),
                        standard="None: 300 down, 300 up, 1:1",
                        expert="None, 1.0",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "About a third, because twelve ports are more "
                            "than three ports"
                        ),
                        standard="A third: twelve ports into three",
                        expert="1/3, 12 into 3",
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Half, because small switches are always built "
                            "with less capacity going up than coming in"
                        ),
                        standard="Half: small switches are built 2:1",
                        expert="1/2, 2.0",
                    )),
                ],
                explanation=L(
                    novice=(
                        "Count speed, not ports. Twelve times 25 is 300, and "
                        "three times 100 is 300. Everything the servers can "
                        "send can leave, so nothing waits because of the "
                        "uplinks. Engineers call that 1:1, non-blocking, and "
                        "the twin computes it from the port counts."
                    ),
                    standard=(
                        "Count Gb/s, not ports: 12 x 25 = 300 and 3 x 100 = "
                        "300, so oversubscription is 1:1 and nothing waits on "
                        "the uplinks. The trace computes it from the port "
                        "counts."
                    ),
                    expert="300/300 = 1.0, computed from port counts.",
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="300 down, 300 up: one switch is non-blocking",
            script=L(
                novice=(
                    "Every port is up. Do the sum on one switch. Twelve "
                    "server ports at 25 gigabits per second is 300. Three "
                    "upward ports at 100 is 300. So everything the twelve "
                    "servers can send at once can leave the room, and the "
                    "uplinks are never the bottleneck, as long as the "
                    "traffic spreads across all three. That is what 1:1 "
                    "means, and the twin works it out from the port counts "
                    "rather than taking it on trust. It is a sum about "
                    "totals: a single port can still be flooded and lose "
                    "data. One catch: the two "
                    "switches are not a pair yet, so each server can only "
                    "use one of its two cables."
                ),
                standard=(
                    "All ports up, each switch standalone. Per switch: 12 x "
                    "25 = 300 Gb/s down, 3 x 100 = 300 Gb/s up, "
                    "oversubscription 300 / 300 = 1:1, computed from the "
                    "port counts, never typed. A small switch can be "
                    "non-blocking: with traffic spread across them, the "
                    "uplinks are never the bottleneck. One port can still "
                    "fill and drop. Without a pair each server's bond "
                    "aggregates to one partner, so it runs on one 25 GbE "
                    "link."
                ),
                expert="300G / 300G = 1.0 per switch. No VLT: 1 x 25G live per host.",
            ),
            camera=room_frame,
            region_ids=["uplinks", *_SWITCHES, *_SERVERS],
            layer_reveal=_BOXES,
            trace_cursor=3,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-pair-link-spends-uplink",
            title="The pair link comes out of the uplinks",
            script=L(
                novice=(
                    "Now the two switches join into a pair, so each server "
                    "can use both cables as one. They need a fast cable "
                    "between them, and the only fast ports are the three "
                    "upward ones. One on each switch becomes the pair link. "
                    "That leaves 200 going up against 300 coming in: 1.5 "
                    "to 1. Having two switches cost a third of the way out "
                    "of the room."
                ),
                standard=(
                    "VLT forms: one QSFP28 per switch becomes the pair "
                    "link, a heartbeat runs over management. "
                    "uplink_after_vlt(1) = 200 Gb/s up against 300 down, "
                    "1.5:1. Every server's bond is now 2 x 25 GbE. "
                    "Redundancy spent a third of the uplink; a two-port "
                    "pair link would spend two thirds, 3:1."
                ),
                expert="VLTi 1 x 100G: 200G up, 1.5. 2 x 100G: 3.0.",
            ),
            camera=frame("uplinks", *_SWITCHES, "vlt-link", "heartbeat"),
            region_ids=["uplinks", *_SWITCHES, "vlt-link", "heartbeat"],
            layer_reveal=_PAIRING,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id="a-burst-into-one-port",
            title="A burst the buffer takes",
            script=L(
                novice=(
                    "Eleven servers send to the twelfth at once. Its cable "
                    "takes a twelfth of what arrives, so the switch parks "
                    "the rest in a 32-megabyte memory. It could hold a "
                    "jam like this for about one thousandth of a second "
                    "before it overflowed. The 1:1 sum does not help here: "
                    "this jam is about one port, not the way out."
                ),
                standard=(
                    "Incast, 11 into 1 at 25 GbE: the buffer fills at 250 "
                    "Gb/s, so Dell's 32 MB lasts at most 32 x 8 / 250 = "
                    "1.024 ms, an upper bound that assumes the whole shared "
                    "buffer serves one port. This burst parks 18.75 MB and "
                    "drops nothing. Oversubscription is about uplinks; "
                    "incast is about one port."
                ),
                expert="Incast 11:1, 250 Gb/s fill, ≤1.024 ms on 32 MB (upper bound).",
            ),
            camera=room_frame,
            region_ids=[*_SWITCHES, *_SERVERS],
            layer_reveal=_PAIRING,
            trace_cursor=6,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-whole-switch-is-the-part",
            title="A fan fails, and the whole switch has to go",
            script=L(
                novice=(
                    "A day later one of switch B's fans stops. Its fans are "
                    "built in, so the fix is a whole new switch, and switch "
                    "B is shut down. Every server loses one of its two "
                    "cables and carries on through switch A, at half its "
                    "usual speed. Servers with no connection: zero. In a "
                    "room with only this one switch, all twelve would be "
                    "offline."
                ),
                standard=(
                    "A fan fails on switch B; the fans are fixed, so the "
                    "remedy is a whole-switch swap and B is shut down. "
                    "Every bond drops to its member on switch A: servers "
                    "down 0, at 25 Gb/s each, half their bandwidth. A room "
                    "on one S5212F-ON would have all twelve servers down."
                ),
                expert="B fan fault -> B out. LAGs to 1 member, half BW; 0 down vs 12.",
            ),
            camera=frame("power-a", *_SWITCHES, "power-b", *_SERVERS),
            region_ids=["switch-a", "power-b", *_SERVERS],
            layer_reveal=_PAIRING,
            trace_cursor=7,
            duration_ms=30_000,
        ),
        TourStep(
            id="half-speed-no-spare",
            title="Hours on one switch",
            script=L(
                novice=(
                    "Until the replacement arrives, switch A does all the "
                    "work. Every server is still connected, at half speed, "
                    "and there is no spare: if switch A broke now, the "
                    "room would stop. This wait is the longest part of the "
                    "story."
                ),
                standard=(
                    "Switch A carries the room: 300 Gb/s down against 200 "
                    "up, still 1.5:1 because its pair-link port waits for a "
                    "peer. Servers down 0, every server at 25 Gb/s, and no "
                    "redundancy left until the swap. The longest stage."
                ),
                expert="N+0 on A until the swap; longest stage.",
            ),
            camera=room_frame,
            region_ids=["uplinks", "switch-a", *_SERVERS],
            layer_reveal=_PAIRING,
            trace_cursor=8,
            duration_ms=24_000,
        ),
        TourStep(
            id="into-the-tray",
            title="A new switch B slides into the tray",
            script=L(
                novice=(
                    "The new switch slides into switch B's half of the "
                    "shelf, takes the same cables and the saved settings, "
                    "starts, and joins the pair again. Every server gets "
                    "its second cable back. Switch A never stopped."
                ),
                standard=(
                    "The replacement goes into B's half of the tandem tray, "
                    "takes the cables and saved configuration, and rejoins "
                    "the VLT domain. Bonds regain their second member; "
                    "switch A forwarded throughout."
                ),
                expert="Swap in tray, restore, VLT rejoin; A never stopped.",
            ),
            camera=tray_frame,
            region_ids=["switch-b", "power-b", "vlt-link", "tray"],
            layer_reveal=_PAIRING,
            trace_cursor=9,
            duration_ms=22_000,
        ),
        TourStep(
            id="whole-again",
            title="Whole again, and nobody went down",
            script=L(
                novice=(
                    "Back to normal. Servers with no connection never rose "
                    "above zero. The pair cost a third of each switch's way "
                    "out, all the time, and half of every server's speed "
                    "for the hours switch B was gone. One switch would "
                    "have been cheaper and 1:1, and it would have taken "
                    "the room down."
                ),
                standard=(
                    "Whole again. Servers down 0 on every step. The ledger: "
                    "a third of each switch's uplink, always, for the pair "
                    "link; half of every server's bandwidth during the "
                    "swap. One switch would have been 1:1 and taken all "
                    "twelve servers down."
                ),
                expert="0 down throughout; cost 1/3 uplink + 50% BW during swap.",
            ),
            camera=whole_map(anatomy),
            region_ids=["upstream-1", "upstream-2", "uplinks", *_SWITCHES,
                        "vlt-link", "heartbeat", *_SERVERS],
            layer_reveal=_BOXES,
            trace_cursor=10,
            duration_ms=22_000,
        ),
    ]

    return Tour(
        id="s5212f-tour",
        title="One tray, two switches, and the arithmetic on the front",
        intro=L(
            novice=(
                "A guided walk through a small server room: a sum on the "
                "front of a switch, what having two of them costs, and what "
                "it buys when a fan breaks. Watch, or pause and click "
                "anything; the tour waits for you."
            ),
            standard=(
                "A narrated walk from two dark S5212F-ON switches to a VLT "
                "pair, a burst, a fan fault and a whole-switch swap. Watch "
                "it play, or pause and explore; Resume tour brings the "
                "camera back."
            ),
            expert="Narrated S5212F-ON pair walk-through. Pause to explore.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: FabricAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
