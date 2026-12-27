"""Side elevation of the Dell Pro Dual Monitor Arm (MDA20), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
100 x 64 coordinate space that the frontend renders as SVG. One unit is about
one centimetre, so the drawing is roughly in proportion, but it is a diagram
and not a scale drawing: Dell publishes no dimensioned drawing of the arm on a
page this build could read, and the segment lengths are the twin's estimates.

The view is from the side, with the desk on the left and the monitor on the
right, one of the two arms shown. From the desk outward: the desk, the clamp
on its edge, the post, the rigid lower arm, the tension adjustment at the
shoulder, the sprung upper arm, the head, the mounting plate, and the monitor.
The upper arm, head, plate and monitor regions are tall on purpose: each is
the envelope its part moves in as the arm swings, and the frontend draws the
part inside it at the trace's current angle. The spring has its own block
under the upper arm, because it is inside the arm and the argument of the
twin is about it.
"""

from __future__ import annotations

from .arm import KB_ARTICLE, PRODUCT_PAGE, SPEC
from .leveling import L
from .models import ArmAnatomy, ArmRegion, SourceLink, Stat

_MODEL_NOTE = (
    " The spring and its geometry are the twin's model of the standard "
    "mechanism for this kind of arm; Dell's pages read for this twin do not "
    "describe the inside of the arm."
)

_QUOTED = (
    " This figure is quoted from Dell knowledge article 000153027 by the "
    "catalog item the twin was built from; the article refused this build's "
    "request and was not re-read."
)

