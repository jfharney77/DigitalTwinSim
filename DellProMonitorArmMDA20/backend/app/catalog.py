"""Catalog for the MDA20 monitor-arm twin: backend data, not frontend code.
Categories map onto the side elevation via ``region_ids`` so the UI can light
up where an entry lives. The arm is one fixed product, so the entries are not
things you order: they are the limits Dell states, the adjustments, the desk
mounting, the twin's own estimates, and a last category that keeps what Dell
publishes apart from what it does not. A figure is Dell's, read from the US
product page on 2026-12-17, unless the entry says it is quoted and not
re-read, or the twin's."""

from __future__ import annotations

from . import arm
from .arm import SPEC
from .leveling import L
from .models import CatalogCategory, CatalogOption

_QUOTED = (
    "Quoted from Dell knowledge article 000153027 by the catalog item this "
    "twin was built from. The article refused this build's request, so the "
    "figure was not re-read."
)

_MIN_TABLE_KG = SPEC.load_min_lb_table.value * arm.KG_PER_LB

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="load",
        name="Load: what each arm balances",
        blurb=(
            "Dell rates each arm for a range of monitor weights. The twin's "
            "claim is that the range is the span of the tension setting."
        ),
        limits="2.2 to 10 kg per arm, monitor without its stand (Dell)",
        region_ids=["tension", "spring", "upper-arm", "monitor"],
        options=[
            CatalogOption(
                id="load-range",
                name="2.2 to 10 kg per arm",
                summary="Dell's range, from the product page's Compatibility text.",
                details=(
                    "Dell's page: monitors weighing between 2.2 to 10.0 kg "
                    "(4.8 to 22.0 lbs). The figure is per arm and for the "
                    "monitor head alone, because the stand comes off before "
                    "a monitor goes on an arm. The twin reads each monitor's "
                    "weight without its stand from that monitor's own Dell "
                    "page."
                ),
            ),
            CatalogOption(
                id="load-min-two-figures",
                name="The minimum, in pounds, twice",
                summary="4.8 lb in the page's text, 4.90 lb in its table.",
                details=(
                    "The same Dell page gives the lightest monitor as 4.8 lb "
                    "in its Compatibility text, beside 2.2 kg, and as "
                    f"4.90 lb ({_MIN_TABLE_KG:.2f} kg) in its Tech Specs "
                    "table. 2.2 kg is 4.85 lb, so the two are roundings of "
                    "one figure in different directions. The twin uses "
                    "2.2 kg and shows both."
                ),
            ),
            CatalogOption(
                id="counterbalance",
                name="Why there is a minimum at all",
                summary="The twin's model: a spring cancels the weight, and a screw sets which weight.",
                details=L(
                    novice=(
                        "A shelf has a heaviest load and no lightest one. "
                        "An arm like this has both, because it does not "
                        "hold the screen up the way a shelf does. A spring "
                        "pushes up as hard as the screen pulls down. A "
                        "screw sets how hard the spring pushes, and it can "
                        "only be turned so far each way. Set as weak as it "
                        "goes, the spring still lifts a screen lighter than "
                        "2.2 kg. Set as strong as it goes, it cannot hold "
                        "one heavier than 10 kg. This is how arms of this "
                        "kind usually work. Dell's pages do not describe "
                        "the inside of this one, so this is the twin's "
                        "model."
                    ),
                    standard=(
                        "An arm of this kind is a counterbalance. A spring's "
                        "torque about the upper arm's shoulder cancels the "
                        "monitor's weight torque, and the tension screw "
                        "moves the spring's anchor to set which weight is "
                        "cancelled. With an ideal counterbalance the "
                        "balanced mass is linear in the anchor's offset, so "
                        f"2.2 to 10 kg is a {arm.range_ratio():.2f} to 1 "
                        "travel of the anchor. Below the range the weakest "
                        "setting still lifts the monitor; above it the "
                        "strongest lets it sink. This is the standard "
                        "mechanism and the twin's model, not Dell's stated "
                        "design."
                    ),
                    expert=(
                        "Counterbalance: m* = k a b / (g L), linear in "
                        f"anchor offset b. 2.2 to 10 kg = {arm.range_ratio():.2f} "
                        ": 1 in b. The twin's model, not Dell's."
                    ),
                ),
            ),
            CatalogOption(
                id="hold-band",
                name="How far off the setting a monitor can be",
                summary=f"About ±{arm.hold_band_kg(0):.2f} kg with the arm level, on the twin's estimates.",
                details=(
                    "Friction in the joint holds a small mismatch between "
                    "the monitor and the setting. The mismatch it holds, as "
                    "a mass, is friction / (g x arm length x cos angle). "
                    "With the twin's estimates of 1 N·m and 0.25 m that is "
                    f"±{arm.hold_band_kg(0):.3f} kg with the arm level and "
                    f"±{arm.hold_band_kg(arm.swing_deg()):.3f} kg at either "
                    "end of travel. A monitor outside the band creeps at "
                    "mid-height and may stay put near the ends. Both inputs "
                    "are estimates, so the band is too: a stiffer joint "
                    "widens it in proportion."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="fit",
        name="Fit: size and mounting pattern",
        blurb=(
            "Whether a monitor goes on the arm at all. Dell's page gives "
            "the largest monitor twice and the two figures differ."
        ),
        limits="19 to 27 in. (Dell's table) or 19 to 34 in. (Dell's text); VESA 100 x 100 mm",
        region_ids=["qr-plate", "tilt-head", "monitor"],
        options=[
            CatalogOption(
                id="size-table",
                name="19 to 27 inches, in the Tech Specs table",
                summary="Maximum Screen Size Supported 27\".",
                details=(
                    "The product page's Tech Specs table lists a minimum "
                    "screen size of 19 inches and a maximum of 27 inches."
                ),
            ),
            CatalogOption(
                id="size-text",
                name="19 to 34 inches, in the Compatibility text",
                summary="Monitors: 19 to 34 inch.",
                details=(
                    "The same page's Compatibility text says monitors of 19 "
                    "to 34 inch, and its text on the grommet mount says it "
                    "supports monitors up to 34 inches. The twin does not "
                    "pick one. A monitor up to 27 inches passes both, a "
                    "monitor over 34 inches fails both, and one between "
                    "them, such as the 31.5-inch U3225QE, is reported as "
                    "fitting by one of Dell's two limits."
                ),
            ),
            CatalogOption(
                id="vesa-100",
                name="VESA 100 x 100 mm, with Quick Release",
                summary="Mounting Pattern 100 x 100; a VESA adapter plate is in the box.",
                details=(
                    "Dell's page lists a 100 x 100 mm mounting pattern, "
                    "Dell Quick Release for Dell UltraSharp and Dell Pro "
                    "monitors, and a Dell VESA adapter plate in the box. "
                    "The page also says select Dell Pro Micro, Ultra and "
                    "Wyse systems can be mounted for an all-in-one setup; "
                    "the twin models monitors only."
                ),
            ),
            CatalogOption(
                id="suite-monitors",
                name="The suite's monitors against the arm",
                summary="Ten monitors with mount records; the trace page lists each verdict.",
                details=(
                    "Every monitor with a mount record in this repository "
                    "is checked: weight without stand, diagonal and VESA "
                    "pattern, each read from the monitor's Dell product "
                    "page on 2026-12-17. The 27-inch monitors fit. The "
                    "U3225QE fits by one of Dell's two size limits. The "
                    "39-inch, 40-inch and 52-inch monitors are out on "
                    "size, and the UltraSharp 52 and UP3221Q are also over "
                    "10 kg."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="motion",
        name="Adjustment: where the monitor can go",
        blurb="The ranges of each adjustment. Angles are Dell's; the two travel figures are quoted.",
        limits="Tilt -35° to +80°, pivot ±90°, pan 180° (Dell)",
        region_ids=["tilt-head", "upper-arm", "lower-arm", "post"],
        options=[
            CatalogOption(
                id="tilt-pivot-pan",
                name="Tilt, pivot and pan",
                summary="-35° to +80°, ±90°, 180°.",
                details=(
                    "From the product page's Tech Specs table. The trace "
                    "keeps the monitor upright; tilt and pivot shift its "
                    "centre of mass by a few centimetres, which the model "
                    "leaves out."
                ),
            ),
            CatalogOption(
                id="swivel-switch",
                name="Swivel: 180° or 360°, by a switch",
                summary="A switch on the arm changes the swivel limit without disassembly.",
                details=(
                    "Dell's page describes a swivel switch that sets the "
                    "swivel angle to 180 or 360 degrees without removing "
                    "any part of the arm. At 180 degrees an arm cannot "
                    "swing behind the desk edge, for a desk against a wall."
                ),
            ),
            CatalogOption(
                id="height-range",
                name="Height range: 266 mm",
                summary="Quoted, not re-read.",
                details=(
                    _QUOTED + " With the twin's 0.25 m upper arm, 266 mm of "
                    f"travel is a swing of ±{arm.swing_deg():.1f}° about "
                    "level."
                ),
            ),
            CatalogOption(
                id="depth-range",
                name="Depth range: 548 mm",
                summary="Quoted, not re-read.",
                details=(
                    _QUOTED + " The twin's full reach of 0.55 m, the "
                    "horizontal distance from the post to the monitor used "
                    "for the clamp moment, is an estimate rounded from this "
                    "figure. A depth range is not a reach, so treat the "
                    "0.55 m as the twin's."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="desk",
        name="Desk: what the clamp passes on",
        blurb=(
            "The arm stands on one clamp. The twin reports the load it "
            "puts into the desk and makes no claim about the desk."
        ),
        limits="C-clamp to 53 mm, grommet to 50.8 mm (Dell, quoted, not re-read)",
        region_ids=["clamp", "post", "desk"],
        options=[
            CatalogOption(
                id="c-clamp",
                name="C-clamp on the desk edge",
                summary="Desks up to 53 mm thick (quoted, not re-read).",
                details=(
                    "Dell's page says the C-clamp is ideal for desk edges. "
                    "The 53 mm (2.1 in.) thickness limit is the quoted "
                    "figure. " + _QUOTED
                ),
            ),
            CatalogOption(
                id="grommet",
                name="Grommet through the desk",
                summary="A 2-inch hole (Dell's page); desks up to 50.8 mm (quoted, not re-read).",
                details=(
                    "Dell's page says the grommet mount only needs a 2-inch "
                    "hole. The 50.8 mm (2 in.) desk thickness limit is the "
                    "quoted figure. " + _QUOTED
                ),
            ),
            CatalogOption(
                id="clamp-moment",
                name="The moment on the clamp",
                summary="Monitors plus arms, each weight times its distance from the post.",
                details=(
                    "The twin's sum: each monitor's weight times its reach, "
                    "plus each arm's own weight at half its reach. Two "
                    "U2724D monitors at full reach give "
                    f"{arm.pole_moment(4.49, 4.49, 0.55, 0.55):.1f} N·m and "
                    "two monitors at Dell's 10 kg limit give "
                    f"{arm.pole_moment(10, 10, 0.55, 0.55):.1f} N·m. Over an "
                    "estimated 0.10 m clamp plate the larger is a couple of "
                    f"about {arm.clamp_force(arm.pole_moment(10, 10, 0.55, 0.55)) / 1000:.2f} kN "
                    "on the desk's edge. Reach, arm mass and plate are "
                    "estimates. Whether a desk carries that depends on the "
                    "desk, and the twin does not say."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="estimates",
        name="The twin's estimates",
        blurb=(
            "Five numbers the model needs and no Dell page read for this "
            "twin gives. Each one moves a result in a known way."
        ),
        limits="None of these is Dell's figure",
        region_ids=["upper-arm", "spring", "lower-arm", "clamp"],
        options=[
            CatalogOption(
                id="est-upper-arm",
                name="Upper arm length: 0.25 m",
                summary="Sets the swing angle and the hold band.",
                details=(
                    "A longer arm swings through a smaller angle for the "
                    "same 266 mm and holds a smaller mismatch for the same "
                    "friction."
                ),
            ),
            CatalogOption(
                id="est-friction",
                name="Joint friction: 1 N·m",
                summary="Sets the hold band in direct proportion.",
                details=(
                    "Twice the friction holds twice the mismatch. A "
                    "measurement on a real arm would replace this."
                ),
            ),
            CatalogOption(
                id="est-reach",
                name="Full reach: 0.55 m",
                summary="Sets the monitors' share of the clamp moment in direct proportion.",
                details=(
                    "Rounded from the quoted 548 mm depth range. The "
                    "monitor's centre of mass also sits a few centimetres "
                    "in front of the plate, which is left out."
                ),
            ),
            CatalogOption(
                id="est-arm-mass",
                name="Moving mass of one arm: 2 kg",
                summary="Sets the arms' share of the clamp moment.",
                details=(
                    "Dell gives about 19 lb for the whole product, clamp "
                    "and post included, and no figure for an arm alone. "
                    "The twin takes 2 kg per arm acting at half its reach."
                ),
            ),
            CatalogOption(
                id="est-plate",
                name="Clamp plate depth: 0.10 m",
                summary="Turns the moment into a force on the desk's edge.",
                details=(
                    "The couple is the moment divided by this depth, so a "
                    "shallower plate means a larger force for the same "
                    "moment."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="published",
        name="Published and not published",
        blurb="What Dell's product page states about the product, and what no page read for this twin states.",
        limits="Product page read 2026-12-17; the knowledge article and user's guide could not be opened",
        region_ids=[],
        options=[
            CatalogOption(
                id="pub-price-part",
                name="Price and part numbers",
                summary="$369.99 on Dell's US store; Dell part GP1MK.",
                details=(
                    "Dell Price $369.99 with Add to Cart on 2026-12-17. The "
                    "page shows manufacturer part GP1MK in its header and "
                    "Manufacturer Part Number 8KKRR in its Tech Specs "
                    "table. Warranty: 3 years limited hardware."
                ),
            ),
            CatalogOption(
                id="pub-weight-box",
                name="Weight and what is in the box",
                summary="About 19 lb; arm, VESA adapter plate, Allen key, documentation.",
                details=(
                    "Weight (Approximate) 19 lb, and listed dimensions of "
                    "8.30 x 15.70 x 22 inches. In the box: the monitor arm, "
                    "a Dell VESA adapter plate, an Allen key and "
                    "documentation."
                ),
            ),
            CatalogOption(
                id="unpub-mechanism",
                name="Not published: what is inside the arm",
                summary="No page read says whether the arm uses a gas strut or a coil spring, or gives a segment length.",
                details=(
                    "The product page does not describe the mechanism or "
                    "give arm dimensions, joint friction or clamp plate "
                    "size. The user's guide may; Dell's support site "
                    "refused this build's requests for it and for "
                    "knowledge article 000153027. Until one is read, the "
                    "counterbalance stays the twin's model and the five "
                    "numbers stay estimates."
                ),
            ),
            CatalogOption(
                id="unpub-shipped-tension",
                name="Not published: the tension the arm ships at",
                summary="The trace's 7 kg starting setting is invented for the example.",
                details=(
                    "The trace needs a first setting that is wrong for a "
                    "4.49 kg monitor, and uses 7 kg. No Dell page read "
                    "says how the arm is set when it arrives."
                ),
            ),
        ],
    ),
]
