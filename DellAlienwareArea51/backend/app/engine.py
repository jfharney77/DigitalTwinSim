"""Pure airflow engine for the Alienware Area-51 desktop.

``simulate()`` returns the deterministic trace of a full-tower gaming desktop
going from dark to a long gaming session and back, with every step's air
drawn up as a ledger. Same purity rule as every other twin in this repo: no
FastAPI, no IO, no timers, no randomness — the frontend owns the playback
clock, and each ``AirflowState`` is plain data the renderer consumes.

The one idea is **positive pressure**. Every fan in the case blows in, and
no fan pulls out. Air is not compressed to any degree that matters at these
pressures, so what the fans bring in has to leave, and it leaves through the
passive openings at the rear because the inside sits a few pascals above the
room. On every step

    intake  = front + bottom + top           (three fan banks, all filtered)
    exhaust = rear vent + slot vents         (no fan behind either)
    intake == exhaust                        exhaust fans == 0
    unfiltered intake == 0                   (every leak blows outward)

``exhaust_fans`` is counted from ``FANS`` below, not typed in. ``airflow()``
is the general balance, and ``layouts()`` runs it for other fan arrangements,
which is where the contrast lives: turn enough fans round and the same case
goes negative, the leaks reverse, and unfiltered air comes in.

What is published and what is not. That every fan is an intake, the fan
sizes and positions, the filters and the passive rear exhaust are Dell's
description as reported at launch (see anatomy.py sources). The processor's
and the card's power limits are AMD's and NVIDIA's figures. Every airflow
figure in CFM, the pressure, the split between the two rear openings, the
per-step watts and fan speeds, and the timings are illustrative: Dell
publishes none of them.
"""

from __future__ import annotations

from typing import NamedTuple

from .leveling import L
from .models import AirflowState, LayoutRow


class FanBank(NamedTuple):
    id: str            # also the anatomy region id
    name: str
    count: int
    size_mm: int
    direction: str     # "in" or "out"
    cfm_each: int      # illustrative installed flow per fan at full speed
    filter_id: str     # the anatomy region of the filter it draws through


# Dell's layout as reported at launch: two 180 mm fans at the front, two
# 140 mm fans at the bottom feeding the graphics card, and two or three
# 120 mm fans at the top on the liquid cooler's radiator (three with the
# 360 mm cooler drawn here). All of them intakes. The CFM figures are
# illustrative installed flows, not Dell's.
FANS: tuple[FanBank, ...] = (
    FanBank("fans-front", "Front, 2 x 180 mm", 2, 180, "in", 110, "filter-front"),
    FanBank("fans-bottom", "Bottom, 2 x 140 mm", 2, 140, "in", 70, "filter-bottom"),
    FanBank("fans-top", "Top, 3 x 120 mm on the radiator", 3, 120, "in", 40, "filter-top"),
)

INTAKE_FANS = sum(f.count for f in FANS if f.direction == "in")    # 7
EXHAUST_FANS = sum(f.count for f in FANS if f.direction == "out")  # 0
FULL_SPEED_CFM = sum(f.count * f.cfm_each for f in FANS if f.direction == "in")  # 480

# The passive openings at the rear, by their share of the open area
# (illustrative). Dell says heated air is expelled out the back; how it
# divides between the main vent and the vented slot covers is not published.
VENT_SHARE: dict[str, float] = {"rear-vent": 0.8, "slot-vent": 0.2}

# Orifice flow: Q = K * sqrt(dP). K for all the rear openings together, in
# CFM per root-pascal (illustrative): full speed pressurises the case to
# (480 / 120)^2 = 16 Pa.
VENT_K = 120.0

# Heat carried by air: watts per CFM per kelvin, from air's density
# (1.2 kg/m3), specific heat (1005 J/kg.K) and 1 CFM = 0.000471947 m3/s.
AIR_W_PER_CFM_K = 1.2 * 1005 * 0.000471947  # about 0.569

# Published limits for the build the trace plays. AMD rates the Ryzen 7
# 9850X3D at 120 W TDP; AM5 parts of that class may draw up to 162 W at the
# socket (package power tracking, PPT = 1.35 x TDP). NVIDIA gives the
# GeForce RTX 5090's total graphics power as 575 W.
CPU_TDP_W = 120
CPU_PPT_W = 162
GPU_PEAK_W = 575
# Everything else that ends up as heat in the case: board, memory, drives,
# fans, the pump and the supply's own losses. Illustrative.
REST_PEAK_W = 75
PEAK_HEAT_W = CPU_TDP_W + GPU_PEAK_W + REST_PEAK_W  # 770

