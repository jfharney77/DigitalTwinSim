"""The tour of the Ansible modules: up to the run in which nothing happens, and what a wrong word does."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "twice-is-the-same-as-once"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past one file and 200 servers, to see why it is good news when nothing happens.",
            standard="Seven stops with one file and 200 servers, up to the run that changes nothing and the word that changes everything.", expert="Idempotent runs over 200 hosts, and their two edges."),
    beats=[
        beat("three-parts", "A file, a computer, 200 servers", "A file, a computer and 200 servers", ["file", "computer", "fleet"], dict(
            novice="On the left is a short text. In the middle is a computer that reads it. On the right are 200 servers, one square each. Somebody has to keep all of them set up alike.",
            standard="A file on the left, the computer that runs it in the middle, and 200 servers on the right. The program and Dell's add-on are free, and nothing is installed on the servers.",
            expert="Playbook, control node, 200 hosts through iDRAC."), ms=20_000),
        beat("a-wish-not-a-step", "A wish and not a step", "The file says how, not what to do", ["boot", "profile", "clock", "account", "moment"], dict(
            novice="Read the lines. Each says how something should be. None says do this, then do that. The bottom line is about when, and since nobody chose, it means now.",
            standard="Every line is a setting and its value. There is no order of work in it. The last line, when a change takes hold, was left alone and so means now.",
            expert="Declared values. apply_time defaults to Immediate.")),
        beat("look-first", "Look, and touch nothing", "A trial run touches nothing", ["looking", "fleet", "count-different"], dict(
            novice="A trial run only looks. Orange squares are servers that differ from the file, 35 of them. The five grey ones do not answer. Nothing has been changed.",
            standard="The trial finds 35 servers that differ, in orange, and five that cannot be reached, in grey. It has changed nothing.",
            expert="Check mode: 35 would change, 5 unreachable."), whole=True),
        beat("eleven-in-the-morning", "Thirty-five restarts at eleven", "The real run, in the middle of the day", ["changing", "fleet", "restarts", "moment"], dict(
            novice="The real run sets those 35 right, in yellow. Each has to restart for it, and it does so at once, because the file did not say otherwise. That is the first thing to watch out for.",
            standard="35 servers are changed and restart at eleven in the morning, because the file left the moment open. They go five at a time.",
            expert="35 changed, 35 immediate reboots, forks of 5."), whole=True, ms=28_000,
             question=question(L, dict(novice="Imagine this run had broken off half way. Some servers are done and some are not. What do you do?",
                                       standard="Suppose the run had stopped half way through the 200. What do you do next?", expert="The run dies mid-fleet. Next move?"),
                               [(dict(novice="Find out which servers were done, and do the others", standard="Find out which were done", expert="Reconstruct what finished"), False),
                                (dict(novice="Run the whole thing again, on all of them", standard="Run it again on all 200", expert="Rerun on all"), True),
                                (dict(novice="Undo what was done, and then start afresh", standard="Undo it first, then start over", expert="Roll back, then rerun"), False)],
                               dict(novice="Run it again. It looks at each server first, so the ones that are done are left alone.",
                                    standard="Run it again. Those already right are looked at and left alone, so there is nothing to work out and nothing to undo.", expert="Rerun: converged hosts are no-ops."))),
        beat(SIGNATURE_STEP_ID, "Twice is the same as once", "The same run again changes nothing", ["looking", "changing", "fleet", "restarts"], dict(
            novice="Here is the same run a second time. The blue line shows it looking at every server. The other half of the computer has nothing to do. No server restarts. It looks like a step in which nothing happens, and that is "
                   "what it is worth. Nobody has to remember what was done, and nobody can do it twice by mistake.",
            standard="The same file, run again. It looks at all 195 servers in reach and changes none, and the count of restarts stays at zero. This is what asking for a state buys: the second run is free, so nobody needs a list "
                     "of what was finished.",
            expert="Second pass: reads only, zero changes, zero reboots. State, not steps."), whole=True, ms=36_000),
        beat("one-wrong-word", "A mistake is a state too", "One wrong word reaches everybody", ["profile", "fleet", "restarts"], dict(
            novice="Now the price. One word in the file is wrong. The program can't tell. All 200 servers restart and become exactly what the file says. The counters are perfect and the servers are wrong.",
            standard="The price of being believed: one wrong word, and all 200 servers restart into it. The counters report a success.",
            expert="Valid wrong value, 200 hosts converge on it. The recap is clean."), whole=True, ms=28_000),
        beat("try-and-say-when", "Two habits", "Try it first, and say when", ["moment", "fleet", "count-different"], dict(
            novice="Two habits protect you. Do a trial first: it says 200 would change, and that number is a warning. And write down when. Then nobody is disturbed, though the servers stay wrong until they are restarted.",
            standard="Two habits cover both edges. A trial run would have said 200. A line that says when keeps the restarts out of the working day, at the price of servers that stay different until then.",
            expert="Check mode first, and set apply_time. OnReset trades reboots for lingering drift."), whole=True, ms=26_000),
    ],
)
