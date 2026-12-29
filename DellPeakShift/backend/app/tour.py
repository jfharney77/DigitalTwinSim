"""Peak Shift's tour: one day at the socket, up to the person who wants to go home."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "plugged-in-and-not-drawing"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A day in the life of a laptop that is plugged in and does not always use it.", standard="Six stops through a day with Peak Shift, from eight in the morning to five the next.", expert="Peak Shift: one duty cycle."),
    beats=[
        beat("a-full-battery", "A battery nobody uses", "A laptop at the socket", ["socket", "laptop", "battery"], dict(
            novice="In the middle is a laptop on an office desk. On the left is the wall socket it is plugged into, and on the right is its battery. The battery is full, and because the cable is always in, it is hardly ever used.",
            standard="A laptop between the wall socket and its own battery. It is plugged in all day, so the battery sits there full and idle.", expert="Notebook on AC, pack idle at 100%."), ms=20_000),
        beat("three-times", "Three times of day", "Three times of day", ["clock", "mains-gate", "battery-gate"], dict(
            novice="The chart on top is the day, hour by hour, and tall columns are dear hours. A setting in the laptop has divided the day into three colours. Two small gates obey it, one in the cable to the wall and one in the lead of the battery.",
            standard="The chart shows the day, with dear hours as tall columns. The setting's three times divide it into orange, yellow and green, and two gates act on them.", expert="Tariff and state chart, with AC and charge gates."), whole=True, ms=22_000),
        beat("a-quiet-morning", "A quiet morning", "One o'clock, and nothing has happened yet", ["day-so-far", "mains-gate", "battery"], dict(
            novice="It is one o'clock, and the orange hours are about to begin. They last until four. After that come the yellow hours, in which the battery is not charged, and they last until ten in the evening. The laptop will stay plugged in the whole time.",
            standard="13:00. The orange hours start now and last until 16:00. The battery may charge again from 22:00. The plug stays in the socket throughout.", expert="13:00: window opens, closes 16:00, charge from 22:00. AC attached."), whole=True, ms=28_000,
             question=question(L, dict(novice="At five o'clock the laptop will have been plugged in all day. How full will its battery be?", standard="At 17:00, after a whole day at the socket, how is the battery?", expert="State of charge at 17:00, AC attached all day?"),
                               [(dict(novice="Full, because the cable was in the whole time", standard="Full", expert="100%"), False),
                                (dict(novice="About half full, because it worked for three hours", standard="About half", expert="About 50%"), True),
                                (dict(novice="Empty, because nothing charged it again", standard="Empty", expert="At the floor"), False)],
                               dict(novice="Three hours at 10 watts are 30 watt-hours, half of what this battery holds. And until ten in the evening nobody puts them back.",
                                    standard="Three hours at 10 W take 30 of its 60 Wh, and charging does not start before 22:00.", expert="30 of 60 Wh out, charge inhibited until 22:00."))),
        beat(SIGNATURE_STEP_ID, "Plugged in, and drawing nothing", "Three hours without the wall", ["socket", "mains-gate", "laptop", "battery", "fleet"], dict(
            novice="It is four o'clock. Look at the left: the plug is in the socket, and nothing comes out of it. The gate is shut. The blue line shows where the current came from for three hours, out of the battery, which has sunk to the middle. At the bottom are the other laptops of the building, all blue as well. "
                   "Together they have taken ten kilowatts off the hours in which electricity is hardest to come by.",
            standard="16:00. The plug is in and the socket gives nothing. For three hours the battery fed the laptop, 30 Wh, a third of the day's work, and it is at 50%. The whole office did the same, and 10 kW were missing from the building's load in the dearest hours.",
            expert="AC attached, 0 W drawn for 3 h. 30 Wh from the pack, SoC 50%, 10 kW shed across 1,000 units."), whole=True, ms=36_000),
        beat("half-a-battery-home", "Someone wants to leave", "Five o'clock, and someone wants to leave", ["battery", "battery-gate", "person"], dict(
            novice="At five the owner of the laptop packs it up. The wall has been feeding it again for an hour, but the second gate is still shut, and the battery stands at half. The building had the benefit, and this person has the train ride.",
            standard="17:00. The mains is back, but charging waits until 22:00. Whoever leaves now has 50% after a day at the socket, for a benefit that belongs to somebody else.", expert="17:00: AC on, charge inhibited, 50% out the door."), whole=True, ms=24_000),
        beat("two-sums", "Two sums side by side", "Five in the morning, full again, and the bill", ["battery", "saved", "wear"], dict(
            novice="By morning the battery is full again. Compare the two boxes at the bottom. A thousand laptops together saved less than four and a half dollars. And each battery will have gone through 125 extra charges by the end of a year. Unless the company pays extra for its busiest quarter of an hour, that is a poor "
                   "trade. On the first page you can set the hours and the lowest level yourself.",
            standard="Full again at 05:00, for 34 Wh from the wall. The office saved under $4.50 that day, and each battery takes on 125 extra charges a year. That is worth it only if the peak itself has a price. Try your own window and lowest level under the map on the first page.",
            expert="34 Wh in for 30 out. Under $4.50 a day per 1,000 against 125 cycles a year each. Needs a demand charge."), whole=True, ms=28_000),
    ],
)
