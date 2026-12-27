"""The battery ledger of the Dell Pro Premium Wireless ANC Headset (WL7024).

Pure arithmetic, no IO. Dell publishes one capacity and four run times for
this headset. Dividing the first by each of the others gives four average
currents, and the differences between those currents are what each feature
costs. Dell's fast-charge line gives a fifth figure that the same division
has to agree with, and it does.

Whose numbers. ``PUBLISHED`` holds only what was read on Dell's product page
on 2026-12-19 (``sources.json``). ``currents()`` and ``feature_costs()`` are
those figures divided and subtracted: nothing is assumed. ``ESTIMATES`` is
the one table of every value that is not Dell's: the cell voltage, the
length of a working day, the reading of Dell's whole hours as rounded to the
nearest hour, a fast charge applied at a flat rate whatever the pack holds,
and a headset that draws nothing while it is switched off.

The arithmetic is kept local on purpose. ``twinkit`` has shared battery
modules; this twin needs only division, and does not import them.
"""

from __future__ import annotations

from typing import NamedTuple

PRODUCT_PAGE = "https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-premium-wireless-anc-headset-wl7024/d9f09/-"
WL527_PAGE = "https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-5-wireless-anc-headset-wl527/5dkng/-"
READ_ON = "2026-12-19"


class Published(NamedTuple):
    """Dell's figures for the WL7024, as its product page gives them."""

    capacity_mah: float
    listen_anc_off_h: float
    listen_anc_on_h: float
    talk_anc_off_h: float
    talk_anc_on_h: float
    fast_charge_min: float
    fast_charge_listen_h: float
    charging_w: float
    warranty_years: float
    price: str


PUBLISHED = Published(
    capacity_mah=750.0,
    listen_anc_off_h=80.0,   # "Up to 80hrs (ANC Off & Busy light Off)"
    listen_anc_on_h=60.0,    # "Up to 60hrs (ANC On & Busy light Off)"
    talk_anc_off_h=28.0,     # "Up to 28hrs (ANC Off & Busy light Off)"
    talk_anc_on_h=26.0,      # "Up to 26hrs (ANC On & Busy light Off)"
    fast_charge_min=15.0,    # "Just 15 minutes on the charging dock ..."
    fast_charge_listen_h=12.0,  # "... gives you 12 hours of listening time"
    charging_w=2.50,         # minimum and maximum charging power
    warranty_years=3.0,
    price="$359.99",
)

#: Dell's footnote on the 80-hour headline.
FOOTNOTE_RUN_TIME = (
    "Based on Dell analysis (busy light and ANC off mode) of battery life "
    "usage, July 2024. Results vary depending on use, operating conditions, "
    "and other factors."
)
#: Dell's footnote on the fast-charge line. It settles which of the four
#: modes the 12 hours is measured in.
FOOTNOTE_FAST_CHARGE = (
    "Based on Dell analysis (busy light and ANC off mode) of battery life "
    "usage, January 2024. Results vary depending on use, operating "
    "conditions and other factors."
)

#: Every value that is not Dell's, in one place, with its unit and why.
ESTIMATES: dict[str, dict] = {
    "cell_volts": {
        "value": 3.7, "unit": "V",
        "why": "Nominal voltage of a lithium polymer cell. Dell publishes no voltage or watt-hours for this pack. Only the charging efficiency depends on it.",
    },
    "day_hours": {
        "value": 8.0, "unit": "h",
        "why": "Hours the headset is worn in a working day. The twin's choice.",
    },
    "rounding_half_width_h": {
        "value": 0.5, "unit": "h",
        "why": "Dell's run times are whole hours. The twin reads each as rounded to the nearest hour, so the true figure lies within half an hour of it. Dell does not say how it rounds.",
    },
    "flat_fast_charge": {
        "value": 1.0, "unit": "flag",
        "why": "The trace adds Dell's 15-minute fast charge at one flat rate whatever the pack already holds. Real chargers slow down as a cell fills; Dell does not say from what level its figure is measured.",
    },
    "off_draw_ma": {
        "value": 0.0, "unit": "mA",
        "why": "Draw while the headset is switched off. Standby and self-discharge are not published and are left out.",
    },
}

DAY_HOURS = ESTIMATES["day_hours"]["value"]
CELL_VOLTS = ESTIMATES["cell_volts"]["value"]
ROUNDING_H = ESTIMATES["rounding_half_width_h"]["value"]

#: The four modes Dell gives a run time for, in the order the page lists
#: them here: (id, label, activity, anc).
MODES = (
    ("listen-off", "Listening, ANC off", "listen", False),
    ("listen-on", "Listening, ANC on", "listen", True),
    ("talk-off", "Talk, ANC off", "talk", False),
    ("talk-on", "Talk, ANC on", "talk", True),
)


