"""Dell Pro Precision 7 T1 (PW7T1260), the T2's 15-litre sibling (DCI-297).

Pure (AST-checked like the engine). ``GET /api/t1`` serves it; the power
trace, the fit matrix and every other answer of this twin are untouched.

The T1 takes the same Core Ultra 200S processors as the T2 on much smaller
supplies, 260 W Bronze or 360 W Platinum, so the T2's ledger
(DC = CPU + GPU + rest) bites on ordinary builds, and the supply limits the
processor's turbo as well as the card:

    allowance = rating - card - rest        what is left for the processor
    held      = max(0, turbo - allowance)   turbo watts the supply cannot pay
    refused   = allowance < base            not even base power fits

By default the ledger only reports ``held``: the processor is counted at its
full turbo and the build shows the watts over the rating. ``enforce=True`` is
the opt-in: the processor is clamped to the allowance, never below its base
power. That clamp is this twin's rule. Dell does not publish how the T1's
firmware sets the turbo limit on either supply, and the twin claims no clock.

What was read on 2026-12-26: dell.com's US product page (15 L, size, weight,
slots, the listed builds and their 65 W processors; the page lists no power
supply) and NVIDIA's pages for the five cards' maximum power. Not re-read:
the two supplies (Dell's support pages answered 403; the figures are the
catalog item's reading of a reseller's copy of Dell's data sheet) and Intel's
182 W for the Core Ultra 9 285 (intel.com answered 403; the figure is the one
this twin's ``CPUS`` already carries).
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit import eightyplus as ep

from .engine import CPUS, GPUS, PSUS, REST_ALLOWANCE_W
from .leveling import L
from .models import T1Cell, T1Comparison, T1Efficiency, T1Fact, T1Preset, T1Response, T1Row

DELL_T1_URL = "https://www.dell.com/en-us/shop/desktop-computers/spd/dellproprecision7t1pw7t1260"
NVIDIA_PRO_4000_URL = "https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-4000/"
NVIDIA_PRO_2000_URL = "https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-2000/"
NVIDIA_2000_ADA_URL = "https://www.nvidia.com/en-us/products/workstations/rtx-2000/"
NVIDIA_A1000_URL = "https://www.nvidia.com/en-us/products/workstations/rtx-a1000/"
NVIDIA_A400_URL = "https://www.nvidia.com/en-us/products/workstations/rtx-a400/"

_DELL = "dell.com US product page, read 2026-12-26"
_SHEET = (
    "quoted, not re-read: a reseller's copy of Dell's data sheet, read "
    "2026-12-14; dell.com's product page lists no supply"
)
_INTEL = (
    "Intel's figure as this twin's processor table carries it; quoted, not "
    "re-read for this panel"
)
_NVIDIA = "nvidia.com product page, 'Max Power Consumption', read 2026-12-26"
_REST = "estimate: this twin's allowance for a 32-litre tower"
_REST_LOW = "estimate: a lower figure for a 15-litre box with fewer bays"


class Supply(NamedTuple):
    id: str
    name: str
    rating_w: int
    grade: str


class Card(NamedTuple):
    id: str
    name: str
    watts: int
    url: str
    coming_soon: bool


SUPPLIES: tuple[Supply, ...] = (
    Supply("t1-psu-260", "260 W Bronze", 260, "bronze"),
    Supply("t1-psu-360", "360 W Platinum", 360, "platinum"),
)
SUPPLY = {s.id: s for s in SUPPLIES}

#: The cards the reseller's sheet lists, with NVIDIA's maximum power as read
#: on 2026-12-26. The two Blackwell cards were "coming soon" on that sheet;
#: both are also T2 cards, so their watts come from the T2's own table.
CARDS: tuple[Card, ...] = (
    Card("none", "No card (Intel graphics)", 0, "", False),
    Card("rtx-a400", "RTX A400", 50, NVIDIA_A400_URL, False),
    Card("rtx-a1000", "RTX A1000", 50, NVIDIA_A1000_URL, False),
    Card("rtx-2000-ada", "RTX 2000 Ada", 70, NVIDIA_2000_ADA_URL, False),
    Card("rtx-pro-2000", "RTX PRO 2000 Blackwell", GPUS["rtx-pro-2000"].board_w, NVIDIA_PRO_2000_URL, True),
    Card("rtx-pro-4000", "RTX PRO 4000 Blackwell", GPUS["rtx-pro-4000"].board_w, NVIDIA_PRO_4000_URL, True),
)
CARD = {c.id: c for c in CARDS}

#: The ledger's "rest of the machine": this twin's 90 W and a lower 50 W.
RESTS_W: tuple[int, ...] = (REST_ALLOWANCE_W, 50)

#: The allowance table's processor: the T1's fastest, the Core Ultra 9 285.
TABLE_CPU = CPUS["ultra9-285"]

#: The Bronze-against-Platinum comparison (estimates from the programme's
#: minimums, not Dell's measured curves).
COMPARE_DC_W = 150
COMPARE_HOURS = 2000


# --- the ledger ------------------------------------------------------------------


def cpu_allowance_w(rating_w: int, card_w: int, rest_w: int) -> int:
    """What the supply's rating leaves the processor once the card and the
    rest of the machine are paid for."""
    return rating_w - card_w - rest_w


def turbo_held_w(allowance_w: int, turbo_w: int) -> int:
    """Turbo watts the allowance does not cover."""
    return max(0, turbo_w - allowance_w)


def refused(allowance_w: int, base_w: int) -> bool:
    """Not even the processor's base power fits."""
    return allowance_w < base_w


