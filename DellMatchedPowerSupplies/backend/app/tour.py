"""The tour: a dead supply on a Friday, a stronger spare, and the hand that should have stayed away."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "plugged-in-and-turned-off"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short visit to the back of a server on a Friday evening, when one of its two power supplies has just died.", standard="Seven stops at a server with two power supplies and a cupboard that holds the wrong spare.",
            expert="PSU failure, mismatched hot-add, and the swap that drops the host."),
    beats=[
        beat("two-boxes", "Two boxes for one server", "Two boxes that feed one server", ["server", "left-supply", "right-supply"], dict(
            novice="This is the back of a server. Two power supplies sit side by side, each with its own cord. Together they feed the server above. There are two so that one of them may die.",
            standard="A server from behind, with two power supplies. There are two so that one may die.", expert="1+1 PSUs."), ms=18_000),
        beat("the-cupboard", "What lies in the cupboard", "The rule, and the cupboard", ["cupboard", "alike"], dict(
            novice="On the right is the cupboard with the spares. It holds two new supplies of 1,400 watts, stronger than the two in the server. And there is a rule at the bottom: the two in the server have to be alike.",
            standard="The cupboard holds two spares of 1,400 W. The server has two of 1,100 W, and Dell wants a pair to be alike.", expert="Stock 1,400 W, installed 1,100 W."), whole=True, ms=20_000),
        beat("half-the-work-each", "Half the work each", "Two alike share the work", ["left-supply", "right-supply", "next"], dict(
            novice="On a good day each carries half, 450 watts. Each could carry it all.", standard="450 W each, 41% of what one can give.", expert="450 W each, 41%."), whole=True, ms=12_000),
        beat("one-is-dead", "One is dead", "The right one dies", ["right-supply", "left-supply", "next", "spare-strong"], dict(
            novice="On Friday evening the right one dies. The left one carries everything now, and the server runs on. But the next failure would leave it dark. Somebody goes to the cupboard and takes out a new one of 1,400 watts.",
            standard="The right supply is dead and the left one carries all 900 W. The next failure would be the last. Somebody takes a spare of 1,400 W from the cupboard.", expert="Single PSU at 82%. A 1,400 W spare is at hand."), whole=True, ms=26_000,
             question=question(L, dict(novice="The dead supply had 1,100 watts. The new one is from Dell, fits the slot and has 1,400. What happens when it is plugged in?",
                                       standard="A spare of 1,400 W goes in beside the running one of 1,100 W. What happens?", expert="1,400 W hot-added next to a live 1,100 W. Result?"),
                               [(dict(novice="It takes over most of the work, because it is stronger", standard="It takes over most of the load", expert="Shares load by rating"), False),
                                (dict(novice="It blinks and turns off, and the server goes on with the old one", standard="It blinks and turns off, and the old one carries on alone", expert="Mismatch, unit shuts off, host stays on PSU 1"), True),
                                (dict(novice="The server notices the difference and switches itself off", standard="The server switches itself off", expert="Host powers down"), False)],
                               dict(novice="It isn't like the other one, so it is turned off. The server runs on as before, with one.", standard="It doesn't match, so it is refused. The server keeps running on the old one alone.", expert="Mismatched unit is disabled, survivor unaffected."))),
        beat(SIGNATURE_STEP_ID, "Plugged in and turned off", "The stronger spare goes in, and turns off", ["right-supply", "right-light", "alike", "next"], dict(
            novice="The new supply blinks green five times, and then its light goes out. It is whole, its cord is in, and it would be strong enough to feed the server alone. But it isn't like the one beside it, and so it gives nothing. All 900 watts still "
                   "come from the left. If the left one dies tonight, the server is dark, with a strong new supply sitting in it.",
            standard="Five green blinks, and the spare turns off. It could carry the server at 64%, and it gives nothing, because it doesn't match. The server holds 2,500 W of supplies and is as unsafe as before. And whoever only sees that there are two in it again "
                     "goes home.",
            expert="Mismatch: 1,400 W unit off, 0 W contributed. Two units seated, no redundancy."), whole=True, ms=36_000),
        beat("the-wrong-hand", "The one that shouldn't be touched", "The old one comes out, to make a pair", ["left-supply", "server", "spare-strong-2"], dict(
            novice="Then somebody pulls out the old one, to put in the second new one. That was the only one that was working. The server goes dark. Take out the one that blinked, and never the other.",
            standard="Pulling the old supply to make a new pair takes away the only one that was giving power. The server goes dark. Dell's manual says to replace the one that blinks.", expert="Survivor pulled, host down. Replace the blinking unit only."),
             whole=True, ms=24_000),
        beat("the-right-label", "What to buy", "The right spare arrives", ["spare-same", "right-supply", "alike"], dict(
            novice="With a spare of the same kind it is done in a minute. So buy spares by the label and not by strength. If your servers have three kinds of supplies, you need three spares, or a contract that brings the right one the next day. And a stronger pair goes in only "
                   "while the server is off.",
            standard="A spare with the same label shares the load at once. Buy spares by the label, one for each kind in use, or have the right one brought. A stronger pair needs a planned stop.", expert="Stock by part number, one per type in service. Uprate offline."),
             whole=True, ms=26_000),
    ],
)
