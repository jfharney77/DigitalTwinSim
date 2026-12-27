"""Failure scenarios for the GeForce NOW twin: pure traces beside the happy path.

``engine.simulate()`` is a stream that meets a narrower path and adapts to
it: it gives up resolution, the queue drains, and frames are on time again.
This module holds what happens when there is nothing left to give up, under
the same rules as the engine: no FastAPI, no IO, no timers, no randomness,
and the same ``StreamState`` model (extended only by ``frames_dropped``,
which is zero on every step of the happy path).

The one scenario is **path-collapses**. The path's capacity falls from 100
to 8 megabits per second, under the stream's lowest rung. The stream steps
all the way down to 1280 x 720 at 60 frames per second, the lowest mode
NVIDIA lists a connection speed for, and its 12 megabits per second still do
not fit. Adaptation has no further move. The sender then drops every frame
that would arrive late, so the frames it does send are on time, and the
count of dropped frames is the price.

What must still hold, and the tests hold it:

* the seven stages sum to the round trip on every step, with no tolerance;
* every frame the rig produced is either sent or dropped, and both are
  counted (``frames_sent + frames_dropped`` equals the frames produced);
* once the sender drops, no further frame is past its deadline;
* the two device counters stay at zero: a bad network moves no game data
  and no rendering watt to the device.

How this is grounded. NVIDIA's system requirements page states the floor:
at least 15 megabits per second for 720p at 60 frames per second, and less
than 80 ms of network latency. NVIDIA does not publish its adaptation rules,
the stream's own bitrates, or what the service does below the floor, so the
12 megabit rung, the 8 megabit path, the reaction time and the rule "drop a
frame that would be late" are this twin's reading, and the copy says so. The
engine's own queue model does the counting; no number here is written into
the trace by hand.
"""

from __future__ import annotations

from .engine import (
    _LOOP,
    _PLAY,
    _PLAY_LOADS,
    _loads,
    _steps,
    FPS,
    FPS_FLOOR,
    MODE_720P,
    REACTION_FRAMES,
    run,
    simulate,
)
from .leveling import L
from .models import Scenario, SourceLink, StreamState

HEALTHY = "healthy"
PATH_COLLAPSES = "path-collapses"

#: What the path can carry after the collapse, in bits per second.
#: Illustrative, and under NVIDIA's 15 Mbit/s minimum on purpose.
CAPACITY_COLLAPSED = 8_000_000
#: The stream's lowest rung: 1280 x 720 at 60 frames per second. The mode
#: is the lowest NVIDIA lists (it asks for a 15 Mbit/s connection); the
#: stream's own bitrate is this twin's figure.
BITRATE_FLOOR = 12_000_000
#: The connection NVIDIA asks for at the lowest listed mode, in Mbit/s.
NVIDIA_MINIMUM_MBPS = 15

#: Frames the rig produces at the floor in the rest of the collapse second
#: (0.9 s at 60 frames per second), and in the full second after it.
FLOOR_FRAMES_FIRST = FPS_FLOOR * (FPS - REACTION_FRAMES) // FPS
FLOOR_FRAMES_SECOND = FPS_FLOOR

#: How many of the happy path's steps the failure shares: idle to steady.
SHARED_STEPS = 10

HEALTHY_PHASES = [
    "idle", "connect", "launch", "input", "render", "encode", "downlink",
    "decode", "photon", "steady", "degrade", "adapt", "end",
]
PATH_COLLAPSES_PHASES = [
    "idle", "connect", "launch", "input", "render", "encode", "downlink",
    "decode", "photon", "steady", "degrade", "adapt", "starve", "end",
]

SYSTEM_REQS = SourceLink(
    label=(
        "NVIDIA — GeForce NOW system requirements (at least 15 Mbit/s for "
        "720p at 60 fps, the lowest mode listed; less than 80 ms of network "
        "latency)"
    ),
    url="https://www.nvidia.com/en-us/geforce-now/system-reqs/",
)

_FLOOR = {
    **_PLAY,
    "mode": MODE_720P,
    "bitrate": BITRATE_FLOOR,
    "capacity": CAPACITY_COLLAPSED,
    "fps": FPS_FLOOR,
    "drop": True,
}


