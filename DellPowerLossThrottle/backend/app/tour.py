"""The tour of the brake: up to the minute in which both lights are green and it is still on."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "both-lights-green-and-the-brake-is-on"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short story about a cord that was out for one minute, and a server that didn't get over it.",
            standard="Seven stops: two supplies, a brake that saves the server, and an alarm that somebody has to take back.", expert="PSU loss throttle, and the iDRAC10 clear bug."),
    beats=[
        beat("two-horses", "Two supplies pull together", "Two supplies, each with a cord of its own", ["supply-a", "supply-b", "server"], dict(
            novice="On the left are two power supplies, each with its own cord. In the middle is the server that they feed. It would like 1,000 watts. Each supply can give 800. Together they are more than enough, and one alone isn't.",
            standard="Two supplies of 800 W feed a server that wants 1,000. Together they have room to spare. One alone falls short by 200.",
            expert="2 × 800 W for 1,000 W."), ms=20_000),
        beat("a-wire-for-the-alarm", "A wire for the alarm", "A wire that can only call brake", ["idrac", "alarm", "brake"], dict(
            novice="Below the server runs a wire for an alarm. If a supply is lost, it is raised, and the processors slow down in the same moment. No program would be quick enough. At the left end sits a small computer called iDRAC.",
            standard="A lost supply raises an alarm, and the processors brake at once, faster than any program could. iDRAC, on the left, is the computer that looks after it.",
            expert="Alert to throttle in hardware, iDRAC supervising."), whole=True),
        beat("cord-out", "Somebody pulls the wrong cord", "Cord B is out", ["outlet-b", "alarm", "brake", "server"], dict(
            novice="Cord B is out. The alarm is raised, the brake is on, and the server gets by with the 800 watts of supply A. The dashed box is what it has to do without. It is slower, and it is still running. The brake has done its job.",
            standard="Without cord B the alarm goes up and the brake comes on. 800 W arrive, 200 are held back, and the server stays up. This is what the brake is for.",
            expert="B lost, throttle active, 800 W on A."), whole=True),
        beat("all-clear", "The cord is back", "The cord is back, and the alarm is taken back", ["idrac", "alarm", "work"], dict(
            novice="A minute later somebody puts the cord back. On this server iDRAC takes the alarm back, the brake lets go, and the server is as quick as before. Now think of a second server, next to this one.",
            standard="The cord is back after a minute, iDRAC takes the alarm back, and the server is at full speed. The server beside it went through the same minute.",
            expert="Alert cleared, full speed. Now consider its neighbor."), whole=True, ms=26_000,
             question=question(L, dict(novice="The server beside it has been a fifth slower since Tuesday. All its lights are green. What would you ask first?",
                                       standard="A server has been a fifth slower since Tuesday, with all lights green. What do you ask first?", expert="20% slower since Tuesday, PSUs green. First question?"),
                               [(dict(novice="Whether somebody was in the server room on Tuesday", standard="Who was in the server room on Tuesday", expert="Was a PSU feed pulled on Tuesday?"), True),
                                (dict(novice="Whether its disks are full", standard="Whether the disks are full", expert="Disks full?"), False),
                                (dict(novice="Whether it needs more memory", standard="Whether it is short of memory", expert="Short of memory?"), False)],
                               dict(novice="Full disks and too little memory make a server slower bit by bit. A loss that begins at a certain minute points to something that happened in that minute.",
                                    standard="Disks and memory fill up gradually. A drop at one moment points to an event in that moment.", expert="A step change has an event behind it."))),
        beat(SIGNATURE_STEP_ID, "Both lights green, and the brake is on", "The cord is back, and the alarm stays", ["light-a", "light-b", "alarm", "brake", "work"], dict(
            novice="This server had the earlier firmware. The cord is back, and both lights at the top right are green, as on any ordinary day. But look at the bottom: the alarm is still raised, and the brake is still on. Nobody has taken it back. "
                   "Each supply gives 400 watts and could give twice as much. Nothing will end this by itself, and no light tells anybody.",
            standard="With the earlier firmware the alarm stays raised. Both lights are green, each supply is at half of what it can do, and 200 W are still held back. There is nothing wrong with the power any more. The news just never reached the "
                     "brake.",
            expert="Alert latched. 400 + 400 W with 800 W headroom, CPUs throttled, LEDs green."), whole=True, ms=36_000),
        beat("what-it-costs", "What it costs to get rid of it", "Off the mains once", ["outlet-a", "outlet-b", "alarm", "firmware"], dict(
            novice="There are two ways out. The server can lose all its power once, by hand or by command, and then the alarm is gone. But it has to stop for that, and the next pulled cord brings it back. Or iDRAC gets the newer firmware, 1.10.17.00, "
                   "which takes the alarm back by itself.",
            standard="Taking all power away once clears the alarm, and the server has to stop for it. The lasting cure is iDRAC10 firmware 1.10.17.00. And with supplies so large that one is enough, nothing has to be braked in the first place.",
            expert="AC cycle to clear, 1.10.17.00 to fix, FR-sized PSUs to avoid throttling."), whole=True, ms=28_000),
    ],
)
