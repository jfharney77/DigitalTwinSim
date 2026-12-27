"""The power cut (TI-117): the single point the hero counter leaves out is
the wall.

Pure, like ``engine.py``: no IO, no timers, no randomness. It plays the
traced build (or any build) through one loss of mains power, with or without
a UPS (uninterruptible power supply, a battery between the wall socket and
the server's cord), and keeps the same ledgers as the year.

The times are minutes from the moment the mains fails. The sequence is

    working -> cut -> (on battery -> clean shutdown | dead)
            -> power returns -> recovered

and the outcome is one of ``rode-through``, ``shut-down-cleanly`` or
``stopped-hard``.

What is read from Dell and what is assumed is listed in ``CUT_CONSTANTS``.
The battery is modelled as a fixed amount of energy drawn at a fixed power.
A real battery gives less at a high draw and loses capacity with age; no
runtime curve is modelled, because there is no source here for one.
"""

from __future__ import annotations

from typing import NamedTuple

from . import engine
from .leveling import L
from .models import (
    Build,
    Constant,
    CutRow,
    CutSummary,
    OfficeState,
    ScenarioInfo,
)

SCENARIO_ID = "power-cut"

#: The T160 manual's System Security page (summarised).
T160_SECURITY = "https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/system-security?guid=guid-3bf4d3b1-646c-45ca-839f-0fc5fee0d41f&lang=en-us"
#: Dell's iDRAC9 guide, read for the R650xs, not for the T160 (summarised).
IDRAC_AC_RECOVERY = "https://www.dell.com/support/manuals/en-us/poweredge-r650xs/idrac9_7.xx_ug/configure-ac-power-recovery?guid=guid-90fe0cd5-c44a-4943-8187-88f52d5b527c&lang=en-us"

CUT_CHOICES = (240, 2)
UPS_CHOICES = (0, 100, 1000)
RESTART_CHOICES = ("last", "on")
DEFAULT_CUT_MINUTES = 240
DEFAULT_UPS_WH = 0
DEFAULT_RESTART = "last"
#: The battery of the table's "with a UPS" row.
TABLE_UPS_WH = 100
TABLE_CUTS = (2, 240)

UPS_EFFICIENCY = 0.85
SHUTDOWN_MINUTES = 5.0
BOOT_MINUTES = 5.0
BUTTON_WAIT_MINUTES = 30.0
#: Dell: the host does not power on for at least 90 s after AC is applied.
HOST_DELAY_MINUTES = 1.5

#: The cut starts on an illustrative office day.
CUT_DAY = 100
CUT_HOUR = 2400.0

RODE = "rode-through"
CLEAN = "shut-down-cleanly"
HARD = "stopped-hard"

_EST = "estimate"

CUT_CONSTANTS: list[Constant] = [
    Constant(name="Host power-on delay after AC returns", value=90, unit="s (minimum)",
             estimated=False,
             source=T160_SECURITY + " (the host waits for the iDRAC root of trust)"),
    Constant(name="AC Power Recovery default taken as Last (1 = yes)", value=1, unit="",
             estimated=True,
             source=_EST + ": the T160 manual lists the setting without a default; Dell's iDRAC9 guide, "
             "read for the R650xs, names Last (" + IDRAC_AC_RECOVERY + ")"),
    Constant(name="UPS efficiency on battery", value=UPS_EFFICIENCY, unit="(share of the energy delivered)",
             estimated=True, source=_EST + ": no UPS model is named"),
    Constant(name="UPS usable energy, the table's row", value=TABLE_UPS_WH, unit="Wh",
             estimated=True,
             source=_EST + ": a size chosen to cover a 2 minute cut and not a 4 hour one"),
    Constant(name="Clean shutdown", value=SHUTDOWN_MINUTES, unit="min", estimated=True,
             source=_EST + ": operating system and services stopping; depends on what runs"),
    Constant(name="Power button to services back", value=BOOT_MINUTES, unit="min", estimated=True,
             source=_EST + ": self-test, boot and services; Dell publishes no figure"),
    Constant(name="Wait for someone to press the button", value=BUTTON_WAIT_MINUTES, unit="min",
             estimated=True,
             source=_EST + ": only when AC Power Recovery is Last and the server was shut down before "
             "the mains came back"),
]


