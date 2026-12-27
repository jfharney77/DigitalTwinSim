"""Pure shift engine for the Dell Pro Rugged 14.

``simulate()`` returns the deterministic trace of one field shift run on
swapped batteries: two charged packs seated, boot, a morning's work, the
first pack running low, the load moving to the second, the low pack pulled
and a charged spare seated, the afternoon, the same swap on the other bay,
and the end of the shift. Same purity rule as every twin in this repo: no
FastAPI, no IO, no timers, no randomness. The frontend owns the playback
clock.

The arithmetic is genuine even though the watts are illustrative. Each step
is a stretch of time at a constant load. A pack ledger tracks what sits in
each bay and how much charge it holds, a selector decides which bay feeds the
bus, and every watt-hour the load takes is subtracted from a pack that is
actually seated. ``power_interruptions`` is *computed*: it counts the times
no seated pack could cover the load (a dark spell spanning several stretches
is one). ``run_shift(with_spares=False)``
runs the same shift with no spares and nobody pulling a pack, and the
interruption appears, which is how the tests show the swaps are doing the
work.

How the two packs share the load is not something Dell publishes in the
sources this twin could open. The twin's reading, stated in the copy
wherever it matters: one pack feeds the bus at a time, the embedded
controller moves the load to the other pack when the first falls to a low
threshold (``HANDOVER_WH``, illustrative), and the move overlaps so the bus
never sees a gap.
"""

from __future__ import annotations

from .leveling import L
from .models import ShiftState

#: One pack, in watt-hours (3-cell, 53.5 Wh: Dell's configurator and reviews).
PACK_WH_FULL = 53.5

#: Two bays, both filled at the start of the shift.
BAYS = ("left", "right")
INSTALLED_WH_AT_START = PACK_WH_FULL * len(BAYS)

#: The charge at which the selector moves the load to the other bay: 10% of a
#: pack. Illustrative; the twin's reading, not a published Dell threshold.
HANDOVER_WH = round(PACK_WH_FULL * 0.10, 3)

#: Phases during which a bay is open and one pack carries everything.
SINGLE_PACK_STEPS_PHASES = ("pull", "secondswap")

_SUN = dict(compute=5.0, display=7.5, radio=4.5)   # 1,100 nits + 5G uplink
_CAB = dict(compute=4.5, display=2.5, radio=1.5)   # ~300 nits, Wi-Fi

_SUN_REGIONS = ["bus", "soc", "memory", "panel", "modem-5g", "gnss"]
_CAB_REGIONS = ["bus", "soc", "memory", "ssd", "panel", "wifi"]


def lone_pack_hours(pack_wh: float, system_watts: float) -> float:
    """How long one pack alone carries a load: watt-hours divided by watts."""
    return pack_wh / system_watts


def select_source(current: str, charge: dict[str, float | None]) -> str:
    """Which bay feeds the bus. ``charge`` maps bay -> Wh, or None if open.

    Stay on the current bay while its pack is seated and above the handover
    threshold. Otherwise move to the seated pack holding the most charge. If
    no seated pack holds any charge, nothing feeds the bus.
    """
    now = charge.get(current)
    if now is not None and now > HANDOVER_WH:
        return current
    live = [b for b in BAYS if charge[b] is not None and charge[b] > 0]
    if not live:
        return "none"
    return max(live, key=lambda b: (charge[b], b == current))


