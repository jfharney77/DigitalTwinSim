"""Pure engine for the Dell Pro Dual Monitor Arm (MDA20) twin.

``simulate()`` returns the deterministic trace of one fitting session: the arm
clamped to a desk, a monitor mounted with the tension wrong, the tension set,
the arm swung through its travel, a second monitor, both arms pulled fully
forward, a monitor at Dell's weight limit swapped in, and a 39-inch monitor
offered and refused. Same purity rule as every twin in this repo: no FastAPI,
no IO, no timers, no randomness. The frontend owns the playback clock.

The session is a list of events run through a small state machine, and every
number on a state is computed by ``arm.py`` from the two arms' loads, never
typed in. Two identities hold on every step and ``tests/test_engine.py``
recomputes both:

    monitors_mounted == monitors_holding + monitors_drifting
    pole_moment_nm   == monitor_moment_nm + arm_moment_nm

``monitors_drifting`` is 0 on every settled step and 1 on the two steps where
the tension is deliberately left wrong.

Whose numbers. Dell's figures (the 2.2 to 10 kg range, the size limits, the
VESA pattern, each monitor's weight) come from ``arm.SPEC`` and
``twinkit.mount.RECORDS``, each with the page it was read from. The upper
arm's length, the joint friction, the reach, the arm's own mass and the clamp
plate are the twin's estimates. The counterbalance itself is the standard
mechanism for this kind of arm and not Dell's stated design. The tension the
arm ships at, the half-folded starting reach and every time are invented for
the example.
"""

from __future__ import annotations

from twinkit.mount import RECORDS, MountSpec

from . import arm
from .arm import SPEC
from .leveling import L
from .models import (
    ArmLoad,
    ArmState,
    Bound,
    FigureRow,
    FitCheck,
    FitRow,
    TorquePoint,
)

#: The monitor the session mounts, and the one it offers last.
MONITOR = RECORDS["U2724D"]
OFFERED = RECORDS["AW3926QW"]

#: Desk thickness in the session, mm. Invented for the example.
DESK_MM = 30.0

#: The tension the arm arrives at, as a balanced mass, kg. Invented for the
#: example: Dell does not state how the arm ships.
SHIPPED_SETTING_KG = 7.0

#: Where the arms sit before anyone pulls them forward, m. Invented.
FOLDED_REACH_M = SPEC.reach_m.value / 2.0

#: Which twin in this repo models each monitor that has a mount record.
TWIN_OF = {
    "U2723QE": "PhysicsDisplay",
    "UP3221Q": "PhysicsDisplay",
    "U4025QW": "PhysicsDisplay",
    "U2725QE": "PhysicsDisplay",
    "U3225QE": "DellUltraSharp52",
    "U5226KW": "DellUltraSharp52",
    "AW3926QW": "DellAlienwareOLED39",
    "P2726DEB": "DellProP27Conferencing",
    "S2725QS": "Dell27Plus4K",
}

LIMIT_LABEL = "A monitor at Dell's 10 kg limit"

MECHANISM_NOTE = (
    "The spring in the drawing is the standard counterbalance for a "
    "height-adjustable arm, drawn as an ideal one. It is the twin's model, not "
    "Dell's stated design: no Dell page read for this twin says what is inside "
    "the arm. Upper-arm length (0.25 m), joint friction (1 N·m), reach "
    "(0.55 m), arm mass (2 kg) and clamp plate (0.10 m) are the twin's "
    "estimates."
)

DESK_NOTE = (
    "The clamp force is the moment divided by an estimated 0.10 m plate. "
    "Whether a desk carries it depends on the desk, and the twin does not say."
)


def fit_row(monitor: MountSpec) -> FitRow:
    """One monitor against the arm, as the wire model."""
    f = arm.fits(monitor)
    return FitRow(
        model=monitor.model,
        twin=TWIN_OF.get(monitor.model, ""),
        diagonal_in=monitor.diagonal_in,
        panel_kg=monitor.panel_kg,
        vesa=(
            "not stated on the page read"
            if monitor.vesa_mm is None
            else ", ".join(f"{w} x {h}" for w, h in monitor.vesa_mm) + " mm"
        ),
        verdict=f.verdict,
        checks=[FitCheck(id=c.id, passes=c.passes, text=c.text) for c in f.checks],
        size_limits_disagree=f.size_limits_disagree,
        source_url=monitor.source_url,
        read_on=monitor.read_on.isoformat(),
        printed=monitor.printed,
        kg_converted=monitor.kg_converted,
    )


def fit_table() -> list[FitRow]:
    """Every monitor with a mount record, in the shared table's order."""
    return [fit_row(r) for r in RECORDS.values()]


_STATUS_WORD = {"read": "Dell", "quoted": "Dell, quoted", "estimate": "estimate"}


