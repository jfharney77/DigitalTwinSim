"""The tour: the servers move first, the data follows, and the old system goes on counting."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-old-one-still-counts"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk between an old storage system and a new one, to see why everything is written twice.", standard="Seven stops in a move of 10 TB, with the way back open until the last button.", expert="PowerStore import, up to cutover."),
    beats=[
        beat("the-old-house", "Everything is in the old house", "Everything is on the old system", ["servers", "old", "new"], dict(
            novice="On the left is an old storage system with 10 TB that a whole company works with. On the right is the new one, still empty. At the top are the servers, and they never stop.",
            standard="10 TB on an old system, a new PowerStore beside it, and servers that work all the time.", expert="Source, target, active hosts."), ms=18_000),
        beat("servers-first", "The servers move before the data", "The servers move first", ["servers", "new", "copy"], dict(
            novice="The servers move first, into an empty house. What isn't there yet is fetched from the old one. Behind them the copying has begun, from left to right in blue.",
            standard="The servers are turned to the new system before the data is there. The copy, in blue, begins behind them.", expert="Path flip, then sync."), whole=True, ms=22_000),
        beat("halfway", "Halfway, while people work", "Half of it has been copied", ["old", "new", "copy", "back"], dict(
            novice="Half is green now, which means the same on both sides. And look at the thin green line in the middle. It runs the other way, from the new system to the old one.",
            standard="Half of the cells are green, the same on both. A thin line runs the other way too, from the new system back to the old one.", expert="50% in sync, with forwarding in the other direction."), whole=True, ms=22_000),
        beat("button-lights-up", "The button lights up", "Both are equal, and the button lights up", ["button", "old", "new"], dict(
            novice="Everything has arrived, and the last button is lit. Nobody presses it yet. The thin line to the old system goes on.",
            standard="Both hold all 10 TB, and the last button may be pressed. Nobody does. New writes still go to the old system too.", expert="Ready For Cutover, not yet cut over."), whole=True, ms=24_000,
             question=question(L, dict(novice="People have been working on the new system for days. Why does it still send everything new to the old one, which will soon be scrapped?",
                                       standard="The servers have worked on the new system for days. Why does it still pass every write to the old one?", expert="Why keep forwarding writes to the source after sync?"),
                               [(dict(novice="So that the old system can serve as a backup for ever", standard="To keep it as a backup for ever", expert="Long-term backup"), False),
                                (dict(novice="So that one can go back to it and lose nothing", standard="So that one can turn back without losing anything", expert="Lossless rollback"), True),
                                (dict(novice="Because the old system is faster at writing", standard="Because the old one writes faster", expert="Write latency"), False)],
                               dict(novice="If the new system disappoints, the servers can return, and everything is there, up to the last minute.",
                                    standard="The old system stays complete up to the last write, so canceling loses nothing.", expert="Forwarding keeps the source current until cutover."))),
        beat(SIGNATURE_STEP_ID, "The old one still counts", "Three days of work later", ["old", "new", "back", "way"], dict(
            novice="Three days later the company has written 1 TB of new things on the new system. Look at the old one on the left: every cell is green. It has all of it, this morning's letters too. It looks like a waste to write everything "
                   "twice, and to a box that will be scrapped. But this is what lets everybody sleep. The door behind them is still open, and the old house is as tidy as the new one.",
            standard="Three days and 1 TB of new work later, the old system lacks nothing, because each write was passed back. Writing to a box that will be scrapped looks like a waste. It is the way back, kept up to date to the minute.",
            expert="1 TB of new writes forwarded. Source identical to target, rollback without loss."), whole=True, ms=36_000),
        beat("turned-back", "And if one has to go back", "One could turn back now", ["servers", "old"], dict(
            novice="If something is wrong, one cancels. The servers go home and find everything as they left it on the new system. The copy there is removed, and one can try again another day.",
            standard="Canceling turns the servers back to the old system, which has everything. The copy on the new one is removed.", expert="Cancel: lossless return to the source."), whole=True, ms=20_000),
        beat("the-last-button", "The button that can't be undone", "The button is pressed", ["button", "way", "old", "new"], dict(
            novice="One day somebody presses the button, because the old box has to go at some time. From then on it hears nothing more, and a day later 1 TB is missing there. Nobody can say which day is the right one. Under the map on the first "
                   "page you can try what would be lost, and when.",
            standard="After the last button nothing is passed back. A day later 1 TB is only on the new system, in yellow, and the way back is shut. Under the map on the first page you can count what turning back would cost at each stage.",
            expert="Cutover: final, source diverges by 1 TB a day here."), whole=True, ms=24_000),
    ],
)