def cpu_peak_w(allowance_w: int, base_w: int, turbo_w: int, enforce: bool) -> int:
    """The processor's peak in the ledger. Reported (default): its full turbo.
    Enforced (opt-in, this twin's rule): clamped to the allowance, and never
    below base power, so a refused build stays over its rating."""
    if not enforce:
        return turbo_w
    return max(base_w, min(turbo_w, allowance_w))


def cell(rating_w: int, card_w: int, rest_w: int, base_w: int, turbo_w: int,
         enforce: bool) -> T1Cell:
    a = cpu_allowance_w(rating_w, card_w, rest_w)
    cpu = cpu_peak_w(a, base_w, turbo_w, enforce)
    dc = cpu + card_w + rest_w
    return T1Cell(
        rest_watts=rest_w, allowance_watts=a,
        turbo_held_watts=turbo_held_w(a, turbo_w), refused=refused(a, base_w),
        cpu_peak_watts=cpu, dc_watts=dc,
        headroom_watts=rating_w - dc, over_budget_watts=max(0, dc - rating_w),
    )


def rows(enforce: bool) -> list[T1Row]:
    cpu = TABLE_CPU
    out = []
    for s in SUPPLIES:
        for c in CARDS:
            out.append(T1Row(
                supply_id=s.id, supply_name=s.name, rating_watts=s.rating_w,
                card_id=c.id, card_name=c.name, card_watts=c.watts,
                coming_soon=c.coming_soon,
                cells=[cell(s.rating_w, c.watts, r, cpu.base_w, cpu.turbo_w, enforce)
                       for r in RESTS_W],
            ))
    return out


# --- efficiency ------------------------------------------------------------------


def supply_efficiency(grade: str, load_fraction: float) -> float | None:
    """80 PLUS minimum at 115 V internal, straight lines between 20, 50 and
    100 %; None below 20 %, where nothing is certified."""
    pts = sorted(ep.certified(grade, "115v-internal").items())
    if load_fraction < pts[0][0]:
        return None
    return ep.interpolate(pts, load_fraction)


def wall_w(supply_id: str, dc_w: float) -> float | None:
    s = SUPPLY[supply_id]
    eta = supply_efficiency(s.grade, dc_w / s.rating_w)
    return None if eta is None else dc_w / eta