def _failure_steps() -> list[dict]:
    """What replaces the happy path's degrade, adapt and end steps."""
    return [
        dict(
            phase="degrade",
            label="Collapse — the path falls to 8 megabits per second",
            description=L(
                novice=(
                    "This time the connection does not just get worse. It "
                    "nearly goes away. It can now carry only 8 million bits "
                    "a second, and the stream is still sending 42 million. "
                    "That is five times more than fits. Pictures pile up in "
                    "a queue, like cars at a closed lane. The stream needs "
                    "about a tenth of a second, 12 pictures, to notice. By "
                    "then 11 of those 12 pictures are too late for their "
                    "turn on the screen, and the queue is 425 milliseconds "
                    "long. A click made right now would take 507.8 "
                    "milliseconds to show, half a second. The seven steps "
                    "of the round trip still add up exactly. Nearly all of "
                    "the total is the trip back."
                ),
                standard=(
                    "The path's capacity falls from 100 to 8 megabits per "
                    "second, and the encoder is still producing 42. Each "
                    "frame interval brings 350,000 bits and drains 66,666, "
                    "so the backlog grows by about 283,000 bits a frame. "
                    "Over the 12-frame reaction window (illustrative) 11 "
                    "frames are past their deadline, and the backlog "
                    "reaches 3.4 megabits, 425 ms of waiting at this "
                    "capacity. The ledger for a click at that moment is "
                    "507.75 ms and still sums exactly: 478.75 of it is the "
                    "downlink, made of 10 of distance, 43.75 to serialize "
                    "one frame and 425 in the queue. Nothing in the data "
                    "center got slower. The 8 megabit figure is this "
                    "twin's; it is chosen to sit under the 15 megabits "
                    "NVIDIA asks for at its lowest listed mode."
                ),
                expert=(
                    "Capacity 100 to 8 Mbit/s, stream 42. 12-frame "
                    "reaction: 11 late, backlog 3.4 Mbit = 425 ms. Round "
                    "trip 507.75 ms exact, downlink 478.75."
                ),
            ),
            active=list(_LOOP) + ["facility"],
            reached=7, loads=_loads(**_PLAY_LOADS), cost=3,
            **{**_PLAY, "capacity": CAPACITY_COLLAPSED, "frames": REACTION_FRAMES},
        ),
        dict(
            phase="adapt",
            label="Floor — the smallest picture still does not fit",
            description=L(
                novice=(
                    "The stream reacts the way it did before: it makes the "
                    "pictures smaller. It goes all the way down to its "
                    "smallest picture, 1280 by 720 dots, and halves the "
                    "pace to 60 pictures a second. That needs 12 million "
                    "bits a second. The connection carries 8 million. Even "
                    "the smallest picture does not fit, and there is no "
                    "smaller one to try. So the rig does the only thing "
                    "left. When a picture would arrive too late to be "
                    "shown, the rig does not send it. In the rest of this "
                    "second the rig makes 54 pictures, sends 19 and drops "
                    "35. Most of the 35 are dropped in a row while the old "
                    "queue empties, and the player sees the game freeze "
                    "for about 0.4 seconds. The pictures that are sent "
                    "arrive on time. A click now takes 61 milliseconds."
                ),
                standard=(
                    "The stream steps down as far as it can: 1280 x 720 at "
                    "60 frames per second, the lowest mode NVIDIA lists, "
                    "at 12 megabits per second in this twin. The path "
                    "carries 8. Adaptation has no further rung, so the "
                    "sender changes rule: a frame whose wait in the queue "
                    "would exceed the 16 ms of slack is dropped at the "
                    "sender and counted, not queued. In the remaining 0.9 "
                    "second the rig produces 54 frames, sends 19 and drops "
                    "35. The first 25 drops are consecutive, the 3.4 "
                    "megabit backlog draining with nothing added to it, "
                    "which the player sees as a freeze of about 0.4 "
                    "second. After that the count of frames past deadline "
                    "stops at 11, because every frame that is sent is on "
                    "time. The ledger for a delivered frame is 61 ms and "
                    "sums exactly: the downlink is 35 ms, 10 of distance "
                    "and 25 to serialize 200,000 bits at 8 megabits per "
                    "second. NVIDIA asks for 15 megabits at this mode and "
                    "does not publish what the stream does below that. "
                    "Dropping late frames is this twin's reading."
                ),
                expert=(
                    "Lowest rung 720p60 at 12 Mbit/s over an 8 Mbit/s "
                    "path. Sender drops would-be-late frames: 54 produced, "
                    "19 sent, 35 dropped (25 in a row). Late stays 11. "
                    "Round trip 61 ms exact."
                ),
            ),
            active=list(_LOOP) + ["facility"],
            reached=7, loads=_loads(**_PLAY_LOADS), cost=4,
            **{**_FLOOR, "frames": FLOOR_FRAMES_FIRST},
        ),
        dict(
            phase="starve",
            label="Starve — one frame in three is dropped, every second",
            description=L(
                novice=(
                    "Here is the next whole second, and it shows that the "
                    "trouble does not pass. The rig makes 60 pictures. The "
                    "connection has room for 40. The other 20 are dropped, "
                    "one in every three, and the player sees a steady "
                    "stutter. In the earlier, milder case the stream gave "
                    "up sharpness and the stutter ended. Here it has "
                    "already given up all the sharpness it can, so it "
                    "gives up pictures, and it keeps doing so for as long "
                    "as the connection stays this bad. Three things did "
                    "not break. Every picture is counted: 192 sent and 55 "
                    "dropped make the 247 the rig produced. No sent "
                    "picture is late. And the game is still not on the "
                    "device: both device counters read zero."
                ),
                standard=(
                    "A second full second at the floor, to show the "
                    "steady state. The rig produces 60 frames of 200,000 "
                    "bits; the path drains 133,333 bits per frame "
                    "interval, two thirds of what arrives. The queue "
                    "model sends two frames, then the third finds more "
                    "than 16 ms of bits ahead of it and is dropped: 40 "
                    "sent, 20 dropped, and the pattern does not end while "
                    "the path stays at 8 megabits. On the happy path the "
                    "stream paid in resolution once and the lateness "
                    "stopped. Here it pays in frames every second. The "
                    "ledgers still close. Frames sent, 192, plus frames "
                    "dropped, 55, equal the 247 produced. Frames past "
                    "deadline is still 11, all from before the sender "
                    "began dropping. The round trip of a delivered frame "
                    "is 61 ms, the exact sum of its seven stages. Game "
                    "data on the device and rendering watts at the device "
                    "are still zero."
                ),
                expert=(
                    "Steady state at the floor: 60 produced, 40 sent, 20 "
                    "dropped per second. Totals 192 sent + 55 dropped = "
                    "247; late 11; round trip 61 ms; device counters 0."
                ),
            ),
            active=list(_LOOP) + ["facility"],
            reached=7, loads=_loads(**_PLAY_LOADS), cost=4,
            **{**_FLOOR, "frames": FLOOR_FRAMES_SECOND},
        ),
        dict(
            phase="end",
            label="End — 55 frames dropped, and still nothing on the device",
            description=L(
                novice=(
                    "The player gives up and quits. The video stops and "
                    "the rig goes back to NVIDIA for the next person. Look "
                    "at the counts. The rig produced 247 pictures. It sent "
                    "192, and 11 of those were late. It dropped 55 without "
                    "sending them. None are missing from the count. The "
                    "rig was never the problem: it drew every picture on "
                    "time. The connection could not carry them. And the "
                    "device still holds nothing, no game and no drawing "
                    "work, just as on a good day. NVIDIA says the service "
                    "needs at least 15 million bits a second. This "
                    "connection had 8. What exactly the real service does "
                    "below its minimum is not published; dropping "
                    "pictures is this page's own model."
                ),
                standard=(
                    "The player quits; the stream stops and the rig is "
                    "released. The frame ledger closes: 247 frames "
                    "produced, 192 sent, of which 11 were past their "
                    "deadline, and 55 dropped at the sender. Every loss "
                    "is from the path. The rig rendered each frame in the "
                    "same 7 ms, and its draw never moved to the device: "
                    "game data on device and render watts at device read "
                    "zero on every step, here as on the happy path. The "
                    "cloud column holds 148.02 GB. What is documented is "
                    "the floor: NVIDIA asks for at least 15 megabits per "
                    "second, for 720p at 60 frames per second, and this "
                    "path offered 8. What the service does below that "
                    "(it may warn, stutter or end the session) NVIDIA "
                    "does not publish, and the rule used here, drop a "
                    "frame that would be late, is this twin's reading."
                ),
                expert=(
                    "End. 247 produced = 192 sent (11 late) + 55 dropped. "
                    "Device 0 GB, 0 W. Floor per NVIDIA: 15 Mbit/s; the "
                    "drop rule is the twin's reading."
                ),
            ),
            active=["display", "app"],
            status="ended", mode=None, bitrate=0, capacity=CAPACITY_COLLAPSED,
            reached=0, frames=0, placements=[], loads=_loads(), input=0.0, cost=2,
        ),
    ]


