"""Pure decision engine for the PowerEdge T360.

``simulate()`` returns a deterministic trace of one small office choosing what
goes in a one-socket tower: the quietest build, more memory and drives, a
bigger build without a GPU, the same with an NVIDIA A2, the card with its
power capped, and a supply the office socket cannot feed. No FastAPI, no IO,
no timers, no randomness; the frontend owns the clock.

The one idea: in a tower, one card can choose the room. The hero counter
``rooms_ruled_out`` is the number of Dell's acoustical categories the build
can no longer live in: its category minus one.

Sources. Figures are from the Dell PowerEdge T360 Technical Guide, Rev. A03,
April 2024, read from a mirrored copy on 2026-12-11: the category limits
(Tables 19 to 23), the tested configurations and their acoustics (Tables 24
to 26), the supplies (Tables 17, 18, 36), the slots and card priority (Tables
2 and 15) and the thermal restrictions (Table 46 and the list under it). One
build, "Volume Plus", is not in Rev. A03; its figures are carried from the
DCI-197 record of Rev. A06, which was not re-read, and are marked so. Placing
a build in a category is arithmetic on Dell's two tables, except for the GPU
build, where Dell states the category itself (Table 26).

The 12 A continuous limit of a 15 A circuit is North American wiring
practice, not a Dell figure.

Table 25 prints K v, 0.4 B, beside every sound figure. What it means is read
from ISO 9296:2017, 3.3.6 (publisher's sample pages) and ECMA-109, 11th
edition, both read 2026-12-12: a statistical adder for verification, added to
the mean only, and not an uncertainty.
https://cdn.standards.iteh.ai/samples/32303/8ea201c50df44f6fb43136fc6ab198ff/ISO-9296-2017.pdf
https://ecma-international.org/wp-content/uploads/ECMA-109_11th_edition_june_2025.pdf
"""

from __future__ import annotations

from twinkit.acoustic_categories import (
    CATEGORY_LIMITS,
    ModeMargin,
    Margins,
    category_for_pair,
    margins,
    upper_limit_category,
)
from twinkit.restrictions import build_verdict

from .leveling import L
from .matrix import MATRIX
from .models import BuildRow, CategoryLimit, ModeMarginRow, SupplyRow, TowerState

# --- the categories, the shared copy ----------------------------------------

_MEANINGS = {
    1: "On a desk, around a seated person's head height.",
    2: "On the floor next to a person's feet; must not get in the way of thought or a phone call.",
    3: "Labs, schools, open offices, ventilated closets; near nobody in particular.",
    4: "An attended room of equipment where people may need raised voices.",
    5: "A room people enter only to deploy or service; hearing protection may be expected.",
}

CATEGORIES: list[CategoryLimit] = [
    CategoryLimit(**limit._asdict(), meaning=_MEANINGS[limit.category]) for limit in CATEGORY_LIMITS
]
CATEGORY_NAMES = {c.category: c.name for c in CATEGORY_LIMITS}


def rooms_ruled_out(category: int) -> int:
    """How many categories are quieter than the build's own."""
    return max(category - 1, 0)


def power_ratio(bels_a: float, bels_b: float) -> float:
    """How many times more sound power ``bels_a`` is than ``bels_b``."""
    return 10 ** (bels_a - bels_b)


# --- Dell's builds (Tables 24 to 26) -----------------------------------------

GPU_WATTS = 60
#: Dell: power capping limits the GPU's performance by up to this share.
CAP_PERFORMANCE_UP_TO_PERCENT = 20

_A03 = "Tables 24 and 25, Rev. A03"

