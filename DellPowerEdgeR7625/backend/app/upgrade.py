"""What a two-processor riser set keeps of the riser set an order already has.

Dell's Table 2 writes each riser configuration as a string of named parts
("R1B + R2A"). This module splits those strings and compares them by name:
which parts of the starting configuration a two-processor row keeps, adds and
leaves out. It reads nothing but ``rules.RISER_CONFIGS``.

It compares factory orders. The manual's riser page (re-read 2026-12-12)
states nothing about changing risers in the field and lists no part numbers, so
"kept" means "the same name in Dell's Table 2" and no more. Kit contents,
cables, heat sinks and fans were not read and none is counted.

Pure: no I/O, no clock, no randomness (AST-checked in ``tests/test_upgrade.py``).
"""

from __future__ import annotations

from typing import NamedTuple

from .leveling import L
from .rules import CHANNELS_PER_CPU, DEFAULT_BUILD, RISER_BY_NUMBER, RISER_CONFIGS, Build


class Row(NamedTuple):
    config: int
    risers: str
    kept: tuple[str, ...]
    added: tuple[str, ...]
    discarded: tuple[str, ...]
    dw_max: int     # the config's card table maximum
    a2_max: int
    rear: bool      # "Rear Storage Possible"


def _named(risers: str) -> tuple[str, ...]:
    """The parts of a Table 2 string, in the order Dell writes them."""
    if risers == "No riser":
        return ()
    return tuple(p.strip() for p in risers.split("+"))


def parts(risers: str) -> set[str]:
    """``"R1B + R2A"`` is ``{"R1B", "R2A"}``. Paddle and U.2 entries are one
    named part each."""
    return set(_named(risers))


def upgrade_from(build: Build = DEFAULT_BUILD) -> list[Row]:
    """One row per two-processor configuration, compared with the build's."""
    start = _named(RISER_BY_NUMBER[build.riser].risers)
    have = set(start)
    rows = []
    for cfg in RISER_CONFIGS:
        if cfg.cpus != 2:
            continue
        names = _named(cfg.risers)
        there = set(names)
        rows.append(Row(
            config=cfg.number,
            risers=cfg.risers,
            kept=tuple(p for p in start if p in there),
            added=tuple(p for p in names if p not in have),
            discarded=tuple(p for p in start if p not in there),
            dw_max=cfg.dw_max,
            a2_max=cfg.a2_max,
            rear=cfg.rear_storage,
        ))
    return rows


def dimm_sockets_added(build: Build = DEFAULT_BUILD) -> int:
    """12 DIMM sockets come with the second processor; none if both sockets
    of the starting configuration are already filled."""
    return CHANNELS_PER_CPU if RISER_BY_NUMBER[build.riser].cpus == 1 else 0


def _listed(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def intro(build: Build = DEFAULT_BUILD) -> str:
    cfg = RISER_BY_NUMBER[build.riser]
    rows = upgrade_from(build)
    keep = [r for r in rows if not r.discarded]
    named = _listed([f"Config {r.config}" for r in keep]) or "none"
    verb = "keeps" if len(keep) == 1 else "keep"
    no_dw = all(r.dw_max == 0 for r in keep)
    have = _listed(list(_named(cfg.risers))) or "no riser"
    n, total, added = cfg.number, len(rows), dimm_sockets_added(build)
    gpu = ("No set that keeps everything takes a double-wide GPU." if no_dw else
           "At least one set that keeps everything takes a double-wide GPU.")
    dimms = f" The second processor also makes {added} more DIMM sockets usable." if added else ""
    return L(
        novice=(
            f"A riser is a small board that holds expansion cards. Riser configuration {n} has {have}. "
            f"Suppose the buyer wants two processors instead: Dell lists {total} two-processor riser "
            f"sets. This table compares each one with configuration {n}, by the names of the boards. "
            f"Of the {total}, {named} {verb} every board that configuration {n} has. {gpu}{dimms}"
        ),
        standard=(
            f"Config {n} ({cfg.risers}) against the {total} two-processor rows of manual Table 2, "
            f"matching parts by name. {named} {verb} {have}; every other set leaves at least one of them "
            f"out. {gpu}{dimms}"
            if have != "no riser" else
            f"Config {n} has no riser, so none of the {total} two-processor rows of manual Table 2 "
            f"leaves a board out.{dimms}"
        ),
        expert=(
            f"Cfg {n} vs {total} 2P rows, by part name. Discards nothing: {named}. {gpu} "
            f"+{added} DIMM sockets."
        ),
    )


def caveats() -> list[str]:
    return [
        L(
            novice=(
                "This compares what you would order from the factory. It is not a set of upgrade "
                "instructions: Dell's manual page about risers says nothing about swapping them after "
                "the server is bought."
            ),
            standard=(
                "A comparison of factory orders, not an upgrade procedure: the manual's riser page "
                "states nothing about changing risers in the field and lists no part numbers."
            ),
            expert="Factory orders only. Field riser change: not stated; no part numbers.",
        ),
        L(
            novice=(
                "\"Kept\" means the board has the same name in both rows of Dell's table. This twin could "
                "not check that it is the very same part you would buy. Some boards, such as R1P and R4P, "
                "also come in a shorter and a longer form."
            ),
            standard=(
                "\"Kept\" means the same name in Dell's Table 2. Whether a name is the same orderable part "
                "in two configurations is unconfirmed; the manual shows half-length and full-length forms "
                "of R1P, R1S, R3A and R4P."
            ),
            expert="Match = Table 2 name. Part identity unconfirmed (HL/FL: R1P, R1S, R3A, R4P).",
        ),
        L(
            novice=(
                "Not counted, because this twin did not read about them: what comes in a riser kit, "
                "cables, and whether a second processor needs its own new cooler or different fans."
            ),
            standard=(
                "Not read, so not counted: kit contents, cables, and whether a second processor needs "
                "new heat sinks or fans."
            ),
            expert="Uncounted (unread): kit contents, cables, heat sinks, fans.",
        ),
        L(
            novice=(
                "The graphics card numbers are the most each riser table allows. Other rules still apply: "
                "for example, the server with 12 large 3.5-inch drives takes no graphics card at all."
            ),
            standard=(
                "GPU columns are each configuration's card table maximum. Chassis, rear-module and warm-room "
                "lines still apply: the 12 x 3.5-inch chassis takes no GPU."
            ),
            expert="GPU columns: card table maxima; 12 x 3.5-inch, rear module, A3/A4 still apply.",
        ),
    ]