def figures() -> list[FigureRow]:
    """Every number the twin uses, with whose it is."""
    s = SPEC

    def row(fid: str, label: str, value: str, fig: arm.Figure) -> FigureRow:
        return FigureRow(id=fid, label=label, value=value, status=fig.status,
                         source=fig.source, printed=fig.printed)

    min_kg_table = s.load_min_lb_table.value * arm.KG_PER_LB
    return [
        row("load", "Load per arm", f"{s.load_min_kg.value:g} to {s.load_max_kg.value:g} kg", s.load_min_kg),
        row("load-min-text", "Minimum load, page text", f"{s.load_min_lb_description.value:g} lb", s.load_min_lb_description),
        row("load-min-table", "Minimum load, page table", f"{s.load_min_lb_table.value:.2f} lb ({min_kg_table:.2f} kg)", s.load_min_lb_table),
        row("size-table", "Monitor size, page table", f"{s.size_min_in.value:g} to {s.size_max_in_table.value:g} in.", s.size_max_in_table),
        row("size-text", "Monitor size, page text", f"{s.size_min_in.value:g} to {s.size_max_in_description.value:g} in.", s.size_max_in_description),
        row("vesa", "VESA pattern", f"{s.vesa_mm[0]} x {s.vesa_mm[1]} mm", arm.Figure(0, "mm", "read", s.load_min_kg.source, "Mounting Pattern 100 x 100")),
        row("tilt", "Tilt", f"{s.tilt_down_deg.value:g}° to +{s.tilt_up_deg.value:g}°", s.tilt_up_deg),
        row("pivot", "Pivot", f"±{s.pivot_deg.value:g}°", s.pivot_deg),
        row("pan", "Pan", f"{s.pan_deg.value:g}°", s.pan_deg),
        row("weight", "Arm weight", f"about {s.weight_lb.value:g} lb ({s.weight_lb.value * arm.KG_PER_LB:.1f} kg)", s.weight_lb),
        row("cables", "Cable management", f"up to {s.cables.value:g} cables", s.cables),
        row("price", "Price, US store", f"${s.price_usd.value:.2f}", s.price_usd),
        row("height", "Height range", f"{s.height_range_mm.value:g} mm", s.height_range_mm),
        row("depth", "Depth range", f"{s.depth_range_mm.value:g} mm", s.depth_range_mm),
        row("clamp", "C-clamp, desk thickness", f"up to {s.clamp_desk_max_mm.value:g} mm", s.clamp_desk_max_mm),
        row("grommet", "Grommet, desk thickness", f"up to {s.grommet_desk_max_mm.value:g} mm", s.grommet_desk_max_mm),
        row("upper-arm", "Upper arm length", f"{s.upper_arm_m.value:g} m", s.upper_arm_m),
        row("friction", "Joint friction", f"{s.joint_friction_nm.value:g} N·m", s.joint_friction_nm),
        row("reach", "Full reach", f"{s.reach_m.value:g} m", s.reach_m),
        row("arm-mass", "Moving mass of one arm", f"{s.arm_mass_kg.value:g} kg", s.arm_mass_kg),
        row("plate", "Clamp plate depth", f"{s.clamp_plate_m.value:g} m", s.clamp_plate_m),
    ]


def bounds() -> list[Bound]:
    """The closed forms the trace's numbers come from, each with its formula."""
    s = SPEC
    reach = s.reach_m.value
    worst = arm.pole_moment(arm.LOAD_MAX_KG, arm.LOAD_MAX_KG, reach, reach)
    pair = arm.pole_moment(MONITOR.panel_kg, MONITOR.panel_kg, reach, reach)
    return [
        Bound(id="range", label="Tension range", value=f"{arm.range_ratio():.2f} to 1",
              formula="10 kg / 2.2 kg: the balanced mass is linear in the spring anchor's offset"),
        Bound(id="band", label="Hold band, arm level", value=f"±{arm.hold_band_kg(0):.3f} kg",
              formula="friction / (g x upper arm) = 1 N·m / (9.81 x 0.25 m); both inputs are estimates"),
        Bound(id="swing", label="Upper arm swing", value=f"±{arm.swing_deg():.1f}°",
              formula="asin(133 mm / 250 mm), from the quoted 266 mm height range and the estimated arm"),
        Bound(id="pair", label="Two U2724D, full reach", value=f"{pair:.1f} N·m",
              formula="2 x 4.49 kg x 9.81 x 0.55 m + 2 x 2 kg x 9.81 x 0.275 m"),
        Bound(id="worst", label="Two 10 kg monitors, full reach", value=f"{worst:.1f} N·m",
              formula="2 x 10 kg x 9.81 x 0.55 m + 2 x 2 kg x 9.81 x 0.275 m"),
        Bound(id="clamp", label="Clamp couple at that moment", value=f"{arm.clamp_force(worst) / 1000:.2f} kN",
              formula="moment / 0.10 m plate; the plate is an estimate"),
    ]


