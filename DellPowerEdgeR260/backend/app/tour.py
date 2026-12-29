"""The R260's tour: a door that will not close, then one that does, and what that cost."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-door-closes"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk around a cabinet on the wall, to find out why a server got shorter and what it lost on the way.",
            standard="Seven stops through a 600 mm cabinet with two servers, up to the one that lets the door close.", expert="R260 in a shallow cabinet: depth against LFF bays."),
    beats=[
        beat("the-cabinet", "A cabinet with a door and a back wall", "A cabinet on the wall", ["door", "rail"], dict(
            novice="You are looking down into a metal cabinet on an office wall. The door is on the left, the wall on the right. A server is pushed in from the left until it touches the front "
                   "rail. From there to the back wall there are 600 millimetres, and everything has to fit into them.",
            standard="A shallow wall cabinet from above, with 600 mm between its front rail and its back wall. The server, its plugs and the bend of its cables share that length.",
            expert="600 mm, rail to wall, shared by chassis and cable bend."), ms=20_000),
        beat("same-scale", "Two servers, one scale", "Two servers, drawn to the same scale", ["r250", "r260"], dict(
            novice="Here are two servers for the same job, both starting at the front rail. The older one reaches almost to the wall. The newer one stops well short of it.",
            standard="The R250 and its successor, the R260, drawn to one scale. Both start at the front rail. What matters is where they end.",
            expert="R250 and R260 aligned at the flange."), whole=True, ms=18_000),
        beat("holding-a-disk", "A drawer or a cable", "Two ways to hold a disk", ["old-disks", "drives", "join"], dict(
            novice="Keep one more thing in mind. A disk can sit in a drawer and slide out while the server works, or it can hang on cables inside. The older server had four large disks in drawers. The newer "
                   "one has only small drives in drawers.",
            standard="Large disks slid out of the front of the R250. On the R260 only the small drives do. Its two large ones are on cables behind the front panel. This comes back at the end.",
            expert="LFF hot-swap on the R250; SFF only on the R260."), whole=True),
        beat("the-old-one", "Not enough for the cables", "The older server goes in", ["old-gap", "door", "r250"], dict(
            novice="The older server goes in first. Behind it, 37 millimetres are left. The cables need about 75. Something has to give, so the server stands too far forward and the door stays open.",
            standard="The R250 leaves 37 mm behind it, and the cables need 75. The server stands 38 mm too far forward and the door does not close. Now the shorter one takes its place.",
            expert="R250: 37 mm against 75. Door open."), whole=True, ms=24_000,
             question=question(L, dict(novice="The newer server is 102 millimetres shorter. When it takes the older one's place, will the door close?",
                                       standard="The R260 is 102 mm shorter. In the same cabinet, with the same cables, does the door close?", expert="R260, 102 mm shorter: does the door shut?"),
                               [(dict(novice="No, the cables are still squeezed a little", standard="No, still short of room", expert="No"), False),
                                (dict(novice="Yes, and there is still some room left over", standard="Yes, with room left over", expert="Yes, with slack"), True),
                                (dict(novice="Yes, but only just, with nothing left over", standard="Yes, with nothing to spare", expert="Just, zero slack"), False)],
                               dict(novice="The cables had 37 and now have 139 millimetres. They need 75, so 64 are left over.",
                                    standard="37 and 102 make 139 mm. The cables take 75 and leave 64.", expert="37 + 102 - 75 = 64 mm."))),
        beat(SIGNATURE_STEP_ID, "The door closes", "The shorter one goes in", ["r260", "last-34", "cables", "spare", "door"], dict(
            novice="The newer server ends here. Blue is the room the cables need, and green is what is left after that. The door closes. Nothing about this server is faster. It is a hand's width "
                   "shorter, and that is why it can live in this cabinet and the other one cannot.",
            standard="The R260 takes 461 of the 600 mm. The cables get 75 and 64 are left, so the door closes. No figure for speed is involved. A hand's width of length decides which server "
                     "this office can use.",
            expert="461 + 75 + 64 = 600. Door shut. Depth is the deciding spec."), whole=True, ms=34_000),
        beat("large-disks", "Shorter still, with large disks", "The build with large disks", ["drives", "join", "supply", "last-34", "spare"], dict(
            novice="The same server can be had with two large disks and a fixed power supply. It is shorter again, and 98 millimetres are left. But look at the second block from the front. The disks "
                   "are now held by a cable.",
            standard="With the fixed supply the case ends at 427 mm, and 98 are left. The two large disks in this build are on cables.",
            expert="Cabled PSU and LFF: 427 mm, 98 spare."), whole=True, ms=20_000),
        beat("the-bill", "What the short case costs", "A large disk dies", ["drives", "supply", "door"], dict(
            novice="A year later one of the large disks dies. It has no drawer. The server is switched off, taken out and opened, and the office waits. If you want large disks and have a deep cabinet, buy "
                   "a longer server. If you are short of room, take the small drives, and this never happens to you.",
            standard="A large disk on cables can only be changed with the server off and open. Small drives avoid that, and so does a longer server in a deeper cabinet. Measure your own cabinet under "
                     "the map on the first page.",
            expert="LFF swap needs downtime. Go SFF, or go deeper."), whole=True, ms=26_000),
    ],
)
