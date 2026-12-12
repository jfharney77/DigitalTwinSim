"""The Pro Rugged 14 and its fully rugged sibling, the Pro Rugged 13 (DCI-217).

One schedule, three builds, and a choice of what goes in the second bay. The
default build (``rb14250``, two packs) is ``engine.simulate()`` untouched.
This module holds the per-build constants, each with where it came from, and
rewrites the words of a variant run so they describe that run. Pure, like the
engine: no IO, no clock, no randomness.

The Rugged 13's panel power is Dell's: its owner's manual gives a maximum of
7.5 W for the 1,400-nit panel. The catalog item had estimated 8.615 W by
scaling this twin's illustrative 7.5 W by brightness and area
(``scaled_panel_watts``), and asked for a Dell figure to replace it if one
existed. One does, and it lands the Rugged 13's outdoor load on the same 17 W
as the Rugged 14's, because this twin's illustrative 7.5 W for the Rugged 14
is above the 5.95 W maximum Dell publishes for that panel. Every build says so.
"""

from __future__ import annotations

from dataclasses import dataclass

from .engine import _CAB, _SUN, PACK_WH_FULL, run_shift
from .leveling import L
from .models import BuildFact, BuildShiftState, ShiftState

#: The pages cited below. Each address is one literal, so scripts/gen_sources.py
#: can read it. Dell's owner's manual pages were read 2026-12-11.
MANUAL_13_DISPLAY = "https://www.dell.com/support/manuals/en-us/dell-pro-ra13250-rugged-laptop/dell-pro-rugged_13_ra13250_om/display?guid=guid-9a84b60c-7490-4c29-bb19-1523eaee9f99&lang=en-us"
MANUAL_13_BATTERY = "https://www.dell.com/support/manuals/en-us/dell-pro-ra13250-rugged-laptop/dell-pro-rugged_13_ra13250_om/battery?guid=guid-16cfcd18-523f-4562-9734-bd22ab9498ba&lang=en-us"
MANUAL_13_ENVIRONMENT = "https://www.dell.com/support/manuals/en-us/dell-pro-ra13250-rugged-laptop/dell-pro-rugged_13_ra13250_om/operating-and-storage-environment?guid=guid-a67d7238-922d-4c9b-9c0b-85858894c30f&lang=en-us"
MANUAL_13_BAYS = "https://www.dell.com/support/manuals/en-us/dell-pro-ra13250-rugged-laptop/dell-pro-rugged_13_ra13250_om/removing-the-batteries?guid=guid-d0c0f22b-0ee4-497b-bb30-f58c1d022038&lang=en-us"
MANUAL_13_WEIGHT = "https://www.dell.com/support/manuals/en-us/dell-pro-ra13250-rugged-laptop/dell-pro-rugged_13_ra13250_om/dimensions-and-weight?guid=guid-362133ff-c5e8-4acd-a164-4ce876572659&lang=en-us"
MANUAL_14_DISPLAY = "https://www.dell.com/support/manuals/en-us/dell-pro-rb14250-rugged-laptop/dell-pro-rugged_14_rb14250_om/display?guid=guid-290e2cdc-50e5-43da-92f9-8b92e9318f79&lang=en-us"
MANUAL_14_BATTERY = "https://www.dell.com/support/manuals/en-us/dell-pro-rb14250-rugged-laptop/dell-pro-rugged_14_rb14250_om/battery?guid=guid-16cfcd18-523f-4562-9734-bd22ab9498ba&lang=en-us"
STORAGEREVIEW = "https://www.storagereview.com/news/dell-pro-rugged-13-extreme-pro-rugged-14-intel-core-ultra-series-3"
NOTEBOOKCHECK_13 = "https://www.notebookcheck.net/Dell-unveils-fully-rugged-laptop-with-6-foot-drop-rating-IP66-protection-and-1-400-nit-display.1413236.0.html"
DELL_NZ_13 = "https://www.dell.com/en-nz/shop/cty/pdp/spd/dell-pro-ra13250-rugged-laptop"

#: Dell's published maximum panel power, watts.
RB14250_PANEL_MAX_W = 5.95   # the 1,100-nit panel
RA13250_PANEL_MAX_W = 7.5    # the 1,400-nit panel


def scaled_panel_watts(base_w: float, nits: float, base_nits: float,
                       inch: float, base_inch: float) -> float:
    """Backlight watts scaled by brightness and area at equal efficacy (an
    estimate, used where Dell publishes no figure)."""
    return base_w * (nits / base_nits) * (inch / base_inch) ** 2


