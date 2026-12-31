"""A rack that may stand with eight servers in it and may be rolled with six.

The ledger splits what the rack may carry standing into the rack, its servers, the
rest of the equipment and what is free. What may be rolled is a second, lower limit.
"""

from __future__ import annotations

import math

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, bar, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DISK_KG, DISKS, FIT, GEAR_KG, RACK_KG, ROLLING_KG, SERVER_KG, STANDING_KG
from .leveling import L

ACT_PHASE = "load"
ACT_TITLE = "Fill the rack, and watch two limits"
INTRO = L(
    novice="This server holds a hundred disks and weighs as much as two grown people. Eight of them fit in one rack, which is a tall metal cabinet on wheels. The rack has two limits: how much it may "
           "carry standing still, and how much while it is rolled. Watch which one is reached first.",
    standard="An XE7100 with its 100 disks weighs up to 143 kg, and eight fit in a rack. The rack carries 1,360 kg standing and only 1,020 while it is moved. Between those two numbers lie the "
             "seventh server and the eighth.",
    expert="8 × 143 kg in 42U. Static rating 1,360 kg, dynamic 1,020 kg. Count 7 crosses the dynamic one.")


def server_kg(disks: int) -> float:
    """One server with this many of its disks in it."""
    return SERVER_KG - (DISKS - disks) * DISK_KG


def equipment(servers: int, disks_out: int, gear: int) -> int:
    """What is in the rack, without the rack itself: the figure for the rolling limit."""
    return round(servers * SERVER_KG - disks_out * DISK_KG) + gear


def book(servers: int, disks_out: int, gear: int):
    inside = equipment(servers, disks_out, gear)
    return ledger("What the rack may carry standing still", "kg",
                  [("The rack itself", RACK_KG), ("Servers", inside - gear), ("Switches and power strips", gear), ("Still free", STANDING_KG - RACK_KG - inside)],
                  "Limit, standing", "arithmetic")


def servers_to_unload(servers: int, gear: int) -> int:
    """The fewest servers that must give up all their disks before the rack may be rolled."""
    over = equipment(servers, 0, gear) - ROLLING_KG
    return max(0, math.ceil(over / (DISKS * DISK_KG)))


def _kg(n: int) -> str:
    return f"{n:,} kg"


def stack(servers: int, unloaded: int, gear: int):
    """The rack, its gear and each server by weight. The rolling limit leaves the
    rack itself out, so its line is drawn the rack's weight higher."""
    line_at = RACK_KG + ROLLING_KG
    parts, top = [("off", RACK_KG, "the rack"), ("on", gear, "")], RACK_KG + gear
    for i in range(1, servers + 1):
        empty = i > servers - unloaded
        kg = server_kg(0) if empty else SERVER_KG
        top += kg
        parts.append(("second" if empty else "warn" if top > line_at else "on", kg, f"server {i}"))
    return bar("scale", STANDING_KG * 1.04, parts, marks=[(line_at, "wheels: to here"), (STANDING_KG, "feet: to here")])


def _step(label: str, when: str, servers: int, unloaded: int, prose: dict[str, str], *, moved: str = "", hold: int = 3) -> dict:
    out = unloaded * DISKS
    rolls = equipment(servers, out, GEAR_KG)
    stands = rolls + RACK_KG
    may = rolls <= ROLLING_KG
    looks = [
        look("rolling", _kg(rolls), tone="good" if may else "warn"),
        look("standing", _kg(stands), tone="good"),
        *[look(f"server-{i}", tone="off" if i > servers else "second" if i > servers - unloaded else "on") for i in range(1, FIT + 1)],
        look("gear"), look("wheels", "may roll" if may else "must stay", tone="good" if may else "warn"),
        look("place", "arrived" if moved else "empty", tone="good" if moved else "off"),
        look("crates", f"{out} disks" if out else "empty", tone="second" if out else "off"),
    ]
    lines = [line("rack", "place", tone="good" if may else "warn", weight=0.5, moving=may)]
    lit = ["scale", "rolling", "standing", "gear", "wheels", *[f"server-{i}" for i in range(1, servers + 1)]]
    if out:
        looks.append(look("opened", "all out", tone="second", cells=[("off", DISKS)]))
        lines.append(line("opened", "crates", tone="second", weight=0.5))
        lit += ["opened", "crates", "place"]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(servers, out, GEAR_KG), bars=[stack(servers, unloaded, GEAR_KG)],
                readouts=[readout("may be rolled", f"{_kg(rolls)} of {_kg(ROLLING_KG)}"), readout("may stand", f"{_kg(stands)} of {_kg(STANDING_KG)}")])


