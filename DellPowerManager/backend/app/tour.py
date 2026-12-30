"""Power Manager's tour: a careful plan, a smaller promise, and who pays for it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "promise-less-fit-more"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past one rack of servers, to see how more of them can share a fuse and what that costs.",
            standard="Seven stops at one rack and its fuse: a careful plan, a limit for every server, and the day when all of it is needed.",
            expert="Cap-based provisioning on one 12 kW feed."),
    beats=[
        beat("one-fuse", "Everything hangs on one fuse", "One rack, one fuse", ["servers", "fuse"], dict(
            novice="On the left is a rack with twenty places for servers. On the right is the fuse that all of them share. If they ask for more than twelve thousand "
                   "watts together, it opens, and all of them stop at once.",
            standard="A rack with twenty places on the left, and on the right the one feed behind it, 12,000 W.",
            expert="20 slots, one 12 kW feed."), ms=20_000),
        beat("one-server", "One server, one column", "What a server can draw and what it does", ["servers"], dict(
            novice="The first column is one server. It could draw nine hundred watts, so that much is kept for it. It really draws five hundred. The blue part is power that "
                   "is kept and not used.",
            standard="One server: 500 W drawn in yellow, 400 W kept for it in blue and idle.", expert="500 W typical, 900 W reserved."), whole=True),
        beat("careful-plan", "The careful plan", "Planned by the label", ["servers", "fuse"], dict(
            novice="With nine hundred watts kept for each, thirteen servers fill the plan. Seven places are empty. The fuse on the right shows how much of the power is only "
                   "kept and never used. Now suppose each server could be made to stay under a lower limit.",
            standard="Thirteen servers at 900 W use up the plan and draw 6,500 W. Now each of them is to be held to 600 W.",
            expert="13 at nameplate, 6.5 kW drawn. Next: cap at 600 W."), whole=True, ms=26_000,
             question=question(L, dict(novice="Every server is now held to 600 watts, and the fuse stays as it is. How many servers can safely share it?",
                                       standard="Each server is held to 600 W on the same 12,000 W fuse. How many fit safely?", expert="600 W cap on 12 kW: how many nodes?"),
                               [(dict(novice="Thirteen, because the fuse has not become any larger", standard="13, as before", expert="13"), False),
                                (dict(novice="Twenty, because only 600 watts have to be kept for each", standard="20, one for every 600 W", expert="20"), True),
                                (dict(novice="Twenty-four, because they really draw 500 watts each", standard="24, at the usual 500 W", expert="24 at typical draw"), False)],
                               dict(novice="Twelve thousand divided by six hundred is twenty. Twenty-four would be fine on most days and would open the fuse on a busy one.",
                                    standard="12,000 / 600 is 20. Planning with the usual 500 W gives 24, and that rack goes dark on the first busy day.",
                                    expert="12,000 / 600 = 20. Size to the cap; typical draw isn't a bound."))),
        beat(SIGNATURE_STEP_ID, "Promise less, fit more", "Held to 600 W, and seven more fit", ["servers", "fuse", "rule-one", "manager", "limiters"], dict(
            novice="One rule goes from the program at the bottom to the small controller in every server. None of them can go above six hundred watts now, so that is all that has to be "
                   "kept. Seven more servers move in, and the rack is full. Compare the glass with the one before: the same fuse, and far more of it in use. "
                   "Nothing was added. Each server was promised less.",
            standard="One rule, sent through Power Manager to the iDRAC in each server. Since none can pass 600 W, twenty fit where thirteen did. The fuse is the same, and the idle "
                     "part has shrunk from 5,200 W to 2,000 W. All of it came from smaller promises.",
            expert="A 600 W cap turns 5.2 kW of stranded headroom into seven nodes."), whole=True, ms=36_000),
        beat("the-price", "Who pays for it", "The last day of the month", ["servers", "books"], dict(
            novice="On the last day of the month ten servers want nine hundred watts and get six hundred. The orange squares are the watts they were refused. The lights stay on. "
                   "The work takes longer, and that is the price of the seven extra servers.",
            standard="Ten servers go short by 300 W each. The fuse holds and the month's books close later. That delay is the price of the extra servers.",
            expert="3 kW of demand refused. Breaker safe, job time up."), whole=True, ms=24_000),
        beat("lowest-wins", "Two rules, and the lower one counts", "A kinder rule that changes nothing", ["rule-one", "rule-two", "manager"], dict(
            novice="Somebody adds a kinder rule: seven hundred and fifty watts for the busy servers. Nothing changes for them. The old rule is still there, in orange, and when two rules "
                   "cover a server the lower limit counts.",
            standard="A new rule allows the busy ten 750 W, and they stay at 600 W, because the old rule is still active and the lowest limit counts.",
            expert="min(600, 750) = 600. Remove policy A."), whole=True),
        beat("no-watt-left", "The last watt is promised", "The old rule goes", ["servers", "fuse"], dict(
            novice="With the old rule gone the busy servers get more, and the glass is full to the top. A server can go over its limit for a moment, so a real rack should keep "
                   "some room. Try it under the map on the first page: how many servers would you dare to put in?",
            standard="All 12,000 W are drawn. Dell says that a server can briefly pass its limit, so a real plan leaves room. Try your own numbers under the map on the first page.",
            expert="12 of 12 kW. Transient overshoot is possible; leave headroom."), ms=24_000),
    ],
)