# A 120 mm fan for the counterfactual rows (illustrative, same scale as the
# top fans but without a radiator in front of it).
REAR_FAN_CFM = 55


def pressure(net_cfm: float) -> float:
    """Case pressure relative to the room for a net fan flow (in minus out):
    the pressure at which the passive openings pass exactly that flow.
    Positive when more is blown in than pulled out."""
    magnitude = (abs(net_cfm) / VENT_K) ** 2
    return round(magnitude if net_cfm >= 0 else -magnitude, 1)


def airflow(fan_in_cfm: int, fan_out_cfm: int) -> dict[str, float]:
    """The balance for any fan arrangement. The passive openings carry the
    difference, in whichever direction the pressure pushes it:

        fan_in + unfiltered_in == fan_out + passive_out
    """
    net = fan_in_cfm - fan_out_cfm
    return {
        "passive_out_cfm": max(0, net),
        "unfiltered_in_cfm": max(0, -net),
        "pressure_pa": pressure(net),
    }


def vent_split(passive_out_cfm: int) -> dict[str, int]:
    """Divide the passive exhaust between the rear openings by open area. The
    last opening takes the remainder, so the parts always sum to the whole."""
    ids = list(VENT_SHARE)
    out: dict[str, int] = {}
    left = passive_out_cfm
    for vid in ids[:-1]:
        out[vid] = round(passive_out_cfm * VENT_SHARE[vid])
        left -= out[vid]
    out[ids[-1]] = left
    return out


def exhaust_rise(heat_w: int, cfm: int) -> float:
    """How much warmer the air leaves than it entered, in kelvin, once the
    step has settled: Q = m_dot * cp * dT, rearranged."""
    if cfm <= 0:
        return 0.0
    return round(heat_w / (AIR_W_PER_CFM_K * cfm), 1)


def bank_cfm(bank: FanBank, fan_percent: int) -> int:
    """A bank's flow at a fan speed: flow scales with speed (fan affinity)."""
    return round(bank.count * bank.cfm_each * fan_percent / 100)


class Layout(NamedTuple):
    id: str
    name: str
    note: str
    # (count, cfm_each, direction) for every fan in the arrangement
    fans: tuple[tuple[int, int, str], ...]


_AS_BUILT = tuple((f.count, f.cfm_each, f.direction) for f in FANS)

LAYOUTS: tuple[Layout, ...] = (
    Layout(
        "as-built", "As Dell builds it: seven fans in, none out",
        "The layout the trace plays.",
        _AS_BUILT,
    ),
    Layout(
        "add-rear-fan", "The same, plus a 120 mm exhaust fan at the rear",
        "Gizmodo's reviewer tried this and measured no major difference. "
        "The arithmetic agrees: the case is still positive, so the fan only "
        "does what the pressure was already doing.",
        _AS_BUILT + ((1, REAR_FAN_CFM, "out"),),
    ),
    Layout(
        "flipped", "Top and bottom fans turned round to exhaust",
        "Not a Dell configuration. More is pulled out than blown in, the "
        "pressure goes negative, and the difference comes in through every "
        "gap without crossing a filter.",
        tuple(
            (f.count, f.cfm_each, "in" if f.id == "fans-front" else "out")
            for f in FANS
        ),
    ),
)


def layout_row(layout: Layout) -> LayoutRow:
    fan_in = sum(n * cfm for n, cfm, d in layout.fans if d == "in")
    fan_out = sum(n * cfm for n, cfm, d in layout.fans if d == "out")
    bal = airflow(fan_in, fan_out)
    return LayoutRow(
        id=layout.id,
        name=layout.name,
        note=layout.note,
        intake_fans=sum(n for n, _, d in layout.fans if d == "in"),
        exhaust_fans=sum(n for n, _, d in layout.fans if d == "out"),
        fan_in_cfm=fan_in,
        fan_out_cfm=fan_out,
        passive_out_cfm=int(bal["passive_out_cfm"]),
        unfiltered_in_cfm=int(bal["unfiltered_in_cfm"]),
        pressure_pa=bal["pressure_pa"],
        positive=fan_in > fan_out,
        built=layout.id == "as-built",
    )


