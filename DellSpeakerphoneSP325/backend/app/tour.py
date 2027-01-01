"""The SP325's tour: two people who aren't heard, a change of seats, and what a battery has to do with it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import SEATS, simulate
from .leveling import L

SIGNATURE_STEP_ID = "change-seats"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short visit to a meeting room, to find out why two people at the table always seem to mumble.", standard="Seven stops at a table for ten, where 75 cm of cable decide who is heard.",
            expert="SP325: tether against pickup range."),
    beats=[
        beat("the-table", "A table from above", "A table for ten, seen from above", ["table"], dict(
            novice="You are looking down on a long table with ten chairs. The door is on the left. In ten minutes a meeting starts, and some of the people in it are in another town.",
            standard="A table for ten, 4.6 m long and drawn to scale along its length. Part of the meeting is elsewhere and listens in.", expert="10 seats, 4.6 m, remote party."), ms=20_000),
        beat("one-plug", "One plug, and no battery", "One plug, and it is on", ["laptop-end", "disc-end", "power"], dict(
            novice="The laptop is opened by the door, and the speakerphone is plugged in. It gets its power through the cable, so it is ready every time. The cable is 75 centimeters long. That is about as long as your arm.",
            standard="The speakerphone runs on power from the laptop. Its cable is 75 cm, and part of that is used up to get from the laptop to the middle line of the table.", expert="Bus power, 0.75 m, 0.69 m of it along the table."), whole=True, ms=22_000),
        beat("two-who-mumble", "Two people who seem to mumble", "The laptop sits at the end", [*SEATS, "disc-end"], dict(
            novice="The meeting begins. Look at the colors. Green chairs are near the speakerphone, blue ones further away. The two orange ones are 3 meters away, and it hears up to 2.5. In the room everything sounds fine. Only the people "
                   "on the line can't make out what those two say.",
            standard="Six seats near, two at a distance, and two at 3.0 m, beyond the 2.5 m that the device hears. The people in the room don't notice.", expert="6 near, 2 far, 2 lost at 3.0 m."), whole=True, ms=28_000,
             question=question(L, dict(novice="The two at the far end are hard to hear. What helps at once?", standard="The two at the far end can't be heard. What helps at once?", expert="Quickest fix for seats 5 and 10?"),
                               [(dict(novice="Turning up the volume", standard="A higher volume", expert="More gain"), False),
                                (dict(novice="Putting the laptop at the middle chair", standard="Moving the laptop to the middle seat", expert="Laptop to seat 3"), True),
                                (dict(novice="Charging the speakerphone", standard="A full battery in the speakerphone", expert="Recharge"), False)],
                               dict(novice="The speakerphone hangs on the laptop. If the laptop moves, it moves as well. There is nothing to charge, and the volume only changes what the room hears.",
                                    standard="The device goes where the laptop goes. The volume keys change the loudspeaker and not the microphones, and there is no battery.", expert="Disc follows the laptop. Volume is output only, no battery."))),
        beat(SIGNATURE_STEP_ID, "Two people change seats", "Two people change seats", [*SEATS, "laptop-mid", "disc-mid"], dict(
            novice="The person with the laptop swaps places with somebody in the middle, and the speakerphone comes along on its cable. No chair is orange now. The furthest head is 2 meters away. Nobody bought anything, and nobody turned any knob. It was "
                   "never the speakerphone that was too weak. It was lying in the wrong place, because the laptop was.",
            standard="From the middle seat the cable reaches the middle of the table, and the furthest head is 1.97 m away. All ten are within reach. Moving the laptop by one chair would already have done it.",
            expert="Laptop centered: max 1.97 m, 10 of 10. One seat over already gives 2.17 m."), whole=True, ms=36_000),
        beat("no-cable", "Without a cable", "The wireless one doesn't care", ["disc-mid", "power", "laptop-end"], dict(
            novice="There is a dearer one without a cable. It lies in the middle, and the laptop stays by the door. That is just as good, today.", standard="A wireless model lies in the middle whatever the laptop does. The picture is the same, as long as its battery lasts.",
            expert="Wireless: same coverage, seat independent."), whole=True, ms=18_000),
        beat("nobody-charged-it", "The other kind of trouble", "Nobody charged it", [*SEATS, "power"], dict(
            novice="On Thursday it is empty. It lies in the best place on the table, and nobody hears anybody.", standard="An empty battery puts all ten seats out of reach at once.", expert="Flat: 0 of 10."), whole=True, ms=16_000),
        beat("every-day-the-same", "Every day the same, and every day the same request", "The cable again, any day of the week", ["laptop-mid", "disc-mid", "power"], dict(
            novice="The one with the cable works on any day. In return it asks somebody to sit in the middle, every time. And at a very long table that isn't enough either. Try longer tables under the map on the first page.",
            standard="The wired model is as good as the wireless one on its best day, and it is so every day. It costs a rule about who sits where. From seven seats a side on, the rule no longer helps.",
            expert="Daily parity with a charged wireless unit, at the cost of a fixed seat. Breaks at 7 a side."), whole=True, ms=24_000),
    ],
)
