"""The vault replication window as two traces (DCI-395).

The main trace opens the air gap for one step and closes it an hour later,
whatever the link and whatever the data. Here the time comes from
``app/window.py``'s division, so how long the gap is open, what share of the
day that is, and how much one window can carry all follow from stated inputs.

- ``ten-gig-vault``: the first copy of the engine's 25 TB on a 10 Gb/s link,
  then an ordinary day.
- ``big-change``: an ordinary day, then a day that rewrites part of the
  estate. ``on_overrun`` decides what gives: ``extend`` lets the sync run to
  the end, ``stop`` holds the window and leaves the vault's copy behind.

Pure: no IO, no clock, no state. Every size comes from the engine's own trace
(25 TB stored after a month, 20 TB written and 1 TB kept a day, a 100 TB
estate, 20:1); the link rates and the window enforcement are Dell's (see
``SOURCES``); the efficiency, the setup time, the one-hour window and the
all-unique rewrite are this twin's estimates.
"""

from __future__ import annotations

import math

from .engine import simulate
from .leveling import L
from .models import ScenarioInfo, SourceLink, WindowState
from .window import (
    ETA,
    MAX_SUPPORTED_GBPS,
    PERIOD_H,
    RECOMMENDED_GBPS,
    SETUP_MIN,
    WINDOW_H,
    max_unique_tb,
    open_hours,
    required_gbps,
    transfer_seconds,
)

TEN_GIG_ID = "ten-gig-vault"
BIG_CHANGE_ID = "big-change"
PRESETS = (TEN_GIG_ID, BIG_CHANGE_ID)

DEFAULT_CHANGE_PCT = 10.0  # estimate: one bad day rewrites a tenth of the estate
MAX_CATCHUP_DAYS = 7       # the trace stops counting after a week behind

SYNC_REGIONS = ["dd-prod", "gap", "dd-vault"]
CLOSED_REGIONS = ["dd-vault"]

SOURCES = [
    SourceLink(
        label=(
            "Dell PowerProtect Cyber Recovery: Reference Architecture (H18661.4, "
            "April 2023): replication link 10 Gb/s preferred, supported up to "
            "25 Gb/s; replication window enforcement"
        ),
        url="https://www.dell.com/en-us/infohub/articles/dell-powerprotect-cyber-recovery-reference-architecture",
    ),
]


def _n(x: float) -> str:
    """A number with at most two decimals and no trailing zeros."""
    return f"{round(x, 2):g}"


def _dur(hours: float) -> str:
    if hours * 60 < 59.5:
        m = round(hours * 60)
        return f"{m} minute" if m == 1 else f"{m} minutes"
    v = f"{hours:.1f}".rstrip("0").rstrip(".")
    return f"{v} hour" if v == "1" else f"{v} hours"


def _days(n: int) -> str:
    return "1 day" if n == 1 else f"{n} days"


def _facts() -> dict:
    """The sizes this scenario takes from the engine's own trace."""
    by = {s.phase: s for s in simulate()}
    return {
        "start_h": by["dedupe"].elapsed_hours,
        "logical": by["dedupe"].logical_tb,
        "stored": by["dedupe"].stored_tb,
        "ratio": by["dedupe"].logical_tb // by["dedupe"].stored_tb,
        "day_logical": by["restored"].logical_tb - by["recover"].logical_tb,
        "day_unique": by["restored"].stored_tb - by["recover"].stored_tb,
        "estate": by["backup"].logical_tb,
        "main_hours": by["replicate"].elapsed_hours - by["dedupe"].elapsed_hours,
    }