def layouts() -> list[LayoutRow]:
    return [layout_row(layout) for layout in LAYOUTS]


_FANS = [f.id for f in FANS]
_FILTERS = [f.filter_id for f in FANS]
_VENTS = list(VENT_SHARE)
_AIR = _FILTERS + _FANS + _VENTS
_BASE = _AIR + ["psu", "board"]
_AWAKE = _BASE + ["cpu", "memory", "gpu"]
_ALL = _AWAKE + ["radiator"]


def _state(
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    fan_percent: int,
    cpu_w: int,
    gpu_w: int,
    rest_w: int,
    elapsed: int,
    cycle_cost: int = 1,
) -> AirflowState:
    by_bank = {f.id: bank_cfm(f, fan_percent) for f in FANS if f.direction == "in"}
    fan_in = sum(by_bank.values())
    fan_out = sum(bank_cfm(f, fan_percent) for f in FANS if f.direction == "out")
    bal = airflow(fan_in, fan_out)
    vents = vent_split(int(bal["passive_out_cfm"]))
    running = fan_percent > 0
    heat = cpu_w + gpu_w + rest_w
    return AirflowState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        fan_percent=fan_percent,
        intake_fans_running=INTAKE_FANS if running else 0,
        exhaust_fans=EXHAUST_FANS,
        front_cfm=by_bank["fans-front"],
        bottom_cfm=by_bank["fans-bottom"],
        top_cfm=by_bank["fans-top"],
        intake_cfm=fan_in,
        rear_vent_cfm=vents["rear-vent"],
        slot_vent_cfm=vents["slot-vent"],
        exhaust_cfm=fan_out + sum(vents.values()),
        unfiltered_intake_cfm=int(bal["unfiltered_in_cfm"]),
        pressure_pa=bal["pressure_pa"],
        cpu_watts=cpu_w,
        gpu_watts=gpu_w,
        rest_watts=rest_w,
        heat_watts=heat,
        exhaust_rise_c=exhaust_rise(heat, fan_in),
        elapsed_seconds=elapsed,
        cycle_cost=cycle_cost,
    )


