"""The Pro Precision 9 T2's power sums, as pure arithmetic on listed figures.

Every watt figure for a part here was read on the page named beside it on
2026-12-18. The one number that is not a vendor's is ``REST_W``, this twin's
allowance for memory, drives, the board and the fans; it is an estimate, it
is the same for every build, and ``rest_room`` reports each result without it.

    build_watts = processor + cards + rest
    fits        = build_watts <= rating * max_load

``menu_check`` walks the graphics options Dell lists and reports the smallest
supply whose rating holds each. Dell's page does not say which supply an
option needs, so this is a sum compared with a rating, not Dell's
configurator. The supply being sufficient to explain the list is all it
shows: slot spacing, connectors and airflow may limit the same builds.

No FastAPI, no IO, no clock, no randomness (AST-checked in the tests).
"""

from __future__ import annotations

from typing import NamedTuple

from .models import MenuRow, ProcessorRow, WhyRow

DELL_US = "https://www.dell.com/en-us/shop/desktop-computers/dell-pro-precision-9-t2-desktop/spd/dell-pro-precision-pw9t2260-desktop"
NVIDIA_DESKTOP = "https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/"
NVIDIA_MAX_Q = "https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-6000-max-q/"
NVIDIA_A1000 = "https://www.nvidia.com/en-us/products/workstations/rtx-a1000/"
NVIDIA_A400 = "https://www.nvidia.com/en-us/products/workstations/rtx-a400/"
NVIDIA_A800 = "https://www.nvidia.com/en-us/products/workstations/a800/"
AMD_W7400 = "https://www.amd.com/en/products/graphics/workstations/radeon-pro/w7400.html"


class Supply(NamedTuple):
    id: str
    name: str
    rating_w: int
    source: str


class Processor(NamedTuple):
    id: str
    name: str
    cores: int
    watts: int   # the figure Dell's processor list prints beside the part
    source: str


class Card(NamedTuple):
    id: str
    name: str
    watts: int   # the maker's maximum power for the card
    source: str
    estimated: bool = False


class MenuOption(NamedTuple):
    id: str
    name: str                 # as Dell's graphics list names it, shortened
    cards: tuple[str, ...]
    listed: bool = True


# Dell's "Base Options" list: 750 W is the default selection.
SUPPLIES: dict[str, Supply] = {
    s.id: s
    for s in (
        Supply("psu-500", "500 W", 500, DELL_US),
        Supply("psu-750", "750 W", 750, DELL_US),
        Supply("psu-1500", "1,500 W", 1500, DELL_US),
    )
}

# Dell's processor list, with the watts it prints for each.
PROCESSORS: dict[str, Processor] = {
    p.id: p
    for p in (
        Processor("xeon-634", "Xeon 634", 12, 150, DELL_US),
        Processor("xeon-636", "Xeon 636", 12, 170, DELL_US),
        Processor("xeon-638", "Xeon 638", 16, 180, DELL_US),
        Processor("xeon-654", "Xeon 654", 18, 200, DELL_US),
        Processor("xeon-656", "Xeon 656", 20, 210, DELL_US),
        Processor("xeon-658x", "Xeon 658X", 24, 250, DELL_US),
    )
}

# Dell's list prints watts for two cards only: the RTX PRO 6000 "(600W)" and
# the Max-Q "(300W)". The others are their makers' maximum-power figures.
CARDS: dict[str, Card] = {
    c.id: c
    for c in (
        Card("rtx-a400", "RTX A400", 50, NVIDIA_A400),
        Card("radeon-w7400", "Radeon Pro W7400", 55, AMD_W7400),
        Card("rtx-a1000", "RTX A1000", 50, NVIDIA_A1000),
        Card("a800", "A800 40GB Active", 240, NVIDIA_A800),
        Card("rtx-pro-2000", "RTX PRO 2000 Blackwell", 70, NVIDIA_DESKTOP),
        Card("rtx-pro-4000", "RTX PRO 4000 Blackwell", 145, NVIDIA_DESKTOP),
        Card("rtx-pro-4500", "RTX PRO 4500 Blackwell", 200, NVIDIA_DESKTOP),
        Card("rtx-pro-5000", "RTX PRO 5000 Blackwell", 300, NVIDIA_DESKTOP),
        Card("rtx-pro-6000-max-q", "RTX PRO 6000 Blackwell Max-Q", 300, DELL_US),
        Card("rtx-pro-6000", "RTX PRO 6000 Blackwell", 600, DELL_US),
    )
}