def simulate_window(
    preset: str = TEN_GIG_ID,
    link_gbps: float = RECOMMENDED_GBPS,
    eta: float = ETA,
    setup_min: float = SETUP_MIN,
    window_h: float = WINDOW_H,
    change_pct: float = DEFAULT_CHANGE_PCT,
    on_overrun: str = "extend",
) -> list[WindowState]:
    if preset not in PRESETS:
        raise ValueError(f"unknown preset {preset!r}")
    if on_overrun not in ("extend", "stop"):
        raise ValueError("on_overrun must be 'extend' or 'stop'")
    f = _facts()
    du, dl = f["day_unique"], f["day_logical"]
    carries = max_unique_tb(link_gbps, eta, window_h, setup_min)
    normal_h = open_hours(du, link_gbps, eta, setup_min)
    if preset == BIG_CHANGE_ID and normal_h > window_h:
        raise ValueError(
            "an ordinary day must fit the window: "
            f"{_n(du)} TB needs {_dur(normal_h)} on this link"
        )

    link, pct, setup, window = _n(link_gbps), _n(eta * 100), _n(setup_min), _dur(window_h)
    cap_tb = _n(carries)
    trace: list[WindowState] = []
    # Running position: the clock, both appliances, and the latest sync.
    pos = {
        "t": float(f["start_h"]), "logical": f["logical"], "stored": f["stored"],
        "vault": 0.0, "open": 0.0, "xfer": 0.0, "sent": 0.0, "stopped": False,
        "n_stopped": 0,
    }

    def add(phase: str, label: str, description: str, regions: list[str], cost: int = 1) -> None:
        trace.append(
            WindowState(
                step=len(trace),
                phase=phase,
                label=label,
                description=description,
                active_regions=regions,
                logical_tb=pos["logical"],
                stored_tb=pos["stored"],
                elapsed_hours=round(pos["t"], 2),
                cycle_cost=cost,
                link_gbps=link_gbps,
                eta=eta,
                setup_min=setup_min,
                window_h=window_h,
                on_overrun=on_overrun,
                gap_open_hours=round(pos["open"], 2),
                transfer_hours=round(pos["xfer"], 2),
                exposure_pct=round(min(100.0, pos["open"] / PERIOD_H * 100), 1),
                unique_tb_sent=round(pos["sent"], 2),
                sync_stopped=pos["stopped"],
                vault_tb=round(pos["vault"], 2),
                waiting_tb=round(pos["stored"] - pos["vault"], 2),
                window_carries_tb=round(carries, 2),
                syncs_stopped=pos["n_stopped"],
            )
        )

    def sync(enforce: bool) -> None:
        """Open the gap at the current clock and move what is waiting, or as
        much of it as the window carries when the window is enforced."""
        waiting = pos["stored"] - pos["vault"]
        need_h = open_hours(waiting, link_gbps, eta, setup_min)
        if enforce and need_h > window_h:
            sent, opened, stopped = min(waiting, carries), window_h, True
        else:
            sent, opened, stopped = waiting, need_h, False
        pos["start"] = pos["t"]
        pos["t"] += opened
        pos["vault"] += sent
        pos["open"], pos["sent"], pos["stopped"] = opened, sent, stopped
        pos["xfer"] = opened - setup_min / 60
        pos["n_stopped"] += 1 if stopped else 0

    def next_day() -> int:
        """Advance to the next sync boundary; production keeps backing up."""
        days = math.floor((pos["t"] - pos["start"]) / PERIOD_H) + 1
        pos["t"] = pos["start"] + days * PERIOD_H
        pos["logical"] += dl * days
        pos["stored"] += du * days
        return days

    def daily_text(sent: float, opened: float) -> str:
        xfer = _dur(transfer_seconds(sent, link_gbps, eta) / 3600)
        exp = _n(round(opened / PERIOD_H * 100, 1))
        exp0 = _n(round((opened - setup_min / 60) / PERIOD_H * 100, 1))
        return L(
            novice=(
                f"The vault opens the gap for today's new data: {_n(sent)} terabyte(s). "
                f"Moving it takes {xfer}, and opening, checking and closing the "
                f"link adds {setup} minutes, so the gap is open {_dur(opened)}. That "
                f"is {exp}% of the day ({exp0}% if you leave the {setup} minutes "
                "out). For the rest of the day there is no connection to the vault "
                "at all, which is the whole protection."
            ),
            plain=(
                f"The vault opens the gap for the day's {_n(sent)} TB of new data. "
                f"The transfer takes {xfer} and setup adds {setup} minutes: "
                f"{_dur(opened)} open, {exp}% of the day ({exp0}% without the setup "
                "time). The link is disabled the rest of the time."
            ),
            standard=(
                f"The gap opens for the day's {_n(sent)} TB of unique data: {xfer} "
                f"of transfer plus {setup} minutes of setup, {_dur(opened)} in all. "
                f"That is {exp}% of the day, or {exp0}% counting the transfer "
                "alone. The other hours the replication link is disabled."
            ),
            technical=(
                f"Daily sync: {_n(sent)} TB unique, {xfer} transfer plus {setup} min "
                f"setup, {_dur(opened)} open. Exposure {exp}% of 24 h ({exp0}% "
                "transfer only)."
            ),
            expert=(
                f"Daily: {_n(sent)} TB, {_dur(opened)} open, {exp}% ({exp0}% "
                "without setup)."
            ),
        )

    if preset == TEN_GIG_ID:
        stored = pos["stored"]
        add(
            "ready",
            "A month of backups, and the vault is still empty",
            L(
                novice=(
                    f"The backup appliance in production holds {stored} terabytes "
                    "after squeezing out the repeats, and the vault holds nothing "
                    f"yet. All {stored} terabytes have to cross the link to the "
                    f"vault once. This run uses a {link} gigabit-per-second link. "
                    f"It assumes {pct}% of that speed carries data and that "
                    f"opening, checking and closing the link takes {setup} minutes; "
                    "both are this twin's guesses, not Dell's numbers. Dell's "
                    "reference architecture recommends 10 gigabits per second for "
                    "this link and supports up to 25."
                ),
                plain=(
                    f"The production Data Domain holds {stored} TB after "
                    f"deduplication and the vault holds none of it. All {stored} TB "
                    f"must cross once. The link here is {link} Gb/s; the twin "
                    f"assumes {pct}% of it carries data and {setup} minutes to open, "
                    "verify and close, both estimates. Dell recommends 10 Gb/s for "
                    "this link and supports up to 25 Gb/s."
                ),
                standard=(
                    f"The production Data Domain holds {stored} TB after "
                    f"deduplication, and none of it is in the vault yet. All "
                    f"{stored} TB has to cross the replication link once. This run "
                    f"uses a {link} Gb/s link, assumes {pct}% of it carries data, "
                    f"and allows {setup} minutes to open, verify and close the gap; "
                    "those two are this twin's estimates. Dell's reference "
                    "architecture recommends 10 Gb/s and supports up to 25 Gb/s."
                ),
                technical=(
                    f"Initial state: {stored} TB post-dedupe on production, vault "
                    f"empty. Inputs: {link} Gb/s link, {pct}% efficiency and "
                    f"{setup} min setup (estimates). Dell: 10 Gb/s preferred, "
                    "supported up to 25 Gb/s."
                ),
                expert=(
                    f"{stored} TB to seed. {link} Gb/s, {pct}%, {setup} min setup "
                    "(estimates); Dell supports up to 25 Gb/s."
                ),
            ),
            ["backup-server", "dd-prod"],
        )

        sync(enforce=False)
        sent, opened = pos["sent"], pos["open"]
        xfer = _dur(pos["xfer"])
        need = f"{required_gbps(sent, f['main_hours']):.1f}"
        main = _dur(f["main_hours"])
        dell_max = _n(MAX_SUPPORTED_GBPS)
        add(
            "seed",
            f"The first copy: the gap is open {_dur(opened)}",
            L(
                novice=(
                    f"The vault opens the gap and the first copy crosses: all "
                    f"{_n(sent)} terabytes, because the vault has nothing to compare "
                    f"against yet. At {pct}% of {link} gigabits per second the "
                    f"transfer takes {xfer}, and with {setup} minutes of setup the "
                    f"gap is open {_dur(opened)}. This is the longest the gap is "
                    f"ever open. The main story moves the same {_n(sent)} terabytes "
                    f"in {main}, which would need {need} gigabits per second of "
                    f"real data flow, more than the {dell_max} Dell supports on "
                    f"this link. A {window} window would have carried only "
                    f"{cap_tb} terabytes."
                ),
                plain=(
                    f"The vault opens the gap and all {_n(sent)} TB crosses, since "
                    f"nothing is in the vault to deduplicate against. At {pct}% of "
                    f"{link} Gb/s that is {xfer} of transfer plus {setup} minutes "
                    f"of setup: {_dur(opened)} open, the longest opening there will "
                    f"be. The main trace moves the same {_n(sent)} TB in {main}, "
                    f"which needs {need} Gb/s of useful rate; Dell supports up to "
                    f"{dell_max} Gb/s here. A {window} window would have carried "
                    f"{cap_tb} TB."
                ),
                standard=(
                    f"The vault opens the gap and {_n(sent)} TB crosses at {pct}% "
                    f"of {link} Gb/s: {xfer} of transfer plus {setup} minutes of "
                    f"setup, {_dur(opened)} in all. The main trace moves the same "
                    f"{_n(sent)} TB in {main}, which needs {need} Gb/s of useful "
                    f"rate, more than the {dell_max} Gb/s Dell supports on this "
                    f"link. A {window} window would have carried {cap_tb} TB."
                ),
                technical=(
                    f"Initial sync: {_n(sent)} TB at {pct}% of {link} Gb/s, {xfer} "
                    f"transfer plus {setup} min setup, {_dur(opened)} open. The "
                    f"main trace's {main} implies {need} Gb/s useful, above Dell's "
                    f"{dell_max} Gb/s supported maximum. A {window} window carries "
                    f"{cap_tb} TB."
                ),
                expert=(
                    f"Seed: {_n(sent)} TB, {_dur(opened)} open. {main} would need "
                    f"{need} Gb/s; Dell maximum {dell_max}. {window} carries "
                    f"{cap_tb} TB."
                ),
            ),
            SYNC_REGIONS,
            cost=3,
        )

        days = next_day()
        new_l, new_u = _n(dl * days), _n(du * days)
        add(
            "sealed",
            "The gap closes and stays closed until the next sync",
            L(
                novice=(
                    f"The link is switched off {_dur(opened)} after it opened, and "
                    "the copy in the vault is locked so nobody can change or delete "
                    "it. Production keeps backing up meanwhile: by the next sync it "
                    f"has written {new_l} more terabytes, but only {new_u} of that "
                    "is really new once the repeats are squeezed out. Only that "
                    f"{new_u} will have to cross next time."
                ),
                plain=(
                    f"The link is disabled {_dur(opened)} after it opened and the "
                    "vault's copy is locked. Production keeps backing up: by the "
                    f"next sync it has written {new_l} TB more, of which {new_u} TB "
                    f"is new after deduplication. Only that {new_u} TB crosses "
                    "next time."
                ),
                standard=(
                    f"The link is disabled {_dur(opened)} after it opened, and the "
                    "copy is locked. Production keeps backing up: by the next sync "
                    f"it has written {new_l} TB more, of which {new_u} TB is new "
                    f"after deduplication. Only that {new_u} TB will have to cross."
                ),
                technical=(
                    f"Link disabled after {_dur(opened)}; copy retention-locked. "
                    f"Production adds {new_l} TB logical, {new_u} TB unique before "
                    f"the next sync; only the {new_u} TB replicates."
                ),
                expert=(
                    f"Closed after {_dur(opened)}, locked. Next delta: {new_u} TB "
                    f"unique of {new_l} TB written."
                ),
            ),
            CLOSED_REGIONS,
        )

        sync(enforce=False)
        day_open = pos["open"]
        add(
            "daily",
            f"An ordinary day: {_n(pos['sent'])} TB crosses in {_dur(day_open)}",
            daily_text(pos["sent"], day_open),
            SYNC_REGIONS,
            cost=2,
        )

        next_day()
        ratio = f["ratio"]
        written = _n(round(carries * ratio))
        add(
            "steady",
            f"Gap open {_dur(opened)} for the first copy, then {_dur(day_open)} a day",
            L(
                novice=(
                    f"From here on the gap is open about {_dur(day_open)} in every "
                    "24 hours and shut the rest of the time. The long opening was "
                    f"the first copy, {_dur(opened)}, and it happens once. A "
                    f"{window} window on this link can carry up to {cap_tb} "
                    f"terabytes of new data a day, which at this story's {ratio} to "
                    f"1 is about {written} terabytes of written data. A day that "
                    "changes more than that needs a longer window, or the vault's "
                    "copy falls behind. The big-change scenario shows both."
                ),
                plain=(
                    f"After the first copy ({_dur(opened)}, once) the gap is open "
                    f"{_dur(day_open)} a day. A {window} window on this link "
                    f"carries up to {cap_tb} TB of new data, about {written} TB "
                    f"written at this story's {ratio}:1. Beyond that, either the "
                    "window grows or the vault's copy falls behind; the big-change "
                    "scenario shows both."
                ),
                standard=(
                    f"After the first copy the gap is open {_dur(day_open)} in 24 "
                    f"hours and closed for the rest; the {_dur(opened)} opening "
                    f"happens once. A {window} window on this link carries up to "
                    f"{cap_tb} TB of new data a day, about {written} TB of written "
                    f"data at this story's {ratio}:1. A day that changes more than "
                    "that either needs a longer window or leaves the vault's copy "
                    "behind; the big-change scenario shows both."
                ),
                technical=(
                    f"Steady state: {_dur(day_open)} open per 24 h after a one-time "
                    f"{_dur(opened)} seed. Window capacity {cap_tb} TB unique per "
                    f"{window}, about {written} TB logical at {ratio}:1. Larger "
                    "deltas force a longer window or a lagging vault copy."
                ),
                expert=(
                    f"{_dur(day_open)}/day after a {_dur(opened)} seed. {window} "
                    f"carries {cap_tb} TB unique ({written} TB at {ratio}:1)."
                ),
            ),
            CLOSED_REGIONS,
        )
        return trace

    # --- big-change -----------------------------------------------------
    # The vault already holds the first copy; one ordinary day has gone by.
    pos["vault"] = float(pos["stored"])
    pos["t"] += PERIOD_H
    pos["logical"] += dl
    pos["stored"] += du
    sync(enforce=on_overrun == "stop")
    normal_open = pos["open"]
    normal_exp = _n(round(normal_open / PERIOD_H * 100, 1))
    add(
        "normal",
        f"An ordinary day: {_n(pos['sent'])} TB crosses in {_dur(normal_open)}",
        daily_text(pos["sent"], normal_open),
        SYNC_REGIONS,
    )

    next_day()
    changed = round(f["estate"] * change_pct / 100)
    pos["stored"] += changed
    waiting = pos["stored"] - pos["vault"]
    estate, cpct = f["estate"], _n(change_pct)
    add(
        "change",
        f"{cpct}% of the estate is rewritten in one day",
        L(
            novice=(
                f"Something big happens in production: a database is reloaded and "
                f"{changed} of the estate's {estate} terabytes are rewritten. "
                "Rewritten data looks nothing like what the appliance already "
                "holds (the twin assumes the worst case, where none of it "
                f"repeats), so tonight's backup adds {changed} terabytes on top "
                f"of the usual {_n(du)}. Now {_n(waiting)} terabytes are waiting to "
                f"cross to the vault, where a normal day has {_n(du)}. A {window} "
                f"window on this link carries {cap_tb}."
            ),
            plain=(
                f"A database reload rewrites {changed} TB of the {estate} TB "
                "estate. The twin assumes none of it matches stored data, so the "
                f"backup adds {changed} TB plus the usual {_n(du)} TB: "
                f"{_n(waiting)} TB waiting to cross instead of {_n(du)}. A "
                f"{window} window on this link carries {cap_tb} TB."
            ),
            standard=(
                f"A database reload rewrites {changed} TB of the {estate} TB "
                "estate. Rewritten data matches nothing already stored (an "
                "assumption: the worst case), so tonight's backup adds "
                f"{changed} TB plus the usual {_n(du)} TB: {_n(waiting)} TB "
                f"waiting to cross, where a normal day has {_n(du)}. On this link "
                f"a {window} window carries {cap_tb} TB."
            ),
            technical=(
                f"{changed} TB of {estate} TB rewritten; assumed fully unique "
                f"(worst case). Delta {_n(waiting)} TB against a normal "
                f"{_n(du)} TB; window capacity {cap_tb} TB per {window}."
            ),
            expert=(
                f"{changed}/{estate} TB rewritten, assumed unique. Delta "
                f"{_n(waiting)} TB; {window} carries {cap_tb} TB."
            ),
        ),
        ["workload-vm", "workload-db", "backup-server", "dd-prod"],
        cost=2,
    )

    sync(enforce=on_overrun == "stop")
    big_open, sent = pos["open"], pos["sent"]
    exp = _n(round(big_open / PERIOD_H * 100, 1))
    if not pos["stopped"]:
        how = (
            "The operator lets the sync run to the end"
            if big_open > window_h
            else "The sync fits the window"
        )
        add(
            "sync",
            f"The sync runs to the end: the gap is open {_dur(big_open)}",
            L(
                novice=(
                    f"{how}. All {_n(sent)} terabytes cross, and the gap is open "
                    f"{_dur(big_open)}: {exp}% of the day, where a normal day is "
                    f"{normal_exp}%. The vault's copy is fully up to date. The "
                    "price is that the vault was reachable for much longer than "
                    "usual on the one day when something unusual was happening in "
                    "production."
                ),
                plain=(
                    f"{how}. All {_n(sent)} TB crosses in {_dur(big_open)}, {exp}% "
                    f"of the day against {normal_exp}% normally. The vault's copy "
                    "is current; the gap was open far longer than usual to get "
                    "it there."
                ),
                standard=(
                    f"{how}. All {_n(sent)} TB crosses in {_dur(big_open)}: {exp}% "
                    f"of the day, against {normal_exp}% on a normal day. The "
                    "vault's copy is current, and the gap was open that much "
                    "longer to make it so."
                ),
                technical=(
                    f"{how}: {_n(sent)} TB in {_dur(big_open)}, exposure {exp}% "
                    f"against {normal_exp}% baseline. Vault copy current."
                ),
                expert=(
                    f"Ran to the end: {_n(sent)} TB, {_dur(big_open)}, {exp}% vs "
                    f"{normal_exp}%."
                ),
            ),
            SYNC_REGIONS,
            cost=3,
        )
        next_day()
        add(
            "settled",
            "An ordinary day again",
            L(
                novice=(
                    f"The next day only the usual {_n(du)} terabyte(s) of new data "
                    "is waiting. Letting the sync finish kept the vault's copy up "
                    f"to date and cost one day with the gap open {_dur(big_open)} "
                    f"instead of {_dur(normal_open)}. Choose the other policy to "
                    "see the window held instead."
                ),
                plain=(
                    f"Next day only the usual {_n(du)} TB is waiting. The vault "
                    f"stayed current, at the cost of one {_dur(big_open)} opening "
                    f"instead of {_dur(normal_open)}."
                ),
                standard=(
                    f"Next day only {_n(du)} TB is waiting again. Extending the "
                    "window kept the vault current and cost one day with the gap "
                    f"open {_dur(big_open)} instead of {_dur(normal_open)}."
                ),
                technical=(
                    f"Back to a {_n(du)} TB delta. Cost of staying current: one "
                    f"{_dur(big_open)} opening against {_dur(normal_open)}."
                ),
                expert=(
                    f"{_n(du)} TB delta again; one {_dur(big_open)} opening "
                    f"instead of {_dur(normal_open)}."
                ),
            ),
            CLOSED_REGIONS,
        )
        return trace

    behind = pos["stored"] - pos["vault"]
    add(
        "sync",
        f"The window holds: the sync stops at {window} with {_n(behind)} TB to go",
        L(
            novice=(
                f"The window is enforced: at {window} the sync is stopped and the "
                f"link is switched off. {_n(sent)} terabytes have crossed and "
                f"{_n(behind)} have not. Dell's Cyber Recovery lists stopping a "
                "sync that overruns its window as a feature. The page read does "
                "not say what happens to the part that crossed, so the twin "
                "assumes the next sync carries on from there. The gap was open "
                f"only {exp}% of the day, but the vault's newest complete copy is "
                "still yesterday's."
            ),
            plain=(
                f"The replication window is enforced and the sync stops at "
                f"{window}: {_n(sent)} TB across, {_n(behind)} TB not. Dell lists "
                "this enforcement as a Cyber Recovery feature; the twin assumes "
                "the next sync continues from what crossed, which the page read "
                f"does not state. Gap open {exp}% of the day; the vault's newest "
                "complete copy is yesterday's."
            ),
            standard=(
                f"The replication window is enforced: the sync is stopped at "
                f"{window}. {_n(sent)} TB has crossed and {_n(behind)} TB has not. "
                "Dell's Cyber Recovery lists this enforcement as a feature; what "
                "happens to a stopped sync's data is not in the page read, so the "
                "twin assumes the next sync carries on from what already crossed. "
                f"The gap was open {exp}% of the day, and the vault's newest "
                "complete copy is yesterday's."
            ),
            technical=(
                f"Window enforced at {window}: {_n(sent)} TB replicated, "
                f"{_n(behind)} TB outstanding. Resume-from-partial is this twin's "
                f"assumption. Exposure {exp}%; newest complete vault copy is the "
                "previous day's."
            ),
            expert=(
                f"Stopped at {window}: {_n(sent)} TB sent, {_n(behind)} TB "
                f"outstanding, {exp}%. Vault copy one day old."
            ),
        ),
        SYNC_REGIONS,
        cost=3,
    )

    day = 0
    while pos["stored"] - pos["vault"] > 1e-9 and day < MAX_CATCHUP_DAYS:
        day += 1
        next_day()
        waiting = pos["stored"] - pos["vault"]
        sync(enforce=True)
        behind = pos["stored"] - pos["vault"]
        if pos["stopped"]:
            add(
                "catchup",
                f"Day {day} after: stopped again, {_n(behind)} TB behind",
                L(
                    novice=(
                        f"Day {day} after the change. {_n(waiting)} terabytes are "
                        "waiting: what was left over plus today's usual "
                        f"{_n(du)}. The window carries {_n(pos['sent'])} and the "
                        f"sync is stopped again, leaving {_n(behind)} behind. The "
                        f"vault has now gone {_days(day + 1)} without a complete "
                        "new copy."
                    ),
                    plain=(
                        f"Day {day} after the change: {_n(waiting)} TB waiting "
                        f"(the remainder plus today's {_n(du)} TB). The window "
                        f"carries {_n(pos['sent'])} TB and stops; {_n(behind)} TB "
                        f"is still behind, {_days(day + 1)} without a complete "
                        "new copy."
                    ),
                    standard=(
                        f"Day {day} after the change. {_n(waiting)} TB is waiting: "
                        f"what was left plus today's {_n(du)} TB. The window "
                        f"carries {_n(pos['sent'])} TB and stops; {_n(behind)} TB "
                        f"is still behind. The vault has had no complete new copy "
                        f"for {_days(day + 1)}."
                    ),
                    technical=(
                        f"Day {day}: {_n(waiting)} TB outstanding including "
                        f"{_n(du)} TB new; {_n(pos['sent'])} TB sent, "
                        f"{_n(behind)} TB remaining. {_days(day + 1)} without a "
                        "complete copy."
                    ),
                    expert=(
                        f"Day {day}: {_n(waiting)} TB waiting, {_n(pos['sent'])} "
                        f"sent, {_n(behind)} behind ({_days(day + 1)})."
                    ),
                ),
                SYNC_REGIONS,
                cost=2,
            )
        else:
            add(
                "catchup",
                f"Day {day} after: the vault catches up in {_dur(pos['open'])}",
                L(
                    novice=(
                        f"Day {day} after the change. The {_n(waiting)} terabytes "
                        f"still waiting fit inside the window: the gap is open "
                        f"{_dur(pos['open'])} and closes by itself. The vault "
                        f"has a complete, current copy again, {_days(day)} after "
                        "the big change."
                    ),
                    plain=(
                        f"Day {day} after the change: the remaining "
                        f"{_n(waiting)} TB fits. The gap is open "
                        f"{_dur(pos['open'])} and the vault's copy is complete "
                        f"again, {_days(day)} late."
                    ),
                    standard=(
                        f"Day {day} after the change. The remaining "
                        f"{_n(waiting)} TB fits: the gap is open "
                        f"{_dur(pos['open'])} and closes on its own. The vault's "
                        f"copy is complete again, {_days(day)} after the change."
                    ),
                    technical=(
                        f"Day {day}: remaining {_n(waiting)} TB replicates in "
                        f"{_dur(pos['open'])}; vault copy complete, {_days(day)} "
                        "late."
                    ),
                    expert=(
                        f"Day {day}: {_n(waiting)} TB in {_dur(pos['open'])}; "
                        f"current again after {_days(day)}."
                    ),
                ),
                SYNC_REGIONS,
                cost=2,
            )

    if pos["stored"] - pos["vault"] > 1e-9:
        # The morning after the last counted day: one more day's data waits.
        next_day()
        behind = pos["stored"] - pos["vault"]
        headroom = carries - du
        more = math.ceil(behind / headroom) if headroom > 1e-9 else 0
        tail = (
            f"At {_n(headroom)} TB a day of headroom it needs about "
            f"{_days(more)} more."
            if more
            else f"It never will: each day adds {_n(du)} TB and the window carries {cap_tb}."
        )
        add(
            "behind",
            f"After {_days(day)} the vault is still {_n(behind)} TB behind",
            L(
                novice=(
                    f"A week of {window} windows has not been enough. Each window "
                    f"carries {cap_tb} terabytes and each day adds {_n(du)} more, "
                    f"so after {_days(day)} the vault is still {_n(behind)} "
                    f"terabytes behind. {tail} Until then the vault's newest "
                    "complete copy is from before the change. The window or the "
                    "link has to grow."
                ),
                plain=(
                    f"After {_days(day)} of {window} windows the vault is still "
                    f"{_n(behind)} TB behind: each window carries {cap_tb} TB and "
                    f"each day adds {_n(du)} TB. {tail} The window or the link has "
                    "to grow."
                ),
                standard=(
                    f"A {window} window on this link carries {cap_tb} TB a day and "
                    f"each day adds {_n(du)} TB, so after {_days(day)} the vault "
                    f"is still {_n(behind)} TB behind. {tail} Until then its newest "
                    "complete copy predates the change; either the window or the "
                    "link has to grow."
                ),
                technical=(
                    f"{cap_tb} TB per {window} against {_n(du)} TB/day growth: "
                    f"{_n(behind)} TB outstanding after {_days(day)}. {tail}"
                ),
                expert=(
                    f"{_n(behind)} TB behind after {_days(day)}; {cap_tb} TB "
                    f"per window, {_n(du)} TB/day new."
                ),
            ),
            CLOSED_REGIONS,
        )
        return trace

    next_day()
    late = _days(day)
    add(
        "settled",
        "An ordinary day again",
        L(
            novice=(
                f"The window never grew past {window}, so the gap was never open "
                f"longer than planned. The price was {late} in which the vault "
                "had no complete copy newer than the day before the change. Had "
                "ransomware struck then, recovery would have started from that "
                "older copy. Choose the other policy to see the window extended "
                "instead."
            ),
            plain=(
                f"The window stayed at {window} throughout. The cost was {late} "
                "with no complete vault copy newer than the day before the "
                "change; an attack in that time would have been recovered from "
                "the older copy."
            ),
            standard=(
                f"The window never grew past {window}. The price was {late} in "
                "which the vault had no complete copy newer than the day before "
                "the change, so an attack in that time would have been recovered "
                "from the older copy."
            ),
            technical=(
                f"Window held at {window}; recovery point in the vault lagged by "
                f"up to {late} plus the normal day."
            ),
            expert=f"Window held at {window}; vault copy lagged {late}.",
        ),
        CLOSED_REGIONS,
    )
    return trace


