"""How many of these 1U workstations one rack carries (TI-021). Pure.

The session trace follows one machine. This asks the next question: a 42U rack
has 42 slots, but it also has a power budget, and every watt the machines draw
ends up as heat in the room. The smaller of "fits by space" and "fits by
power" is the answer.

Watts per machine are read from ``engine.simulate()``, never retyped. They are
the twin's illustrative component sums (Dell publishes the 800 W supply and the
300 W card, not the machine's draw), and they are direct-current sums: supply
losses are left out of the count and shown beside it. The rack budgets are
estimates. Phase balance and breaker trip curves are the PhysicsRackPower
twin's subject and are not modelled here.
"""

from __future__ import annotations

from .engine import simulate
from .leveling import L
from .models import RackBudget, RackFit, RackFitResponse
from .turbo import PL1_W, PL2_W

RACK_U = 42
MACHINE_U = 1
#: Continuous load as a share of a circuit's rating, the usual reading of NEC
#: 210.20(A)'s 125% rule. Applied to each of two feeds.
DERATE = 0.8
#: An estimate, used only for the at-the-wall figure.
SUPPLY_EFFICIENCY = 0.92
BTU_PER_KWH = 3412.14

#: ``(kW, name)``. All estimates.
BUDGETS: tuple[tuple[float, str], ...] = (
    (5.0, "5 kW, a small equipment room (estimate)"),
    (8.0, "8 kW, a typical office server-room rack (estimate)"),
    (17.3, "17.3 kW, a data-hall rack (estimate)"),
    (25.0, "25 kW, a high-density data-hall rack (estimate)"),
)
DEFAULT_BUDGET_KW = 8.0
SHARE_CHOICES: tuple[float, ...] = (0.0, 0.25, 0.5, 0.75, 1.0)
#: ``None`` is the twin's own figure; the others are a reader's own.
WATT_CHOICES: tuple[float | None, ...] = (None, 400.0, 600.0, 800.0)
FEEDS: tuple[str, ...] = ("single", "ab")


def phase_watts() -> dict[str, float]:
    """Watts in the rack at each phase of the session trace."""
    return {s.phase: s.rack_watts for s in simulate()}


def watts_per_machine(share_rendering: float = 1.0) -> float:
    """The average draw of a machine when ``share_rendering`` of them run the
    long job and the rest are being worked on interactively."""
    w = phase_watts()
    return share_rendering * w["render"] + (1 - share_rendering) * w["interact"]


def _count(usable_w: float, per_w: float) -> int:
    return int(usable_w / per_w + 1e-9)


def fit(
    rack_u: int = RACK_U,
    budget_kw: float = DEFAULT_BUDGET_KW,
    share_rendering: float = 1.0,
    redundancy: str = "single",
    watts: float | None = None,
) -> RackFit:
    """Machines that fit by space, by power, and the smaller of the two.

    With one feed, ``budget_kw`` is what the rack may draw continuously. With
    two (``"ab"``), it is one feed's rating: either feed must carry everything
    alone, so the usable figure is ``budget_kw * DERATE``. ``watts`` replaces
    the per-machine draw, and then the share of long jobs has no effect.
    """
    if redundancy not in FEEDS:
        raise ValueError(f"unknown redundancy {redundancy!r}")
    phases = phase_watts()
    per = watts if watts is not None else watts_per_machine(share_rendering)
    at_full = watts if watts is not None else phases["render"]
    usable_w = budget_kw * 1000 * (DERATE if redundancy == "ab" else 1.0)
    by_space = rack_u // MACHINE_U
    by_power = _count(usable_w, per)
    machines = min(by_space, by_power)
    binding = "both" if by_space == by_power else ("power" if by_power < by_space else "space")
    heat_kw = round(machines * per / 1000, 4)
    full_kw = round(machines * at_full / 1000, 4)
    return RackFit(
        rack_u=rack_u,
        budget_kw=budget_kw,
        share_rendering=share_rendering,
        redundancy=redundancy,
        watts_override=watts,
        watts_per_machine=round(per, 2),
        usable_kw=round(usable_w / 1000, 4),
        fit_by_space=by_space,
        fit_by_power=by_power,
        machines=machines,
        binding=binding,
        empty_units=rack_u - machines * MACHINE_U,
        heat_kw=heat_kw,
        btu_per_hour=round(heat_kw * BTU_PER_KWH, 1),
        all_rendering_kw=full_kw,
        over_budget_if_all_render=full_kw * 1000 > usable_w + 1e-6,
        overnight_kw=round(machines * phases["signout"] / 1000, 4),
        machines_at_the_wall=min(by_space, _count(usable_w, per / SUPPLY_EFFICIENCY)),
    )


