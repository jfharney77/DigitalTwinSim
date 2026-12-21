"""Pure engine for the Dell Pro Premium Wireless ANC Headset (WL7024) twin.

``simulate()`` returns the deterministic trace of one working day on one
charge: off the dock at 08:00 with a full pack, music, a call, focus music,
lunch, two more calls, fifteen minutes on the dock and an hour of listening
on the way home. Same purity rule as every twin in this repo: no FastAPI, no
IO, no timers, no randomness. The frontend owns the playback clock.

The day is a list of stretches run through the ledger in ``battery.py``, so
the numbers are computed, not typed in. On every step

    supplied_mah == charge_mah + listen_mah + talk_mah

and ``ledger_gap_mah``, the charge counted step by step minus the charge the
hours in each mode account for, is 0. ``tests/test_engine.py`` recomputes
each term from Dell's figures typed out a second time.

Whose numbers. The 750 mAh, the four run times, the 15-minute fast charge
and its 12 hours are Dell's (``sources.json``). The currents are Dell's
capacity over Dell's hours. The day itself, a fast charge applied at a flat
rate, and a headset that draws nothing while it is off are the twin's
(``battery.ESTIMATES``), and every surface that shows a result says so.
"""

from __future__ import annotations

from . import battery
from .leveling import L
from .models import (
    CostRow,
    DayRow,
    DayState,
    Estimate,
    Figure,
    Ledger,
    LineRow,
    ModeRow,
    PlanResponse,
    QuickChargeRow,
)

P = battery.PUBLISHED

#: The blocks that draw from the pack. The grouping is the twin's block
#: diagram, not Dell's power budget. The busy light is last: every one of
#: Dell's run times is measured with it off, so the trace never lights it.
LOADS_LISTENING = ["controller", "speakers"]
LOADS_ALL = ["controller", "speakers", "anc", "mics", "busy-light"]

START_MIN = 8 * 60  # 08:00


