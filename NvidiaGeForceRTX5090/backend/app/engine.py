"""Pure power engine for the NVIDIA GeForce RTX 5090 graphics card.

``simulate()`` returns the deterministic trace of one card going from
seated-and-dark to hours at full power, with every step's power drawn up as
a ledger. Same purity rule as every other twin in this repo: no FastAPI, no
IO, no timers, no randomness — the frontend owns the playback clock, and
each ``PowerState`` is plain data the renderer consumes.

The one idea is **one connector carries the whole card**, and two sense
pins state its limit before the card draws anything. On every step

    card      = slot + connector                (the supply ledger)
    card      = gpu + memory + regulator loss + rest   (the same watts, spent)
    above     = max(0, connector - limit in force)     (exists to be 0;
                                                        a sustained figure)
    even pin  = connector / 12 V / 6 pins

``sense_table()`` repeats the arithmetic for every state of the two sense
pins, including a card that ignores them (where ``above`` is positive, so
the zero in the trace is a result). ``sharing_table()`` divides the same
connector current between the six pins by contact resistance: the total,
and so the counter, is identical in every row, while a pin can be far over
its rating. That is the honest half of the idea, and the reason
``pins_monitored_individually`` is carried on every step.

What is published and what is not. The 575 W, the connector options and
the 1,000 W system recommendation are NVIDIA's. The sense-pin table, the
75 W slot limit, the 600 W connector limit and the 9.2 A pin rating are the
PCI Express card specification's as Intel's ATX 3.1 design guide reproduces
them (Table 3-6 and section 5.2.2.4.3; the guide is public, the PCI-SIG
document is not and was not read). The pin lengths are HWBusters' figures.
Everything else here — the split
between slot and connector, every per-component watt, the order of events
at power-on, the contact resistances and all timings — is illustrative.
"""

from __future__ import annotations

from typing import NamedTuple

from .leveling import L
from .models import PowerState, SenseRow, SharingRow

# NVIDIA's "Total Graphics Power" for the GeForce RTX 5090.
CARD_TGP_W = 575
# PCI Express card specification: a x16 slot delivers at most 75 W, and the
# 16-pin 12V-2x6 connector at most 600 W sustained.
SLOT_LIMIT_W = 75
CONNECTOR_LIMIT_W = 600
# The connector's power pins: six at 12 V (and six ground returns).
RAIL_VOLTS = 12
POWER_PINS = 6
# Per-pin current rating of the 12V-2x6 power pins: 9.2 A per pin with all
# twelve contacts energized (Intel ATX 3.1 design guide, section 5.2.2.4.3,
# citing PCIe CEM 5.1). 9.5 A is often quoted in the press (Hackaday among
# others); the twin uses the guide's figure.
PIN_RATING_A = 9.2
# How many of the six 12 V pins the Founders Edition measures individually.
# The published board analyses describe the six pins joined into one plane
# with the current measured after the join, so: none.
PINS_MONITORED_INDIVIDUALLY = 0

# What the card takes through the slot at full load. Illustrative: no
# slot-only measurement of the Founders Edition was found; partner-card and
# whole-card measurements put it at roughly 10 to 13 W.
SLOT_AT_FULL_W = 12


class Sense(NamedTuple):
    id: str
    code: str            # SENSE0/SENSE1 as the card sees them
    initial_w: int       # permitted at system power-up
    sustained_w: int     # permitted after software configuration
    basis: str


# The 12V-2x6 sense-pin table (Intel ATX 3.1 design guide, Table 3-6, which
# reproduces PCIe CEM 5.1).
SENSE_STATES: dict[str, Sense] = {
    s.id: s
    for s in (
        Sense(
            "ground-ground", "ground/ground", 375, 600,
            "Limits: specification. Card at 575 W on a 600 W cable: NVIDIA's figures.",
        ),
        Sense(
            "open-ground", "open/ground", 225, 450,
            "Limits: specification. A 450 W cap with three of four 8-pin leads "
            "is what ComputerBase measured on two partner RTX 5090 cards "
            "(Asus ROG Astral, Zotac Solid), not confirmed here for the "
            "Founders Edition.",
        ),
        Sense(
            "ground-open", "ground/open", 150, 300,
            "Limits: specification. No report of an RTX 5090 on a 300 W cable "
            "was found; the row is the same arithmetic and nothing more.",
        ),
        Sense(
            "shorted", "shorted together", 100, 150,
            "Limits: specification. No report found; arithmetic only.",
        ),
        Sense(
            "open-open", "open/open", 0, 0,
            "Specification: no power. This is also what a plug that is not "
            "fully inserted reads, because the sense pins are the short ones.",
        ),
    )
}

# The cable the trace plays: both sense pins grounded, 600 W.
FITTED_SENSE = "ground-ground"