#: The Rugged 13 in the vehicle: the panel at the same few hundred nits as the
#: Rugged 14's 2.5 W, so only its smaller area changes it (estimate).
CAB_DISPLAY_13_W = round(scaled_panel_watts(2.5, 1, 1, 13.3, 14.0), 3)


@dataclass(frozen=True)
class Build:
    id: str
    name: str
    short: str
    panel_label: str
    nits: int
    sun: dict
    cab: dict


_SUN_13 = dict(compute=5.0, display=RA13250_PANEL_MAX_W, radio=4.5)
_CAB_13 = dict(compute=4.5, display=CAB_DISPLAY_13_W, radio=1.5)

BUILDS: dict[str, Build] = {
    "rb14250": Build("rb14250", "Dell Pro Rugged 14 (RB14250)", "Rugged 14",
                     "Panel · 400 or 1,100 nits", 1100, _SUN, _CAB),
    "ra13250": Build("ra13250", "Dell Pro Rugged 13 (RA13250)", "Rugged 13",
                     "Panel · 1,400 nits", 1400, _SUN_13, _CAB_13),
    "pr713260": Build("pr713260", "Dell Pro Rugged 13 Extreme (PR713260)", "Rugged 13 Extreme",
                      "Panel · 1,400 nits", 1400, _SUN_13, _CAB_13),
}

SECOND_BAY = ("pack", "airbay")


def _fact(label: str, value: str, provenance: str, url: str | None = None,
          read: str | None = None) -> BuildFact:
    return BuildFact(label=label, value=value, provenance=provenance, url=url, read=read)


_LOADS = _fact("Computing and radio watts", "the Rugged 14 twin's own", "illustrative")
_READ = "2026-12-11"

FACTS: dict[str, list[BuildFact]] = {
    "rb14250": [
        _fact("Battery", "3-cell, 53.5 Wh, up to two", "Dell", MANUAL_14_BATTERY, _READ),
        _fact("Panel power, outdoors", "7.5 W in this twin", "illustrative"),
        _fact("Panel power, Dell's maximum for the 1,100-nit panel", "5.95 W", "Dell",
              MANUAL_14_DISPLAY, _READ),
        _LOADS,
    ],
    "ra13250": [
        _fact("Battery bays", "two swappable batteries, primary and optional", "Dell",
              MANUAL_13_BAYS, _READ),
        _fact("Second bay as sold", "a pack or an airbay cover (configurator line; read by the "
              "catalog item, not re-read here)", "Dell", DELL_NZ_13, _READ),
        _fact("Battery", "3-cell, 53.5 Wh, 11.4 V", "Dell", MANUAL_13_BATTERY, _READ),
        _fact("Panel", "13.3 in, 1,400 nit typical", "Dell", MANUAL_13_DISPLAY, _READ),
        _fact("Panel power, outdoors", "7.5 W (Dell's maximum for the panel)", "Dell",
              MANUAL_13_DISPLAY, _READ),
        _fact("Panel power, in the vehicle",
              "2.256 W, scaled from the Rugged 14 twin by nits and area", "estimate"),
        _fact("Weight", "from 2.40 kg", "Dell", MANUAL_13_WEIGHT, _READ),
        _fact("Operating temperature", "-29 to 63 °C", "Dell", MANUAL_13_ENVIRONMENT, _READ),
        _LOADS,
    ],
    "pr713260": [
        _fact("Battery bays", "up to two hot-swappable 53.5 Wh packs", "reported",
              STORAGEREVIEW, _READ),
        _fact("Panel", "13.3 in, up to 1,400 nits", "reported", NOTEBOOKCHECK_13, _READ),
        _fact("Panel power, outdoors",
              "7.5 W, taken from the RA13250's panel of the same size and brightness", "estimate",
              MANUAL_13_DISPLAY, _READ),
        _fact("Panel power, in the vehicle",
              "2.256 W, scaled from the Rugged 14 twin by nits and area", "estimate"),
        _fact("Weight", "from 2.41 kg", "reported", STORAGEREVIEW, _READ),
        _fact("Operating temperature", "-29 to 63 °C", "reported", STORAGEREVIEW, _READ),
        _fact("Cold boot on battery", "down to -20 °C (Dell's claim)", "reported",
              NOTEBOOKCHECK_13, _READ),
        _LOADS,
    ],
}


def _watts(load: dict) -> float:
    return round(load["compute"] + load["display"] + load["radio"], 3)