def ride_through_minutes(usable_wh: float, wall_watts: float) -> float:
    """Minutes a UPS with this usable energy carries this draw. 0 Wh is no
    UPS. A straight energy-over-power figure, not a battery curve."""
    if usable_wh < 0:
        raise ValueError("usable energy cannot be negative")
    if wall_watts <= 0:
        raise ValueError("the draw must be positive")
    return usable_wh * UPS_EFFICIENCY / wall_watts * 60.0


class CutPlan(NamedTuple):
    """When things happen, in minutes from the mains failing."""

    cut_minutes: float
    ups_wh: int
    restart: str
    wall_watts: int
    ride_minutes: float
    outcome: str
    #: When the server stops serving; None if it never does.
    down_at: float | None
    #: When it has finished shutting down (equal to down_at on a hard stop).
    off_at: float | None
    #: When it has both mains power and a finished shutdown.
    back_at: float
    #: When services are back.
    up_at: float | None
    needs_a_person: bool

    @property
    def downtime_minutes(self) -> float:
        return 0.0 if self.down_at is None else self.up_at - self.down_at


def plan(build: Build, cut_minutes: float, ups_wh: int, restart: str = DEFAULT_RESTART) -> CutPlan:
    """One build through one cut. The load is the office-hours load.

    A UPS that has software on the server starts the shutdown when the
    battery has just enough left for it, so a cut that ends before then is
    ridden through. It is assumed to switch its outlet off once the server
    is down and on again when the mains returns, so AC Power Recovery sees a
    loss and a return of power.
    """
    if cut_minutes <= 0:
        raise ValueError("a cut has a length")
    if restart not in RESTART_CHOICES:
        raise ValueError(f"unknown AC Power Recovery setting {restart!r}")
    wall = engine.wall_watts_for(build.psu, sum(engine.LOAD_WORK))
    ride = ride_through_minutes(ups_wh, wall)
    start = max(0.0, ride - SHUTDOWN_MINUTES)
    if ride > 0 and cut_minutes <= start:
        return CutPlan(cut_minutes, ups_wh, restart, wall, ride, RODE,
                       None, None, cut_minutes, None, False)
    clean = ride > 0 and (ride >= SHUTDOWN_MINUTES or cut_minutes <= ride)
    if clean:
        down, off = start, start + SHUTDOWN_MINUTES
    else:
        down = off = ride
    back = max(cut_minutes, off)
    # "Last" returns the server to the state it lost power in. After a clean
    # shutdown that state is off, so somebody has to press the button.
    person = clean and restart == "last"
    wait = BUTTON_WAIT_MINUTES if person else HOST_DELAY_MINUTES
    return CutPlan(cut_minutes, ups_wh, restart, wall, ride, CLEAN if clean else HARD,
                   down, off, back, back + wait + BOOT_MINUTES, person)


# --- the trace ---------------------------------------------------------------


def _mins(m: float) -> str:
    if m >= 120:
        return f"{m / 60:.3g} hours"
    return f"{m:.3g} minutes"


class _Beat(NamedTuple):
    phase: str
    t: float
    server_state: str
    load: tuple[int, int, int]
    lit: list[str]
    label: str
    description: str
    cycle_cost: int = 1


_ON_BATTERY = [r for r in engine.RUNNING if r != engine.OUTLET]
_WAITING_BOOT = [engine.OUTLET, engine.PSU, "idrac"]


def _working(p: CutPlan) -> _Beat:
    return _Beat(
        "working", -1.0, "running", engine.LOAD_WORK, engine.RUNNING,
        f"Office hours: {p.wall_watts} W through the one cord",
        L(
            novice=(
                "An ordinary working day. The server is doing its job and "
                f"takes {p.wall_watts} watts from the wall socket through its "
                "one cord (an illustrative figure). Nothing inside it is "
                "broken and nothing is about to break. The next thing to fail "
                "is not part of the server at all: it is the mains "
                "electricity of the building."
            ),
            standard=(
                f"Office hours, and {p.wall_watts} W at the wall "
                "(illustrative). The counter of parts with no spare reads "
                "two, the supply and the processor. It counts parts of the "
                "server, so it leaves out the one thing outside the chassis "
                "that everything here depends on: the socket."
            ),
            expert=f"Office load, {p.wall_watts} W wall. Mains not on the exposed list.",
        ),
        3,
    )


