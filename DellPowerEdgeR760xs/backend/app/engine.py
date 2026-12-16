"""Pure engine for the Dell PowerEdge R760xs.

``evaluate(build)`` applies Dell's rule, "the most limiting component" sets
the configuration's ambient limit, to the build's cells of Table 3, through
``twinkit.restrictions.build_ceiling`` (which also applies the extended-
ambient exclusions as A3/A4 refusals). It names every part that ties at the
limit, the fans Table 4 asks for, the 90 % fan cap of a 3.5-inch chassis, the
heat sink, and then tries each single change and reports the one that raises
the limit most. Ties go to whatever gives up least: a change that leaves the
drives alone beats a cage swap, a cage swap that keeps more bays beats one
that keeps fewer, and removing every drive bay is listed but never
recommended. That ranking is the twin's, not Dell's.

``simulate()`` walks six builds, one verdict and one "what to change" step
each. No FastAPI, no IO, no clock, no randomness (AST-checked).
"""

from __future__ import annotations

from twinkit.restrictions import build_ceiling

from .leveling import L
from .models import BuildRequest, Change, PartCell, RoomState, RoomVerdict
from .rules import (
    CONFIG_BY_ID,
    CONFIGS,
    CPU_WATTS,
    CPUS,
    EXCLUSIONS,
    RESTRICTIONS,
    Build,
    check,
    exclusions_of,
    fan_cap_pct,
    fans,
    heat_sink,
    parts_of,
)

#: Which map regions each Table 3 part lights.
PART_REGIONS = {
    "cpu": ["cpu1", "cpu2"], "dimm": ["dimms1", "dimms2"], "gpu": ["gpu-slots"], "boss": ["boss"],
}
KIND_OF = {0: "cpu", 1: "dimm"}


def limit_of(build: Build) -> int | None:
    """The warmest room Dell's tables allow this build, in whole °C; None when refused."""
    ids = [pid for pid, _ in parts_of(build)] + exclusions_of(build)
    c = build_ceiling(RESTRICTIONS, ids)
    return None if c.limit_c is None else int(c.limit_c)


def _kind(pid: str, i: int) -> str:
    if pid.startswith("a2@"):
        return "gpu"
    if pid.startswith("boss@"):
        return "boss"
    return KIND_OF[i]


def _lower_cpu(cpu: str) -> str | None:
    """The highest-power processor in the table below this one's power, or None."""
    lower = [r for r in CPUS if CPU_WATTS[r.id] < CPU_WATTS[cpu]]
    return max(lower, key=lambda r: CPU_WATTS[r.id]).id if lower else None


def _bays_lost(build: Build, config: str) -> tuple[int, bool]:
    """(bays given up, 3.5-inch given up) by swapping the build's cage for ``config``."""
    old, new = CONFIG_BY_ID[build.config], CONFIG_BY_ID[config]
    return max(0, old.bays - new.bays), old.bays35 > 0 and new.bays35 == 0


def _removes_every_drive(build: Build, after: Build) -> bool:
    return CONFIG_BY_ID[build.config].bays > 0 and CONFIG_BY_ID[after.config].bays == 0


def changes(build: Build) -> list[tuple[str, Build]]:
    """Every single change the twin tries, least given up first: drop the BOSS,
    64 GB DIMMs for 96 GB, a second PSU, the next lower processor, drop the
    GPU, then each other drive cage by bays kept (3.5-inch kept breaks a tie,
    then Table 3's column order), with "no backplane" last."""
    out: list[tuple[str, Build]] = []
    if build.boss:
        out.append(("drop the BOSS card", build._replace(boss=False)))
    if build.dimm.startswith("96"):
        out.append(("64 GB DIMMs instead of 96 GB", build._replace(dimm="64-5200")))
    if build.psus == 1:
        out.append(("a second PSU", build._replace(psus=2)))
    lower = _lower_cpu(build.cpu)
    if lower:
        out.append((f"a {CPU_WATTS[lower]} W processor ({lower})", build._replace(cpu=lower)))
    if build.gpus:
        out.append(("drop the GPU", build._replace(gpus=0)))
    cages = [c for c in CONFIGS if c.id != build.config]
    cages.sort(key=lambda c: (c.bays == 0, _bays_lost(build, c.id)))  # stable: ties keep column order
    for cfg in cages:
        out.append((f"the {cfg.label[0].lower() + cfg.label[1:]} cage", build._replace(config=cfg.id)))
    return out