# Memory, drives, the board and the fans at load. This twin's estimate:
# Dell publishes no system figure on the pages read.
REST_W = 140

TOP_CPU = "xeon-658x"
LOW_CPU = "xeon-634"
BIG_SUPPLY = "psu-1500"

# The graphics options on Dell's US page, in the page's order.
MENU: tuple[MenuOption, ...] = (
    MenuOption("a400", "RTX A400", ("rtx-a400",)),
    MenuOption("w7400", "Radeon Pro W7400", ("radeon-w7400",)),
    MenuOption("a1000", "RTX A1000", ("rtx-a1000",)),
    MenuOption("a800-a1000", "A800 Active + RTX A1000", ("a800", "rtx-a1000")),
    MenuOption("dual-a1000", "Dual RTX A1000", ("rtx-a1000",) * 2),
    MenuOption("triple-a1000", "Triple RTX A1000", ("rtx-a1000",) * 3),
    MenuOption("dual-pro-2000", "Dual RTX PRO 2000 Blackwell", ("rtx-pro-2000",) * 2),
    MenuOption("pro-2000", "RTX PRO 2000 Blackwell", ("rtx-pro-2000",)),
    MenuOption("pro-4000", "RTX PRO 4000 Blackwell", ("rtx-pro-4000",)),
    MenuOption("dual-pro-4000", "Dual RTX PRO 4000 Blackwell", ("rtx-pro-4000",) * 2),
    MenuOption("triple-pro-4000", "Triple RTX PRO 4000 Blackwell", ("rtx-pro-4000",) * 3),
    MenuOption("dual-pro-4500", "Dual RTX PRO 4500 Blackwell", ("rtx-pro-4500",) * 2),
    MenuOption("pro-4500", "RTX PRO 4500 Blackwell", ("rtx-pro-4500",)),
    MenuOption("pro-5000", "RTX PRO 5000 Blackwell", ("rtx-pro-5000",)),
    MenuOption("dual-pro-5000", "Dual RTX PRO 5000 Blackwell", ("rtx-pro-5000",) * 2),
    MenuOption("dual-pro-6000-max-q", "Dual RTX PRO 6000 Blackwell Max-Q (300W)", ("rtx-pro-6000-max-q",) * 2),
    MenuOption("pro-6000-max-q", "RTX PRO 6000 Blackwell Max-Q (300W)", ("rtx-pro-6000-max-q",)),
    MenuOption("pro-6000", "RTX PRO 6000 Blackwell (600W)", ("rtx-pro-6000",)),
    MenuOption("dual-w7400", "Dual Radeon Pro W7400", ("radeon-w7400",) * 2),
    MenuOption("dual-a400", "Dual RTX A400", ("rtx-a400",) * 2),
)

# The pair the page does not list.
UNLISTED_DUAL_600 = MenuOption(
    "dual-pro-6000", "Dual RTX PRO 6000 Blackwell (600W), not listed",
    ("rtx-pro-6000",) * 2, listed=False,
)


def cards_watts(card_ids: tuple[str, ...] | list[str]) -> int:
    return sum(CARDS[c].watts for c in card_ids)


def build_watts(cpu_id: str, card_ids: tuple[str, ...] | list[str], rest_w: int = REST_W) -> int:
    """A build's DC sum: the processor's listed watts, each card's maximum
    power, and the allowance for everything else."""
    return PROCESSORS[cpu_id].watts + cards_watts(card_ids) + rest_w


def fits(total_w: int, supply_id: str, max_load: float = 1.0) -> bool:
    """A sum compared with a rating. ``max_load`` below 1 keeps a margin."""
    return total_w <= SUPPLIES[supply_id].rating_w * max_load


def smallest_supply(total_w: int, max_load: float = 1.0) -> Supply | None:
    """The smallest listed supply that holds the sum; ``None`` when none does."""
    for supply in sorted(SUPPLIES.values(), key=lambda s: s.rating_w):
        if fits(total_w, supply.id, max_load):
            return supply
    return None


def rest_room(cpu_id: str, card_ids: tuple[str, ...] | list[str], supply_id: str = BIG_SUPPLY) -> int:
    """What a supply's rating leaves for everything else once the processor
    and the cards have their listed watts. Uses no estimate."""
    return SUPPLIES[supply_id].rating_w - build_watts(cpu_id, card_ids, rest_w=0)


def _pct(total_w: int, rating_w: int) -> int:
    return round(100 * total_w / rating_w)


