"""Pure branch-office-year engine for the PowerEdge T160.

``simulate()`` returns the deterministic trace of one year of a small tower
server at a branch office: delivered, plugged in, powered on, idle, working,
shut in a hot closet for a summer afternoon, stopped by a failed power
supply, repaired, then carried through a failed drive by a mirror. Same
purity rule as every other twin in this repo: no FastAPI, no IO, no timers,
no randomness. The frontend owns the playback clock; each ``OfficeState`` is
plain data. ``cycle_cost`` marks the long stages so the UI dwells on them.

The T160 has one cabled power supply, one processor and cabled drives. Dell
lists no redundant supply for it. So the ledgers that matter are not the
ones a rack server keeps. Four run through the trace:

1. ``exposed_single_points``: the parts whose single failure stops the
   server, computed from the build and the health of its drives on every
   step. The supply and the processor are always on the list, so it never
   reads less than two.
2. ``downtime_hours``: hours of outage so far, unplanned and planned.
3. ``wall_watts`` and ``kwh_per_year``: the DC load divided by the supply's
   efficiency at that share of its rating, from Dell's own efficiency table.
4. ``ambient_headroom_c``: the limit of the ASHRAE class the box was
   ordered for, minus the temperature of the air it breathes.

``run(build)`` produces the same year's numbers for any build, and
``build_rows()`` runs it on six, which is how the page compares a mirrored
pair with a single drive, a part by courier with a spare on the shelf, and
an A2 box with an A4 box in the same closet.

What is sourced and what is not. Sourced, from Dell's PowerEdge T160
Technical Guide (Rev. A03, December 2024) and Installation and Service
Manual: one cabled AC supply, 300 W Bronze or 500 W Platinum; the
efficiency targets at 20%, 50% and 100% load (Table 27); the ASHRAE A2, A3
and A4 ranges and the A3/A4 restrictions; cabled drives, S160 software RAID
and BOSS-N1; the replacement procedures, which begin by shutting the system
down. Illustrative, and marked ``estimated`` in ``CONSTANTS``: every DC
wattage, every repair, swap and restore time, the closet temperature, the
split of the year into working and idle hours, and the days on which
things fail. Not published by Dell and not invented here: efficiency below
20% load. The engine holds the 20% figure there and sets
``efficiency_published`` False, which makes the kWh a best case. A fitted
loss curve is available as ``loss_model="fitted"`` (DCI-369) and is served by
``/api/losscurve``; the trace does not use it.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit import eightyplus
from twinkit.psuloss import LossFit, efficiency as fitted_efficiency, fit_loss

from .leveling import L
from .models import AmbientRow, Build, BuildRow, Constant, OfficeState, PsuRow

TECH_GUIDE = "https://edshop.edsystem.cz/fileshare/products/datasheet/del/poweredge-t160-technical-guide%28818610%29.pdf"

# --- region ids (anatomy.py draws them) --------------------------------------

OUTLET = "wall-outlet"
PSU = "psu"
ROOM = ["room-intake", "room-exhaust"]
DRIVES = ["drive-1", "drive-2"]
DIMMS = ["dimm-1", "dimm-2"]
RUNNING = [
    OUTLET, PSU, "idrac", "cpu", *DIMMS, "fan-std", *ROOM, *DRIVES,
    "sata-s160", "lom",
]

# --- Dell's two power supplies (Technical Guide, Tables 15 and 27) ----------


class PsuSpec(NamedTuple):
    name: str
    efficiency_class: str
    rated_watts: int
    heat_btu_per_hour: int
    max_amps_low_line: float
    max_amps_high_line: float
    #: Efficiency targets at 115 V AC, percent, at 20%, 50% and 100% load.
    #: The 10% column of Dell's table is blank for both units.
    targets: tuple[float, float, float]


def _targets(grade: str) -> tuple[float, float, float]:
    """Dell's Table 27 targets for a unit, in percent at 20, 50 and 100% load.

    Dell's figures are the 80 PLUS minimums for the unit's class at 115 V
    internal, so they are read from twinkit's 80 PLUS table (DCI-275);
    ``tests/test_engine.py`` pins them to Dell's table as printed."""
    row = eightyplus.certified(grade, "115v-internal")
    at20, at50, at100 = (round(100.0 * row[x], 1) for x in (0.20, 0.50, 1.00))
    return (at20, at50, at100)


PSU_SPECS: dict[str, PsuSpec] = {
    "300W": PsuSpec("300 W", "Bronze", 300, 1250, 4.6, 2.3, _targets("bronze")),
    "500W": PsuSpec("500 W", "Platinum", 500, 1920, 7.0, 3.5, _targets("platinum")),
}

#: Below this share of the rating Dell publishes no efficiency figure.
FIRST_PUBLISHED_LOAD = 20.0


def load_percent(psu: str, dc_watts: int) -> float:
    return 100.0 * dc_watts / PSU_SPECS[psu].rated_watts


#: The loads of Dell's three targets, as shares of the rating.
TARGET_LOADS = (20.0, 50.0, 100.0)

#: What the engine does below 20% load. "hold" keeps the 20% target, which is
#: what the trace and every table of ``/api/office`` use. "fitted" follows a
#: fixed + proportional + I²R loss curve fitted to Dell's three targets
#: (DCI-369, ``twinkit/psuloss.py``): the twin's fit, not a Dell figure.
LOSS_MODELS = ("hold", "fitted")

LOSS_FITS: dict[str, LossFit] = {
    psu: fit_loss(spec.rated_watts, list(zip(TARGET_LOADS, spec.targets)))
    for psu, spec in PSU_SPECS.items()
}


def efficiency(psu: str, dc_watts: int, loss_model: str = "hold") -> tuple[float, bool]:
    """Efficiency in percent at this DC load, and whether Dell publishes it.

    Straight lines between Dell's three targets. Below 20% load the table is
    blank, so the second value is False there. With ``loss_model="hold"``
    (the default, and what the trace uses) the 20% figure is held: real
    supplies lose efficiency as load falls, so this flatters the supply and
    the larger one most. With ``loss_model="fitted"`` the fitted loss curve
    is used below 20% and the published lines from 20% up. A load above the
    rating is a build error.
    """
    if loss_model not in LOSS_MODELS:
        raise ValueError(f"unknown loss model {loss_model!r}")
    spec = PSU_SPECS[psu]
    load = load_percent(psu, dc_watts)
    if load > 100.0:
        raise ValueError(f"{dc_watts} W is more than the {spec.name} supply is rated for")
    at20, at50, at100 = spec.targets
    if load < FIRST_PUBLISHED_LOAD:
        if loss_model == "fitted" and dc_watts > 0:
            return fitted_efficiency(dc_watts, LOSS_FITS[psu]), False
        return at20, False
    if load <= 50.0:
        return at20 + (at50 - at20) * (load - 20.0) / 30.0, True
    return at50 + (at100 - at50) * (load - 50.0) / 50.0, True