def above_limit(connector_w: int, limit_w: int) -> int:
    """Connector draw above a limit. The hero counter's whole definition."""
    return max(0, connector_w - limit_w)


def even_share_amps(connector_w: int) -> float:
    """What each 12 V pin carries if the current divides evenly."""
    return round(connector_w / RAIL_VOLTS / POWER_PINS, 2)


def pin_margin(connector_w: int) -> float:
    """Pin rating over the even share; 0 when nothing flows."""
    if connector_w <= 0:
        return 0.0
    return round(PIN_RATING_A / (connector_w / RAIL_VOLTS / POWER_PINS), 2)


def capped_card_watts(limit_w: int, demand_w: int = CARD_TGP_W) -> int:
    """An obedient card's total power under a sensed limit: its demand,
    capped to the limit. Zero when the pins say no power."""
    return min(demand_w, limit_w)


def split(card_w: int) -> tuple[int, int]:
    """(slot, connector) for a card power at or near full load: the slot
    carries its small illustrative share and the connector the rest."""
    slot = min(SLOT_AT_FULL_W, card_w)
    return slot, card_w - slot


def sense_row(sense_id: str) -> SenseRow:
    s = SENSE_STATES[sense_id]
    card = capped_card_watts(s.sustained_w)
    slot, conn = split(card)
    _, ignored_conn = split(CARD_TGP_W)
    return SenseRow(
        id=s.id,
        sense_code=s.code,
        initial_limit_watts=s.initial_w,
        sustained_limit_watts=s.sustained_w,
        card_watts=card,
        slot_watts=slot,
        connector_watts=conn,
        above_limit_watts=above_limit(conn, s.sustained_w),
        ignored_connector_watts=ignored_conn,
        ignored_above_limit_watts=above_limit(ignored_conn, s.sustained_w),
        full_power=card == CARD_TGP_W,
        powers_on=s.sustained_w > 0,
        basis=s.basis,
        fitted=s.id == FITTED_SENSE,
    )


def sense_table() -> list[SenseRow]:
    return [sense_row(sid) for sid in SENSE_STATES]


def pin_currents(connector_w: int, contact_milliohms: tuple[float, ...]) -> list[float]:
    """A current divider: six parallel paths from one 12 V source into one
    plane share the current in proportion to their conductance."""
    total_a = connector_w / RAIL_VOLTS
    conductance = [1.0 / r for r in contact_milliohms]
    whole = sum(conductance)
    return [round(total_a * g / whole, 2) for g in conductance]


# Two sets of contact resistance, in milliohms. Both illustrative. The
# second has two good contacts and four poor ones, the pattern (not the
# values) of der8auer's measurement on a Founders Edition with a used cable:
# over 22 A in two wires and about 2 A in the others.
SHARING_CASES: tuple[tuple[str, str, str, tuple[float, ...]], ...] = (
    (
        "even", "Six equal contacts",
        "Illustrative resistances. The even share the pin rating assumes.",
        (6.0, 6.0, 6.0, 6.0, 6.0, 6.0),
    ),
    (
        "uneven", "Two good contacts, four poor",
        "Illustrative resistances, chosen to give the pattern der8auer "
        "measured on a Founders Edition (over 22 A in two wires, about 2 A "
        "in the rest). Not his values.",
        (1.0, 1.0, 11.0, 11.0, 11.0, 11.0),
    ),
)


def sharing_row(case_id: str, connector_w: int, limit_w: int) -> SharingRow:
    (case,) = [c for c in SHARING_CASES if c[0] == case_id]
    _, name, basis, ohms = case
    amps = pin_currents(connector_w, ohms)
    return SharingRow(
        id=case_id,
        name=name,
        basis=basis,
        connector_watts=connector_w,
        connector_amps=round(connector_w / RAIL_VOLTS, 2),
        contact_milliohms=list(ohms),
        pin_amps=amps,
        max_pin_amps=max(amps),
        pin_rating_amps=PIN_RATING_A,
        pins_over_rating=sum(1 for a in amps if a > PIN_RATING_A),
        above_sensed_limit_watts=above_limit(connector_w, limit_w),
        visible_to_the_card=PINS_MONITORED_INDIVIDUALLY >= POWER_PINS,
    )


def sharing_table() -> list[SharingRow]:
    _, conn = split(CARD_TGP_W)
    limit = SENSE_STATES[FITTED_SENSE].sustained_w
    return [sharing_row(c[0], conn, limit) for c in SHARING_CASES]


_PINS = [f"pin-{i}" for i in range(1, POWER_PINS + 1)]
_SENSE = ["sense0", "sense1"]
_AWAKE = ["psu", "board", "pcie-slot", "controller"]
_READ = _AWAKE + ["cable"] + _SENSE
_CARRYING = _READ + _PINS + ["input-plane", "vrm", "gpu", "gddr7", "outputs"]
_LOADED = _CARRYING + ["cooler"]