def _day() -> list[dict]:
    """The day as stretches with their prose.

    ``activity`` is what the headset does for ``minutes``; ``anc`` is the
    noise-cancelling setting. The first entry is the moment the day starts.
    """
    return [
        dict(
            phase="undocked", activity="start", anc=True, minutes=0,
            label="08:00, off the dock: 750 mAh and Dell's four run times",
            description=L(
                novice=(
                    "The day starts as the headset is lifted off its "
                    "charging dock with a full battery. Dell gives the "
                    "battery's size as 750 mAh, a measure of how much "
                    "electric charge it holds. Dell also gives four run "
                    "times for a full charge: up to 80 hours of listening "
                    "and 28 hours of calls with noise cancelling off, and "
                    "60 hours of listening and 26 hours of calls with it "
                    "on. All four come out of the same battery, so each "
                    "one tells you how fast that kind of use drains it. "
                    "Divide 750 by the hours and you get about 9.4, 26.8, "
                    "12.5 and 28.8 milliamps. Nothing has been used yet. "
                    "The counter to watch is the ledger gap: the twin "
                    "counts the charge two ways all day, and the "
                    "difference between the two counts should stay at zero."
                ),
                plain=(
                    "08:00. The headset comes off the dock with a full "
                    "750 mAh pack. Dell gives four run times: listening "
                    "up to 80 h and talk 28 h with ANC off, listening 60 h "
                    "and talk 26 h with ANC on. One pack, four rates of "
                    "drain: 750 divided by the hours is about 9.4, 26.8, "
                    "12.5 and 28.8 mA. The hours are Dell's and the "
                    "division is the twin's. The ledger gap starts at 0 "
                    "and should stay there."
                ),
                standard=(
                    "At 08:00 the headset leaves the dock with its rated "
                    "750 mAh. Dell publishes four run times for that pack: "
                    "listening up to 80 hours and talk 28 hours with ANC "
                    "off, listening 60 hours and talk 26 hours with ANC "
                    "on, all with the busy light off. They are one pack at "
                    "four average currents, capacity over hours: about "
                    "9.4, 26.8, 12.5 and 28.8 mA. The hours and the "
                    "capacity are Dell's; the currents are those figures "
                    "divided. The ledger gap, the charge counted step by "
                    "step against the charge the hours account for, is 0."
                ),
                technical=(
                    "08:00, 750 mAh (Dell). Dell's run times, busy light "
                    "off: listening 80 h / 60 h and talk 28 h / 26 h, ANC "
                    "off / on. Mean currents, derived: 9.4 / 12.5 mA and "
                    "26.8 / 28.8 mA. Ledger gap 0."
                ),
                expert="750 mAh. 80/60 h listen, 28/26 h talk: 9.4/12.5, 26.8/28.8 mA. Gap 0.",
            ),
            cost=2,
        ),
        dict(
            phase="morning-music", activity="listen", anc=True, minutes=60,
            label="An hour of music with ANC on: 12.5 mAh",
            description=L(
                novice=(
                    "The first hour is music with noise cancelling on. "
                    "Dell says a full battery lasts 60 hours like this, so "
                    "one hour takes one sixtieth of 750, which is 12.5 "
                    "mAh. With noise cancelling off Dell says 80 hours, "
                    "which works out to about 9.4 mAh for the same hour. "
                    "The difference, about 3.1 mAh an hour, is what the "
                    "noise cancelling costs: the small microphones that "
                    "listen to the room and the electronics that play the "
                    "opposite sound into your ears. It is a modest cost. "
                    "After this hour the battery holds 737.5 of its 750."
                ),
                plain=(
                    "One hour of music with ANC on. Dell's 60 hours means "
                    "12.5 mA, so the hour takes 12.5 mAh and leaves 737.5. "
                    "With ANC off Dell says 80 hours, about 9.4 mA. The "
                    "difference, about 3.1 mA, is what noise cancelling "
                    "costs while listening."
                ),
                standard=(
                    "An hour of music with ANC on. Dell's 60 hours puts "
                    "this mode at 12.5 mA, so the hour takes 12.5 mAh and "
                    "the pack holds 737.5. The same hour with ANC off "
                    "would take about 9.4 mAh, from Dell's 80 hours. The "
                    "3.1 mA between them is the price of noise cancelling "
                    "while listening: two of Dell's figures divided and "
                    "subtracted, with nothing assumed."
                ),
                technical=(
                    "1 h listening, ANC on: 750/60 = 12.5 mA, 12.5 mAh, "
                    "737.5 left. ANC off would be 750/80 = 9.375 mA. ANC "
                    "while listening: 3.125 mA (derived)."
                ),
                expert="1 h listen, ANC on: 12.5 mAh. ANC = 12.5 - 9.375 = 3.125 mA.",
            ),
            cost=2,
        ),
        dict(
            phase="first-call", activity="talk", anc=True, minutes=60,
            label="A one-hour call takes 28.8 mAh where music took 12.5",
            description=L(
                novice=(
                    "At nine o'clock a call starts and lasts an hour. "
                    "Nothing about the battery has changed, but the "
                    "headset is now doing more. It is sending your voice "
                    "as well as receiving sound, its microphones are "
                    "working, and it is cleaning the noise out of what "
                    "they pick up. Dell says a full battery lasts 26 "
                    "hours of calls with noise cancelling on, so this "
                    "hour takes 750 divided by 26, about 28.8 mAh. The "
                    "hour of music before it took 12.5. So the call costs "
                    "about 16 mAh more for the same hour, more than "
                    "twice as much, and about five times what noise "
                    "cancelling added. That is why Dell can say 80 hours "
                    "and 26 hours about one battery: the long figure is "
                    "quiet listening and the short one is a call. How the "
                    "extra divides between the radio, the microphones and "
                    "the processing is not published. The battery now "
                    "holds about 708.7 mAh, and the ledger gap is still "
                    "zero."
                ),
                plain=(
                    "A one-hour call with ANC on. Dell's 26 hours of talk "
                    "means about 28.8 mA, so the hour takes 28.8 mAh "
                    "where the hour of music took 12.5. The call costs "
                    "about 16 mA more than music, and noise cancelling "
                    "cost about 3. The same battery lasts 80 hours or 26 "
                    "depending on which of these it is doing. Dell does "
                    "not say how the extra splits between radio, "
                    "microphones and processing. 708.7 mAh left; ledger "
                    "gap 0."
                ),
                standard=(
                    "The 09:00 call runs an hour with ANC on. Dell's 26 "
                    "hours of talk is 28.8 mA, so the hour takes 28.8 mAh "
                    "against 12.5 for the hour of music before it: about "
                    "16 mA more for being on a call, and about 17 with "
                    "ANC off (26.8 against 9.4). Noise cancelling added "
                    "about 3. Dell's 80 hours and 26 hours describe one "
                    "pack; the 54 hours between them are spent on the "
                    "call, which means the uplink, the seven microphones "
                    "and the noise reduction on your voice. Dell does not "
                    "publish how the draw divides between them, and the "
                    "twin does not guess. The pack holds 708.7 mAh and "
                    "the ledger gap is 0."
                ),
                technical=(
                    "1 h talk, ANC on: 750/26 = 28.85 mA, 28.8 mAh, 708.7 "
                    "left. Call over listening: 16.3 mA with ANC on, 17.4 "
                    "mA with ANC off; ANC while listening 3.1 mA. Split "
                    "between uplink, microphones and DSP not published. "
                    "Ledger gap 0."
                ),
                expert="1 h talk, ANC on: 28.85 mAh vs 12.5 listening. Call = +16.3 mA; ANC = +3.1. Gap 0.",
            ),
            cost=4,
        ),
        dict(
            phase="focus", activity="listen", anc=True, minutes=120,
            label="Two hours of focus music: 25 mAh",
            description=L(
                novice=(
                    "From ten until noon the headset plays music with "
                    "noise cancelling on while its wearer concentrates. "
                    "Two hours at 12.5 mAh an hour is 25 mAh. Notice that "
                    "two hours of music cost less than the single hour on "
                    "the call did. The battery holds about 683.7 mAh. "
                    "Four hours into the day it has used less than a "
                    "tenth of its charge."
                ),
                plain=(
                    "Two hours of music with ANC on, 10:00 to 12:00. At "
                    "12.5 mA that is 25 mAh, less than the one-hour call "
                    "took. 683.7 mAh left, about 91 % after four hours "
                    "worn."
                ),
                standard=(
                    "Two hours of focus music with ANC on take 25 mAh at "
                    "Dell's 12.5 mA, less than the hour's call. At noon "
                    "the pack holds 683.7 mAh: four hours worn, 66.3 mAh "
                    "used, 28.8 of it in the single hour on the call."
                ),
                technical=(
                    "2 h listening, ANC on: 25 mAh. 683.7 mAh left; 66.3 "
                    "used in 4 h, 28.8 of it the call."
                ),
                expert="2 h listen: 25 mAh. 683.7 left, 66.3 used.",
            ),
            cost=1,
        ),
        dict(
            phase="lunch", activity="off", anc=False, minutes=60,
            label="Lunch: switched off, and the ledger does not move",
            description=L(
                novice=(
                    "At lunch the headset is switched off and left on the "
                    "desk, not on its dock. The twin counts no charge "
                    "used for this hour. That is an assumption of the "
                    "twin's: every battery loses a little charge just "
                    "sitting, and a headset that is off may still draw a "
                    "trickle, but Dell publishes no figure for either, so "
                    "the twin leaves them out and says so. The battery "
                    "still holds about 683.7 mAh."
                ),
                plain=(
                    "Lunch, 12:00 to 13:00. The headset is off and not on "
                    "the dock. The twin counts no draw for the hour. Dell "
                    "publishes no standby or self-discharge figure, so "
                    "treating off as zero is the twin's assumption. "
                    "683.7 mAh left."
                ),
                standard=(
                    "From 12:00 to 13:00 the headset is switched off, "
                    "away from the dock. The trace counts no draw: Dell "
                    "publishes no standby or self-discharge figure, and "
                    "zero while off is the twin's assumption, listed with "
                    "its other estimates. The pack stays at 683.7 mAh."
                ),
                technical=(
                    "1 h off, undocked. Draw taken as 0 (assumed; standby "
                    "and self-discharge not published). 683.7 mAh."
                ),
                expert="1 h off: 0 mAh (assumed). 683.7.",
            ),
            cost=1,
        ),
        dict(
            phase="afternoon-call", activity="talk", anc=True, minutes=90,
            label="A ninety-minute call: 43.3 mAh",
            description=L(
                novice=(
                    "The afternoon starts with a call of an hour and a "
                    "half, noise cancelling on. At about 28.8 mAh an hour "
                    "that is 43.3 mAh. Here is a detail worth knowing. "
                    "Dell's figures say noise cancelling costs about 3.1 "
                    "mA while listening but only about 2.1 mA on a call "
                    "(28.8 against 26.8). It would be easy to conclude "
                    "that noise cancelling is cheaper on calls. The twin "
                    "does not say that. Dell's run times are whole hours, "
                    "and a figure given as 26 hours could be anything "
                    "from 25 and a half to 26 and a half. Allowing for "
                    "that, the cost on calls could be anywhere from about "
                    "1.0 to 3.1 mA, which overlaps the listening figure. "
                    "So the two are consistent within rounding. The "
                    "battery holds about 640.4 mAh."
                ),
                plain=(
                    "A 90-minute call with ANC on, 13:00 to 14:30: 43.3 "
                    "mAh at 28.8 mA. Dell's talk times put ANC at about "
                    "2.1 mA on a call, against 3.1 mA while listening. "
                    "The twin does not claim ANC is cheaper on calls: "
                    "Dell's hours are whole numbers, and if each is "
                    "rounded to the nearest hour the cost on calls lies "
                    "between about 1.0 and 3.1 mA. The two figures agree "
                    "within rounding. 640.4 mAh left."
                ),
                standard=(
                    "A ninety-minute call with ANC on takes 43.3 mAh and "
                    "leaves 640.4. Dell's two talk times, 28 and 26 "
                    "hours, put ANC at 2.1 mA during a call, where the "
                    "listening times put it at 3.1. The twin does not "
                    "read that as ANC being cheaper on calls. The run "
                    "times are whole hours; read as rounded to the "
                    "nearest hour, which is the twin's reading, the cost "
                    "during a call lies between about 1.0 and 3.1 mA and "
                    "while listening between about 3.0 and 3.3. The two "
                    "ranges overlap, so the figures are consistent within "
                    "rounding."
                ),
                technical=(
                    "1.5 h talk, ANC on: 43.3 mAh, 640.4 left. ANC during "
                    "talk 2.06 mA (750/26 - 750/28) vs 3.13 listening. "
                    "With hours rounded to the nearest (assumed): talk "
                    "1.03 to 3.10 mA, listening 2.96 to 3.29. Ranges "
                    "overlap: consistent within rounding."
                ),
                expert="1.5 h talk: 43.3 mAh. ANC on calls 2.06 mA, range 1.03-3.10; listening 2.96-3.29. Overlap.",
            ),
            cost=2,
        ),
        dict(
            phase="between-calls", activity="listen", anc=True, minutes=30,
            label="Half an hour of music between calls: 6.25 mAh",
            description=L(
                novice=(
                    "Between the two afternoon calls there is half an "
                    "hour of music with noise cancelling on. Half of 12.5 "
                    "is 6.25 mAh. The battery holds about 634.1 mAh. The "
                    "two counts of the charge still agree, so the ledger "
                    "gap is zero."
                ),
                plain=(
                    "Thirty minutes of music with ANC on, 14:30 to 15:00: "
                    "6.25 mAh. 634.1 mAh left. Ledger gap 0."
                ),
                standard=(
                    "Half an hour of music with ANC on between the calls "
                    "takes 6.25 mAh. The pack holds 634.1 mAh and the "
                    "ledger gap is 0."
                ),
                technical="0.5 h listening, ANC on: 6.25 mAh. 634.1 mAh left. Gap 0.",
                expert="0.5 h listen: 6.25 mAh. 634.1.",
            ),
            cost=1,
        ),
        dict(
            phase="second-call", activity="talk", anc=True, minutes=90,
            label="A second ninety-minute call: 43.3 mAh more",
            description=L(
                novice=(
                    "The second afternoon call is another hour and a "
                    "half, and takes another 43.3 mAh. That makes four "
                    "hours of calls today. Together they have used about "
                    "115.4 mAh. The three and a half hours of music so "
                    "far have used 43.75. The battery holds about 590.9 "
                    "mAh."
                ),
                plain=(
                    "Another 90-minute call with ANC on, 15:00 to 16:30: "
                    "43.3 mAh. Four hours of calls today have taken 115.4 "
                    "mAh; three and a half hours of music, 43.75. 590.9 "
                    "mAh left."
                ),
                standard=(
                    "The second ninety-minute call takes another 43.3 "
                    "mAh. The day's four hours of calls have now used "
                    "115.4 mAh and its three and a half hours of music "
                    "43.75. The pack holds 590.9 mAh."
                ),
                technical=(
                    "1.5 h talk, ANC on: 43.3 mAh. Talk 4 h, 115.4 mAh; "
                    "listening 3.5 h, 43.75 mAh. 590.9 left."
                ),
                expert="1.5 h talk: 43.3 mAh. Talk 115.4, listen 43.75. 590.9.",
            ),
            cost=1,
        ),
        dict(
            phase="wrap-up", activity="listen", anc=True, minutes=30,
            label="17:00, eight hours worn: 165.4 mAh used",
            description=L(
                novice=(
                    "The last half hour of the working day is music "
                    "again. At five o'clock the headset has been worn for "
                    "eight hours, four on calls and four on music, all "
                    "with noise cancelling on. The day has used about "
                    "165.4 mAh, a little over a fifth of the battery. "
                    "Seven tenths of that went on the calls, though they "
                    "were only half the hours. At this rate a full charge "
                    "lasts about four and a half working days. The day "
                    "itself is the twin's invention, so the four and a "
                    "half days is an estimate: the currents are Dell's "
                    "figures divided, and the hours are assumed. The "
                    "battery holds about 584.6 mAh."
                ),
                plain=(
                    "17:00. Eight hours worn: four of calls and four of "
                    "music, ANC on. Used: 165.4 mAh, 22 % of the pack; "
                    "115.4 on calls and 50 on music. At that rate a "
                    "charge lasts about 4.5 working days. The day is the "
                    "twin's assumption, so that is an estimate. 584.6 mAh "
                    "left."
                ),
                standard=(
                    "At 17:00 the headset has been worn eight hours, four "
                    "on calls and four on music with ANC on. The day took "
                    "165.4 mAh, 22 % of the pack: 115.4 on calls and 50 "
                    "on music, so half the hours took 70 % of the charge. "
                    "On this day a charge lasts about 4.5 working days. "
                    "The currents are Dell's figures divided; the day is "
                    "the twin's assumption, so the 4.5 days is an "
                    "estimate. The pack holds 584.6 mAh."
                ),
                technical=(
                    "8 h worn, ANC on: talk 4 h, 115.4 mAh; listening "
                    "4 h, 50 mAh; 165.4 mAh, 22.1 % of 750. 4.5 days per "
                    "charge on this assumed day (estimate). 584.6 left."
                ),
                expert="8 h, 4 talk + 4 listen: 165.4 mAh, 4.5 days per charge (assumed day). 584.6.",
            ),
            cost=2,
        ),
        dict(
            phase="dock", activity="dock", anc=False, minutes=15,
            label="Fifteen minutes on the dock: 112.5 mAh back",
            description=L(
                novice=(
                    "Before going home the headset sits on its charging "
                    "dock for fifteen minutes. Dell says fifteen minutes "
                    "on the dock gives 12 hours of listening, and its "
                    "footnote says that is measured with noise cancelling "
                    "and the busy light off. Listening like that uses "
                    "about 9.4 mAh an hour, so 12 hours of it is 112.5 "
                    "mAh. That is what the dock must put back in a "
                    "quarter of an hour, which is two thirds of what the "
                    "whole working day used. To do it the dock has to "
                    "push charge in at 450 milliamps on average. Dell "
                    "gives the charging power as 2.5 watts. If the "
                    "battery is the usual 3.7 volts, which Dell does not "
                    "state and the twin assumes, 450 milliamps is about "
                    "1.67 watts reaching the cell, two thirds of the 2.5. "
                    "That is a believable loss for charging through "
                    "contacts on a dock, so Dell's figures agree with one "
                    "another. The twin adds the charge at a flat rate, "
                    "which is its simplification. The battery holds about "
                    "697.1 mAh."
                ),
                plain=(
                    "Fifteen minutes on the dock, 17:00 to 17:15. Dell: "
                    "15 minutes gives 12 hours of listening, measured "
                    "with ANC and the busy light off. At 9.4 mA that is "
                    "112.5 mAh, two thirds of what the day used, and it "
                    "needs 450 mA into the pack on average. Dell's "
                    "charging power is 2.5 W. At an assumed 3.7 V, which "
                    "Dell does not publish, 450 mA is about 1.67 W, so "
                    "about 67 % of the power reaches the cell. That is "
                    "plausible, so the figures agree. The flat charging "
                    "rate is the twin's simplification. 697.1 mAh."
                ),
                standard=(
                    "Fifteen minutes on the dock before leaving. Dell "
                    "says that gives 12 hours of listening, and its "
                    "footnote names the mode: busy light and ANC off. "
                    "Twelve hours at 9.375 mA is 112.5 mAh, 15 % of the "
                    "pack and 68 % of what this day used, put back at an "
                    "average of 450 mA. Against Dell's 2.50 W charging "
                    "power that is about 1.67 W into the cell at an "
                    "assumed 3.7 V, or about 67 % end to end. The voltage "
                    "is the twin's estimate, not Dell's, and only this "
                    "efficiency depends on it. Read with ANC on the same "
                    "line would need about 89 %, which is why the "
                    "footnote matters. The trace adds the charge at a "
                    "flat rate from wherever the pack stands, which is "
                    "the twin's simplification. The pack holds 697.1 mAh "
                    "and the ledger gap is 0."
                ),
                technical=(
                    "15 min on the dock: Dell's 12 h of listening (ANC "
                    "and busy light off, per the footnote) x 9.375 mA = "
                    "112.5 mAh, 450 mA mean. At an assumed 3.7 V: 1.67 W "
                    "of Dell's 2.50 W, 67 % (estimate). ANC-on reading: "
                    "150 mAh, 89 %. Flat rate assumed. 697.1 mAh, gap 0."
                ),
                expert="Dock 15 min: +112.5 mAh (12 h x 9.375 mA), 450 mA; 67 % of 2.5 W at an assumed 3.7 V. 697.1.",
            ),
            cost=3,
        ),
        dict(
            phase="evening", activity="listen", anc=False, minutes=60,
            label="An hour on the way home with ANC off: 9.4 mAh",
            description=L(
                novice=(
                    "On the way home the headset plays an hour of music "
                    "from a phone with noise cancelling off. This is the "
                    "mode behind Dell's 80 hours, and it takes about 9.4 "
                    "mAh. The day ends with about 687.7 mAh in the "
                    "battery, more than nine tenths full. Add it up: the "
                    "battery started with 750 and the dock added 112.5, "
                    "which makes 862.5. Music took about 59.4, calls took "
                    "about 115.4 and 687.7 are left, which also makes "
                    "862.5. The twin kept two separate counts all day, "
                    "one step by step and one from the hours in each "
                    "mode, and they never differed. That is the ledger "
                    "gap staying at zero."
                ),
                plain=(
                    "An hour of music from a phone with ANC off, 17:15 to "
                    "18:15: 9.4 mAh, the 80-hour mode. The day ends at "
                    "687.7 mAh. The ledger: 750 at the start plus 112.5 "
                    "from the dock is 862.5; 59.4 on music, 115.4 on "
                    "calls and 687.7 left is also 862.5. The gap was 0 on "
                    "every step."
                ),
                standard=(
                    "The last hour is music from a phone with ANC off, "
                    "the mode behind Dell's 80 hours: 9.4 mAh. The day "
                    "closes at 687.7 mAh. In: 750 mAh at 08:00 and 112.5 "
                    "from the dock, 862.5. Out and held: 59.4 on "
                    "listening, 115.4 on calls, 687.7 still in the pack, "
                    "862.5. The charge counted step by step and the "
                    "charge the hours account for agreed on every step."
                ),
                technical=(
                    "1 h listening, ANC off: 9.375 mAh. End 687.7 mAh. "
                    "Supplied 750 + 112.5 = 862.5 = 59.4 listening + "
                    "115.4 talk + 687.7 held. Gap 0 throughout."
                ),
                expert="1 h listen, ANC off: 9.4 mAh. 862.5 in = 59.4 + 115.4 + 687.7. Gap 0.",
            ),
            cost=2,
        ),
    ]


