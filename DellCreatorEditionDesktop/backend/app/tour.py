"""The Creator Edition Desktop's tour: up to the model that is larger than the box, and what is left then."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "no-socket-for-the-second"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a small computer with a very large memory, to see what happens on the day it is full.",
            standard="Seven stops through the Creator Edition Desktop, up to the model that doesn't fit.", expert="Creator Edition Desktop: 128 GB unified, no pairing."),
    beats=[
        beat("the-box", "A Windows computer you can lift with one hand", "A small Windows computer", ["box"], dict(
            novice="In the middle is a small computer with its lid off, seen from above. It runs Windows. Its sockets are at the back, along the top of the drawing.",
            standard="The Creator Edition Desktop from above, 15 by 15 cm, with its sockets along the back edge at the top.",
            expert="DM1273 from above, rear I/O at the top."), ms=18_000),
        beat("one-pool", "One memory for everything", "One memory for everybody", ["pool", "share", "chip"], dict(
            novice="These squares are its memory, 128 gigabytes. Windows, your programs and a language model all share them.",
            standard="128 GB, one square each. Processor and graphics share them, and a setting says how much graphics keeps.",
            expert="128 GB unified, adjustable carveout."), ms=20_000),
        beat("the-sister", "The sister on the shelf", "Its sister, the GB10", ["gb10-1", "gb10-2"], dict(
            novice="On the right is another box from Dell, the same size and with the same memory. It runs Linux. When one is too small, two of them are joined with a fast cable.",
            standard="The Pro Max GB10: the same size, the same 128 GB, Linux, and fast sockets through which a second one can be joined.",
            expert="GB10: same envelope, DGX OS, pairs over ConnectX-7."), ms=20_000, whole=True),
        beat("the-large-model", "A very large model on an ordinary afternoon", "The largest that Dell names", ["model", "programs", "pool"], dict(
            novice="A model of 100 gigabytes, in yellow, sits beside Windows, a picture editor and the mail, in blue. Four squares are left. The model answers on your own desk, and nothing you ask it leaves the room.",
            standard="A model of 200 billion parameters, 100 GB, runs beside 24 GB of Windows and programs. Four gigabytes are left.",
            expert="200B, 100 GB, beside 24 GB. 4 free."), whole=True, ms=24_000),
        beat("the-film", "What the programs take, the model loses", "A film project needs room", ["model", "programs", "pool"], dict(
            novice="Now a film project wants 40 more. It comes out of the same squares, so the large model has to go and a smaller one takes its place.",
            standard="A film project takes 40 GB more. The model has to go down from 100 GB to 60, because both draw on the same pool.",
            expert="Apps up 40 GB, model down to 60. Zero-sum."), whole=True, ms=26_000,
             question=question(L, dict(novice="Next, somebody wants a model of 150 gigabytes. What could make this box run it?",
                                       standard="A model needs 150 GB. What makes it run on this box?", expert="150 GB of weights: what gets them running here?"),
                               [(dict(novice="A second box, joined with a fast cable as the sister does it", standard="A second box on a fast cable, as with the GB10", expert="Pairing, as on GB10"), False),
                                (dict(novice="Putting in more memory", standard="More memory", expert="A memory upgrade"), False),
                                (dict(novice="Neither of these; only a smaller model runs", standard="Neither; only a smaller model runs", expert="Neither; drop to a smaller model"), True)],
                               dict(novice="More memory can't be put in, and the fast sockets for a second box are missing.",
                                    standard="The memory comes in one size and can't be added to, and there is no fast socket for a second box.", expert="Fixed 128 GB, no ConnectX."))),
        beat(SIGNATURE_STEP_ID, "No socket for the second box", "A model larger than the box", ["fast-sockets", "model", "pool", "gb10-1", "gb10-2"], dict(
            novice="The orange block on the left is longer than the whole memory. Closing every program would not help. On the right, two sister boxes simply share it, 75 gigabytes each. Now look at the back of our box. Where the sister has two fast sockets, there "
                   "are none. Half the memory is free, and there is no step that leads any further.",
            standard="150 GB is 22 more than the box has with nothing running at all. Two GB10 boxes on one cable take 75 GB each. This box was given Windows and had those two sockets left out. Half its memory is free, and the model still can't be loaded.",
            expert="150 GB against 128. A GB10 pair holds it at 75 each; here there is no ConnectX, so 128 is final."), whole=True, ms=36_000),
        beat("what-is-left", "What is left: a smaller model", "The way that is left", ["model", "pool", "network"], dict(
            novice="So the film is closed and the smaller model comes back. For most people that is fine. If you expect to want ever larger models, buy the sister. There is a slow way over the ordinary network socket, and nobody was found who had tried it with "
                   "this box.",
            standard="The 200-billion model comes back, two thirds of what was wanted. Free software can spread a model over the 10-gigabit socket, slowly, and no test with this box was found. Who expects larger models should buy the GB10.",
            expert="Fall back to 200B. A split over 10GbE is possible in principle, slow and untested here. Growth path: GB10."), whole=True, ms=28_000),
    ],
)