def _menu_row(option: MenuOption, cpu_id: str, low_cpu_id: str, max_load: float) -> MenuRow:
    total = build_watts(cpu_id, option.cards)
    low = build_watts(low_cpu_id, option.cards)
    supply = smallest_supply(total, max_load)
    low_supply = smallest_supply(low, max_load)
    return MenuRow(
        id=option.id,
        name=option.name,
        card_count=len(option.cards),
        card_watts=cards_watts(option.cards),
        total_watts=total,
        smallest_supply_watts=supply.rating_w if supply else None,
        load_percent=_pct(total, supply.rating_w) if supply else None,
        total_low_watts=low,
        smallest_supply_low_watts=low_supply.rating_w if low_supply else None,
        listed=option.listed,
    )


def menu_check(cpu_id: str = TOP_CPU, max_load: float = 1.0) -> list[MenuRow]:
    """Every option Dell lists, with the smallest supply that holds it beside
    the given processor (and beside the 150 W one)."""
    return [_menu_row(o, cpu_id, LOW_CPU, max_load) for o in MENU]


def unlisted_check(cpu_id: str = TOP_CPU, max_load: float = 1.0) -> MenuRow:
    """The same sum for the pair of 600 W cards the page does not offer."""
    return _menu_row(UNLISTED_DUAL_600, cpu_id, LOW_CPU, max_load)


def _why(
    row_id: str, label: str, cpu_id: str, option: MenuOption, cards_label: str,
    *, fitted: bool = False,
) -> WhyRow:
    cpu = PROCESSORS[cpu_id]
    total = build_watts(cpu_id, option.cards)
    order = sorted(SUPPLIES.values(), key=lambda s: s.rating_w)
    supply = smallest_supply(total) or order[-1]
    below = [s for s in order if s.rating_w < supply.rating_w]
    smaller = below[-1] if below else None
    return WhyRow(
        id=row_id,
        label=label,
        cpu_name=cpu.name,
        cpu_watts=cpu.watts,
        cards_label=cards_label,
        card_count=len(option.cards),
        gpu_watts=cards_watts(option.cards),
        rest_watts=REST_W,
        total_watts=total,
        supply_watts=supply.rating_w,
        load_percent=_pct(total, supply.rating_w),
        fits=total <= supply.rating_w,
        headroom_watts=supply.rating_w - total,
        over_watts=max(0, total - supply.rating_w),
        smaller_supply_watts=smaller.rating_w if smaller else None,
        smaller_load_percent=_pct(total, smaller.rating_w) if smaller else None,
        listed=option.listed,
        fitted=fitted,
    )


_BY_ID = {o.id: o for o in MENU}


def why_rows() -> list[WhyRow]:
    """The five builds that show the menu's shape, ending on the smallest."""
    return [
        _why("second-600", "Two 600 W cards", TOP_CPU, UNLISTED_DUAL_600, "2 × RTX PRO 6000 (600 W)"),
        _why("dual-max-q", "Two Max-Q cards", TOP_CPU, _BY_ID["dual-pro-6000-max-q"], "2 × RTX PRO 6000 Max-Q (300 W)"),
        _why("one-600", "One 600 W card", TOP_CPU, _BY_ID["pro-6000"], "1 × RTX PRO 6000 (600 W)", fitted=True),
        _why("triple-4000", "Three 145 W cards", TOP_CPU, _BY_ID["triple-pro-4000"], "3 × RTX PRO 4000 (145 W)"),
        _why("entry", "The entry build", LOW_CPU, _BY_ID["a400"], "1 × RTX A400 (50 W)"),
    ]


def second_card_by_processor() -> list[ProcessorRow]:
    """Two 600 W cards beside each listed processor, on the largest supply."""
    rating = SUPPLIES[BIG_SUPPLY].rating_w
    cards = UNLISTED_DUAL_600.cards
    rows = []
    for cpu in sorted(PROCESSORS.values(), key=lambda p: p.watts):
        total = build_watts(cpu.id, cards)
        rows.append(ProcessorRow(
            cpu_id=cpu.id,
            cpu_name=cpu.name,
            cpu_watts=cpu.watts,
            cards_watts=cards_watts(cards),
            bare_watts=build_watts(cpu.id, cards, rest_w=0),
            rest_room_watts=rest_room(cpu.id, cards),
            total_watts=total,
            margin_watts=rating - total,
            fits=total <= rating,
        ))
    return rows
