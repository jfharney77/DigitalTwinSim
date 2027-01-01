"""The tour: up to the call that is quiet for the caller and loud for the room, and the door that settles it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-guard-two-doors"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one phone call in a shared office, to find out who is listening.",
            standard="Seven stops through one call: the way that has a guard, the way that has none, and what helps.", expert="SB725: uplink AINC against radiated speech."),
    beats=[
        beat("the-room", "Twelve colleagues", "A desk in an open office", ["near", "neighbors", "middle", "far"], dict(
            novice="The four boxes at the bottom are one large office, cut into strips. The nearer a strip, the nearer the desks in it are to yours. Each square is a colleague. There are twelve.",
            standard="The lower row is the open office, sorted by distance from your desk. Twelve squares, twelve colleagues.", expert="12 listeners by distance band."), ms=20_000),
        beat("two-ways", "Two ways for the sound", "One way into the call, two ways out of it", ["program", "caller", "desk", "door"], dict(
            novice="Sound leaves your desk in two ways. Along the top it goes through the microphone to the caller, and a program can stand there like a guard. Along the bottom it goes through the air to your "
                   "colleagues. There is only distance to weaken it.",
            standard="The upper way runs through the microphone, and a program can sort what passes. The lower way is air. Speech loses about 5 dB there with each doubling of the distance.",
            expert="Stream path, filterable. Air path, D2,S about 5.1 dB."), whole=True),
        beat("a-headset", "First, a headset", "A plain headset", ["caller", "radio", "near", "neighbors"], dict(
            novice="With a simple headset the caller hears your radio. In the room, four blue squares can hear you, and they have to guess what the caller says. Now the headset comes off and the soundbar goes under the monitor.",
            standard="With a plain headset the caller gets the radio, and four colleagues get your half of the call. Next the bar replaces the headset.", expert="Baseline: noisy uplink, 4 near-end listeners."),
             whole=True, ms=24_000,
             question=question(L, dict(novice="You switch to the soundbar, and the caller says how wonderfully quiet it is at your place. What does that tell you about your colleagues?",
                                       standard="With the bar the caller finds it wonderfully quiet at your end. What does that say about your colleagues?", expert="Far end reports a clean uplink. Inference about the room?"),
                               [(dict(novice="That they can't hear the call either", standard="They hear nothing of it", expert="Room is quiet too"), False),
                                (dict(novice="That they have stopped typing", standard="They are not typing", expert="No ambient noise"), False),
                                (dict(novice="Nothing at all", standard="Nothing", expert="None"), True)],
                               dict(novice="The caller only knows what the program lets through. What the room hears goes another way, and nobody at the other end can tell.",
                                    standard="The caller hears the program's work. The room hears the loudspeaker, which the program doesn't touch.", expert="Different path, no information."))),
        beat(SIGNATURE_STEP_ID, "One guard, two doors", "The soundbar on the monitor", ["program", "caller", "desk", "near", "neighbors"], dict(
            novice="Follow the orange line at the top. The radio gets as far as the program and no further. That is the guard at the first door. Now look below. Both voices leave your desk and go into the room, and no guard "
                   "stands there. Four squares have turned from blue to orange. Yesterday they heard one half of the call. Today they hear all of it. The caller has lost a radio, and four colleagues have gained a caller.",
            standard="At the top the radio stops at the program, and the caller hears only you. Below, the loudspeaker goes out into the room as loudly as you do and carries about 7.6 m. The four colleagues who heard you "
                     "yesterday now follow both sides. One door has a guard, and the other has none.",
            expert="Uplink clean; far-end speech radiated at 65 dB / 0.5 m. 4 of 12 above 45 dB on both sides."), whole=True, ms=42_000),
        beat("turned-up", "A little louder", "The caller speaks softly", ["speaker", "middle"], dict(
            novice="The caller has a soft voice, so you press the plus key a few times. That little bit more carries more than twice as far. Eight colleagues now hear the caller.",
            standard="Six decibels more take the caller's voice from about 7.6 m to 17. Four more colleagues hear it, without hearing you.", expert="+6 dB: 7.6 m to 17 m."), whole=True, ms=24_000),
        beat("turned-down", "What helps for nothing", "Turned down, and the chair moved closer", ["speaker", "near", "neighbors"], dict(
            novice="Moving the chair costs nothing. Sit twice as close, and the bar can be turned down without your missing a word. Two colleagues still hear everything.",
            standard="At half the distance the bar can be 6 dB lower. Two colleagues still follow both sides, so this helps and does not cure.", expert="Halve the distance, drop 6 dB: 2 of 12 remain."), whole=True, ms=20_000),
        beat("a-door", "The second guard is a door", "A room with a door", ["door", "near", "neighbors", "middle", "far"], dict(
            novice="The second way needs a guard of its own, and that is a door. In a small room the bar is a pleasure for you and trouble for nobody. If you have no such room, wear a headset.",
            standard="Behind a shut door nobody can follow a word, at any volume you would choose. The bar is a good buy for somebody with a room. In an open office a headset is kinder.", expert="35 dB of partition, 0 of 12. No room: use a headset."),
             whole=True, ms=28_000),
    ],
)