ANATOMY = ArmAnatomy(
    id="mda20",
    name="Dell Pro Dual Monitor Arm · MDA20",
    vendor="Dell Technologies",
    form_factor="Desk-mounted dual monitor arm, C-clamp or grommet, about 19 lb (Dell)",
    generation="Dell part GP1MK; Quick Release and VESA 100 x 100 mm; on Dell's US store in December 2026",
    # The year the product page was read. No Dell page read gives a launch year.
    year=2026,
    width=100,
    height=64,
    overview=L(
        novice=(
            "A monitor arm clamps to the edge of a desk and holds a screen "
            "in the air, so the screen can be lifted, lowered and pulled "
            "forward by hand and stays where it is left. This one, Dell's "
            "MDA20, has two arms on one post and holds two screens. Dell "
            "says each arm takes a screen weighing between 2.2 and 10 kg. "
            "This twin is about why there is a lowest weight as well as a "
            "highest. An arm like this does not grip the screen in place. A "
            "spring inside pushes up exactly as hard as the screen pulls "
            "down, and a screw sets how hard the spring pushes. The screw "
            "only turns so far each way, so the spring can only be matched "
            "to weights inside a range. A screen that is too light floats "
            "up; one that is too heavy sinks. The picture is the arm seen "
            "from the side, desk on the left, screen on the right. Dell's "
            "pages give the limits. They do not describe the spring, so the "
            "spring here is the usual design for such arms and is marked as "
            "the twin's model, and the arm's lengths and friction are the "
            "twin's estimates."
        ),
        plain=(
            "The Dell Pro Dual Monitor Arm MDA20 clamps to a desk and holds "
            "two monitors, each on its own arm. Dell rates each arm for 2.2 "
            "to 10 kg. The twin shows why the rating has a bottom as well as "
            "a top: the arm balances the monitor with a spring, and a "
            "tension screw sets which weight the spring cancels. Outside "
            "the screw's range a monitor rises or sinks. The map is a side "
            "view, desk on the left and monitor on the right. The limits "
            "are Dell's; the spring model, arm lengths and friction are the "
            "twin's."
        ),
        standard=(
            "The Dell Pro Dual Monitor Arm MDA20 carries two monitors on one "
            "desk clamp, each on its own height-adjustable arm. Dell's page "
            "rates each arm for monitors of 2.2 to 10 kg with a 100 x 100 mm "
            "VESA pattern, and gives the largest screen as 27 inches in its "
            "table and 34 inches in its text. The twin's one idea is that "
            "the weight range is a spring range. An arm of this kind is a "
            "counterbalance: a spring's torque cancels the monitor's weight "
            "torque, and the tension screw sets which weight it cancels. "
            "The map is a side elevation, from the desk and clamp on the "
            "left, up the post and lower arm, through the sprung upper arm "
            "to the head, plate and monitor on the right. The limits are "
            "Dell's. The counterbalance is the standard mechanism and the "
            "twin's model, not Dell's stated design, and the arm length, "
            "friction, reach, arm mass and clamp plate are estimates."
        ),
        technical=(
            "MDA20: dual arm, one C-clamp or grommet. Dell: 2.2 to 10 kg "
            "per arm, VESA 100, 19 to 27 in. (table) or 19 to 34 in. "
            "(text). Side elevation: desk, clamp, post, lower arm, tension, "
            "sprung upper arm, head, plate, monitor. Counterbalance model "
            "and geometry are the twin's."
        ),
        expert=(
            "MDA20. 2.2 to 10 kg per arm (Dell). Counterbalance, geometry "
            "and friction are the twin's model."
        ),
    ),
    regions=[
        ArmRegion(
            id="desk", kind="desk", label="Desk",
            x=2, y=50, w=28, h=6,
            description=(
                "The desk the arm is clamped to, seen edge on. In the trace "
                "it is 30 mm thick, which is invented for the example. The "
                "desk is not part of the product and the twin makes no claim "
                "about what it can carry: the trace reports the moment and "
                "the couple the clamp applies, and whether a given desk "
                "takes that depends on its material and how it is built."
            ),
        ),
        ArmRegion(
            id="clamp", kind="clamp", label="C-clamp",
            x=30, y=47, w=8, h=12,
            description=(
                "The C-clamp on the desk's edge. Everything the two arms "
                "and two monitors weigh, and all of the moment they make by "
                "hanging out in front of the post, goes into the desk here. "
                "Dell's page says the C-clamp suits desk edges and that the "
                "grommet mount needs a 2-inch hole. The limit used in the "
                "trace is a desk up to 53 mm thick for the clamp and "
                "50.8 mm for the grommet." + _QUOTED + " The clamp plate's "
                "0.10 m depth, which turns a moment into a force on the "
                "desk, is the twin's estimate."
            ),
        ),
        ArmRegion(
            id="post", kind="post", label="Post",
            x=30, y=34, w=8, h=13,
            description=(
                "The base post both arms turn on. Dell's page describes a "
                "switch that sets each arm's swivel to 180 or 360 degrees "
                "without taking the arm apart. In the twin the post is the "
                "point moments are taken about: each monitor's weight times "
                "its horizontal distance from here."
            ),
        ),
        ArmRegion(
            id="lower-arm", kind="arm", label="Lower arm",
            x=38, y=22, w=13, h=16,
            description=(
                "The lower arm, from the post up to the shoulder of the "
                "upper arm. In the twin it is rigid and only swivels: it "
                "sets how far forward the monitor sits, not how high. "
                "Dell's page says the upper and lower arms have a cable "
                "slot with clips that keep up to 10 cables in place. The "
                "548 mm depth range the twin's reach estimate is rounded "
                "from is a quoted figure." + _QUOTED
            ),
        ),
        ArmRegion(
            id="tension", kind="tension", label="Tension",
            x=51, y=24, w=8, h=12,
            description=(
                "The tension adjustment, at the shoulder where the upper "
                "arm pivots. Turning it moves the spring's anchor, which "
                "changes the weight the spring cancels. In the twin's model "
                "the balanced mass is linear in the anchor's offset, so "
                "Dell's 2.2 to 10 kg range is a 4.55 to 1 travel of the "
                "anchor. Dell's page says an Allen key is stored under the "
                "arm cover; which screw it turns and in which direction is "
                "in the user's guide, which this build could not open."
                + _MODEL_NOTE
            ),
        ),
        ArmRegion(
            id="upper-arm", kind="arm", label="Upper arm",
            x=59, y=13, w=18, h=34,
            description=(
                "The upper arm: a parallelogram that swings up and down "
                "and keeps the head upright as it does. The block is the "
                "envelope it swings through, and the arm is drawn inside "
                "it at the current angle. The twin takes it to be 0.25 m "
                "long, an estimate; with the quoted 266 mm height range "
                "that is a swing of about 32 degrees either side of level. "
                "The weight's torque about the shoulder is greatest with "
                "the arm level, which is where a wrong tension shows first."
            ),
        ),
        ArmRegion(
            id="spring", kind="spring", label="Spring, inside the upper arm",
            x=59, y=50, w=18, h=7,
            description=(
                "The counterbalance spring. It runs inside the upper arm "
                "from the anchor at the shoulder to a point along the arm, "
                "and its torque cancels the monitor's weight torque. In an "
                "ideal counterbalance both torques follow the same cosine "
                "of the arm's angle, so one setting balances at every "
                "height. Many arms of this kind use a gas strut as the "
                "spring. Dell's pages read for this twin do not say what "
                "the MDA20 uses." + _MODEL_NOTE
            ),
        ),
        ArmRegion(
            id="tilt-head", kind="head", label="Head",
            x=77, y=13, w=6, h=34,
            description=(
                "The head at the end of the upper arm. Dell's page lists "
                "tilt from -35 to +80 degrees, pivot of 90 degrees either "
                "way and 180 degrees of pan. The twin's trace keeps the "
                "screen upright: tilt and pivot move the monitor's centre "
                "of mass by a few centimetres, which the model leaves out."
            ),
        ),
        ArmRegion(
            id="qr-plate", kind="plate", label="Plate",
            x=83, y=13, w=4, h=34,
            description=(
                "The mounting plate. Dell's page lists a 100 x 100 mm "
                "mounting pattern, Dell Quick Release, which snaps Dell "
                "UltraSharp and Dell Pro monitors on without tools, and a "
                "VESA adapter plate in the box for other monitors. A "
                "monitor that does not list 100 x 100 mm fails the twin's "
                "fit check here."
            ),
        ),
        ArmRegion(
            id="monitor", kind="monitor", label="Monitor",
            x=87, y=2, w=9, h=60,
            description=(
                "The load, seen edge on. What matters to the arm is the "
                "monitor's weight without its stand, since the stand comes "
                "off, and the diagonal and VESA pattern. Each monitor's "
                "figures are read from its Dell product page through the "
                "shared mount records, with the page and date on each. "
                "Dell's page for the arm gives the largest monitor as 27 "
                "inches in its table and 34 inches in its text; the twin "
                "checks both and shows both."
            ),
        ),
    ],
    stats=[
        Stat(label="Load per arm (Dell)", value="2.2 to 10 kg"),
        Stat(label="Minimum load in pounds (Dell, two places)", value="4.8 lb in the text; 4.90 lb in the table"),
        Stat(label="Monitor size (Dell, two places)", value="19 to 27 in. in the table; 19 to 34 in. in the text"),
        Stat(label="VESA pattern (Dell)", value="100 x 100 mm"),
        Stat(label="Tilt / pivot / pan (Dell)", value="-35° to +80° / ±90° / 180°"),
        Stat(label="Arm weight (Dell)", value="About 19 lb"),
        Stat(label="Height and depth range (Dell, quoted, not re-read)", value="266 mm and 548 mm"),
        Stat(label="Clamp and grommet desk limits (Dell, quoted, not re-read)", value="53 mm and 50.8 mm"),
        Stat(label="Spring type and arm dimensions", value="Not published on a page this build could read"),
        Stat(label="Upper arm, friction, reach, arm mass, plate", value="0.25 m, 1 N·m, 0.55 m, 2 kg, 0.10 m (the twin's estimates)"),
        Stat(label="Times in the trace", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label="Dell: Dell Pro Dual Monitor Arm MDA20, US product page (load 2.2 to 10 kg, both size limits, VESA 100 x 100, tilt, pivot, pan, weight, cable clips, price)",
            url=PRODUCT_PAGE,
        ),
        SourceLink(
            label="Dell: knowledge article 000153027, The features of the Dell Pro Dual Monitor Arm MDA20 (height and depth range, clamp and grommet limits; quoted, not re-read: the page refused this build's request)",
            url=KB_ARTICLE,
        ),
    ],
)