def hours_for(activity: str, anc: bool, p: Published = PUBLISHED) -> float:
    """Dell's run time for one activity ("listen" or "talk") and ANC state."""
    if activity == "listen":
        return p.listen_anc_on_h if anc else p.listen_anc_off_h
    if activity == "talk":
        return p.talk_anc_on_h if anc else p.talk_anc_off_h
    raise ValueError(f"no published run time for activity {activity!r}")


def current_ma(activity: str, anc: bool, p: Published = PUBLISHED) -> float:
    """Average current in a mode: Dell's capacity over Dell's hours."""
    return p.capacity_mah / hours_for(activity, anc, p)


def currents(p: Published = PUBLISHED) -> dict[str, float]:
    """The four average currents, mA, by mode id."""
    return {mid: current_ma(activity, anc, p) for mid, _label, activity, anc in MODES}


class Interval(NamedTuple):
    low: float
    high: float


def current_interval(hours: float, p: Published = PUBLISHED, half: float = ROUNDING_H) -> Interval:
    """The currents a whole-hour run time allows, if it is rounded to the
    nearest hour (the twin's reading)."""
    return Interval(p.capacity_mah / (hours + half), p.capacity_mah / (hours - half))


def difference_interval(more_h: float, less_h: float, p: Published = PUBLISHED) -> Interval:
    """Bounds on (current at ``less_h``) - (current at ``more_h``) when both
    run times are rounded to the nearest hour. ``less_h`` is the shorter run
    time, so the dearer mode."""
    dear, cheap = current_interval(less_h, p), current_interval(more_h, p)
    return Interval(dear.low - cheap.high, dear.high - cheap.low)


class FeatureCosts(NamedTuple):
    """What Dell's four run times say each feature costs, in mA."""

    anc_listening: float
    anc_listening_range: Interval
    anc_talk: float
    anc_talk_range: Interval
    call_over_listening_anc_off: float
    call_over_listening_anc_on: float
    #: True when the two ANC ranges overlap, so Dell's whole hours cannot
    #: tell an ANC that is cheaper on calls from one that costs the same.
    anc_costs_agree_within_rounding: bool


def feature_costs(p: Published = PUBLISHED) -> FeatureCosts:
    c = currents(p)
    listening = difference_interval(p.listen_anc_off_h, p.listen_anc_on_h, p)
    talk = difference_interval(p.talk_anc_off_h, p.talk_anc_on_h, p)
    return FeatureCosts(
        anc_listening=c["listen-on"] - c["listen-off"],
        anc_listening_range=listening,
        anc_talk=c["talk-on"] - c["talk-off"],
        anc_talk_range=talk,
        call_over_listening_anc_off=c["talk-off"] - c["listen-off"],
        call_over_listening_anc_on=c["talk-on"] - c["listen-on"],
        anc_costs_agree_within_rounding=(
            listening.low <= talk.high and talk.low <= listening.high
        ),
    )


class QuickCharge(NamedTuple):
    """Dell's fast-charge line, read as charge and as power."""

    minutes: float
    listen_h: float
    anc: bool
    #: Charge the stated listening time needs, at that mode's current.
    mah: float
    #: Average current into the cell over the stated minutes.
    charge_ma: float
    #: Share of the pack put back.
    share_of_pack: float
    #: Power into the cell at the assumed voltage, and its share of Dell's
    #: charging power. Both are estimates: they rest on ``volts``.
    volts: float
    cell_w: float
    efficiency: float


def quick_charge(anc: bool = False, volts: float = CELL_VOLTS, p: Published = PUBLISHED) -> QuickCharge:
    """Dell's "15 minutes gives 12 hours of listening" as a ledger entry.

    Dell's footnote gives the mode: busy light and ANC off. ``anc=True`` is
    the other reading, kept so the page can show why it is the less likely
    one. ``volts`` is the twin's estimate and touches only the last two
    fields."""
    mah = p.fast_charge_listen_h * current_ma("listen", anc, p)
    charge_ma = mah / (p.fast_charge_min / 60.0)
    cell_w = charge_ma / 1000.0 * volts
    return QuickCharge(
        minutes=p.fast_charge_min,
        listen_h=p.fast_charge_listen_h,
        anc=anc,
        mah=mah,
        charge_ma=charge_ma,
        share_of_pack=mah / p.capacity_mah,
        volts=volts,
        cell_w=cell_w,
        efficiency=cell_w / p.charging_w,
    )


def quick_charge_efficiency(volts: float = CELL_VOLTS, anc: bool = False, p: Published = PUBLISHED) -> float:
    """Power into the cell over Dell's charging power. An estimate: ``volts``
    is not published."""
    return quick_charge(anc=anc, volts=volts, p=p).efficiency