def wall_watts_for(psu: str, dc_watts: int, loss_model: str = "hold") -> int:
    if dc_watts == 0:
        return 0
    eff, _ = efficiency(psu, dc_watts, loss_model)
    return round(dc_watts * 100.0 / eff)


HOURS_PER_YEAR = 8760


def kwh_per_year(wall_watts: int) -> int:
    """This draw, held for a whole year."""
    return round(wall_watts * HOURS_PER_YEAR / 1000)


# --- Dell's ambient classes (Technical Guide, Tables 28-30) ------------------

#: class: (minimum °C, maximum °C) at or below 900 m.
AMBIENT = {"A2": (10, 35), "A3": (5, 40), "A4": (5, 45)}


def ambient_headroom(ambient_class: str, room_temp_c: int) -> int:
    return AMBIENT[ambient_class][1] - room_temp_c


# --- illustrative constants --------------------------------------------------

# DC watts, as (standby rail, processor + memory + board, drives + fan).
LOAD_STANDBY = (6, 0, 0)
LOAD_POWERON = (6, 40, 24)
LOAD_POST = (6, 62, 22)
LOAD_IDLE = (6, 34, 20)
LOAD_WORK = (6, 64, 30)
LOAD_CLOSET = (6, 64, 34)   # the same work, the fan turning faster
LOAD_OFF = (0, 0, 0)

ROOM_C = 22
CLOSET_C = 38

WORK_HOURS_PER_YEAR = 2080            # 40 hours a week
IDLE_HOURS_PER_YEAR = HOURS_PER_YEAR - WORK_HOURS_PER_YEAR

#: policy: (hours waiting for a part or a person, hours of work once there).
REPAIR = {
    "next-business-day": (23.0, 1.0),
    "four-hour": (4.0, 1.0),
    "spare-on-shelf": (0.0, 1.0),
    "second-server": (0.0, 2.0),
}
REPAIR_NAME = {
    "next-business-day": "part by next business day",
    "four-hour": "four-hour on-site service",
    "spare-on-shelf": "spare supply on the shelf",
    "second-server": "a second T160 standing by",
}
DRIVE_SWAP_HOURS = 0.5
RESTORE_HOURS = 6.0
REBUILD_HOURS = 6.0

_EST = "estimate"

CONSTANTS: list[Constant] = [
    Constant(name="300 W supply, efficiency at 20% / 50% / 100% load", value=82.0, unit="% (85, 82)",
             estimated=False, source=TECH_GUIDE + " (Table 27, class at 115 V AC)"),
    Constant(name="500 W supply, efficiency at 20% / 50% / 100% load", value=90.0, unit="% (92, 89)",
             estimated=False, source=TECH_GUIDE + " (Table 27, class at 115 V AC)"),
    Constant(name="A2 / A3 / A4 upper limit", value=35, unit="°C (40, 45)",
             estimated=False, source=TECH_GUIDE + " (Tables 28-30, at or below 900 m)"),
    Constant(name="Efficiency below 20% load", value=FIRST_PUBLISHED_LOAD, unit="% load",
             estimated=True,
             source=_EST + ": Dell's table is blank below 20%; the 20% figure is held, which is a best case"),
    Constant(name="DC load, standby", value=sum(LOAD_STANDBY), unit="W", estimated=True,
             source=_EST + ": a management controller on the standby rail; Dell publishes no figure"),
    Constant(name="DC load, idle", value=sum(LOAD_IDLE), unit="W", estimated=True,
             source=_EST + ": one 55 W processor idling, two modules, two 3.5-inch drives; chosen so the 300 W unit sits on its first published point"),
    Constant(name="DC load, office hours", value=sum(LOAD_WORK), unit="W", estimated=True,
             source=_EST + ": the same parts at moderate load; chosen so the 500 W unit sits on its first published point"),
    Constant(name="DC load, office hours in the closet", value=sum(LOAD_CLOSET), unit="W", estimated=True,
             source=_EST + ": office-hours load plus 4 W for a faster fan"),
    Constant(name="Closet air on the summer afternoon", value=CLOSET_C, unit="°C", estimated=True,
             source=_EST + ": a closed closet with no ventilation; picked to sit between the A2 and A3 limits"),
    Constant(name="Working hours in the year", value=WORK_HOURS_PER_YEAR, unit="h", estimated=True,
             source=_EST + ": 40 hours a week for 52 weeks; the other 6,680 hours are idle"),
    Constant(name="Wait for a part, next business day", value=REPAIR["next-business-day"][0], unit="h",
             estimated=True,
             source=_EST + ": a fault mid-afternoon, a part the next afternoon. Dell names the service level; the hours are this twin's"),
    Constant(name="Wait, four-hour on-site service", value=REPAIR["four-hour"][0], unit="h",
             estimated=True, source=_EST + ": the service level's name taken as the wait"),
    Constant(name="Fitting a cabled supply", value=REPAIR["next-business-day"][1], unit="h",
             estimated=True,
             source=_EST + ": Dell's procedure is cover off, board cables out, screws out, slide and lift; no time is published"),
    Constant(name="Moving the work to a second T160", value=REPAIR["second-server"][1], unit="h",
             estimated=True, source=_EST + ": a person swapping drives or restoring last night's copy"),
    Constant(name="Changing a cabled drive", value=DRIVE_SWAP_HOURS, unit="h", estimated=True,
             source=_EST + ": shut down, unplug, shroud off, two cables, carrier out and in"),
    Constant(name="Restoring a lone drive from backup", value=RESTORE_HOURS, unit="h", estimated=True,
             source=_EST + ": depends entirely on the data and the backup; shown so the row is not zero"),
]

# --- builds ------------------------------------------------------------------