def efficiency_comparison(dc_w: int = COMPARE_DC_W, hours: int = COMPARE_HOURS) -> T1Efficiency:
    plat, bronze = SUPPLY["t1-psu-360"], SUPPLY["t1-psu-260"]
    pw, bw = wall_w(plat.id, dc_w), wall_w(bronze.id, dc_w)
    return T1Efficiency(
        dc_watts=dc_w,
        platinum_load_percent=round(100 * dc_w / plat.rating_w, 1),
        platinum_efficiency_percent=round(100 * dc_w / pw, 1),
        platinum_wall_watts=round(pw, 1),
        bronze_load_percent=round(100 * dc_w / bronze.rating_w, 1),
        bronze_efficiency_percent=round(100 * dc_w / bw, 1),
        bronze_wall_watts=round(bw, 1),
        difference_watts=round(bw - pw, 1),
        hours_per_year=hours,
        kwh_per_year=round((bw - pw) * hours / 1000, 1),
    )


# --- presets ---------------------------------------------------------------------

#: Dell lists the T1 with the Core Ultra 7 265 at 65 W; its maximum turbo was
#: not read, so the ledger stops at the allowance for a build that uses it.
_NO_TURBO = {"ultra7-265": ("Core Ultra 7 265", 65)}

_PRESETS = (
    ("t1-office", "Office", "t1-psu-260", "ultra5-245", "none"),
    ("t1-cad", "CAD", "t1-psu-360", "ultra7-265", "rtx-a1000"),
    ("t1-ai-max", "Largest card", "t1-psu-360", "ultra9-285", "rtx-pro-4000"),
)


def presets(enforce: bool) -> list[T1Preset]:
    out = []
    for pid, name, sid, cid, gid in _PRESETS:
        s, g = SUPPLY[sid], CARD[gid]
        if cid in _NO_TURBO:
            cpu_name, base, turbo = *_NO_TURBO[cid], None
        else:
            cpu_name, base, turbo = CPUS[cid].name, CPUS[cid].base_w, CPUS[cid].turbo_w
        out.append(T1Preset(
            id=pid, name=name, supply_name=s.name, cpu_name=cpu_name,
            cpu_base_watts=base, cpu_turbo_watts=turbo, card_name=g.name,
            allowance_watts=cpu_allowance_w(s.rating_w, g.watts, REST_ALLOWANCE_W),
            cell=None if turbo is None else cell(
                s.rating_w, g.watts, REST_ALLOWANCE_W, base, turbo, enforce),
        ))
    return out


def comparison(enforce: bool) -> T1Comparison:
    """The largest-card build on the T2's 500 W supply, same chip and card."""
    p, c, g = PSUS["psu-500"], TABLE_CPU, CARD["rtx-pro-4000"]
    return T1Comparison(
        machine="Pro Max Tower T2", supply_name=p.name, rating_watts=p.rating_w,
        cpu_name=c.name, card_name=g.name,
        cell=cell(p.rating_w, g.watts, REST_ALLOWANCE_W, c.base_w, c.turbo_w, enforce),
    )


# --- facts and prose ---------------------------------------------------------------