def _state(
    step: int,
    phase: str,
    label: str,
    description: str,
    active: list[str],
    *,
    read: bool,
    limit_w: int,
    slot_w: int,
    connector_w: int,
    spent: tuple[int, int, int, int],
    elapsed: int,
    cycle_cost: int = 1,
) -> PowerState:
    sense = SENSE_STATES[FITTED_SENSE]
    gpu_w, memory_w, loss_w, rest_w = spent
    return PowerState(
        step=step,
        phase=phase,
        label=label,
        description=description,
        active_regions=active,
        sense_pins_read=read,
        sense_code=sense.code if read else "unread",
        sensed_limit_watts=sense.sustained_w if read else 0,
        active_limit_watts=limit_w,
        slot_watts=slot_w,
        connector_watts=connector_w,
        card_watts=slot_w + connector_w,
        gpu_watts=gpu_w,
        memory_watts=memory_w,
        regulator_loss_watts=loss_w,
        rest_watts=rest_w,
        headroom_watts=limit_w - connector_w,
        watts_drawn_above_sensed_limit=above_limit(connector_w, limit_w),
        connector_amps=round(connector_w / RAIL_VOLTS, 2),
        even_share_pin_amps=even_share_amps(connector_w),
        pin_rating_amps=PIN_RATING_A,
        pin_margin=pin_margin(connector_w),
        pins_monitored_individually=PINS_MONITORED_INDIVIDUALLY,
        elapsed_seconds=elapsed,
        cycle_cost=cycle_cost,
    )


