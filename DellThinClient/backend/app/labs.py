"""The graded lab for the thin-client twin (docs/LAB_PATTERN.md, DCI-289).

One lab, the question the catalog item set: users are 1,200 km from the
region and a key press must reach a changed pixel inside the 50 ms typing
budget, slow packets included. Which is cheaper to fix, the distance or the
frame rate? The reader sets the reach panel's inputs; ``app/latency.py``'s
three lines of arithmetic are the run, and this module grades it.

Both answers pass. The objective is the distance the desktop moves, because a
nearer region is taken to cost more than a setting (the lab's assumption, no
price read): 60 frames a second at 1,200 km earns full marks, and the least
move that passes at 30 (111.1 km nearer) is a bare pass.

Every number the lab grades is the twin's estimate, and so is the 50 ms
budget (a rule of thumb, no source read). Two figures are read from vendors
(``latency.VENDOR_FRAME_RATES``): Citrix and RDP default to 30 frames a
second, and the RDP page names 60 as what a registry value raises it to.

Pure, like ``engine.py``: no FastAPI, no IO, no clock, no randomness.
``REFERENCE_SOLUTIONS`` / ``GAMING_ATTEMPTS`` stay server-side.
"""

from __future__ import annotations

from twinkit.labs import Criterion, Lab, LabGoal, LabResult, Objective, grade

from . import latency as M
from .leveling import L
from .models import Explain, LatencyLabInputs

#: The users' distance from the region, map kilometres.
LAB_DISTANCE_KM = 1200.0
#: The typing budget, the rule of thumb the reach panel draws (no source read).
TYPING_BUDGET_MS = next(b.ms for b in M.BUDGETS if b.id == "typing")
#: The least move that passes at the vendors' 30 frames a second, about
#: 111.1 km. The objective's zero.
JUST_PASSING_MOVE_KM = round(
    LAB_DISTANCE_KM - M.reach_km(TYPING_BUDGET_MS, M.fixed_ms(fps=30), M.JITTER_MS), 1
)
#: The most the RDP page names: a registry value on the host raises 30 to 60.
FPS_CEILING = 60.0
#: The twin's estimate of the four distance-free parts, summed.
PARTS_MS = sum(p.ms for p in M.PARTS)
#: A host that sends no frames never shows the key press. Recorded as this,
#: so the wire carries a number and the budget line fails.
NEVER_MS = 10_000.0

