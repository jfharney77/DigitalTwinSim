"""The warm-hours tour: up to the day on which the year is too warm and no hour was."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "no-hour-was-forbidden"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one hot summer, to see how a server keeps count of what it has breathed.",
            standard="Seven stops through a server's book of warm hours, up to the day on which its yearly allowance is gone.", expert="iDRAC inlet history: a rolling allowance and its four events."),
    beats=[
        beat("the-air-it-breathes", "The air a server breathes", "A server breathes the room", ["cooler", "street", "inlet"], dict(
            novice="On the left, two ways to give a server cool air: a machine that costs money, or the air from outside, which costs none. Next to them is the thermometer at the server's front.",
            standard="Air reaches the server from a cooling machine or straight from outside, and a sensor at the front measures it.", expert="Mechanical or free air, one inlet sensor."), ms=20_000),
        beat("two-lines", "Two lines, two bars", "Two lines and two allowances", ["inlet", "warm-glass", "hot-glass"], dict(
            novice="Above 42 degrees every hour is counted. In a year 876 of them are allowed. Above 47 degrees only 88 are. The bars on the right fill up as the hours are used.",
            standard="Above 42 °C 876 hours a year are allowed, and above 47 °C 88. The chip writes a warning at eight tenths of either.", expert="10% above 42 °C, 1% above 47 °C, warnings at 80%."), whole=True, ms=23_000),
        beat("june-is-over", "A hot June, and nothing happens", "The machine is off, and June is over", ["street", "warm-glass", "year"], dict(
            novice="The machine is off, and June was hot. The first yellow squares are in the calendar, 500 hours of them. The server runs as if nothing had happened.",
            standard="Outside air has cost 500 hours of the allowance in one month. The server shows no sign of it.", expert="500 h gone, no event."), whole=True),
        beat("the-701st-hour", "The 701st hour", "A warning is written", ["idrac", "warm-glass"], dict(
            novice="At the end of July the chip speaks for the first time. Eight tenths are used. The hour that set it off was no warmer than the one before.",
            standard="At 701 hours the chip writes a warning. It is the sum that counts, and the last hour was like the others.", expert="8% crossed: warning."), whole=True),
        beat("over-the-second-line", "Over the second line", "A heat wave", ["inlet", "hot-glass", "warm-glass"], dict(
            novice="In August it gets really hot for some afternoons. These hours go into both bars. The small one is almost half full after 40 of them.",
            standard="40 hours above 47 °C count twice, once for each allowance. The small bar fills ten times as fast as the large one.", expert="Upper-band hours accrue in both bands."), whole=True, ms=24_000,
             question=question(L, dict(novice="Think of another server. It breathed air of 43 degrees for 20 hours last August, and nothing else happened that year. What does its chip write?",
                                       standard="Another server spent 20 hours at 43 °C last August, and the rest of the year was cool. What does the chip report?", expert="20 h at 43 °C in 12 months, nothing else: which event?"),
                               [(dict(novice="A critical message, because 43 is above the line", standard="A critical event", expert="Critical"), False),
                                (dict(novice="Nothing, because 20 hours are far below 701", standard="Nothing, 20 hours are far below 701", expert="None: 0.2%"), True),
                                (dict(novice="That the server has been damaged", standard="That the server was damaged", expert="A hardware fault"), False)],
                               dict(novice="A single warm day is allowed. The chip only speaks when the hours of a whole year add up to eight tenths of what is allowed.",
                                    standard="The chip judges the sum of twelve months. 20 of 876 hours is nothing to report.", expert="Events trigger on accumulated share, never on one reading."))),
        beat(SIGNATURE_STEP_ID, "No single hour was forbidden", "The allowance is used up", ["year", "idrac", "warm-glass", "hot-glass"], dict(
            novice="It is September, and the large bar is full. The chip calls it critical. Go back through the summer and look for the mistake. There is none. Every hour was allowed. The server hasn't stopped and nothing is broken. It has "
                   "had more warmth in one year than it was meant to have.",
            standard="Hour 876 brings the critical event. No hour of this summer broke a rule, and together they do. The server runs on. The message comes when the warmth has already been taken in and nothing can take it back.",
            expert="10.0%: critical. Every sample was in range; the integral wasn't. No action beyond the event."), whole=True, ms=36_000),
        beat("wait-for-june", "Waiting is the only cure", "The only cure is time", ["cooler", "warm-glass", "hot-glass"], dict(
            novice="Now the machine has to run after all. Only when last June is more than a year ago do its hours leave the bar. The hot days of August stay in the small one. So the time to act was the warning in July.",
            standard="An hour leaves the count only when it is a year old. Until then the hall pays for cold air. That makes the warning at 8% the message that matters.", expert="Rolling window: relief after 12 months. Act on 8%, not on 10%."), whole=True, ms=26_000),
    ],
)
