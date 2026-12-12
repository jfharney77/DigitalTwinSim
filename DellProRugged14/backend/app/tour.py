"""The narrated tour of the Dell Pro Rugged 14 — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats
that move a camera across the power map, peel it from the parts that use
power (panel, processor, memory, radios) to the battery bays and then to the
bus and selector that join them, pin the shift trace at the moments that
carry the story, and narrate each one. The frontend player owns the clock;
nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``swapped-without-stopping``: the low pack is pulled
with the machine running, one pack alone carries the load, and the
power-interruptions counter stays at zero. Every claim the scripts make is
one the engine, the anatomy or ``tests/test_engine.py`` already makes; each
beat's ``trace_cursor`` is the step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``LaptopAnatomy`` is unchanged:

    0  the loads: panel, processor, memory, SSD, radios
    1  the sources: both battery bays, their latches, the DC input
    2  what joins them: the shared power bus and the selector
"""

from __future__ import annotations

from twinkit.tour import (
    TourChoice,
    TourQuestion,
    CameraTarget,
    Tour,
    TourPhoto,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import LaptopAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "swapped-without-stopping"

_LOADS = 0
_SOURCES = 1
_BUS = 2

_POWER = ["bay-left", "bay-right", "latch-left", "latch-right", "selector", "bus"]


def layer_map(anatomy: LaptopAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"bus", "selector"}:
            layers[region.id] = _BUS
        elif region.kind in {"battery", "latch", "charger"}:
            layers[region.id] = _SOURCES
        else:
            layers[region.id] = _LOADS
    return layers


#: What each tour photo shows, as region ids: a step may show a photo only
#: while it lights at least one of them (checked in ``tests/test_tour.py``).
PHOTO_REGIONS: dict[str, tuple[str, ...]] = {
    "latitude-rugged-2016": ("bay-left", "bay-right"),
}


def _photos() -> list[TourPhoto]:
    """Licensed photographs, locked in ``photos.lock.json``; the strings are
    literals copied from ``scripts/fetch_images.py --show`` (docs/IMAGE_PIPELINE.md)."""
    return [
        TourPhoto(
            id="latitude-rugged-2016",
            url="/photos/latitude-rugged-2016-1600.webp",
            caption="Dell's rugged line on a show table in 2016, eight years before the Pro Rugged 14 and not that laptop: Latitude 12 Rugged Tablets in front (named on the sign), a rugged Latitude laptop behind, and two removable battery packs lying loose on the table.",
            credit="MarkScottAustinTX · CC BY-SA 2.0 · Wikimedia Commons",
        ),
    ]


def build_tour(anatomy: LaptopAnatomy) -> Tour:
    """The Pro Rugged 14 tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    power = frame(*_POWER)

    steps = [
        TourStep(
            id="rugged-from-above",
            title="A laptop for where there is no socket",
            script=L(
                novice=(
                    "This is the Dell Pro Rugged 14, a tough laptop for "
                    "people who work outdoors and in vehicles. It is tested "
                    "against drops, dust and rain, and its screen can be "
                    "ordered bright enough for direct sun. We are looking at "
                    "a simplified map of how power moves inside it. Along "
                    "the top are the parts that use power: the screen, the "
                    "processor, the memory and the radios. Along the bottom "
                    "are two battery slots. Most laptops have one. The "
                    "story of this tour is what the second one makes "
                    "possible: a working day longer than any battery, with "
                    "the laptop never switched off."
                ),
                standard=(
                    "The Dell Pro Rugged 14, a semi-rugged 14-inch laptop: "
                    "MIL-STD-810H tested, rated IP53, with a display option "
                    "of 1,100 nits. This map shows where its power comes "
                    "from and where it goes. The loads are along the top: "
                    "panel, processor, memory, SSD, radios. Along the "
                    "bottom are two battery bays, each for a 53.5 Wh pack. "
                    "The shift that follows needs more energy than both "
                    "packs hold, with no charger in reach, and the machine "
                    "is never turned off."
                ),
                expert=(
                    "Pro Rugged 14, 810H / IP53. Loads on top, two 53.5 Wh "
                    "bays below. Shift demand > 107 Wh, no DC in."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_LOADS,
            trace_cursor=0,
            duration_ms=26_000,
        ),
        TourStep(
            id="one-bus-two-bays",
            photo_id="latitude-rugged-2016",
            title="Two bays, one bus",
            script=L(
                novice=(
                    "Look at the bottom half. Two battery bays sit side by "
                    "side, drawn the same size because the batteries in "
                    "them are identical. Above them runs a single strip, "
                    "the power bus. Think of it as the laptop's one main "
                    "power line. Both batteries connect to it, and every "
                    "part of the laptop takes its power from it. Nothing "
                    "is wired to one battery in particular. The laptop is "
                    "starting up now, and in this twin the left battery "
                    "supplies it first while the right one waits. Dell "
                    "does not publish whether the batteries take turns, so "
                    "that part is this twin's own reading."
                ),
                standard=(
                    "Two identical bays, and above them one strip: the "
                    "shared power bus. Both packs connect to it and every "
                    "load draws from it, so no load depends on a "
                    "particular bay. The machine is booting, about 26 W "
                    "for 25 seconds (illustrative), with the left pack "
                    "feeding the bus and the right pack idle at full "
                    "charge. One pack at a time is the twin's reading; "
                    "how the packs share the load is not published in the "
                    "sources this twin could open."
                ),
                expert=(
                    "Both bays feed one bus; loads see the bus only. Boot "
                    "~26 W on the left bay. Sequential discharge is the "
                    "twin's reading."
                ),
            ),
            camera=power,
            region_ids=["bay-left", "bus", "selector"],
            layer_reveal=_SOURCES,
            trace_cursor=1,
            duration_ms=26_000,
        ),
        TourStep(
            id="sunlight-doubles-the-draw",
            title="Sunlight and 5G double the draw",
            script=L(
                novice=(
                    "After three hours in the vehicle, the work moves "
                    "outside into direct sun. The screen goes up to its "
                    "brightest setting, 1,100 nits, and with no Wi-Fi out "
                    "here the laptop sends its reports over the 5G mobile "
                    "network while a satellite receiver tracks its "
                    "position. A bright screen and a transmitting radio "
                    "are the two hungriest things a laptop like this does. "
                    "The draw doubles, from about eight and a half watts "
                    "to about seventeen (illustrative figures), so the "
                    "battery empties twice as fast. By the end of this "
                    "stretch the left battery has about a tenth of its "
                    "charge left."
                ),
                standard=(
                    "After three hours in the cab at about 8.5 W, the work "
                    "moves into direct sun. The panel runs at 1,100 nits, "
                    "the 5G modem uploads and the GNSS receiver tracks "
                    "position, and the bus carries about 17 W "
                    "(illustrative): twice the cab's draw. Eighty minutes "
                    "of it take nearly as much energy as the three hours "
                    "before, and the left pack ends near 5 Wh, under a "
                    "tenth of its charge. Brightness and radio transmit "
                    "decide how often a pack must be swapped."
                ),
                expert=(
                    "Cab 8.5 W, sunlight 17 W (1,100 nits + 5G uplink; "
                    "illustrative). Left bay down to ~5.2 Wh."
                ),
            ),
            camera=frame("panel", "modem-5g", "gnss", "soc", "bus"),
            region_ids=["panel", "modem-5g", "gnss", "bus"],
            layer_reveal=_SOURCES,
            trace_cursor=3,
            duration_ms=26_000,
        ),
        TourStep(
            id="load-moves-over",
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The laptop is now running from the right-hand battery, "
                        "outdoors, with the screen bright and the mobile modem "
                        "sending. Nothing is plugged in. The worker is about to slide "
                        "the nearly empty left-hand battery out. What do you think "
                        "the laptop does at that moment?"
                    ),
                    standard=(
                        "The right pack is supplying 17 W and no charger is attached. "
                        "The low left pack is about to be pulled. What does the "
                        "machine do while the bay is open?"
                    ),
                    expert=(
                        "17 W on the right pack, no AC. Left pack pulled: system "
                        "behaviour?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "It goes to sleep for the moment the bay is open and wakes up "
                            "again when a battery is pushed in"
                        ),
                        standard=(
                            "It drops into sleep while the bay is open and resumes when a "
                            "pack is seated"
                        ),
                        expert=(
                            "Sleeps for the open-bay window, then resumes"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "It keeps running only if a charger is plugged in first. On "
                            "battery alone it would shut down"
                        ),
                        standard=(
                            "It keeps running only with a charger attached; on battery "
                            "alone it shuts down"
                        ),
                        expert=(
                            "Runs only on AC; otherwise shuts down"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "It simply keeps running. The right-hand battery powers "
                            "everything by itself and the power is never interrupted"
                        ),
                        standard=(
                            "It keeps running: the right pack alone carries the whole "
                            "load and power interruptions stays at zero"
                        ),
                        expert=(
                            "Keeps running on one pack; zero interruptions"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "The latch is released and the low battery slides out of the "
                        "left bay while the laptop is running. The number of "
                        "batteries present falls from 2 to 1, and the right-hand "
                        "battery alone carries the whole 17 watts. There is no "
                        "shutdown, no sleep and no charger, and the counter of power "
                        "interruptions reads zero. The honest cost is that there is "
                        "no backup. For as long as the bay is open there is one "
                        "source of power and nothing behind it. A full battery alone "
                        "lasts about three hours at this rate of use."
                    ),
                    standard=(
                        "The low pack slides out of the left bay with the machine "
                        "running. Batteries present falls from 2 to 1 and the right "
                        "pack alone carries the whole 17 W through the bus. No "
                        "shutdown, no sleep, no charger; power interruptions reads "
                        "zero. The cost is redundancy: while the bay is open there is "
                        "one source and nothing behind it."
                    ),
                    expert=(
                        "Batteries present 2 to 1; the right pack carries 17 W. No "
                        "shutdown, sleep or charger; interruptions zero. Cost: no "
                        "redundancy while the bay is open."
                    ),
                ),
            ),
            title="The load moves to the full pack",
            script=L(
                novice=(
                    "The left battery is low. Between the two bays sits a "
                    "small controller chip that watches both batteries, "
                    "and it now moves the laptop over to the full battery "
                    "on the right. It connects the new one before letting "
                    "go of the old one, like gripping the next rung of a "
                    "ladder before releasing the last, so the power line "
                    "never goes dead. Nothing on screen changes. This is "
                    "what makes a swap safe: the battery that needs "
                    "replacing is no longer the one the laptop is "
                    "relying on. Dell does not publish the details of this "
                    "hand-over, so the timing shown is this twin's own "
                    "reading."
                ),
                standard=(
                    "The left pack is below the handover threshold, so the "
                    "selector, the embedded controller and its power-path "
                    "switches drawn between the bays, moves the load to "
                    "the right pack. The move overlaps: the right pack is "
                    "on the bus before the left is released, and the 17 W "
                    "of work carries on. Both packs are seated, only the "
                    "right is supplying. The pack that needs replacing is "
                    "no longer the pack the machine depends on. The "
                    "threshold and the overlap are the twin's reading."
                ),
                expert=(
                    "Left bay < 10%: selector moves the bus to the right "
                    "bay, make-before-break (twin's reading). No gap."
                ),
            ),
            camera=power,
            region_ids=["bay-right", "selector", "bus"],
            layer_reveal=_BUS,
            trace_cursor=4,
            duration_ms=28_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Swapped without stopping",
            script=L(
                novice=(
                    "Here is the idea this laptop is built around. The "
                    "worker flips the latch and slides the low battery out "
                    "of the left bay while the laptop is running. The bay "
                    "is now empty, drawn with a dashed outline. One "
                    "battery is left, and it carries everything by itself: "
                    "the full-brightness screen, the 5G upload, the "
                    "processor. The laptop does not shut down, sleep or "
                    "dim. The counter of power interruptions reads zero. "
                    "There is an honest cost. For as long as the bay is "
                    "open there is no backup, so if the remaining battery "
                    "were pulled by mistake, or were nearly empty itself, "
                    "the laptop would go dark at once. And none of this "
                    "works unless a charged spare is waiting in the bag."
                ),
                standard=(
                    "The twin's one idea. The latch is released and the "
                    "low pack slides out of the left bay with the machine "
                    "running. Batteries present falls from 2 to 1, and the "
                    "right pack alone carries the whole 17 W through the "
                    "bus. No shutdown, no sleep, no charger; power "
                    "interruptions reads zero, and the ledger has drawn "
                    "nothing from the open bay. The honest cost is "
                    "redundancy: while the bay is open there is one source "
                    "and nothing behind it. A full pack alone lasts about "
                    "three hours at this draw and about six at the cab's, "
                    "so a bright screen and a busy radio shorten the "
                    "margin. And the claim depends on a charged spare "
                    "existing."
                ),
                expert=(
                    "Live pull: 2 -> 1 packs, right bay alone at 17 W, 0 "
                    "interruptions, no draw from the open bay. No "
                    "redundancy while open."
                ),
            ),
            camera=power,
            region_ids=["bay-right", "latch-left", "selector", "bus"],
            layer_reveal=_BUS,
            trace_cursor=5,
            duration_ms=36_000,
        ),
        TourStep(
            id="spare-seated",
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "It is winter, -29 °C outside. A fully charged spare battery was left "
                        "in the vehicle for an hour and a half before the worker brings it in "
                        "and seats it. The laptop has switched off. What can that battery do?"
                    ),
                    standard=(
                        "At -29 °C a fully charged spare has been in the vehicle for 90 minutes. "
                        "It is seated in a laptop that has lost power. What happens?"
                    ),
                    expert="-29 °C, spare cold for 90 min, machine off. Outcome on seating?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="It starts the laptop at once, because a full battery is a full battery",
                        standard="It boots the machine normally: it is fully charged",
                        expert="Boots: it is full",
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "It cannot start the laptop. It is full, but too cold to give power "
                            "out as fast as starting up needs"
                        ),
                        standard=(
                            "It cannot boot the machine: full, but too cold to give the 26 W a "
                            "boot asks for"
                        ),
                        expert="Cannot deliver 26 W; no boot",
                    )),
                    TourChoice(text=L(
                        novice="It charges itself back up from the laptop first, then starts it",
                        standard="It takes a short charge from the system first, then boots",
                        expert="Charges, then boots",
                    )),
                ],
                explanation=L(
                    novice=(
                        "A cold battery resists giving energy out. In this twin's model a full "
                        "pack needs to be warmer than about -21.5 °C to give the 26 watts that "
                        "starting up takes, and after 90 minutes in the vehicle the spare is "
                        "about -28.9 °C. A spare kept in an inside pocket would have started "
                        "the laptop. The figures for the battery are estimates."
                    ),
                    standard=(
                        "In the cold model a full pack needs to be above about -21.5 °C to give "
                        "26 W. After 90 minutes at -29 °C the spare is at about -28.9 °C, so it "
                        "cannot boot the machine. A pocket-warm spare can. The pack constants "
                        "are estimates."
                    ),
                    expert=(
                        "Boot floor about -21.5 °C at full charge; spare at -28.9 °C. No boot. "
                        "Constants estimated."
                    ),
                ),
            ),
            title="A charged spare goes in",
            script=L(
                novice=(
                    "A fresh, fully charged battery from the worker's bag "
                    "slides into the empty left bay and the latch clicks "
                    "shut. Two batteries again, and the count of swaps "
                    "completed goes up to one. The new battery simply "
                    "waits, full, while the right one keeps supplying the "
                    "laptop. The energy on board has just jumped by a "
                    "whole battery, and none of it came from a wall "
                    "socket."
                ),
                standard=(
                    "A charged spare, pack C, is seated in the left bay "
                    "and latched. Batteries present returns to 2 and swaps "
                    "completed counts 1. The right pack keeps supplying; "
                    "the spare waits at a full 53.5 Wh. The energy on "
                    "board rose by a whole pack with no charger involved, "
                    "which is the only way this shift can outlast the "
                    "107 Wh it started with."
                ),
                expert=(
                    "Pack C seated left: 2 packs, 1 swap, +53.5 Wh, no DC "
                    "in."
                ),
            ),
            camera=power,
            region_ids=["bay-right", "latch-left", "selector", "bus"],
            layer_reveal=_BUS,
            trace_cursor=6,
            duration_ms=24_000,
        ),
        TourStep(
            id="spare-in-the-truck",
            title="The spare in the truck",
            script=L(
                novice=(
                    "Everything so far happened on a mild day. In the deep cold a full battery "
                    "is not the same as a usable one. Batteries push energy out more slowly the "
                    "colder they get, and a laptop asks for a steady number of watts. So a "
                    "spare that rode in an inside pocket can take over, while the same spare "
                    "left in the truck for an hour and a half cannot even start the machine. "
                    "The map here still shows the mild day. The cold version of the whole "
                    "shift is on the shift page, under conditions."
                ),
                standard=(
                    "This trace is a mild day. At -29 °C the pack's resistance is many times "
                    "higher, and at a constant load it reaches its cut-off voltage with charge "
                    "left. A spare carried in a pocket can boot and run the machine; one left "
                    "in the vehicle for 90 minutes cannot. Dell rates the pack to discharge "
                    "only down to -20 °C. The cold shift is on the shift page, under "
                    "conditions."
                ),
                expert=(
                    "Mild trace shown. At -29 °C a 90-minute vehicle spare cannot boot; a "
                    "pocket spare can. Pack rated to -20 °C. Cold shift on the shift page."
                ),
            ),
            camera=power,
            region_ids=["bay-right", "latch-left", "selector", "bus"],
            layer_reveal=_BUS,
            trace_cursor=6,
            duration_ms=26_000,
        ),
        TourStep(
            id="the-same-swap-mirrored",
            title="The same swap on the other side",
            script=L(
                novice=(
                    "Hours later, after more work outside and a long "
                    "write-up in the vehicle, the right battery runs low "
                    "in its turn. The same thing happens, mirrored. The "
                    "controller moves the laptop over to the fresh "
                    "battery in the left bay, and the worker pulls the low "
                    "one from the right. Once more a single battery "
                    "carries the whole laptop for about a minute. This "
                    "time the laptop is back in the shade and drawing "
                    "half as much, so the lone battery is under half the "
                    "pressure. Power interruptions: still zero."
                ),
                standard=(
                    "After the afternoon outdoors and a long write-up in "
                    "the cab, the right pack is under the threshold. The "
                    "swap repeats, mirrored: the load moves to pack C in "
                    "the left bay and the right pack is pulled live. One "
                    "pack carries the bus again, this time at the cab's "
                    "8.5 W, half the sunlight draw, so the same pack "
                    "alone would last twice as long. Power interruptions "
                    "is still zero, and the ledger has never drawn from "
                    "an open bay."
                ),
                expert=(
                    "Mirror swap: handover to C, right pack pulled live, "
                    "1 pack at 8.5 W. 0 interruptions."
                ),
            ),
            camera=power,
            region_ids=["bay-left", "latch-right", "selector", "bus"],
            layer_reveal=_BUS,
            trace_cursor=9,
            duration_ms=26_000,
        ),
        TourStep(
            id="more-than-two-packs-hold",
            title="More energy than two packs hold",
            script=L(
                novice=(
                    "The shift ends about eleven hours after it began. "
                    "Add it up. The laptop used about 118 watt-hours "
                    "today, and the two batteries it started with held "
                    "107 between them. The rest could only have come from "
                    "the spares that were swapped in while it was "
                    "running. Four batteries passed through two bays, the "
                    "charger was never plugged in, and the laptop was "
                    "never switched off. The watts and hours here are "
                    "illustrative, and this twin does not quote a Dell "
                    "battery-life figure because it could not confirm "
                    "one."
                ),
                standard=(
                    "End of shift, about eleven hours after the boot. The "
                    "ledger's totals: about 118 Wh delivered to the load "
                    "against 107 Wh installed at the start. The "
                    "difference arrived as charged spares, seated while "
                    "the machine ran; run the same shift without them and "
                    "the load goes unserved in this last stretch. Power "
                    "interruptions read zero on every step and the DC "
                    "input was never used. Watts and durations are "
                    "illustrative; no Dell battery-life figure is quoted."
                ),
                expert=(
                    "~118 Wh delivered > 107 Wh installed at start. 2 "
                    "swaps, 0 interruptions, no DC in."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_LOADS,
            trace_cursor=11,
            duration_ms=28_000,
        ),
    ]

    return Tour(
        id="pro-rugged-14-tour",
        title="A shift inside a Pro Rugged 14",
        intro=L(
            novice=(
                "A guided walk through one long working day of this rugged "
                "laptop on swapped batteries, narrated beat by beat. Sit "
                "back and watch, or pause and click anything to look "
                "closer; the tour waits for you."
            ),
            standard=(
                "A narrated walk through a field shift on swapped "
                "batteries. Watch it play, or pause and explore; Resume "
                "tour brings the camera back."
            ),
            expert="Narrated hot-swap shift. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=_photos(),
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: LaptopAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
