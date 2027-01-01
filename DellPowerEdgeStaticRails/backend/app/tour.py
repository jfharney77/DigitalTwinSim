"""The static rails' tour: up to the order that fits everywhere, and the fan that shows what it cost."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "everything-fits-nothing-opens"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk past three racks, to see why somebody would want a shelf where they could have a drawer.", standard="Seven stops at three racks, from one order of rails to the next.",
            expert="Static, sliding and combo rails across three racks."),
    beats=[
        beat("three-racks", "Three racks from the side", "Three racks that are not alike", ["rack-deep", "rack-shallow", "rack-two-post"], dict(
            novice="These are three racks, the steel frames that servers are fixed to, seen from the side. The first is shallow, the second is deep, and the third has only two posts. Twelve servers are waiting for their rails.",
            standard="Three racks from the side: a shallow one, a deep one and one with only two posts. Twelve servers are to go in.", expert="4-post deep, 4-post shallow, 2-post. 12 hosts."), ms=20_000),
        beat("three-rails", "Each rail has a range", "Each rail has its own range", ["mark-shallow", "mark-deep", "rail-sliding", "rail-combo", "rail-static"], dict(
            novice="At the bottom are the three kinds of rail, drawn to scale. Each bar shows how far apart the posts may stand. The yellow marks are our two racks with four posts, each under its rack. Look straight down from a mark and see which bars it meets.",
            standard="The three bars are the distances that each rail can bridge on an R760. The marks at 620 and 740 mm are the two racks with four posts.", expert="Ranges against 620 and 740 mm."), whole=True, ms=24_000),
        beat("the-drawer", "The drawer fits only one rack", "Sliding rails for all twelve", ["rack-deep", "rack-shallow", "rack-two-post", "rail-sliding"], dict(
            novice="First somebody orders sliding rails for all. Eight servers go into the deep rack like drawers. In the other two racks these rails don't fit, and four servers are left over.",
            standard="Sliding rails for all twelve: the deep rack takes eight, and the shallow one and the two posts take none.", expert="Sliding: 8 mounted, 4 homeless."), whole=True, ms=21_000),
        beat("the-second-order", "Static ones are ordered instead", "Sliding rails for all twelve", ["rail-static", "rack-two-post"], dict(
            novice="So the rails are sent back and static ones are ordered. Look at the lowest bar. It reaches both yellow marks, and this kind also holds on two posts. It looks as if every problem were solved.",
            standard="Static rails are ordered in their place. Their range covers both marks, and on two posts they are the only kind that Dell lists.", expert="Static covers 620, 740 and the 2-post."), whole=True, ms=24_000,
             question=question(L, dict(novice="In the rack with two posts, a fan under a server's lid is to be changed while the server stays in the rack. Which rail makes that possible?",
                                       standard="On two posts, a server is to be opened without leaving the rack. Which rail allows it?", expert="In-rack lid access on a 2-post: which rail?"),
                               [(dict(novice="The sliding rail, because it lets the server come out", standard="The sliding one", expert="Sliding"), False),
                                (dict(novice="The static rail, because it is the one that fits", standard="The static one", expert="Static"), False),
                                (dict(novice="None. Only the static rail fits there, and it doesn't slide", standard="None: only the static one fits, and it doesn't slide", expert="None"), True)],
                               dict(novice="What slides doesn't fit on two posts, and what fits doesn't slide.", standard="On two posts Dell lists only the static rail, and a server on it can't be drawn out.", expert="2-post is static only; static has no extension."))),
        beat(SIGNATURE_STEP_ID, "Everything fits, and nothing opens", "Static rails for all twelve", ["rack-deep", "rack-shallow", "rack-two-post", "rail-static"], dict(
            novice="All twelve servers are blue now. Each has its place, and each is running. But they lie there like books in a tight pile. The lid of each is under the one above it, and none can be pulled out. The order that fits everywhere is also the one with "
                   "which nothing can be reached.",
            standard="Twelve of twelve are mounted, and none can be opened in its rack. Before it was eight that could be opened and four without a place. The static rail has traded the one for the other, and on the day of the delivery nobody notices.",
            expert="12 mounted, 0 serviceable in rack, against 8 and 4 with sliding rails. Fit was bought with access."), whole=True, ms=35_000),
        beat("a-fan-in-march", "In March somebody notices", "In the deep rack a fan fails", ["table", "rack-deep", "running", "cables"], dict(
            novice="A fan breaks under a lid in the deep rack. The server is switched off, ten cables are pulled, and it is carried to a table. The new fan goes in there, and then everything goes back the same way.",
            standard="A failed fan in the deep rack: one server off, ten cables pulled, and the work done on a table. In this rack a sliding rail would have fitted.", expert="One fan: host down, 10 cables, bench. Sliding would have fitted here."), whole=True, ms=23_000),
        beat("rack-by-rack", "Choose rack by rack", "A third kind for the shallow rack", ["rack-deep", "rack-shallow", "rack-two-post", "rail-combo"], dict(
            novice="In the end each rack has its own rails. The deep one has drawers. The shallow one has a third kind that also slides. Only the two servers on two posts stay on a shelf. So measure the rack before you order, and take the shelf only where nothing else "
                   "holds.",
            standard="Sliding rails in the deep rack, combo rails in the shallow one, static rails on two posts: ten of twelve can be opened in place. The rack decides about the rail, so measure it first, and measure the depth behind it too.",
            expert="Per rack: sliding, combo, static. 10 of 12 serviceable. Measure posts and depth first."), whole=True, ms=27_000),
    ],
)
