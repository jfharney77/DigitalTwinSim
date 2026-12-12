"""Pure airflow engine for the Dell PowerEdge R760xd2.

``simulate(build)`` returns the deterministic trace of one build in one
room: the build is read, Dell's tables answer, and then, if the tables allow
it, the air is followed through the box in the order it meets the parts:
the front row of twelve disks, the middle row of twelve behind it, the two
processors, the rear drive module, and out. The fan controller's settled
speed is found first, so every zone is read at the speed the box would
really run at. No FastAPI, no IO, no clock, no randomness (AST-checked).

The one idea: **the drives stand in front of the processors.** Air reaches
the processors only after it has crossed 24 spinning disks, and the rear
disks breathe what the processors leave. So a disk can be the part the fans
are working for, and Dell's limits on the processors and the room follow
from the drives.

The physics, every line a zone balance:

    m_cp           = rho * c_p * CFM_per_fan * fans * duty * flow_fraction
    T_out(zone)    = T_in(zone) + P_zone / m_cp                (bulk air)
    T_disk         = T_air(row) + P_disk * R_disk(x)           (hottest disk)
    T_cpu_inlet    = T_room + (1 + WAKE) * P_disks / m_cp      (the disks' wake)
    T_cpu_case     = T_cpu_inlet + P_cpu * R_hs(x)
    exhaust        = T_room + P_system / m_cp                  (heat in = heat out)

``x`` is the air through the box as a fraction of what six fans move through
an open chassis at full speed; R_disk and R_hs grow as x falls (exponent 0.8).
The controller picks the lowest duty, not below the floor, at which every
protected part is under its limit, and names the part that needed it.

Sourced: the 24 front and middle bays and the rear options, up to six
standard fans, every rule (rules.py), the drive's 10 W maximum workload, its
6 W idle draw and its 60 °C maximum sustained temperature (Oracle's 22 TB
LFF SAS-3 drive specification, the one datasheet that stands for all).
Estimates, each labelled: 22 CFM per fan (R760Thermal's figure), the
impedance of each drive row and the rear cage, the wake factor, the heat-sink
and disk resistances, the rear SSD's 8 W and 70 °C, 140 W of DIMMs, board and
cards, a 60 W A2 GPU, the 30 % fan floor and the 86 °C processor case target.
The impedances, the wake and the processor target were calibrated so the
twin lands on Dell's side of every readable cell of Table 3 and of the A4
185 W bar (tests/test_engine.py); the boundary is Dell's, the mechanism is
the twin's.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit.restrictions import build_ceiling, build_verdict

from .leveling import L
from .models import AirflowState, BuildSummary, RuleLine
from .rules import (
    CONFIG_BY_ID,
    MAX_TDP_W,
    RESTRICTIONS,
    Build,
    check,
    class_for_room,
    part_name,
    parts_of,
)

# --- Sourced ---------------------------------------------------------------
FANS = 6                     # ISM cooling fan specifications: "Up to 6" STD fans
FRONT_DRIVES = 12            # product page: front up to 12 x 3.5-inch
MIDDLE_DRIVES = 12           # product page: mid bay up to 12 x 3.5-inch
HDD_BUSY_W = 10.0            # Oracle 22 TB LFF SAS-3 HDD: "10.0 W max workload"
HDD_IDLE_W = round(0.41 * 5 + 0.33 * 12, 2)  # the same table: idle 0.41 A at 5 V, 0.33 A at 12 V
HDD_LIMIT_C = 60.0           # the same page: "Maximum temperature" 60 °C, maximum sustained

# --- Estimates (labelled in the UI and README) -----------------------------
FAN_CFM = 22.0               # per fan at full speed; R760Thermal's fan_cfm_std
RHO_AIR = 1.2                # kg/m³, room air
CP_AIR = 1005.0              # J/(kg K)
CFM_TO_M3S = 0.000471947
W_PER_K_PER_CFM = RHO_AIR * CP_AIR * CFM_TO_M3S
Z_ROW = 0.10                 # impedance of one row of twelve 3.5-inch disks (calibrated)
Z_REAR = {"hdd": 0.80, "ssd4": 0.80, "ssd2": 0.0, "none": 0.0}  # rear cage (calibrated)
WAKE = 1.0                   # the disks' wake at the processors, x bulk rise (calibrated)
HS_BASE_K_PER_W = 0.10       # 2U standard heat sink, conduction part
HS_CONV_K_PER_W = 0.0798     # convection part at full open-box flow; 0.22 K/W at 60 %
DISK_K_PER_W = 0.30          # a 3.5-inch disk's case above its air, at full flow
SSD_W = 8.0                  # a rear 2.5-inch NVMe SSD
SSD_K_PER_W = 0.60
SSD_LIMIT_C = 70.0
OTHER_W = 140.0              # 16 DIMMs at about 5 W, board, PERC and NIC
GPU_W = 60.0                 # NVIDIA A2, the top of its power range
FAN_FLOOR = 0.30             # the controller's minimum duty
CPU_TARGET_C = 86.0          # processor case target (calibrated, not a datasheet Tcase)
FLOW_EXPONENT = 0.8
BISECT_STEPS = 40

DEFAULT = Build()


class Zones(NamedTuple):
    """Every temperature and watt along the air path at one fan duty."""

    duty: float
    flow_fraction: float
    cfm: float
    m_cp: float
    front_air: float
    middle_air: float
    cpu_inlet: float
    cpu_case: float
    rear_air: float
    exhaust: float
    front_disk: float
    middle_disk: float
    rear_disk: float | None
    rear_limit: float | None
    front_w: float
    middle_w: float
    cpu_w: float
    other_w: float
    rear_w: float
    system_w: float


def zone_rise(n_drives: int, drive_w: float, m_cp: float) -> float:
    """The bulk air rise across one row: ``n * P / (m_dot c_p)``, K."""
    return n_drives * drive_w / m_cp


def m_cp_for(duty: float, flow_fraction: float = 1.0) -> float:
    """W/K for six fans at ``duty`` with the build's flow fraction."""
    return FANS * FAN_CFM * duty * flow_fraction * W_PER_K_PER_CFM