def simulate() -> list[IdeaState]:
    unload = servers_to_unload(FIT, GEAR_KG)
    return number([
        step(L, SETUP, "A server with a hundred disks", dict(
            novice="Here is one server with its lid open, seen from above. The hundred small fields are disks, packed as tightly as bottles in a crate. Full, it weighs 143 kilograms, about as much as two grown people. "
                   "Lifting it takes several people or a machine.",
            standard="One XE7100 from above with its lid open: 100 disks in a case five units high. With all of them in it the server weighs up to 142.81 kg.",
            expert="XE7100, 5U, 100 × 3.5-inch, 142.81 kg maximum."),
             when="delivery day, 08:00", lit=["opened"], looks=[look("opened", "143 kg", cells=[("on", DISKS)])]),
        step(L, SETUP, "A rack with two limits", dict(
            novice="The servers go into a rack, a metal cabinet with eight places for them. It stands on feet, and it has wheels for moving it. Its maker gives two limits. Standing on its feet it carries "
                   "more than it does on its wheels.",
            standard="Dell's 42-unit rack carries 1,360 kg standing on its feet. While it is rolled the limit is 1,020 kg, and that only on a level, smooth floor. Eight servers fit in by height.",
            expert="NetShelter SX 42U: static 1,360 kg, dynamic 1,020 kg."),
             when="delivery day, 08:15", lit=["rack", "wheels", "scale", "rolling", "standing"], bars=[stack(0, 0, 0)]),
        _step("The rack with everything but servers", "08:30", 0, 0, dict(
            novice="The rack stands in the room where the boxes were unpacked. Two network switches and two power strips are in it already. They weigh 30 kilograms. It rolls easily.",
            standard="In the unpacking room, the rack holds two switches and two power strips, 30 kg. Its final place is in the next room.",
            expert="Gear only: 30 kg.")),
        _step("Six servers", "11:00", 6, 0, dict(
            novice="Six servers are in, with six hundred disks. The stack at the left is just under the lower line, so the rack may still be rolled into the next room. This would be the moment to do it.",
            standard="Six servers and the rest make 887 kg of equipment. That is 133 under the rolling limit. The rack can still go to its place.",
            expert="6: 887 kg against 1,020. Still movable.")),
        _step("The seventh server", "11:40", 7, 0, dict(
            novice="The seventh server slides in without trouble. There is room for it, and the rack may stand like this for years. But the stack has gone over the lower line. From now on the rack must not be rolled. "
                   "Nothing beeps and no light comes on.",
            standard="The seventh makes it 1,030 kg, ten over the rolling limit. Standing, the rack is at 1,154 of 1,360 kg and has one place free. It is far from full, and it may not be moved any more.",
            expert="7: 1,030 kg rolling, over by 10. Standing, 1,154 of 1,360."), hold=5),
        _step("The eighth server", "12:20", 8, 0, dict(
            novice="The eighth fits as well, and the rack is full. Eight hundred disks stand on the floor space of a wardrobe. Standing still, it may carry just 64 kilograms more. The cables and rails have to fit into that.",
            standard="Eight servers and 800 disks. Standing, 1,296 of the 1,360 kg are used. The 64 that are left have to cover rails and cables. For rolling it is 152 kg over.",
            expert="8: 1,296 of 1,360 static; 1,172 against 1,020 dynamic.")),
        _step("It has to go next door after all", "13:00", 8, unload, dict(
            novice="Only now does someone notice that the rack stands in the wrong room. The only way is to make it lighter. All the disks of three servers come out by hand, three hundred of them. Each gets a label, so that it "
                   "goes back into its own place. Then the rack may roll. Had it been rolled first and filled afterwards, none of this would have been needed.",
            standard="The rack was filled in the wrong room. The disks of three servers, 300 in all, are labelled and carried out in crates. That takes off 201 kg and brings it to 971, under the rolling limit. "
                     "The disks of two servers would not have been enough.",
            expert="Depopulate 3 × 100 disks, 201 kg: 971 against 1,020. Two servers' worth leaves 1,038."), moved="yes", hold=4),
    ])


def _answer(servers: int, disks: int, gear: int):
    out = servers * (DISKS - disks)
    rolls = equipment(servers, out, gear)
    entry = book(servers, out, gear)
    stands = rolls + RACK_KG
    if rolls <= ROLLING_KG:
        return entry, f"It may be rolled: {_kg(rolls)} of equipment, {_kg(ROLLING_KG - rolls)} under the limit.", "good"
    return entry, f"It may stand but not be rolled: {_kg(rolls)} of equipment is {_kg(rolls - ROLLING_KG)} over. Standing, it is {_kg(STANDING_KG - stands)} under.", "warn"


WHAT_IF = what_if(
    "Load your own rack",
    L(novice="Choose how many servers go in, how many of their disks are fitted, and what the switches and power strips weigh. Look for the server that ends the rolling.",
      standard="Choose the servers, their disks and the weight of everything else. With all disks in, the seventh server ends the rolling as soon as the other equipment weighs more than 20 kg.",
      expert="Dynamic against static rating. At seven full servers the margin is 20 kg of other gear."),
    [("servers", "Servers in the rack", [(str(n), n) for n in range(1, FIT + 1)], 6),
     ("disks", "Disks in each", [("all 100", 100), ("50", 50), ("none", 0)], 0),
     ("gear", "Switches and power strips", [(f"{g} kg", g) for g in (0, 20, 30, 60)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Weight that is in the rack",
    second="Taken out before the move",
    good="Under the limit",
    warn="Over the limit for rolling",
    ledger={"The rack itself": "off", "Servers": "on", "Switches and power strips": "on", "Still free": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
