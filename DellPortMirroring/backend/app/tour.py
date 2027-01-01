"""The tour: two lanes, one way out, and a recording that accuses a healthy line."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "two-lanes-up-one-ramp"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along a busy network line, with somebody who wants to write down everything that passes.", standard="Seven stops from a quiet line to a recording with holes, and two ways to close them.",
            expert="Mirroring a full-duplex link: where the copy drops."),
    beats=[
        beat("a-road-with-two-lanes", "A road with two lanes", "One cable, two lanes", ["office", "servers", "lane-in", "lane-out"], dict(
            novice="On the left is an office, on the right are its servers. One cable joins them, and it works like a road. The lane at the top goes to the servers and the lane at the bottom comes back. Both can be used at the same time.",
            standard="An office and its servers, joined by one line of 10 Gb/s. It carries 10 in each direction at once, drawn as the lanes at the top and the bottom.", expert="Full-duplex 10G link, one lane per direction."), ms=20_000),
        beat("a-socket-for-doubles", "A place for the doubles", "A second socket for the copies", ["direction", "copy-port", "recording"], dict(
            novice="In the middle is a free socket of the switch. The switch makes a double of every packet and sends it out here, to a computer that writes it down. That is called mirroring.",
            standard="In the middle is the port for the copies, with a recorder behind it. The switch sends a double of every packet there.", expert="Destination port and capture host."), whole=True),
        beat("all-of-it", "Everything is written down", "A quiet morning", ["lane-in", "lane-out", "copy-port", "recording"], dict(
            novice="In the morning there is little to do. The doubles of both lanes meet in the middle, six gigabits together, and all of them are written down.",
            standard="Three Gb/s in each direction. The copies from both lanes meet at the port and make six. The recording is complete.", expert="6 of 10: complete."), whole=True, ms=20_000),
        beat("half-full", "Full to the brim", "Half full, and it just fits", ["copy-port", "recording", "lane-in", "lane-out"], dict(
            novice="An hour later each lane is half full. Look at the socket in the middle. It is already full to the brim. At ten o'clock the real work begins.",
            standard="At half load on the line the port for the copies is already full. The busy hour is still to come.", expert="Destination at 100% with the link at 50%."), whole=True, ms=26_000,
             question=question(L, dict(novice="At ten the line is at its busiest. The recording lacks more than every third packet, and no user has complained. What would you suspect first?",
                                       standard="In the busy hour more than every third packet is missing from the recording. No user has noticed anything. What do you suspect first?", expert="Capture shows 37% loss, users see none. Suspect?"),
                               [(dict(novice="The cable, because something is plainly being lost", standard="The cable", expert="The link"), False),
                                (dict(novice="The recording itself", standard="The recording", expert="The mirror"), True),
                                (dict(novice="The servers, because they can't keep up with the questions", standard="The servers", expert="The hosts"), False)],
                               dict(novice="If a third of the packets were really lost, everybody would notice. What is missing got lost on the way to the recorder.",
                                    standard="Real losses of that size would stop the work. The copies were lost on the way to the recorder.", expert="Loss on that scale would collapse throughput; the mirror port is oversubscribed."))),
        beat(SIGNATURE_STEP_ID, "Two lanes up one ramp", "The busy hour", ["copy-port", "dropped", "recording", "lane-in", "lane-out"], dict(
            novice="Eight gigabits run at the top and eight at the bottom, and the road carries them all. The doubles of both have to go through the one socket in the middle. Sixteen want to, and ten can. Six fall off, and you see them in orange. In the "
                   "recording there is a hole for each. A hole doesn't say where it came from. It looks just like a packet that the network lost, and the network lost none.",
            standard="Two lanes of eight meet at a port that lets ten through. Six of the sixteen Gb/s are dropped, and 37.5% of the recording is missing. Every packet on the line arrived. The recording can't show the difference, and so it "
                     "accuses a healthy line.",
            expert="16 offered, 10 sent, 6 dropped at the destination. The capture shows 37.5% loss on a link with none."), whole=True, ms=36_000),
        beat("one-lane-only", "Ask for less", "Copy only one lane", ["direction", "recording", "lane-out"], dict(
            novice="The first way out costs nothing. Copy only one lane. Eight fit into ten, and there are no holes. But the writer now hears only one side of the talk.",
            standard="Copying one direction always fits into a port of the same speed. The recording is whole, and holds one side of the conversation.", expert="rx or tx alone never exceeds line rate. Half the conversation."), whole=True),
        beat("a-wider-ramp", "Or pay for more room", "A wider way out", ["copy-port", "recording"], dict(
            novice="The second way out is a faster socket. With 25 gigabits everything fits. Somebody has to keep that socket free, and it can do nothing else while it listens. Under the map on the first page you can try out when it is needed. And before you believe a "
                   "hole in a recording, look at what the switch itself has counted on the line.",
            standard="A port of 25 Gb/s takes both directions at any load. It is tied up for as long as somebody is listening. The panel under the map shows from which load it is needed. Check the line's own counters before you believe a hole.",
            expert="25G destination covers 2 x 10G. Cost: the port and the capture host. Cross-check with interface counters."), whole=True, ms=26_000),
    ],
)
