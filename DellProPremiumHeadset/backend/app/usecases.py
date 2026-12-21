"""Use-case sheets for the WL7024 headset twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three situations are representative, not
reported deployments. Every outcome is Dell's stated figure, Dell's figures
divided, or the twin's estimate, and says which;
``tests/test_battery.py`` recomputes the estimates from ``battery.day``."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="half-on-calls",
        title="A working day half on calls",
        summary=(
            "Eight hours worn, four of them on calls, ANC on: the twin's "
            "default day, and the one its trace follows."
        ),
        narrative=[
            L(
                novice=(
                    "Someone who spends about half of each working day on "
                    "calls and the other half with music on, noise "
                    "cancelling on throughout. Dell's run times say a "
                    "call drains the battery in 26 hours and music in 60. "
                    "Put four hours of each through those rates and the "
                    "day uses about 165 mAh of the battery's 750, a "
                    "little over a fifth."
                ),
                standard=(
                    "Four hours of calls and four of listening with ANC "
                    "on. At Dell's 26 and 60 hours that is 115.4 mAh and "
                    "50 mAh, 165.4 mAh in all, 22 % of the pack. The "
                    "calls are half the hours and 70 % of the charge."
                ),
                expert="4 h talk + 4 h listen, ANC on: 165.4 mAh, 22 % of 750.",
            ),
            L(
                novice=(
                    "So a full charge lasts about four and a half days. "
                    "A five-day week needs one visit to the dock, and it "
                    "can be short: Dell's fifteen minutes puts back two "
                    "thirds of a day's use. In practice a headset that "
                    "lives on its dock overnight never gets near empty. "
                    "The day is the twin's invention, so the four and a "
                    "half days is an estimate, and a busy light left on "
                    "would shorten it by an amount Dell does not publish."
                ),
                standard=(
                    "That is about 4.5 days per charge, so a five-day "
                    "week needs the dock once, and Dell's 15-minute fast "
                    "charge returns 68 % of a day. The day is the twin's "
                    "assumption and the busy light is off, as in every "
                    "figure Dell gives."
                ),
                expert="4.5 days per charge; fast charge = 68 % of a day. Busy light off.",
            ),
        ],
        config=[
            UseCaseItem(category_id="run-times", option_id="talk-anc-on", qty=1,
                        rationale="Dell's 26 hours sets the call current, 28.85 mA."),
            UseCaseItem(category_id="run-times", option_id="listen-anc-on", qty=1,
                        rationale="Dell's 60 hours sets the listening current, 12.5 mA."),
            UseCaseItem(category_id="day", option_id="assumed-day", qty=1,
                        rationale="The day itself is the twin's assumption."),
            UseCaseItem(category_id="charging", option_id="fast-charge", qty=1,
                        rationale="Fifteen minutes on the dock returns 112.5 mAh."),
        ],
        outcomes=[
            Stat(label="Charge used a day (Dell's currents, assumed day)", value="About 165.4 mAh, 22 % of the pack"),
            Stat(label="Days per charge (estimate)", value="About 4.5"),
            Stat(label="Share of a day the 15-minute charge returns (estimate)", value="About 68 %"),
            Stat(label="Talk time, ANC on (Dell)", value="Up to 26 h"),
        ],
    ),
    UseCase(
        id="calls-all-day",
        title="A support desk: calls for all eight hours",
        summary="The heaviest day the planner's presets offer: eight hours of calls with ANC on.",
        narrative=[
            L(
                novice=(
                    "Someone on a support desk is on calls for the whole "
                    "eight hours, with noise cancelling on because the "
                    "room is loud. Every hour is at the dearest of Dell's "
                    "four rates, about 28.8 mAh. Eight of them come to "
                    "about 231 mAh, nearly a third of the battery."
                ),
                standard=(
                    "Eight hours of talk with ANC on, every hour at "
                    "Dell's 26-hour rate: 8 x 28.85 mA is 230.8 mAh, 31 % "
                    "of the pack."
                ),
                expert="8 h talk, ANC on: 230.8 mAh, 30.8 % of 750.",
            ),
            L(
                novice=(
                    "One charge lasts three and a quarter of these days. "
                    "That follows directly from Dell's figure: 26 hours "
                    "of calls is three days of eight hours and two hours "
                    "over. This person cannot get through a week without "
                    "the dock, and fifteen minutes there returns about "
                    "half a day. A busy light, which a support desk is "
                    "likely to use, is not in Dell's figure and would "
                    "shorten this further."
                ),
                standard=(
                    "That is 3.25 days per charge, which is only Dell's "
                    "26 hours divided by eight. The fast charge returns "
                    "49 % of such a day. Dell's talk time is measured "
                    "with the busy light off; a desk that keeps it on "
                    "gets less, by an unpublished amount."
                ),
                expert="3.25 days per charge (26 h / 8 h). Fast charge = 49 % of a day.",
            ),
        ],
        config=[
            UseCaseItem(category_id="run-times", option_id="talk-anc-on", qty=1,
                        rationale="Every hour of this day is at Dell's 26-hour rate."),
            UseCaseItem(category_id="voice", option_id="busy-light", qty=1,
                        rationale="The light a desk would use is off in Dell's figure."),
            UseCaseItem(category_id="charging", option_id="fast-charge", qty=1,
                        rationale="The dock is needed mid-week; fifteen minutes returns half a day."),
        ],
        outcomes=[
            Stat(label="Charge used a day (Dell's currents, assumed day)", value="About 230.8 mAh, 31 % of the pack"),
            Stat(label="Days per charge (estimate)", value="About 3.25"),
            Stat(label="Share of a day the 15-minute charge returns (estimate)", value="About 49 %"),
            Stat(label="Talk time, ANC on (Dell)", value="Up to 26 h"),
        ],
    ),
    UseCase(
        id="mostly-focus",
        title="Mostly focus: two hours of calls in the day",
        summary="Eight hours worn with ANC on, six of them music.",
        narrative=[
            L(
                novice=(
                    "Someone who wears the headset mainly to concentrate: "
                    "six hours of music with noise cancelling on and two "
                    "hours of calls. The music takes 75 mAh and the calls "
                    "about 57.7, so the day uses about 132.7 mAh. The two "
                    "hours of calls cost nearly as much as the six hours "
                    "of music."
                ),
                standard=(
                    "Six hours of listening at 12.5 mA and two of talk at "
                    "28.85 mA, ANC on: 75 + 57.7 = 132.7 mAh, 18 % of the "
                    "pack. A quarter of the hours takes 43 % of the "
                    "charge."
                ),
                expert="2 h talk + 6 h listen, ANC on: 132.7 mAh, 17.7 % of 750.",
            ),
            L(
                novice=(
                    "A charge lasts about five and two thirds of these "
                    "days, so a full working week fits on one charge with "
                    "some left. Turning noise cancelling off would save "
                    "only about 3 mAh an hour. For this person the "
                    "battery question is settled by how long they are on "
                    "calls, not by whether noise cancelling is on."
                ),
                standard=(
                    "About 5.7 days per charge, so a five-day week fits "
                    "on one. Turning ANC off would save about 3 mA; an "
                    "hour less on calls saves about 16. Calls set this "
                    "headset's battery life, and ANC does not."
                ),
                expert="5.65 days per charge. ANC 3 mA; an hour of calls 16 mA over music.",
            ),
        ],
        config=[
            UseCaseItem(category_id="run-times", option_id="listen-anc-on", qty=1,
                        rationale="Dell's 60 hours sets the music current, 12.5 mA."),
            UseCaseItem(category_id="costs", option_id="anc-cost", qty=1,
                        rationale="What turning ANC off would save: about 3 mA."),
            UseCaseItem(category_id="costs", option_id="call-cost", qty=1,
                        rationale="What an hour of calls adds: about 16 mA."),
            UseCaseItem(category_id="day", option_id="day-table", qty=1,
                        rationale="The two-hour row of the day table."),
        ],
        outcomes=[
            Stat(label="Charge used a day (Dell's currents, assumed day)", value="About 132.7 mAh, 18 % of the pack"),
            Stat(label="Days per charge (estimate)", value="About 5.7"),
            Stat(label="Share of a day the 15-minute charge returns (estimate)", value="About 85 %"),
            Stat(label="Listening time, ANC on (Dell)", value="Up to 60 h"),
        ],
    ),
]