TRACED_BUILD = Build(
    id="as-traced",
    name="Mirrored pair, part by next business day",
    psu="300W", ambient_class="A2", data_drives=2, mirrored=True,
    boot="data-drives", repair="next-business-day",
)

ONE_DRIVE_BUILD = Build(
    id="one-drive",
    name="One drive, no RAID",
    psu="300W", ambient_class="A2", data_drives=1, mirrored=False,
    boot="data-drives", repair="next-business-day",
)

BUILDS: list[Build] = [
    TRACED_BUILD,
    ONE_DRIVE_BUILD,
    Build(
        id="spare-on-shelf", name="Mirrored pair, spare supply on the shelf",
        psu="300W", ambient_class="A2", data_drives=2, mirrored=True,
        boot="data-drives", repair="spare-on-shelf",
    ),
    Build(
        id="closet-a4", name="Ordered for the closet: A4, 500 W",
        psu="500W", ambient_class="A4", data_drives=2, mirrored=True,
        boot="data-drives", repair="next-business-day",
    ),
    Build(
        id="all-doubled", name="Everything that can be doubled",
        psu="500W", ambient_class="A2", data_drives=2, mirrored=True,
        boot="boss", repair="spare-on-shelf",
    ),
    Build(
        id="second-server", name="Two T160s, one standing by",
        psu="300W", ambient_class="A2", data_drives=2, mirrored=True,
        boot="data-drives", repair="second-server",
    ),
]

_SUMMARY = {
    "as-traced": "The build the trace follows.",
    "one-drive": "The cheapest way to buy it. The drive joins the list of single points, and its failure is an outage with a restore at the end.",
    "spare-on-shelf": "The same box with a second supply bought and kept in a cupboard. The outage shrinks to the time it takes to fit.",
    "closet-a4": "Ordered with the 45 °C option. In spec on the closet afternoon. BOSS-N1 cannot be fitted in this class.",
    "all-doubled": "BOSS-N1 boot mirror, data mirror, the larger supply and a spare on the shelf. The count still reads two.",
    "second-server": "A whole second server instead of spare parts. Every fault costs a move, and the electricity bill is for two.",
}


def build_problems(build: Build) -> list[str]:
    """What Dell's documents rule out about a build. Empty when it is valid."""
    problems = []
    if build.mirrored and build.data_drives < 2:
        problems.append("a mirror needs two drives")
    if build.boot == "boss" and build.ambient_class in {"A3", "A4"}:
        problems.append("BOSS-N1 is not supported in an ASHRAE A3 or A4 environment")
    return problems


def needs_pcie_fan(build: Build) -> bool:
    """Dell's thermal matrix: a BOSS card, a PCIe card or a 2.5-inch drive
    in the 2.5-inch bay needs the High Performance PCIe fan."""
    return build.boot in {"boss", "single-drive"}


def exposed_points(build: Build, *, mirror_degraded: bool = False) -> list[str]:
    """The parts whose single failure stops this server, by name.

    The power supply and the processor are always here: Dell lists one of
    each and no second. Storage is here only where nothing mirrors it.
    """
    points = ["power supply", "processor"]
    if build.boot == "single-drive":
        points.append("boot drive")
    if build.mirrored:
        if mirror_degraded:
            points.append("the surviving mirror drive")
        points += [f"data drive {i}" for i in range(3, build.data_drives + 1)]
    else:
        points += [f"data drive {i}" for i in range(1, build.data_drives + 1)]
    return points


#: The mirror member the script fails; the other one is then the single point.
MIRROR_FAILED_DRIVE = 2


def exposed_region_ids(
    build: Build, *, mirror_degraded: bool = False,
    failed_drive: int = MIRROR_FAILED_DRIVE,
) -> list[str]:
    """Where each of ``exposed_points`` sits on the map, in the same order
    (DCI-231). The renderer rings these ids and never parses the names.

    A lone boot drive is a 2.5-inch one, so it is the 2.5-inch cage; a
    BOSS-N1 is a mirror itself and is never a single point.
    """
    survivor = 1 if failed_drive == 2 else 2
    where = {
        "power supply": PSU,
        "processor": "cpu",
        "boot drive": "cage-25",
        "the surviving mirror drive": f"drive-{survivor}",
        **{f"data drive {i}": f"drive-{i}" for i in range(1, build.data_drives + 1)},
    }
    return [where[name] for name in exposed_points(build, mirror_degraded=mirror_degraded)]


def failed_region_ids(build: Build, phase: str) -> list[str]:
    """The part that fails on this step, as a region id: empty on every
    step but the two faults."""
    if phase == "psufail":
        return [PSU]
    if phase == "drivefail":
        return [f"drive-{MIRROR_FAILED_DRIVE if build.mirrored else 1}"]
    return []


# --- the year, as numbers, for any build -------------------------------------


class _Row(NamedTuple):
    phase: str
    server_state: str
    load: tuple[int, int, int]
    room_c: int
    day: int
    base_hours: float
    cycle_cost: int = 1


#: The fixed script of the year. Downtime moves the clock after the fault.
_SCRIPT = [
    _Row("delivered", "off", LOAD_OFF, ROOM_C, 0, 0.0),
    _Row("standby", "standby", LOAD_STANDBY, ROOM_C, 0, 0.1),
    _Row("poweron", "running", LOAD_POWERON, ROOM_C, 0, 0.2),
    _Row("post", "running", LOAD_POST, ROOM_C, 0, 0.3),
    _Row("idle", "running", LOAD_IDLE, ROOM_C, 0, 0.5),
    _Row("workday", "running", LOAD_WORK, ROOM_C, 30, 720.0, 5),
    _Row("closet", "running", LOAD_CLOSET, CLOSET_C, 190, 4560.0, 3),
    _Row("psufail", "down", LOAD_OFF, ROOM_C, 200, 4800.0, 3),
    _Row("waiting", "down", LOAD_OFF, ROOM_C, 200, 4800.0, 4),
    _Row("repaired", "running", LOAD_IDLE, ROOM_C, 201, 4800.0),
    _Row("drivefail", "running", LOAD_WORK, ROOM_C, 290, 6960.0, 2),
    _Row("driveswap", "off", LOAD_OFF, ROOM_C, 292, 7008.0, 2),
    _Row("rebuild", "running", LOAD_WORK, ROOM_C, 292, 7008.0),
    _Row("yearend", "running", LOAD_IDLE, ROOM_C, 365, 8760.0),
]