FACTS: list[T1Fact] = [
    T1Fact(label="Size", value="15 L tower, 324.30 x 154.00 x 293.00 mm", source=_DELL, url=DELL_T1_URL),
    T1Fact(label="Weight", value="4.61 to 7.56 kg", source=_DELL, url=DELL_T1_URL),
    T1Fact(label="Graphics slot", value="1 full-height Gen4 PCIe x16 (plus Gen3 x4 open-end, Gen3 x1, Gen3 x4 wired x2)", source=_DELL, url=DELL_T1_URL),
    T1Fact(label="Listed builds", value="Core Ultra 5 245 with Intel graphics; Core Ultra 7 265 with RTX A400 or RTX A1000; every processor shown at 65 W", source=_DELL, url=DELL_T1_URL),
    T1Fact(label="Supplies", value="260 W Bronze or 360 W Platinum", source=_SHEET, url=""),
    T1Fact(label="Core Ultra 9 285", value=f"{TABLE_CPU.base_w} W base, {TABLE_CPU.turbo_w} W maximum turbo", source=_INTEL, url=""),
    T1Fact(label="Core Ultra 5 245", value=f"{CPUS['ultra5-245'].base_w} W base, {CPUS['ultra5-245'].turbo_w} W maximum turbo", source=_INTEL, url=""),
    *[T1Fact(label=c.name, value=f"{c.watts} W maximum power" + (" ('coming soon' on the reseller's sheet)" if c.coming_soon else ""), source=_NVIDIA, url=c.url)
      for c in CARDS if c.url],
    T1Fact(label="Rest of the machine", value=f"{RESTS_W[0]} W", source=_REST, url="", estimated=True),
    T1Fact(label="Rest of the machine, lower", value=f"{RESTS_W[1]} W", source=_REST_LOW, url="", estimated=True),
]

NOT_PUBLISHED = [
    "The supply's watts and efficiency grade on dell.com's product page.",
    "How Dell's firmware sets the processor's turbo limit on either supply.",
    "Whether Dell's configurator offers the RTX PRO 4000 Blackwell on the 260 W supply.",
    "Maximum turbo power for the Core Ultra 7 265 (not read from Intel), so its build shows only what the supply leaves.",
    "The rest of the machine's draw; the ledger shows 90 W and 50 W.",
]

TITLE = "The 15-litre sibling: Pro Precision 7 T1"

INTRO = L(
    standard=(
        "The Dell Pro Precision 7 T1 takes the same Core Ultra processors as "
        "this tower in a 15-litre case, on a 260 W Bronze or a 360 W "
        "Platinum supply. On supplies that small the processor is paid for "
        "last: the rating, less the card, less the rest of the machine, is "
        "what is left for its turbo. The table uses the Core Ultra 9 285 "
        f"({TABLE_CPU.base_w} W base, {TABLE_CPU.turbo_w} W turbo) and the "
        "rest of the machine at 90 W and at 50 W, both estimates."
    ),
    novice=(
        "Dell also sells a much smaller workstation, the Pro Precision 7 T1, "
        "about half this tower's size. It uses the same family of "
        "processors, but its power supply is far smaller: 260 or 360 watts. "
        "Think of the supply as a fixed allowance of power. The graphics "
        "card takes its share, the rest of the machine takes its share, and "
        "the processor gets what is left. The processor here can burst to "
        f"{TABLE_CPU.turbo_w} watts when it works hard. The table shows how "
        "much of that burst each supply can still pay for, with two guesses "
        "for the rest of the machine: 90 watts and 50 watts."
    ),
    plain=(
        "The Pro Precision 7 T1 is Dell's 15-litre tower with the same "
        "processors as this one and a 260 W Bronze or 360 W Platinum supply. "
        "Subtract the card and the rest of the machine from the supply's "
        "rating and the remainder is the processor's allowance. Against the "
        f"Core Ultra 9 285's {TABLE_CPU.turbo_w} W turbo, that allowance is "
        "often short. The rest of the machine is shown at 90 W and 50 W, "
        "because nobody publishes it."
    ),
    technical=(
        "PW7T1260: 15 L, 260 W Bronze / 360 W Platinum (quoted, not re-read). "
        "allowance = R - G - rest; held = max(0, PL2 - allowance); refused "
        f"if allowance < base. CPU: Core Ultra 9 285, {TABLE_CPU.base_w} / "
        f"{TABLE_CPU.turbo_w} W. rest in {{90, 50}} W (estimates)."
    ),
    expert=f"T1: allowance = R - G - rest vs PL2 {TABLE_CPU.turbo_w} W; rest 90/50 W (est.).",
)