# id: (name, processor, memory, drives, supply, cards, idle B, operating B,
#      idle dB(A), operating dB(A), max load at 35 °C B, basis)
_BUILDS: dict[str, tuple] = {
    "quietest": ("Quietest", "Xeon E-2400, 65 W", "1 x 16 GB", "1 x 2 TB 3.5-inch SATA", "450 W", "PERC H355",
                 3.6, 3.8, 24, 27, 7.1, _A03),
    "entry": ("Entry", "Xeon E-2400, 65 W", "1 x 16 GB", "1 x 2 TB 3.5-inch SATA", "450 W", "PERC H355",
              3.6, 3.8, 24, 27, 7.1, _A03),
    "volume": ("Volume", "Xeon E-2400, 65 W", "2 x 16 GB", "2 x 2 TB 3.5-inch SATA", "600 W", "PERC H355",
               3.8, 3.8, 27, 28, 7.2, _A03),
    "volume-plus": ("Volume Plus", "not read", "not read", "not read", "not read", "not read",
                    4.7, 4.8, None, None, None, "Rev. A06 as recorded by DCI-197; not re-read"),
    "max-storage": ("Feature Rich Max Storage", "Xeon E-2400, 95 W", "4 x 32 GB", "8 x 600 GB 2.5-inch SAS", "600 W",
                    "PERC H755, 2 x 1 GbE", 3.5, 4.7, 28, 37, 7.2, _A03),
    "gpu": ("Feature Rich with GPU", "Xeon E-2400, 95 W", "4 x 32 GB", "4 x 2 TB 3.5-inch SATA", "600 W",
            "PERC H755, 2 x 1 GbE, NVIDIA A2 60 W", 5.4, 7.5, 41, 63, 7.5, _A03),
    # Table 26 gives the capped figure for operating only; idle is taken to
    # be unchanged, and no sound pressure is published for it.
    "gpu-capped": ("Feature Rich with GPU, power-capped", "Xeon E-2400, 95 W", "4 x 32 GB", "4 x 2 TB 3.5-inch SATA",
                   "600 W", "PERC H755, 2 x 1 GbE, NVIDIA A2 60 W", 5.4, 5.9, 41, None, None,
                   "Table 26, Rev. A03; idle taken as unchanged"),
}


# --- K v, the adder printed beside each figure (Table 25) --------------------

KV_BELS = 0.4

_KV_PRINTED = "K v 0.4 B as printed in Table 25"
_KV_ASSUMED = (
    "Table 26 prints no K v for the 5.9 B capped figure; 0.4 B is assumed, "
    "as Table 25 prints for every build"
)
_KV_UNREAD = "no K v read for this build, so no upper limit is drawn"


def _kv(build: str) -> tuple[float | None, str]:
    if build == "volume-plus":
        return None, _KV_UNREAD
    if build == "gpu-capped":
        return KV_BELS, _KV_ASSUMED
    return KV_BELS, _KV_PRINTED


def margin_note(category: int, upper: int | None, m: Margins) -> str:
    """The chart's label for one build."""
    if upper is None:
        return "no K v read, so no upper limit is drawn"
    if upper > len(CATEGORY_LIMITS):
        return f"could be louder than category {len(CATEGORY_LIMITS)} allows on a given unit"
    if upper > category:
        return f"could read as category {upper} on a given unit"
    over = m.operating.over_quieter
    if over is not None and 0 < over <= KV_BELS:
        return (
            f"{over:g} B over category {category - 1}'s operating line; "
            f"its upper limit is still category {category}"
        )
    if m.near:
        return f"near a line; its upper limit is still category {category}"
    return f"clear of the lines; its upper limit is still category {category}"


MARGIN_CAPTION = L(
    novice=(
        "Each dot is the sound figure Dell publishes for a build: an average over many machines. "
        "Each upright line is the loudest a machine may be and still count as that kind of room. "
        "The short tail runs from the dot to a higher figure that nearly all machines (93.5 in "
        "100) are expected to stay under. It only points to the louder side. So a dot just left of "
        "a line can have a tail that crosses it. The counter of rooms ruled out still uses the dot."
    ),
    standard=(
        "Dots are Dell's declared mean sound power. Each whisker adds K v, 0.4 B, to reach the "
        "statistical upper limit of ISO 9296: 93.5% of units are expected to lie below it. K v is "
        "not an uncertainty and is never subtracted. The five ticks in each panel are that mode's "
        "category ceilings. Category and rooms ruled out are still read from the declared mean."
    ),
    expert=(
        "Dot: L WA,m. Whisker: to L WA,c = L WA,m + K v (ISO 9296:2017, 3.2.8, 3.3.6), one-sided. "
        "Ticks: category ceilings per mode. Verdicts use the mean."
    ),
)