def _clock(minutes: float) -> str:
    total = int(round(START_MIN + minutes))
    return f"{total // 60:02d}:{total % 60:02d}"


def _regions(activity: str, anc: bool) -> tuple[list[str], list[str]]:
    """What is lit and where charge is moving, by what the headset does."""
    if activity == "start":
        return ["dock", "pack"], []
    if activity == "off":
        return ["pack"], []
    if activity == "dock":
        return ["dock", "pack"], ["dock", "pack"]
    if activity == "listen":
        loads = [*LOADS_LISTENING, "anc"] if anc else list(LOADS_LISTENING)
        hosts = ["receiver", "hosts"] if anc else ["hosts"]
        return ["pack", *loads, *hosts], ["pack", *loads]
    if activity == "talk":
        loads = [*LOADS_LISTENING, "anc", "mics"] if anc else [*LOADS_LISTENING, "mics"]
        return ["pack", *loads, "receiver", "hosts"], ["pack", *loads]
    raise ValueError(f"unknown activity {activity!r}")


def simulate() -> list[DayState]:
    """The deterministic trace of the default day."""
    rated = P.capacity_mah
    dock = battery.quick_charge()

    states: list[DayState] = []
    # Count one: the charge, step by step.
    charge = rated
    # Count two: hours in each mode, turned into charge at the end.
    mode_hours: dict[tuple[str, bool], float] = {}
    docked = 0.0
    elapsed = 0.0
    for i, s in enumerate(_day()):
        activity, anc, minutes = s["activity"], s["anc"], float(s["minutes"])
        hours = minutes / 60.0
        if activity in ("listen", "talk"):
            ma = battery.current_ma(activity, anc)
            step_mah = ma * hours
            mode_hours[(activity, anc)] = mode_hours.get((activity, anc), 0.0) + hours
        elif activity == "dock":
            ma = 0.0
            step_mah = -dock.charge_ma * hours
            docked += dock.charge_ma * hours
        else:  # start, off
            ma = battery.ESTIMATES["off_draw_ma"]["value"] if activity == "off" else 0.0
            step_mah = ma * hours
        charge -= step_mah
        elapsed += minutes

        listen = sum(battery.current_ma(a, n) * h for (a, n), h in mode_hours.items() if a == "listen")
        talk = sum(battery.current_ma(a, n) * h for (a, n), h in mode_hours.items() if a == "talk")
        gap = charge - (rated + docked - listen - talk)

        # Rounded first, so the ledger closes on the figures the page shows.
        listen_r, talk_r, docked_r = round(listen, 3), round(talk, 3), round(docked, 3)
        supplied_r = round(rated + docked_r, 3)
        charge_r = round(supplied_r - listen_r - talk_r, 3)

        active, flow = _regions(activity, anc)
        states.append(
            DayState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=active,
                flow_regions=flow,
                clock=_clock(elapsed),
                elapsed_min=elapsed,
                duration_min=minutes,
                activity=activity,
                anc=anc,
                current_ma=round(ma, 3),
                step_mah=round(step_mah, 3),
                rated_mah=rated,
                docked_mah=docked_r,
                supplied_mah=supplied_r,
                charge_mah=charge_r,
                charge_pct=round(100 * charge_r / rated, 2),
                listen_mah=listen_r,
                talk_mah=talk_r,
                used_mah=round(listen_r + talk_r, 3),
                ledger_gap_mah=round(gap, 6) + 0.0,
                listen_h=round(sum(h for (a, _n), h in mode_hours.items() if a == "listen"), 3),
                talk_h=round(sum(h for (a, _n), h in mode_hours.items() if a == "talk"), 3),
                listen_left_h=round(charge_r / battery.current_ma("listen", True), 2),
                talk_left_h=round(charge_r / battery.current_ma("talk", True), 2),
                charging=activity == "dock",
                cycle_cost=s["cost"],
            )
        )
    return states