RULE_REPORTED = L(
    standard=(
        "Reported: the processor is counted at its full turbo, so a build "
        "short of allowance shows watts over its rating. Nothing is clamped."
    ),
    novice=(
        "Right now the table counts the processor at its full burst. Where "
        "the supply cannot pay for it, the shortfall shows up as watts over "
        "budget. The machine is not being slowed down in this view."
    ),
    plain=(
        "The processor is counted at its full turbo. Where the allowance is "
        "short, the difference appears as watts over budget, and nothing is "
        "held back."
    ),
    technical="Reported mode: cpu = PL2; over = max(0, PL2 + G + rest - R) = held.",
    expert="Reported: cpu = PL2, over = held.",
)

RULE_ENFORCED = L(
    standard=(
        "Enforced (this twin's rule, not Dell's): the processor's turbo is "
        "held to the allowance, never below base power. Every build with an "
        "allowance at or above base power then fits; a refused build is "
        "still over at base power."
    ),
    novice=(
        "Now the twin makes the processor live within what the supply "
        "leaves it: its burst is cut down to fit. It is never cut below its "
        "normal working power, so a build where even that does not fit is "
        "still over budget. Dell does not say its machine does exactly this; "
        "it is this twin's rule."
    ),
    plain=(
        "The processor's turbo is cut to the allowance, but not below its "
        "base power. That is the twin's rule; Dell does not publish how the "
        "T1 limits its turbo. Builds whose allowance covers base power then "
        "fit, and a refused build stays over."
    ),
    technical=(
        "Enforced mode (model rule): cpu = max(base, min(PL2, allowance)); "
        "over = 0 unless refused, where over = base - allowance."
    ),
    expert="Enforced: cpu = max(base, min(PL2, allowance)).",
)

NOTES = L(
    standard=(
        "At 150 W of DC load the 360 W Platinum supply runs at 42% load and "
        "the 260 W Bronze at 58%. On the 80 PLUS minimums at 115 V, with "
        "straight lines between the certified points, that is 164 W against "
        "177 W at the wall: 13 W, about 27 kWh over 2,000 hours. These are "
        "programme minimums, not measurements of Dell's supplies."
    ),
    novice=(
        "The two supplies also waste different amounts of power as heat. "
        "When the machine uses 150 watts, the bigger, better-rated supply "
        "takes about 164 watts from the wall, and the smaller one about 177. "
        "Over a working year of 2,000 hours that difference is about 27 "
        "kilowatt-hours. These figures come from the minimum standards each "
        "rating must meet, not from tests of Dell's own supplies."
    ),
    plain=(
        "Efficiency differs as well. At 150 W of DC load, the 80 PLUS "
        "minimums give about 164 W at the wall for the 360 W Platinum supply "
        "and about 177 W for the 260 W Bronze, 13 W apart, or about 27 kWh "
        "in 2,000 hours. They are the programme's minimums, not Dell's "
        "measured curves."
    ),
    technical=(
        "150 W DC: Platinum 41.7% load, eta 91.4%, 164.0 W wall; Bronze "
        "57.7%, eta 84.5%, 177.4 W wall. Delta 13.4 W, 26.8 kWh / 2,000 h. "
        "80 PLUS 115 V internal minimums, linear interpolation."
    ),
    expert="150 W DC: 164.0 vs 177.4 W wall (80 PLUS minimums); 26.8 kWh / 2,000 h.",
)


def t1_response(enforce: bool = False) -> T1Response:
    return T1Response(
        title=TITLE, intro=INTRO, enforce=enforce,
        rule=RULE_ENFORCED if enforce else RULE_REPORTED,
        cpu_name=TABLE_CPU.name, cpu_base_watts=TABLE_CPU.base_w,
        cpu_turbo_watts=TABLE_CPU.turbo_w, rests_watts=list(RESTS_W),
        rows=rows(enforce), presets=presets(enforce), comparison=comparison(enforce),
        efficiency=efficiency_comparison(), facts=FACTS,
        not_published=NOT_PUBLISHED, notes=NOTES,
    )