def _session() -> list[dict]:
    """The session's events with their prose. Numbers are computed here from
    ``arm.py`` so a sentence cannot drift from the state it describes."""
    m = MONITOR.panel_kg
    lo, hi = arm.LOAD_MIN_KG, arm.LOAD_MAX_KG
    band = arm.hold_band_kg(0)
    top = arm.swing_deg()
    band_top = arm.hold_band_kg(top)
    reach = SPEC.reach_m.value
    pair = arm.pole_moment(m, m, reach, reach)
    pair_mon = arm.monitor_moment(m, m, reach, reach)
    arms_nm = arm.arm_moment(reach, reach)
    mixed = arm.pole_moment(hi, m, reach, reach)
    worst = arm.pole_moment(hi, hi, reach, reach)
    worst_kn = arm.clamp_force(worst) / 1000
    rise_nm = arm.net_torque(m, arm.setting_for(SHIPPED_SETTING_KG), 0)
    sink_nm = -arm.net_torque(hi, arm.setting_for(m), 0)
    o = OFFERED
    table, text = SPEC.size_max_in_table.value, SPEC.size_max_in_description.value

    return [
        dict(
            phase="clamped", event=("start", None),
            label="Clamped to a 30 mm desk, both arms empty",
            description=L(
                novice=(
                    "This is a monitor arm: a metal arm that clamps to the "
                    "edge of a desk and holds a screen in the air, so the "
                    "screen can be moved up, down and forward by hand. This "
                    "one has two arms on one post, so it holds two screens. "
                    "Right now it is clamped to a desk 30 mm thick and "
                    "nothing is mounted. The desk in this example is "
                    "invented. The limit quoted from Dell for the clamp is a "
                    "desk up to 53 mm thick, so this one is thin enough. With "
                    "no screens on it, the only load on the clamp is the "
                    "weight of the two arms themselves, and that weight is "
                    "the twin's estimate, not Dell's figure."
                ),
                plain=(
                    "The arm is clamped to a 30 mm desk and both arms are "
                    "empty. The desk is invented for the example; the clamp "
                    "limit quoted from Dell is 53 mm. The only load on the "
                    "clamp is the two arms' own weight, which is the twin's "
                    "estimate."
                ),
                standard=(
                    "The MDA20 is clamped to a 30 mm desk with nothing "
                    "mounted. The desk is invented for the example and sits "
                    "inside the 53 mm C-clamp limit quoted from Dell's "
                    "knowledge article. Zero monitors mounted, zero "
                    "drifting. The clamp already carries a small moment, the "
                    "two arms' own weight at half reach; the arm mass behind "
                    "it is the twin's estimate."
                ),
                technical=(
                    "Clamped, 30 mm desk (quoted limit 53 mm). Both arms "
                    "empty at half reach. Clamp moment is arm self-weight "
                    "only (estimated 2 kg per arm)."
                ),
                expert="Clamped, 30 mm desk. Arms empty. Self-weight moment only.",
            ),
            duration=4000, cost=1,
        ),
        dict(
            phase="mount", event=("mount", ("left", MONITOR.model, m)),
            label="First U2724D on the left arm, tension as it arrived: it rises",
            description=L(
                novice=(
                    f"A 27-inch Dell monitor, the U2724D, goes on the left "
                    f"arm. Without its stand it weighs {m} kg, by Dell's "
                    f"page. Let go of it and it floats upward. Nothing is "
                    f"broken. Inside the arm a spring pushes up to cancel the "
                    f"screen's weight, and a screw sets how hard it pushes. "
                    f"In this example the screw arrived set for a "
                    f"{SHIPPED_SETTING_KG:g} kg screen, so the spring pushes "
                    f"harder than this lighter screen pulls down, and the "
                    f"arm rises. One screen is mounted and one is drifting. "
                    f"The setting the arm arrives at is invented here; Dell "
                    f"does not state it. The spring is the usual design for "
                    f"an arm like this, not something Dell's pages describe."
                ),
                plain=(
                    f"A U2724D ({m} kg without its stand, Dell's figure) "
                    f"goes on the left arm. The tension is set for "
                    f"{SHIPPED_SETTING_KG:g} kg, so the spring is too strong "
                    f"and the monitor rises when released. One mounted, one "
                    f"drifting. The arriving tension is invented for the "
                    f"example, and the spring is the standard mechanism, not "
                    f"Dell's stated design."
                ),
                standard=(
                    f"A U2724D goes on the left arm: {m} kg panel only, from "
                    f"Dell's product page. The tension is still where the "
                    f"arm arrived, cancelling {SHIPPED_SETTING_KG:g} kg, so "
                    f"with the arm level the spring beats the weight by "
                    f"{rise_nm:.1f} N·m against about 1 N·m of friction, and "
                    f"the monitor rises. Monitors drifting: 1. The arriving "
                    f"setting is invented for the example, and the "
                    f"counterbalance is the standard mechanism for this kind "
                    f"of arm, not Dell's stated design."
                ),
                technical=(
                    f"Left arm: U2724D, {m} kg. Setting {SHIPPED_SETTING_KG:g} kg "
                    f"(example). Net +{rise_nm:.1f} N·m at level against an "
                    f"estimated 1 N·m of friction: rises. Drifting 1."
                ),
                expert=f"U2724D {m} kg on a {SHIPPED_SETTING_KG:g} kg setting: +{rise_nm:.1f} N·m, rises.",
            ),
            duration=6000, cost=2,
        ),
        dict(
            phase="tension", event=("tension", ("left", m)),
            label="Tension set for 4.49 kg: the monitor stays where it is left",
            description=L(
                novice=(
                    f"The tension screw is turned until the spring's push "
                    f"matches the screen's {m} kg. Now the screen stays "
                    f"wherever a hand leaves it. This is the idea of the "
                    f"whole arm. The screw can set the spring for any weight "
                    f"from {lo:g} kg to {hi:g} kg, and that span is why Dell "
                    f"gives the arm a weight range at all. A screen lighter "
                    f"than {lo:g} kg would rise even at the weakest setting. "
                    f"A screen heavier than {hi:g} kg would sink even at the "
                    f"strongest. In this model the heaviest is "
                    f"{arm.range_ratio():.2f} times the lightest, so the "
                    f"screw has to move the spring's anchor by that much. "
                    f"The spring model is the twin's, not Dell's."
                ),
                plain=(
                    f"The tension is set to {m} kg and the monitor holds. "
                    f"The screw can balance any mass from {lo:g} to {hi:g} "
                    f"kg, which is Dell's weight range: below it the weakest "
                    f"setting still lifts the monitor, above it the "
                    f"strongest lets it sink. In the twin's model that is a "
                    f"{arm.range_ratio():.2f} to 1 travel of the spring's "
                    f"anchor."
                ),
                standard=(
                    f"The tension is set so the spring cancels {m} kg, and "
                    f"the monitor stays where it is left: net torque zero, "
                    f"monitors drifting 0. The weight range is the spring's "
                    f"range. In an ideal counterbalance the balanced mass is "
                    f"linear in the anchor offset the screw moves, so Dell's "
                    f"{lo:g} to {hi:g} kg is a {arm.range_ratio():.2f} to 1 "
                    f"travel of that offset. Below {lo:g} kg the weakest "
                    f"setting still lifts the monitor; above {hi:g} kg the "
                    f"strongest lets it sink. The range is Dell's figure; "
                    f"the mechanism is the twin's model."
                ),
                technical=(
                    f"Setting {m} kg: net 0, holds. Balanced mass m* = k a b "
                    f"/ (g L), linear in anchor offset b; {lo:g} to {hi:g} kg "
                    f"(Dell) is {arm.range_ratio():.2f} : 1 in b (twin's "
                    f"model)."
                ),
                expert=f"m* = {m} kg, holds. Range {lo:g} to {hi:g} kg = {arm.range_ratio():.2f} : 1 anchor travel.",
            ),
            duration=8000, cost=6,
        ),
        dict(
            phase="swing", event=("swing", ("left", top)),
            label="Raised to the top of travel: it holds",
            description=L(
                novice=(
                    f"The screen is pushed up as far as the arm goes. In "
                    f"this model that tilts the upper arm about "
                    f"{top:.0f} degrees above level. Let go, and it stays. "
                    f"The spring's push and the screen's pull both get "
                    f"weaker by the same amount as the arm tilts, so once "
                    f"they match at one height they match at every height. "
                    f"The arm is also more forgiving up here: a screen could "
                    f"be {band_top:.2f} kg off the setting and still stay, "
                    f"compared with {band:.2f} kg when the arm is level. The "
                    f"angle comes from a 266 mm height range quoted from "
                    f"Dell and an arm length the twin estimated."
                ),
                plain=(
                    f"The arm is raised to the top, about {top:.0f} degrees "
                    f"above level, and the monitor holds. Spring and weight "
                    f"fall off together with angle, so one setting balances "
                    f"at every height. The hold band widens to "
                    f"{band_top:.2f} kg here, from {band:.2f} kg at level."
                ),
                standard=(
                    f"The arm is raised to the top of its travel, "
                    f"+{top:.1f}° on the upper arm, and the monitor holds. "
                    f"Weight torque and spring torque both scale with the "
                    f"cosine of the angle, so a setting that balances at "
                    f"level balances everywhere. Friction holds a wider "
                    f"mismatch here: ±{band_top:.2f} kg against "
                    f"±{band:.2f} kg at level. The angle follows from the "
                    f"266 mm height range quoted from Dell and the twin's "
                    f"0.25 m upper arm."
                ),
                technical=(
                    f"Top of travel, +{top:.1f}°. Both torques scale with "
                    f"cos(theta): still balanced. Hold band ±{band_top:.2f} "
                    f"kg (±{band:.2f} kg at level)."
                ),
                expert=f"+{top:.1f}°: holds. Band ±{band_top:.2f} kg.",
            ),
            duration=5000, cost=2,
        ),
        dict(
            phase="swing", event=("swing", ("left", -top)),
            label="Lowered to the bottom of travel: it holds",
            description=L(
                novice=(
                    f"Now the screen is pulled down as far as it goes, "
                    f"about {top:.0f} degrees below level, and released. It "
                    f"stays again. From top to bottom the screen has moved "
                    f"266 mm, the height range quoted from Dell, and it "
                    f"stayed put at both ends and in the middle without the "
                    f"screw being touched. The middle, with the arm level, "
                    f"is where a wrong setting shows first, because that is "
                    f"where the screen's weight has the most leverage. That "
                    f"is why an arm that is slightly off can stay put near "
                    f"the top and bottom and still creep at eye height."
                ),
                plain=(
                    f"The arm is lowered to the bottom, about {top:.0f} "
                    f"degrees below level, and the monitor holds. Over the "
                    f"full 266 mm of travel the same setting balanced it. "
                    f"Level is where a wrong setting shows first, so an arm "
                    f"that is slightly off creeps at mid-height and holds "
                    f"near the ends."
                ),
                standard=(
                    f"The arm is lowered to the bottom, {-top:.1f}°, and the "
                    f"monitor holds. Across the whole 266 mm of travel one "
                    f"setting balanced it. The hold band is tightest at "
                    f"level, ±{band:.2f} kg, where the weight has its full "
                    f"lever arm, so a monitor slightly off the setting "
                    f"creeps at mid-height and may stay put near either end "
                    f"of travel."
                ),
                technical=(
                    f"Bottom of travel, {-top:.1f}°: holds. Band is tightest "
                    f"at level (±{band:.2f} kg): a small mismatch creeps at "
                    f"mid-height only."
                ),
                expert=f"{-top:.1f}°: holds. Tightest band at level, ±{band:.2f} kg.",
            ),
            duration=5000, cost=2,
        ),
        dict(
            phase="second", event=("mount-tensioned", ("right", MONITOR.model, m)),
            label="Second U2724D on the right arm, tension set first",
            description=L(
                novice=(
                    f"A second U2724D goes on the right arm, and the left "
                    f"arm is brought back to level. Each arm has its own "
                    f"spring and its own screw, so setting one does nothing "
                    f"for the other. This time the right arm's screw is set "
                    f"to {m} kg before anyone lets go, and the screen stays "
                    f"put straight away. Two screens are mounted, and "
                    f"neither is drifting."
                ),
                plain=(
                    f"A second U2724D goes on the right arm. Each arm has "
                    f"its own tension, so the right one is set to {m} kg "
                    f"before release. Two mounted, none drifting."
                ),
                standard=(
                    f"A second U2724D goes on the right arm. Tension is per "
                    f"arm, so the right arm is set to {m} kg before the "
                    f"monitor is released, and it holds at once. Monitors "
                    f"mounted 2, holding 2, drifting 0. The left arm is back "
                    f"at level."
                ),
                technical=(
                    f"Right arm: U2724D, tension preset to {m} kg. Mounted "
                    f"2, drifting 0. Tension is per arm."
                ),
                expert=f"Second U2724D, preset {m} kg. Mounted 2, drifting 0.",
            ),
            duration=5000, cost=2,
        ),
        dict(
            phase="reach", event=("reach", reach),
            label="Both arms pulled fully forward: the clamp carries the moment",
            description=L(
                novice=(
                    f"Both screens are pulled toward the user as far as the "
                    f"arms reach. They still stay where they are left, but "
                    f"something else has changed. The further out a weight "
                    f"hangs, the harder it twists the post, and the clamp on "
                    f"the desk edge has to resist all of that twist. With "
                    f"two {m} kg screens out at an estimated {reach:g} m, "
                    f"the twist is {pair:.1f} newton-metres: "
                    f"{pair_mon:.1f} from the screens and {arms_nm:.1f} from "
                    f"the arms' own weight. The reach and the arms' weight "
                    f"are the twin's estimates. The twin does not say "
                    f"whether a desk can take it, because that depends on "
                    f"the desk."
                ),
                plain=(
                    f"Both arms are pulled fully forward. The monitors "
                    f"still hold, and the moment on the clamp grows to "
                    f"{pair:.1f} N·m: {pair_mon:.1f} from the two monitors "
                    f"at an estimated {reach:g} m and {arms_nm:.1f} from "
                    f"the arms. The twin makes no claim about the desk."
                ),
                standard=(
                    f"Both arms are pulled fully forward, to an estimated "
                    f"{reach:g} m of reach. Balance is unchanged, monitors "
                    f"drifting 0, but the moment on the clamp is now "
                    f"{pair:.1f} N·m: {pair_mon:.1f} from two {m} kg "
                    f"monitors and {arms_nm:.1f} from the arms' own "
                    f"estimated 2 kg each at half reach. Reach and arm mass "
                    f"are the twin's estimates, and the twin does not claim "
                    f"a desk will or will not carry the load."
                ),
                technical=(
                    f"Full reach {reach:g} m (estimate), both forward. "
                    f"Moment {pair:.1f} N·m = {pair_mon:.1f} monitors + "
                    f"{arms_nm:.1f} arms. Drifting 0."
                ),
                expert=f"Full reach: {pair:.1f} N·m = {pair_mon:.1f} + {arms_nm:.1f}.",
            ),
            duration=6000, cost=3,
        ),
        dict(
            phase="swap", event=("mount", ("left", LIMIT_LABEL, hi)),
            label="A 10 kg monitor on the left arm at the old setting: it sinks",
            description=L(
                novice=(
                    f"The left screen is swapped for the heaviest one Dell "
                    f"allows, {hi:g} kg. No product is named here; it stands "
                    f"for any screen at the limit. Nobody touches the screw, "
                    f"so the spring is still set for {m} kg. Let go, and the "
                    f"screen sinks. It is the opposite of what happened "
                    f"with the first screen: then the spring was too "
                    f"strong, and now it is too weak. The arm is not "
                    f"overloaded, since {hi:g} kg is inside Dell's range. It "
                    f"is set wrong. One screen is drifting again."
                ),
                plain=(
                    f"The left monitor is swapped for one at Dell's "
                    f"{hi:g} kg limit, with the tension still at {m} kg. "
                    f"The spring is now too weak and the monitor sinks. The "
                    f"load is within Dell's range; only the setting is "
                    f"wrong. One drifting."
                ),
                standard=(
                    f"The left monitor is swapped for one at Dell's "
                    f"{hi:g} kg limit, no product named, with the tension "
                    f"left at {m} kg. The weight now beats the spring by "
                    f"{sink_nm:.1f} N·m at level, far more than friction "
                    f"holds, and the monitor sinks. Monitors drifting: 1. "
                    f"The load is inside Dell's range; the setting is what "
                    f"is wrong."
                ),
                technical=(
                    f"Left arm: {hi:g} kg on a {m} kg setting. Net "
                    f"-{sink_nm:.1f} N·m at level: sinks. Within Dell's "
                    f"range; wrong setting. Drifting 1."
                ),
                expert=f"{hi:g} kg on a {m} kg setting: -{sink_nm:.1f} N·m, sinks.",
            ),
            duration=6000, cost=2,
        ),
        dict(
            phase="retension", event=("tension", ("left", hi)),
            label="Tension at the top of its range: 10 kg holds, with nothing in reserve",
            description=L(
                novice=(
                    f"The left screw is turned all the way to its strongest "
                    f"setting, and the {hi:g} kg screen holds. There is "
                    f"nothing left to turn. A screen even a little heavier "
                    f"than friction can cover, about {band:.2f} kg more at "
                    f"mid-height, would sink with no way to correct it. "
                    f"That is what the top of Dell's weight range means in "
                    f"this model. The clamp now resists {mixed:.1f} "
                    f"newton-metres, because one of the two screens became "
                    f"much heavier."
                ),
                plain=(
                    f"The left tension goes to its maximum and the {hi:g} kg "
                    f"monitor holds. No adjustment is left: anything more "
                    f"than about {band:.2f} kg heavier would sink at "
                    f"mid-height. The clamp moment is {mixed:.1f} N·m."
                ),
                standard=(
                    f"The left tension goes to the top of its range and the "
                    f"{hi:g} kg monitor holds: monitors drifting 0. The "
                    f"anchor is at the end of its travel, so there is no "
                    f"reserve. A heavier monitor is held only by friction, "
                    f"about {band:.2f} kg at level in this model, and "
                    f"beyond that it sinks. The clamp moment is now "
                    f"{mixed:.1f} N·m with {hi:g} kg on one arm and {m} kg "
                    f"on the other."
                ),
                technical=(
                    f"Left setting at maximum ({hi:g} kg): holds, no "
                    f"reserve beyond the ±{band:.2f} kg friction band. "
                    f"Moment {mixed:.1f} N·m."
                ),
                expert=f"Setting at max, {hi:g} kg holds. Moment {mixed:.1f} N·m.",
            ),
            duration=6000, cost=3,
        ),
        dict(
            phase="limit", event=("mount-tensioned", ("right", LIMIT_LABEL, hi)),
            label="Both arms at Dell's 10 kg limit, fully forward",
            description=L(
                novice=(
                    f"The right screen is swapped for a {hi:g} kg one as "
                    f"well, with its screw set to match. This is the most "
                    f"the arm is rated to hold: {hi:g} kg on each side, "
                    f"both pulled fully forward. Both stay put. The twist "
                    f"on the post is now {worst:.1f} newton-metres. The "
                    f"clamp resists it by squeezing the desk edge, and over "
                    f"a clamp plate the twin estimates at 10 cm that comes "
                    f"to about {worst_kn:.2f} kilonewtons, roughly the "
                    f"weight of 120 kg pressing on the edge. Reach, arm "
                    f"weight and plate size are the twin's estimates, and "
                    f"the twin does not say whether any desk can take it."
                ),
                plain=(
                    f"The right arm also gets a {hi:g} kg monitor, tension "
                    f"set to match. Both hold. With both at full reach the "
                    f"clamp moment is {worst:.1f} N·m, which over an "
                    f"estimated 0.10 m plate is a {worst_kn:.2f} kN couple "
                    f"on the desk edge. The twin makes no claim about the "
                    f"desk."
                ),
                standard=(
                    f"The right arm gets a {hi:g} kg monitor too, tensioned "
                    f"to match, so both arms sit at Dell's limit and both "
                    f"hold. Fully forward, the clamp moment is {worst:.1f} "
                    f"N·m: the most this model produces inside Dell's "
                    f"range. Over an estimated 0.10 m clamp plate that is a "
                    f"couple of about {worst_kn:.2f} kN on the desk's edge. "
                    f"Reach, arm mass and plate are estimates, and the twin "
                    f"does not claim a desk will or will not carry it."
                ),
                technical=(
                    f"Both arms {hi:g} kg, full reach, both forward: "
                    f"{worst:.1f} N·m, {worst_kn:.2f} kN over a 0.10 m "
                    f"plate (estimates). Drifting 0."
                ),
                expert=f"2 x {hi:g} kg at full reach: {worst:.1f} N·m, {worst_kn:.2f} kN.",
            ),
            duration=6000, cost=3,
        ),
        dict(
            phase="refused", event=("offer", o.model),
            label="An Alienware 39 offered: refused on size",
            description=L(
                novice=(
                    f"Last, someone asks whether the arm could hold a much "
                    f"wider screen, the 39-inch Alienware AW3926QW. The "
                    f"twin checks three things against Dell's figures. "
                    f"Weight: {o.panel_kg} kg without its stand, which is "
                    f"inside {lo:g} to {hi:g} kg, so the spring could "
                    f"balance it. Mounting holes: 100 by 100 mm, the same "
                    f"as the arm. Size: {o.diagonal_in:g} inches, and here "
                    f"it fails. Dell's page gives the largest screen as "
                    f"{table:g} inches in one place and {text:g} inches in "
                    f"another, and this screen is past both. So the answer "
                    f"is no, and it is the size that says so, not the "
                    f"weight. Nothing is mounted in this step."
                ),
                plain=(
                    f"An Alienware AW3926QW is offered. Its {o.panel_kg} kg "
                    f"is within the weight range and its VESA pattern "
                    f"matches, but at {o.diagonal_in:g} in. it is larger "
                    f"than both of Dell's size limits ({table:g} in. in the "
                    f"page's table, {text:g} in. in its text). Refused on "
                    f"size. Nothing is mounted."
                ),
                standard=(
                    f"An Alienware AW3926QW is offered and checked against "
                    f"Dell's figures. Weight passes: {o.panel_kg} kg panel "
                    f"only, inside {lo:g} to {hi:g} kg. VESA passes: 100 x "
                    f"100 mm. Size fails: {o.diagonal_in:g} in. is outside "
                    f"both limits Dell's page gives, {table:g} in. in the "
                    f"Tech Specs table and {text:g} in. in the "
                    f"Compatibility text. The arm is refused on size alone; "
                    f"the spring could have balanced it. Nothing is "
                    f"mounted, and the two limits are shown as Dell "
                    f"publishes them."
                ),
                technical=(
                    f"AW3926QW offered: {o.panel_kg} kg (in range), VESA "
                    f"100 (match), {o.diagonal_in:g} in. (outside both "
                    f"{table:g} and {text:g} in.). Refused on size."
                ),
                expert=f"AW3926QW: weight and VESA pass, {o.diagonal_in:g} in. fails. Refused.",
            ),
            duration=8000, cost=2,
        ),
    ]