def _cost(build: Build, after: Build) -> str:
    """What a cage swap gives up, in bays and drive size; "" for any other change."""
    if after.config == build.config:
        return ""
    old, new = CONFIG_BY_ID[build.config], CONFIG_BY_ID[after.config]
    count = f"{old.bays} bays before, {new.bays} after"
    if _removes_every_drive(build, after):
        return f"gives up every drive: {count}"
    lost, loses35 = _bays_lost(build, after.config)
    if loses35:
        return f"{count}; 3.5-inch is lost, so drive size and capacity change"
    if lost:
        return f"{count}; {lost} bays are given up"
    if old.bays35 == 0 and new.bays35 > 0 and old.bays > 0:
        return f"{count}; the drive size changes to 3.5-inch"
    return count


def _change(build: Build, label: str, after: Build, limit: int | None) -> Change:
    old, new = CONFIG_BY_ID[build.config], CONFIG_BY_ID[after.config]
    return Change(
        label=label, build=BuildRequest(**after._asdict()), limit_c=limit,
        cage_swap=after.config != build.config, bays_before=old.bays, bays_after=new.bays,
        loses_three_five=_bays_lost(build, after.config)[1], cost=_cost(build, after),
    )


def evaluate(build: Build) -> RoomVerdict:
    build = check(build)
    limit = limit_of(build)
    parts = parts_of(build)
    col = [c.id for c in CONFIGS].index(build.config)
    excl = exclusions_of(build)
    refused = [row for _, row in parts if row.cells[col] is None]
    cells = []
    for i, (pid, row) in enumerate(parts):
        v = row.cells[col]
        cells.append(PartCell(id=_kind(pid, i), label=row.label, power=row.power, max_c=v,
                              limiting=limit is not None and v == limit, source=row.source))
    limiting = [c.label for c in cells if c.limiting]
    class_max = {"A2": 35, "A3": 40, "A4": 45}
    # The highest class the build can claim: A2 when an exclusion applies,
    # otherwise the class whose maximum the limit reaches.
    if limit is None:
        ashrae = ""
    elif excl:
        ashrae = "A2"
    else:
        ashrae = "A4" if limit >= 45 else "A3" if limit >= 40 else "A2"
    class_binds = limit is not None and ashrae != "" and class_max[ashrae] == limit
    if limit is not None and not limiting:
        limiting = [EXCLUSIONS[e] for e in excl]
    tried = [(label, b, limit_of(b)) for label, b in changes(build)]
    best_label, best_c, best_cost = "", None, ""
    drives_only = None
    for label, b, c in tried:
        if c is None or (limit is not None and c <= limit):
            continue
        if _removes_every_drive(build, b):
            drives_only = c  # listed, never recommended
        elif best_c is None or c > best_c:
            best_label, best_c, best_cost = label, c, _cost(build, b)
    if drives_only is not None and best_c is not None and drives_only <= best_c:
        drives_only = None
    zone1, rest = fans(build.config, build.boss, build.gpus)
    return RoomVerdict(
        build=BuildRequest(**build._asdict()), limit_c=limit, ashrae_class=ashrae, cells=cells,
        limiting=[] if limit is None else limiting,
        every_part_ties=limit is not None and len(cells) > 1 and all(c.limiting for c in cells),
        class_binds=class_binds, exclusions=[EXCLUSIONS[e] for e in excl],
        refused_by=refused[0].label if refused else "",
        fan_zone1=zone1, fans_2_6=rest, fan_cap_pct=fan_cap_pct(build.config),
        heat_sink=heat_sink(build.cpu, build.config),
        changes=[_change(build, lb, b, c) for lb, b, c in tried],
        best_change=best_label, best_change_c=best_c, best_change_cost=best_cost,
        drives_only_fix_c=drives_only,
    )


def regions_for(v: RoomVerdict) -> list[str]:
    """The map regions of the parts that set the limit (or refuse the build)."""
    out: list[str] = []
    for c in v.cells:
        if c.limiting or (v.limit_c is None and c.max_c is None):
            out += PART_REGIONS[c.id]
    if v.limit_c is not None and not any(c.limiting for c in v.cells) and v.build.psus == 1:
        out.append("psus")
    return out or ["drives"]