_COUNTERS_NOTE = L(
    novice=(
        "The time the gap is open is one division: the new data that has to "
        "cross, over the speed of the link, plus a few minutes to open and close "
        "it. The link speeds are Dell's (10 gigabits per second recommended, 25 "
        "the most it supports). The share of the link that carries data, the "
        "setup minutes and the one-hour window are this twin's guesses, shown "
        "above so you can see what the answer rests on. Dell does not publish "
        "this as a sizing method."
    ),
    plain=(
        "Gap open time is the new data to send divided by the link's useful "
        "rate, plus setup. The link rates are Dell's (10 Gb/s recommended, up to "
        "25 Gb/s supported); the efficiency, the setup minutes and the one-hour "
        "window are this twin's estimates. This is not Dell's sizing method."
    ),
    standard=(
        "Gap open time is unique data over the link's useful rate, plus setup. "
        "The link rates are Dell's (10 Gb/s recommended, supported up to 25 "
        "Gb/s); the efficiency, the setup time and the one-hour window are this "
        "twin's estimates, shown above. The division is the twin's arithmetic, "
        "not Dell's sizing method."
    ),
    technical=(
        "T_open = U / (eta x B) + T_setup. B from Dell's reference architecture "
        "(10 Gb/s preferred, 25 Gb/s maximum); eta, T_setup and the window are "
        "estimates. Not a Dell sizing method."
    ),
    expert=(
        "T_open = U/(eta B) + T_setup. B: Dell, 10 to 25 Gb/s. eta, setup, "
        "window: estimates."
    ),
)