PHASES = [row.phase for row in _SCRIPT]


def run(build: Build) -> list[dict]:
    """The year's numbers for ``build``: one dict of state fields per step."""
    problems = build_problems(build)
    if problems:
        raise ValueError(f"{build.id}: " + "; ".join(problems))
    wait, work = REPAIR[build.repair]
    one_drive = len(exposed_points(ONE_DRIVE_BUILD))
    out = []
    unplanned = planned = 0.0
    for step, row in enumerate(_SCRIPT):
        state, load, outage = row.server_state, row.load, "none"
        healthy = build.data_drives
        array = "optimal" if build.mirrored else "none"
        degraded = False
        hours = row.base_hours
        if row.phase == "psufail":
            outage = "unplanned"
        elif row.phase == "waiting":
            unplanned += wait
            outage = "unplanned"
            hours += wait
        elif row.phase == "repaired":
            unplanned += work
            hours += wait + work
        elif row.phase == "drivefail":
            healthy -= 1
            if build.mirrored:
                array, degraded = "degraded", True
            else:
                array, state, load, outage = "failed", "down", LOAD_OFF, "unplanned"
        elif row.phase == "driveswap":
            if build.mirrored:
                planned += DRIVE_SWAP_HOURS
                array, degraded, outage = "degraded", True, "planned"
                healthy -= 1
                hours += DRIVE_SWAP_HOURS
            else:
                # The same policy brings a drive; a shelf holds a supply only.
                if build.repair == "second-server":
                    gone = work
                else:
                    drive_wait = wait if build.repair == "four-hour" else REPAIR["next-business-day"][0]
                    gone = drive_wait + DRIVE_SWAP_HOURS
                unplanned += gone
                array, state, outage = "failed", "down", "unplanned"
                healthy -= 1
                hours += gone
        elif row.phase == "rebuild":
            if build.mirrored:
                array, degraded = "rebuilding", True
                hours += DRIVE_SWAP_HOURS + REBUILD_HOURS
            elif build.repair == "second-server":
                hours += work + RESTORE_HOURS
            else:
                unplanned += RESTORE_HOURS
                state, load, outage = "down", LOAD_OFF, "unplanned"
                hours = out[-1]["elapsed_hours"] + RESTORE_HOURS
        standby, host, peripheral = load
        dc = standby + host + peripheral
        wall = wall_watts_for(build.psu, dc)
        eff, published = efficiency(build.psu, dc) if dc else (0.0, True)
        exposed = exposed_points(build, mirror_degraded=degraded)
        headroom = ambient_headroom(build.ambient_class, row.room_c)
        out.append(dict(
            step=step,
            phase=row.phase,
            server_state=state,
            exposed_single_points=len(exposed),
            exposed=exposed,
            exposed_regions=exposed_region_ids(build, mirror_degraded=degraded),
            failed_regions=failed_region_ids(build, row.phase),
            exposed_one_drive=one_drive,
            downtime_hours=unplanned + planned,
            unplanned_downtime_hours=unplanned,
            planned_downtime_hours=planned,
            outage=outage,
            standby_watts=standby,
            host_watts=host,
            peripheral_watts=peripheral,
            dc_watts=dc,
            wall_watts=wall,
            conversion_loss_watts=wall - dc,
            load_percent=round(load_percent(build.psu, dc), 1),
            efficiency_percent=round(eff, 1),
            efficiency_published=published,
            kwh_per_year=kwh_per_year(wall),
            room_temp_c=row.room_c,
            ambient_limit_c=AMBIENT[build.ambient_class][1],
            ambient_headroom_c=headroom,
            in_spec=headroom >= 0,
            drives_healthy=healthy,
            array_state=array,
            elapsed_days=row.day,
            elapsed_hours=hours,
            cycle_cost=row.cycle_cost,
        ))
    return out


def year_kwh(psu: str, *, servers: int = 1, loss_model: str = "hold") -> int:
    """A duty-weighted year: working hours at the office load, the rest
    idle. A second server standing by idles all year."""
    work = wall_watts_for(psu, sum(LOAD_WORK), loss_model)
    idle = wall_watts_for(psu, sum(LOAD_IDLE), loss_model)
    wh = WORK_HOURS_PER_YEAR * work + IDLE_HOURS_PER_YEAR * idle
    wh += (servers - 1) * HOURS_PER_YEAR * idle
    return round(wh / 1000)


def _storage_text(build: Build) -> str:
    drives = (
        "two 3.5-inch SATA drives, S160 mirror" if build.mirrored
        else f"{build.data_drives} x 3.5-inch SATA, no RAID"
    )
    boot = {
        "data-drives": "boots from them",
        "single-drive": "boots from one 2.5-inch drive",
        "boss": "boots from a BOSS-N1 mirror",
    }[build.boot]
    return f"{drives}; {boot}"


def build_rows() -> list[BuildRow]:
    rows = []
    for build in BUILDS:
        steps = run(build)
        by = {s["phase"]: s for s in steps}
        after_psu = by["repaired"]["downtime_hours"]
        total = steps[-1]["downtime_hours"]
        rows.append(BuildRow(
            id=build.id,
            name=build.name,
            summary=_SUMMARY[build.id],
            psu=f"{PSU_SPECS[build.psu].name} {PSU_SPECS[build.psu].efficiency_class}",
            ambient_class=build.ambient_class,
            storage=_storage_text(build),
            repair=REPAIR_NAME[build.repair],
            exposed_single_points=steps[0]["exposed_single_points"],
            exposed=steps[0]["exposed"],
            peak_exposed_single_points=max(s["exposed_single_points"] for s in steps),
            psu_fault_down=by["psufail"]["server_state"] == "down",
            psu_fault_hours=after_psu,
            drive_fault_hours=total - after_psu,
            downtime_hours=total,
            unplanned_downtime_hours=steps[-1]["unplanned_downtime_hours"],
            planned_downtime_hours=steps[-1]["planned_downtime_hours"],
            year_kwh=year_kwh(build.psu, servers=2 if build.repair == "second-server" else 1),
            closet_headroom_c=by["closet"]["ambient_headroom_c"],
            closet_in_spec=by["closet"]["in_spec"],
            traced=build.id == TRACED_BUILD.id,
        ))
    return rows