EXPLAINS: list[Explain] = [
    Explain(
        id="frame-wait", title="The wait for the next frame",
        equation="wait = 1000 / (2 · fps) ms",
        explanation=L(
            standard=(
                "The host captures the screen once a frame. A change waits on average half a "
                "frame period for the next capture: 16.67 ms at 30 frames a second, 8.33 ms at "
                "60. It costs the same at any distance."
            ),
            novice=(
                "The computer in the datacentre takes a picture of the screen a fixed number of "
                "times a second and sends each picture. A letter you type has to wait for the "
                "next picture. With 30 pictures a second that wait is about 17 thousandths of a "
                "second on average, and with 60 it is about 8. The distance to the datacentre "
                "makes no difference to this wait."
            ),
            expert="Mean capture wait T/2: 16.67 ms at 30 fps, 8.33 ms at 60.",
        ),
    ),
    Explain(
        id="fixed-work", title="Work that costs the same at any distance",
        equation="fixed = input + render + encode + decode + wait",
        explanation=L(
            standard=(
                "Reading the key, drawing the change, encoding the frame and decoding it take "
                "about 12 ms on the twin's estimates, before the frame wait. Moving the desktop "
                "closer changes none of them."
            ),
            novice=(
                "Some of the delay is work done at each end: noticing the key, drawing the new "
                "letter, packing the picture to send and unpacking it on your desk. On our "
                "estimates that adds up to about 12 thousandths of a second, plus the wait for "
                "the next picture. None of it gets shorter if the datacentre is nearer."
            ),
            expert="Σ parts ≈ 12 ms (estimates) + T/2; distance-independent.",
        ),
    ),
    Explain(
        id="fibre", title="The trip through the fibre",
        equation="network = 2 · k · d · 5 µs/km",
        explanation=L(
            standard=(
                "Light in glass covers about 200 km a millisecond. The trip is there and back, "
                "and the cable runs about 1.5 times the map distance (an estimate), so each "
                "100 km on the map adds 1.5 ms. At 1,200 km that is 18 ms."
            ),
            novice=(
                "The signal travels through a glass cable at about two thirds the speed of light "
                "in empty space. It has to go to the datacentre and come back, and cables do not "
                "run in straight lines, so we assume the cable is one and a half times longer "
                "than the distance on a map. Every 100 km on the map then adds about one and a "
                "half thousandths of a second."
            ),
            expert="5 µs/km one way (n ≈ 1.47), ×2, ×k = 1.5: 1.5 ms per 100 map-km.",
        ),
    ),
    Explain(
        id="round-trip", title="Key press to changed pixel",
        equation="rtt = fixed + jitter + 2 · k · d · 5 µs/km",
        explanation=L(
            standard=(
                "The fixed work, the fibre and an allowance for the slow packets add up to the "
                "delay a typist feels. The lab holds it to the 50 ms typing budget with a 5 ms "
                "allowance, both the twin's estimates."
            ),
            novice=(
                "The total delay between pressing a key and seeing the letter is the work at each "
                "end, plus the trip through the cable, plus a little extra kept aside for the "
                "slowest messages. The lab asks for all of that to fit inside 50 thousandths of a "
                "second, a common rule of thumb for typing that feels immediate."
            ),
            expert="rtt = Σ parts + T/2 + jitter + 2kd·5 µs/km ≤ 50 ms (rule of thumb).",
        ),
    ),
    Explain(
        id="reach", title="How far a budget reaches",
        equation="reach = (budget − fixed − jitter) / (2 · k · 5 µs/km)",
        explanation=L(
            standard=(
                "What the fixed work and the allowance leave of the budget is spent in the fibre. "
                "50 ms reaches about 1,089 km on the map at 30 frames a second and about 1,644 km "
                "at 60. A nearer desktop means another region; the frame rate is a setting."
            ),
            novice=(
                "Think of the 50 thousandths of a second as money. The work at each end and the "
                "allowance for slow messages spend some of it, and what is left pays for the trip "
                "through the cable. At 30 pictures a second it pays for about 1,089 km, and at 60 "
                "for about 1,644 km, so the faster setting lets the desktop stay further away."
            ),
            expert="reach(50 ms) = 1,088.9 km at 30 fps, 1,644.4 km at 60 (k = 1.5, jitter 5 ms).",
        ),
    ),
    Explain(
        id="frames-sent", title="Frames the host sends",
        equation="frames sent = host fps",
        explanation=L(
            standard=(
                "The work a remote desktop delivers is pictures of the desktop. A host that "
                "sends none has no delay to measure and shows nothing, so the frame rate is the "
                "lab's work line."
            ),
            novice=(
                "What the remote desktop actually gives you is a stream of pictures of your "
                "screen. If it sends none, there is nothing to wait for and nothing to see, so "
                "the number of pictures a second is what counts as work here."
            ),
            expert="Work = frames/s sent. Zero fps shows nothing.",
        ),
    ),
]

_EQ = {e.id: e.equation for e in EXPLAINS}


def measure(inputs: LatencyLabInputs) -> dict[str, float]:
    """One set of inputs as named numbers, through ``app/latency.py``."""
    parts = (inputs.input_ms, inputs.render_ms, inputs.encode_ms, inputs.decode_ms)
    network = M.network_ms(inputs.distance_km, inputs.route_factor)
    if inputs.fps > 0:
        wait = M.frame_wait_ms(inputs.fps)
        fixed = M.fixed_ms(parts, fps=inputs.fps)
        rtt = M.rtt_ms(inputs.distance_km, fixed, inputs.jitter_ms, inputs.route_factor)
    else:
        wait = fixed = rtt = NEVER_MS
    r = lambda x: round(x, 2)  # noqa: E731
    return {
        "distanceKm": r(inputs.distance_km),
        "desktopMovedKm": round(abs(LAB_DISTANCE_KM - inputs.distance_km), 1),
        "fps": r(inputs.fps),
        "framesPerS": r(inputs.fps),
        "partsMs": r(sum(parts)),
        "jitterMs": r(inputs.jitter_ms),
        "routeFactor": r(inputs.route_factor),
        "frameWaitMs": r(wait),
        "fixedMs": r(fixed),
        "networkMs": r(network),
        "keyToPixelMs": r(rtt),
    }