SCENARIOS = [
    ScenarioInfo(
        id=TEN_GIG_ID,
        title="How long the gap stays open",
        summary=(
            "The first copy to the vault on a 10 Gb/s link, then an ordinary "
            "day: hours once, then minutes a day."
        ),
        hero="Gap open: 6.3 hours once, then 20 minutes a day (estimates)",
        is_failure=False,
        intro=L(
            novice=(
                "The vault is safe because, almost all the time, nothing is "
                "connected to it. This page works out how much of the time "
                "that is. The answer is one division: how much new data has to "
                "cross, over how fast the link is. The very first copy is the "
                "long one, because everything has to cross. After that only "
                "each day's new data does, and the gap is open for minutes. "
                "Step through and watch the gap row. The link speed is Dell's "
                "recommendation; the other inputs are estimates and are "
                "labelled."
            ),
            plain=(
                "The vault is protected by being unreachable most of the time. "
                "How much of the time is one division: the new data that has to "
                "cross, over the link's useful rate. The first copy takes hours "
                "because everything crosses; after that the gap is open minutes "
                "a day. The link rate is Dell's recommendation and the other "
                "inputs are labelled estimates."
            ),
            standard=(
                "The vault's protection is that it is unreachable most of the "
                "time, and how much of the time is one division: the unique "
                "data that has to cross, over the replication link's useful "
                "rate. The first copy is the long opening, hours on a 10 Gb/s "
                "link; after it only each day's new data crosses, and the gap "
                "is open minutes a day. The link rate is Dell's recommendation; "
                "the other inputs are labelled estimates."
            ),
            technical=(
                "Gap exposure from stated inputs: unique data over the "
                "replication link's useful rate, plus setup. Seeding dominates "
                "(hours at 10 Gb/s); daily deltas take minutes. Link rate per "
                "Dell; efficiency, setup and window are estimates."
            ),
            expert=(
                "Exposure = (U / (eta B) + setup) / 24 h. Seed in hours, daily "
                "delta in minutes at 10 Gb/s. Only B is Dell's."
            ),
        ),
        counters_note=_COUNTERS_NOTE,
        sources=SOURCES,
    ),
    ScenarioInfo(
        id=BIG_CHANGE_ID,
        title="A big change meets the window",
        summary=(
            "One day rewrites a tenth of the estate. Either the window grows "
            "or the vault's copy falls behind."
        ),
        hero="11 TB to cross where a one-hour window carries 3.71 TB (estimates)",
        is_failure=False,
        intro=L(
            novice=(
                "On an ordinary day the gap is open for minutes. This page shows "
                "the unusual day: a database is reloaded, a tenth of the estate "
                "is rewritten, and many times the usual amount of new data is "
                "waiting to cross. Something has to give, and you choose what. "
                "Let the sync run to the end and the gap is open for hours. Hold "
                "the window and the sync is stopped, so the vault's copy is "
                "behind for days. Use the control to see both."
            ),
            plain=(
                "On an ordinary day the gap is open for minutes. Here one day "
                "rewrites a tenth of the estate and many times the usual data "
                "has to cross. Either the sync runs to the end and the gap is "
                "open for hours, or the window is held, the sync is stopped and "
                "the vault's copy lags for days. The control picks which."
            ),
            standard=(
                "The daily increment keeps the gap open for minutes. A day that "
                "rewrites a tenth of the estate puts many times as much unique "
                "data in the queue, and then either the window grows or the "
                "vault's copy falls behind. The control chooses: run the sync "
                "to the end, or hold the window and let Cyber Recovery stop it."
            ),
            technical=(
                "A large delta against a fixed replication window: extend the "
                "window (exposure rises for a day) or enforce it (sync stopped, "
                "vault recovery point lags until the backlog clears)."
            ),
            expert=(
                "Large delta, fixed window: extend (more exposure) or enforce "
                "(lagging vault copy)."
            ),
        ),
        counters_note=_COUNTERS_NOTE,
        sources=SOURCES,
    ),
]
