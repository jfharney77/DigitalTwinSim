"""How warm the room may be, per build. Pure: reads ``matrix.py`` only."""

from __future__ import annotations

from twinkit.restrictions import NOT_LISTED, build_ceiling, build_verdict

from .builds import BUILDS, Build
from .matrix import CLASSES, RESTRICTIONS, SOURCE
from .models import BuildLimit, ClassLimit, LimitsResponse

ALTITUDES_M = (0, 1500, 3000)
#: Columns of the manual's matrix that the reader can pick; 350 stands for the
#: two liquid-only processors.
CPU_TDPS_W = (185, 225, 330, 350)
DIMMS = ("std", "96-2dpc", "96-1dpc")

_CPU_PART = {185: "cpu-185", 225: "cpu-225", 330: "cpu-330", 350: "cpu-350-liquid"}

NOTES = [
    "Only the 8 x 2.5-inch front cage was read from the matrix; other cages are not judged here.",
    "A3 and A4 also need two power supplies, and Dell says performance may drop if one fails.",
    "A4 also rules out 2.5-inch NVMe drives, BOSS-N1 and OCP 3.0 cards; the builds here are judged without them.",
    "A processor above 225 W beside a GPU above 350 W is limited to 30 degrees C; no build here has such a GPU.",
    "The 96 GB DIMM note lists two per channel with GPUs of 250 W or lower and one per channel with GPUs above 250 W; "
    "the other two pairings are shown as not listed.",
]


def parts(build: Build, cpu_tdp_w: int, dimm: str) -> list[str]:
    gpu = ["gpu-dw"] if build.config == "dw" else ["gpu-a2-front"]
    if any(not f.front for f in build.fitted):
        gpu.append("gpu-rear")
    low = build.card.watts <= 250
    if dimm == "std":
        memory = "dimm-std"
    elif (dimm == "96-2dpc") == low:
        memory = f"dimm-{dimm}"
    else:
        memory = "dimm-unlisted"   # in neither table: not listed
    return [*gpu, _CPU_PART[cpu_tdp_w], memory]


def limits(altitude_m: int = 0, cpu_tdp_w: int = 225, dimm: str = "std") -> LimitsResponse:
    rows = []
    for build in BUILDS.values():
        fitted = parts(build, cpu_tdp_w, dimm)
        ceiling = build_ceiling(RESTRICTIONS, fitted, altitude_m)
        classes = []
        for cls in CLASSES:
            v = build_verdict(RESTRICTIONS, fitted, cls.id, altitude_m)
            classes.append(ClassLimit(
                class_id=cls.id, verdict=v.verdict, part=v.part, note=v.note,
                table=v.table or "no table lists this pairing",
                limit_c=None if v.limit_c is None else round(v.limit_c, 1),
            ))
        liquid = any(c.verdict == "liquid" for c in classes[:1])
        unlisted = ceiling.verdict == NOT_LISTED
        rows.append(BuildLimit(
            build_id=build.id,
            label=build.label,
            ceiling_c=None if ceiling.limit_c is None or liquid or unlisted
            else round(ceiling.limit_c, 1),
            ceiling_class="" if liquid else ceiling.class_id,
            binding_part=ceiling.part,
            binding_note=ceiling.note,
            binding_table=ceiling.table or "no table lists this pairing",
            classes=classes,
        ))
    return LimitsResponse(
        altitude_m=altitude_m, cpu_tdp_w=cpu_tdp_w, dimm=dimm,
        source=SOURCE, rows=rows, notes=list(NOTES),
    )
