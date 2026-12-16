"""A feed is lost: what three supplies can carry (TI-123).

Pure, like the engine, and the power-on trace is untouched. The server has six
3,000 W supplies, three on each of two feeds. Losing a feed leaves three,
9,000 W of output, in either redundancy policy (3+3 or 5+1).

The cap is this twin's arithmetic, not Dell behaviour. Only the GPUs are
assumed to give way: every other part holds its full-load watts, the eight
GPUs share what is left evenly, and supply conversion loss stays in the same
ratio to supply output as at full load. A supply's 3,000 W is what it
delivers, so the loss (``psu-bank``, heat made by the supplies on the way in)
adds to the draw from the feed and does not use up output.
"""

from __future__ import annotations

from .anatomy import ANATOMY
from .engine import (
    FLOW_LPM,
    GPU_FULL_WATTS,
    GPUS,
    _LOADS,
    coolant_rise_c,
    heat_ledger,
    liquid_cooled_ids,
    liquid_share_percent,
    rack_arithmetic,
    simulate,
)
from .leveling import L
from .models import FeedRack, FeedState, ScenarioInfo

#: One supply's output, and how many there are. Second-hand: a reseller
#: datasheet summarising Dell's technical guide.
PSU_W = 3000
PSU_COUNT = 6
#: Three supplies on each of the two feeds: this twin's wiring assumption.
PSUS_PER_FEED = PSU_COUNT // 2

POWER_ON = "power-on"
FEED_LOST = "feed-lost"
FEED_LOST_5_1 = "feed-lost-5-1"
#: Scenario id to the redundancy policy it is run under.
MODES = {FEED_LOST: "3+3", FEED_LOST_5_1: "5+1"}

_GPU_IDS = [f"gpu-{g}" for g in GPUS]


def _full_load() -> dict[str, int]:
    return _LOADS[-1]


def supply_output_watts(load: dict[str, int]) -> int:
    """What the supplies deliver: the draw less their own conversion loss."""
    return sum(load.values()) - load.get("psu-bank", 0)


