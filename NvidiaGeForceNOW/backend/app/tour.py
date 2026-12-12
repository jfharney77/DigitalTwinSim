"""The narrated tour of an NVIDIA GeForce NOW stream — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats
that move a camera around the map of the device, the network and the rig,
pin the stream trace at the moments that carry the story, and narrate each
one. The frontend player owns the clock; nothing here knows about time, IO
or the web (AST-checked in ``tests/test_tour.py``, the same rule as
``engine.py``).

The signature beat is ``round-trip-is-the-budget``: the click's loop is
closed, every region on it is lit at once, and the seven stage times sum
exactly to the round trip. Every claim the scripts make is one the engine,
the anatomy or ``tests/test_engine.py`` already makes; each beat's
``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``StackAnatomy`` is unchanged:

    0  what the player can see or name: the display, the controls, the
       empty GPU space, the two directions of the network
    1  what the click passes through: the app, the data-center network,
       the game's processor, the GPU, the encoder
    2  what stands behind the rig: cloud storage, power and cooling
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourPhoto,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import StackAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "round-trip-is-the-budget"

#: Photographs of real parts the tour may show. Each is a local file under
#: ``frontend/public/photos``, fetched and locked by ``scripts/fetch_images.py``
#: (``images.json``, ``photos.lock.json``). ``url``, ``caption`` and ``credit``
#: are literals copied from the lock; ``twinkit/tests/test_images.py`` fails if
#: they drift.
PHOTOS = [
    TourPhoto(
        id="shield-tv-2017",
        url="/photos/shield-tv-2017-1600.webp",
        caption=(
            "An NVIDIA SHIELD TV (2017) and its remote: one of the devices the "
            "GeForce NOW app runs on. A box this size decodes video and sends "
            "input; the graphics card is in a data centre."
        ),
        credit="Premeditated · CC BY-SA 4.0 · Wikimedia Commons",
    ),
]

#: The regions each photograph illustrates. A step may show a photo only
#: while it lights at least one of them (``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, list[str]] = {
    "shield-tv-2017": ["app", "controls"],
}

_SURFACE = 0
_PATH = 1
_PLANT = 2

_LAYER_OF_KIND = {
    "display": _SURFACE, "input": _SURFACE, "ghost": _SURFACE,
    "uplink": _SURFACE, "downlink": _SURFACE,
    "decoder": _PATH, "edge": _PATH, "game": _PATH, "gpu": _PATH,
    "encoder": _PATH,
}

#: The click's path, in the order it is travelled.
LOOP = [
    "controls", "uplink", "dc-network", "game-cpu", "gpu", "encoder",
    "downlink", "app", "display",
]


def layer_map(anatomy: StackAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    return {r.id: _LAYER_OF_KIND.get(r.kind, _PLANT) for r in anatomy.regions}


def build_tour(anatomy: StackAnatomy) -> Tour:
    """The GeForce NOW tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="device-network-rig",
            title="A device, a network, and a rig somewhere else",
            script=L(
                novice=(
                    "This is a map of one game being played with GeForce "
                    "NOW, NVIDIA's cloud gaming service. On the left is "
                    "the player's device: a screen, the GeForce NOW app, "
                    "a mouse or gamepad, and a dashed outline where a "
                    "gaming graphics card would be. The device does not "
                    "have one. On the right is a rig, a powerful computer "
                    "in an NVIDIA data center, where the game will really "
                    "run. In the middle is the internet, drawn as two "
                    "bands: a thin one at the bottom for clicks going "
                    "out, and a thick one at the top for pictures coming "
                    "back. Watch the round trip counter through this "
                    "tour. It starts at zero."
                ),
                standard=(
                    "One cloud-gaming stream, drawn as a loop. Left is "
                    "the device: display, the GeForce NOW app, input "
                    "devices, and a dashed outline where a gaming GPU "
                    "would be. Right is a rig in an NVIDIA data center: "
                    "the encoder, the GPU, the game's processor, storage, "
                    "power and cooling. The network between them is drawn "
                    "twice, a thin uplink for input and a thick downlink "
                    "for video. The counters to watch are the round trip, "
                    "which the tour builds one stage at a time, and game "
                    "data on device, which never moves."
                ),
                expert=(
                    "Device left, rig right, uplink and downlink between. "
                    "Ledger empty; device counters 0."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_SURFACE,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="game-starts-in-the-cloud",
            title="The game starts, and nothing is downloaded",
            script=L(
                novice=(
                    "We look at the rig. The player has pressed play, "
                    "NVIDIA has picked a rig in a data center near them, "
                    "and the game is starting on it. The game's files, "
                    "about 148 gigabytes in this example, are read from "
                    "the data center's storage. None of them is sent to "
                    "the player's device, so there was no download to "
                    "wait for. The rig is drawing power now, and all of "
                    "it is counted here, on the right. The game is the "
                    "player's own copy from a store such as Steam. NVIDIA "
                    "is renting them the computer."
                ),
                standard=(
                    "The rig, in a nearby NVIDIA data center. This "
                    "session is on the Ultimate tier, whose rigs NVIDIA "
                    "describes as GeForce RTX 5080-class with AMD Zen 5 "
                    "processors. The game launches from cloud storage: a "
                    "148 GB install in this twin, illustrative, routed by "
                    "the data ledger to the cloud column. Game data on "
                    "device stays at zero. The rig's watts are placed by "
                    "where its parts are drawn on this map, and they are "
                    "all on this side of the network."
                ),
                expert=(
                    "Launch cloud-side: 148 GB install (illustr.), 0 GB "
                    "on device. Watts ledgered to the rig."
                ),
            ),
            camera=frame("dc-network", "encoder", "gpu", "facility", "game-cpu", "game-storage"),
            region_ids=["game-storage", "game-cpu", "gpu", "facility"],
            layer_reveal=_PLANT,
            trace_cursor=2,
            duration_ms=28_000,
        ),
        TourStep(
            id="the-click-leaves",
            title="A click leaves the device",
            script=L(
                novice=(
                    "Now we follow one click, starting at the bottom "
                    "left. The player presses the mouse button. The "
                    "device notices and the app sends the click off, "
                    "which takes about one thousandth of a second, a "
                    "millisecond. Then it crosses the thin band to the "
                    "data center, and that takes ten. The band is thin "
                    "because a click is a tiny message. But it has just "
                    "as far to travel as a picture does. The round trip "
                    "counter reads 11 milliseconds and the game does not "
                    "know about the click yet."
                ),
                standard=(
                    "One click, from the bottom left. Sampling and "
                    "sending it costs 1 ms in this twin; crossing the "
                    "uplink costs 10 ms, one direction of an assumed "
                    "20 ms of network latency. NVIDIA requires less than "
                    "80 ms to one of its data centers and says most "
                    "players see under 30 ms. The uplink is drawn thin "
                    "because input is about 40 kilobits per second, but "
                    "distance costs the same in both directions. The "
                    "ledger reads 11 ms."
                ),
                expert="Sample 1 ms, uplink 10 ms. Ledger 11 ms.",
            ),
            camera=frame("controls", "app", "uplink", "gpu-space"),
            region_ids=["controls", "app", "uplink"],
            layer_reveal=_PLANT,
            trace_cursor=3,
            duration_ms=26_000,
            photo_id="shield-tv-2017",
        ),
        TourStep(
            id="drawn-then-squeezed",
            title="Drawn, then squeezed 569 times smaller",
            script=L(
                novice=(
                    "Back at the rig. The game has worked out what the "
                    "click does and the graphics chip has drawn the next "
                    "picture, which took 7 milliseconds. The picture is "
                    "more than eight million coloured dots, about 199 "
                    "million bits. The rig makes 120 of them a second. "
                    "That is far too much to send to anyone's home. So "
                    "the encoder, at the top, squeezes each picture, "
                    "mostly by sending only what changed. Out comes about "
                    "350 thousand bits per picture. The encoder has "
                    "thrown away all but one part in 569, and it took 3 "
                    "milliseconds. The counter reads 21."
                ),
                standard=(
                    "The rig's two stages. Simulating and rendering the "
                    "frame costs 7 ms, a little under one frame interval "
                    "at 120 frames per second. Capturing and encoding it "
                    "costs 3 ms. The bit ledger is here: 3840 x 2160 "
                    "pixels x 120 frames x 24 bits is 23,888 megabits per "
                    "second raw, and the stream is 42, so the encoder "
                    "removes all but one part in 569. NVIDIA asks for a "
                    "45 megabit connection for this mode; the 42 is "
                    "illustrative. The ledger reads 21 ms, and a local "
                    "gaming PC would have spent only 8 of them."
                ),
                expert=(
                    "Render 7 ms, encode 3 ms. 23,888 to 42 Mbit/s, "
                    "~569:1. Ledger 21 ms."
                ),
            ),
            camera=frame("encoder", "gpu", "facility", "game-cpu", "dc-network"),
            region_ids=["gpu", "encoder", "facility"],
            layer_reveal=_PLANT,
            trace_cursor=5,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-crossing-back",
            title="The crossing back is the largest entry",
            script=L(
                novice=(
                    "The squeezed picture now crosses the thick band at "
                    "the top, back toward the player. This is the slowest "
                    "single step in the loop: 13 and a half milliseconds. "
                    "Ten are distance. The rest is the time it takes to "
                    "push the picture's bits through the connection. Add "
                    "the trip out, and the internet has used 23 and a "
                    "half milliseconds, more than the rig spent on "
                    "everything it did. NVIDIA can buy faster chips. It "
                    "cannot move the player's house closer. This band is "
                    "the biggest thing on the map for that reason."
                ),
                standard=(
                    "The downlink: 13.5 ms. Ten are one-way delay and "
                    "3.5 are the time to serialize one 350,000-bit frame "
                    "through a 100 megabit per second path. The ledger "
                    "reads 34.5 ms, and the network's two entries total "
                    "23.5, more than render and encode together. It is "
                    "the largest entry and the only one set by where the "
                    "player is, which is why the downlink is the largest "
                    "region drawn and holds the trace's longest dwell. "
                    "NVIDIA recommends wired Ethernet or 5 GHz Wi-Fi."
                ),
                expert="Downlink 13.5 ms (10 + 3.5). Network 23.5 of 34.5 so far.",
            ),
            camera=frame("encoder", "dc-network", "downlink", "app", "display"),
            region_ids=["encoder", "dc-network", "downlink"],
            layer_reveal=_PLANT,
            trace_cursor=6,
            duration_ms=30_000,
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The running total stands at 34.5 thousandths of a "
                        "second, and 23.5 of that was spent crossing the "
                        "network, once on the way out and once on the way "
                        "back. Two stages are still to come on the device: "
                        "unpacking the picture, which takes 3, and showing it "
                        "on the screen, which takes 5. When the journey is "
                        "complete, how much of the whole time between click "
                        "and picture will the network turn out to have used?"
                    ),
                    standard=(
                        "The ledger reads 34.5 ms, of which the network's two "
                        "crossings are 23.5. Decode at 3 ms and display at 5 "
                        "ms remain. When the loop closes, what share of the "
                        "click-to-photon budget is the network?"
                    ),
                    expert=(
                        "Ledger 34.5 ms, network 23.5; decode 3 and display 5 "
                        "remain. Network share of the closed loop?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "About a quarter. Drawing the picture, compressing "
                            "it, unpacking it and showing it must add up to "
                            "most of the time."
                        ),
                        standard=(
                            "About a quarter: rendering, encoding, decoding "
                            "and display together dominate."
                        ),
                        expert=(
                            "About 25 percent."
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "A little more than half. The two crossings come "
                            "to 55 percent of the budget, more than everything "
                            "the device and the data centre do put together."
                        ),
                        standard=(
                            "More than half: 55 percent of the budget."
                        ),
                        expert=(
                            "55 percent."
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "Nearly all of it, around nine tenths. Computers "
                            "work in millionths of a second, so the distance "
                            "must be almost the entire delay."
                        ),
                        standard=(
                            "Nearly all, about 90 percent: everything except "
                            "distance is negligible."
                        ),
                        expert=(
                            "About 90 percent."
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "Unpacking the picture costs 3 and showing it costs 5, "
                        "so the seven stages add up to exactly 42.5 ms from "
                        "click to light leaving the screen. The network's two "
                        "crossings are 23.5 ms of that, which is 55 percent of "
                        "the budget and more than any other stage. A gaming PC "
                        "with the same graphics processor inside it has no "
                        "network to cross and nothing to compress or unpack, "
                        "and takes 13 ms. How the time is divided between "
                        "stages is illustrative. The sum is exact."
                    ),
                    standard=(
                        "Decode costs 3 ms and display 5, and the ledger sums "
                        "with no tolerance to 42.5 ms. The network's two "
                        "crossings are 23.5 ms, 55 percent of the budget and "
                        "more than any other stage. A local gaming PC, with no "
                        "uplink, encode, downlink or decode, takes 13 ms. The "
                        "stage split is illustrative; the sum is exact."
                    ),
                    expert=(
                        "1 + 10 + 7 + 3 + 13.5 + 3 + 5 = 42.5 ms; network 23.5 "
                        "ms, 55 percent. Local: 13 ms. Split illustrative, sum "
                        "exact."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The round trip is the budget",
            script=L(
                novice=(
                    "The device unpacks the picture, the screen shows "
                    "it, and the player sees what their click did. The "
                    "whole loop is lit: out along the bottom, up the "
                    "right side, back along the top. Add up the seven "
                    "steps. One for the click, 10 out, 7 to draw, 3 to "
                    "squeeze, 13 and a half back, 3 to unpack, 5 to show. "
                    "That is 42 and a half milliseconds, about a "
                    "twenty-fifth of a second, and the counter says "
                    "exactly that. The two internet crossings are more "
                    "than half of it. With the graphics card in the "
                    "player's own computer, only three of the steps would "
                    "exist and the total would be 13. The other 29 and a "
                    "half are what it costs to rent the card instead. "
                    "The dashed box on the left never lit up."
                ),
                standard=(
                    "The loop closes. Decode costs 3 ms and display 5, "
                    "and the ledger sums with no tolerance: 1 + 10 + 7 + "
                    "3 + 13.5 + 3 + 5 = 42.5 ms from click to photon. "
                    "The network's two crossings are 23.5 ms, 55 percent "
                    "of the budget. The same function gives the "
                    "counterfactuals: a local gaming PC, with no uplink, "
                    "encode, downlink or decode, takes 13 ms; at NVIDIA's "
                    "limit of 80 ms of network latency the total is "
                    "102.5. The stage split is illustrative, since NVIDIA "
                    "publishes its requirement and its claims but no "
                    "breakdown. The sum is exact. The dashed GPU outline "
                    "on the device is not lit, and the 29.5 ms is what "
                    "its absence costs."
                ),
                expert=(
                    "Loop closed: 42.5 ms exact, 23.5 network. Local 13; "
                    "at the 80 ms limit 102.5. Split illustr."
                ),
            ),
            camera=frame(*LOOP, "gpu-space", pad=1.5),
            region_ids=list(LOOP),
            layer_reveal=_PLANT,
            trace_cursor=8,
            duration_ms=40_000,
        ),
        TourStep(
            id="ping-is-the-mean",
            title="Ping is the mean, the buffer pays for the tail",
            script=L(
                novice=(
                    "For a whole second every picture arrives in time. "
                    "That is partly because this stream's connection "
                    "delivers every picture after exactly the same "
                    "delay. Real connections wobble: some pictures arrive "
                    "a little late. The device keeps a small waiting "
                    "room, about two pictures long, so a late picture "
                    "can still be shown in its turn. A speed test shows "
                    "the average delay, but the waiting room has to "
                    "cover the slow ones. On a clean cable connection "
                    "two pictures of waiting room is enough. On a busy "
                    "Wi-Fi network it has to be five pictures long, and "
                    "every click then takes about 26 milliseconds longer "
                    "to reach the screen, 68 in all. A faster screen "
                    "does not shrink it. The wobble figures are "
                    "estimates; NVIDIA publishes none. Pick a path in "
                    "the playback panel to see the whole trace with it."
                ),
                standard=(
                    "A second of steady stream, no frame late, because "
                    "the trace's arrivals have no jitter. The receiver "
                    "holds 16 ms of slack, about two frames at 120 fps. "
                    "Sized for one late frame in a thousand, the slack "
                    "is the mean jitter times ln 1000, rounded up to "
                    "whole frames: two frames for a clean wired path at "
                    "about 2 ms of jitter, five for busy Wi-Fi at about "
                    "6 ms, which closes the round trip at 68.2 ms "
                    "instead of 42.5. Ping reports the mean; the buffer "
                    "pays for the tail. At 360 fps the same jitter needs "
                    "about three times the frames and nearly the same "
                    "milliseconds. The jitter figures are estimates and "
                    "NVIDIA publishes no buffer size; the path selector "
                    "replays the trace with either path."
                ),
                expert=(
                    "Slack = m_J ln 1000, ceil to frames: wired 2 ms → 2, "
                    "busy Wi-Fi 6 ms → 5, 68.2 ms round trip. Estimates."
                ),
            ),
            camera=frame("downlink", "app", "display"),
            region_ids=["downlink", "app", "display"],
            layer_reveal=_PLANT,
            trace_cursor=9,
            duration_ms=30_000,
        ),
        TourStep(
            id="the-path-narrows",
            title="The path narrows and frames arrive late",
            script=L(
                novice=(
                    "Now the connection gets worse. It could carry 100 "
                    "million bits a second and now carries 24. The stream "
                    "is still sending 42. More is going in than can come "
                    "out, so pictures queue up in the thick band. The "
                    "stream takes about a tenth of a second to notice. "
                    "In that time 9 of 12 pictures arrive too late for "
                    "their turn on the screen, and a click made at the "
                    "worst moment takes 128 milliseconds to show, three "
                    "times as long as before. The rig did nothing wrong. "
                    "All of the delay is in the band."
                ),
                standard=(
                    "The path's capacity falls from 100 to 24 megabits "
                    "per second and the encoder is still producing 42. A "
                    "queue forms at the bottleneck and grows by 150,000 "
                    "bits every frame. In the 12 frames the sender needs "
                    "to react (illustrative), 9 wait longer than the "
                    "16 ms of slack and miss their deadline. The backlog "
                    "reaches 75 ms and the round trip 128.6 ms. Every "
                    "cloud-side entry of the ledger is unchanged; the "
                    "whole increase is in the downlink."
                ),
                expert=(
                    "24 Mbit/s path, 42 Mbit/s stream: 9 of 12 late, "
                    "75 ms queue, 128.6 ms round trip."
                ),
            ),
            camera=frame("encoder", "dc-network", "downlink", "app", "display"),
            region_ids=["encoder", "downlink", "app", "display"],
            layer_reveal=_PLANT,
            trace_cursor=10,
            duration_ms=30_000,
        ),
        TourStep(
            id="smaller-picture-on-time",
            title="A smaller picture, on time",
            script=L(
                novice=(
                    "The stream cannot fix the connection, so it changes "
                    "what it sends. It switches to a smaller picture, a "
                    "quarter as many dots, which needs 18 million bits a "
                    "second instead of 42. That fits. The queue drains, "
                    "29 more pictures are late while it does, and then "
                    "none are. The picture is softer and the game "
                    "responds as quickly as before. If the stream had "
                    "kept sending the sharp picture, the queue would "
                    "never have emptied: almost every picture late, and "
                    "the game three quarters of a second behind after "
                    "one second. A softer picture is the better way to "
                    "fail."
                ),
                standard=(
                    "The encoder steps down to 1920 x 1080 at 18 "
                    "megabits per second, under the path's 24, and keeps "
                    "120 frames per second. The backlog now shrinks by "
                    "50,000 bits a frame and is gone in 36 frames; 29 "
                    "more frames are late on the way, for 38 in all, and "
                    "then none. The round trip returns to 43.25 ms. The "
                    "same queue without the step down gives 117 of 120 "
                    "frames late and 750 ms of backlog, still growing. "
                    "The stream gives up resolution to keep its "
                    "deadline. NVIDIA does not publish its adaptation "
                    "rules, so the timing is this twin's reading."
                ),
                expert=(
                    "Step to 1080p/18 Mbit/s: 38 late total, queue empty, "
                    "43.25 ms. Unadapted: 117 of 120 late."
                ),
            ),
            camera=frame("gpu", "encoder", "dc-network", "downlink", "app", "display"),
            region_ids=["gpu", "encoder", "downlink", "app", "display"],
            layer_reveal=_PLANT,
            trace_cursor=11,
            duration_ms=30_000,
        ),
        TourStep(
            id="nothing-on-the-device",
            title="Nothing stays on the device",
            script=L(
                novice=(
                    "The player quits and the rig goes back to NVIDIA "
                    "for someone else. Look at the whole map once more. "
                    "The device has no game on it and never did. It "
                    "spent no electricity drawing the game. The dashed "
                    "box where a graphics card would be was never used. "
                    "In exchange, every click paid for two trips across "
                    "the internet, and when the internet got worse the "
                    "picture got softer. That is the trade GeForce NOW "
                    "offers. Other twins in this collection show the "
                    "opposite choice, with the graphics card in the room."
                ),
                standard=(
                    "The session ends and the rig is released. Game data "
                    "on device and render watts at device read zero on "
                    "every step, and the ghost region was never lit. The "
                    "cloud column holds the install and the save. Frames "
                    "past deadline stands at 38 of 241, all from the "
                    "capacity drop. The cost was itemised: 29.5 ms more "
                    "than a local PC on every round trip, about 19 GB an "
                    "hour of bandwidth, and resolution when the path "
                    "narrowed. See DellProPrecision7R1 and DellThinClient "
                    "for the same bargain with a looser deadline, and "
                    "NvidiaGeForceRTX5090 for the GPU kept in the room."
                ),
                expert=(
                    "End. Device 0 GB, 0 W throughout. 38 of 241 late, "
                    "all network. Cost: +29.5 ms per round trip."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["display", "app"],
            layer_reveal=_SURFACE,
            trace_cursor=12,
            duration_ms=26_000,
        ),
    ]

    return Tour(
        id="geforce-now-tour",
        title="One click around a cloud-gaming stream",
        intro=L(
            novice=(
                "A guided walk through one click in a game that is "
                "running in a data center, narrated beat by beat. Sit "
                "back and watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through one input-to-photon round trip "
                "of a GeForce NOW stream. Watch it play, or pause and "
                "explore; Resume tour brings the camera back."
            ),
            expert="Narrated round-trip ledger. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=PHOTOS,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: StackAnatomy) -> TourResponse:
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
