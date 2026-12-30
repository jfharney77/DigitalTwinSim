"""The 1200T's tour: up to the day when everything stops beside a complete copy, and the way out of it."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "who-gives-way"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short story about two buildings that hold the same data, and about what each does when it hears nothing from the other.",
            standard="Eight stops with two PowerStore arrays and one volume, through a cut line and a fire.", expert="Metro Volume: polarization, preferred loss, witness."),
    beats=[
        beat("two-buildings", "Two buildings, the same work", "Two buildings, each with an array", ["site-a", "site-b"], dict(
            novice="Here are two buildings of one company. In each stands a storage machine, a PowerStore, and beside it 50 virtual machines do the company's work. Each green square is one.",
            standard="Two sites, each with a PowerStore 1200T and 50 virtual machines, one to a green square.", expert="Two sites, 1200T and 50 VMs each."), ms=18_000),
        beat("one-volume", "One volume, lying in both", "One volume in both places", ["volume", "link", "array-a", "array-b"], dict(
            novice="The long bar at the bottom is the data. It lies in both buildings and is the same on both sides, always. Nothing counts as saved until both have it.",
            standard="One volume on two arrays. Both sides take writes, and a write counts only when both have stored it.", expert="Active/active, synchronous ack."), whole=True, ms=18_000),
        beat("settled-beforehand", "A goes on, B gives way", "Settled beforehand", ["flag-a", "flag-b"], dict(
            novice="If the two ever lose touch, only one may go on, or there would soon be two versions of everything. It was settled on the first day: A goes on, and B gives way.",
            standard="If they lose each other only one may go on. A is preferred, so A goes on and B gives way.", expert="A preferred, B non-preferred."), whole=True, ms=20_000),
        beat("the-cut-line", "First, a cut cable", "A digger cuts the line", ["link", "array-b", "machines-b"], dict(
            novice="A digger cuts the cable between the buildings. Both are fine, and each hears only silence. The rule is applied: A goes on, B stops, and nothing gets mixed up. The machines from B are "
                   "started again in A a little later. So far the rule looks clever.",
            standard="The line is cut. Each side hears silence, A goes on and B stops. The machines from B are started again at A. The rule has done its job.", expert="Link loss: A continues, B unavailable, HA restarts at A."),
             whole=True, ms=28_000,
             question=question(L, dict(novice="Now a worse day. Building A, the one that was to go on, burns down. B has every byte, and there is nobody to ask. What do the machines in B find when they look for "
                                              "their disk?",
                                       standard="Now the preferred site burns down. The other array has every byte. There is no witness. What do its servers see?", expert="Preferred array lost, no witness. State at B?"),
                               [(dict(novice="Everything as usual, because B has all the data", standard="Nothing has changed", expert="Online"), False),
                                (dict(novice="No disk at all, because B has stopped", standard="The volume is offline", expert="Unavailable"), True),
                                (dict(novice="An older version of the data", standard="An older copy", expert="Online at an earlier point"), False)],
                               dict(novice="All B can tell is that A is silent. That was also so when the cable was cut, and then B had to stop. So it stops again.",
                                    standard="From B's side a fire at A and a cut line look the same. The rule for silence is to stop.", expert="B cannot distinguish site loss from link loss, so it polarizes off."))),
        beat(SIGNATURE_STEP_ID, "Everything stops beside a complete copy", "The preferred building burns", ["array-b", "volume", "running", "copies"], dict(
            novice="Look at the bar at the bottom. The left half has burned. The right half is whole, with everything that was ever saved, and it is blue and not green, because B has shut it. B isn't broken. It hears silence, "
                   "it was told what to do in silence, and it does that. All 100 machines stand still beside data that is complete. And B is right to do so. If the cable had been cut "
                   "and B had gone on, the damage would be worse than a wait.",
            standard="A is gone. B has a complete copy and keeps it shut, because silence means give way. No byte is lost and none of the 100 machines runs. By everything B can know, that is the right thing to "
                     "do. Somebody has to come and tell it that A is really gone.",
            expert="0/0/100 at RPO 0. Correct by the rule: B can't tell site loss from partition. Manual promote only."), whole=True, ms=38_000),
        beat("a-third-place", "Somebody who can hear both", "The same fire, with a witness", ["witness", "array-b", "machines-b"], dict(
            novice="Now the same fire with a small helper in a third place, the witness. It hears that A is gone and that B is there, and tells B to go on. The machines there keep running, and those from A are started beside them.",
            standard="With a witness at a third site B gets its answer: A is gone for the witness too. B goes on and all 100 machines run there.", expert="Engaged witness: B online, 0/100/0."),
             whole=True, ms=24_000),
        beat("the-price", "The price is paid on quiet days", "What it costs on every other day", ["link", "volume"], dict(
            novice="On all the other days, everything that is saved waits for the trip to the other building and back. Over 50 km that is at least half a thousandth of a second, and Dell allows "
                   "at most five. Under the map on the first page you can choose a bad day, and move the witness into building A to see why that is a poor idea.",
            standard="Every write waits for the round trip: half a millisecond at 50 km, and Dell's limit is 5. Under the map on the first page, try a witness in building A, or a line that breaks before the "
                     "fire.",
            expert="≥ 0.5 ms per write at 50 km, 5 ms RTT cap. Try witness-in-A and link-then-site in the what-if."), whole=True, ms=26_000),
    ],
)