def simulate() -> list[AirflowState]:
    """Dark to a long session and back, every step a closed airflow ledger."""
    return [
        _state(
            0, "off", "On the desk, switched off",
            L(
                novice=(
                    "A very large gaming computer stands on a desk, plugged "
                    "in and switched off. Look at where its fans are. There "
                    "are two big ones behind the front panel, two underneath "
                    "and three under the lid, seven in all. Now look at the "
                    "back, where almost every other computer has a fan "
                    "blowing warm air out. Here there is only a grille with "
                    "nothing behind it. All seven fans face inward. Nothing "
                    "is moving yet, so every counter reads zero. One of them, "
                    "the number of fans that blow out, will stay at zero for "
                    "the whole story, and that is the point of the design."
                ),
                plain=(
                    "The Alienware Area-51 desktop, an 80-litre tower, "
                    "plugged in and off. It has seven fans in three groups: "
                    "two 180 mm fans at the front, two 140 mm fans in the "
                    "floor, and three 120 mm fans in the roof on the liquid "
                    "cooler's radiator. All of them are intakes, each group "
                    "behind a removable dust filter. The rear panel has "
                    "vents and no fan. With nothing turning, intake and "
                    "exhaust are both zero. The exhaust-fan count is zero "
                    "too, and unlike the others it will not change."
                ),
                standard=(
                    "An Area-51 with a Ryzen 7 9850X3D, a 360 mm liquid "
                    "cooler and a GeForce RTX 5090, plugged in and off. "
                    "Dell's cooling layout is unusual in one respect: all "
                    "seven fans are intakes (two 180 mm at the front, two "
                    "140 mm at the bottom, three 120 mm at the top on the "
                    "radiator), each bank behind a removable filter, and the "
                    "rear has passive vents only. The ledger this trace "
                    "keeps is front + bottom + top = intake = exhaust = rear "
                    "vent + slot vents, with two counters that exist to be "
                    "zero: exhaust fans, counted from the fan table, and "
                    "unfiltered intake. Nothing is turning, so every term is "
                    "zero."
                ),
                technical=(
                    "Soft-off. Build: 9850X3D (120 W TDP, 162 W PPT), 360 mm "
                    "AIO, RTX 5090 (575 W). Fans: 2 x 180 front, 2 x 140 "
                    "bottom, 3 x 120 top on the radiator; 7 in, 0 out; three "
                    "filters; passive rear exhaust. Ledger per step: intake "
                    "= sum of banks = rear + slot vents; exhaustFans = 0 "
                    "(counted); unfilteredIntakeCfm = 0. All terms zero."
                ),
                expert="Off. 7 intake fans, 0 exhaust, passive rear vents. Ledger zeroed.",
            ),
            [], 0, 0, 0, 0, 0,
        ),
        _state(
            1, "spinup",
            L(
                standard="Power on — the fans start and the case pressurises",
                novice="The power button — the fans start pushing air in",
            ),
            L(
                novice=(
                    "Someone presses the power button and the fans begin to "
                    "turn, slowly. Each one pulls room air through a dust "
                    "filter and pushes it into the case. The case is built "
                    "to be fairly airtight, so the air piles up very "
                    "slightly: the inside is now at a higher pressure than "
                    "the room. It is a tiny difference, far too small to "
                    "feel, but it is enough. Air always moves from higher "
                    "pressure to lower, so it flows out through the grilles "
                    "at the back by itself, with no fan there to pull it. "
                    "Count what goes in and what comes out and the two "
                    "numbers match exactly. They have to: the case is not a "
                    "balloon, and air that enters has nowhere to stay."
                ),
                plain=(
                    "The fans start at about 30% speed. Each bank draws room "
                    "air through its filter and pushes it into the case, "
                    "about 144 cubic feet per minute (CFM) in total "
                    "(illustrative). The case is sealed well enough that "
                    "this raises the pressure inside by about 1.4 pascals "
                    "above the room (illustrative). That small excess is "
                    "what drives air out through the rear vents. Intake and "
                    "exhaust are equal, because air at these pressures does "
                    "not compress: whatever is blown in is pushed out."
                ),
                standard=(
                    "Fans to about 30%. The three banks bring in 66 + 42 + "
                    "36 = 144 CFM (illustrative), all of it through "
                    "filters. Dell says the chassis is sealed to prevent "
                    "leakage, so the intake raises the interior to a small "
                    "positive gauge pressure, about 1.4 Pa in this model: "
                    "the pressure at which the rear openings, treated as "
                    "orifices, pass exactly 144 CFM. That is the whole "
                    "mechanism. The pressure is not a setting; it is the "
                    "number that makes the ledger close. Air starts moving "
                    "before there is any heat worth removing, and the rear "
                    "vents are already carrying all of it."
                ),
                technical=(
                    "Fans ~30%: 66 + 42 + 36 = 144 CFM in (illustrative), "
                    "all filtered. Gauge pressure solves Q = K sqrt(dP) for "
                    "the rear openings: ~1.4 Pa at K = 120 CFM/sqrt(Pa) "
                    "(illustrative). Rear vent 115, slot vents 29. "
                    "Incompressible at these pressures, so in = out."
                ),
                expert="Fans 30%, 144 CFM in = 144 out, ~1.4 Pa. Pressure is solved, not set.",
            ),
            list(_BASE), 30, 5, 10, 25, 2,
        ),
        _state(
            2, "boot", "Firmware and the operating system start",
            L(
                novice=(
                    "The computer checks itself and starts Windows. The "
                    "processor, the memory and the graphics card wake up "
                    "and begin to make a little heat, about as much as a "
                    "bright old-fashioned light bulb. The fans keep turning "
                    "at the same gentle speed. The air they push in passes "
                    "over the warm parts, picks the heat up, and carries it "
                    "out of the back. Because so much air is moving and so "
                    "little heat is being made, the air leaving is only "
                    "about a degree and a half warmer than the air that "
                    "came in."
                ),
                plain=(
                    "Firmware runs its self-test and Windows boots from the "
                    "M.2 solid-state drive. The processor, memory and "
                    "graphics card are awake but lightly loaded: about "
                    "130 W of heat in the case (illustrative). The fans "
                    "stay at 30%. The exhaust is warmer than the intake by "
                    "the heat divided by what the airflow can carry: 130 W "
                    "over 144 CFM is about 1.6 degrees Celsius."
                ),
                standard=(
                    "POST and boot. Processor, memory and card are awake: "
                    "about 130 W released in the case (illustrative), fans "
                    "unchanged at 30%. The second ledger appears here. Air "
                    "carries about 0.57 W per CFM per kelvin (density times "
                    "specific heat times flow), so the exhaust runs warmer "
                    "than the intake by heat / (0.57 x CFM): 130 W over "
                    "144 CFM is 1.6 K once settled. The airflow ledger and "
                    "the heat ledger share one term, the intake, which is "
                    "why a design that moves more air through the same case "
                    "runs cooler."
                ),
                technical=(
                    "POST + boot: ~130 W (illustrative), fans 30%, 144 CFM. "
                    "dT = Q / (rho cp V) with rho cp = 0.569 W/CFM.K: "
                    "1.6 K bulk exhaust rise at steady state. Both ledgers "
                    "share the intake term."
                ),
                expert="Boot. 130 W, 144 CFM, dT 1.6 K. Still 7 in, 0 out.",
            ),
            list(_AWAKE), 30, 60, 25, 45, 35,
            cycle_cost=2,
        ),
        _state(
            3, "idle", "Idle at the desktop — little heat, little air",
            L(
                novice=(
                    "The desktop appears and the machine settles. With "
                    "little to do it makes little heat, so the fans slow "
                    "down and the computer is nearly silent. Less air goes "
                    "in, less comes out, and the pressure inside drops to "
                    "about one unit, a pascal, above the room. It is small, "
                    "but it is still above. That matters for dust. Every "
                    "case has small gaps around its panels and sockets. "
                    "Because the inside is at the higher pressure, air "
                    "leaks out of those gaps, never in. The only way into "
                    "this case is through a filter."
                ),
                plain=(
                    "At idle the heat falls to about 95 W (illustrative) "
                    "and the fans drop to 25%: 120 CFM in, 120 CFM out, and "
                    "about 1 Pa of pressure. The margin is thin but its "
                    "sign is what counts. With the inside above room "
                    "pressure, every unsealed gap leaks outward, so no air "
                    "enters except through the three filters. The "
                    "unfiltered-intake counter reads zero for that reason, "
                    "not because the case has no gaps."
                ),
                standard=(
                    "Idle: about 95 W (illustrative), fans at 25%, 120 CFM "
                    "through, 1 Pa of gauge pressure. This is the least "
                    "pressure the running machine ever has, and it is still "
                    "positive, because the sign depends only on the fans' "
                    "directions and not on their speed: seven in and none "
                    "out is positive at any speed above zero. The practical "
                    "consequence is dust. Leaks follow the pressure "
                    "gradient, so every gap in a positive case blows "
                    "outward and all the air that enters has crossed a "
                    "filter. A case with more exhaust than intake draws the "
                    "difference in through its gaps, unfiltered; the table "
                    "beside the counters works that case out."
                ),
                technical=(
                    "Idle ~95 W, fans 25%: 120 CFM, ~1.0 Pa, dT 1.4 K. "
                    "Sign of dP depends only on fan directions: sum(in) - "
                    "sum(out) > 0 for any speed > 0. Leaks follow the "
                    "gradient outward, so unfilteredIntakeCfm = 0 by "
                    "balance. Minimum running pressure of the trace."
                ),
                expert="Idle. 120 CFM, ~1 Pa, sign fixed by fan directions. Unfiltered in = 0.",
            ),
            list(_AWAKE), 25, 30, 25, 40, 70,
        ),
        _state(
            4, "load", "A game loads — the processor works first",
            L(
                novice=(
                    "Someone starts a game. Before any picture appears the "
                    "processor has a lot to do: reading the game from the "
                    "drive, unpacking it and preparing it for the graphics "
                    "card. For a short while the processor uses as much "
                    "power as it is allowed, about 160 watts. Its heat does "
                    "not go straight into the air. A metal plate on top of "
                    "the processor passes the heat into a liquid, a pump "
                    "sends the liquid up to a radiator under the lid, and "
                    "the three top fans blow fresh room air through that "
                    "radiator. Notice that even these fans blow inward. The "
                    "warmed air enters the case and leaves through the "
                    "back, like all the rest."
                ),
                plain=(
                    "A game starts loading, which is processor work: "
                    "reading assets from the drive, decompressing them and "
                    "compiling shaders (small programs for the graphics "
                    "card). The Ryzen 7 9850X3D can draw up to 162 W at its "
                    "socket (AMD's limit for a 120 W-class part). Its heat "
                    "goes through the liquid cooler to the 360 mm radiator "
                    "in the roof, where the top fans blow room air through "
                    "it and into the case. Total heat is about 282 W "
                    "(illustrative); the fans rise to 40%, 192 CFM."
                ),
                standard=(
                    "Level load and shader compilation load every core. The "
                    "9850X3D is a 120 W TDP part, which on AMD's AM5 socket "
                    "means up to 162 W of package power (PPT, 1.35 times "
                    "TDP). The heat leaves the processor through the liquid "
                    "cooler's cold plate and reaches the air at the roof "
                    "radiator, and here the layout departs from the common "
                    "one again: a top radiator is usually an exhaust, and "
                    "this one is an intake. Its fans push room air through "
                    "the fins and into the case, so the radiator always "
                    "sees the coolest air available, and the cost is that "
                    "the processor's heat is released inside the case and "
                    "has to be carried out of the rear with everything "
                    "else. About 282 W in all (illustrative); fans at 40%, "
                    "192 CFM, 2.6 Pa."
                ),
                technical=(
                    "Load: CPU to PPT 162 W (AMD, 1.35 x 120 W TDP), GPU "
                    "~60 W, rest ~60 W: 282 W (illustrative split). Top "
                    "radiator is an intake: coolest air to the fins, CPU "
                    "heat dumped into the case and exhausted at the rear. "
                    "Fans 40%: 192 CFM, 2.6 Pa, dT 2.6 K."
                ),
                expert="Load. CPU 162 W PPT via intake radiator. 192 CFM, 2.6 Pa.",
            ),
            list(_ALL), 40, CPU_PPT_W, 60, 60, 130,
            cycle_cost=2,
        ),
        _state(
            5, "ramp", "The graphics card ramps",
            L(
                novice=(
                    "The game begins and the graphics card takes over as "
                    "the hardest-working part. It is by far the biggest "
                    "heat source in the machine, and it climbs to about "
                    "400 watts on its way to more. The two fans in the "
                    "floor of the case sit right under it and blow room air "
                    "straight up into its own fans, while the big front "
                    "fans push air along its length. The fans speed up "
                    "again, so more air goes in, and exactly as much more "
                    "comes out of the back. The pressure inside rises a "
                    "little as well. It has to, because pushing more air "
                    "through the same grilles takes a harder push."
                ),
                plain=(
                    "The game is running and the graphics card climbs to "
                    "about 400 W (illustrative) on its way to its limit. "
                    "The two 140 mm floor fans feed it from below and the "
                    "two 180 mm front fans blow along it. Total heat is "
                    "about 580 W. The fans rise to 50%: 110 + 70 + 60 = "
                    "240 CFM in and 240 CFM out. Pressure rises to about "
                    "4 Pa, because flow through a fixed opening goes with "
                    "the square root of pressure: twice the air needs four "
                    "times the push."
                ),
                standard=(
                    "The card ramps to about 400 W while the processor "
                    "settles to its gaming draw (about 110 W; a game rarely "
                    "holds an eight-core part at its package limit). Heat "
                    "is about 580 W. The bottom fans are placed for this "
                    "moment: Dell's description is that they send air up "
                    "to the card, with the front fans blowing across the "
                    "card, processor and memory. Fans at 50% bring in 240 "
                    "CFM, and the pressure rises to 4 Pa. The vents are "
                    "orifices, so flow goes with the square root of the "
                    "pressure across them and pressure with the square of "
                    "the flow. Nothing regulates that; the pressure simply "
                    "settles wherever exhaust equals intake."
                ),
                technical=(
                    "Ramp: GPU ~400 W, CPU ~110 W, rest ~70 W: 580 W "
                    "(illustrative). Fans 50%: 110 + 70 + 60 = 240 CFM; "
                    "dP = (Q/K)^2 = 4.0 Pa; rear 192, slots 48; dT 4.2 K. "
                    "Bottom bank feeds the card, front bank crosses card, "
                    "CPU and DIMMs (Dell's description)."
                ),
                expert="GPU ramp. 580 W, 240 CFM, 4 Pa (dP ~ Q^2), dT 4.2 K.",
            ),
            list(_ALL), 50, 110, 400, 70, 160,
            cycle_cost=2,
        ),
        _state(
            6, "peak", "Peak — card at its limit, seven fans in, none out",
            L(
                novice=(
                    "Now the graphics card is flat out at 575 watts, the "
                    "most it is allowed to draw, and the whole machine is "
                    "turning about 770 watts into heat. That is a small "
                    "electric heater inside a box. This is the moment a "
                    "normal computer leans hardest on the fan at its back. "
                    "This one has no such fan and does not need it. Seven "
                    "fans push 288 cubic feet of air a minute in through "
                    "the filters. The same 288 leave through the back, "
                    "pushed by nothing but the slightly higher pressure "
                    "inside. Fans blowing out: zero. Air sneaking in "
                    "without being filtered: zero."
                ),
                plain=(
                    "The card reaches 575 W, NVIDIA's limit for the RTX "
                    "5090, with the processor at about 120 W and everything "
                    "else about 75 W: 770 W of heat (the split is "
                    "illustrative). The fans are at 60%: 132 + 84 + 72 = "
                    "288 CFM in. The rear vent carries 230 CFM and the slot "
                    "vents 58, so 288 CFM leaves. Exhaust fans: 0. "
                    "Unfiltered intake: 0. The pressure is about 5.8 Pa. "
                    "The exhaust is about 4.7 degrees warmer than the "
                    "room, and the fans are still speeding up, because the "
                    "parts have not finished warming."
                ),
                standard=(
                    "Peak heat: 575 W from the card (NVIDIA's total "
                    "graphics power for the RTX 5090), about 120 W from "
                    "the processor and 75 W from the rest, 770 W in all. "
                    "This is the step the design is judged on, and the "
                    "ledger reads the same way it did at idle. Intake: 132 "
                    "+ 84 + 72 = 288 CFM, all filtered. Exhaust: 230 "
                    "through the rear vent and 58 through the slot vents, "
                    "288 CFM, with no fan behind either. Exhaust fans 0, "
                    "counted from the fan table. Unfiltered intake 0, "
                    "because 5.8 Pa of positive pressure makes every leak "
                    "an outward one. Dell's claims for this arrangement "
                    "(25% more airflow, up to 13% cooler and 45% quieter "
                    "than its two previous Aurora desktops with comparable "
                    "parts) are Dell's; the twin asserts only the balance."
                ),
                technical=(
                    "Peak: 575 (GPU, NVIDIA TGP) + 120 (CPU) + 75 (rest) = "
                    "770 W. Fans 60%: 132 + 84 + 72 = 288 CFM in; rear 230 "
                    "+ slots 58 = 288 out; exhaustFans 0 (counted from "
                    "FANS); unfilteredIntakeCfm 0; dP 5.8 Pa; dT 4.7 K. "
                    "Fan speed still lagging temperature. Dell's 25% / 13% "
                    "/ 45% figures are vendor claims vs prior Auroras."
                ),
                expert="Peak 770 W. 288 CFM in = 288 out, 0 exhaust fans, 0 unfiltered, 5.8 Pa.",
            ),
            list(_ALL), 60, CPU_TDP_W, GPU_PEAK_W, REST_PEAK_W, 190,
            cycle_cost=2,
        ),
        _state(
            7, "soak", "The session — everything reaches its steady temperature",
            L(
                novice=(
                    "The game goes on for hours, and this is the part that "
                    "really tests a cooling design. Heat keeps arriving at "
                    "the same rate, but the liquid in the cooler, the metal "
                    "of the case and the parts themselves take many minutes "
                    "to warm all the way through. As they warm, the fans "
                    "are told to turn faster, until the heat leaving "
                    "matches the heat being made and the temperatures stop "
                    "climbing. The fans settle at about four fifths of "
                    "their top speed, moving 384 cubic feet of air a "
                    "minute. Because more air is now carrying the same "
                    "heat, the air coming out of the back is actually "
                    "cooler than it was a few minutes ago. Still seven fans "
                    "in, still none out."
                ),
                plain=(
                    "The session continues and the machine heat-soaks: the "
                    "coolant, the radiator, the card's heat sink and the "
                    "chassis all take tens of minutes to reach a steady "
                    "temperature. Fan speed follows temperature, so it "
                    "keeps rising after the heat has stopped rising, and "
                    "settles at about 80%: 176 + 112 + 96 = 384 CFM. Heat "
                    "is unchanged at 770 W, so the exhaust rise falls to "
                    "about 3.5 degrees. Pressure reaches its highest value "
                    "of the trace, about 10 Pa. This is the longest stage "
                    "by far, and the only one where the steady-state "
                    "figures are really reached."
                ),
                standard=(
                    "Heat soak. The load is the same 770 W, but thermal "
                    "mass delays everything: the coolant loop, the fin "
                    "stacks and the chassis take tens of minutes to "
                    "equilibrate, and the fan curves follow temperature, "
                    "not power. Fan speed therefore keeps climbing after "
                    "the heat has plateaued and settles near 80%: 384 CFM "
                    "in and out, 10.2 Pa, the highest pressure of the "
                    "trace. More air for the same heat lowers the bulk "
                    "exhaust rise to 3.5 K. This is the honest long stage: "
                    "a session is hours, and every earlier step was "
                    "seconds. It is also where a positive-pressure case "
                    "pays its one real cost, noted plainly: with no fan "
                    "pulling at the rear, the path from the card to the "
                    "vent is driven only by those ten pascals, so the case "
                    "has to be sealed well enough that the air has no "
                    "easier way out."
                ),
                technical=(
                    "Soak: 770 W steady; fan curves track temperature, so "
                    "speed lags power and settles ~80%: 176 + 112 + 96 = "
                    "384 CFM, dP 10.2 Pa (trace maximum), dT 3.5 K. Max "
                    "dwell: tens of minutes to equilibrate, hours of "
                    "session. Passive exhaust depends on the seal: leakage "
                    "upstream of the heat sources is bypass flow."
                ),
                expert="Soak. 770 W, 384 CFM, 10.2 Pa, dT 3.5 K. Longest stage. Seal quality matters.",
            ),
            list(_ALL), 80, CPU_TDP_W, GPU_PEAK_W, REST_PEAK_W, 1990,
            cycle_cost=8,
        ),
        _state(
            8, "cooldown", "The game ends — the fans run on",
            L(
                novice=(
                    "The player quits the game. The heat being made drops "
                    "at once to about 100 watts, but the machine is still "
                    "warm all the way through, so the fans keep running "
                    "for a while to carry the stored heat away, slowing as "
                    "things cool. Through all of it the air still comes in "
                    "at the front, the floor and the lid, and still leaves "
                    "at the back. Over the whole story the fans changed "
                    "speed again and again and the heat changed by a factor of "
                    "nearly twenty. Two numbers never moved: no fan ever "
                    "blew out, and no air ever came in without passing a "
                    "filter."
                ),
                plain=(
                    "The game ends and the heat falls to about 100 W "
                    "(illustrative). The fans run on at 40% to bring the "
                    "coolant and the heat sinks back down: 192 CFM in, "
                    "192 out, 2.6 Pa. Across the trace fan speed went from "
                    "25% to 80% and heat from 40 W to 770 W, and on every "
                    "step intake equalled exhaust, the exhaust-fan count "
                    "was zero and the unfiltered intake was zero. The "
                    "filters are the part that pays for that: all the dust "
                    "the room offers arrives at three places, and they "
                    "need cleaning."
                ),
                standard=(
                    "Load removed: about 100 W (illustrative), fans "
                    "running on at 40% while the stored heat leaves, 192 "
                    "CFM through, 2.6 Pa. The summary of the trace is "
                    "short. Fan speed varied from 25% to 80% and heat from "
                    "40 W to 770 W; the pressure varied with the square of "
                    "the flow and never changed sign; intake equalled "
                    "exhaust on every step; exhaust fans and unfiltered "
                    "intake stayed at zero. The maintenance consequence is "
                    "the filters, which now collect everything, and Dell "
                    "makes the three of them removable for that reason. "
                    "The opposite extreme in this repo is the PowerEdge "
                    "XR9700 twin, a sealed outdoor server that lets no "
                    "outside air through at all; this case lets a great "
                    "deal through and controls only where it enters."
                ),
                technical=(
                    "Cooldown: ~100 W, fans 40% run-on, 192 CFM, 2.6 Pa, "
                    "dT 0.9 K at steady state (stored heat makes the real "
                    "exhaust warmer for a while; not modelled). Trace "
                    "totals: in = out every step, dP > 0 whenever fans "
                    "turn, exhaustFans = unfilteredIntakeCfm = 0."
                ),
                expert="Cooldown. 192 CFM run-on. In = out, 0 exhaust fans, 0 unfiltered, throughout.",
            ),
            list(_BASE) + ["radiator"], 40, 30, 30, 40, 2080,
            cycle_cost=3,
        ),
    ]