# --- the tables beside the trace -------------------------------------------

_DELL_TEXT = {
    "listen-off": "Up to 80hrs (ANC Off & Busy light Off)",
    "listen-on": "Up to 60hrs (ANC On & Busy light Off)",
    "talk-off": "Up to 28hrs (ANC Off & Busy light Off)",
    "talk-on": "Up to 26hrs (ANC On & Busy light Off)",
}


def mode_rows() -> list[ModeRow]:
    rows = []
    for mid, label, activity, anc in battery.MODES:
        hours = battery.hours_for(activity, anc)
        span = battery.current_interval(hours)
        rows.append(
            ModeRow(
                id=mid, label=label, hours=hours,
                current_ma=round(battery.current_ma(activity, anc), 3),
                current_low_ma=round(span.low, 3), current_high_ma=round(span.high, 3),
                dell_text=_DELL_TEXT[mid],
            )
        )
    return rows


COSTS_NOTE = (
    "Each row is one of Dell's currents minus another. The ranges read each "
    "of Dell's whole hours as rounded to the nearest hour, which is the "
    "twin's reading; Dell does not say how it rounds. The two ANC ranges "
    "overlap, so the figures are consistent within rounding and the twin "
    "does not claim that ANC costs less on a call. How a call's extra draw "
    "divides between the uplink, the seven microphones and the noise "
    "reduction is not published."
)


