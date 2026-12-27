"""Use-case sheets for the SL525 speakerphone twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three situations are representative, not
reported deployments. Every outcome is Dell's stated figure or the twin's
estimate, and says which; ``tests/test_room.py`` recomputes the estimates
from ``room.py`` and ``battery.py``."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="untreated-meeting-room",
        title="Six people in a hard-walled meeting room",
        summary=(
            "A 6 x 4 m room with nothing soft in it: everyone is in range "
            "and nobody is close. The room the twin's trace is held in."
        ),
        narrative=[
            L(
                novice=(
                    "A meeting room with a hard ceiling, painted walls and "
                    "a glass side. Clap in it and you hear the room ring. "
                    "Put the speakerphone on the table and everyone within "
                    "2.5 metres is inside the range Dell states. But in a "
                    "room like this, by the twin's estimate, a voice is "
                    "louder than its own echo only out to about 0.59 "
                    "metres. Anyone beyond that sounds to the far end as "
                    "if they are speaking from the back of a hall."
                ),
                standard=(
                    "An untreated 6 x 4 x 2.7 m room with an assumed "
                    "reverberation time of 0.7 s. Dell's 2.5 m pickup "
                    "range covers most of the table. The room's critical "
                    "distance is about 0.59 m by the twin's estimate, so "
                    "every seat is in the reverberant field: -12.6 dB "
                    "direct-to-reverberant at 2.5 m."
                ),
                expert="6 x 4 x 2.7 m, T60 0.7 s (assumed): d_c 0.59 m, DRR -12.6 dB at 2.5 m.",
            ),
            L(
                novice=(
                    "The cheapest fix is to put the puck in the middle of "
                    "the table so nobody is far from it. The next is to "
                    "soften the room: an absorbent ceiling, a rug, "
                    "curtains. With a treated ceiling the twin estimates "
                    "the echo dies away in 0.4 seconds, not 0.7, and the "
                    "far end's own voice comes back about 19 decibels down "
                    "after the echo canceller, not 11."
                ),
                standard=(
                    "Centring the puck brings the worst seat from 2.5 m to "
                    "1.5 m, a gain of 4.4 dB. Treating the ceiling (0.4 s, "
                    "an estimate) moves the critical distance to about "
                    "0.83 m and the echo outside an assumed 128 ms filter "
                    "from -11.0 dB to -19.2 dB."
                ),
                expert="Centre the puck: +4.4 dB. Treat the ceiling: d_c 0.83 m, residual -19.2 dB.",
            ),
        ],
        config=[
            UseCaseItem(category_id="microphones", option_id="pickup-range", qty=1,
                        rationale="Dell's 2.5 m covers the seats; the room decides how they sound."),
            UseCaseItem(category_id="estimates", option_id="critical-distance", qty=1,
                        rationale="About 0.59 m here, so every seat is past it."),
            UseCaseItem(category_id="processing", option_id="echo-cancellation", qty=1,
                        rationale="A 0.7 s room leaves the most echo outside the filter."),
        ],
        outcomes=[
            Stat(label="Seats inside the pickup range (Dell's 2.5 m)", value="4 of 4"),
            Stat(label="Seats inside the critical distance (estimate)", value="0 of 4"),
            Stat(label="Echo outside a 128 ms filter (estimate)", value="-11.0 dB"),
        ],
    ),
    UseCase(
        id="huddle-room",
        title="Three people in a huddle room",
        summary="A 3 x 3.5 m room: shorter distances, and walls that are closer too.",
        narrative=[
            L(
                novice=(
                    "A small room for three or four people is what Dell "
                    "says the speakerphone is ideal for. Nobody can sit "
                    "very far from the puck. But the walls are also "
                    "nearer, so their echo is strong. The twin estimates "
                    "that in a room this size a voice beats its own echo "
                    "only within about 0.47 metres."
                ),
                standard=(
                    "A 3 x 3.5 x 2.7 m huddle room at an assumed 0.5 s. "
                    "Seats are within about 1.5 m of a centred puck, but "
                    "the small volume puts the critical distance at about "
                    "0.47 m, the shortest of the three rooms."
                ),
                expert="3 x 3.5 x 2.7 m, T60 0.5 s (assumed): d_c 0.47 m.",
            ),
            L(
                novice=(
                    "What the small room does better is die away sooner. "
                    "The far end's voice left over after an echo canceller "
                    "with the twin's assumed memory is about 15 decibels "
                    "down, and with a memory twice as long about 31. A "
                    "person 1 metre away arrives about 6.6 decibels below "
                    "the echo, which most listeners accept."
                ),
                standard=(
                    "The shorter decay helps the echo canceller: -15.4 dB "
                    "outside an assumed 128 ms filter and -30.7 dB outside "
                    "256 ms. At 1 m the direct-to-reverberant ratio is "
                    "-6.6 dB."
                ),
                expert="Residual -15.4 / -30.7 dB; DRR -6.6 dB at 1 m.",
            ),
        ],
        config=[
            UseCaseItem(category_id="estimates", option_id="three-rooms", qty=1,
                        rationale="The huddle room is the smallest of the three."),
            UseCaseItem(category_id="microphones", option_id="four-omni-mems", qty=1,
                        rationale="Omni-directional pickup suits people on every side of a small table."),
            UseCaseItem(category_id="estimates", option_id="residual-echo", qty=1,
                        rationale="A 0.5 s room leaves less outside the filter than a 0.7 s one."),
        ],
        outcomes=[
            Stat(label="Critical distance (estimate)", value="0.47 m"),
            Stat(label="Direct-to-reverberant ratio at 1 m (estimate)", value="-6.6 dB"),
            Stat(label="Echo outside a 128 ms filter (estimate)", value="-15.4 dB"),
        ],
    ),
    UseCase(
        id="travelling-desk",
        title="One person, a desk and a week away",
        summary="The puck 0.6 m from one talker, on battery, between a laptop and a phone.",
        narrative=[
            L(
                novice=(
                    "One person uses the speakerphone at a desk or in a "
                    "hotel room, about arm's length away. At 0.6 metres "
                    "the voice and the room's echo are about equally "
                    "loud, which is as good as a speakerphone gets "
                    "without a headset. The puck is connected to the "
                    "laptop through the small receiver and to a phone "
                    "over Bluetooth at the same time, which is the two "
                    "connections Dell allows."
                ),
                standard=(
                    "A single talker at about 0.6 m: in the twin's "
                    "untreated room that is -0.2 dB direct-to-reverberant, "
                    "at the critical distance. The laptop uses the USB-C "
                    "receiver and a phone uses Bluetooth 5.3, both "
                    "connected, Dell's limit of two."
                ),
                expert="0.6 m: DRR -0.2 dB (est.). Receiver + BT, 2 of 2 connected.",
            ),
            L(
                novice=(
                    "Dell gives 12 hours of calls on a charge. Three "
                    "hours of calls a day is four days, most of a working "
                    "week away, before the cable is needed. Dell does not "
                    "put a charger in the box; the cable is attached and "
                    "a laptop's USB-C port will do."
                ),
                standard=(
                    "At Dell's 12 talk hours, three hours of calls a day "
                    "is four days per charge. Recharge takes up to 2.5 "
                    "hours over the attached USB-C cable; no charger is "
                    "included."
                ),
                expert="12 h talk (Dell): 4 days at 3 h a day. Recharge up to 2.5 h.",
            ),
        ],
        config=[
            UseCaseItem(category_id="connections", option_id="usb-c-receiver", qty=1,
                        rationale="The laptop's link, without pairing through the operating system."),
            UseCaseItem(category_id="connections", option_id="bluetooth-5-3", qty=1,
                        rationale="The phone's link; two connections at once is Dell's limit."),
            UseCaseItem(category_id="battery", option_id="run-time", qty=1,
                        rationale="Twelve talk hours is four days at three hours a day."),
        ],
        outcomes=[
            Stat(label="Days per charge at 3 hours of calls a day (Dell's 12 hours)", value="4"),
            Stat(label="Direct-to-reverberant ratio at 0.6 m (estimate)", value="-0.2 dB"),
            Stat(label="Connections in use (Dell's limit is 2)", value="2"),
        ],
    ),
]