def _steps() -> list[dict]:
    """The shift as a list of stretches, before the ledger is run over it."""
    return [
        dict(
            phase="seated",
            label="Two charged packs seated, machine off",
            description=L(
                novice=(
                    "This laptop is built for people who work outdoors or in "
                    "vehicles: utility crews, paramedics, field engineers. On "
                    "its underside are two slots, called bays, and each holds "
                    "a battery pack that slides out without tools. Both bays "
                    "are full and both packs are charged. A pack stores 53.5 "
                    "watt-hours of energy, which means it could supply one "
                    "watt for fifty-three and a half hours, or ten watts for "
                    "about five hours. Together the two hold 107 watt-hours. "
                    "The shift ahead will need more than that, and there is "
                    "no wall socket where this machine is going. Watch the "
                    "counter called power interruptions. The whole point of "
                    "the design is that it stays at zero."
                ),
                plain=(
                    "Two battery bays on the underside, each holding a "
                    "charged 53.5 Wh pack that comes out without tools. A "
                    "watt-hour is one watt for one hour, so the two packs "
                    "together hold 107 Wh. The shift ahead needs more than "
                    "that, with no charger in reach. The machine is off; only "
                    "the embedded controller, a small always-on chip that "
                    "watches the batteries, draws a trickle. Watch the power "
                    "interruptions counter: it should never leave zero."
                ),
                standard=(
                    "The start of a field shift. Both bays on the underside "
                    "hold a charged 3-cell, 53.5 Wh pack, 107 Wh on board in "
                    "all, and both packs connect to one shared power bus. The "
                    "machine is off; the embedded controller (EC), the small "
                    "always-on microcontroller that watches the bays, draws a "
                    "fraction of a watt from the left pack. The shift ahead "
                    "will take more energy than two packs hold, and there is "
                    "no charger where the machine is going. The counter to "
                    "watch is power interruptions, which the ledger computes "
                    "at every step and which exists to stay at zero."
                ),
                technical=(
                    "Two bays, two 3-cell 53.5 Wh packs, one bus: 107 Wh "
                    "installed. System off, EC standby ~0.2 W (illustrative) "
                    "from the left bay. Shift demand exceeds 107 Wh; no DC "
                    "in. powerInterruptions is computed from the pack ledger "
                    "per step."
                ),
                expert=(
                    "2 x 53.5 Wh on one bus, 107 Wh. Off, EC standby. Demand "
                    "> 107 Wh, no DC in."
                ),
            ),
            active_regions=["selector"],
            load=dict(compute=0.2, display=0.0, radio=0.0),
            duration=5, cost=1,
        ),
        dict(
            phase="boot",
            label="Boot on the left pack",
            description=L(
                novice=(
                    "The power button is pressed and the laptop starts up. "
                    "Starting up is a short sprint: the processor, the "
                    "memory, the storage drive and the screen all wake at "
                    "once, and for about half a minute the machine draws "
                    "around twenty-six watts (an illustrative figure). In "
                    "this twin one pack feeds the laptop at a time, and it "
                    "starts with the one in the left bay. The right pack "
                    "waits, full. Dell does not publish whether the two packs "
                    "take turns or work together, so taking turns is this "
                    "twin's own reading of how it works."
                ),
                plain=(
                    "Power on. Boot is a short burst: processor, memory, SSD "
                    "and panel all wake, and the system draws about 26 W for "
                    "25 seconds (illustrative). The left pack feeds the bus "
                    "and the right pack waits at full charge. Dell does not "
                    "publish how the two packs share the load; one pack at a "
                    "time is the twin's reading."
                ),
                standard=(
                    "Power on. Firmware and Windows are a short burst, so the "
                    "processor, memory, SSD, panel and Wi-Fi all wake and the "
                    "bus carries about 26 W for 25 seconds (illustrative). "
                    "The power path, the set of switches the embedded "
                    "controller uses to connect a bay to the bus, has the "
                    "left pack feeding and the right pack idle at full "
                    "charge. How the two packs share the load is not "
                    "published in the sources this twin could open; "
                    "discharging one pack at a time is the twin's reading, "
                    "and it is the arrangement that makes a swap useful, "
                    "because it leaves one pack full while the other empties."
                ),
                technical=(
                    "Boot: ~26 W for 25 s (illustrative), left bay sourcing, "
                    "right bay idle at 53.5 Wh. Sequential discharge is the "
                    "twin's reading; Dell's load-sharing scheme is "
                    "unpublished in the sources opened."
                ),
                expert=(
                    "Boot ~26 W, left bay sourcing. Sequential discharge: "
                    "twin's reading, unpublished."
                ),
            ),
            active_regions=["selector", "bus", "soc", "memory", "ssd", "panel", "wifi"],
            load=dict(compute=22.0, display=3.0, radio=1.0),
            duration=25, cost=2,
        ),
        dict(
            phase="work",
            label="Morning in the cab — the left pack carries the work",
            description=L(
                novice=(
                    "The first three hours are spent inside a vehicle: forms, "
                    "maps, work orders. The screen does not need to be very "
                    "bright in the shade, and the laptop talks to the truck's "
                    "Wi-Fi. The whole machine draws about eight and a half "
                    "watts (illustrative). At that rate one pack would last a "
                    "little over six hours. Three hours use about 25 "
                    "watt-hours, nearly half of the left pack. The right pack "
                    "has not been touched."
                ),
                plain=(
                    "Three hours of work in the cab: forms, maps, work "
                    "orders. With the panel at a few hundred nits (a nit is "
                    "a unit of screen brightness) and Wi-Fi for the link, the "
                    "system draws about 8.5 W (illustrative). That takes "
                    "25.5 Wh from the left pack, a little under half of it. "
                    "The right pack is still full."
                ),
                standard=(
                    "Three hours of work in the cab: forms, maps, work "
                    "orders. The panel runs at a few hundred nits (the unit "
                    "of screen brightness) and Wi-Fi carries the link, so the "
                    "bus sees about 8.5 W (illustrative): 4.5 W of "
                    "processor, memory and storage, 2.5 W of panel, 1.5 W of "
                    "radio. Energy is power multiplied by time, so three "
                    "hours take 25.5 Wh from the left pack. One pack alone "
                    "would last about six hours at this draw. The right pack "
                    "is untouched."
                ),
                technical=(
                    "Cab work: 8.5 W (4.5 compute, 2.5 panel, 1.5 radio; "
                    "illustrative) for 3 h = 25.5 Wh, all from the left bay. "
                    "Right bay idle at 53.5 Wh."
                ),
                expert=(
                    "8.5 W x 3 h = 25.5 Wh from the left bay. Right bay full."
                ),
            ),
            active_regions=list(_CAB_REGIONS),
            load=_CAB, duration=10_800, cost=2,
        ),
        dict(
            phase="work",
            label="Outdoors at 1,100 nits on 5G — the draw doubles",
            description=L(
                novice=(
                    "Now the work moves outside into direct sun. To stay "
                    "readable the screen is turned up to its brightest "
                    "setting, 1,100 nits, several times brighter than an "
                    "office laptop. There is no Wi-Fi out here, so the "
                    "laptop sends photos and reports over the 5G mobile "
                    "network, and its satellite receiver tracks the "
                    "position. The bright screen and the radio are "
                    "expensive: the machine now draws about seventeen watts, "
                    "twice what it drew in the cab (illustrative figures). "
                    "An hour and twenty minutes of this takes almost as much "
                    "energy as the three hours before it, and the left pack "
                    "is down to about a tenth of its charge."
                ),
                plain=(
                    "Outdoors in direct sun. The panel goes to its full "
                    "1,100 nits, the optional 5G modem uploads photos and "
                    "reports, and the GNSS receiver (satellite positioning: "
                    "GPS and its relatives) tracks location. The draw doubles "
                    "to about 17 W (illustrative). Eighty minutes take "
                    "22.7 Wh, and the left pack ends the stretch with about "
                    "5 Wh, under a tenth of its charge."
                ),
                standard=(
                    "The work moves outdoors into direct sun. The panel runs "
                    "at its full 1,100 nits, the optional 5G modem uploads "
                    "photos and reports, and the optional GNSS receiver "
                    "(satellite positioning) tracks location. The bus now "
                    "carries about 17 W (illustrative): 7.5 W of panel and "
                    "4.5 W of radio on top of 5 W of computing, twice the "
                    "cab's draw. Eighty minutes take 22.7 Wh, nearly as much "
                    "as the three hours before, and the left pack ends the "
                    "stretch at about 5.2 Wh, below the 10% threshold at "
                    "which this twin's selector hands the load over. Bright "
                    "screen and radio transmit are what decide how often a "
                    "pack has to be swapped."
                ),
                technical=(
                    "Sunlight work: 17 W (5 compute, 7.5 panel at 1,100 "
                    "nits, 4.5 5G uplink + GNSS; illustrative) for 80 min = "
                    "22.67 Wh. Left bay ends at ~5.15 Wh, below the 5.35 Wh "
                    "handover threshold (twin's reading)."
                ),
                expert=(
                    "17 W x 80 min = 22.67 Wh. Left bay ~5.15 Wh, under the "
                    "handover threshold."
                ),
            ),
            active_regions=list(_SUN_REGIONS),
            load=_SUN, duration=4_800, cost=2,
        ),
        dict(
            phase="handover",
            label="Left pack low — the load moves to the right pack",
            description=L(
                novice=(
                    "The left pack is nearly empty. The small controller chip "
                    "that watches the batteries notices, and it moves the "
                    "laptop's supply over to the full pack in the right bay. "
                    "It connects the new pack before it lets go of the old "
                    "one, the way you take hold of the next rung of a ladder "
                    "before releasing the last, so the laptop never feels a "
                    "gap. Nothing on the screen changes. The upload keeps "
                    "running. A light on the left pack shows it is low, and "
                    "the counter of power interruptions still reads zero. "
                    "Exactly when and how the laptop makes this move is not "
                    "something Dell publishes, so it is this twin's own "
                    "reading."
                ),
                plain=(
                    "The left pack has fallen to about a tenth of its "
                    "charge, so the embedded controller moves the load to "
                    "the full right pack. The switch overlaps: the right "
                    "pack is connected to the bus before the left one is "
                    "released, so the bus voltage never drops out. Work "
                    "continues at 17 W. Power interruptions: zero. The "
                    "threshold and the overlap are the twin's reading of an "
                    "unpublished mechanism."
                ),
                standard=(
                    "The left pack is below the handover threshold, so the "
                    "selector, the embedded controller and its power-path "
                    "switches, moves the load to the right pack. The move is "
                    "make-before-break: the right pack is connected to the "
                    "bus before the left is released, so the bus never sees "
                    "a gap and the 17 W of sunlight work carries straight "
                    "on. Both packs are still seated, but only the right one "
                    "is supplying. This is the moment a swap becomes "
                    "possible: the pack that needs replacing is no longer "
                    "the pack the machine depends on. The 10% threshold and "
                    "the overlap are the twin's reading; Dell's documents "
                    "that this twin could open say the packs are hot "
                    "swappable and do not say how."
                ),
                technical=(
                    "Left bay <= 5.35 Wh: selector moves the bus to the "
                    "right bay, make-before-break (twin's reading; mechanism "
                    "unpublished). Load continues at 17 W. Both packs "
                    "seated, right sourcing. powerInterruptions = 0."
                ),
                expert=(
                    "Handover left to right, make-before-break (twin's "
                    "reading). 17 W uninterrupted."
                ),
            ),
            active_regions=["selector", *_SUN_REGIONS],
            move_off="left",
            load=_SUN, duration=10, cost=3,
        ),
        dict(
            phase="pull",
            label="Left pack pulled — one pack carries everything",
            remove="left",
            description=L(
                novice=(
                    "Here is the moment the whole design is for. The worker "
                    "flips the laptop's latch and slides the low pack out of "
                    "the left bay while the laptop is still running. For the "
                    "next minute there is only one battery in the machine, "
                    "and it carries everything by itself: the full-"
                    "brightness screen, the 5G upload, the processor. The "
                    "laptop does not shut down, does not go to sleep, does "
                    "not even dim. Power interruptions: still zero. This is "
                    "also the honest cost of the trick. While the bay is "
                    "open there is no backup. If the remaining pack were "
                    "pulled by mistake, or if it were nearly empty too, the "
                    "laptop would go dark at once. And the trick only works "
                    "if somebody remembered to bring a charged spare."
                ),
                plain=(
                    "The low pack is unlatched and pulled from the left bay "
                    "with the machine running. Batteries present drops from "
                    "two to one, and the right pack alone carries the full "
                    "17 W. Nothing shuts down. Power interruptions stays at "
                    "zero. The cost is real, though: while the bay is open "
                    "there is no second source, so pulling the wrong pack, "
                    "or a remaining pack that is itself low, ends the "
                    "session. The pulled pack leaves with about 5 Wh still "
                    "in it."
                ),
                standard=(
                    "The twin's one idea, and its honest cost. The latch is "
                    "released and the low pack slides out of the left bay "
                    "with the machine running. Batteries present falls from "
                    "2 to 1, and the right pack alone carries the whole "
                    "17 W: the 1,100-nit panel, the 5G uplink, the "
                    "processor. No shutdown, no sleep, no charger. The "
                    "ledger draws every watt-hour of this stretch from a "
                    "pack that is seated, and power interruptions stays at "
                    "0. What the open bay costs is redundancy: for as long "
                    "as it is open there is one source and nothing behind "
                    "it, so the window is only as safe as the charge in the "
                    "remaining pack, and a bright screen or a transmitting "
                    "radio shortens it. At this draw a full pack alone lasts "
                    "about three hours; at the cab's draw, about six. The "
                    "pulled pack leaves with about 5 Wh unused."
                ),
                technical=(
                    "Left pack removed live: batteriesPresent 2 -> 1, right "
                    "bay alone at 17 W. All draw is from a seated pack; "
                    "powerInterruptions = 0. No redundancy while the bay is "
                    "open: lone-pack runtime = Wh / W, ~3.1 h full at 17 W "
                    "against ~6.3 h at 8.5 W. ~5.15 Wh leaves with the "
                    "pulled pack. Max dwell."
                ),
                expert=(
                    "Hot pull: 2 -> 1 packs, right bay alone at 17 W. 0 "
                    "interruptions. No redundancy while open. Max dwell."
                ),
            ),
            active_regions=["latch-left", "selector", *_SUN_REGIONS],
            load=_SUN, duration=60, cost=5,
        ),
        dict(
            phase="insert",
            label="A charged spare is seated — two packs again",
            insert=("left", "C"),
            description=L(
                novice=(
                    "A fresh, fully charged pack from the worker's bag "
                    "slides into the empty left bay and the latch clicks "
                    "shut. The laptop has two batteries again, and the "
                    "count of swaps completed goes up to one. The new pack "
                    "does nothing yet. It simply waits, full, while the "
                    "right pack carries on supplying the machine. The "
                    "energy on board has jumped back up, and none of it "
                    "came from a wall socket. The low pack that came out "
                    "goes back to the truck to be charged later."
                ),
                plain=(
                    "A charged spare, pack C, is seated in the left bay and "
                    "latched. Batteries present returns to two and swaps "
                    "completed reads one. The right pack keeps supplying; "
                    "the spare waits at a full 53.5 Wh. The energy on board "
                    "rose by a whole pack with no charger involved. All of "
                    "this assumes a charged spare was there to be seated."
                ),
                standard=(
                    "A charged spare, pack C, is seated in the left bay and "
                    "the latch closes. Batteries present returns to 2 and "
                    "swaps completed counts 1. The selector leaves the load "
                    "where it is, on the right pack, and the spare waits at "
                    "a full 53.5 Wh. The energy on board has just risen by "
                    "a whole pack without a charger, which is the only way "
                    "this shift can outlast the 107 Wh it started with. The "
                    "claim rests on logistics as much as on electronics: "
                    "somebody has to have charged that spare and carried it."
                ),
                technical=(
                    "Pack C (53.5 Wh) seated left: batteriesPresent 1 -> 2, "
                    "swapsCompleted = 1. Right bay keeps sourcing. On-board "
                    "energy +53.5 Wh with no DC in. Depends on a charged "
                    "spare existing."
                ),
                expert=(
                    "Spare seated left: 2 packs, 1 swap, +53.5 Wh, no DC in."
                ),
            ),
            active_regions=["latch-left", "selector", *_SUN_REGIONS],
            load=_SUN, duration=20, cost=2,
        ),
        dict(
            phase="carry",
            label="Afternoon outdoors — the right pack carries on",
            description=L(
                novice=(
                    "The afternoon's outdoor work continues for another "
                    "hour and a half as if nothing had happened: bright "
                    "screen, 5G uploads, position tracking, about seventeen "
                    "watts in all (illustrative). The right pack supplies "
                    "it and loses about half its charge. The fresh pack in "
                    "the left bay still waits, untouched and full."
                ),
                plain=(
                    "Ninety more minutes outdoors at 1,100 nits with 5G and "
                    "GNSS, still about 17 W (illustrative). The right pack "
                    "supplies 25.5 Wh of it. The spare in the left bay stays "
                    "full."
                ),
                standard=(
                    "Ninety more minutes outdoors: 1,100 nits, 5G uplink, "
                    "GNSS, about 17 W (illustrative). The right pack "
                    "supplies all of it, 25.5 Wh, and ends the stretch near "
                    "half charge. The spare in the left bay has not "
                    "supplied a watt-hour yet. The machine has now been "
                    "running for about six hours and has not been off or "
                    "plugged in since the boot."
                ),
                technical=(
                    "17 W x 90 min = 25.5 Wh from the right bay. Left bay "
                    "(pack C) idle at 53.5 Wh. Uptime ~6 h, no DC in."
                ),
                expert=(
                    "17 W x 1.5 h = 25.5 Wh, right bay. Spare idle."
                ),
            ),
            active_regions=list(_SUN_REGIONS),
            load=_SUN, duration=5_400, cost=2,
        ),
        dict(
            phase="carry",
            label="Back in the cab — the right pack runs low",
            description=L(
                novice=(
                    "The worker climbs back into the vehicle to write up "
                    "the afternoon's jobs. In the shade the screen can come "
                    "down again and the truck's Wi-Fi takes over from 5G, "
                    "so the draw falls back to about eight and a half "
                    "watts. Two hours and forty minutes later the right "
                    "pack, which has been supplying the laptop since the "
                    "first swap, is down to about a tenth of its charge. "
                    "Add up what the laptop has used so far: about 97 "
                    "watt-hours. The two packs it started the day with "
                    "could not have gone much further."
                ),
                plain=(
                    "Back in the cab to write up: panel down to a few "
                    "hundred nits, Wi-Fi instead of 5G, about 8.5 W. Two "
                    "hours forty minutes take 22.7 Wh and leave the right "
                    "pack near 5 Wh, under the handover threshold. The "
                    "shift has now used about 97 Wh, close to everything "
                    "the two original packs held."
                ),
                standard=(
                    "Back in the cab to write up: the panel comes down to a "
                    "few hundred nits and Wi-Fi replaces 5G, so the bus "
                    "falls back to about 8.5 W. Two hours forty minutes "
                    "take 22.7 Wh, and the right pack ends the stretch near "
                    "4.9 Wh, below the handover threshold. The running "
                    "total delivered to the load is now about 97 Wh. The "
                    "two packs the shift started with held 107 Wh between "
                    "them, and about 5 Wh of that left in the pack that was "
                    "pulled, so the original pair is very nearly spent. "
                    "Everything from here on is energy that arrived by "
                    "swap."
                ),
                technical=(
                    "Cab work: 8.5 W x 2 h 40 min = 22.67 Wh from the right "
                    "bay, which ends at ~4.9 Wh (< 5.35 Wh threshold). "
                    "Delivered so far ~96.9 Wh of 107 Wh originally "
                    "installed, ~5.15 Wh of which left with pack A."
                ),
                expert=(
                    "8.5 W x 2.67 h = 22.67 Wh. Right bay ~4.9 Wh. ~97 Wh "
                    "delivered of 107 installed."
                ),
            ),
            active_regions=list(_CAB_REGIONS),
            load=_CAB, duration=9_600, cost=2,
        ),
        dict(
            phase="secondswap",
            label="Right pack low and pulled — the spare carries everything",
            remove="right",
            move_off="right",
            description=L(
                novice=(
                    "The same thing happens again, mirrored. The right pack "
                    "is low, so the controller moves the laptop's supply "
                    "over to the fresh pack waiting in the left bay, and "
                    "the worker pulls the low right pack out. For about a "
                    "minute the laptop runs on one battery again, the "
                    "spare that went in this morning. Nothing shuts down. "
                    "This time the laptop is drawing only half as much as "
                    "during the first swap, so the lone pack is under less "
                    "pressure, but the rule is the same: while a bay is "
                    "open, there is no backup."
                ),
                plain=(
                    "The mirror image of the first swap. The right pack is "
                    "below the threshold, so the load moves to pack C in "
                    "the left bay, and the right pack is pulled. Batteries "
                    "present is one again, and pack C alone carries 8.5 W. "
                    "No shutdown; power interruptions still zero. The draw "
                    "is half what it was during the first swap, so the "
                    "lone-pack window is twice as forgiving."
                ),
                standard=(
                    "The first swap, mirrored. The right pack is under the "
                    "handover threshold, so the selector moves the load to "
                    "pack C in the left bay, the spare seated this morning, "
                    "and the low right pack is pulled. Batteries present "
                    "falls to 1 again and pack C alone carries the bus. "
                    "The draw this time is the cab's 8.5 W, half the "
                    "sunlight figure, so the same pack alone would last "
                    "twice as long: the open-bay window is set by the load, "
                    "and the load is mostly the screen and the radio. Power "
                    "interruptions is still 0, and the ledger has never "
                    "drawn from a bay with nothing in it."
                ),
                technical=(
                    "Right bay < threshold: bus moves to the left bay (pack "
                    "C), right pack removed live. batteriesPresent 2 -> 1; "
                    "pack C alone at 8.5 W, lone-pack runtime ~6.3 h vs "
                    "~3.1 h at 17 W. powerInterruptions = 0; no draw from "
                    "an open bay."
                ),
                expert=(
                    "Mirror swap: handover to C, right pack pulled, 1 pack "
                    "at 8.5 W. 0 interruptions."
                ),
            ),
            active_regions=["latch-right", "selector", *_CAB_REGIONS],
            load=_CAB, duration=70, cost=4,
        ),
        dict(
            phase="secondswap",
            label="Second spare seated — two swaps, no shutdown",
            insert=("right", "D"),
            description=L(
                novice=(
                    "A second charged spare goes into the right bay. Two "
                    "batteries are present again and the swap counter reads "
                    "two. Four different battery packs have now been in "
                    "this laptop today, and it has been running the whole "
                    "time without being switched off or plugged in once."
                ),
                plain=(
                    "A second charged spare, pack D, is seated in the right "
                    "bay. Batteries present: two. Swaps completed: two. "
                    "Four packs have passed through the two bays and the "
                    "machine has not been off or on a charger since boot."
                ),
                standard=(
                    "A second charged spare, pack D, is seated in the right "
                    "bay and latched. Batteries present returns to 2 and "
                    "swaps completed reads 2. Pack C keeps supplying; pack "
                    "D waits full. Four packs have now passed through two "
                    "bays, and the machine has been running since the boot "
                    "with no shutdown and no charger. With more charged "
                    "spares this could continue for as long as somebody "
                    "keeps swapping; the limit is the supply of charged "
                    "packs, not the laptop."
                ),
                technical=(
                    "Pack D seated right: batteriesPresent 2, "
                    "swapsCompleted 2. Left bay (C) sourcing. Four packs "
                    "through two bays, continuous uptime, no DC in. Bounded "
                    "by the supply of charged spares."
                ),
                expert=(
                    "Pack D seated: 2 packs, 2 swaps, continuous uptime."
                ),
            ),
            active_regions=["latch-right", "selector", *_CAB_REGIONS],
            load=_CAB, duration=20, cost=2,
        ),
        dict(
            phase="end",
            label="End of shift — more delivered than two packs hold",
            description=L(
                novice=(
                    "The last two and a half hours of paperwork run on the "
                    "pack in the left bay, and then the shift is over, "
                    "about eleven hours after it began. Now add it all up. "
                    "The laptop used about 118 watt-hours of energy today. "
                    "The two packs it started with held 107 between them. "
                    "The difference could only have come from the spares "
                    "that were swapped in while the machine was running. "
                    "And the counter this whole trace has been watching, "
                    "power interruptions, never moved off zero. These "
                    "watts and hours are illustrative; this twin does not "
                    "quote a battery-life figure from Dell because it "
                    "could not confirm one."
                ),
                plain=(
                    "Two and a half more hours in the cab on pack C, and "
                    "the shift ends about eleven hours after it started. "
                    "The load took about 118 Wh in total, more than the "
                    "107 Wh the first two packs held, which is only "
                    "possible because of the swaps. Power interruptions: "
                    "zero for the whole shift. All watts and hours here "
                    "are illustrative; no Dell runtime figure is quoted "
                    "because none could be confirmed."
                ),
                standard=(
                    "The last two and a half hours of write-up run on pack "
                    "C, and the shift ends about eleven hours after the "
                    "boot. The ledger's totals: about 118 Wh delivered to "
                    "the load, against 107 Wh installed when the shift "
                    "began. The difference is not rounding. It is energy "
                    "that entered the machine as charged spares while it "
                    "was running, and without the swaps the same shift "
                    "runs out of charge during this very stretch. Power "
                    "interruptions read 0 on every step, batteries present "
                    "went 2, 1, 2, 1, 2, and the charger was never "
                    "connected. The watts and durations are illustrative; "
                    "the twin quotes no Dell battery-life figure because "
                    "it could not open a source for one."
                ),
                technical=(
                    "8.5 W x 2.5 h = 21.25 Wh from the left bay (pack C). "
                    "Shift ~11.06 h, ~118.4 Wh delivered vs 107 Wh "
                    "installed at start: the surplus arrived by swap. "
                    "Without spares the same schedule leaves load unserved "
                    "in this step. powerInterruptions = 0 throughout; DC in "
                    "never active. Watts illustrative; no Dell runtime "
                    "claim quoted."
                ),
                expert=(
                    "~118.4 Wh delivered > 107 Wh installed at start. 0 "
                    "interruptions, 2 swaps, no DC in."
                ),
            ),
            active_regions=list(_CAB_REGIONS),
            load=_CAB, duration=9_000, cost=2,
        ),
    ]