def cost_rows() -> list[CostRow]:
    c = battery.currents()
    f = battery.feature_costs()
    return [
        CostRow(
            id="anc-listening", label="ANC, while listening",
            ma=round(f.anc_listening, 3),
            low_ma=round(f.anc_listening_range.low, 2), high_ma=round(f.anc_listening_range.high, 2),
            sum=f"{c['listen-on']:.2f} - {c['listen-off']:.2f} mA",
        ),
        CostRow(
            id="anc-talk", label="ANC, during a call",
            ma=round(f.anc_talk, 3),
            low_ma=round(f.anc_talk_range.low, 2), high_ma=round(f.anc_talk_range.high, 2),
            sum=f"{c['talk-on']:.2f} - {c['talk-off']:.2f} mA",
            note="Consistent with the listening figure within rounding.",
        ),
        CostRow(
            id="call-anc-off", label="A call over listening, ANC off",
            ma=round(f.call_over_listening_anc_off, 3),
            sum=f"{c['talk-off']:.2f} - {c['listen-off']:.2f} mA",
        ),
        CostRow(
            id="call-anc-on", label="A call over listening, ANC on",
            ma=round(f.call_over_listening_anc_on, 3),
            sum=f"{c['talk-on']:.2f} - {c['listen-on']:.2f} mA",
        ),
    ]