def rear_kind(build: Build) -> str:
    if not build.rear:
        return "none"
    cfg = CONFIG_BY_ID[build.config]
    if cfg.rear_kind == "hdd":
        return "hdd"
    return "ssd4" if cfg.rear_drives == 4 else "ssd2"


def flow_fraction(build: Build) -> float:
    """The air through this build at full speed, as a fraction of an open box."""
    return 1.0 / (1.0 + 2 * Z_ROW + Z_REAR[rear_kind(build)])


def heat_sink_k_per_w(x: float) -> float:
    return HS_BASE_K_PER_W + HS_CONV_K_PER_W / x ** FLOW_EXPONENT


def zones(build: Build, duty: float) -> Zones:
    """The steady air path for ``build`` at one fan duty (0 to 1)."""
    f = flow_fraction(build)
    x = f * duty
    m_cp = m_cp_for(duty, f)
    room = float(build.room_c)
    front_w = FRONT_DRIVES * HDD_BUSY_W
    middle_w = MIDDLE_DRIVES * HDD_BUSY_W
    front_air = room + zone_rise(FRONT_DRIVES, HDD_BUSY_W, m_cp)
    middle_air = front_air + zone_rise(MIDDLE_DRIVES, HDD_BUSY_W, m_cp)
    disk_self = HDD_BUSY_W * DISK_K_PER_W / x ** FLOW_EXPONENT
    cpu_inlet = room + (1 + WAKE) * (front_w + middle_w) / m_cp
    cpu_case = cpu_inlet + build.tdp * heat_sink_k_per_w(x)
    cpu_w = 2.0 * build.tdp
    other_w = OTHER_W + (GPU_W if build.gpu == "a2" else 0.0)
    rear_air = middle_air + (cpu_w + other_w) / m_cp
    kind = rear_kind(build)
    cfg = CONFIG_BY_ID[build.config]
    if kind == "hdd":
        rear_w = cfg.rear_drives * HDD_BUSY_W
        rear_disk, rear_limit = rear_air + disk_self, HDD_LIMIT_C
    elif kind in ("ssd4", "ssd2"):
        rear_w = cfg.rear_drives * SSD_W
        rear_disk = rear_air + SSD_W * SSD_K_PER_W / x ** FLOW_EXPONENT
        rear_limit = SSD_LIMIT_C
    else:
        rear_w, rear_disk, rear_limit = 0.0, None, None
    system_w = front_w + middle_w + cpu_w + other_w + rear_w
    exhaust = rear_air + rear_w / m_cp
    return Zones(
        duty, f, FANS * FAN_CFM * duty * f, m_cp, front_air, middle_air, cpu_inlet, cpu_case,
        rear_air, exhaust, front_air + disk_self, middle_air + disk_self, rear_disk, rear_limit,
        front_w, middle_w, cpu_w, other_w, rear_w, system_w,
    )