def rackfit_response(chosen: RackFit | None = None) -> RackFitResponse:
    """The default rack, every choice the page offers, and the prose."""
    phases = phase_watts()
    full = phases["render"]
    idle = phases["signout"]
    base = fit()
    hall = fit(budget_kw=17.3)
    dense = fit(budget_kw=25.0)
    turbo_extra = PL2_W - PL1_W
    return RackFitResponse(
        title=L(
            standard="How many of these one rack carries",
            novice="How many of these computers fit in one rack",
        ),
        intro=L(
            standard=(
                f"The machine is {MACHINE_U}U, so a {RACK_U}U rack has {RACK_U} places for it. The long "
                f"job above draws {full:.0f} W, and on one {DEFAULT_BUDGET_KW:.0f} kW budget only "
                f"{base.machines} can run it at once; 17.3 kW carries {hall.machines}, and 25 kW fills all "
                f"{dense.machines}. A desk never posed this question."
            ),
            novice=(
                f"A rack is a tall cabinet with {RACK_U} shelves' worth of room, and each of these computers "
                f"takes one. But the cabinet also has a limit on electricity. Working flat out, one machine "
                f"uses about {full:.0f} watts, so a {DEFAULT_BUDGET_KW:.0f} kilowatt supply runs only "
                f"{base.machines} of them and the rest of the cabinet stays empty."
            ),
            expert=(
                f"{RACK_U}U, {full:.0f} W a node at full load: {base.machines} at 8 kW, {hall.machines} at "
                f"17.3 kW, {dense.machines} at 25 kW."
            ),
        ),
        default=base,
        choices=[
            fit(budget_kw=kw, share_rendering=share, redundancy=feeds, watts=w)
            for kw, _ in BUDGETS
            for share in SHARE_CHOICES
            for feeds in FEEDS
            for w in WATT_CHOICES
        ],
        chosen=chosen,
        budgets=[RackBudget(budget_kw=kw, name=name) for kw, name in BUDGETS],
        shares=list(SHARE_CHOICES),
        watt_choices=list(WATT_CHOICES),
        model_watts=round(full, 2),
        idle_watts=round(idle, 2),
        caption_power=L(
            standard="Power is the limit: the budget is spent while rack units are still empty.",
            novice="Electricity runs out first. There is still room in the cabinet, but no power for it.",
            expert="Power-bound; space stranded.",
        ),
        caption_space=L(
            standard="Space is the limit: the rack is full and the budget has power to spare.",
            novice="Room runs out first. The cabinet is full, with electricity left over.",
            expert="Space-bound; power headroom.",
        ),
        caption_both=L(
            standard="Space and power run out together.",
            novice="The room and the electricity run out at the same machine.",
        ),
        peak_warning=L(
            standard=(
                "This count rests on an average. If every machine starts the long job at once they draw more "
                "than the budget, and a breaker does not average across an office."
            ),
            novice=(
                "This number assumes not everyone works flat out together. If they all do, the rack asks for "
                "more electricity than it has, and a safety switch may cut it off."
            ),
            expert="Diversified sizing; coincident full load exceeds the budget.",
        ),
        overnight=L(
            standard=(
                f"Signed out and left on overnight, each machine still draws {idle:.0f} W and turns it "
                "into heat with nobody working."
            ),
            novice=(
                f"A computer left switched on overnight still uses about {idle:.0f} watts, as much as a "
                "bright old light bulb, while nobody is using it."
            ),
            expert=f"Signed-out idle: {idle:.0f} W a node.",
        ),
        notes=[
            L(
                standard=(
                    f"The {full:.0f} W is this twin's illustrative sum of component draws. Dell publishes the "
                    "800 W supply and the 300 W graphics card, not what the machine draws, so measure one and "
                    "use your own figure."
                ),
                novice=(
                    f"The {full:.0f} watts is an informed guess, not a figure from Dell. Measuring one real "
                    "machine would give a better answer."
                ),
                expert=f"{full:.0f} W is modelled, not published.",
            ),
            L(
                standard=(
                    "Every watt drawn leaves as heat, so the room's cooling has to remove the same number of "
                    "kilowatts the circuit delivers."
                ),
                novice=(
                    "All the electricity the machines use turns into heat, and air conditioning has to carry "
                    "that heat out of the room."
                ),
                expert="Heat load equals electrical load.",
            ),
            L(
                standard=(
                    f"With A and B feeds, either one must carry the whole rack alone, and a continuous load is "
                    f"held to {DERATE:.0%} of its rating (the usual reading of the US National Electrical "
                    "Code's 125% rule, NEC 210.20(A)). With one feed, the figure is taken as already derated."
                ),
                novice=(
                    "Two power feeds mean one can fail without stopping anything, so each must be big enough "
                    f"for everything, and is only loaded to {DERATE:.0%} of what it is rated for."
                ),
                expert=f"A/B: one feed x {DERATE} (NEC 210.20(A) practice). Single: budget as given.",
            ),
            L(
                standard=(
                    f"Supply losses are left out of the count. At an estimated {SUPPLY_EFFICIENCY:.0%} "
                    "efficiency the wall draw is higher and fewer may fit; the figure is shown with each "
                    "answer."
                ),
                novice=(
                    "A power supply wastes a little on the way, so the true draw from the wall is somewhat "
                    "higher than counted here."
                ),
                expert=f"DC sums; wall figure assumes {SUPPLY_EFFICIENCY:.2f} (estimate).",
            ),
            L(
                standard=(
                    f"The processor's first seconds of turbo, up to {turbo_extra:.0f} W more a machine, are "
                    "not counted, and neither are switches or power strips that take rack units and watts of "
                    "their own."
                ),
                novice=(
                    "Short bursts of extra speed, and the network equipment that shares the cabinet, would "
                    "take a little more power and room than shown."
                ),
                expert=f"Excludes +{turbo_extra:.0f} W PL2 transients, switches and PDUs.",
            ),
        ],
    )