QUICK_CHARGE_NOTE = (
    "Dell: 15 minutes on the charging dock gives 12 hours of listening, and "
    "the footnote says busy light and ANC off mode. The charge and the "
    "charging current are Dell's figures multiplied and divided. The watts "
    "into the cell and the efficiency rest on a 3.7 V cell, which is the "
    "twin's estimate: Dell publishes no voltage. The ANC-on row is the "
    "reading the footnote rules out, shown because it would need 89 % of "
    "the charging power to reach the cell."
)


def quick_charge_rows() -> list[QuickChargeRow]:
    rows = []
    for anc in (False, True):
        q = battery.quick_charge(anc=anc)
        rows.append(
            QuickChargeRow(
                id="anc-on" if anc else "anc-off",
                label="12 h of listening with ANC on" if anc else "12 h of listening with ANC off",
                anc=anc,
                mah=round(q.mah, 3),
                charge_ma=round(q.charge_ma, 3),
                share_of_pack_pct=round(100 * q.share_of_pack, 2),
                volts=q.volts,
                cell_w=round(q.cell_w, 3),
                efficiency_pct=round(100 * q.efficiency, 1),
                dells=not anc,
                note="Not Dell's reading; the footnote says ANC off." if anc else "Dell's footnote: busy light and ANC off mode.",
            )
        )
    return rows