assert SPEC.vesa_mm == (100, 100)


SESSION_INTRO_TITLE = L(
    novice="A monitor arm balances your screen, and the balance only reaches so far",
    plain="The arm is a balance, so its weight range is a spring range",
    standard="The weight range is a spring range",
    technical="MDA20 fitting trace: balance, drift band, clamp moment",
    expert="MDA20 counterbalance trace",
)

SESSION_INTRO = L(
    novice=(
        "Follow one fitting of a two-arm monitor mount. A 27-inch screen "
        "goes on and floats upward, because the spring inside the arm is "
        "set too strong. A screw sets it right, and the screen then stays "
        "wherever it is put. Later a much heavier screen goes on and sinks, "
        "until the screw is turned as far as it goes. Watch two numbers. "
        "The first is how many screens are drifting, which should be zero "
        "once the screw is set. The second is the twist on the desk clamp, "
        "which grows as screens get heavier and are pulled further "
        "forward. Dell gives the weight limits, 2.2 to 10 kg for each arm. "
        "The spring, the arm's lengths and its friction are this twin's "
        "model and estimates, and every one is marked."
    ),
    plain=(
        "Follow one fitting. A U2724D is mounted with the tension wrong and "
        "rises; the tension is set and it holds through the whole swing; a "
        "second goes on; both are pulled forward; a 10 kg monitor is "
        "swapped in and sinks until the tension is at its maximum; a "
        "39-inch monitor is refused on size. Watch monitors drifting, "
        "which is 0 whenever the tension is set, and the moment on the "
        "clamp. Dell's figures are the limits; the spring model and "
        "geometry are the twin's."
    ),
    standard=(
        "Follow one fitting of a dual monitor arm. A U2724D goes on with "
        "the tension wrong and rises; the tension is set and it holds from "
        "the top of travel to the bottom; a second monitor goes on the "
        "other arm; both are pulled fully forward; a monitor at Dell's "
        "10 kg limit is swapped in and sinks until the tension reaches the "
        "top of its range; and a 39-inch monitor is offered and refused on "
        "size. Two things run beside the drawing: monitors drifting, which "
        "is 0 on every settled step, and the moment on the desk clamp, "
        "which closes as monitors plus arms. The load range, size limits "
        "and monitor weights are Dell's. The counterbalance is the "
        "standard mechanism and the twin's model, and arm length, "
        "friction, reach, arm mass and clamp plate are estimates."
    ),
    technical=(
        "Fitting trace: clamp, mount (rises), tension, swing ±32°, second "
        "arm, full reach, 10 kg swap (sinks), max tension, both at limit, "
        "39 in. refused. Invariants: mounted = holding + drifting; clamp "
        "moment = monitors + arms. Limits are Dell's; model and geometry "
        "are the twin's."
    ),
    expert=(
        "Counterbalance trace. Drifting 0 when settled. Moment = monitors "
        "+ arms. Geometry estimated."
    ),
)