def _margin_row(m: ModeMargin) -> ModeMarginRow:
    return ModeMarginRow(under_ceiling=m.under_ceiling, over_quieter=m.over_quieter)


def build_rows() -> list[BuildRow]:
    rows = []
    for bid, (name, cpu, mem, drives, supply, cards, idle, op, idle_dba, op_dba, hot, basis) in _BUILDS.items():
        category = category_for_pair(idle, op)
        kv, kv_basis = _kv(bid)
        upper = None if kv is None else upper_limit_category(idle, op, kv)
        m = margins(idle, op, KV_BELS)
        rows.append(
            BuildRow(
                id=bid, name=name, processor=cpu, memory=mem, drives=drives, supply=supply,
                cards=cards, idle_bels=idle, operating_bels=op, idle_dba=idle_dba,
                operating_dba=op_dba, hot_max_bels=hot, category=category,
                rooms_ruled_out=rooms_ruled_out(category), basis=basis,
                idle_margin=_margin_row(m.idle), operating_margin=_margin_row(m.operating),
                near=m.near, idle_kv_bels=kv, operating_kv_bels=kv, kv_basis=kv_basis,
                upper_category=upper, margin_note=margin_note(category, upper, m),
            )
        )
    return rows


# --- Dell's AC supplies (Tables 17, 18 and 36) -------------------------------

OFFICE_VOLTS = 120
CONTINUOUS_AMPS = 12.0

# name: (efficiency, mount, high-line W, low-line W or None, max input A or None)
_SUPPLIES: dict[str, tuple] = {
    "450 W": ("Platinum", "cabled, not redundant", 450, 450, 6.5),
    "600 W": ("Platinum", "hot-swap, 1+1", 600, 600, 7.1),
    "700 W": ("Titanium", "hot-swap, 1+1", 700, None, None),
}


def supply_at_outlet(name: str, volts: int = OFFICE_VOLTS) -> tuple[bool, str]:
    """Can this supply run from a socket of this voltage?"""
    _, _, _, low, amps = _SUPPLIES[name]
    if volts >= 200:
        return True, "Runs at 200-240 V."
    if low is None:
        return False, f"The {name} Titanium supply has no 100-120 V rating."
    return True, f"Gives its full {low} W at {volts} V; up to {amps:g} A."


def supply_rows() -> list[SupplyRow]:
    rows = []
    for name, (eff, mount, high, low, amps) in _SUPPLIES.items():
        ok, reason = supply_at_outlet(name)
        rows.append(
            SupplyRow(
                name=name, efficiency=eff, mount=mount, high_line_watts=high,
                low_line_watts=low, max_input_amps=amps, office_outlet=ok, reason=reason,
            )
        )
    return rows


# --- the card ----------------------------------------------------------------

def card_verdict(env_class: str) -> str:
    """What the shared matrix says about the A2 in one ASHRAE class."""
    return build_verdict(MATRIX, ["gpu-a2"], env_class).verdict


def card_needs_fan() -> bool:
    return build_verdict(MATRIX, ["gpu-a2"], "A2").verdict == "fan:HPR PCI"


CONFLICTS: list[str] = [
    L(standard="Feature Rich Max Storage idles at 3.5 bels, quieter than the build Dell calls Quietest, at 3.6. Both are as printed."),
    L(standard="The category limits and the acoustic figures are both read from Rev. A03. A later revision, A06, was recorded as carrying no limits and as adding a Volume Plus build; A06 was not re-read here, and its row is marked."),
    L(standard="Rev. A03 lists Xeon E-2400 and Pentium G7400 processors. A later Xeon 6300 naming was reported from Rev. A06 and is not confirmed here."),
    L(standard="Fans: Rev. A03's comparison table says up to two cabled fans, so neither is drawn as hot-swap."),
    L(standard="Table 46's note asks for the card fan and shroud 'if BOSS or A2 GPU or a PCIe card >25 W and Broadcom 10 G NIC is installed'; how the last clause binds is ambiguous. For the A2 it is not."),
    L(standard="Sound figures are declared means, measured at 25 °C, with K v of 0.4 bels printed beside each. ISO 9296 calls K v a statistical adder for verification, not an uncertainty: it is added to the mean, never subtracted. At 35 °C and maximum loading Dell prints 7.1 to 7.5 bels for every build, which the two-mode category rule does not look at."),
]