def power_lost_at(states: list[ShiftState]) -> int | None:
    """The second of the shift at which the bus first went unfed."""
    for s in states:
        if s.unserved_wh:
            served_wh = s.system_watts * s.duration_seconds / 3600.0 - s.unserved_wh
            return s.elapsed_seconds + int(served_wh / s.system_watts * 3600.0)
    return None


def _clock(seconds: int) -> str:
    return f"{seconds // 3600} h {seconds % 3600 // 60:02d} min"


def _span(seconds: int) -> str:
    if seconds < 120:
        return f"{seconds} s"
    if seconds < 7200:
        return f"{round(seconds / 60)} min"
    return f"{seconds / 3600:.1f} h"


_PLACE = {
    "seated": "machine off", "boot": "boot", "work": "work", "handover": "pack low",
    "pull": "pack pulled", "insert": "spare seated", "carry": "work", "secondswap": "second swap",
    "end": "end of shift",
}


def _two_pack_label(s: ShiftState, build: Build) -> str:
    return {
        0: "Two charged packs seated, machine off",
        1: "Boot on the left pack",
        2: "Morning in the cab — the left pack carries the work",
        3: f"Outdoors at {build.nits:,} nits on 5G",
        4: "Left pack low — the load moves to the right pack",
        5: "Left pack pulled — one pack carries everything",
        6: "A charged spare is seated — two packs again",
        7: "Afternoon outdoors — the right pack carries on",
        8: "Back in the cab — the right pack runs low",
        9: "Right pack low and pulled — the spare carries everything",
        10: "Second spare seated — two swaps, no shutdown",
        11: "End of shift",
    }[s.step]


def _two_pack_words(s: ShiftState, build: Build) -> str:
    w = s.system_watts
    fed = s.supplying_bay
    held = s.left_bay_wh if fed == "left" else s.right_bay_wh
    span = _span(s.duration_seconds)
    got = f"{s.delivered_wh_total:.1f} Wh"
    packs = "two packs" if s.batteries_present == 2 else "one pack"
    reading = (
        " That one pack supplies at a time, and that the load moves before a pack comes out, is "
        "this twin's reading."
    )
    return L(
        novice=(
            f"This is the {build.name}, running the same working day as the larger laptop in this "
            f"twin. For {span} it draws about {w:g} watts (watts are how fast energy is used). "
            f"There are {packs} in it, and the {fed} one is doing the supplying, with {held:.1f} "
            f"watt-hours of its 53.5 left (a watt-hour is one watt for one hour). Since the start "
            f"the laptop has used {got}, and power interruptions reads {s.power_interruptions}."
            + reading
        ),
        standard=(
            f"{build.short}: {span} at {w:g} W ({s.compute_watts:g} W computing, "
            f"{s.display_watts:g} W panel, {s.radio_watts:g} W radio). Packs present: "
            f"{s.batteries_present}. The {fed} bay feeds the bus and ends the stretch at "
            f"{held:.1f} Wh. Delivered so far: {got}. Power interruptions: "
            f"{s.power_interruptions}." + reading
        ),
        expert=(
            f"{w:g} W x {span}; {fed} bay {held:.1f} Wh; {got} delivered; "
            f"{s.power_interruptions} interruptions. Sequential discharge: twin's reading."
        ),
    )


def _airbay_label(s: ShiftState, build: Build, lost: bool, losing: bool) -> str:
    if losing:
        return "The only pack is empty — the machine loses power"
    if lost:
        return "Machine off — a blank cover is in the second bay"
    return {
        0: "One charged pack and a blank cover, machine off",
        1: "Boot on the one pack",
        2: "Morning in the cab on the one pack",
        3: f"Outdoors at {build.nits:,} nits on 5G",
        4: "Pack low — there is no second pack to move to",
        5: "No hot swap — the only pack cannot come out",
    }.get(s.step, "Still on the one pack")


