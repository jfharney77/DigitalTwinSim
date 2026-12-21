"""DCI-300: bringing the rack back after an outage.

Pure, plain numbers, like ``coordination.py``: the restore transient lasts
milliseconds, the engine's tick is a second, so the inrush is a check made at
the instant an outlet group is switched on, not a finer clock.

Three pieces:

* **How many supplies may start together.** Every supply charges its input
  capacitors when power returns. ``k = floor(I_mag / (m x I_pk))`` of them may
  share one switching instant on one phase breaker, where ``I_mag`` is the
  breaker's instant (magnetic) trip, ``I_pk`` one supply's inrush ceiling and
  ``m`` a planning margin.
* **The boot surge.** After inrush a server runs above its steady draw for the
  length of its power-on self-test. The engine's I²t breaker trips when
  ``(L² - 1) x T`` reaches its threshold, so a plateau of ``T`` seconds needs a
  load of ``L = sqrt(1 + threshold / T)`` times rating to trip it.
* **The schedule.** Per phase breaker, outlets are switched on in groups of
  ``k``, ``gap`` seconds apart, network first, then storage, then compute,
  heavier boxes first within a role.

What is sourced and what is an estimate is in ``constants.py`` and the README.
"""

from __future__ import annotations

from .models import PowerOnProfile, RackConfig

# Read 2026-12-19. Dell's inrush statement for one power supply (a 2012 tower;
# the current servers' manuals returned 403), and APC's per-outlet Power On
# Delay.
INRUSH_URL = "https://dl.dell.com/manuals/all-products/esuprt_ser_stor_net/esuprt_poweredge/poweredge-t710_user%27s%20guide6_en-us.pdf"  # noqa: E501
OUTLET_DELAY_URL = "https://download.schneider-electric.com/files?p_Doc_Ref=SPD_ASTE-6Z6K56_EN&p_enDocType=User+guide&p_File_Name=ASTE-6Z6K56_R0_EN.pdf"  # noqa: E501

ROLES = ("network", "storage", "compute")

_NETWORK = ("switch", "router", "net", "firewall", "tor")
_STORAGE = ("storage", "nas", "san", "disk", "jbod", "array")


def role_of(label: str) -> str:
    """The restart role, read from the load's label (the twin's convention:
    its loads carry no kind of their own). Anything unrecognised is compute."""
    word = label.strip().lower()
    if word.startswith(_NETWORK):
        return "network"
    if word.startswith(_STORAGE):
        return "storage"
    return "compute"


def supplies_per_window(i_mag: float, i_pk: float, margin: float) -> int:
    """k: how many supplies may charge in the same instant on one breaker.
    Zero means even one supply is over the margin."""
    if i_pk * margin * 10 ** 6 <= i_mag:
        return 10 ** 6
    # 1e-9: 80 / (1.25 x 16) must read as 4, not 3.9999.
    return int(i_mag / (margin * i_pk) + 1e-9)


def boot_trip_multiple(i2t_threshold: float, boot_s: float) -> float:
    """The load, as a multiple of the breaker rating, that a boot plateau of
    ``boot_s`` seconds must reach to trip the I²t breaker."""
    if boot_s <= 0:
        return float("inf")
    return (1.0 + i2t_threshold / boot_s) ** 0.5


def restore_seconds(supplies: int, k: int, gap_s: float) -> float:
    """Seconds from the first group to the last on one breaker."""
    if supplies <= 0 or k <= 0:
        return 0.0
    return (-(-supplies // k) - 1) * gap_s


def cords_of(cfg: RackConfig, slot: int) -> tuple[str, ...]:
    """The PDUs a slot has a supply on. One PDU: one supply. Two PDUs: one
    supply on each for a dual-corded load."""
    if not cfg.second_feed:
        return ("A",)
    load = cfg.loads[slot]
    return ("A", "B") if load.cords == 2 else (load.feed,)


def starters(cfg: RackConfig) -> list[int]:
    """Slots that have a power-on profile and draw power."""
    return [i for i, ld in enumerate(cfg.loads)
            if ld.power_on is not None and ld.power_w > 0]


def plan(
    cfg: RackConfig, phases: list[str], i_mag: float, margin: float, gap_s: float,
) -> dict[int, float]:
    """The staggered schedule: slot -> seconds after power returns.

    Slots are taken network, storage, compute, heavier first, and each goes in
    the earliest group in which every breaker it has a supply on still has
    room. A breaker's room is its own k, from the largest inrush on it. With
    one PDU that is groups of k in order, so the busiest phase finishes after
    ``(ceil(n / k) - 1) x gap``: no schedule can do better without putting
    more than k supplies in one instant."""
    slots = starters(cfg)
    on: dict[tuple[str, str], list[int]] = {}
    for i in slots:
        for f in cords_of(cfg, i):
            on.setdefault((f, phases[i]), []).append(i)
    room = {
        key: max(1, supplies_per_window(
            i_mag, max(_profile(cfg, i).inrush_peak_a for i in members), margin))
        for key, members in on.items()
    }
    order = sorted(slots, key=lambda i: (
        ROLES.index(role_of(cfg.loads[i].label)), -cfg.loads[i].power_w, i))
    used: dict[tuple[tuple[str, str], int], int] = {}
    delays: dict[int, float] = {}
    for i in order:
        keys = [(f, phases[i]) for f in cords_of(cfg, i)]
        g = 0
        while any(used.get((key, g), 0) >= room[key] for key in keys):
            g += 1
        for key in keys:
            used[(key, g)] = used.get((key, g), 0) + 1
        delays[i] = g * gap_s
    return delays


def own_delays(cfg: RackConfig) -> dict[int, float]:
    """The delays the outlets carry themselves (all zero unless set)."""
    return {i: float(cfg.loads[i].on_delay_s) for i in starters(cfg)}


def _profile(cfg: RackConfig, slot: int) -> PowerOnProfile:
    profile = cfg.loads[slot].power_on
    assert profile is not None
    return profile


def groups(
    cfg: RackConfig, phases: list[str], delays: dict[int, float],
) -> dict[tuple[str, str], dict[float, list[int]]]:
    """(PDU, phase) -> switching instant -> the slots whose supplies charge
    then."""
    out: dict[tuple[str, str], dict[float, list[int]]] = {}
    for i, d in delays.items():
        for f in cords_of(cfg, i):
            out.setdefault((f, phases[i]), {}).setdefault(d, []).append(i)
    return out


def coincident_peak(cfg: RackConfig, slots: list[int]) -> float:
    """The worst case the check uses: every supply in the group at its ceiling
    in the same half-cycle, so the peaks add."""
    return sum(_profile(cfg, i).inrush_peak_a for i in slots)