def margins(z: Zones) -> dict[str, float]:
    """Each protected part's temperature minus its limit, K (positive = over)."""
    out = {
        "cpu": z.cpu_case - CPU_TARGET_C,
        "front-disk": z.front_disk - HDD_LIMIT_C,
        "middle-disk": z.middle_disk - HDD_LIMIT_C,
    }
    if z.rear_disk is not None and z.rear_limit is not None:
        out["rear-disk"] = z.rear_disk - z.rear_limit
    return out


def _worst(z: Zones) -> tuple[str, float]:
    m = margins(z)
    # Ties go to the order the air meets the parts, which dict order keeps.
    part = max(m, key=lambda k: m[k])
    return part, m[part]


def settle(build: Build) -> tuple[float, str]:
    """The controller's steady duty and the part that sets it.

    The lowest duty in [FAN_FLOOR, 1] at which every protected part is under
    its limit. "floor" when the floor already holds them; "over-limit" when
    even full speed does not (the duty is then 1)."""
    part, over = _worst(zones(build, 1.0))
    if over > 0:
        return 1.0, "over-limit"
    part, over = _worst(zones(build, FAN_FLOOR))
    if over <= 0:
        return FAN_FLOOR, "floor"
    lo, hi = FAN_FLOOR, 1.0
    for _ in range(BISECT_STEPS):
        mid = (lo + hi) / 2
        if _worst(zones(build, mid))[1] > 0:
            lo = mid
        else:
            hi = mid
    return hi, _worst(zones(build, hi))[0]


