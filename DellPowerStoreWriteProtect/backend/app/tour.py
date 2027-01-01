"""The tour: a shared tank, eight warnings, the moment that stops everybody, and the hours after it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-last-write-stops-them-all"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk to a box that 25 servers share, on the day it is really full.", standard="Seven stops from 85 percent to 100 and back, and why the way back takes hours.",
            expert="PowerStore WPM: entry, reclaim, exit."),
    beats=[
        beat("one-tank", "One tank for 25 servers", "One box for everybody's data", ["tank", "others", "hungry"], dict(
            novice="In the middle is a tank with a hundred squares, one for each terabyte. On the left are 25 servers. They all keep their data in this one tank, and none of them sees how full it is.",
            standard="100 TB in the middle, shared by the 25 servers on the left. Each has a volume of its own, and the space behind the volumes is common.",
            expert="25 thin volumes over one 100 TB pool."), ms=20_000),
        beat("still-calm", "85 percent, and two alerts", "As full as Dell advises", ["tank", "write-doors", "bell"], dict(
            novice="85 squares are yellow, which means data. 15 are green, which means free. Two warnings have already come. That seems early. Dell advises not to go any higher than this.",
            standard="85 TB of data and 15 free. Two of the eight alerts are out, and this is the highest level that Dell advises.",
            expert="85%: the advised ceiling, two alerts."), whole=True),
        beat("eighth-alert", "One terabyte left", "The eighth alert", ["hungry", "tank", "bell"], dict(
            novice="One server, at the top left, has stored 14 terabytes more. The other 24 have hardly changed. One green square is left, and all eight warnings have been sent. Everything still works as "
                   "fast as before.",
            standard="One server has added 14 TB, and the other 24 hardly anything. 1 TB is left. All eight alerts are out, and nobody has felt a thing.",
            expert="One volume +14 TB, 1 TB left, no I/O impact yet."), whole=True, ms=26_000,
             question=question(L, dict(novice="The last free square is about to be used up. Who will be stopped from storing anything new?",
                                       standard="The last terabyte is about to go. Whose writes will be refused?", expert="At 100%: which volumes lose write access?"),
                               [(dict(novice="Only the server that took so much", standard="Those of the server that filled it", expert="The volume that grew"), False),
                                (dict(novice="All 25 servers, at the same moment", standard="Everybody's, at once", expert="All of them"), True),
                                (dict(novice="Nobody, because the box makes room by itself", standard="Nobody's, since it clears space by itself", expert="None, auto-reclaim kicks in"), False)],
                               dict(novice="The space belongs to all of them together. When there is none left, there is none for anybody.",
                                    standard="The volumes share one space, so its end is the end for all of them.", expert="Shared pool, appliance-wide state."))),
        beat(SIGNATURE_STEP_ID, "The last write stops them all", "The last space is gone", ["write-doors", "tank", "others", "hungry"], dict(
            novice="No green is left in the tank, and all 25 doors turn orange in the same moment. One server filled the box, and 24 that did nothing wrong are stopped with it. The box doesn't "
                   "pretend to take something that it can't keep. Everything that was stored before is safe, and the lower door, the one for reading, stays open.",
            standard="No free space, and all 25 volumes are read-only at once. One server filled the appliance, and the other 24 are refused with it. A write that is refused openly is better than one "
                     "that is accepted and lost. Reading goes on.",
            expert="WPM: every write fails on every volume, whoever grew. Nothing is accepted that can't be placed. Reads continue."), whole=True, ms=36_000),
        beat("deleted-not-free", "Deleted isn't free", "An old volume is deleted, and nothing opens", ["tank", "collector", "system-space", "write-doors"], dict(
            novice="Somebody has deleted five terabytes, drawn in blue. Look at the doors: still orange. The blue squares have to be collected first, and that takes hours. The collector needs "
                   "a little space for its own notes, too. If that is gone as well, nothing may be deleted at all.",
            standard="5 TB are deleted, in blue, and every door is still shut. The space counts only once it has been collected, which takes hours. The collector also needs some space itself.",
            expert="5 TB pending reclaim, 0 free: still read-only. Reclaim needs system-data space."), whole=True, ms=30_000),
        beat("open-again", "Open, and still at 95 percent", "Collected, hours later", ["tank", "write-doors"], dict(
            novice="The five squares are green, and all doors are open. 16 gigabytes would have been enough for that. But the tank is still nearly full, and the same server goes on storing.",
            standard="5 TB are free, and all volumes can be written to. It took 16 GB of them. At 95% the next refusal isn't far away.",
            expert="Exit at 16 GB; 95% is no place to stay."), whole=True, ms=20_000),
        beat("back-at-85", "Back to where the alerts began", "Two more, one at a time", ["tank", "drives", "bell"], dict(
            novice="Two more old volumes have gone, and 15 squares are free again. At the bottom right is the place for more drives. It is still empty, and filling it is what Dell recommends first. "
                   "Try under the map how little it takes to shut the doors, and how much patience it takes to open them.",
            standard="Two more volumes went, one at a time, and the appliance is at 85% again. The places for more drives are still empty. Dell recommends filling them before deleting anything.",
            expert="Back at 85% after 15 TB of deletes. Expansion remains the preferred fix."), whole=True, ms=24_000),
    ],
)
