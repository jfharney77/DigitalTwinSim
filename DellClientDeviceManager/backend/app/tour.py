"""The tour: a bad update meets a thousand PCs, then only fifty, and then an urgent one has to wait."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "six-and-not-a-hundred-and-twenty"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a company with a thousand PCs, to see how to survive an update that breaks things.",
            standard="Seven stops: one bad update, two ways of handing it out, and the price of the better way.", expert="DCDM rings: blast radius against exposure."),
    beats=[
        beat("a-thousand-pcs", "Updates left, PCs right", "A program on every PC looks for updates", ["update", "large-group"], dict(
            novice="On the left an update arrives. On the right are the PCs of a company, a thousand of them. A program from Dell sits on each and fetches what is new. That "
                   "is needed, because old software has holes, and it is a risk, because new software has faults.",
            standard="Updates come in on the left, and the company's 1,000 PCs are on the right. Dell Client Device Manager runs on each of them and installs what is new.",
            expert="DCDM on 1,000 clients."), ms=20_000),
        beat("two-rules", "The same setting with two numbers", "Two groups, two numbers", ["first-rule", "large-rule"], dict(
            novice="IT can give every PC a rule about how old an update has to be before the PC is shown it. For fifty PCs the number is zero. For the other 950 it is "
                   "fourteen days. In the large picture one square is five PCs.",
            standard="One rule, set to two values. Fifty PCs see an update on day 0, the other 950 on day 14. One square in the large group is five PCs.",
            expert="Delay Days: 0 for 50, 14 for 950.")),
        beat("the-old-way", "First without the rules", "Everybody at once, and it is faulty", ["first-group", "large-group", "help-desk"], dict(
            novice="To see what the rules are good for, leave them out once. A bad update comes that breaks twelve PCs in a hundred. Everybody takes it on the same day, and "
                   "120 PCs are down. A square is orange as soon as one of its five PCs is broken.",
            standard="Leave the rules out once. An update with a fault that hits 12% reaches all 1,000 PCs on its first day, and 120 are down.", expert="No rings: 120 down."),
             whole=True, ms=26_000,
             question=question(L, dict(novice="Now the same update with the two rules in place. IT stops it on the second day. How many PCs break this time?",
                                       standard="The same 12% fault, 50 PCs at 0 days, 950 at 14, and a block on day 2. How many PCs break?",
                                       expert="12% fault, pilot of 50, block on day 2: how many down?"),
                               [(dict(novice="120, because it is the same update with the same fault", standard="120", expert="120, same rate"), False),
                                (dict(novice="6, because only the first fifty have seen it by then", standard="6", expert="6, pilot only"), True),
                                (dict(novice="None, because IT stops it in time", standard="None", expert="0, blocked in time"), False)],
                               dict(novice="Twelve in a hundred of fifty PCs are six. The others had not been shown the update when IT stopped it.",
                                    standard="12% of 50 is 6. The 950 would have seen it on day 14, and it was blocked on day 2.", expert="0.12 × 50 = 6."))),
        beat(SIGNATURE_STEP_ID, "Six, and not a hundred and twenty", "Fifty go first", ["first-group", "large-group", "help-desk"], dict(
            novice="Six squares in the small group are orange. The large group is dark, and here dark is good: these 950 PCs have not been shown the update and work as they "
                   "did yesterday. The update is just as bad as before. It has met fewer people.",
            standard="The fault is the same, 12%, and it has met 50 PCs. Six are down. The 950 dark ones have not seen the update and carry on as before.",
            expert="Same fault rate, smaller blast radius: 6 down, 950 untouched."), whole=True, ms=36_000),
        beat("it-steps-in", "Somebody has to stop it", "IT blocks it for everybody", ["block-list", "first-group", "help-desk"], dict(
            novice="The two weeks help only if somebody uses them. IT has seen six calls with one cause and has put the update on the blocked list. It will not appear for the "
                   "950, not even on day fourteen. The six PCs are repaired by hand.",
            standard="The waiting time is only a chance to act. IT blocks the update on day 2, and it stays hidden after day 14 too. Without that the 950 would get it on schedule.",
            expert="Delay buys time; the block does the work. No block, and 114 more go down on day 14."), whole=True, ms=24_000),
        beat("good-ones-late", "Good updates come late", "A corrected one gets through", ["large-rule", "large-group"], dict(
            novice="The corrected update was good from its first day, and still 950 PCs waited two weeks for it. That happens with every update, and most are good.",
            standard="The corrected update takes 14 days to reach the 950. Every good update pays that, and most updates are good.", expert="14 days of lag on every good release."), whole=True, ms=20_000),
        beat("the-door-stays-open", "The price: urgent ones wait too", "An urgent repair waits as well", ["urgent-repair", "large-rule", "large-group"], dict(
            novice="Here is the update that should not wait. It closes a hole that burglars are using, and on the thirteenth day 950 PCs are still without it. The rule can "
                   "count days, and it can't tell what an update is for. A person has to do that.",
            standard="A repair for a hole in use, on day 13: 950 PCs still without it. Dell's list of rules has one number of days and names no exception, so someone in IT must "
                     "set it to 0 when it matters. Try other numbers under the map on the first page.",
            expert="Exploited CVE, day 13, 950 exposed. Someone has to override the delay."), ms=28_000),
    ],
)