def _cut(p: CutPlan) -> _Beat:
    if p.ride_minutes == 0:
        return _Beat(
            "cut", 0.0, "down", engine.LOAD_OFF, [],
            "The mains fails: the server stops where it was",
            L(
                novice=(
                    "The power goes off in the building. There is no battery "
                    "between the wall and the server, so it stops in the "
                    "middle of whatever it was doing. Its two copies of the "
                    "data do not help, a spare power supply in the cupboard "
                    "does not help, and a second server plugged into the "
                    "same socket would have stopped at the same instant."
                ),
                standard=(
                    "The mains fails and there is no UPS. The server stops "
                    "mid-write, with no shutdown. The S160 mirror, a spare "
                    "supply on the shelf and a second T160 on the same "
                    "socket change nothing: each protects against a part "
                    "failing, and no part failed."
                ),
                expert="AC lost, no UPS. Hard stop. Mirror, cold spare and second node irrelevant.",
            ),
            3,
        )
    return _Beat(
        "cut", 0.0, "running", engine.LOAD_WORK, _ON_BATTERY,
        "The mains fails: the UPS battery takes the cord",
        L(
            novice=(
                "The power goes off in the building. A UPS, a box with a "
                "battery in it, sits between the wall and the server and "
                "takes over at once, so the server does not notice. The "
                f"battery here holds enough for about {_mins(p.ride_minutes)} "
                "at this load. That is an estimate, and an old battery holds "
                "less than a new one."
            ),
            standard=(
                f"The mains fails and the UPS carries the {p.wall_watts} W "
                f"draw. {p.ups_wh} Wh of usable energy gives about "
                f"{_mins(p.ride_minutes)} (an estimate: energy divided by "
                "draw, with a fixed efficiency). A battery is itself a part "
                "that fails with age, and no runtime curve is modelled. The "
                "UPS is drawn nowhere on the map; the cord is fed by it."
            ),
            expert=(
                f"On battery: {p.ups_wh} Wh at {p.wall_watts} W, "
                f"~{_mins(p.ride_minutes)} by energy over draw."
            ),
        ),
        2,
    )


def _on_battery(p: CutPlan) -> _Beat:
    until = p.cut_minutes if p.outcome == RODE else min(p.cut_minutes, p.down_at)
    return _Beat(
        "onbattery", until / 2, "running", engine.LOAD_WORK, _ON_BATTERY,
        "On battery: still serving",
        L(
            novice=(
                "The office is dark but the server is still working, because "
                "the battery is feeding it. The battery is running down all "
                "the time. The question is whether the power comes back "
                "before it is nearly empty."
            ),
            standard=(
                "Still serving, on the battery. The UPS software on the "
                "server watches what is left and starts a shutdown while "
                f"there is still {_mins(SHUTDOWN_MINUTES)} of battery to "
                "finish it in (the shutdown time is an estimate)."
            ),
            expert=f"Serving on battery; shutdown reserve {_mins(SHUTDOWN_MINUTES)}.",
        ),
        3,
    )


def _clean_shutdown(p: CutPlan) -> _Beat:
    return _Beat(
        "cleanshutdown", p.off_at, "off", engine.LOAD_OFF, [],
        "The battery is nearly empty: a clean shutdown",
        L(
            novice=(
                "Before the battery runs out, the UPS tells the server to "
                "shut down properly, the way a person would: programs close, "
                "files are written out, then it switches off. The office has "
                "no server from the moment this starts."
            ),
            standard=(
                "The UPS software shuts the server down while the battery "
                "can still finish the job, and the UPS then switches its "
                "outlet off (an assumption about how the UPS is set up). "
                "Downtime starts when the shutdown starts, "
                f"{_mins(p.down_at)} into the cut. The data is left in a "
                "consistent state."
            ),
            expert=f"Graceful shutdown from t+{_mins(p.down_at)}; outlet then dropped (assumed).",
        ),
        2,
    )