#: The spec's six builds, in order.
BUILDS = [
    ("big-disks", Build(cpu="6548Y+", dimm="96-5200", config="12x35r", boss=True)),
    ("cage-swapped", Build(cpu="6548Y+", dimm="64-5200", config="16x25")),
    ("gpu-sets-it", Build(cpu="5512U", dimm="64-5200", config="8x35", gpus=1)),
    ("nothing-binds", Build(cpu="4514Y", dimm="32-5200", config="nobp")),
    ("boot-card", Build(cpu="4514Y", dimm="32-5200", config="nobp", boss=True)),
    ("gpu-refused", Build(cpu="5512U", dimm="64-5200", config="12x35", gpus=1)),
]

_TEXT = {
    "big-disks": (
        "250 W processors, 96 GB DIMMs, 12 x 3.5-inch with rear drives, BOSS",
        L(
            novice=(
                "A storage-heavy build: two 250 W processors, 96 GB memory sticks, "
                "twelve large disks at the front plus drives at the back, and a boot "
                "card. Dell's table gives each part the warmest room it can live in, "
                "and the build gets the lowest of those numbers. Here two parts tie at "
                "the bottom: the processors and the 96 GB memory, both at 30 °C."
            ),
            standard=(
                "Table 3 in the 12 x 3.5-inch + rear column: the 6548Y+ allows 30 °C, the "
                "96 GB RDIMM 30 °C, the BOSS 35 °C. The lowest number is the room limit: "
                "30 °C, set by the processor and the 96 GB DIMMs together."
            ),
            expert="12x35+rear: 6548Y+ 30, 96 GB 30, BOSS 35 -> 30 °C (CPU, DIMM tie).",
        ),
    ),
    "cage-swapped": (
        "The same 250 W processor in the 16 x 2.5-inch cage, 64 GB, no BOSS",
        L(
            novice=(
                "Keep the same processors, but take the small-drive cage, smaller memory "
                "sticks and no boot card. The same processor now allows 35 °C instead of "
                "30, because twelve big disks no longer block its air. The drive cage, "
                "not the processor, moved the limit."
            ),
            standard=(
                "In the 16 x 2.5-inch column the same 6548Y+ allows 35 °C, not 30: the "
                "cage moved the processor's own number by 5 °C. With 64 GB DIMMs (40 °C) "
                "and no BOSS, the processor alone sets the limit at 35 °C."
            ),
            expert="16x25: 6548Y+ 35, 64 GB 40 -> 35 °C (CPU). Same CPU, +5 °C from the cage.",
        ),
    ),
    "gpu-sets-it": (
        "A 185 W processor, 8 x 3.5-inch, one NVIDIA A2",
        L(
            novice=(
                "A mid-range build with one small NVIDIA A2 graphics card. The "
                "processors would be fine in a 40 °C room, but the little 75 W-class "
                "card is only allowed up to 30 °C in this chassis. The card sets the "
                "room, ten degrees below the processor."
            ),
            standard=(
                "8 x 3.5-inch column: 5512U 40 °C, 64 GB 40 °C, A2 GPU 30 °C. The 75 W "
                "card takes 10 °C off a build whose processor allows 40."
            ),
            expert="8x35: 5512U 40, 64 GB 40, A2 30 -> 30 °C (GPU).",
        ),
    ),
    "nothing-binds": (
        "A 150 W processor, 32 GB, no backplane, no BOSS",
        L(
            novice=(
                "A small build with no drive cage at all, modest processors and memory, "
                "and no boot card. Every part in it is allowed up to 45 °C, so nothing in "
                "particular sets the limit: the whole build can claim the hottest class "
                "Dell lists, A4."
            ),
            standard=(
                "No-backplane column: 4514Y 45 °C, 32 GB 45 °C. Every part ties at 45, "
                "nothing in particular sets the limit, and no extended-ambient exclusion "
                "applies, so the build claims A4."
            ),
            expert="nobp: 4514Y 45, 32 GB 45 -> 45 °C, A4; all tie.",
        ),
    ),
    "boot-card": (
        "The same build plus a BOSS boot card",
        L(
            novice=(
                "Add only the small boot card. It is allowed up to 35 °C in every "
                "chassis, and boot cards are excluded from the hotter classes, so the "
                "same build drops from 45 °C to 35 °C."
            ),
            standard=(
                "BOSS is 35 °C in every column and excluded from A3 and A4: the same "
                "build falls from 45 °C to 35 °C, set by the boot card."
            ),
            expert="+BOSS: 35 °C every column; A2 only -> 35 °C (BOSS).",
        ),
    ),
    "gpu-refused": (
        "An A2 in the 12 x 3.5-inch chassis",
        L(
            novice=(
                "Put the same A2 card into the chassis with twelve large disks. Dell's "
                "table does not give a temperature at all: it says Not supported. There "
                "is no room cool enough for this build."
            ),
            standard=(
                "The A2 GPU's cell in both 12 x 3.5-inch columns is \"Not supported\": "
                "the build is refused at any room temperature."
            ),
            expert="A2 @ 12x35: Not supported -> refused.",
        ),
    ),
}