def _airbay_words(s: ShiftState, build: Build, lost: bool, losing: bool,
                  lost_at: int | None) -> str:
    w = s.system_watts
    span = _span(s.duration_seconds)
    held = s.left_bay_wh
    if losing:
        when = _clock(lost_at or 0)
        return L(
            novice=(
                f"The one battery in this {build.short} has run out, {when} after the shift began. "
                f"The second slot holds only a blank cover, so there is nothing to take over and "
                f"the laptop switches off. The counter of power interruptions goes to "
                f"{s.power_interruptions}. {s.unserved_wh:.1f} watt-hours of this stretch's work "
                "never happen."
            ),
            standard=(
                f"{build.short}: the only pack empties {when} into the shift. With an airbay cover in the second "
                f"bay nothing takes over: the bus goes unfed, power interruptions reads "
                f"{s.power_interruptions}, and {s.unserved_wh:.1f} Wh of this stretch goes "
                "unserved."
            ),
            expert=(
                f"Pack exhausted at {when}; airbay, no source. {s.unserved_wh:.1f} Wh unserved."
            ),
        )
    if lost:
        return L(
            novice=(
                f"The laptop is off. The schedule asked for {w:g} watts for {span}, and none of it "
                "was supplied, because the one battery is flat and the second slot holds a cover. "
                "The buyer saved a battery and lost the rest of the day."
            ),
            standard=(
                f"{build.short}, off. The schedule asks for {w:g} W for {span} and the bus supplies none of it: "
                f"{s.unserved_wh:.1f} Wh unserved. It is the same single loss of power, so the "
                f"counter stays at {s.power_interruptions}."
            ),
            expert=f"Unpowered. {s.unserved_wh:.1f} Wh unserved.",
        )
    return L(
        novice=(
            f"This {build.short} was bought with one battery and a blank cover in the second slot. "
            f"For {span} the schedule draws about {w:g} watts, all from that one battery, which "
            f"ends the stretch with {held:.1f} watt-hours of its 53.5. A charged spare would not "
            "help: taking this battery out would switch the laptop off."
        ),
        standard=(
            f"{build.short} with an airbay cover: {span} at {w:g} W, all from the one pack, which "
            f"ends at {held:.1f} Wh. There is nothing to hand over to, so no pack can be changed "
            "while the machine runs."
        ),
        expert=f"{w:g} W x {span}, single pack at {held:.1f} Wh. No hot swap possible.",
    )


def build_shift(model: str = "rb14250", second_bay: str = "pack") -> list[BuildShiftState]:
    """The shift for one build. ``("rb14250", "pack")`` is the default trace's
    numbers and words; the route serves ``simulate()`` itself for that pair."""
    build = BUILDS[model]
    airbay = second_bay == "airbay"
    states = run_shift(sun=build.sun, cab=build.cab, airbay=airbay)
    lost_at = power_lost_at(states)
    default = model == "rb14250" and not airbay
    out: list[BuildShiftState] = []
    for s in states:
        data = s.model_dump()
        if airbay:
            losing = lost_at is not None and s.elapsed_seconds <= lost_at < s.elapsed_seconds + s.duration_seconds
            lost = lost_at is not None and s.elapsed_seconds > lost_at
            data["label"] = _airbay_label(s, build, lost, losing)
            data["description"] = _airbay_words(s, build, lost, losing, lost_at)
            # No pack changes, so no latch moves; a dead machine lights nothing.
            data["active_regions"] = (
                [] if lost else [r for r in s.active_regions if not r.startswith("latch-")]
            )
        elif not default:
            data["label"] = _two_pack_label(s, build)
            data["description"] = _two_pack_words(s, build)
        out.append(BuildShiftState(**data, powered=not s.unserved_wh))
    return out


def build_intro(model: str, second_bay: str) -> tuple[str, str]:
    build = BUILDS[model]
    airbay = second_bay == "airbay"
    states = build_shift(model, second_bay)
    lost_at = power_lost_at(states)
    delivered = states[-1].delivered_wh_total
    outdoor = _watts(build.sun)
    title = f"{build.name}, {'one pack and a cover' if airbay else 'two packs and two spares'}"
    outcome = (
        f"The machine loses power {_clock(lost_at)} in and delivers {delivered:.1f} Wh."
        if lost_at is not None else
        f"It delivers {delivered:.1f} Wh with {states[-1].power_interruptions} power interruptions."
    )
    note = (
        "" if model == "rb14250" else
        " The panel's outdoor 7.5 W is Dell's maximum for the Rugged 13's panel. The Rugged 14 "
        "twin's own 7.5 W is illustrative and above Dell's 5.95 W maximum for that machine's "
        "1,100-nit panel, so the two outdoor loads match here for that reason only."
    )
    return title, (
        f"The same schedule, {outdoor:g} W outdoors. {outcome} The map draws the Rugged 14's "
        f"layout, which has the same two bays.{note}"
    )


__all__ = [
    "BUILDS", "Build", "FACTS", "SECOND_BAY", "PACK_WH_FULL", "build_intro", "build_shift",
    "power_lost_at", "scaled_panel_watts",
]