def gpu_cap_watts(live: int, load: dict[str, int]) -> int:
    """The even per-GPU cap, in whole watts, with ``live`` supplies.

    Capacity less everything that is neither a GPU nor supply loss, split
    eight ways, never above the rated 1,000 W nor below zero."""
    others = supply_output_watts(load) - sum(load.get(g, 0) for g in _GPU_IDS)
    return max(0, min(GPU_FULL_WATTS, (live * PSU_W - others) // len(_GPU_IDS)))


def capped_load(live: int, load: dict[str, int] | None = None) -> dict[str, int]:
    """``load`` with every GPU at the cap and supply loss scaled to match."""
    load = _full_load() if load is None else load
    cap = gpu_cap_watts(live, load)
    out = {**load, **{g: min(cap, load.get(g, 0)) for g in _GPU_IDS}}
    loss, before = load.get("psu-bank", 0), supply_output_watts(load)
    out["psu-bank"] = round(loss * supply_output_watts(out) / before) if before else loss
    return out


def _state(step: int, phase: str, label: str, description: str, *,
           load: dict[str, int], live: int, feeds: int, elapsed: int,
           cost: int) -> FeedState:
    base = simulate()[-1]
    power, liquid, air = heat_ledger(load, liquid_cooled_ids(ANATOMY))
    output = supply_output_watts(load)
    capacity = live * PSU_W
    return FeedState(
        **base.model_dump(
            exclude={"step", "phase", "label", "description", "power_watts",
                     "liquid_watts", "air_watts", "liquid_share_percent",
                     "coolant_rise_c", "elapsed_seconds", "cycle_cost"}
        ),
        step=step,
        phase=phase,
        label=label,
        description=description,
        power_watts=power,
        liquid_watts=liquid,
        air_watts=air,
        liquid_share_percent=liquid_share_percent(power, liquid),
        coolant_rise_c=coolant_rise_c(liquid, FLOW_LPM),
        elapsed_seconds=elapsed,
        cycle_cost=cost,
        feeds_up=feeds,
        psus_live=live,
        supply_capacity_watts=capacity,
        supply_output_watts=output,
        shortfall_watts=max(0, output - capacity),
        gpu_watts_each=load[_GPU_IDS[0]],
    )


def _mode_text(mode: str) -> dict[str, str]:
    if mode == "3+3":
        return {
            "standard": (
                "The policy is 3+3, fault tolerant. Dell says such a server may "
                "throttle when more than one supply is down, and a feed takes "
                "three."
            ),
            "novice": (
                "The server is set to 3+3, which means it is meant to stay "
                "running on either feed alone. Dell warns that it may slow "
                "down when more than one supply is gone."
            ),
            "plain": (
                "Policy 3+3: fault tolerant, and Dell says it may throttle with "
                "more than one supply down. A feed takes three."
            ),
            "technical": "3+3 FTR: may throttle with >1 PSU down; a feed is 3.",
            "expert": "3+3, >1 PSU down.",
        }
    return {
        "standard": (
            "The policy is 5+1, which gives full performance with one supply "
            "to spare. A feed takes three, so the same three are left as under "
            "3+3. No Dell text read says what 5+1 does then; it may be harsher "
            "than a cap."
        ),
        "novice": (
            "The server is set to 5+1, which can lose one supply and carry on "
            "at full speed. A lost feed takes three at once, so it is no "
            "better off than under 3+3. Nothing read from Dell says what "
            "happens next; it could be worse than slowing down."
        ),
        "plain": (
            "Policy 5+1: one spare, but a feed takes three, leaving the same "
            "three as 3+3. What 5+1 then does was not found in any text read, "
            "and may be harsher than a cap."
        ),
        "technical": (
            "5+1 covers one PSU; a feed is 3, so 3 remain, as in 3+3. "
            "Behaviour beyond the policy is unread; may be harsher than a cap."
        ),
        "expert": "5+1, 3 PSUs down: undocumented; possibly worse than a cap.",
    }


def simulate_feed_lost(mode: str = "3+3") -> list[FeedState]:
    """Full load, the loss of one feed, the cap, and the feed's return."""
    full = dict(_full_load())
    after = capped_load(PSUS_PER_FEED)
    cap = gpu_cap_watts(PSUS_PER_FEED, full)
    ids = liquid_cooled_ids(ANATOMY)
    full_w, _, _ = heat_ledger(full, ids)
    cap_w, cap_liq, cap_air = heat_ledger(after, ids)
    cap_share = liquid_share_percent(cap_w, cap_liq)
    need = supply_output_watts(full)
    have = PSUS_PER_FEED * PSU_W
    short = need - have
    servers = rack_arithmetic(simulate()[-1]).servers_per_rack
    rack_full = round(servers * full_w / 1000)
    rack_cap = round(servers * cap_w / 1000)
    m = _mode_text(mode)
    return [
        _state(
            0, "load", "Full load on six supplies, three on each feed",
            L(
                standard=(
                    f"The job is running: {full_w:,} W from the two feeds, of "
                    f"which the supplies deliver {need:,} W to the parts and "
                    "turn the rest into heat of their own. Six 3,000 W supplies "
                    "are live, three on each feed. That wiring is this twin's "
                    "assumption."
                ),
                novice=(
                    "The server is working flat out. It has six power supplies, "
                    "and in this simulation three plug into one electrical feed "
                    "and three into the other, so that losing one feed does not "
                    f"switch the machine off. It takes {full_w:,} watts from "
                    "the two feeds right now."
                ),
                plain=(
                    f"Full load: {full_w:,} W drawn, {need:,} W of it delivered "
                    "by the supplies. Six 3,000 W supplies, three per feed "
                    "(assumed wiring)."
                ),
                technical=(
                    f"{full_w:,} W in, {need:,} W out across 6x {PSU_W:,} W, "
                    "3 per feed (assumed)."
                ),
                expert=f"{full_w:,} W in, {need:,} W out, 6 PSUs.",
            ),
            load=full, live=PSU_COUNT, feeds=2, elapsed=660, cost=2,
        ),
        _state(
            1, "feed-lost", f"A feed is lost: three supplies, {have:,} W",
            L(
                standard=(
                    f"One feed goes dark and takes three supplies with it. The "
                    f"three left can deliver {have:,} W. The parts are still "
                    f"asking for {need:,} W, {short:,} W more than that. "
                    f"{m['standard']} These counters show the demand at the "
                    "instant of the loss; how long a real server takes to act "
                    "was not found."
                ),
                novice=(
                    "One of the two electrical feeds fails. The three supplies "
                    f"on it go dark, and the other three can give {have:,} "
                    f"watts. The server's parts still want {need:,}. "
                    f"{m['novice']} Something has to use less, and quickly."
                ),
                plain=(
                    f"Feed lost. Three supplies give {have:,} W; demand is "
                    f"{need:,} W, {short:,} W too much. {m['plain']}"
                ),
                technical=(
                    f"Feed loss: 3 PSUs, {have:,} W out vs {need:,} W demand, "
                    f"short {short:,} W. {m['technical']}"
                ),
                expert=f"{have:,} W vs {need:,} W. {m['expert']}",
            ),
            load=full, live=PSUS_PER_FEED, feeds=1, elapsed=661, cost=3,
        ),
        _state(
            2, "capped", f"GPUs capped at no more than {cap} W each",
            L(
                standard=(
                    "If only the GPUs give way and they share evenly, each gets "
                    f"no more than {cap} W of its {GPU_FULL_WATTS:,} W. The "
                    f"server then draws {cap_w:,} W: {cap_liq:,} W to liquid "
                    f"and {cap_air:,} W to air, a liquid share of {cap_share}%. "
                    f"Twelve servers draw {rack_cap} kW instead of {rack_full} "
                    "kW. This is the twin's arithmetic, not Dell behaviour: "
                    "Dell's wording is only that the server may throttle. A "
                    "hardware power brake, if that is what acts, could cut the "
                    "GPUs much lower than an even cap."
                ),
                novice=(
                    "Suppose only the eight AI chips are turned down, all by "
                    f"the same amount. Each can then use at most {cap} watts "
                    f"instead of {GPU_FULL_WATTS:,}. The server takes {cap_w:,} "
                    f"watts, and a rack of twelve takes {rack_cap} kilowatts "
                    f"instead of {rack_full}. This is the kindest case, worked "
                    "out by this simulation. Dell only says the server may slow "
                    "down, and a real one could cut the chips much harder."
                ),
                plain=(
                    f"Best case, GPUs alone giving way evenly: {cap} W each at "
                    f"most. Draw {cap_w:,} W, {cap_share}% to liquid; twelve "
                    f"servers {rack_cap} kW against {rack_full} kW. The twin's "
                    "arithmetic; a real power brake could cut far lower."
                ),
                technical=(
                    f"Even cap {cap} W/GPU (ceiling), non-GPU loads held, PSU "
                    f"loss pro rata. {cap_w:,} W: {cap_liq:,} liquid, "
                    f"{cap_air:,} air, {cap_share}%. Rack {rack_cap} vs "
                    f"{rack_full} kW. Not documented behaviour; a power brake "
                    "may cut lower."
                ),
                expert=(
                    f"<= {cap} W/GPU, {cap_w:,} W, {cap_share}% liquid. Twin's "
                    "arithmetic; brake behaviour unread."
                ),
            ),
            load=after, live=PSUS_PER_FEED, feeds=1, elapsed=662, cost=5,
        ),
        _state(
            3, "feed-restored", "The feed returns and the cap lifts",
            L(
                standard=(
                    "The feed comes back, the three supplies rejoin and the "
                    f"GPUs return to {GPU_FULL_WATTS:,} W. The server draws "
                    f"{full_w:,} W again. The timing and the automatic recovery "
                    "are assumed; no Dell text read describes them."
                ),
                novice=(
                    "Power returns on the failed feed. All six supplies work "
                    "again and the AI chips go back to full power. This "
                    "simulation assumes that happens by itself; nothing read "
                    "from Dell says so."
                ),
                plain=(
                    f"Feed back, six supplies, GPUs at {GPU_FULL_WATTS:,} W, "
                    f"{full_w:,} W drawn (recovery assumed)."
                ),
                technical=(
                    f"Feed restored, cap released, {full_w:,} W. Automatic "
                    "recovery assumed."
                ),
                expert=f"Restored, {full_w:,} W (assumed automatic).",
            ),
            load=full, live=PSU_COUNT, feeds=2, elapsed=780, cost=2,
        ),
    ]


def feed_rack() -> FeedRack:
    """Twelve servers on one feed, against the same twelve on two."""
    ids = liquid_cooled_ids(ANATOMY)
    servers = rack_arithmetic(simulate()[-1]).servers_per_rack
    return FeedRack(
        servers=servers,
        full_watts=servers * heat_ledger(dict(_full_load()), ids)[0],
        capped_watts=servers * heat_ledger(capped_load(PSUS_PER_FEED), ids)[0],
        capped_output_watts=servers * PSUS_PER_FEED * PSU_W,
    )


FEED_INTRO_TITLE = L(
    standard="Lose one feed and the GPUs have to give way",
    novice="Lose one of the two power feeds and the AI chips must use less",
)

FEED_INTRO = L(
    standard=(
        "Three supplies can deliver 9,000 W to a server whose parts want "
        "12,200 W. This trace shows how far the eight GPUs must come down if "
        "nothing else does. The cap is this twin's arithmetic on its own "
        "estimated watts, and the best case."
    ),
    novice=(
        "The server has six power supplies, three on each of two electrical "
        "feeds. If a feed fails, the three left cannot power everything at "
        "full speed. This walk-through works out how much each AI chip could "
        "still use in the kindest case. The numbers are this simulation's "
        "estimates."
    ),
    expert="Feed loss: 3 PSUs, 9,000 W out vs 12,200 W. Even GPU cap, best case.",
)

SCENARIOS = [
    ScenarioInfo(
        id=POWER_ON,
        name="Power-on",
        summary=L(
            standard="From dark to full load, with the heat split.",
            novice="The server being switched on and put to work.",
        ),
    ),
    ScenarioInfo(
        id=FEED_LOST,
        name="Feed lost, 3+3",
        summary=L(
            standard="One power feed fails at full load, fault-tolerant policy.",
            novice="One of the two power feeds fails while the server is set to survive it.",
        ),
    ),
    ScenarioInfo(
        id=FEED_LOST_5_1,
        name="Feed lost, 5+1",
        summary=L(
            standard="The same loss under 5+1: three supplies are left either way.",
            novice="The same failure with the one-spare setting: still only three supplies remain.",
        ),
    ),
]
