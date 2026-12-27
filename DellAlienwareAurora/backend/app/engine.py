"""Pure power-budget engine for the Alienware Aurora (ACT1250).

``simulate()`` returns the deterministic trace of a mid-size gaming desktop
from switched off to processor and graphics card at their published limits
together, with every step's supply output drawn up as a budget. Same purity
rule as every other twin in this repo: no FastAPI, no IO, no timers, no
randomness. The frontend owns the playback clock.

The one idea: **a supply's rating is a budget, and a known build can close
it where a card maker's generic figure cannot.** NVIDIA's page asks for a
600 W system supply with the GeForce RTX 5060 Ti, a figure for a system it
cannot see (its footnote names a Ryzen 9 9950X). Dell ships that card in
this desktop on a 500 W supply. On every step

    cpu_rail = round(cpu_package / VRM_EFFICIENCY)     (whole watts)
    dc_load  = cpu_rail + gpu + rest
    headroom = 500 - dc_load                           (never negative here)
    wall     = dc_load / efficiency(dc_load / 500)     (80 PLUS Platinum)
    heat     = wall - dc_load

and ``cpu_rail + gpu + rest + headroom == 500`` exactly.

What is published and what is not.

- Dell's product page (read 2026-12-19): the 500 W Platinum supply, the air
  cooler, the Core Ultra 7 265F and the RTX 5060 Ti 16 GB on the build whose
  specifications it lists; six listed builds, of which the RTX 5070 one and
  the three RTX 5080 ones show no supply.
- NVIDIA's pages (read 2026-12-19): total graphics power and required
  system power for the three cards.
- The processors' power limits are Intel's figures as tabled on Wikipedia's
  Arrow Lake page (read 2026-12-19). Intel's own pages returned 403 that
  day, so they are a mirror's copy, and labelled so.
- The efficiency points are the 80 PLUS Platinum minimums at 115 V, from
  ``twinkit.eightyplus``.

Estimates, named as such wherever they are shown: the regulators'
efficiency, the 40 W for everything else and its five parts, every per-step
watt figure below the two limits, the flat efficiency below 20 % load, and
the timings. Dell publishes none of them. The supply's form factor, its
protection settings and the fan count are not on any page read and are not
modelled.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit import eightyplus

from .leveling import L
from .models import BudgetState, BuildRow, CurvePoint, SensitivityCell

# --- published ---------------------------------------------------------------

PSU_RATED_W = 500          # Dell: "500W Platinum Rated PSU"
PSU_GRADE = "platinum"

CPU_BASE_W = 65            # Core Ultra 7 265F, processor base power
CPU_MAX_TURBO_W = 182      # Core Ultra 7 265F, maximum turbo power
CPU_285K_MAX_TURBO_W = 250  # Core Ultra 9 285K, maximum turbo power

GPU_TGP_W = 180            # NVIDIA: RTX 5060 Ti, total graphics power
GPU_REQUIRED_SYSTEM_W = 600  # NVIDIA: RTX 5060 Ti, required system power

LISTED_BUILDS = 6          # builds on Dell's page on the day it was read

# --- estimates ---------------------------------------------------------------

# Share of the 12 V input the board's regulators deliver to the processor.
VRM_EFFICIENCY = 0.90

# Everything that is neither processor nor card, at full activity, in watts.
REST_PARTS: dict[str, int] = {
    "board and chipset": 10,
    "two memory modules": 8,
    "solid-state drive": 6,
    "fans": 8,
    "USB and lighting": 8,
}
REST_W = sum(REST_PARTS.values())  # 40

# The processor's package power in a game (well under its limit, because the
# card is what a game waits for).
CPU_GAMING_W = 90

# Nothing is certified below 20 % load. The curve is held flat there, which
# flatters the supply at standby.
SUPPLY_CURVE = eightyplus.SupplyCurve(
    grade=PSU_GRADE,
    input="115v-internal",
    light_load=((0.0, 0.90),),
    light_load_source="estimate: held at the 20 % figure; nothing is certified below 20 %",
    light_load_estimated=True,
)


def cpu_rail(cpu_package_w: int, vrm_efficiency: float = VRM_EFFICIENCY) -> int:
    """Whole watts the processor costs the supply's 12 V output."""
    return round(cpu_package_w / vrm_efficiency)