def _dead(p: CutPlan) -> _Beat:
    if p.ride_minutes > 0:
        label = "The battery is empty before the server can shut down"
        text = L(
            novice=(
                "The battery was too small, or too worn, to give the server "
                "time to shut down. It stops in the middle of its work, as if "
                "there had been no battery at all."
            ),
            standard=(
                f"The battery lasts about {_mins(p.ride_minutes)}, less than "
                f"the {_mins(SHUTDOWN_MINUTES)} a shutdown takes here, so the "
                "server stops hard."
            ),
            expert=f"Runtime {_mins(p.ride_minutes)} < shutdown {_mins(SHUTDOWN_MINUTES)}: hard stop.",
        )
    else:
        label = "Dead: nothing runs until the mains returns"
        text = L(
            novice=(
                "Everything is dark, including the small management computer "
                "that lets head office look at the server from far away. "
                "Nothing inside or beside the server can shorten this. Only "
                "the building's power coming back can."
            ),
            standard=(
                "Nothing is lit, iDRAC9 included. No spare part shortens "
                "this wait: it ends when the mains returns. What a hard stop "
                "leaves on the mirrored drives is shown as state unknown, "
                "because no Dell document read for this twin describes what "
                "S160 does after an unexpected power loss."
            ),
            expert="Dark, iDRAC included. Post-hard-stop S160 state: unknown (no document read).",
        )
    return _Beat("dead", p.off_at if p.ride_minutes > 0 else p.cut_minutes / 2,
                 "down", engine.LOAD_OFF, [], label, text, 4)


def _power_returns(p: CutPlan) -> _Beat:
    if p.outcome == RODE:
        return _Beat(
            "powerreturns", p.cut_minutes, "running", engine.LOAD_WORK, engine.RUNNING,
            "The mains returns before the battery runs low",
            L(
                novice=(
                    "The power comes back while the battery still has plenty "
                    "left. The server never stopped. The office may not have "
                    "noticed anything except the lights."
                ),
                standard=(
                    f"The mains returns {_mins(p.cut_minutes)} after it "
                    "failed, inside what the battery could carry with a "
                    "shutdown still in reserve. No downtime."
                ),
                expert=f"AC back at t+{_mins(p.cut_minutes)}: rode through.",
            ),
        )
    if p.needs_a_person:
        return _Beat(
            "powerreturns", p.back_at, "standby", engine.LOAD_STANDBY, _WAITING_BOOT,
            "The mains returns and the server stays off",
            L(
                novice=(
                    "The power is back, but the server does not start. It was "
                    "switched off properly before, and its setting says to go "
                    "back to how it was, which is off. Somebody has to press "
                    "the button, or start it over the network."
                ),
                standard=(
                    "Power is back and the server sits in standby. AC Power "
                    "Recovery is at Last, which returns it to its state "
                    "before the loss: off, after a clean shutdown. It waits "
                    f"{_mins(BUTTON_WAIT_MINUTES)} (an estimate) for someone "
                    "to start it, at the button or through iDRAC9. Setting "
                    "it to On removes the wait."
                ),
                expert=(
                    "AC Power Recovery = Last after graceful shutdown: stays off; "
                    f"manual start assumed after {_mins(BUTTON_WAIT_MINUTES)}."
                ),
            ),
            3,
        )
    return _Beat(
        "powerreturns", p.back_at, "standby", engine.LOAD_STANDBY, _WAITING_BOOT,
        "The mains returns: the server starts itself",
        L(
            novice=(
                "The power comes back. The management computer inside wakes "
                "first and checks itself, which takes at least a minute and "
                "a half, and then the server switches on without anyone "
                "touching it. After that it still has to start up."
            ),
            standard=(
                "Power is back. iDRAC9 completes its root-of-trust check "
                "first, so the host does not power on for at least 90 "
                "seconds (Dell's T160 manual), and then starts unaided: "
                + ("AC Power Recovery is On." if p.restart == "on"
                   else "AC Power Recovery is at Last and the server was running when it lost power.")
            ),
            expert=(
                "AC back; >= 90 s iDRAC RoT hold, then unaided power-on "
                f"({'On' if p.restart == 'on' else 'Last, was running'})."
            ),
        ),
        2,
    )


