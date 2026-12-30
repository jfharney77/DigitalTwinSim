"""The rack controller's tour: a dry floor or a clean stop, and a clock between the two."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "dry-floor-or-clean-stop"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through the first two minutes of a leak, and past the small box that decides what happens in them.",
            standard="Six stops through a leak in a water-cooled rack, up to the moment when the valves close.", expert="IRC: leak, watchdog, valves."),
    beats=[
        beat("water-in-the-rack", "A rack that needs its water", "Water instead of fans", ["servers", "valves", "pipes"], dict(
            novice="Here are 36 computers, one square for each. Water runs through two valves and a set of pipes to cool them. If the water stops, they have to stop as well.",
            standard="36 servers, cooled with water through two valves. Without water they can't go on.", expert="36 DLC nodes behind two isolation valves."), ms=20_000),
        beat("rope-and-clock", "A rope, a box and a clock", "A rope that feels water", ["rope", "controller", "clock"], dict(
            novice="The rope on the floor feels water. The box in the middle listens to it and can close the valves. The clock says how long it waits before it does.",
            standard="The rope reports wet or dry, and the controller can close the valves. Its clock can be set to anything from 0 to 300 seconds.", expert="Rope in, valves out, watchdog 0 to 300 s."), whole=True, ms=20_000),
        beat("dry-at-any-price", "Without waiting", "Clock at zero: the water stops at once", ["servers", "valves", "rope", "clock"], dict(
            novice="It leaks. The clock was set to zero, so the valves close in the same second. The floor is dry. And every one of the 36 computers was stopped in the middle of what it was doing.",
            standard="With the clock at 0, the floor stays dry and all 36 servers are stopped at work.", expert="0 s: 0 l, 36 unclean."), whole=True, ms=22_000),
        beat("it-drips", "Let it drip for a while", "Clock at 120: it drips, and nothing closes", ["servers", "console", "clock", "rope"], dict(
            novice="The same leak again, with the clock at 120 seconds. Water drips on the floor and the valves stay open. Meanwhile a program on another computer tells the servers to save their work and switch off. After thirty "
                   "seconds a third of them are done.",
            standard="Now the clock is at 120 seconds. The valves are open, it drips, and a console shuts the servers down one after another. After 30 seconds 12 of 36 are off.",
            expert="120 s set, t = 30: 12 of 36 off, 0.25 l."), whole=True, ms=28_000,
             question=question(L, dict(novice="Suppose the clock is set to 300 seconds. After 60 seconds the console tells the controller that every server is off. When do the valves close?",
                                       standard="The clock is set to 300 seconds. After 60 the console reports that every server is off. When do the valves close?", expert="Watchdog 300 s, all off reported at t = 60. Valves close when?"),
                               [(dict(novice="At once, after 60 seconds", standard="After 60 seconds", expert="t = 60"), True),
                                (dict(novice="After 300 seconds, because that is what was set", standard="After 300 seconds", expert="t = 300"), False),
                                (dict(novice="When somebody comes and closes them", standard="When a person comes", expert="On manual action"), False)],
                               dict(novice="The clock is only there to give the servers time. When they are all off, there is nothing left to wait for.",
                                    standard="Dell's guide says that the controller acts immediately once the console confirms the shutdown.", expert="End-watchdog resumes the actions immediately."))),
        beat(SIGNATURE_STEP_ID, "A clean stop, paid for in water", "All off after 90 seconds, and then it closes", ["servers", "valves", "clock", "rope"], dict(
            novice="After ninety seconds all 36 are green: they saved their work and switched off. The console says so, and the valves close, half a minute before the clock would have run out. On the floor are three quarters of a "
                   "liter. You couldn't have both, a dry floor and a clean stop. Somebody chose, long before it leaked, by setting a clock.",
            standard="At 90 seconds the last server is off, the console reports it, and the valves close 30 seconds early. All 36 stopped cleanly, for 0.75 liters on the floor. A dry floor and a clean stop weren't both to be "
                     "had, and whoever set the clock had chosen.",
            expert="t = 90: 36 clean stops, 0.75 l, valves closed on the end signal."), whole=True, ms=36_000),
        beat("when-nobody-speaks", "When nobody speaks", "Nobody answers, and it closes anyway", ["servers", "console", "clock", "rope"], dict(
            novice="One night the console is down. Nobody tells the servers anything, and at 120 seconds the valves close by themselves. A liter on the floor, and all the work lost. A long clock is worth something only if "
                   "somebody uses the time. But at least it ends by itself.",
            standard="With the console down, the 120 seconds bring one liter on the floor and 36 servers stopped at work, the worst of both. The clock ends the leak by itself. If nobody will use it, set it to 0.",
            expert="Mute console: 1 l and 36 unclean. Watchdog bounds the leak; it doesn't save the work."), whole=True, ms=28_000),
    ],
)