def frames_produced() -> int:
    """Every frame the rig made in the failure trace, sent or not."""
    steps = _steps()[:SHARED_STEPS] + _failure_steps()
    return sum(s["frames"] for s in steps)


def simulate_path_collapses() -> list[StreamState]:
    """The stream meets a path narrower than its lowest rung."""
    return run(_steps()[:SHARED_STEPS] + _failure_steps())


SCENARIOS: list[Scenario] = [
    Scenario(
        id=HEALTHY,
        name="The path narrows and the stream adapts",
        summary=L(
            novice=(
                "The connection gets worse, the stream sends a smaller "
                "picture, and the stutter ends."
            ),
            standard=(
                "Capacity falls to 24 megabits per second; the stream "
                "steps down to 1080p and its frames are on time again."
            ),
            expert="Path to 24 Mbit/s; step to 1080p; queue drains.",
        ),
        phases=HEALTHY_PHASES,
    ),
    Scenario(
        id=PATH_COLLAPSES,
        name="The path collapses below the lowest rung",
        summary=L(
            novice=(
                "The connection gets so bad that even the smallest "
                "picture does not fit, so pictures are dropped and "
                "counted."
            ),
            standard=(
                "Capacity falls to 8 megabits per second, under the "
                "stream's lowest rung; frames are dropped at the sender "
                "and counted, and the seven stages still sum."
            ),
            expert="Path to 8 Mbit/s, under the floor; frames dropped, ledger closes.",
        ),
        intro_title=L(
            novice="When even the smallest picture does not fit",
            standard="When it goes wrong: the path collapses below the lowest rung",
            expert="Failure trace: capacity under the floor",
        ),
        intro=L(
            novice=(
                "On a good day this stream meets a worse connection, sends "
                "a smaller picture and recovers. This is a bad day. The "
                "connection falls to 8 million bits a second, and the "
                "smallest picture the stream can send needs 12 million. "
                "Play the trace and watch three things. The round trip is "
                "still the exact sum of its seven steps, even when it "
                "reaches half a second. The row called frames dropped "
                "starts to count, and every picture the rig made is either "
                "sent or dropped. And the two device counters still read "
                "zero."
            ),
            standard=(
                "The happy path meets a 24 megabit path and adapts to it. "
                "Here the path falls to 8 megabits per second, under the "
                "stream's lowest rung of 720p at 60 frames per second, so "
                "adaptation runs out. Watch what still holds: the seven "
                "stages sum to the round trip on every step; frames sent "
                "plus frames dropped equal the frames produced; and game "
                "data on device and render watts at device stay at zero. "
                "The first ten steps are the same as the happy path's; the "
                "failure starts at the collapse step."
            ),
            expert=(
                "8 Mbit/s path against a 12 Mbit/s floor. The stage ledger "
                "still sums, sent + dropped = produced, device counters 0. "
                "Diverges from the happy path at the collapse step."
            ),
        ),
        basis=L(
            novice=(
                "What NVIDIA says: the service needs at least 15 million "
                "bits a second, for its smallest picture at 60 pictures a "
                "second. What this page made up to show the idea: the 8 "
                "and 12 million bit figures, the tenth of a second the "
                "stream takes to react, and the rule that a picture which "
                "would be late is dropped. NVIDIA does not publish what "
                "its service does below the minimum."
            ),
            standard=(
                "Documented: NVIDIA asks for at least 15 megabits per "
                "second for 720p at 60 frames per second, its lowest "
                "listed mode. This twin's reading: the 12 megabit stream "
                "at that mode, the 8 megabit path, the 12-frame reaction "
                "window, and the rule that the sender drops a frame that "
                "would be late. NVIDIA does not publish its adaptation "
                "rules or the service's behaviour below the minimum."
            ),
            expert=(
                "Documented: 15 Mbit/s minimum at 720p60 (NVIDIA). "
                "Twin's reading: 12 Mbit/s rung, 8 Mbit/s path, reaction "
                "window, drop-if-late rule."
            ),
        ),
        phases=PATH_COLLAPSES_PHASES,
        sources=[SYSTEM_REQS],
    ),
]

TRACES = {
    HEALTHY: simulate,
    PATH_COLLAPSES: simulate_path_collapses,
}