def _recovered(p: CutPlan) -> _Beat:
    down = p.downtime_minutes
    if p.outcome == RODE:
        return _Beat(
            "recovered", p.cut_minutes + 1, "running", engine.LOAD_WORK, engine.RUNNING,
            "Rode through: no downtime",
            L(
                novice=(
                    "The office lost no server time at all. The battery now "
                    "has to charge again, and until it has, a second power "
                    "cut would find it partly empty."
                ),
                standard=(
                    "No hours lost. The battery recharges afterwards; a "
                    "second cut before it is full would find less in it, "
                    "which this trace does not model."
                ),
                expert="0 h down. Recharge and repeat cuts not modelled.",
            ),
        )
    if p.outcome == CLEAN:
        label = f"Back after a clean shutdown: {_mins(down)} without the server"
        text = L(
            novice=(
                "The server is working again. It was away for "
                f"{_mins(down)} (illustrative), but it closed its files "
                "properly first, so nothing was cut off in the middle."
            ),
            standard=(
                f"Services are back. Downtime {_mins(down)} (illustrative), "
                "counted from the start of the shutdown. The battery bought "
                "an orderly stop, and nothing on the server's own parts list "
                "did."
            ),
            expert=f"Up; {_mins(down)} down, clean.",
        )
    else:
        label = f"Back after a hard stop: {_mins(down)} without the server"
        text = L(
            novice=(
                "The server is working again after "
                f"{_mins(down)} (illustrative). It was stopped in the middle "
                "of its work. This page does not claim to know what state "
                "that left the two disk drives in, because no Dell document "
                "read for it says."
            ),
            standard=(
                f"Services are back. Downtime {_mins(down)} (illustrative): "
                "the whole cut and then the restart. The mirror's state is "
                "shown as unknown; check it, and check the files."
            ),
            expert=f"Up; {_mins(down)} down, hard stop. Array state unknown.",
        )
    return _Beat("recovered", p.up_at, "running", engine.LOAD_IDLE, engine.RUNNING, label, text)


def _beats(p: CutPlan) -> list[_Beat]:
    beats = [_working(p), _cut(p)]
    if p.ride_minutes > 0:
        if p.outcome == RODE:
            beats.append(_on_battery(p))
        elif p.down_at > 0:
            beats.append(_on_battery(p))
        if p.outcome == CLEAN:
            beats.append(_clean_shutdown(p))
        elif p.outcome == HARD:
            beats.append(_dead(p))
    else:
        beats.append(_dead(p))
    beats += [_power_returns(p), _recovered(p)]
    return beats


def simulate_cut(
    cut_minutes: int = DEFAULT_CUT_MINUTES,
    ups_wh: int = DEFAULT_UPS_WH,
    restart: str = DEFAULT_RESTART,
    build: Build = engine.TRACED_BUILD,
) -> list[OfficeState]:
    """The traced build through one power cut."""
    p = plan(build, cut_minutes, ups_wh, restart)
    one_drive = len(engine.exposed_points(engine.ONE_DRIVE_BUILD))
    exposed = engine.exposed_points(build)
    headroom = engine.ambient_headroom(build.ambient_class, engine.ROOM_C)
    states: list[OfficeState] = []
    clock = 0.0
    stopped_hard = False
    for step, beat in enumerate(_beats(p)):
        if beat.phase == "working":
            hours, minutes = CUT_HOUR - 1.0 / 60, 0.0
        else:
            hours, minutes = CUT_HOUR + beat.t / 60.0, beat.t
        clock = max(clock, hours)
        down = 0.0
        if p.down_at is not None and minutes >= p.down_at and beat.phase != "working":
            down = (min(minutes, p.up_at) - p.down_at) / 60.0
        out = p.down_at is not None and beat.phase in {"cut", "cleanshutdown", "dead", "powerreturns"} and (
            beat.server_state != "running"
        )
        stopped_hard = stopped_hard or (p.outcome == HARD and beat.server_state == "down")
        standby, host, peripheral = beat.load
        dc = standby + host + peripheral
        wall = engine.wall_watts_for(build.psu, dc)
        eff, published = engine.efficiency(build.psu, dc) if dc else (0.0, True)
        array = "optimal" if build.mirrored else "none"
        if stopped_hard:
            array = "unknown"
        states.append(OfficeState(
            step=step,
            phase=beat.phase,
            label=beat.label,
            description=beat.description,
            active_regions=list(beat.lit),
            server_state=beat.server_state,
            exposed_single_points=len(exposed),
            exposed=exposed,
            exposed_regions=engine.exposed_region_ids(build),
            exposed_one_drive=one_drive,
            downtime_hours=down,
            unplanned_downtime_hours=down,
            planned_downtime_hours=0.0,
            outage="unplanned" if out else "none",
            standby_watts=standby,
            host_watts=host,
            peripheral_watts=peripheral,
            dc_watts=dc,
            wall_watts=wall,
            conversion_loss_watts=wall - dc,
            load_percent=round(engine.load_percent(build.psu, dc), 1),
            efficiency_percent=round(eff, 1),
            efficiency_published=published,
            kwh_per_year=engine.kwh_per_year(wall),
            room_temp_c=engine.ROOM_C,
            ambient_limit_c=engine.AMBIENT[build.ambient_class][1],
            ambient_headroom_c=headroom,
            in_spec=headroom >= 0,
            drives_healthy=build.data_drives,
            array_state=array,
            elapsed_days=CUT_DAY,
            elapsed_hours=clock,
            cycle_cost=beat.cycle_cost,
        ))
    return states