def simulate() -> list[PowerState]:
    """Seated to hours at full power, every step a closed power ledger."""
    sense = SENSE_STATES[FITTED_SENSE]
    full_slot, full_conn = split(CARD_TGP_W)  # 12, 563
    return [
        _state(
            0, "seated", "Seated in the slot, no cable yet",
            L(
                novice=(
                    "A graphics card is the part of a PC that draws the "
                    "picture, and this one, the GeForce RTX 5090, is the "
                    "most power-hungry NVIDIA sells for home PCs: up to 575 "
                    "watts, about as much as a small microwave oven on a "
                    "low setting. It has just been pushed into its slot on "
                    "the motherboard. The PC is off. The slot can pass the "
                    "card a little power by itself, at most 75 watts, which "
                    "is nowhere near enough. Everything else must arrive "
                    "through one cable that is not plugged in yet. Every "
                    "counter reads zero. One of them, the sustained watts "
                    "drawn above the limit, meaning the average over a "
                    "second, is meant to stay there for the whole story."
                ),
                plain=(
                    "The GeForce RTX 5090 is seated in the motherboard's "
                    "PCIe x16 slot with the PC switched off. NVIDIA rates "
                    "the card at 575 W. A slot can deliver at most 75 W, so "
                    "at least 500 W has to come another way, and on this "
                    "card it all comes through one 16-pin connector called "
                    "12V-2x6. The cable is not connected yet, and every "
                    "counter reads zero. The one to watch is the sustained "
                    "draw above the limit, an average over one second."
                ),
                standard=(
                    "A GeForce RTX 5090 seated in a PCIe x16 slot, PC off, "
                    "no cable. NVIDIA's total graphics power for the card is "
                    "575 W. The slot is good for 75 W at most, so the card "
                    "has one other feed and only one: a single 16-pin "
                    "12V-2x6 connector rated for 600 W. The ledger this "
                    "trace keeps is card = slot + connector, with one "
                    "counter that exists to be zero: sustained connector "
                    "watts, a one-second average, above the limit the "
                    "cable's sense pins state. A second "
                    "counter, the number of 12 V pins the card measures "
                    "individually, is also zero on NVIDIA's own Founders "
                    "Edition design, and there zero is a limitation."
                ),
                technical=(
                    "Seated, soft-off, auxiliary connector empty. TGP 575 W "
                    "(NVIDIA). Slot limit 75 W, 12V-2x6 limit 600 W (PCIe "
                    "CEM). Ledger per step: card = slot + connector; above "
                    "= max(0, connector - limit in force), constrained to "
                    "0 as a sustained (1 s average) figure. pinsMonitoredIndividually = 0 of 6 on the Founders "
                    "Edition."
                ),
                expert="Seated, no aux. 575 W TGP vs 75 W slot + one 600 W 12V-2x6. Ledger zeroed.",
            ),
            [], read=False, limit_w=0, slot_w=0, connector_w=0,
            spent=(0, 0, 0, 0), elapsed=0,
        ),
        _state(
            1, "cabled",
            L(
                standard="The one cable goes in — the sense pins connect last",
                novice="The one cable goes in — two small pins touch last",
            ),
            L(
                novice=(
                    "Now the cable is pushed into the card until it clicks. "
                    "The plug has sixteen metal pins. Twelve are large: six "
                    "bring power in and six carry it back out. Four are "
                    "small, and two of those, called the sense pins, do a "
                    "different job. They carry no power. They are a message "
                    "from the cable to the card, saying how much power this "
                    "cable and the supply behind it are good for. The sense "
                    "pins are made shorter than the power pins on purpose, "
                    "so they are the last to touch. A plug that is only "
                    "half pushed in has its sense pins hanging in the air, "
                    "and that reads as: no power allowed. The PC is still "
                    "off."
                ),
                plain=(
                    "The 12V-2x6 cable is plugged into the card. NVIDIA "
                    "lists two ways to do this: one 600 W cable straight "
                    "from a modern supply, or the adapter in the box, which "
                    "takes four older 8-pin leads. Either way the card sees "
                    "one plug with 16 pins: six at 12 V, six ground returns "
                    "and four small sideband pins. Two of the sideband pins "
                    "are SENSE0 and SENSE1. In this connector they are "
                    "shorter than the power pins, so they make contact "
                    "last, and a plug that is not fully home reads as no "
                    "power permitted. Nothing is drawn yet: the PC is off."
                ),
                standard=(
                    "The cable is seated. Sixteen pins: six 12 V, six "
                    "ground, four sideband. Two of the sideband pins, "
                    "SENSE0 and SENSE1, are each either tied to ground or "
                    "left open, by the supply or inside the plug of a fixed "
                    "cable or adapter, and that two-bit code is the "
                    "supply's statement of what it can deliver through this "
                    "cable. 12V-2x6 is the 2023 revision of the earlier "
                    "12VHPWR connector: the housing is the same, the power "
                    "pins are 0.25 mm longer and the sense pins 1.25 mm "
                    "shorter, so the sense pins mate last and a partly "
                    "inserted plug reads open/open, which the specification "
                    "defines as zero watts. The PC is off and nothing "
                    "flows."
                ),
                technical=(
                    "12V-2x6 mated: 6 x 12 V, 6 x GND, 4 sideband (SENSE0, "
                    "SENSE1, CARD_PWR_STABLE, CARD_CBL_PRES#). Versus "
                    "12VHPWR: power pins 4.2 to 4.45 mm, sense pins 4.0 to "
                    "2.75 mm (HWBusters' figures; Intel's ATX 3.1 guide "
                    "gives the direction, not the lengths), so sense is last-mate, "
                    "first-break and open/open now means 0 W. System off; "
                    "no current."
                ),
                expert="12V-2x6 mated; sense pins last-mate (2.75 mm). Off, no current.",
            ),
            ["cable"] + _SENSE, read=False, limit_w=0, slot_w=0, connector_w=0,
            spent=(0, 0, 0, 0), elapsed=60,
        ),
        _state(
            2, "power", "Power button — the card's logic wakes on the slot",
            L(
                novice=(
                    "Someone presses the power button. The power supply "
                    "starts, the motherboard wakes, and a trickle of power "
                    "reaches the card through the slot: about 4 watts, "
                    "enough to wake the small control chips on the card but "
                    "not its main processor. The big cable now has 12 volts "
                    "waiting on it, like water behind a closed tap. In this "
                    "story the card takes nothing from the cable yet, "
                    "because it has not asked the cable what it is allowed "
                    "to take."
                ),
                plain=(
                    "The supply's rails come up and the slot powers the "
                    "card's control logic: about 4 W (illustrative). The "
                    "12V-2x6 connector has 12 V present on its six power "
                    "pins, but in this trace the card draws nothing through "
                    "it until it has read the sense pins. That ordering is "
                    "the twin's reading of the specification, which sets a "
                    "limit for power-up and expects the card to stay inside "
                    "it; NVIDIA does not publish the card's start-up "
                    "sequence."
                ),
                standard=(
                    "Rails up. The card's management logic starts on slot "
                    "power, about 4 W (illustrative), and the connector "
                    "carries nothing: 12 V is present on its pins and the "
                    "limit in force is still zero, because the sense pins "
                    "have not been read. The exact order of events on a "
                    "real card is unpublished; the twin puts the read "
                    "before the first connector current because the "
                    "specification's power-up limit only means something if "
                    "the card knows it first."
                ),
                technical=(
                    "PS_ON; slot 3.3 V / 12 V up; card management logic "
                    "alive on ~4 W slot power (illustrative). 12 V present "
                    "at the connector, connector current 0, active limit 0 "
                    "until SENSE0/1 are sampled. Sequence is the twin's "
                    "reading; NVIDIA's is unpublished."
                ),
                expert="Rails up; ~4 W via slot; connector idle; limit 0 until sense is sampled.",
            ),
            list(_AWAKE), read=False, limit_w=0, slot_w=4, connector_w=0,
            spent=(0, 0, 0, 4), elapsed=120,
        ),
        _state(
            3, "sense", "The sense pins are read — the limit exists before the load",
            L(
                novice=(
                    "The card looks at the two sense pins. In this cable "
                    "both are wired to ground, and that combination means: "
                    "this cable and supply can deliver 600 watts. If only "
                    "one were grounded the answer would be 450 or 300 "
                    "watts, depending on which. If the two were joined to "
                    "each other it would be 150, and if neither were "
                    "connected it would be nothing at all. So before the "
                    "card has drawn a single watt through the cable, it "
                    "knows its ceiling. There is one more rule: until the "
                    "PC's software has finished setting the card up, the "
                    "ceiling is lower, 375 watts. Notice what kind of "
                    "message this is. The pins were wired this way when the "
                    "power supply and its cable were built. It is a label, "
                    "not a measurement."
                ),
                plain=(
                    "The card reads SENSE0 and SENSE1. Both are grounded, "
                    "which the specification defines as 600 W sustained, "
                    "with a lower limit of 375 W at power-up until software "
                    "has configured the card. The other codes are open and "
                    "ground (450 W, 225 W at power-up), ground and open "
                    "(300 W, 150 W), the two pins shorted together (150 W, "
                    "100 W) and both open (0 W). The limit in force is now "
                    "375 W and the connector is still carrying nothing. The "
                    "code is fixed by how the supply and cable are built: "
                    "it states a capability, it does not measure one."
                ),
                standard=(
                    "SENSE0 and SENSE1 are sampled: ground/ground. In the "
                    "12V-2x6 table that is 600 W of sustained power and "
                    "375 W permitted at power-up. Open/ground is 450 and "
                    "225 W, ground/open 300 and 150 W, the pins shorted to "
                    "each other 150 and 100 W, and open/open is 0 W. The "
                    "limit in force becomes 375 W while the connector still "
                    "carries nothing, which is the whole idea: the ceiling "
                    "is known before the load exists. It is worth being "
                    "exact about what was learned. Two sideband wires were "
                    "found tied to ground. That is a declaration by the "
                    "supply, fixed in its design or in the plug of its "
                    "cable, about the total it can deliver here. It says "
                    "nothing about the condition of the six power contacts "
                    "today."
                ),
                technical=(
                    "Sample SENSE0/SENSE1 = GND/GND: 600 W sustained, 375 W "
                    "initial (Intel ATX 3.1 guide, Table 3-6, after PCIe "
                    "CEM 5.1). "
                    "Other codes: open/GND 450/225, GND/open 300/150, "
                    "shorted 150/100, open/open 0/0. Active limit 375 W; "
                    "connector current 0. Static strap, not a measurement; "
                    "duration illustrative."
                ),
                expert="Sense GND/GND: 600 W sustained, 375 W initial. Limit set at zero load. A strap, not a measurement.",
            ),
            list(_READ), read=True, limit_w=sense.initial_w, slot_w=4, connector_w=0,
            spent=(0, 0, 0, 4), elapsed=121,
        ),
        _state(
            4, "boot", "Boot — inside the lower power-up limit",
            L(
                novice=(
                    "The PC starts up. The card shows the first pictures on "
                    "the screen: the maker's logo, then the operating "
                    "system loading. This is light work. The card uses "
                    "about 40 watts, 10 through the slot and 30 through the "
                    "cable, and the six power pins of the plug light up in "
                    "the drawing for the first time. The ceiling during "
                    "start-up is 375 watts, so the card is using less than "
                    "a tenth of what it is allowed."
                ),
                plain=(
                    "Firmware and the operating system boot, with the card "
                    "driving the display. It draws about 40 W "
                    "(illustrative): 10 W from the slot and 30 W through "
                    "the connector, against a power-up limit of 375 W. The "
                    "30 W on the connector is 2.5 A in total, well under "
                    "half an amp per pin if the six pins share it evenly."
                ),
                standard=(
                    "Boot. The card runs its display output and little "
                    "else: about 40 W (illustrative), 10 W from the slot "
                    "and 30 W through the connector. The specification "
                    "gives every sense code two figures, one for power-up "
                    "and one for after software configuration, and until "
                    "the driver loads the lower one applies: 375 W here. "
                    "The connector's 30 W is 2.5 A, 0.42 A per pin on an "
                    "even share. Sustained above the limit: 0."
                ),
                technical=(
                    "POST and OS boot. Card ~40 W (illustrative): slot 10, "
                    "connector 30 (2.5 A, 0.42 A/pin even). Active limit = "
                    "initial 375 W; headroom 345 W; sustained above = 0."
                ),
                expert="Boot ~40 W: slot 10 + connector 30. Initial limit 375 W in force.",
            ),
            list(_CARRYING), read=True, limit_w=sense.initial_w, slot_w=10, connector_w=30,
            spent=(22, 6, 5, 7), elapsed=150, cycle_cost=2,
        ),
        _state(
            5, "idle", "Driver loaded — the full 600 W limit is in force",
            L(
                novice=(
                    "The desktop appears and the card's driver, the "
                    "software that runs it, has loaded. From now on the "
                    "full ceiling applies: 600 watts through the cable. The "
                    "card is not using it. Sitting at an idle desktop it "
                    "takes about 30 watts in all. The headroom, the gap "
                    "between what the cable is carrying and what it is "
                    "allowed to carry, is at its widest."
                ),
                plain=(
                    "The driver loads and configures the card, so the "
                    "sustained limit, 600 W, replaces the power-up limit. "
                    "At the idle desktop the card draws about 30 W "
                    "(illustrative), 8 W from the slot and 22 W through the "
                    "connector, leaving 578 W of headroom. The twin treats "
                    "the driver loading as the moment of software "
                    "configuration; Intel's guide to the specification "
                    "does not say which software that is."
                ),
                standard=(
                    "With the driver loaded the card is configured and the "
                    "sustained figure applies: 600 W on the connector. Idle "
                    "draw is about 30 W (illustrative), 8 W from the slot "
                    "and 22 W through the connector, so headroom is 578 W. "
                    "Taking the driver load as the specification's "
                    "software configuration is the twin's reading. Nothing "
                    "about idle distinguishes a 600 W cable from a 300 W "
                    "one; the sense code only starts to matter when the "
                    "card is asked to work."
                ),
                technical=(
                    "Driver up: active limit = sustained 600 W (the twin "
                    "equates driver load with software configuration). Idle "
                    "~30 W (illustrative): slot 8, connector 22 (1.83 A). "
                    "Headroom 578 W; sustained above = 0."
                ),
                expert="Driver up: 600 W limit in force. Idle ~30 W, headroom 578 W.",
            ),
            list(_CARRYING), read=True, limit_w=sense.sustained_w, slot_w=8, connector_w=22,
            spent=(14, 5, 4, 7), elapsed=180,
        ),
        _state(
            6, "ramp", "A game starts — the connector takes the load",
            L(
                novice=(
                    "A demanding game starts, and the card's power climbs "
                    "fast. Almost none of the extra comes through the slot. "
                    "Part-way up the card is using about 330 watts: 12 "
                    "from the slot and 318 through the one cable. Inside "
                    "the card, most of that goes to the graphics processor "
                    "itself, some to its memory, and some is lost as heat "
                    "in the circuits that convert 12 volts down to the "
                    "roughly 1 volt the processor runs on. The fans speed "
                    "up, because every watt that goes in comes out as "
                    "heat."
                ),
                plain=(
                    "A game loads the card. Mid-ramp it draws about 330 W "
                    "(illustrative): 12 W from the slot and 318 W through "
                    "the connector, which is 26.5 A, or 4.42 A per pin on "
                    "an even share. On the card, about 240 W reaches the "
                    "GPU, 30 W the memory and 20 W the fans and outputs, "
                    "and 40 W is lost in the voltage regulators that step "
                    "12 V down to the GPU's core voltage. The four figures "
                    "add up to the 330 W that came in."
                ),
                standard=(
                    "The load arrives. Mid-ramp the card is at about 330 W "
                    "(illustrative), and the split shows why this twin is "
                    "about one connector: the slot stays at 12 W while the "
                    "connector rises to 318 W, 26.5 A, 4.42 A per pin on an "
                    "even share. The same watts counted on the way out: "
                    "about 240 W in the GPU, 30 W in the GDDR7, 20 W in "
                    "fans and outputs and 40 W lost in the regulators "
                    "converting 12 V to about 1 V. Both sums are exact on "
                    "every step. Headroom 282 W, sustained draw above the "
                    "limit 0."
                ),
                technical=(
                    "Ramp ~330 W (illustrative): slot 12, connector 318 "
                    "(26.5 A; 4.42 A/pin even; margin 2.08 against 9.2 A). "
                    "Spent: GPU 240, GDDR7 30, regulator loss 40, rest 20. "
                    "Limit 600 W, headroom 282 W, sustained above = 0."
                ),
                expert="Ramp ~330 W: slot 12 + connector 318 (26.5 A). Headroom 282 W.",
            ),
            list(_LOADED), read=True, limit_w=sense.sustained_w, slot_w=12, connector_w=318,
            spent=(240, 30, 40, 20), elapsed=300,
        ),
        _state(
            7, "full", "Full power — 575 W, and the connector is under its limit",
            L(
                novice=(
                    "The card reaches its full rated power, 575 watts. The "
                    "slot gives 12 of them. The cable gives the other 563. "
                    "The ceiling the sense pins announced is 600, so the "
                    "card is 37 watts under it, and the counter of sustained "
                    "watts above the limit still reads zero. Suppose the cable "
                    "had been a 450 watt one instead. A card that ignored "
                    "the sense pins would be 113 watts over. Testers who "
                    "tried it with other makers' RTX 5090 cards found that "
                    "the card holds itself to 450 watts and runs a little "
                    "slower. Now look at the plug itself. Six pins are "
                    "sharing 563 watts. If they share evenly, each carries "
                    "about 7.8 amps, and each is rated for 9.2. That is "
                    "not much to spare."
                ),
                plain=(
                    "The card is at NVIDIA's rated 575 W: 12 W from the "
                    "slot (illustrative) and 563 W through the connector. "
                    "The limit in force is 600 W, so headroom is 37 W and "
                    "the counter of sustained excess reads 0. The "
                    "connector's 563 W is 46.92 A. "
                    "Shared evenly, that is 7.82 A on each of the six 12 V "
                    "pins against a 9.2 A rating, a margin of 1.18. For "
                    "contrast, the same 563 W against a 450 W sense code "
                    "would be 113 W over; ComputerBase's tests of two "
                    "partner RTX 5090 cards found the card capping itself "
                    "at 450 W in that case."
                ),
                standard=(
                    "Full power: 575 W, NVIDIA's total graphics power. Slot "
                    "12 W (illustrative), connector 563 W, limit 600 W, "
                    "headroom 37 W, sustained draw above the limit 0. The counter is a "
                    "subtraction, and the same subtraction against the "
                    "other sense codes is not zero: an RTX 5090 that "
                    "ignored a 450 W code would be 113 W over, and ComputerBase's "
                    "tests of two partner cards on three of four 8-pin "
                    "leads found the card capping itself at 450 W for "
                    "about 5 percent of performance. So much for "
                    "the total. The connector's 563 W is 46.92 A through "
                    "six pins rated 9.2 A each: 7.82 A per pin if the "
                    "sharing is even, a margin of 1.18, where the older "
                    "8-pin PCIe connector at its 150 W rating has a margin "
                    "of about 1.7 on the same guide's 7 A pins. Published measurements of the whole card "
                    "under load range from about 560 W to a little over "
                    "600 W; the twin plays NVIDIA's figure."
                ),
                technical=(
                    "Full: card 575 (TGP) = slot 12 (illustrative) + "
                    "connector 563; limit 600, headroom 37, sustained above = 0. "
                    "Counterfactual, sense ignored: 563 vs 450/300/150 W "
                    "gives +113/+263/+413. Measured (ComputerBase; Asus "
                    "Astral and Zotac Solid): 450 W cap on 3 x 8-pin. "
                    "Connector 46.92 A; 7.82 A/pin even vs 9.2 A, margin "
                    "1.18 (1.10 at the full 600 W). Spent: GPU 420, GDDR7 "
                    "45, regulator loss 75, rest 35. Reviews measure "
                    "~560 to ~615 W card averages and millisecond "
                    "excursions far higher; excursions are not modelled."
                ),
                expert="575 = slot 12 + connector 563; limit 600, sustained above 0. 46.92 A, 7.82 A/pin even, margin 1.18.",
            ),
            list(_LOADED), read=True, limit_w=sense.sustained_w,
            slot_w=full_slot, connector_w=full_conn,
            spent=(420, 45, 75, 35), elapsed=302,
        ),
        _state(
            8, "sustained", "Three hours in — the total is checked, the pins are not",
            L(
                novice=(
                    "Three hours later the game is still running and "
                    "nothing has changed: 563 watts through the cable, 37 "
                    "under the ceiling, zero sustained above it. This is the part of "
                    "the story to slow down for. The sense pins told the "
                    "card one thing, once, at the start: how much the cable "
                    "may carry in total. They cannot tell it how that total "
                    "is divided between the six power pins. The card built "
                    "to NVIDIA's own design joins the six pins together as "
                    "soon as they arrive and measures only the total. So if "
                    "one or two pins are making better contact than the "
                    "others, they carry most of the current and get hot, "
                    "the total looks perfectly normal, and no counter "
                    "moves. A German engineer, known as der8auer, measured "
                    "exactly that on one of these cards with a used cable: "
                    "more than 22 amps in two of the wires and about 2 "
                    "amps in the others. The lesson is practical. Push the "
                    "plug fully home, use a cable in good condition, and do "
                    "not bend it sharply at the plug."
                ),
                plain=(
                    "Three hours on, the ledger is unchanged: 575 W, 563 W "
                    "of it through the connector, 37 W of headroom, 0 W "
                    "of sustained draw above the limit. What the trace cannot show is how "
                    "that 46.92 A divides between the six 12 V pins. The "
                    "sense pins state a total and are read once. According "
                    "to the published board analyses, the Founders Edition "
                    "joins the six pins into one 12 V plane and measures "
                    "the current after the join, so it measures no pin "
                    "individually. An uneven share is therefore invisible "
                    "to it. der8auer measured over 22 A in two wires and "
                    "about 2 A in the rest on a Founders Edition with a "
                    "used cable, with one connector at 150 °C. The table "
                    "beside the counters works that pattern through: same "
                    "total, sustained counter still zero, two pins far "
                    "over 9.2 A."
                ),
                standard=(
                    "Three hours in, the load is what it was: 563 W on the "
                    "connector, 37 W under the limit, 0 sustained above. This is the "
                    "longest stage of the trace because it is where the "
                    "idea's cost is paid. The sense pins bound the total "
                    "and were read once, in the first second. For three "
                    "hours since, 46.92 A has crossed six contacts whose "
                    "even share is 7.82 A against a 9.2 A rating, and "
                    "evenness is assumed, not measured. The board analyses "
                    "published in 2025 (Buildzoid's, summarised by "
                    "Hackaday) describe the Founders Edition joining the "
                    "six 12 V pins into a single plane, with one shunt "
                    "resistor after the join (heise's account of the same "
                    "analysis), so the card's current measurement sees only "
                    "the sum. The 2022 "
                    "RTX 3090 Ti grouped the pins into three measured "
                    "pairs and balanced between them; that was dropped "
                    "from the RTX 4090 on. der8auer measured over 22 A in "
                    "two wires and about 2 A in the others on a Founders "
                    "Edition with a used cable, and 150 °C at the supply "
                    "end. In the sharing table that pattern leaves this "
                    "counter at zero. Some partner cards (the ASUS ROG "
                    "Astral is the reported example) add a shunt per pin "
                    "and can report the imbalance, though not correct it."
                ),
                technical=(
                    "Sustained ~3 h (illustrative): connector 563 W, "
                    "46.92 A, sustained above = 0 throughout. Sense is a static "
                    "strap on the total; per-pin share is unobserved on the "
                    "FE (six 12 V pins merged into one plane ahead of a "
                    "single shunt, per Buildzoid via Hackaday and heise). "
                    "3090 Ti: three shunted pin pairs, "
                    "balanced; dropped from the 4090. der8auer, FE + used "
                    "cable: >22 A on two wires, ~2 A on four, 150 °C at "
                    "the PSU-side connector. sharing[]: 1/1/11/11/11/11 "
                    "milliohm (illustrative) gives 19.85 A on two pins at "
                    "the same total. ASUS ROG Astral: per-pin shunts, "
                    "report only. Max dwell."
                ),
                expert="3 h at 563 W / 46.92 A, sustained above 0. Total bounded by a strap; per-pin share unobserved on the FE (0 of 6).",
            ),
            list(_LOADED), read=True, limit_w=sense.sustained_w,
            slot_w=full_slot, connector_w=full_conn,
            spent=(420, 45, 75, 35), elapsed=11102, cycle_cost=6,
        ),
        _state(
            9, "done", "The game ends — back to idle, the limit unchanged",
            L(
                novice=(
                    "The game closes and the card drops back to about 30 "
                    "watts. The fans slow. The ceiling is still 600 watts, "
                    "because the cable is the same cable. Averaged over any "
                    "second, the card never drew more through the cable "
                    "than the sense pins said it could. That promise was kept. The promise "
                    "nobody made is that the six pins shared the work "
                    "fairly, and on this card nothing checks."
                ),
                plain=(
                    "The load ends and the card returns to about 30 W "
                    "(illustrative). The sensed limit has been 600 W since "
                    "it was read, the connector never carried more than "
                    "563 W sustained, and the counter never left zero. The smallest "
                    "headroom of the run was 37 W. The number of pins "
                    "measured individually was also zero throughout."
                ),
                standard=(
                    "Back to idle draw, about 30 W (illustrative). Across "
                    "the trace the card's power was always slot plus "
                    "connector, the connector's sustained draw never exceeded "
                    "the limit in force, headroom never fell below 37 W, and the limit "
                    "was known before the first connector watt. Those are "
                    "the things the sense pins guarantee. The even share "
                    "between pins that the 9.2 A rating relies on was "
                    "never measured, because this card has nothing to "
                    "measure it with."
                ),
                technical=(
                    "Done: ~30 W (illustrative). Trace-wide: card = slot + "
                    "connector, sustained above = 0, min headroom 37 W, limit read at "
                    "zero connector current. pinsMonitoredIndividually = 0 "
                    "on all steps."
                ),
                expert="Idle again. Sustained above 0 throughout, min headroom 37 W; per-pin share never observed.",
            ),
            list(_CARRYING), read=True, limit_w=sense.sustained_w, slot_w=8, connector_w=22,
            spent=(14, 5, 4, 7), elapsed=11120,
        ),
    ]