def efficiency(dc_load_w: int, rated_w: int = PSU_RATED_W) -> float:
    """The Platinum minimum (0 to 1) at this load, straight lines between
    the certified points."""
    return eightyplus.efficiency(SUPPLY_CURVE, dc_load_w / rated_w)


class Budget(NamedTuple):
    cpu_rail_w: int
    vrm_loss_w: int
    dc_load_w: int
    headroom_w: int
    over_w: int
    load_percent: float
    efficiency_percent: float
    wall_w: float
    heat_w: float


def budget(cpu_package_w: int, gpu_w: int, rest_w: int, rated_w: int = PSU_RATED_W,
           vrm_efficiency: float = VRM_EFFICIENCY) -> Budget:
    """The whole budget for one operating point. Output terms are whole
    watts; wall watts and supply heat are kept to a tenth of a watt, with
    the heat taken as the difference so ``dc + heat == wall``."""
    rail = cpu_rail(cpu_package_w, vrm_efficiency)
    dc = rail + gpu_w + rest_w
    eta = efficiency(dc, rated_w)
    wall_tenths = round(dc / eta * 10)
    return Budget(
        cpu_rail_w=rail,
        vrm_loss_w=rail - cpu_package_w,
        dc_load_w=dc,
        headroom_w=rated_w - dc,
        over_w=max(0, dc - rated_w),
        load_percent=round(dc / rated_w * 100, 1),
        efficiency_percent=round(eta * 100, 2),
        wall_w=wall_tenths / 10,
        heat_w=(wall_tenths - dc * 10) / 10,
    )


# --- the builds Dell lists ---------------------------------------------------

class Pairing(NamedTuple):
    id: str
    processor: str
    cpu_max_w: int
    card: str
    card_w: int
    nvidia_required_w: int
    listed_builds: int
    listed_supply_w: int | None
    note: str


PAIRINGS: tuple[Pairing, ...] = (
    Pairing(
        "265f-5060ti", "Core Ultra 7 265F", CPU_MAX_TURBO_W,
        "GeForce RTX 5060 Ti 16 GB", GPU_TGP_W, GPU_REQUIRED_SYSTEM_W, 2, PSU_RATED_W,
        "The build the trace plays. Dell's page lists its 500 W Platinum supply.",
    ),
    Pairing(
        "265f-5070", "Core Ultra 7 265F", CPU_MAX_TURBO_W,
        "GeForce RTX 5070", 250, 650, 1, None,
        "Dell's page lists no supply for this build. On these estimates it "
        "would sit just inside 500 W, with no room for either estimate to be low.",
    ),
    Pairing(
        "265f-5080", "Core Ultra 7 265F", CPU_MAX_TURBO_W,
        "GeForce RTX 5080", 360, 850, 1, None,
        "Dell's page lists no supply for this build. It cannot be the 500 W one.",
    ),
    Pairing(
        "285k-5080", "Core Ultra 9 285K", CPU_285K_MAX_TURBO_W,
        "GeForce RTX 5080", 360, 850, 2, None,
        "Dell's page lists no supply for these two builds. They cannot be on the 500 W one.",
    ),
)

# Builds on the page whose supply the page does not show, and the cards they use.
BUILDS_WITHOUT_A_LISTED_SUPPLY = sum(p.listed_builds for p in PAIRINGS if p.listed_supply_w is None)  # 4
CARDS_WITHOUT_A_LISTED_SUPPLY = len({p.card for p in PAIRINGS if p.listed_supply_w is None})  # 2


