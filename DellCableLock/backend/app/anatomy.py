"""One desk with its slots drawn large, the two boxes of locks under it, and all 300 things below. Slots are to scale with each other."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, STANDARD_MM, WEDGE_MM
from .leveling import L

#: Map units for each millimetre of a slot.
SCALE = 2.5


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _slot(id: str, parent: str, mm: tuple[float, float], x: float, desc: dict[str, str]) -> IdeaRegion:
    name = "Wedge slot, 4.8 x 3.2 mm" if mm == WEDGE_MM else "Standard slot, 6.4 x 3.2 mm"
    return _r(id, "slot", name, (x, 6.5, mm[0] * SCALE, mm[1] * SCALE), desc, parent=parent)


_MANY = {"laptops": ("laptop", "Most of them have a wedge slot, and a thin tablet has none."), "docks": ("dock", "They take either kind of lock."), "monitors": ("monitor", "They take only the standard kind.")}


def _all(what: str, label: str, x: float) -> IdeaRegion:
    one, extra = _MANY[what]
    return _r(f"all-{what}", "count", label, (x, 38, 30, 17), dict(
        novice=f"One square for each {one} in the office. Green is held. Orange is loose and has a lock lying beside it that doesn't fit. Empty has no lock. {extra}",
        standard=f"All 100 {what}, one square each. Green: held. Orange: loose, with a lock that doesn't fit. Empty: no lock. {extra}",
        expert=f"100 {what}: secured, mismatched, bare."), grid=[20, 5])


REGIONS = [
    _r("laptop", "thing", "Laptop", (2, 2, 16, 15), dict(
        novice="The laptop on the desk. It is the thing that is easiest to put into a bag.",
        standard="The laptop. Most of today's models have a wedge slot, on the left or the right side.",
        expert="Laptop, wedge slot on most current models.")),
    _slot("laptop-slot", "laptop", WEDGE_MM, 4, dict(
        novice="A small hole in the side of the laptop, drawn very large here. It is short, because laptops have become thin. Only a wedge lock holds in it.",
        standard="The wedge slot, 4.8 x 3.2 mm. Locks for it are marked Wedge, Noble Wedge or N17.",
        expert="Noble Wedge, N17.")),
    _r("dock", "thing", "Dock", (22, 2, 36, 15), dict(
        novice="The small box that joins the laptop to the monitor and the keyboard. Many docks from Dell have both kinds of hole side by side.",
        standard="The docking station. The WD19 series, WD22TB4, WD25 and SD25 have both slots, and either may be used.",
        expert="WD19, WD22TB4, WD25, SD25: both slots.")),
    _slot("dock-wedge", "dock", WEDGE_MM, 24, dict(
        novice="The short hole of the dock. The same lock that holds the laptop holds here too.",
        standard="The dock's wedge slot, the same as the laptop's.",
        expert="Dock, wedge position.")),
    _slot("dock-standard", "dock", STANDARD_MM, 40, dict(
        novice="The long hole of the dock, the same as the monitor's. One lock in either of the two is enough.",
        standard="The dock's standard slot. One lock in either slot holds the dock.",
        expert="Dock, K-Slot position.")),
    _r("monitor", "thing", "Monitor", (62, 2, 20, 15), dict(
        novice="The screen on the desk. Its hole is at the lower edge or at the back.",
        standard="The monitor. Its slot, at the lower edge or at the back, is of the Kensington kind.",
        expert="Monitor, K-Slot, position by model.")),
    _slot("monitor-slot", "monitor", STANDARD_MM, 64, dict(
        novice="A longer, straight hole. The lock for it ends in a T that is pushed in and turned. A wedge lock goes in and comes out again.",
        standard="The standard slot, 6.4 x 3.2 mm, often called a Kensington slot. A wedge lock doesn't hold in it.",
        expert="Kensington K-Slot.")),
    _r("passer-by", "person", "Somebody who walks past", (86, 2, 12, 15), dict(
        novice="Anybody who comes through the office and has a free hand. What isn't held can be taken. A cable stops somebody in passing. It doesn't stop somebody with a tool and time.",
        standard="Drawn here: anyone who can take what isn't held. A cable lock is meant for this case, and not for somebody with a tool and time.",
        expert="Opportunistic theft.")),
    _r("wedge-locks", "box", "Wedge locks bought", (2, 23, 34, 9), dict(
        novice="The box with the locks for the short hole. They hold laptops and docks.",
        standard="Wedge locks, $24.99 each in the story. They fit laptops and docks.",
        expert="N17 locks, $24.99.")),
    _r("spare-locks", "box", "Locks that hold nothing", (42, 23, 14, 9), dict(
        novice="Locks that were paid for and fit nowhere in this office, or for which nothing is left to hold.",
        standard="Locks that were bought and hold nothing, because everything that is still loose has another slot or none.",
        expert="Idle inventory.")),
    _r("standard-locks", "box", "Standard locks bought", (62, 23, 20, 9), dict(
        novice="The box with the locks for the long hole. They hold monitors and docks.",
        standard="Locks with a T for the standard slot, $32.99 each in the story. They fit monitors and docks.",
        expert="T-bar locks, $32.99.")),
    _r("bill", "box", "Spent on locks", (86, 23, 12, 9), dict(
        novice="What all the locks have cost so far.",
        standard="The sum so far, at the prices in Dell's list.",
        expert="Spend to date, list price.")),
    _all("laptops", "All 100 laptops", 2), _all("docks", "All 100 docks", 35), _all("monitors", "All 100 monitors", 68),
]

ANATOMY = IdeaAnatomy(
    id="cable-lock", name="Dell cable lock", tagline="A cable that holds a laptop to the desk, and the two slots it may meet there",
    height=57, left_caption="One desk, and below it all 100", right_caption="What can be carried off",
    kind_labels={"thing": "things on a desk", "slot": "slots, drawn to scale", "person": "not a part", "box": "locks", "count": "a count of the office"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Nearly everything on an office desk has a small hole for a lock. A cable goes in, the other end goes round the leg of the desk, and nobody can walk away with the thing. But there are two kinds of hole, and they look the same. Laptops have a short one, because "
               "they have become so thin. Monitors have a longer one. Many docks have both. An office that buys one kind for everything ends up with as many locks as things, and a third of the things can still be carried off. So look at the holes before "
               "you order.",
        plain="Cable locks fit one of two slots that look alike. Laptops mostly have one kind, monitors have the other, and many docks have both. If you buy a single kind for a whole office, every monitor stays loose.",
        standard="Dell devices have two kinds of security slot. Most laptops have a wedge slot of 4.8 x 3.2 mm, monitors a standard one of 6.4 x 3.2 mm, and many docks have both. A lock fits only its own. An office with 100 desks that buys 300 wedge locks holds 200 "
                 "of its 300 things. Counted by slots, 200 of one kind and 100 of the other hold them all.",
        technical="Wedge slots take locks marked Wedge, Noble Wedge or N17. Kensington slots on monitors and most desktops take a T-bar. WD19, WD22TB4, WD25 and SD25 docks carry both. Universal locks with interchangeable heads cover either at a higher price. Some thin "
                  "devices have no slot, and none can be added.",
        expert="N17 for laptops, K-Slot for monitors, either for docks. Order by slot count, or universal heads at $38.99."),
    stats=[Stat(label="Wedge slot", value="4.8 x 3.2 mm: most laptops"), Stat(label="Standard slot", value="6.4 x 3.2 mm: monitors, most desktops"), Stat(label="Many docks", value="both slots, use either"),
           Stat(label="Tablets and very thin devices", value="some have none"), Stat(label="Locks with heads to change", value="$38.99 in Dell's list"), Stat(label="In this story", value="100 desks, 300 things")],
)