def day_row(d: battery.Day) -> DayRow:
    finite = d.mah > 0
    return DayRow(
        calls_h=d.calls_h, listen_h=d.listen_h, hours=d.hours, anc=d.anc,
        talk_ma=round(d.talk_ma, 6), listen_ma=round(d.listen_ma, 6),
        calls_mah=round(d.calls_mah, 6), listen_mah=round(d.listen_mah, 6),
        mah=round(d.mah, 6),
        share_of_pack_pct=round(100 * d.share_of_pack, 6),
        days_per_charge=round(d.days_per_charge, 6) if finite else None,
        quick_charge_share_of_day_pct=round(100 * d.quick_charge_share_of_day, 6) if finite else None,
    )


DAYS_NOTE = (
    "A working day of eight hours worn with ANC on, the rest of the hours "
    "spent listening. The currents are Dell's figures divided; the day is "
    "the twin's assumption, so every row is an estimate."
)


def line_rows() -> list[LineRow]:
    rows = []
    for s in battery.LINE:
        hours = {"listen-off": s.listen_anc_off_h, "listen-on": s.listen_anc_on_h,
                 "talk-off": s.talk_anc_off_h, "talk-on": s.talk_anc_on_h}
        modes = []
        for mid, label, _activity, _anc in battery.MODES:
            span = battery.current_interval(hours[mid], battery.PUBLISHED._replace(capacity_mah=s.capacity_mah))
            modes.append(
                ModeRow(
                    id=mid, label=label, hours=hours[mid],
                    current_ma=round(s.capacity_mah / hours[mid], 3),
                    current_low_ma=round(span.low, 3), current_high_ma=round(span.high, 3),
                    dell_text=_DELL_TEXT[mid] if s.id == "wl7024" else f"{hours[mid]:g} Hours",
                )
            )
        rows.append(
            LineRow(
                id=s.id, model=s.model, name=s.name, twin=s.twin, capacity_mah=s.capacity_mah,
                modes=modes, fast_charge=s.fast_charge, microphones=s.microphones, price=s.price,
                source=s.source, source_url=s.source_url, read_on=s.read_on,
            )
        )
    return rows


def ledger() -> Ledger:
    return Ledger(
        capacity_mah=P.capacity_mah,
        modes=mode_rows(),
        costs=cost_rows(),
        costs_note=COSTS_NOTE,
        quick_charge=quick_charge_rows(),
        quick_charge_note=QUICK_CHARGE_NOTE,
        days=[day_row(d) for d in battery.day_table()],
        days_note=DAYS_NOTE,
        line=line_rows(),
        line_note=battery.LINE_NOTE,
        estimates=[
            Estimate(id=k, value=v["value"], unit=v["unit"], why=v["why"])
            for k, v in battery.ESTIMATES.items()
        ],
    )


PLAN_TITLE = L(
    novice="How many days does one charge last you?",
    plain="Your day on the same ledger",
    standard="A day of your own on the ledger",
    technical="Day planner: calls, ANC, hours worn",
    expert="Day planner",
)

PLAN_INTRO = L(
    novice=(
        "Set how many hours a day you wear the headset, how many of those "
        "are calls, and whether noise cancelling is on. The page multiplies "
        "the hours by the currents worked out from Dell's run times and "
        "tells you how much of the battery a day takes and how many such "
        "days one charge lasts."
    ),
    plain=(
        "Choose the hours worn, the hours of calls and the ANC setting. "
        "The page multiplies them by the currents from Dell's run times "
        "and gives the charge a day takes and the days one charge lasts."
    ),
    standard=(
        "Choose the hours worn, the hours on calls and the ANC setting. "
        "The result is those hours at the currents Dell's run times imply: "
        "the charge a day takes, the days one charge lasts, and how much "
        "of the day Dell's 15-minute fast charge puts back."
    ),
    technical=(
        "Inputs: hours worn, hours of talk, ANC. Output: mAh a day at the "
        "derived currents, days per 750 mAh, and the 112.5 mAh fast charge "
        "as a share of the day."
    ),
    expert="mAh/day = talk h x I_talk + listen h x I_listen; days = 750 / that.",
)

PLAN_ASSUMPTION = (
    "The currents are Dell's capacity over Dell's hours, measured with the "
    "busy light off. The day is yours, so the result is an estimate. A "
    "busy light left on, a louder volume or a different codec would all "
    "draw more, and Dell publishes a figure for none of them."
)

MAX_DAY_HOURS = 16.0