def build_row(pairing: Pairing) -> BuildRow:
    b = budget(pairing.cpu_max_w, pairing.card_w, REST_W)
    return BuildRow(
        id=pairing.id,
        name=f"{pairing.processor} with {pairing.card}",
        processor=pairing.processor,
        card=pairing.card,
        listed_builds=pairing.listed_builds,
        cpu_max_watts=pairing.cpu_max_w,
        card_watts=pairing.card_w,
        nvidia_required_watts=pairing.nvidia_required_w,
        cpu_rail_watts=b.cpu_rail_w,
        rest_watts=REST_W,
        dc_load_watts=b.dc_load_w,
        listed_supply_watts=pairing.listed_supply_w,
        percent_of_supply=b.load_percent,
        headroom_on_supply_watts=b.headroom_w,
        fits_supply=b.dc_load_w <= PSU_RATED_W,
        nvidia_margin_watts=pairing.nvidia_required_w - b.dc_load_w,
        note=pairing.note,
        built=pairing.id == PAIRINGS[0].id,
    )


def builds() -> list[BuildRow]:
    """Every pairing on Dell's page with both parts at their published
    limits, against the one supply the page lists."""
    return [build_row(p) for p in PAIRINGS]


def curve() -> list[CurvePoint]:
    """The efficiency curve the trace rides, as percent against percent."""
    certified = set(eightyplus.certified(PSU_GRADE, SUPPLY_CURVE.input))
    return [
        CurvePoint(load_percent=round(x * 100, 1), efficiency_percent=round(y * 100, 2),
                   certified=x in certified)
        for x, y in eightyplus.points(SUPPLY_CURVE)
    ]


SENSITIVITY_VRM: tuple[float, ...] = (0.85, 0.90, 0.95)
SENSITIVITY_REST: tuple[int, ...] = (30, 40, 60)


def sensitivity() -> list[SensitivityCell]:
    """The both-limits budget with the two estimates moved: what the
    headline headroom is worth."""
    out = []
    for eff in SENSITIVITY_VRM:
        for rest in SENSITIVITY_REST:
            b = budget(CPU_MAX_TURBO_W, GPU_TGP_W, rest, vrm_efficiency=eff)
            out.append(SensitivityCell(
                vrm_efficiency_percent=round(eff * 100), rest_watts=rest,
                dc_load_watts=b.dc_load_w, headroom_watts=b.headroom_w,
            ))
    return out


# --- the trace ---------------------------------------------------------------

_POWER = ["wall", "psu"]
_BOARD = _POWER + ["board"]
_AWAKE = _BOARD + ["vrm", "cpu", "cooler", "memory", "storage", "gpu"]
_AIR = ["intake-front", "vent-side", "vent-top"]
_ALL = _AWAKE + _AIR


def _state(step: int, phase: str, label: str, description: str, active: list[str],
           cpu_package_w: int, gpu_w: int, rest_w: int, elapsed: int, cost: int = 1) -> BudgetState:
    b = budget(cpu_package_w, gpu_w, rest_w)
    return BudgetState(
        step=step,
        phase=phase,  # type: ignore[arg-type]
        label=label,
        description=description,
        active_regions=active,
        psu_rated_watts=PSU_RATED_W,
        cpu_package_watts=cpu_package_w,
        vrm_loss_watts=b.vrm_loss_w,
        cpu_rail_watts=b.cpu_rail_w,
        gpu_watts=gpu_w,
        rest_watts=rest_w,
        dc_load_watts=b.dc_load_w,
        headroom_watts=b.headroom_w,
        over_budget_watts=b.over_w,
        load_percent=b.load_percent,
        efficiency_percent=b.efficiency_percent,
        wall_watts=b.wall_w,
        supply_heat_watts=b.heat_w,
        builds_without_a_listed_supply=BUILDS_WITHOUT_A_LISTED_SUPPLY,
        elapsed_seconds=elapsed,
        cycle_cost=cost,
    )