# --- the trace ---------------------------------------------------------------

_PSU = ["psu-1", "psu-2"]
_AIR = ["room-intake", "room-exhaust"]
_DIMMS = ["dimm-1", "dimm-2", "dimm-3", "dimm-4"]
_BASE = ["wall-outlet", "idrac", "cpu", "fan-system", "drive-bay", "lom", *_AIR]


def _state(
    *,
    build: str,
    supply: str,
    count: int,
    volts: int = OFFICE_VOLTS,
    running: bool = True,
    card: bool = False,
    capped: bool = False,
    **fields,
) -> TowerState:
    name, *_rest = _BUILDS[build]
    idle, op, op_dba = _BUILDS[build][6], _BUILDS[build][7], _BUILDS[build][9]
    category = category_for_pair(idle, op) if running else 0
    amps = _SUPPLIES[supply][4] if volts else 0.0
    return TowerState(
        build_id=build,
        build_name=name,
        acoustic_category=category,
        rooms_ruled_out=rooms_ruled_out(category),
        ruled_out_rooms=[CATEGORY_NAMES[c] for c in range(1, category)],
        idle_bels=idle if running else None,
        operating_bels=op if running else None,
        operating_dba=op_dba if running else None,
        supply=f"{supply} {_SUPPLIES[supply][0]}",
        supply_count=count,
        wall_volts=volts,
        supply_max_amps=amps,
        socket_headroom_amps=round(CONTINUOUS_AMPS - amps, 2),
        card_watts=GPU_WATTS if card else 0,
        card_fan_fitted=card and card_needs_fan(),
        power_capped=capped,
        **fields,
    )