def judge(build: Build) -> BuildSummary:
    """Dell's tables on one build in its room, then the twin's airflow."""
    build = check(build)
    parts = parts_of(build)
    cls = class_for_room(build.room_c)
    verdict = build_verdict(RESTRICTIONS, parts, cls)
    ceiling = build_ceiling(RESTRICTIONS, parts)
    lines = []
    for part in parts:
        v = build_verdict(RESTRICTIONS, [part], cls)
        lines.append(RuleLine(part=part, name=part_name(part), verdict=v.verdict if v.refused
                              else (f"max:{v.limit_c:g}" if v.limit_part else "std"),
                              note=v.note or "no restriction at this class", table=v.table or v.limit_table,
                              refused=v.refused))
    cfg = CONFIG_BY_ID[build.config]
    if verdict.refused:
        refused = True
        reason = (f"At {build.room_c} °C (ASHRAE {cls}) the tables refuse the "
                  f"{part_name(verdict.part)}: {verdict.note}.")
    elif verdict.limit_c is not None and verdict.limit_c < build.room_c:
        refused = True
        who = part_name(verdict.limit_part) if verdict.limit_part else f"class {cls}"
        reason = (f"The {who} holds this build to {verdict.limit_c:g} °C, and the room "
                  f"is {build.room_c} °C.")
    else:
        refused = False
        reason = f"Dell's tables allow this build at {build.room_c} °C (ASHRAE {cls})."
    duty, setter = (0.0, "") if refused else settle(build)
    return BuildSummary(
        tdp_watts=build.tdp, config=cfg.id, config_label=cfg.label, configuration=cfg.configuration,
        rear_fitted=build.rear, rear_label=cfg.rear if build.rear else "no rear module",
        rear_kind=rear_kind(build), rear_drives=cfg.rear_drives if build.rear else 0,
        gpu=build.gpu, dimm_gb=build.dimm_gb, boss=build.boss, psus=build.psus,
        room_c=build.room_c, ashrae=cls,
        ceiling_c=None if ceiling.refused else round(ceiling.sea_level_c, 1),
        ceiling_part=part_name(ceiling.part) if ceiling.part else "",
        ceiling_note=ceiling.note, ceiling_table=ceiling.table,
        lines=lines, refused=refused, reason=reason,
        sets_fans=setter, fan_duty_pct=round(100 * duty, 1),
        over_limit=setter == "over-limit",
    )


SETTER_NAME = {
    "cpu": "a processor", "front-disk": "a front-row disk", "middle-disk": "a middle-row disk",
    "rear-disk": "a rear disk", "floor": "nothing (the fans sit at their floor)",
    "over-limit": "nothing can: a part is over its limit at full speed", "": "",
}


def _r(v: float | None) -> float | None:
    return None if v is None else round(v, 1)


def _state(step: int, phase: str, label: str, description: str, regions: list[str],
           build: Build, z: Zones | None, reached: int, setter: str, elapsed: int,
           cost: int = 1) -> AirflowState:
    """One step. ``reached`` counts the zones the air has crossed so far
    (0 none, 1 front, 2 middle, 3 processors, 4 rear, 5 out)."""
    if z is None:
        return AirflowState(
            step=step, phase=phase, label=label, description=description, active_regions=regions,
            inlet_c=float(build.room_c), fan_duty_pct=0.0, airflow_cfm=0.0, m_cp_w_per_k=0.0,
            front_air_c=None, middle_air_c=None, cpu_inlet_c=None, cpu_case_c=None, rear_air_c=None,
            exhaust_c=None, front_disk_c=None, middle_disk_c=None, rear_disk_c=None,
            front_drives_watts=0.0, middle_drives_watts=0.0, cpu_watts=0.0, other_watts=0.0,
            rear_drives_watts=0.0, system_watts=0.0, cpu_margin_k=None, disk_margin_k=None,
            sets_fans=setter, elapsed_seconds=elapsed, cycle_cost=cost,
        )
    m = margins(z)
    disk = [v for k, v in m.items() if k != "cpu" and
            (k == "front-disk" and reached >= 1 or k == "middle-disk" and reached >= 2
             or k == "rear-disk" and reached >= 4)]
    return AirflowState(
        step=step, phase=phase, label=label, description=description, active_regions=regions,
        inlet_c=float(build.room_c), fan_duty_pct=round(100 * z.duty, 1), airflow_cfm=round(z.cfm, 1),
        m_cp_w_per_k=round(z.m_cp, 2),
        front_air_c=_r(z.front_air) if reached >= 1 else None,
        middle_air_c=_r(z.middle_air) if reached >= 2 else None,
        cpu_inlet_c=_r(z.cpu_inlet) if reached >= 3 else None,
        cpu_case_c=_r(z.cpu_case) if reached >= 3 else None,
        rear_air_c=_r(z.rear_air) if reached >= 4 else None,
        exhaust_c=_r(z.exhaust) if reached >= 5 else None,
        front_disk_c=_r(z.front_disk) if reached >= 1 else None,
        middle_disk_c=_r(z.middle_disk) if reached >= 2 else None,
        rear_disk_c=_r(z.rear_disk) if reached >= 4 else None,
        front_drives_watts=z.front_w if reached >= 1 else 0.0,
        middle_drives_watts=z.middle_w if reached >= 2 else 0.0,
        cpu_watts=z.cpu_w if reached >= 3 else 0.0,
        other_watts=z.other_w if reached >= 3 else 0.0,
        rear_drives_watts=z.rear_w if reached >= 4 else 0.0,
        system_watts=round(z.front_w * (reached >= 1) + z.middle_w * (reached >= 2)
                           + (z.cpu_w + z.other_w) * (reached >= 3) + z.rear_w * (reached >= 4), 1),
        cpu_margin_k=_r(CPU_TARGET_C - z.cpu_case) if reached >= 3 else None,
        disk_margin_k=_r(-max(disk)) if disk else None,
        sets_fans=setter, elapsed_seconds=elapsed, cycle_cost=cost,
    )