DISTANCE_OR_FRAME_RATE = Lab(
    id="distance-or-frame-rate",
    title="1,200 km: distance or frame rate?",
    difficulty=1,
    goal=LabGoal(
        statement=L(
            standard=(
                "Your users are 1,200 km from the region and the host runs at the vendors' "
                "default 30 frames a second. A key press takes 51.67 ms to become a changed "
                "pixel, slow packets included, against a 50 ms typing budget. Bring it inside "
                "the budget, and move the desktop as little as you can."
            ),
            novice=(
                "The people using these desktops sit 1,200 km from the datacentre, and the "
                "desktop sends 30 pictures of the screen a second, which is how Citrix and "
                "Microsoft ship. Pressing a key takes 51.67 thousandths of a second to show up, "
                "counting an allowance for slow messages, and the aim is 50. Get it to 50 or "
                "less, and try not to move the desktops to a nearer datacentre."
            ),
            expert="d = 1,200 km, 30 fps: rtt 51.67 ms > 50 ms. Meet 50 ms; minimise |Δd|.",
        ),
        constraints=[
            L(
                standard=(
                    "The host runs no faster than 60 frames a second, the most the RDP page "
                    "names."
                ),
                novice=(
                    "The desktop may send at most 60 pictures a second, the highest setting "
                    "Microsoft's page mentions."
                ),
                expert="fps ≤ 60 (RDP's registry ceiling).",
            ),
            L(
                standard=(
                    "The estimates stay where the twin puts them or worse: 12 ms of work at the "
                    "two ends, a 5 ms allowance for slow packets, and a route factor of 1.5."
                ),
                novice=(
                    "You may not make the guesses kinder than the twin's own: the work at each "
                    "end must add up to at least 12 thousandths of a second, at least 5 must be "
                    "kept aside for slow messages, and the cable must be at least one and a half "
                    "times the map distance."
                ),
                expert="Σ parts ≥ 12 ms, jitter ≥ 5 ms, k ≥ 1.5.",
            ),
        ],
        delivered_work=L(
            standard=(
                "The host must keep sending at least 30 frames a second, the vendors' default. "
                "A host that sends nothing has no delay and shows nothing."
            ),
            novice=(
                "The desktop must still send at least 30 pictures a second, as it does out of "
                "the box. A desktop that sends no pictures would have no delay at all, and you "
                "would see nothing, so that does not count."
            ),
            expert="fps ≥ 30.",
        ),
    ),
    criteria=[
        Criterion(
            id="frames-sent", label="Frames the host sends a second",
            metric="framesPerS", op=">=", threshold=30, unit="fps", weight=2.0,
            guards_work=True, explain_id="frames-sent", equation=_EQ["frames-sent"],
            why=L(
                standard=(
                    "Read from the inputs. A host at 0 frames a second meets any delay line "
                    "because it never shows the key press, so it fails here."
                ),
                novice=(
                    "Taken from your settings. A desktop that sends no pictures cannot be late, "
                    "because it never shows you anything, and this line is what stops that from "
                    "passing."
                ),
                expert="fps ≥ 30 measured; zero fps fails.",
            ),
        ),
        Criterion(
            id="fps-ceiling", label="Host frame rate, at most what the RDP page names",
            metric="fps", op="<=", threshold=FPS_CEILING, unit="fps",
            explain_id="frame-wait", equation=_EQ["frame-wait"],
            why=L(
                standard=(
                    "Microsoft's page names 60 as what a registry value on the session host "
                    "raises RDP to. A higher rate is not a setting the twin has read anywhere."
                ),
                novice=(
                    "Microsoft says a setting on the datacentre computer can raise its remote "
                    "desktop from 30 to 60 pictures a second. The twin has found no setting that "
                    "goes higher, so the lab stops at 60."
                ),
                expert="fps ≤ 60 (RDP, DWMFRAMEINTERVAL).",
            ),
        ),
        Criterion(
            id="parts-kept", label="Work at the two ends, before the frame wait",
            metric="partsMs", op=">=", threshold=PARTS_MS, unit="ms",
            explain_id="fixed-work", equation=_EQ["fixed-work"],
            why=L(
                standard=(
                    "Input, render, encode and decode are the twin's estimates, 12 ms together. "
                    "Shaving them on paper is not a fix, so they may only go up."
                ),
                novice=(
                    "Reading the key, drawing, packing and unpacking the picture are guesses that "
                    "add up to 12 thousandths of a second. Making the guesses smaller does not "
                    "make a real computer faster, so you may only make them larger."
                ),
                expert="Σ parts ≥ 12 ms.",
            ),
        ),
        Criterion(
            id="jitter-kept", label="Allowance for slow packets",
            metric="jitterMs", op=">=", threshold=M.JITTER_MS, unit="ms",
            explain_id="round-trip", equation=_EQ["round-trip"],
            why=L(
                standard=(
                    "The budget is a promise about the slow packets too, so the 5 ms allowance "
                    "stays. Dropping it turns a p99 budget into an average one."
                ),
                novice=(
                    "The 50 is meant to hold even for the slowest messages, which is why 5 "
                    "thousandths are kept aside. Removing that allowance would be judging the "
                    "typical message and ignoring the slow ones."
                ),
                expert="jitter ≥ 5 ms; else the budget is a mean, not a p99.",
            ),
        ),
        Criterion(
            id="route-kept", label="Cable length over map distance",
            metric="routeFactor", op=">=", threshold=M.ROUTE_FACTOR, unit="×",
            explain_id="fibre", equation=_EQ["fibre"],
            why=L(
                standard=(
                    "Fibre follows roads, rail and coasts. The twin assumes 1.5 times the map "
                    "distance; assuming a straighter cable shortens the trip only on paper."
                ),
                novice=(
                    "Cables follow roads and railways, not a straight line on the map. The twin "
                    "assumes the cable is one and a half times as long as the map distance, and "
                    "pretending it is straighter does not change the real cable."
                ),
                expert="k ≥ 1.5.",
            ),
        ),
        Criterion(
            id="typing-budget", label="Key press to changed pixel, slow packets included",
            metric="keyToPixelMs", op="<=", threshold=TYPING_BUDGET_MS, unit="ms", weight=2.0,
            explain_id="round-trip", equation=_EQ["round-trip"],
            why=L(
                standard=(
                    "At 30 frames a second the fixed work is 28.67 ms, and with the 18 ms of "
                    "fibre and the 5 ms allowance the total is 51.67 ms. Going from 30 to 60 "
                    "takes 8.33 ms off the frame wait, the same as moving about 556 km closer."
                ),
                novice=(
                    "With 30 pictures a second, the work and the wait come to 28.67 thousandths "
                    "of a second, the cable adds 18 and the slow-message allowance 5: 51.67 in "
                    "all. Doubling the pictures to 60 cuts the wait by 8.33, which is as much as "
                    "moving the datacentre about 556 km nearer."
                ),
                expert="30 fps: 28.67 + 18 + 5 = 51.67 ms. 60 fps: −8.33 ms ≡ 556 km at k = 1.5.",
            ),
        ),
    ],
    objective=Objective(
        label="Distance the desktop moves", metric="desktopMovedKm",
        direction="minimize", par=0.0, worst=JUST_PASSING_MOVE_KM, unit="km",
        explain_id="reach", equation=_EQ["reach"],
    ),
    hints=[
        L(
            standard=(
                "Open the reach panel above and look at the bar: which parts would move if the "
                "desktop were nearer, and which would not?"
            ),
            novice=(
                "Look at the coloured bar in the panel above. Some pieces of the delay depend on "
                "how far away the datacentre is, and some do not. Which are which?"
            ),
            expert="Split rtt into distance-free and fibre terms.",
        ),
        L(
            standard=(
                "The frame wait is half a frame period. At 30 frames a second it is 16.67 ms, "
                "the largest single part, and the distance does not touch it."
            ),
            novice=(
                "The wait for the next picture is half the time between pictures. At 30 a "
                "second that is 16.67 thousandths, bigger than any other piece, and moving the "
                "datacentre does nothing to it."
            ),
            expert="T/2 = 16.67 ms at 30 fps; largest term.",
        ),
        L(
            standard=(
                "Raise the host to 60 frames a second, the registry value the RDP page names. "
                "That is 8.33 ms, worth about 556 km of distance. Passing at 30 instead means "
                "bringing the desktop to about 1,089 km, a new region rather than a setting."
            ),
            novice=(
                "Set the desktop to 60 pictures a second, which Microsoft's page says a setting "
                "on the datacentre computer allows. That saves 8.33 thousandths of a second, as "
                "much as moving about 556 km closer. To pass without it, the desktop would have "
                "to move about 111 km nearer, which means another datacentre."
            ),
            expert="fps 60: rtt 43.33 ms. Or d ≤ 1,088.9 km at 30.",
        ),
    ],
    start=LatencyLabInputs().model_dump(by_alias=True),
)