def simulate() -> list[TowerState]:
    """The office's decision, as pure data."""
    ratio_card = round(power_ratio(_BUILDS["gpu"][7], _BUILDS["max-storage"][7]))
    ratio_cap = round(power_ratio(_BUILDS["gpu"][7], _BUILDS["gpu-capped"][7]))
    ok_700, why_700 = supply_at_outlet("700 W")
    assert not ok_700
    return [
        _state(
            step=0, phase="unbox", build="quietest", supply="450 W", count=1, volts=0, running=False,
            label="On a desk, unplugged: the quietest build",
            description=L(
                novice=(
                    "This is a small server, a computer that serves a whole office, built as a "
                    "tower that can stand on a desk or the floor. It is seen from the side with "
                    "the front on the left. On the right, outside the case, is the ordinary wall "
                    "socket it will use. It has one processor, one memory module, one drive and "
                    "one power supply. Nothing is plugged in, so it makes no noise and no kind of "
                    "room is ruled out yet: the counter reads zero."
                ),
                standard=(
                    "The T360 sits on a desk in Dell's quietest tested build: a 65 W Xeon E-2400, "
                    "one 16 GB module, one 2 TB drive and the 450 W cabled supply. It is a "
                    "one-socket tower, 382.5 mm tall and 175 mm wide. The drawing includes the "
                    "building, as it does for every tower: room air at both ends and one 120 V "
                    "socket. Unplugged, so rooms ruled out is zero."
                ),
                expert="Quietest config (Table 24): 65 W, 1 x 16 GB, 1 x HDD, 450 W cabled. No AC. roomsRuledOut 0.",
            ),
            active_regions=[],
            tables=["Table 24", "Table 31"],
        ),
        _state(
            step=1, phase="quiet", build="quietest", supply="450 W", count=1,
            label="Running: 3.6 bels idle, 3.8 working, category 1",
            description=L(
                novice=(
                    "Switched on, it is very quiet: 3.6 bels doing nothing and 3.8 working. A bel "
                    "is a measure of how much sound a machine gives off, and one bel more means "
                    "ten times as much. Dell sorts places into five kinds, from a desk beside a "
                    "person to a server room nobody sits in. This build is allowed in all five, "
                    "including the first, on the desk. Rooms ruled out: zero."
                ),
                standard=(
                    "Dell's figures for this build are 3.6 bels idle and 3.8 operating, inside "
                    "category 1's limits of 4.7 and 5.0: a table-top office machine. The 450 W "
                    "supply draws at most 6.5 A, well inside the 12 A a 15 A circuit carries "
                    "continuously. Rooms ruled out: zero."
                ),
                expert="3.6/3.8 B vs cat 1 4.7/5.0. 450 W: 6.5 A max. roomsRuledOut 0.",
            ),
            active_regions=[*_BASE, "psu-1", "dimm-1", "slot-1"],
            tables=["Table 25", "Table 19", "Table 17"],
        ),
        _state(
            step=2, phase="volume", build="volume", supply="600 W", count=2,
            label="The volume build: two hot-swap supplies, still category 1",
            description=L(
                novice=(
                    "The office adds a second memory module and a second drive, and swaps the one "
                    "power supply for two that can be changed while the machine runs, so a failed "
                    "one does not stop the office. It is barely louder: 3.8 bels. Still fine on a "
                    "desk, and no room is ruled out."
                ),
                standard=(
                    "Two 16 GB modules, two drives and two 600 W Platinum supplies in 1+1. 3.8 "
                    "bels idle and operating: category 1. A 600 W supply takes up to 7.1 A at low "
                    "line and gives its full 600 W there. Redundancy costs almost nothing in sound."
                ),
                expert="Volume: 3.8/3.8 B, cat 1. 2 x 600 W 1+1, 7.1 A max at low line.",
            ),
            active_regions=[*_BASE, *_PSU, "dimm-1", "dimm-2", "slot-1"],
            tables=["Table 24", "Table 25", "Table 36"],
        ),
        _state(
            step=3, phase="storage", build="max-storage", supply="600 W", count=2,
            label="Full memory, eight drives, a 95 W processor: still category 1",
            description=L(
                novice=(
                    "Now the machine is filled up: the fastest processor, all four memory slots, "
                    "eight drives and a better drive controller. You would expect a racket. It "
                    "makes 3.5 bels doing nothing and 4.7 working. That is still the quietest "
                    "class, the one for a desk."
                ),
                standard=(
                    "A 95 W processor, four 32 GB modules, eight 2.5-inch SAS drives, a PERC H755 "
                    "and a two-port network card: 3.5 bels idle, 4.7 operating, still category 1. "
                    "Table 46 gives a 95 W part a high-performance heat sink with the standard fan. "
                    "Size alone has not moved the room."
                ),
                expert="Max storage: 3.5/4.7 B, cat 1. 95 W: HPR heat sink, STD fan (Table 46).",
            ),
            active_regions=[*_BASE, *_PSU, *_DIMMS, "slot-1", "slot-4"],
            tables=["Table 24", "Table 25", "Table 46"],
        ),
        _state(
            step=4, phase="card", build="gpu", supply="600 W", count=2, card=True, cycle_cost=6,
            label="One 60 W card: 7.5 bels, category 5",
            description=L(
                novice=(
                    "The office adds one small graphics card, an NVIDIA A2, to run video analysis. "
                    "It takes only 60 watts, less than the processor. It also needs its own fan and "
                    "a plastic duct. Working, the machine now gives off 7.5 bels. That is the class "
                    "for a server room nobody sits in. Four of the five kinds of place are now "
                    "ruled out. Compared with the full build without the card, that is about "
                    f"{ratio_card} times as much sound."
                ),
                standard=(
                    "An NVIDIA A2, 60 W and single width, goes into slot 2, and with it the HPR PCI "
                    "fan and PCIe shroud Table 46 requires. Operating sound goes to 7.5 bels and 63 "
                    "dB(A), and idle to 5.4: category 5, unattended data center, which Dell states "
                    "itself. Rooms ruled out: four. Against the build one step back, with the same "
                    "processor, memory, controller and network card (the drives differ), 7.5 versus "
                    f"4.7 bels is about {ratio_card} times the sound power."
                ),
                expert=f"A2 in slot 2, HPR PCI fan + shroud: 5.4/7.5 B, 63 dB(A), cat 5 (Table 26). {ratio_card}x vs max storage (drives differ).",
            ),
            active_regions=[*_BASE, *_PSU, *_DIMMS, "slot-1", "slot-2", "slot-4", "fan-card"],
            tables=["Table 15", "Table 25", "Table 26", "Table 46"],
        ),
        _state(
            step=5, phase="cap", build="gpu-capped", supply="600 W", count=2, card=True, capped=True,
            label="Capping the card: 5.9 bels, category 4",
            description=L(
                novice=(
                    "Dell offers a setting that holds the card back. It may then do up to a fifth "
                    "less work. The noise falls to 5.9 bels, about "
                    f"{ratio_cap} times less sound. That buys back one kind of room. It is still "
                    "not an office machine: three of the five kinds of place remain ruled out."
                ),
                standard=(
                    "With power capping, which Dell says limits GPU performance by up to 20%, the "
                    "build operates at 5.9 bels and Dell calls it category 4, attended data center. "
                    f"That is 1.6 bels, about {ratio_cap} times less sound power, and one room back. "
                    "Rooms ruled out: three. 'Up to 20%' is a ceiling on the loss, not a measured "
                    "one, and the twin computes no slowdown from it."
                ),
                expert=f"Capped: 5.9 B, cat 4 (Table 26), {ratio_cap}x less than uncapped; perf limited by up to 20%.",
            ),
            active_regions=[*_BASE, *_PSU, *_DIMMS, "slot-1", "slot-2", "slot-4", "fan-card"],
            tables=["Table 26"],
        ),
        _state(
            step=6, phase="supply", build="gpu-capped", supply="600 W", count=2, card=True, capped=True,
            label="The 700 W supply is refused at a 120 V socket",
            description=L(
                novice=(
                    "Someone suggests the biggest power supply, 700 watts, to be safe with the new "
                    "card. It will not work here: that supply only runs from the higher voltage, "
                    "200 volts or more, and the office socket gives 120. The office keeps the two "
                    "600 watt supplies."
                ),
                standard=(
                    f"A request for 700 W Titanium supplies is refused. {why_700} Dell's ratings "
                    "table prints it as not available at low line. A 120 V office build is 450 W or "
                    "600 W, and the pair of 600 W stays."
                ),
                expert="700 W Titanium: no low-line rating (Tables 17, 36). Refused at 120 V.",
            ),
            active_regions=["wall-outlet", *_PSU],
            refused=why_700,
            tables=["Table 17", "Table 36"],
        ),
        _state(
            step=7, phase="decide", build="max-storage", supply="600 W", count=2,
            label="The card goes to another room: the office keeps category 1",
            description=L(
                novice=(
                    "The office takes the card out and leaves the rest. The server is again quiet "
                    "enough for a desk, and no room is ruled out. The video work needs a machine "
                    "somewhere nobody sits. In a tower, one card chose the room. One warning: these "
                    "quiet figures are for a cool room. In a very hot room, working flat out, every "
                    "version of this server is much louder."
                ),
                standard=(
                    "Without the card the same chassis is category 1 again: 3.5 idle, 4.7 "
                    "operating, rooms ruled out zero. The GPU work goes to a room nobody sits in. "
                    "These categories are from idle and operating figures at room temperature; at "
                    "35 °C and maximum loading Table 25 prints 7.1 bels or more for every build. "
                    "Under ASHRAE A3 or A4 the A2 is not supported at all."
                ),
                expert="Card out: cat 1. At 35 °C max load every config is 7.1+ B (Table 25). A2 unsupported under A3/A4.",
            ),
            active_regions=[*_BASE, *_PSU, *_DIMMS, "slot-1", "slot-4"],
            tables=["Table 25", "Thermal air restrictions"],
        ),
    ]