def run_shift(with_spares: bool = True, *, sun: dict = _SUN, cab: dict = _CAB,
              airbay: bool = False) -> list[ShiftState]:
    """Run the pack ledger over the shift.

    With ``with_spares=False`` nobody pulls a pack and no spare is seated:
    the same loads and durations, on the two packs the shift started with.

    ``sun`` and ``cab`` replace the outdoor and in-vehicle loads (another
    build's panel, DCI-217). ``airbay`` fits a blank cover in the right bay:
    one pack, nothing to hand over to, and so no spares either.
    """
    with_spares = with_spares and not airbay
    packs: dict[str, str | None] = {"left": "A", "right": None if airbay else "B"}
    wh: dict[str, float] = {"left": PACK_WH_FULL, "right": 0.0 if airbay else PACK_WH_FULL}
    source = "left"
    powered = True
    interruptions = 0
    swaps = 0
    delivered = 0.0
    elapsed = 0
    states: list[ShiftState] = []

    def charge() -> dict[str, float | None]:
        return {b: (wh[b] if packs[b] is not None else None) for b in BAYS}

    for i, s in enumerate(_steps()):
        # The swap is scheduled by the worker: before a pack comes out, the
        # load moves off it, whether or not it has reached the threshold.
        if with_spares and "move_off" in s:
            other = "right" if s["move_off"] == "left" else "left"
            if source == s["move_off"] and packs[other] is not None and wh[other] > 0:
                source = other
        if with_spares and "remove" in s:
            bay = s["remove"]
            packs[bay] = None
            wh[bay] = 0.0
        if with_spares and "insert" in s:
            bay, pack = s["insert"]
            packs[bay] = pack
            wh[bay] = PACK_WH_FULL
            swaps += 1

        load = s["load"]
        load = sun if load is _SUN else cab if load is _CAB else load
        system = load["compute"] + load["display"] + load["radio"]
        need = system * s["duration"] / 3600.0
        drawn = {b: 0.0 for b in BAYS}

        # Draw from the selected bay; if it empties mid-stretch, the selector
        # moves on. Only a seated pack with charge can ever be drawn from.
        for attempt in range(len(BAYS)):
            if attempt and need <= 1e-12:
                break
            source = select_source(source, charge())
            if source == "none":
                break
            take = min(need, wh[source])
            wh[source] -= take
            drawn[source] += take
            need -= take
        unserved = need if need > 1e-9 else 0.0
        # One interruption is one loss of power, however many stretches the
        # machine then stays dark.
        if unserved and powered:
            interruptions += 1
        powered = not unserved
        if source != "none" and wh[source] <= 0 and unserved:
            source = "none"
        delivered += drawn["left"] + drawn["right"]

        lit = list(s["active_regions"])
        if source != "none":
            lit.insert(0, f"bay-{source}")

        states.append(
            ShiftState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=lit,
                power_interruptions=interruptions,
                batteries_present=sum(1 for b in BAYS if packs[b] is not None),
                swaps_completed=swaps,
                supplying_bay=source,
                left_bay_pack=packs["left"],
                right_bay_pack=packs["right"],
                left_bay_wh=round(wh["left"], 3),
                right_bay_wh=round(wh["right"], 3),
                left_bay_drawn_wh=round(drawn["left"], 4),
                right_bay_drawn_wh=round(drawn["right"], 4),
                unserved_wh=round(unserved, 4),
                compute_watts=load["compute"],
                display_watts=load["display"],
                radio_watts=load["radio"],
                system_watts=round(system, 3),
                delivered_wh_total=round(delivered, 3),
                supplying_hours=round(
                    lone_pack_hours(wh[source], system) if source != "none" else 0.0, 2
                ),
                elapsed_seconds=elapsed,
                duration_seconds=s["duration"],
                cycle_cost=s["cost"],
            )
        )
        elapsed += s["duration"]
    return states


def simulate() -> list[ShiftState]:
    """The field shift as pure data, with the pack ledger run over it."""
    return run_shift(with_spares=True)