def _change_text(v: RoomVerdict) -> str:
    has_drives = CONFIG_BY_ID[v.build.config].bays > 0
    removal = ""
    if v.drives_only_fix_c is not None:
        removal = (
            f" Removing the backplane would reach {v.drives_only_fix_c} °C, but it gives up "
            f"every drive, so the twin does not recommend it."
        )
    if v.best_change:
        before = "not allowed" if v.limit_c is None else f"{v.limit_c} °C"
        cost = f" What it costs: {v.best_change_cost}." if v.best_change_cost else ""
        keep = " among those that keep a drive bay" if has_drives else ""
        return L(
            novice=(
                f"The twin tries one change at a time: drop a part, pick a smaller one, or "
                f"swap the drive cage. The change that helps most here{keep} is {v.best_change}: "
                f"it moves the limit from {before} to {v.best_change_c} °C. Changing a part "
                f"that is not at the bottom of the list does nothing.{cost}{removal}"
            ),
            standard=(
                f"One change at a time: {v.best_change} raises the limit most{keep}, from "
                f"{before} to {v.best_change_c} °C.{cost}{removal} (The ranking is the twin's, "
                f"not Dell's.)"
            ),
            expert=(
                f"Best single change: {v.best_change}, {before} -> {v.best_change_c} °C."
                f"{cost}{removal}"
            ),
        )
    if removal:
        return L(
            novice=(
                f"The twin tries one change at a time, and none that keeps a drive raises the "
                f"limit.{removal}"
            ),
            standard=f"No single change that keeps a drive bay raises the limit.{removal}",
            expert=f"No drive-keeping change helps.{removal}",
        )
    return L(
        novice=(
            "The twin tries one change at a time, and none raises the limit: every part "
            "is already at the highest number its column allows."
        ),
        standard="No single change raises the limit: the build is already at its column's ceiling.",
        expert="No single change helps.",
    )


def simulate() -> list[RoomState]:
    """The story trace: six builds, a verdict and a what-to-change step each."""
    out: list[RoomState] = []
    t = 0
    for phase, build in BUILDS:
        v = evaluate(build)
        title, text = _TEXT[phase]
        limit = "not allowed" if v.limit_c is None else f"{v.limit_c} °C"
        lit = regions_for(v)
        if phase == "big-disks":
            lit = lit + ["drives", "rear-drives"]
        out.append(RoomState(
            step=len(out), phase=phase, label=f"{title}: {limit}", description=text,
            active_regions=lit, verdict=v, limit_c=float(v.limit_c or 0),
            best_change_c=float(v.best_change_c or v.limit_c or 0), elapsed_seconds=t, cycle_cost=2,
        ))
        t += 60
        out.append(RoomState(
            step=len(out), phase=phase,
            label=(f"What to change: {v.best_change} ({v.best_change_c} °C)" if v.best_change
                   else "What to change: nothing single raises it"),
            description=_change_text(v), active_regions=lit, verdict=v,
            limit_c=float(v.limit_c or 0), best_change_c=float(v.best_change_c or v.limit_c or 0),
            elapsed_seconds=t,
        ))
        t += 30
    return out


__all__ = ["BUILDS", "CONFIG_BY_ID", "evaluate", "limit_of", "regions_for", "simulate"]