def plan_response(calls_h: float, anc: bool, hours: float) -> PlanResponse:
    return PlanResponse(
        result=day_row(battery.day(calls_h, anc=anc, hours=hours)),
        capacity_mah=P.capacity_mah,
        listen_anc_off_h=P.listen_anc_off_h,
        listen_anc_on_h=P.listen_anc_on_h,
        talk_anc_off_h=P.talk_anc_off_h,
        talk_anc_on_h=P.talk_anc_on_h,
        quick_charge_mah=round(battery.quick_charge().mah, 6),
        max_hours=MAX_DAY_HOURS,
        title=PLAN_TITLE,
        intro=PLAN_INTRO,
        assumption=PLAN_ASSUMPTION,
    )


FIGURES_NOTE = (
    "Dell: read on Dell's product page on 2026-12-19. Derived: Dell's "
    "figures divided, multiplied or subtracted, nothing assumed. Assumed: "
    "the twin's estimate. Dell's run times are \"up to\" figures at test "
    "conditions the page does not give (volume, codec), so each current is "
    "an average under those conditions, not a measurement."
)


def figures() -> list[Figure]:
    """Every figure of the default trace, with whose it is."""
    c = battery.currents()
    f = battery.feature_costs()
    q = battery.quick_charge()
    d = battery.day(battery.DEFAULT_CALLS_H)
    return [
        Figure(id="capacity", label="Pack capacity", value=f"{P.capacity_mah:g} mAh", basis="dell"),
        Figure(id="chemistry", label="Battery chemistry", value="Lithium polymer", basis="dell"),
        Figure(id="listen-off", label="Listening, ANC off", value=f"up to {P.listen_anc_off_h:g} h", basis="dell",
               note="busy light off; Dell analysis, July 2024"),
        Figure(id="listen-on", label="Listening, ANC on", value=f"up to {P.listen_anc_on_h:g} h", basis="dell",
               note="busy light off"),
        Figure(id="talk-off", label="Talk, ANC off", value=f"up to {P.talk_anc_off_h:g} h", basis="dell",
               note="busy light off"),
        Figure(id="talk-on", label="Talk, ANC on", value=f"up to {P.talk_anc_on_h:g} h", basis="dell",
               note="busy light off"),
        Figure(id="fast-charge", label="Fast charge on the dock",
               value=f"{P.fast_charge_min:g} minutes for {P.fast_charge_listen_h:g} h of listening", basis="dell",
               note="footnote: busy light and ANC off mode, January 2024"),
        Figure(id="charging-power", label="Charging power", value=f"{P.charging_w:.2f} W", basis="dell",
               note="minimum and maximum"),
        Figure(id="warranty", label="Warranty", value="3 years, Advanced Exchange", basis="dell"),
        Figure(id="ma-listen-off", label="Current, listening, ANC off", value=f"{c['listen-off']:.2f} mA",
               basis="derived", note="750 mAh / 80 h"),
        Figure(id="ma-listen-on", label="Current, listening, ANC on", value=f"{c['listen-on']:.2f} mA",
               basis="derived", note="750 mAh / 60 h"),
        Figure(id="ma-talk-off", label="Current, talk, ANC off", value=f"{c['talk-off']:.2f} mA",
               basis="derived", note="750 mAh / 28 h"),
        Figure(id="ma-talk-on", label="Current, talk, ANC on", value=f"{c['talk-on']:.2f} mA",
               basis="derived", note="750 mAh / 26 h"),
        Figure(id="anc-cost", label="ANC while listening", value=f"{f.anc_listening:.1f} mA",
               basis="derived", note="12.50 - 9.38 mA"),
        Figure(id="call-cost", label="A call over listening",
               value=f"{f.call_over_listening_anc_on:.1f} to {f.call_over_listening_anc_off:.1f} mA",
               basis="derived", note="ANC on, ANC off"),
        Figure(id="quick-mah", label="Charge the fast charge puts back", value=f"{q.mah:.1f} mAh",
               basis="derived", note="12 h x 9.375 mA"),
        Figure(id="quick-ma", label="Average charging current in those 15 minutes", value=f"{q.charge_ma:.0f} mA",
               basis="derived", note="112.5 mAh / 0.25 h"),
        Figure(id="cell-volts", label="Cell voltage", value=f"{q.volts:g} V", basis="assumed",
               note="not published; a nominal lithium polymer figure"),
        Figure(id="quick-efficiency", label="Charging power that reaches the cell",
               value=f"about {100 * q.efficiency:.0f} %", basis="assumed",
               note=f"{q.cell_w:.2f} W of {P.charging_w:.2f} W, at the assumed {q.volts:g} V"),
        Figure(id="anc-talk-range", label="ANC during a call",
               value=f"{f.anc_talk:.1f} mA, between {f.anc_talk_range.low:.1f} and {f.anc_talk_range.high:.1f}",
               basis="assumed", note="the range reads Dell's hours as rounded to the nearest hour"),
        Figure(id="day", label="The day", value=f"{d.hours:g} h worn, {d.calls_h:g} h of calls, ANC on",
               basis="assumed"),
        Figure(id="day-mah", label="Charge the day takes", value=f"{d.mah:.1f} mAh", basis="assumed",
               note="Dell's currents on the assumed day"),
        Figure(id="days-per-charge", label="Days per charge", value=f"about {d.days_per_charge:.1f}",
               basis="assumed", note="750 mAh / 165.4 mAh"),
        Figure(id="off-draw", label="Draw while switched off", value="0 mA", basis="assumed",
               note="standby and self-discharge are not published"),
    ]