def psu_rows() -> list[PsuRow]:
    rows = []
    idle, work = sum(LOAD_IDLE), sum(LOAD_WORK)
    for psu, spec in PSU_SPECS.items():
        _, idle_pub = efficiency(psu, idle)
        _, work_pub = efficiency(psu, work)
        rows.append(PsuRow(
            id=psu,
            name=spec.name,
            efficiency_class=spec.efficiency_class,
            rated_watts=spec.rated_watts,
            heat_btu_per_hour=spec.heat_btu_per_hour,
            max_amps_low_line=spec.max_amps_low_line,
            max_amps_high_line=spec.max_amps_high_line,
            target_20_percent=spec.targets[0],
            target_50_percent=spec.targets[1],
            target_100_percent=spec.targets[2],
            idle_load_percent=round(load_percent(psu, idle), 1),
            idle_wall_watts=wall_watts_for(psu, idle),
            idle_published=idle_pub,
            work_load_percent=round(load_percent(psu, work), 1),
            work_wall_watts=wall_watts_for(psu, work),
            work_published=work_pub,
            year_kwh=year_kwh(psu),
            year_kwh_is_best_case=not (idle_pub and work_pub),
        ))
    return rows


_AMBIENT_NOTES = {
    "A2": ("standard", "None stated."),
    "A3": (
        "configurator option, 40 °C",
        "BOSS-N1 not supported; no peripheral card above 25 W or not Dell-qualified.",
    ),
    "A4": (
        "configurator option, 45 °C",
        "BOSS-N1 not supported; no peripheral card above 25 W or not Dell-qualified.",
    ),
}


def ambient_rows() -> list[AmbientRow]:
    rows = []
    for cls, (low, high) in AMBIENT.items():
        offered, restrictions = _AMBIENT_NOTES[cls]
        headroom = ambient_headroom(cls, CLOSET_C)
        rows.append(AmbientRow(
            ambient_class=cls, min_c=low, max_c=high, offered_as=offered,
            restrictions=restrictions, closet_temp_c=CLOSET_C,
            closet_headroom_c=headroom, closet_in_spec=headroom >= 0,
        ))
    return rows


# --- the traced build's year, with its prose ---------------------------------

_RUN_NO_D2 = [r for r in RUNNING if r != "drive-2"]

_LIT = {
    "delivered": [],
    "standby": [OUTLET, PSU, "idrac"],
    "poweron": [OUTLET, PSU, "idrac", "cpu", "fan-std", *ROOM],
    "post": RUNNING,
    "idle": RUNNING,
    "workday": RUNNING,
    "closet": RUNNING,
    "psufail": [OUTLET],
    "waiting": [OUTLET],
    "repaired": RUNNING,
    "drivefail": _RUN_NO_D2,
    "driveswap": ["drive-2"],
    "rebuild": RUNNING,
    "yearend": RUNNING,
}

_LABEL = {
    "delivered": "Delivered to the back office, unplugged",
    "standby": "The one cord goes in: standby power only",
    "poweron": "Power button: main rails up, the fan starts",
    "post": "Self-test: one processor, two memory modules, two drives",
    "idle": "Operating system up, idle: the 300 W supply at 20% load",
    "workday": "Office hours: 120 W at the wall, two parts with no spare",
    "closet": "A summer afternoon in the closet: 38 °C, 3 °C over the A2 limit",
    "psufail": "The power supply fails: there is no second one, and the server is down",
    "waiting": "Waiting for the part: 23 hours with nothing running",
    "repaired": "New supply fitted: back up after 24 hours",
    "drivefail": "A drive fails: the mirror carries on, with three single points",
    "driveswap": "A planned half hour off to change the cabled drive",
    "rebuild": "The mirror rebuilds onto the new drive",
    "yearend": "The year's ledger: 24.5 hours down, 24 of them for one part",
}


