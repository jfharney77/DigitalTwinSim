"""The headset's tour: two good qualities that hide the telephone together, and the way round them."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "one-door"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a headset for games, to find out why you miss calls with it and how you can stop missing them.",
            standard="Seven stops through a headset with two radios and one door.", expert="Single active source plus ANC: where the calls go."),
    beats=[
        beat("two-radios", "A headset between two things", "A headset with two radios", ["source", "fast-radio", "blue-radio", "phone"], dict(
            novice="On the left is the machine with the game. On the right is a telephone. Between them is a headset with a radio for each. The bottom row shows twenty sounds that matter in one evening, seventeen in the game and three calls.",
            standard="The game is on the left and the telephone on the right. The headset between them has a radio for each. The bottom row counts the evening's twenty sounds.", expert="Host left, phone right, two radios."), ms=22_000),
        beat("the-door", "One door behind them", "One door behind both", ["door", "fast-radio", "blue-radio"], dict(
            novice="Behind the two radios is something that works like one door. When it is open to the left, it is shut to the right. You turn it with a button on the ear cup.",
            standard="Only one radio is used at a time. A button on the right ear cup changes over.", expert="Exclusive source select."), ms=18_000),
        beat("buzz", "The buzz comes through the cushions", "The telephone buzzes on the table", ["phone", "table", "quiet", "ears"], dict(
            novice="The headset plays the game. The telephone has no way in by radio, but it lies on the table and buzzes. That low hum comes through the cushions, and you look up. All twenty sounds are heard.",
            standard="With the dongle on, the telephone has no radio path. Its buzzing on the table still comes through the cushions, by the twin's assumption.", expert="Acoustic leak covers the closed Bluetooth path."), whole=True),
        beat("silence", "Now the noise goes", "Noise cancelling is turned on", ["quiet", "table", "phone", "count"], dict(
            novice="The fan is annoying, so noise cancelling is turned on. It takes away low sounds, and the buzz is a low sound. Three squares at the bottom are orange: three calls that you didn't hear, and don't know about.",
            standard="Noise cancelling removes the fan and, with it, the buzz. Three calls are missed. Each quality is good by itself, and together they hide the telephone.", expert="ANC closes the acoustic path too."), whole=True, ms=24_000),
        beat("one-call", "Turning the door is no help", "The door is turned for one call", ["door", "blue-radio", "count"], dict(
            novice="You can turn the door to the telephone for a call you expect. You hear that call, and the game is silent meanwhile. Four of its sounds are lost, and the two calls you didn't expect are lost as well. That makes six.",
            standard="Turning to Bluetooth for one call wins that call and loses four sounds of the game. The two unexpected calls are still missed. Six in all.", expert="Switching: six missed, worse than three."), whole=True, ms=24_000,
             question=question(L, dict(novice="Noise cancelling stays on, and the door opens to one side only. How can you still hear the game and all three calls?",
                                       standard="Noise cancelling stays on and one radio is used at a time. How do all calls and the whole game get through?", expert="One active source, ANC on: how do both arrive?"),
                               [(dict(novice="Turn the telephone's buzzing up as far as it goes", standard="A stronger buzz", expert="Stronger vibration"), False),
                                (dict(novice="Connect the telephone to the PC, so that calls come out of the PC like the game does", standard="Connect the telephone to the PC", expert="Phone to PC, one mixed stream"), True),
                                (dict(novice="Pair the telephone with the headset and leave the door open to the PC", standard="Pair it with the headset as well", expert="Pair both, stay on 2.4 GHz"), False)],
                               dict(novice="If calls come out of the PC, they arrive on the side the door is open to. Pairing alone doesn't help, because the Bluetooth radio is off while the game plays.",
                                    standard="Only what arrives on the open side is heard. The PC can send both. A paired telephone still stands before a shut door.", expert="Mix at the host. The idle radio stays idle."))),
        beat(SIGNATURE_STEP_ID, "Everything through one door", "The telephone is connected to the PC", ["phone", "link", "source", "door", "count"], dict(
            novice="Follow the blue line. The telephone is connected to the PC now, along the top. A call goes into the PC, is mixed with the game there, and comes to the headset through the dongle. Nothing about the headset has changed. The door is "
                   "still open to one side only, and noise cancelling is still on. But everything you want to hear stands on the open side, and no square is orange.",
            standard="The telephone is connected to the PC along the top. Call and game are mixed there and arrive together by the dongle. The headset still listens to one side, noise cancelling is on, and all twenty sounds are heard.",
            expert="Phone, PC, dongle, headset: one active source carries both, ANC irrelevant."), whole=True, ms=36_000),
        beat("no-pc", "Where the way round ends", "The same evening at a console", ["source", "link", "phone", "count"], dict(
            novice="At a game console there is no such program, so three calls are missed again. Whoever plays there and has to be reachable needs a headset that keeps both radios on. Those exist. Try your own evening under the map on the first page.",
            standard="A console has no such program, and the three calls are missed again. A player there who must be reachable needs a headset with both radios on at once.", expert="Console: no host mixing. Buy dual-active instead."), whole=True, ms=24_000),
    ],
)