ALL_REGIONS = ["drives-front", "drives-mid", "fans", "cpu1", "cpu2", "dimms1", "dimms2",
               "drives-rear", "riser", "boss", "psus"]


def _build_step(build: Build, s: BuildSummary) -> AirflowState:
    rear = s.rear_label if build.rear else "no rear drive module"
    gpu = ", an NVIDIA A2 GPU" if build.gpu == "a2" else ""
    label = f"The build: 24 disks in front of two {build.tdp} W processors"
    desc = L(
        novice=(
            f"Here is the server as it was ordered. Twelve large hard disks sit at "
            f"the front, and twelve more sit in a second row right behind them. "
            f"Behind the disks are the fans, and behind the fans are two processors, "
            f"each one using up to {build.tdp} watts. At the back there is {rear}{gpu}. "
            f"Air goes in at the front and out at the back, so it has to pass all "
            f"24 disks before it reaches the processors. The room is {build.room_c} °C."
        ),
        standard=(
            f"{s.config_label}: 12 front and 12 middle 3.5-inch disks, two {build.tdp} W "
            f"Xeon processors, {rear}{gpu}, {build.dimm_gb} GB DIMMs, "
            f"{'no BOSS' if build.boss == 'none' else build.boss + ' GB BOSS-N1'}, "
            f"{build.psus} PSU{'s' if build.psus > 1 else ''}, in a {build.room_c} °C room. "
            f"Air enters at the front and crosses both rows of disks before it reaches "
            f"the processors."
        ),
        expert=f"{s.config_label}; 24 x 3.5-inch HDD, 2 x {build.tdp} W, {rear}{gpu}; room {build.room_c} °C.",
    )
    return _state(0, "build", label, desc, ALL_REGIONS, build, None, 0, "", 0)


def _rules_step(build: Build, s: BuildSummary) -> AirflowState:
    regions = []
    for line in s.lines:
        head = line.part.split("@")[0]
        regions += {"rear": ["drives-rear"], "gpu-a2": ["riser"], "dimm-96": ["dimms1", "dimms2"],
                    "boss-480": ["boss"], "boss-960": ["boss"], "psu-single": ["psus"]}.get(
            head, ["cpu1", "cpu2"] if head.startswith("cpu") else [])
    if s.refused:
        label = "Dell's tables refuse this build in this room"
        desc = L(
            novice=(
                f"Before the server is switched on, Dell's own tables are checked. "
                f"They say no. {s.reason} The tables are Dell's, and the twin "
                f"does not run a build Dell does not support, so the story stops here."
            ),
            standard=f"{s.reason} The trace stops here: the twin runs only what Dell's tables allow.",
            expert=f"Refused. {s.reason}",
        )
        return _state(1, "rules", label, desc, regions or ["cpu1", "cpu2"], build, None, 0, "", 60)
    ceiling = (f"The highest room the tables allow this build is {s.ceiling_c:g} °C"
               + (f", set by the {s.ceiling_part}" if s.ceiling_part else "") + ".")
    label = f"Dell's tables allow it at {build.room_c} °C"
    desc = L(
        novice=(
            f"Before the server is switched on, Dell's own tables are checked. They "
            f"list which parts may be used in which room. {s.reason} {ceiling} "
            f"Dell also never lets this server take processors above {MAX_TDP_W} watts."
        ),
        standard=(
            f"{s.reason} {ceiling} Table 3 stops every configuration at 185 W and "
            f"configuration 1 at 150 W."
        ),
        expert=f"Allowed at {build.room_c} °C ({s.ashrae}). Ceiling {s.ceiling_c:g} °C.",
    )
    return _state(1, "rules", label, desc, regions or ["cpu1", "cpu2"], build, None, 0, "", 60)


