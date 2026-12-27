"""Use-case sheets for the WL527 headset twin: backend data. Every
``category_id``/``option_id`` must resolve against catalog.py (enforced in
tests/test_catalog.py). The three situations are representative, not
reported deployments. Every outcome is Dell's stated figure, Dell's figures
divided, or the twin's estimate, and says which;
``tests/test_pack.py`` recomputes the estimates from ``pack.plan``."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="office-week",
        title="An office worker on calls half the week",
        summary=(
            "Twenty hours of calls and twenty of listening a week with ANC "
            "on: the twin's default, and the week its trace follows."
        ),
        narrative=[
            L(
                novice=(
                    "Someone who works in an office or at home and spends "
                    "about half of every week on calls, with music or "
                    "quiet in between, and noise cancelling on throughout. "
                    "Dell's run times say a call with noise cancelling on "
                    "drains the pack in 35 hours and listening drains it in "
                    "60. Put this week through those two rates and it uses "
                    "about nine tenths of one full charge. So this person "
                    "charges about once a week, and a 15 minute top-up, "
                    "which Dell says gives up to 25 hours, covers a "
                    "forgotten charge."
                ),
                standard=(
                    "A hybrid worker: 20 hours of calls and 20 hours of "
                    "listening a week, ANC on. At Dell's ANC-on run times "
                    "of 35 and 60 hours the week takes about 679 mAh, 0.9 "
                    "of the pack, so one charge a week nearly covers it and "
                    "Dell's 15-minute fast charge covers the rest."
                ),
                expert=(
                    "20 h talk + 20 h listening, ANC on: 679 mAh a week, "
                    "0.905 EFC. One charge a week."
                ),
            ),
            L(
                novice=(
                    "Over the years that adds up to about 47 full charges "
                    "a year. On the twin's wear estimate the pack still "
                    "holds about 87 % when Dell's three-year warranty ends, "
                    "and reaches 80 % at about four and a half years. More "
                    "than half of that wear is from age, not from "
                    "charging, so charging habits change the answer less "
                    "than you might expect. At 80 % a charge still gives "
                    "about 76 hours of plain listening. For this person the "
                    "replaceable pack is not an early rescue. It is what "
                    "lets a five year old headset carry on."
                ),
                standard=(
                    "That is about 47 cycles a year. The twin's fade rule "
                    "leaves about 87 % at the end of the three-year "
                    "warranty and reaches 80 % at about 4.6 years, with "
                    "57 % of the fade owed to calendar age. At 80 % the "
                    "pack still gives about 76 listening hours. For this "
                    "week the replaceable pack matters after the warranty, "
                    "not during it."
                ),
                expert=(
                    "47 EFC a year; 86.9 % at year 3; 80 % at 4.56 y, 57 % "
                    "calendar (estimate)."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="run-times", option_id="talk-anc-on", qty=1,
                        rationale="Dell's 35 hours sets the call current, 21.4 mA."),
            UseCaseItem(category_id="run-times", option_id="listen-anc-on", qty=1,
                        rationale="Dell's 60 hours sets the listening current, 12.5 mA."),
            UseCaseItem(category_id="estimates", option_id="assumed-week", qty=1,
                        rationale="The week itself is the twin's assumption."),
            UseCaseItem(category_id="estimates", option_id="fade-rule", qty=1,
                        rationale="The years come from the twin's fade rule, not from Dell."),
            UseCaseItem(category_id="pack", option_id="replaceable-hb727", qty=1,
                        rationale="What happens at 80 %: the pack is changed."),
        ],
        outcomes=[
            Stat(label="Charge used a week (Dell's currents, assumed week)", value="About 679 mAh, 0.9 of the pack"),
            Stat(label="Full cycles a year (estimate)", value="About 47"),
            Stat(label="Capacity when the warranty ends (estimate)", value="About 87 %"),
            Stat(label="Years to 80 % (estimate)", value="About 4.6"),
            Stat(label="Warranty (Dell)", value="3 years, Advanced Exchange"),
        ],
    ),
    UseCase(
        id="contact-centre-seat",
        title="A contact-centre seat: forty hours of calls a week",
        summary=(
            "The heaviest use the planner offers as a preset: calls all "
            "week with ANC on."
        ),
        narrative=[
            L(
                novice=(
                    "An agent in a contact centre is on calls for the whole "
                    "working week, about 40 hours, with noise cancelling on "
                    "because the room is loud. Dell gives 35 hours of calls "
                    "on a charge in that mode, so a week does not fit on "
                    "one charge. It needs about one and one seventh. In "
                    "practice that means charging overnight or at lunch, "
                    "which the fast charge and the 105 minute full charge "
                    "make easy."
                ),
                standard=(
                    "Forty hours of calls a week with ANC on. Dell's talk "
                    "time in that mode is 35 hours, so the week takes about "
                    "857 mAh, 1.14 full cycles: more than one charge a "
                    "week, about 59 cycles a year."
                ),
                expert="40 h talk, ANC on: 857 mAh a week, 1.14 EFC, 59 a year.",
            ),
            L(
                novice=(
                    "More charging means more wear from use. On the twin's "
                    "estimate the pack reaches 80 % at about 4.1 years "
                    "instead of 4.6. That is sooner, but perhaps by less "
                    "than expected: a week of nothing but calls brings the "
                    "day forward by about half a year, because age takes "
                    "its 2.5 % a year whatever the agent does. It is still "
                    "past the three-year warranty. Where the replaceable "
                    "pack earns its place here is certainty. A seat that "
                    "must work every shift can have a fresh pack fitted on "
                    "a schedule, without retiring a headset."
                ),
                standard=(
                    "The twin's fade rule gives 2.4 % a year from cycling "
                    "plus 2.5 % from age, and 80 % at about 4.1 years: "
                    "about half a year sooner than the office week, and "
                    "still past the warranty. Age is half the fade even "
                    "here, so a heavier week moves the date less than the "
                    "extra charging suggests."
                ),
                expert=(
                    "2.38 % + 2.5 % a year; 80 % at 4.10 y; calendar share "
                    "51 % (estimate)."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="run-times", option_id="talk-anc-on", qty=1,
                        rationale="The whole week runs at this current."),
            UseCaseItem(category_id="charging", option_id="full-charge", qty=1,
                        rationale="More than one charge a week: 105 minutes at most."),
            UseCaseItem(category_id="charging", option_id="fast-charge", qty=1,
                        rationale="Dell's 15 minutes covers a shift that starts low."),
            UseCaseItem(category_id="estimates", option_id="fade-rule", qty=1,
                        rationale="The years come from the twin's fade rule."),
            UseCaseItem(category_id="pack", option_id="replaceable-hb727", qty=1,
                        rationale="A pack can be changed on a schedule."),
        ],
        outcomes=[
            Stat(label="Charge used a week (Dell's current, assumed week)", value="About 857 mAh, 1.14 packs"),
            Stat(label="Full cycles a year (estimate)", value="About 59"),
            Stat(label="Years to 80 % (estimate)", value="About 4.1"),
            Stat(label="Share of the fade owed to age (estimate)", value="About half"),
            Stat(label="Talk time, ANC on (Dell)", value="35 hours"),
        ],
    ),
    UseCase(
        id="it-pool",
        title="An IT pool of 200 headsets",
        summary=(
            "How many replacement packs a fleet uses a year once its first "
            "packs start to reach 80 %."
        ),
        narrative=[
            L(
                novice=(
                    "An IT team looks after 200 of these headsets, all "
                    "used roughly like the office week. The question for "
                    "them is not how long one battery lasts. It is how many "
                    "spare packs to plan for. If every pack lasts about 4.6 "
                    "years, then in the long run about one pack in 4.6 "
                    "needs changing each year. For 200 headsets that is "
                    "about 44 packs a year. Nothing is due in the first "
                    "years: on this estimate no pack reaches 80 % while the "
                    "three-year warranty is running."
                ),
                standard=(
                    "A pool of 200 WL527s on the office week. With packs "
                    "reaching 80 % at about 4.6 years, the steady-state "
                    "demand is 200 / 4.6, about 44 packs a year, and none "
                    "inside the three-year warranty. A fleet bought in one "
                    "order sees that demand as a wave in years four and "
                    "five, not as a steady 44."
                ),
                expert="200 / 4.56 y = 44 packs a year in steady state; 0 in warranty.",
            ),
            L(
                novice=(
                    "The same 200 headsets with batteries that cannot be "
                    "changed would wear at the same rate, and the count "
                    "would be the same 44 a year. The difference is what "
                    "is being counted: 44 headsets instead of 44 packs. "
                    "Dell's buying guide makes this point to IT buyers, "
                    "saying replaceable batteries extend fleet life and "
                    "reduce replacements. What the twin cannot give is the "
                    "saving in money, because Dell's pages did not show a "
                    "price for the replacement pack."
                ),
                standard=(
                    "A sealed fleet fades by the same arithmetic and "
                    "retires about 44 headsets a year where this one "
                    "changes 44 packs. Dell's buying guide lists "
                    "replaceable batteries among what IT should confirm, "
                    "as extending fleet life. The saving cannot be priced "
                    "here: the HB727 had no listing in Dell's US shop on "
                    "the read date. Whether Dell's management console "
                    "reports pack health is also not on the pages read, so "
                    "the schedule would rest on age and use, as this "
                    "estimate does."
                ),
                expert=(
                    "Sealed: 44 headsets a year at the same fade. HB727 "
                    "price unpublished, so no cost comparison."
                ),
            ),
        ],
        config=[
            UseCaseItem(category_id="pack", option_id="replaceable-hb727", qty=200,
                        rationale="Every headset in the pool takes the HB727."),
            UseCaseItem(category_id="estimates", option_id="assumed-week", qty=1,
                        rationale="The pool is assumed to work the office week."),
            UseCaseItem(category_id="estimates", option_id="end-of-life", qty=1,
                        rationale="Packs are counted as due at 80 %."),
            UseCaseItem(category_id="calls", option_id="management", qty=1,
                        rationale="Dell's console manages the fleet; battery health in it is not confirmed."),
            UseCaseItem(category_id="published", option_id="not-published", qty=1,
                        rationale="The pack's price is not published, so the plan is in units."),
        ],
        outcomes=[
            Stat(label="Packs a year for 200 headsets, steady state (estimate)", value="About 44"),
            Stat(label="Packs due inside the 3-year warranty (estimate)", value="0"),
            Stat(label="Headsets retired for a battery", value="0"),
            Stat(label="Replacement pack (Dell)", value="HB727, 750 mAh"),
            Stat(label="Replacement pack price", value="Not published on the pages read"),
        ],
    ),
]