LABS: list[Lab] = [DISTANCE_OR_FRAME_RATE]
LABS_BY_ID: dict[str, Lab] = {lab.id: lab for lab in LABS}

REFERENCE_SOLUTIONS: dict[str, LatencyLabInputs] = {
    DISTANCE_OR_FRAME_RATE.id: LatencyLabInputs(fps=60),
}

GAMING_ATTEMPTS: dict[str, dict[str, LatencyLabInputs]] = {
    DISTANCE_OR_FRAME_RATE.id: {
        "zero frames, an idle host": LatencyLabInputs(fps=0),
        "move only 100 km": LatencyLabInputs(distance_km=1100),
        "a 120 fps host": LatencyLabInputs(fps=120),
        "a faster codec than the estimate": LatencyLabInputs(encode_ms=2),
        "no allowance for slow packets": LatencyLabInputs(jitter_ms=0),
        "a straight cable": LatencyLabInputs(route_factor=1.0),
        "a slower host than the default": LatencyLabInputs(fps=24, distance_km=400),
    },
}


def grade_inputs(lab_id: str, inputs: LatencyLabInputs) -> LabResult:
    """Run the reader's inputs through ``app/latency.py`` and grade them.
    Pure and deterministic; ``KeyError`` for an unknown lab id."""
    return grade(LABS_BY_ID[lab_id], measure(inputs))