def _prose() -> dict[str, str]:
    return {
        "delivered": L(
            novice=(
                "This is a server, a computer that runs all day and night for "
                "a whole office. It keeps the shared files and the programs "
                "everyone uses. Most servers are flat boxes bolted into racks "
                "in special rooms. This one is a small tower that stands on "
                "the floor like a desktop PC, and it is sold to shops, "
                "surgeries and branch offices that have no such room and "
                "often nobody on site who looks after computers. The picture "
                "shows it from the side with the cover off, front on the "
                "left. Count the parts as you go: there is one power supply, "
                "one processor and one main fan. The counter called single "
                "points of failure already reads two, before anything is "
                "plugged in, because it is a fact about how the box is built."
            ),
            standard=(
                "The T160 stands in the back office with its cord out. It is "
                "a single-socket 3U tower, 329.5 mm tall and 132.5 mm wide, "
                "drawn from the side with the cover off and the front at the "
                "left: three 3.5-inch drive bays and a 2.5-inch cage, one "
                "processor under its heat sink, four DDR5 sockets, one "
                "standard fan, two PCIe slots and, at the rear, one cabled "
                "power supply. Dell's guide says the system supports one AC "
                "cabled supply and lists no redundant option. This build is a "
                "plain one: a 55 W Xeon E-2434, two 16 GB modules, two SATA "
                "drives mirrored by S160 software RAID, the 300 W Bronze "
                "supply and the standard 10 to 35 °C ambient class. Four "
                "ledgers start here. The first is already not zero: two "
                "parts, the supply and the processor, stop the server if "
                "either fails, and no option changes that."
            ),
            expert=(
                "No AC. 1S 3U tower: E-2434 55 W, 2 x 16 GB, 2 x SATA in S160 "
                "RAID 1, one 300 W Bronze cabled PSU, class A2. Exposed "
                "single points 2 (PSU, processor) by construction."
            ),
        ),
        "standby": L(
            novice=(
                "The power cord goes into the wall. There is only one cord, "
                "because there is only one power supply. The server is still "
                "off, but a small management computer inside it has woken up. "
                "It is called iDRAC9, and it lets someone at head office look "
                "at the machine over the network and switch it on or off "
                "without travelling. It runs on a trickle of power that the "
                "one power supply provides, about 7 watts at the wall here, "
                "which is an illustrative figure. Remember where that trickle "
                "comes from. It matters later."
            ),
            standard=(
                "The one C13 cord goes into the wall and the supply brings up "
                "its standby output. iDRAC9 (integrated Dell Remote Access "
                "Controller), the management controller on the board, boots "
                "on it, and its dedicated network port is how an "
                "administrator somewhere else will see this machine. Nothing "
                "else draws anything. The DC load is 6 W (illustrative), "
                "which is 2% of the supply's rating. Dell publishes "
                "efficiency targets for this supply at 20%, 50% and 100% load "
                "and nothing below, so the engine holds the 20% figure, 82%, "
                "and marks the step as outside the published range: about "
                "7 W at the wall, at best. The management controller's power "
                "comes from the same single supply as everything else."
            ),
            expert=(
                "Standby rail up, iDRAC9 booted. DC 6 W (illustrative), 2% "
                "load, below Dell's first efficiency point: 82% held, ~7 W "
                "wall, flagged unpublished. iDRAC shares the one PSU."
            ),
        ),
        "poweron": L(
            novice=(
                "Someone presses the power button. The power supply switches "
                "on its main output, the processor starts and the fan begins "
                "to turn. The fan pulls the room's air in at the front and "
                "pushes it out at the back, into the same room. A power "
                "supply never passes on all the electricity it takes in. "
                "Some is lost as heat inside it. Here the parts use 70 watts "
                "and the wall gives 85, so 15 watts are lost on the way "
                "(illustrative figures, but the share lost comes from Dell's "
                "own table for this power supply)."
            ),
            standard=(
                "The power button is pressed and the main rails come up. The "
                "processor leaves reset and the standard fan starts, drawing "
                "room air through the chassis and returning it to the room. "
                "The third ledger now has something to show. The DC load is "
                "70 W (illustrative), 23% of the 300 W rating, so the supply "
                "is inside the range Dell publishes: 82% efficient at 20% "
                "load and 85% at 50%, which gives 82.3% here by a straight "
                "line between them. The wall supplies 85 W and 15 W of it is "
                "lost in conversion. The page draws that loss as its own "
                "band, because for a server that idles most of the year it "
                "is a visible part of the bill."
            ),
            expert=(
                "Rails up, fan on. DC 70 W (illustrative) = 23.3% load, "
                "82.3% by interpolation on Dell's targets: 85 W wall, 15 W "
                "conversion loss."
            ),
        ),
        "post": L(
            novice=(
                "Before it starts its operating system the server checks "
                "itself. It tests its two memory modules, finds its two disk "
                "drives and its two network ports. The two drives hold the "
                "same data, each a copy of the other. This is called a "
                "mirror, and it is the one place where this build has a "
                "spare. The picture shows other places where a part could "
                "go but has not been bought: a third drive bay, two memory "
                "sockets, two card slots, a second fan and a small boot "
                "module. They stay dark."
            ),
            standard=(
                "POST (power-on self-test) trains the two fitted UDIMMs and "
                "finds the devices: two 3.5-inch SATA drives on the chipset "
                "controller, the two 1 GbE ports on the board, and nothing "
                "in either PCIe slot. The drives are a RAID 1 pair under "
                "S160, Dell's software RAID, so each holds a full copy and "
                "the operating system boots from the pair. That mirror is "
                "the only redundancy in the build, and it is why the hero "
                "counter reads two and not three. The dark regions are "
                "options left unbought: the third bay, the 2.5-inch cage, "
                "two memory sockets, the BOSS-N1 boot module and the PCIe "
                "fan that Dell requires with it. Draw peaks here at 90 W DC "
                "and 108 W at the wall (illustrative)."
            ),
            expert=(
                "POST: 2 UDIMMs, 2 x SATA on chipset under S160 RAID 1, 2 x "
                "1 GbE LOM, slots empty. The mirror is the build's only "
                "redundancy. Peak 90 W DC, 108 W wall (illustrative)."
            ),
        ),
        "idle": L(
            novice=(
                "The operating system is running and nobody has asked the "
                "server for anything yet. A server like this spends most of "
                "the year waiting, so what it uses while waiting decides "
                "most of the electricity bill. Here the parts use 60 watts "
                "and the wall gives 73 (illustrative). If the server did "
                "nothing else all year, that would be 639 kilowatt-hours. "
                "Dell sells a second, larger and more efficient power "
                "supply for this server. The table under the picture shows "
                "what it would save, and why the honest answer is 'a "
                "little, and nobody has published exactly how little'."
            ),
            standard=(
                "The operating system is up and the server idles, which is "
                "what it will do for most of the year. The DC load is 60 W "
                "(illustrative), exactly 20% of the 300 W supply and so on "
                "its first published point: 82% efficient, 73 W at the wall, "
                "13 W lost. Held for a year that is 639 kWh. This is the "
                "load at which the choice of supply is hardest to judge. "
                "The 500 W Platinum unit is rated 90% at 20% load, but 60 W "
                "is only 12% of its rating, below anything Dell publishes "
                "for it. Holding the 20% figure gives 67 W at the wall, and "
                "that is a best case, because supplies lose efficiency as "
                "load falls. Dell's guide describes this server as "
                "appropriate for a quiet office and gives 4.0 bels of sound "
                "power for its economy build, idle or working."
            ),
            expert=(
                "Idle 60 W DC (illustrative) = 20% of 300 W: 82%, 73 W "
                "wall, 639 kWh/yr if held. Same load is 12% of the 500 W "
                "unit, below its published range: 67 W at best."
            ),
        ),
        "workday": L(
            novice=(
                "A month in, on an ordinary working day. People open files, "
                "the accounts program runs, the server works steadily. This "
                "is the long part of the year and the playback stays on it "
                "longer. The parts use 100 watts and the wall gives 120 "
                "(illustrative). The room is at 22 °C and the server is "
                "allowed up to 35, so there are 13 degrees to spare. Nothing "
                "has gone wrong, and no hours have been lost. Look at the "
                "first counter all the same. It reads two: the power supply "
                "and the processor. Nothing is wrong with either. The "
                "counter is not a fault light. It counts the parts that "
                "have no spare."
            ),
            standard=(
                "Office hours, a month in. The DC load is 100 W "
                "(illustrative), a third of the supply's rating, where it "
                "is 83.3% efficient: 120 W at the wall, 20 W lost. The room "
                "is at 22 °C against the A2 limit of 35 °C, so ambient "
                "headroom is 13 °C. Downtime is zero. Every ledger looks "
                "healthy and the hero counter still reads two, because it "
                "measures exposure and not health: the one power supply and "
                "the one processor. A two-socket tower such as the T560 in "
                "this repo carries two supplies and would count neither. "
                "Here the only choices that move the number are about "
                "storage. With one drive and no RAID it would read three."
            ),
            expert=(
                "Office hours: 100 W DC (illustrative), 33.3% load, 83.3%, "
                "120 W wall. Headroom 13 °C under A2. Downtime 0. Exposed "
                "single points 2: PSU, processor. One drive, no RAID: 3."
            ),
        ),
        "closet": L(
            novice=(
                "Summer. To get the server out of the way, someone moved it "
                "into a closet months ago and shut the door. A closet has no "
                "air conditioning, and everything the server uses turns "
                "into heat in there. On a hot afternoon the air inside "
                "reaches 38 °C (an illustrative figure). This server was "
                "bought in the standard version, which Dell allows to run "
                "in air up to 35 °C. So it is now 3 degrees outside what "
                "it was built for. It is still running, and the picture has "
                "not changed, which is the trouble: nothing tells the "
                "office. Dell sells the same server prepared for 40 or "
                "45 °C. That choice is made when ordering, and the table "
                "below shows the same closet with each."
            ),
            standard=(
                "A summer afternoon. The tower has been moved into a closed "
                "closet, the air it breathes is at 38 °C (illustrative), "
                "and the fan works harder: 104 W DC, 125 W at the wall. The "
                "fourth ledger goes negative. This build is the standard "
                "ASHRAE A2 class, which Dell states as 10 to 35 °C for "
                "continuous operation, so headroom is minus 3 °C and the "
                "step is marked out of specification. The engine does not "
                "claim a failure, because Dell does not publish what "
                "happens above the limit. It claims only what the document "
                "says: this configuration is not rated for this air. The "
                "same closet is inside the A3 option (40 °C) by 2 °C and "
                "the A4 option (45 °C) by 7 °C. Those are order-time "
                "choices and they cost something: in A3 or A4 Dell does not "
                "support the BOSS-N1 boot module or any peripheral card "
                "above 25 W."
            ),
            expert=(
                "Closet at 38 °C (illustrative): 104 W DC, 125 W wall. A2 "
                "limit 35 °C: headroom -3 °C, out of spec. A3 +2 °C, A4 "
                "+7 °C at the same air; A3/A4 exclude BOSS-N1 and cards "
                "above 25 W."
            ),
        ),
        "psufail": L(
            novice=(
                "Back in the office, on day 200, the power supply fails. "
                "The server stops at once. In a bigger server there would "
                "be two power supplies and the second would carry on "
                "without anyone noticing. This server has room for one, "
                "and Dell does not sell a second for it. So the wall socket "
                "is still live, shown lit in the picture, and nothing "
                "behind it is. That includes the small management computer, "
                "which took its trickle of power from the same supply. "
                "Head office cannot see the machine, cannot switch it back "
                "on, and cannot even tell why it has gone quiet. The mirror "
                "of two drives is no help. The data is safe on both. "
                "Nobody can reach it."
            ),
            standard=(
                "Day 200. The power supply fails and the server is down. "
                "This is the step the twin is built around. Dell's guide "
                "says the T160 supports one AC cabled power supply unit, "
                "and its table lists two ratings and no redundant "
                "arrangement. So there is no second supply to take the "
                "load, as there is in the T560 twin, where one cord can be "
                "pulled and the server carries on. The wall socket is still "
                "live and is the only thing lit. Everything inside is dark, "
                "iDRAC9 included: the management controller runs on the "
                "standby output of the same supply, so the tool that would "
                "report the fault to someone off site has gone with it. "
                "That last point is this twin's reasoning from the design, "
                "not a sentence in Dell's guide. The mirror did its job, in "
                "that both drives hold the data, and it makes no "
                "difference. Wall watts are zero and the downtime ledger "
                "starts to run."
            ),
            expert=(
                "Day 200: PSU fault, server down. One cabled PSU, no "
                "redundant option in Dell's table. iDRAC9 dark too (same "
                "standby rail; the twin's inference). RAID 1 intact and "
                "irrelevant. Wall 0 W. Downtime clock starts."
            ),
        ),
        "waiting": L(
            novice=(
                "Somebody notices in the morning, or a customer does. A "
                "call is made and a new power supply is sent. Until it "
                "arrives there is nothing to do, and the office works "
                "without its files. In this trace the part comes the next "
                "business day and the wait is 23 hours (an illustrative "
                "figure; Dell sells next-business-day and four-hour service "
                "levels, and the hours here are this twin's). The playback "
                "lingers on this step because this is what having no spare "
                "costs. The table below shows the same fault with a spare "
                "power supply kept in a cupboard: no wait at all."
            ),
            standard=(
                "Waiting for the part. The downtime ledger is the one that "
                "matters for this server, and here it runs: 23 hours "
                "(illustrative) between the fault and a replacement supply "
                "arriving on a next-business-day service level. Dell's "
                "guide names next-business-day and four-hour on-site "
                "response as options; the hours are this twin's. Nothing "
                "can be done remotely, since iDRAC9 has no power. The "
                "repair-time dial is the real configuration choice for a "
                "box like this. A four-hour contract makes the wait 4 "
                "hours. A spare supply on the shelf makes it zero, and a "
                "supply is one part. The comparison table runs the same "
                "year each way."
            ),
            expert=(
                "23 h wait on a next-business-day part (illustrative; the "
                "service level is Dell's, the hours are not). No iDRAC. "
                "Four-hour: 4 h. Spare on shelf: 0 h."
            ),
        ),
        "repaired": L(
            novice=(
                "The new power supply arrives. Fitting it is not like "
                "changing one in a big server, where it slides out of the "
                "back while the machine runs. Here it is inside the case, "
                "held by screws, with cables going to the main board. "
                "Dell's instructions are to take the cover off, unplug "
                "those cables, undo the screws and slide the old one out. "
                "An hour later (illustrative) the server is running again. "
                "The outage lasted 24 hours in all. The counter of single "
                "points still reads two, because the new power supply is "
                "exactly as alone as the old one."
            ),
            standard=(
                "The replacement supply is fitted and the server boots. "
                "'Cabled' is the word that makes this an hour and not a "
                "minute. A hot-swap supply slides out of the rear of a "
                "running server. This one sits inside the chassis: Dell's "
                "procedure is to shut down and unplug, remove the cover, "
                "disconnect the supply's cables from the system board, "
                "remove its screws, and slide it forward and out. The twin "
                "allows an hour (illustrative). Unplanned downtime now "
                "stands at 24 hours, and the server idles at 73 W as "
                "before. Exposure is unchanged at two. A repair restores "
                "service and leaves the design as it was."
            ),
            expert=(
                "Cabled PSU replaced per Dell's procedure (cover, board "
                "cables, screws): 1 h (illustrative). Unplanned downtime "
                "24 h. Idle 73 W. Exposed single points still 2."
            ),
        ),
        "drivefail": L(
            novice=(
                "Day 290. One of the two disk drives fails. This time "
                "nothing stops. The other drive holds a full copy of "
                "everything and carries on alone, and the office does not "
                "notice. This is what a spare buys, and it is the "
                "difference between this step and the power supply step. "
                "But look at the first counter: it has gone from two to "
                "three. The surviving drive is now a part with no spare. "
                "If it failed before the first is replaced, the data would "
                "be gone. The same box bought with a single drive would be "
                "down now, waiting for a part and then for its backup to "
                "be copied back."
            ),
            standard=(
                "Day 290. One of the mirrored drives fails. The S160 "
                "virtual disk goes to degraded, the surviving drive serves "
                "every read and write, and the server stays up: no "
                "downtime is added. That is the contrast with the supply. "
                "The same kind of event, one part failing, costs nothing "
                "here because this is the one part the owner doubled. The "
                "hero counter moves from two to three, because the "
                "survivor is now a single point of failure until the "
                "mirror is whole again. In the one-drive build the same "
                "day is an outage: wait for a drive, fit it, then restore "
                "from backup, about 29.5 hours in the comparison table "
                "(illustrative)."
            ),
            expert=(
                "Day 290: mirror member fails. S160 RAID 1 degraded, "
                "server up, downtime +0. Exposed single points 2 -> 3 "
                "(surviving drive). One-drive build: outage, ~29.5 h "
                "(illustrative)."
            ),
        ),
        "driveswap": L(
            novice=(
                "The new drive arrives two days later. Changing it means "
                "switching the server off for a short while, because the "
                "drives in this server are cabled. In a bigger server a "
                "drive sits in a tray at the front and can be pulled out "
                "while the machine runs. Here each drive is inside the "
                "case with a power cable and a data cable plugged into it. "
                "Dell's instructions start with shutting the server down "
                "and unplugging it. So the office picks a quiet half hour "
                "(illustrative) and does it then. This is downtime too, "
                "but it is the planned kind: chosen, short, and announced."
            ),
            standard=(
                "The replacement drive arrives and the office schedules "
                "the swap. The drives are cabled, not carried in hot-swap "
                "trays, and Dell's procedure for removing one from the "
                "cage begins with 'Before working inside your system': "
                "shut down and unplug. Then the air shroud comes off, the "
                "power and data cables come off the drive, and the carrier "
                "lifts out. The twin books half an hour (illustrative) as "
                "planned downtime, kept apart from the unplanned hours in "
                "the ledger. Dell's page also notes that a drive may be "
                "changed with the system running where the controller and "
                "the operating system are set up for it. This trace takes "
                "the documented path. Exposure stays at three until the "
                "rebuild is done."
            ),
            expert=(
                "Cabled drive swap per Dell's procedure (shut down, "
                "unplug, shroud, two cables, carrier): 0.5 h planned "
                "(illustrative). Exposed single points 3 until rebuilt."
            ),
        ),
        "rebuild": L(
            novice=(
                "The server is switched back on and starts copying "
                "everything from the good drive onto the new one. This is "
                "called a rebuild and it takes some hours. The office is "
                "working normally while it runs. The first counter still "
                "reads three until the copy is finished, because until "
                "then there is still only one complete copy of the data."
            ),
            standard=(
                "The server is back up and the mirror rebuilds onto the "
                "new drive while the office works: 100 W DC, 120 W at the "
                "wall. The array state is rebuilding, and the hero counter "
                "holds at three until the last block is copied, because a "
                "mirror with one complete member is not yet a mirror. "
                "Total downtime is 24.5 hours: 24 unplanned and 0.5 "
                "planned."
            ),
            expert=(
                "Up, RAID 1 rebuilding, 120 W wall. Exposed single points "
                "3 until complete. Downtime 24.5 h (24 unplanned, 0.5 "
                "planned)."
            ),
        ),
        "yearend": L(
            novice=(
                "The year ends. The mirror is whole again and the first "
                "counter is back to two. Add up the year. The server was "
                "unavailable for 24 and a half hours. Twenty-four of them "
                "came from one failed part, the power supply, which has no "
                "spare and cannot be given one. Half an hour came from the "
                "drive, which did have a spare. The electricity was a "
                "small matter by comparison. And for one afternoon the "
                "server ran in air hotter than it was built for, which "
                "cost nothing that day and which nobody saw. For a small "
                "server with one of everything, the number to plan for is "
                "hours without it."
            ),
            standard=(
                "Day 365. The mirror is optimal and exposure is back to "
                "two. The year's ledger: 24.5 hours of downtime, 24 of "
                "them unplanned and all of those from the one part that "
                "cannot be doubled; one step out of ambient specification; "
                "and about 737 kWh at the wall for a year of 2,080 working "
                "hours and the rest idle (illustrative loads on Dell's "
                "efficiency targets). The comparison table runs the same "
                "year on five other builds. A spare supply on the shelf "
                "cuts the outage from 24 hours to 1. A four-hour contract "
                "would make it 5. The A4 option keeps the closet afternoon "
                "in specification and gives up BOSS-N1. The 500 W Platinum "
                "supply saves about 59 kWh a year at best. Doubling "
                "everything Dell lets you double still leaves the counter "
                "at two."
            ),
            expert=(
                "Year: 24.5 h down (24 unplanned, all PSU), one step out "
                "of A2, ~737 kWh. Spare PSU on shelf: 1 h. A4: closet in "
                "spec, no BOSS-N1. 500 W Platinum: ~59 kWh/yr less at "
                "best. Floor of the counter: 2."
            ),
        ),
    }


def simulate() -> list[OfficeState]:
    """One year of the traced build, from delivery to the ledger, as pure data."""
    prose = _prose()
    return [
        OfficeState(
            label=_LABEL[row["phase"]],
            description=prose[row["phase"]],
            active_regions=list(_LIT[row["phase"]]),
            **row,
        )
        for row in run(TRACED_BUILD)
    ]