def simulate() -> list[BudgetState]:
    """Off to both limits and back, every step a closed budget."""
    game = budget(CPU_GAMING_W, GPU_TGP_W, REST_W)
    burst = budget(CPU_MAX_TURBO_W, 45, REST_W)
    both = budget(CPU_MAX_TURBO_W, GPU_TGP_W, REST_W)
    margin = GPU_REQUIRED_SYSTEM_W - both.dc_load_w
    return [
        _state(
            0, "off", "Plugged in, switched off at the supply",
            L(
                novice=(
                    "A gaming computer stands on a desk, switched off at "
                    "the back. Inside it is a box called the power supply. "
                    "Its job is to take electricity from the wall socket and "
                    "hand it out to every part of the computer. The label on "
                    "this one says 500 watts, and that is the most it is "
                    "built to hand out at once. Think of it as an allowance. "
                    "Every part that is running spends some of it, and this "
                    "story keeps count of what is left. Nothing is running "
                    "yet, so all 500 watts are unspent."
                ),
                plain=(
                    "The Alienware Aurora, a mid-size gaming desktop, with "
                    "its power supply switched off. The supply is rated at "
                    "500 watts: that is the most it is built to deliver to "
                    "the parts inside, continuously. This twin treats the "
                    "rating as a budget and keeps it on every step: what the "
                    "processor costs, what the graphics card costs, what "
                    "everything else costs, and what is left. With the "
                    "supply off, all 500 W are left."
                ),
                standard=(
                    "An Alienware Aurora (ACT1250) as Dell lists it: Core "
                    "Ultra 7 265F, GeForce RTX 5060 Ti 16 GB, an air cooler "
                    "and a 500 W 80 PLUS Platinum supply, switched off. The "
                    "trace keeps one ledger on the supply's output: "
                    "processor rail + graphics card + everything else + "
                    "headroom = 500 W, in whole watts, on every step. One "
                    "counter exists to be zero: watts over the rating. With "
                    "the supply off every term is zero and the headroom is "
                    "the whole 500 W."
                ),
                technical=(
                    "Supply off. Build: 265F (65 W base, 182 W maximum "
                    "turbo), RTX 5060 Ti 16 GB (180 W total graphics "
                    "power), 500 W Platinum. Ledger per step: cpuRail + gpu "
                    "+ rest + headroom = 500 W exactly; overBudgetWatts = 0. "
                    "All load terms zero."
                ),
                expert="Off. 500 W Platinum, 265F, RTX 5060 Ti. Budget unspent.",
            ),
            [], 0, 0, 0, 0,
        ),
        _state(
            1, "standby", "Standby: one small rail stays awake",
            L(
                novice=(
                    "Now the switch at the back is on, but nobody has "
                    "pressed the power button. The computer looks off. A "
                    "tiny part of it is awake all the same, waiting for the "
                    "button to be pressed and keeping a USB socket ready to "
                    "charge a phone. That costs about 2 watts, our estimate, "
                    "which is less than a night light. 498 of the 500 watts "
                    "are still unspent."
                ),
                plain=(
                    "The supply is switched on and the PC is off. A standby "
                    "output stays live so the power button, wake-on-network "
                    "and the charging USB ports work. We estimate that at "
                    "2 W; Dell publishes no figure. The budget reads 2 W "
                    "spent and 498 W left."
                ),
                standard=(
                    "Soft-off. The supply's standby output feeds the power "
                    "button logic, wake events and the PowerShare USB ports "
                    "Dell lists on the front. About 2 W (estimate). "
                    "Headroom 498 W. One caution on the wall figure at this "
                    "step: 80 PLUS certifies nothing below 20% load, and the "
                    "curve used here is held flat down to zero, which "
                    "flatters a supply at standby."
                ),
                technical=(
                    "Soft-off: standby rail only, ~2 W (estimate). Headroom "
                    "498 W. Efficiency below 20% load is uncertified; the "
                    "curve is held at the 20% point, so wall watts here are "
                    "optimistic."
                ),
                expert="Standby rail ~2 W (estimate). 498 W headroom. Sub-20% efficiency uncertified.",
            ),
            list(_POWER), 0, 0, 2, 5,
        ),
        _state(
            2, "post", "Power button: the board checks itself",
            L(
                novice=(
                    "The power button is pressed. The computer spends a few "
                    "seconds checking that its parts are there and working. "
                    "The processor, which is the part that does the "
                    "thinking, works fairly hard for a moment. Electricity "
                    "does not reach the processor directly. A row of small "
                    "converters on the main board steps it down first, and "
                    "they lose about a tenth of it as heat on the way, by "
                    "our estimate. So a processor using 45 watts costs the "
                    "supply 50. Add 15 for the graphics card and 30 for the "
                    "rest, and 95 of the 500 watts are spent."
                ),
                plain=(
                    "Power on and self-test. The processor draws about 45 W "
                    "(estimate). It is fed through voltage regulators on the "
                    "motherboard, which we take to be 90% efficient "
                    "(estimate), so the supply has to deliver 50 W for it. "
                    "The graphics card idles at about 15 W and everything "
                    "else takes about 30 W. Total 95 W, leaving 405 W."
                ),
                standard=(
                    "POST. The processor draws about 45 W at the package "
                    "(estimate). The supply sees more than that: the "
                    "board's regulators (Dell says a 12-phase design) "
                    "convert 12 V down to the processor's voltage at an "
                    "assumed 90%, so the rail cost is 45 / 0.9 = 50 W. That "
                    "division is the first term of the budget on every "
                    "step. With the card at about 15 W and the rest at "
                    "about 30 W the load is 95 W, 19% of the rating, and "
                    "the headroom is 405 W."
                ),
                technical=(
                    "POST: package ~45 W, rail 45 / 0.9 = 50 W (VRM "
                    "efficiency 0.90, estimate). Card ~15 W, rest ~30 W. DC "
                    "load 95 W (19%), headroom 405 W."
                ),
                expert="POST: 50 + 15 + 30 = 95 W, 405 W headroom. VRM 0.90 assumed.",
            ),
            list(_AWAKE), 45, 15, 30, 12,
        ),
        _state(
            3, "desktop", "The Windows desktop, idle",
            L(
                novice=(
                    "Windows has started and nothing much is happening. "
                    "The processor rests between small jobs and the "
                    "graphics card only has to draw the desktop. Together "
                    "with everything else the computer spends about 60 "
                    "watts, as much as an old light bulb, and 440 of its "
                    "500 are unspent. This is a good moment to notice "
                    "something on the graphics card's own web page. The "
                    "company that designs the card says a computer with it "
                    "needs a 600 watt power supply. This computer has a 500 "
                    "watt one. The rest of the story is about whether that "
                    "is a mistake."
                ),
                plain=(
                    "Idle at the desktop: about 20 W for the processor at "
                    "the supply, 12 W for the card and 28 W for everything "
                    "else (estimates), 60 W in all, with 440 W left. Here is "
                    "the question the twin is built around. NVIDIA, which "
                    "designs the RTX 5060 Ti, lists a required system power "
                    "of 600 W for it. Dell fits a 500 W supply. Both are "
                    "published figures, and they differ by 100 W."
                ),
                standard=(
                    "Idle: 20 + 12 + 28 = 60 W (estimates), 12% of the "
                    "rating, headroom 440 W. The published disagreement "
                    "sits here. NVIDIA's page gives the RTX 5060 Ti a "
                    "required system power of 600 W; Dell's page fits a "
                    "500 W supply. NVIDIA's figure is written for a system "
                    "it cannot see, and its footnote says so: it is based "
                    "on a PC with a Ryzen 9 9950X, and requirements differ "
                    "with configuration. Dell knows which processor is in "
                    "the box. The next three steps add up what that "
                    "processor and that card can draw."
                ),
                technical=(
                    "Idle: 60 W DC (12%), headroom 440 W (estimates). "
                    "NVIDIA required system power for the RTX 5060 Ti: "
                    "600 W, footnoted as based on a Ryzen 9 9950X system. "
                    "Dell's supply: 500 W. The budget for the actual build "
                    "follows."
                ),
                expert="Idle 60 W. NVIDIA asks 600 W (generic, 9950X basis); Dell fits 500 W.",
            ),
            list(_AWAKE), 18, 12, 28, 60,
        ),
        _state(
            4, "game-load", "A game running: the card at its limit",
            L(
                novice=(
                    "A game starts. The graphics card now works as hard as "
                    "it is allowed to, and its designer says how much that "
                    "is: 180 watts. In a game the processor usually has it "
                    "easier, because it spends part of its time waiting for "
                    "the card. We estimate it uses 90 watts, which costs the "
                    f"supply {game.cpu_rail_w} after the converters take "
                    "their share. Everything else takes 40. That makes "
                    f"{game.dc_load_w} watts spent and {game.headroom_w} "
                    "left. About two thirds of the allowance is in use. "
                    "This is where the computer spends an evening of play."
                ),
                plain=(
                    "Gaming. The card draws its full 180 W, which is "
                    "NVIDIA's published limit for it. The processor is not "
                    "at its limit in a typical game; we estimate 90 W, "
                    f"which is {game.cpu_rail_w} W at the supply. Everything "
                    f"else takes 40 W (estimate). Total {game.dc_load_w} W, "
                    f"{game.load_percent:.0f}% of the supply, with "
                    f"{game.headroom_w} W left. The supply draws about "
                    f"{game.wall_w:.0f} W from the wall and turns about "
                    f"{game.heat_w:.0f} W of that into heat."
                ),
                standard=(
                    "A game. The card is at its total graphics power, "
                    "180 W (NVIDIA). The processor is estimated at 90 W "
                    f"package, {game.cpu_rail_w} W at the rail. The rest is "
                    "40 W: board and chipset 10, two memory modules 8, "
                    "solid-state drive 6, fans 8, USB and lighting 8, all "
                    f"estimates. DC load {game.dc_load_w} W, "
                    f"{game.load_percent:.0f}% of 500 W, headroom "
                    f"{game.headroom_w} W. At that load the 80 PLUS "
                    "Platinum minimum is "
                    f"{game.efficiency_percent:.1f}%, so the wall supplies "
                    f"about {game.wall_w:.0f} W and the supply itself "
                    f"sheds about {game.heat_w:.0f} W. This is the long "
                    "stage of the trace: where the machine actually lives."
                ),
                technical=(
                    f"Gaming: rail {game.cpu_rail_w} W (90 W package, "
                    "estimate) + card 180 W (NVIDIA) + rest 40 W "
                    f"(estimate) = {game.dc_load_w} W, "
                    f"{game.load_percent:.0f}%. Headroom "
                    f"{game.headroom_w} W. Platinum minimum "
                    f"{game.efficiency_percent:.1f}%: wall "
                    f"{game.wall_w:.0f} W, supply heat {game.heat_w:.0f} W."
                ),
                expert=(
                    f"Gaming: {game.cpu_rail_w} + 180 + 40 = {game.dc_load_w} W "
                    f"({game.load_percent:.0f}%). Wall {game.wall_w:.0f} W."
                ),
            ),
            list(_ALL), CPU_GAMING_W, GPU_TGP_W, REST_W, 600, 4,
        ),
        _state(
            5, "cpu-burst", "A level loads: the processor at its limit",
            L(
                novice=(
                    "The game loads a new level. For a little while the "
                    "picture hardly changes, so the graphics card has "
                    "little to do, and the processor does all the work of "
                    "unpacking the level. It runs at the most its maker "
                    "allows, 182 watts. The converters on the board lose "
                    "their tenth, so the supply has to hand over "
                    f"{burst.cpu_rail_w} watts for it. That is "
                    f"{burst.vrm_loss_w} watts spent on the way to the "
                    "processor, which never reach it. With the card nearly "
                    f"idle the total is {burst.dc_load_w} watts, a little "
                    "less than during play."
                ),
                plain=(
                    "A loading screen. The processor bursts to its "
                    "published maximum of 182 W while the card waits at "
                    "about 45 W (estimate). Through 90% efficient "
                    "regulators the processor costs the supply "
                    f"{burst.cpu_rail_w} W, so {burst.vrm_loss_w} W is "
                    f"lost on the board. The total is {burst.dc_load_w} W, "
                    f"leaving {burst.headroom_w} W."
                ),
                standard=(
                    "A level load. The 265F runs at its maximum turbo "
                    "power, 182 W, a figure Intel publishes (read here "
                    "from a table that copies it; Intel's own page "
                    "refused the request). The rail cost is 182 / 0.9 = "
                    f"{burst.cpu_rail_w} W, of which {burst.vrm_loss_w} W "
                    "is heat in the regulators. The card is nearly idle at "
                    "about 45 W (estimate). DC load "
                    f"{burst.dc_load_w} W, {burst.load_percent:.0f}%, "
                    f"headroom {burst.headroom_w} W. The processor at its "
                    "limit costs the supply more than the card at its "
                    "limit does, in a machine sold on its graphics."
                ),
                technical=(
                    "CPU burst: 182 W maximum turbo (Intel, via a mirror) "
                    f"-> rail {burst.cpu_rail_w} W, VRM loss "
                    f"{burst.vrm_loss_w} W at 0.90. Card ~45 W "
                    f"(estimate). DC {burst.dc_load_w} W "
                    f"({burst.load_percent:.0f}%), headroom "
                    f"{burst.headroom_w} W."
                ),
                expert=(
                    f"Burst: {burst.cpu_rail_w} + 45 + 40 = {burst.dc_load_w} W. "
                    f"VRM loss {burst.vrm_loss_w} W."
                ),
            ),
            list(_AWAKE), CPU_MAX_TURBO_W, 45, REST_W, 630,
        ),
        _state(
            6, "both-limits", "Both at their limits: 422 W of the 500",
            L(
                novice=(
                    "Now the hardest case: the processor and the graphics "
                    "card both flat out at the same moment. A game rarely "
                    "does this, but a program that tests the computer can. "
                    f"The processor costs the supply {both.cpu_rail_w} "
                    "watts, the card 180 and everything else 40. That "
                    f"comes to {both.dc_load_w} watts. The supply can give "
                    f"500, so {both.headroom_w} watts are still unspent, "
                    "and the counter for watts over the limit reads 0. The "
                    "card's designer asked for 600 because it has to "
                    "allow for any computer the card might be put in. Dell "
                    "knows exactly which parts are in this one, so it can "
                    "do this sum. Three of the numbers in it are our "
                    "estimates, and the answer is only as good as they are."
                ),
                plain=(
                    "Processor and card at their published limits "
                    f"together. Processor {both.cpu_rail_w} W at the "
                    "supply, card 180 W, everything else 40 W: "
                    f"{both.dc_load_w} W, which is "
                    f"{both.load_percent:.0f}% of the 500 W supply. "
                    f"{both.headroom_w} W is left and nothing is over "
                    "budget. NVIDIA's 600 W would leave "
                    f"{margin} W beyond this load. That extra is what a "
                    "figure for any system has to carry and a figure for "
                    "one known build does not. The regulator efficiency "
                    "and the 40 W are estimates, so the headroom is too."
                ),
                standard=(
                    "Both limits at once: 182 W package gives a "
                    f"{both.cpu_rail_w} W rail, the card is at 180 W, the "
                    f"rest at 40 W. DC load {both.dc_load_w} W, "
                    f"{both.load_percent:.0f}% of the rating, headroom "
                    f"{both.headroom_w} W, over budget 0 W. The budget "
                    "closes on the supply Dell fits. NVIDIA's 600 W would "
                    f"leave {margin} W beyond this load: the allowance a "
                    "card maker needs for a processor it cannot see. At "
                    f"this load the Platinum minimum is "
                    f"{both.efficiency_percent:.1f}%, so the wall "
                    f"supplies about {both.wall_w:.0f} W and the supply "
                    f"sheds about {both.heat_w:.0f} W. Two terms are "
                    "estimates (regulator efficiency and the rest), and "
                    "this is a sum of steady watts: it says nothing about "
                    "millisecond spikes, which the supply page takes up."
                ),
                technical=(
                    f"Both limits: {both.cpu_rail_w} + 180 + 40 = "
                    f"{both.dc_load_w} W ({both.load_percent:.0f}%), "
                    f"headroom {both.headroom_w} W, overBudgetWatts 0. "
                    f"NVIDIA 600 W leaves {margin} W more. Platinum "
                    f"minimum {both.efficiency_percent:.1f}%: wall "
                    f"{both.wall_w:.0f} W, heat {both.heat_w:.0f} W. "
                    "VRM efficiency and rest are estimates; steady state "
                    "only."
                ),
                expert=(
                    f"Both limits: {both.dc_load_w} W of 500 "
                    f"({both.load_percent:.0f}%), {both.headroom_w} W spare. "
                    f"Wall {both.wall_w:.0f} W. Estimates: VRM, rest."
                ),
            ),
            list(_ALL), CPU_MAX_TURBO_W, GPU_TGP_W, REST_W, 660, 2,
        ),
        _state(
            7, "done", "Back at the desktop",
            L(
                novice=(
                    "The game is closed and the computer is back at the "
                    "desktop, spending about 60 watts again with 440 "
                    "unspent. The supply was never asked for more than it "
                    "is built to give. One last count stays on the screen. "
                    "Dell's page lists six versions of this computer. For "
                    "four of them, the ones with bigger graphics cards, "
                    "the page does not say which power supply is inside. "
                    "The sum we just did shows that for at least three of "
                    "them it cannot be this 500 watt one, so those are "
                    "counted here and not guessed at."
                ),
                plain=(
                    "Back to idle: 60 W spent, 440 W left. The supply "
                    "stayed inside its rating throughout. Dell's page "
                    "lists six builds. For four of them (one with an RTX "
                    "5070 and three with an RTX 5080) it shows no power "
                    "supply. The same sum puts an RTX 5080 build over "
                    "500 W, so those builds must have a larger supply, and "
                    "the page does not say which. They are counted, not "
                    "modelled."
                ),
                standard=(
                    "Idle again: 60 W, headroom 440 W. Over the whole "
                    "trace the watts over the rating stayed at zero. The "
                    "second counter is a count of what Dell's page does "
                    f"not say: {BUILDS_WITHOUT_A_LISTED_SUPPLY} of its six "
                    "listed builds, on two cards, show no supply. The same "
                    "arithmetic puts the RTX 5080 with this processor at "
                    "about 602 W, so that build cannot be on the 500 W "
                    "supply; the RTX 5070 comes to about 492 W, inside the "
                    "rating by less than the estimates' own uncertainty. "
                    "The table beside the trace lists each one."
                ),
                technical=(
                    "Idle: 60 W, headroom 440 W. overBudgetWatts 0 on "
                    "every step. buildsWithoutAListedSupply = "
                    f"{BUILDS_WITHOUT_A_LISTED_SUPPLY} of 6 (RTX 5070 x1, "
                    "RTX 5080 x3). Same budget: 5080 with 265F ~602 W "
                    "(over 500), 5070 ~492 W (inside by 8 W, within "
                    "estimate error)."
                ),
                expert=(
                    f"Idle. Never over budget. {BUILDS_WITHOUT_A_LISTED_SUPPLY} of 6 "
                    "builds list no supply; 5080 ~602 W, 5070 ~492 W."
                ),
            ),
            list(_AWAKE), 18, 12, 28, 700,
        ),
    ]