def _run_steps(build: Build, s: BuildSummary) -> list[AirflowState]:
    duty, setter = settle(build)
    z = zones(build, duty)
    pct = f"{100 * duty:.0f} %"
    rise_front = z.front_air - build.room_c
    rise_mid = z.middle_air - z.front_air
    steps: list[AirflowState] = []
    steps.append(_state(
        2, "front-row", f"Room air crosses the front row: +{rise_front:.1f} K",
        L(
            novice=(
                f"The fans pull room air in through the front. First it squeezes past "
                f"twelve disks, each using {HDD_BUSY_W:g} watts while busy. That warms "
                f"the air by {rise_front:.1f} degrees, to {z.front_air:.1f} °C. The "
                f"hottest of these disks runs at about {z.front_disk:.1f} °C. The disk "
                f"maker allows {HDD_LIMIT_C:g} °C."
            ),
            standard=(
                f"At the settled {pct} fan duty the air through the box is "
                f"{z.cfm:.0f} CFM ({z.m_cp:.1f} W/K). Twelve disks at {HDD_BUSY_W:g} W "
                f"raise it {rise_front:.1f} K to {z.front_air:.1f} °C; the hottest "
                f"front disk is at {z.front_disk:.1f} °C against a {HDD_LIMIT_C:g} °C limit."
            ),
            expert=f"Front row: +{rise_front:.2f} K at {z.m_cp:.1f} W/K; disk {z.front_disk:.1f} °C.",
        ),
        ["drives-front"], build, z, 1, "", 120,
    ))
    steps.append(_state(
        3, "middle-row", f"The middle row breathes the front row's air: {z.middle_air:.1f} °C",
        L(
            novice=(
                f"Right behind the first row is a second row of twelve disks. They do "
                f"not get room air. They get the air the first row has already warmed, "
                f"and they warm it again, to {z.middle_air:.1f} °C. So the middle disks "
                f"always run hotter than the front ones: about {z.middle_disk:.1f} °C here."
            ),
            standard=(
                f"The middle row's inlet is the front row's outlet. Another "
                f"{rise_mid:.1f} K takes the air to {z.middle_air:.1f} °C, and the hottest "
                f"middle disk sits at {z.middle_disk:.1f} °C: the same disk, the same "
                f"watts, {z.middle_disk - z.front_disk:.1f} K hotter than its twin in front."
            ),
            expert=f"Middle row inlet = front outlet; air {z.middle_air:.1f} °C, disk {z.middle_disk:.1f} °C.",
        ),
        ["drives-mid"], build, z, 2, "", 180,
    ))
    steps.append(_state(
        4, "processors", f"The processors sit in the disks' wake: case {z.cpu_case:.1f} °C",
        L(
            novice=(
                f"Now the air reaches the two processors. It is not mixed, room-temperature "
                f"air. It is the stream that just came off the disks, and the processors "
                f"sit right in its warm wake, at about {z.cpu_inlet:.1f} °C. Each processor "
                f"turns {build.tdp} watts into heat, and its heat sink runs at "
                f"{z.cpu_case:.1f} °C. The twin's limit for it is {CPU_TARGET_C:g} °C."
            ),
            standard=(
                f"The processors meet the disks' wake, not mixed air: {z.cpu_inlet:.1f} °C "
                f"at the heat sinks (the bulk air is {z.middle_air:.1f} °C). At "
                f"{build.tdp} W each, the case reaches {z.cpu_case:.1f} °C against the twin's "
                f"calibrated {CPU_TARGET_C:g} °C target. The drive wall also cuts the "
                f"airflow: this build moves {100 * z.flow_fraction:.0f} % of what an open box would."
            ),
            expert=(
                f"CPU inlet {z.cpu_inlet:.1f} °C (wake x{1 + WAKE:g}); case {z.cpu_case:.1f} °C "
                f"vs {CPU_TARGET_C:g}; flow fraction {z.flow_fraction:.2f}."
            ),
        ),
        ["cpu1", "cpu2", "dimms1", "dimms2"], build, z, 3, "", 240,
    ))
    if z.rear_disk is not None:
        kind = "disks" if rear_kind(build) == "hdd" else "SSDs"
        rear_label = f"The rear {kind} breathe the processors' exhaust: {z.rear_disk:.1f} °C"
        rear_desc = L(
            novice=(
                f"Last come the drives at the back. By now the air has carried the "
                f"heat of 24 disks and two processors, and it is {z.rear_air:.1f} °C. The "
                f"rear drives sit in that air, so they run at about {z.rear_disk:.1f} °C, "
                f"close to their {z.rear_limit:g} °C limit."
            ),
            standard=(
                f"The rear module sits in the processors' exhaust: {z.rear_air:.1f} °C "
                f"air, rear {kind} at {z.rear_disk:.1f} °C against {z.rear_limit:g} °C. "
                f"(Where the module sits in the air path is the twin's reading of Dell's "
                f"name for it; Dell's figures were not read for it.)"
            ),
            expert=f"Rear air {z.rear_air:.1f} °C; rear {kind} {z.rear_disk:.1f} / {z.rear_limit:g} °C.",
        )
        rear_regions = ["drives-rear"]
    else:
        rear_label = f"No rear module: the exhaust leaves at {z.rear_air:.1f} °C"
        rear_desc = L(
            novice=(
                f"This build has no drives at the back, so nothing sits in the hot air "
                f"behind the processors. It leaves the server at {z.rear_air:.1f} °C."
            ),
            standard=(
                f"No rear drive module: the processors' exhaust, {z.rear_air:.1f} °C, "
                f"meets nothing else that has a limit."
            ),
            expert=f"No rear module; air after the processors {z.rear_air:.1f} °C.",
        )
        rear_regions = ["psus"]
    steps.append(_state(5, "rear-module", rear_label, rear_desc, rear_regions, build, z, 4, "", 300))

    who = SETTER_NAME[setter]
    if setter in ("front-disk", "middle-disk", "rear-disk"):
        lit = {"front-disk": ["drives-front"], "middle-disk": ["drives-mid"],
               "rear-disk": ["drives-rear"]}[setter]
        label = f"A disk sets the fans: {who} holds them at {pct}"
        desc = L(
            novice=(
                f"The fans speed up until every part is cool enough, and no faster. "
                f"In this server the part that decides is not a processor. It is "
                f"{who}. It needs the fans at {pct}. At that speed the processors still "
                f"have {CPU_TARGET_C - z.cpu_case:.1f} degrees to spare. The disks, not "
                f"the chips, are what the fans are working for."
            ),
            standard=(
                f"The controller settles at {pct}, the lowest duty at which every part is "
                f"under its limit, and the part that needs it is {who}, not a processor: "
                f"the processors have {CPU_TARGET_C - z.cpu_case:.1f} K in hand. In a box "
                f"built around its drives, a disk can be what sets the fans."
            ),
            expert=(
                f"Fans {pct}, set by {who}; CPU margin {CPU_TARGET_C - z.cpu_case:.1f} K."
            ),
        )
    elif setter == "cpu":
        lit = ["cpu1", "cpu2"]
        label = f"A processor sets the fans at {pct}"
        desc = L(
            novice=(
                f"The fans speed up until every part is cool enough, and no faster. "
                f"Here the part that decides is a processor: it needs the fans at {pct}. "
                f"The disks are all below their limit at that speed."
            ),
            standard=(
                f"The controller settles at {pct}, set by the processors; the hottest "
                f"disk has {_disk_room(z):.1f} K in hand."
            ),
            expert=f"Fans {pct}, set by the CPU; disk margin {_disk_room(z):.1f} K.",
        )
    elif setter == "floor":
        lit = ["fans"]
        label = f"Nothing needs more than the fan floor ({pct})"
        desc = L(
            novice=(
                f"Every part is cool enough even with the fans at their slowest, "
                f"{pct}. No part is asking for more air."
            ),
            standard=f"Every protected part is under its limit at the {pct} floor.",
            expert=f"At floor {pct}.",
        )
    else:
        part, over = _worst(z)
        lit = ["fans"]
        label = f"Full speed is not enough: {SETTER_NAME[part]} is {over:.1f} K over"
        desc = L(
            novice=(
                f"Even with every fan at full speed, {SETTER_NAME[part]} is still "
                f"{over:.1f} degrees too hot in the twin's air. Dell's tables allowed "
                f"this build, so here the twin's simple airflow disagrees with Dell. "
                f"Trust Dell's tables; the twin's numbers are estimates."
            ),
            standard=(
                f"At 100 % the twin's air still leaves {SETTER_NAME[part]} {over:.1f} K "
                f"over its limit. The tables allow this build, so the twin's estimated "
                f"mechanism disagrees with Dell here; the tables win."
            ),
            expert=f"100 % insufficient: {part} +{over:.1f} K (twin vs tables).",
        )
    steps.append(_state(6, "fans-settle", label, desc, lit + ["fans"] if "fans" not in lit else lit,
                        build, z, 4, setter, 600, cost=3))
    steps.append(_state(
        7, "exhaust", f"Heat in equals heat out: {z.system_w:.0f} W leave at {z.exhaust:.1f} °C",
        L(
            novice=(
                f"All the heat the server makes, {z.system_w:.0f} watts, leaves in the "
                f"air out of the back. That air is {z.exhaust - build.room_c:.1f} degrees "
                f"warmer than the room. Nothing is lost: every watt that goes in comes "
                f"out as heat."
            ),
            standard=(
                f"Exhaust {z.exhaust:.1f} °C: the room plus {z.system_w:.0f} W divided by "
                f"{z.m_cp:.1f} W/K. Disks {z.front_w + z.middle_w + z.rear_w:.0f} W, "
                f"processors {z.cpu_w:.0f} W, the rest {z.other_w:.0f} W; every watt in "
                f"leaves in the air."
            ),
            expert=f"Exhaust = inlet + {z.system_w:.0f} W / {z.m_cp:.1f} W/K = {z.exhaust:.1f} °C.",
        ),
        ["psus", "fans"], build, z, 5, setter, 660,
    ))
    return steps


def _disk_room(z: Zones) -> float:
    m = margins(z)
    return -max(v for k, v in m.items() if k != "cpu")


def simulate(build: Build = DEFAULT) -> list[AirflowState]:
    """One build in one room, as pure data. A refused build ends at the rules step."""
    s = judge(build)
    steps = [_build_step(build, s), _rules_step(build, s)]
    if not s.refused:
        steps += _run_steps(build, s)
    return steps