class Day(NamedTuple):
    """One working day on the ledger. An estimate: the day is the twin's."""

    calls_h: float
    listen_h: float
    hours: float
    anc: bool
    talk_ma: float
    listen_ma: float
    calls_mah: float
    listen_mah: float
    mah: float
    share_of_pack: float
    days_per_charge: float
    #: Share of the day's charge that Dell's 15-minute fast charge puts back.
    quick_charge_share_of_day: float


def day(calls_h: float, anc: bool = True, hours: float = DAY_HOURS, p: Published = PUBLISHED) -> Day:
    """Charge used in a day of ``hours`` worn, ``calls_h`` of them on calls
    and the rest listening, all at one ANC setting."""
    if not 0 <= calls_h <= hours:
        raise ValueError(f"calls_h must lie between 0 and {hours:g}, got {calls_h!r}")
    talk_ma = current_ma("talk", anc, p)
    listen_ma = current_ma("listen", anc, p)
    listen_h = hours - calls_h
    calls_mah = calls_h * talk_ma
    listen_mah = listen_h * listen_ma
    mah = calls_mah + listen_mah
    return Day(
        calls_h=calls_h,
        listen_h=listen_h,
        hours=hours,
        anc=anc,
        talk_ma=talk_ma,
        listen_ma=listen_ma,
        calls_mah=calls_mah,
        listen_mah=listen_mah,
        mah=mah,
        share_of_pack=mah / p.capacity_mah,
        days_per_charge=p.capacity_mah / mah if mah > 0 else float("inf"),
        quick_charge_share_of_day=quick_charge(p=p).mah / mah if mah > 0 else float("inf"),
    )


#: The three days the catalog and the page tabulate (hours of calls).
DAY_TABLE_CALLS_H = (2.0, 4.0, 6.0)
DEFAULT_CALLS_H = 4.0


def day_table(anc: bool = True, hours: float = DAY_HOURS) -> list[Day]:
    return [day(c, anc=anc, hours=hours) for c in DAY_TABLE_CALLS_H]


class Sibling(NamedTuple):
    """Another Dell headset's published figures, for the comparison table."""

    id: str
    model: str
    name: str
    capacity_mah: float
    listen_anc_off_h: float
    listen_anc_on_h: float
    talk_anc_off_h: float
    talk_anc_on_h: float
    fast_charge: str
    price: str
    microphones: str
    source: str
    source_url: str
    read_on: str
    twin: str


#: The WL7024 beside the WL527, whose page was also read on 2026-12-19.
LINE = (
    Sibling(
        id="wl7024", model="WL7024", name="Dell Pro Premium Wireless ANC Headset",
        capacity_mah=PUBLISHED.capacity_mah,
        listen_anc_off_h=PUBLISHED.listen_anc_off_h, listen_anc_on_h=PUBLISHED.listen_anc_on_h,
        talk_anc_off_h=PUBLISHED.talk_anc_off_h, talk_anc_on_h=PUBLISHED.talk_anc_on_h,
        fast_charge="15 minutes for 12 h of listening (ANC and busy light off)",
        price=PUBLISHED.price, microphones="7, boomless",
        source="Dell product page", source_url=PRODUCT_PAGE, read_on=READ_ON,
        twin="DellProPremiumHeadset",
    ),
    Sibling(
        id="wl527", model="WL527", name="Dell Pro 5 Wireless ANC Headset",
        capacity_mah=750.0,
        listen_anc_off_h=95.0, listen_anc_on_h=60.0, talk_anc_off_h=55.0, talk_anc_on_h=35.0,
        fast_charge="15 minutes for up to 25 h (mode not stated)",
        price="$209.99", microphones="5, with a boom",
        source="Dell product page", source_url=WL527_PAGE, read_on=READ_ON,
        twin="DellPro5WirelessHeadset",
    ),
)

LINE_NOTE = (
    "Hours, capacities and prices are Dell's, read on its product pages on "
    "2026-12-19. Each current is the capacity divided by the hours. The two "
    "headsets hold the same 750 mAh, so every difference in run time is a "
    "difference in draw. On a call with ANC on the boomless WL7024 draws "
    "28.8 mA and the WL527, with its boom, 21.4 mA. Dell's pages do not say "
    "what the difference is spent on, and the twin does not guess."
)


def sibling_currents(s: Sibling) -> dict[str, float]:
    return {
        "listen-off": s.capacity_mah / s.listen_anc_off_h,
        "listen-on": s.capacity_mah / s.listen_anc_on_h,
        "talk-off": s.capacity_mah / s.talk_anc_off_h,
        "talk-on": s.capacity_mah / s.talk_anc_on_h,
    }