def _load(side: str, a: dict) -> ArmLoad:
    mass = a["mass"]
    setting = arm.setting_for(a["setting_kg"])
    theta = a["theta"]
    mounted = a["monitor"] is not None
    weight = arm.weight_torque(mass, theta)
    spring = arm.spring_torque(setting, theta)
    return ArmLoad(
        id=side,
        label="Left arm" if side == "left" else "Right arm",
        monitor=a["monitor"],
        mass_kg=mass,
        setting_kg=round(a["setting_kg"], 6),
        setting=round(setting, 6),
        anchor_offset=round(arm.anchor_offset(setting), 4),
        theta_deg=round(theta, 3),
        reach_m=a["reach"],
        weight_torque_nm=round(weight, 4),
        spring_torque_nm=round(spring, 4),
        net_torque_nm=round(spring - weight, 4) if mounted else 0.0,
        hold_band_kg=round(arm.hold_band_kg(theta), 4),
        drift=arm.drift(mass, setting, theta) if mounted else "empty",
        curve=[
            TorquePoint(theta_deg=round(t, 3), weight_nm=round(w, 4), spring_nm=round(s, 4))
            for t, w, s in arm.torque_curve(mass, setting)
        ] if mounted else [],
    )


def simulate() -> list[ArmState]:
    """The session as pure data: the events run through the state machine."""
    if not arm.desk_fits(DESK_MM):
        raise ValueError("the example desk is thicker than the quoted clamp limit")
    arms = {
        side: dict(monitor=None, mass=0.0, setting_kg=SHIPPED_SETTING_KG,
                   theta=0.0, reach=FOLDED_REACH_M)
        for side in ("left", "right")
    }
    offered: FitRow | None = None
    states: list[ArmState] = []
    elapsed = 0
    for i, s in enumerate(_session()):
        kind, arg = s["event"]
        focus = "left"
        if kind == "start":
            active = ["desk", "clamp", "post"]
        elif kind in ("mount", "mount-tensioned"):
            side, name, mass = arg
            focus = side
            arms[side].update(monitor=name, mass=mass)
            arms["left"]["theta"] = arms["right"]["theta"] = 0.0
            active = ["monitor", "qr-plate", "tilt-head", "upper-arm", "spring"]
            if kind == "mount-tensioned":
                arms[side]["setting_kg"] = mass
                active.append("tension")
        elif kind == "tension":
            side, kg = arg
            focus = side
            arms[side]["setting_kg"] = kg
            active = ["tension", "spring", "upper-arm", "monitor"]
        elif kind == "swing":
            side, theta = arg
            focus = side
            arms[side]["theta"] = theta
            active = ["upper-arm", "spring", "tilt-head", "qr-plate", "monitor"]
        elif kind == "reach":
            arms["left"]["reach"] = arms["right"]["reach"] = arg
            active = ["monitor", "upper-arm", "lower-arm", "post", "clamp", "desk"]
        elif kind == "offer":
            offered = fit_row(RECORDS[arg])
            active = ["monitor", "qr-plate"]
        else:
            raise ValueError(f"unknown event {kind!r}")
        if kind in ("mount", "mount-tensioned", "tension") and states and states[-1].phase in ("reach", "swap", "retension"):
            # Once the arms are forward, every later step also loads the clamp.
            active += [r for r in ("lower-arm", "post", "clamp") if r not in active]

        loads = [_load(side, arms[side]) for side in ("left", "right")]
        mounted = sum(1 for a in loads if a.monitor is not None)
        drifting = sum(1 for a in loads if a.drift in ("rises", "sinks"))
        left, right = arms["left"], arms["right"]
        mon = round(arm.monitor_moment(left["mass"], right["mass"], left["reach"], right["reach"]), 3)
        own = round(arm.arm_moment(left["reach"], right["reach"]), 3)
        total = round(mon + own, 3)

        elapsed += s["duration"]
        states.append(
            ArmState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=active,
                focus=focus,
                arms=loads,
                monitors_mounted=mounted,
                monitors_holding=mounted - drifting,
                monitors_drifting=drifting,
                settled=drifting == 0,
                pole_moment_nm=total,
                monitor_moment_nm=mon,
                arm_moment_nm=own,
                clamp_force_n=round(arm.clamp_force(total), 1),
                desk_mm=DESK_MM,
                offered=offered if kind == "offer" else None,
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states