def summary(cut_minutes: int, ups_wh: int, restart: str, build: Build = engine.TRACED_BUILD) -> CutSummary:
    p = plan(build, cut_minutes, ups_wh, restart)
    return CutSummary(
        cut_minutes=cut_minutes,
        ups_wh=ups_wh,
        restart=restart,
        wall_watts=p.wall_watts,
        ride_minutes=round(p.ride_minutes, 1),
        outcome=p.outcome,
        downtime_minutes=round(p.downtime_minutes, 1),
    )


def cut_rows(restart: str = DEFAULT_RESTART) -> list[CutRow]:
    """Every build through a 2 minute and a 4 hour cut with no UPS, and the
    traced build again behind one."""
    cases = [(b.id, b.name, b, 0) for b in engine.BUILDS]
    cases.append((
        "with-ups", f"The traced build behind a UPS with {TABLE_UPS_WH} Wh usable",
        engine.TRACED_BUILD, TABLE_UPS_WH,
    ))
    rows = []
    for row_id, name, build, ups_wh in cases:
        short, long = (plan(build, cut, ups_wh, restart) for cut in TABLE_CUTS)
        rows.append(CutRow(
            id=row_id, name=name, ups_wh=ups_wh,
            short_outcome=short.outcome,
            short_downtime_hours=short.downtime_minutes / 60.0,
            long_outcome=long.outcome,
            long_downtime_hours=long.downtime_minutes / 60.0,
        ))
    return rows


def intro_title() -> str:
    return L(
        novice="The one thing with no spare that the counter leaves out: the power from the wall",
        standard="A power cut: the single point outside the chassis is the socket",
        expert="Mains loss: ride-through, clean shutdown or hard stop",
    )


def intro() -> str:
    return L(
        novice=(
            "A small office loses its electricity now and then. No spare part "
            "inside or beside the server helps with that. A UPS, which is a "
            "battery that sits between the wall and the server, helps for as "
            "long as its charge lasts, and lets the server switch off "
            "properly. Choose how long the cut lasts, how big the battery is, "
            "and whether the server starts by itself afterwards."
        ),
        standard=(
            "The mirrored pair, the spare supply and a second T160 on the same "
            "socket do nothing about a power cut. A UPS does, while its "
            "battery lasts, and turns a hard stop into a clean shutdown. "
            "Choose the cut, the battery and the BIOS setting that decides "
            "whether the server starts by itself when the power returns."
        ),
        expert=(
            "Vary cut length, UPS usable Wh and AC Power Recovery. Cold "
            "spares and a second node on the same feed do not help."
        ),
    )


def scenario_infos() -> list[ScenarioInfo]:
    return [ScenarioInfo(
        id=SCENARIO_ID,
        title=L(
            novice="The building loses power",
            standard="Power cut",
            expert="Mains loss",
        ),
        summary=L(
            novice=(
                "The mains electricity fails. See what a battery changes and "
                "what spare parts do not."
            ),
            standard="The mains fails, with or without a UPS between the socket and the server.",
            expert="AC loss, UPS optional.",
        ),
        cut_minutes_choices=list(CUT_CHOICES),
        ups_wh_choices=list(UPS_CHOICES),
        restart_choices=list(RESTART_CHOICES),
    )]
