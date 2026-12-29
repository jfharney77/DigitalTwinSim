"""Dell's thermal restriction matrix for the PowerEdge R6615, as data on the
shared ``twinkit.restrictions`` type, and ``verdict()``: how warm the air at
the inlet may be for one processor, module size, drive cage and GPU choice.

**Source.** The *PowerEdge R6615 Installation and Service Manual*, topic
"Thermal restriction matrix", opened in a browser on dell.com on 2026-12-29
and read as drawn, merged cells included: Table 2 (air cooling, no GPU) and
Table 3 (air cooling, GPU). The altitude slope and the 10 to 35 °C range are
the manual's "Environmental specifications" for ASHRAE A2.

What the page prints, kept as printed:

* A processor's row is its **cTDP** band (240, 300 or 400 W), which is above
  the wattage the shop page lists for the part: the EPYC 9754 is 360 W there
  and sits in the 400 W rows here.
* The 9274F's core count is printed as 21. AMD's part has 24, as Dell's shop
  page says; the twin shows 24.
* "Require DLC" means the build needs direct liquid cooling. The page has no
  liquid table, so such a build gets no temperature.

Not modelled: the manual's separate list for A3 (40 °C) and A4 (45 °C) rooms
("Thermal air restrictions"), which allows air-cooled processors only up to
240 W and 200 W; ``WARMER`` quotes it.

Pure: no I/O, no clock, no randomness.
"""

from __future__ import annotations

from twinkit.restrictions import Cell, EnvClass, Matrix, build_verdict

from .leveling import L
from .models import (
    ThermalCage,
    ThermalMatrix,
    ThermalReason,
    ThermalRequest,
    ThermalRow,
    ThermalVerdict,
)

MANUAL = (
    "PowerEdge R6615 Installation and Service Manual, Thermal restriction matrix "
    "(dell.com, read in a browser 2026-12-29)"
)
ENV_URL = "https://www.dell.com/support/manuals/en-us/oth-r6615/r6615_ism/environmental-specifications?guid=guid-c04cbf5d-5317-454f-a2ca-a354f9940d65&lang=en-us"  # noqa: E501
WARMER_URL = "https://www.dell.com/support/manuals/en-us/oth-r6615/r6615_ism/thermal-air-restrictions?guid=guid-8cd7890c-755c-4bba-8b39-05f08839b591&lang=en-us"  # noqa: E501

A2 = EnvClass("A2", 10, 35, 900, 300, "Environmental specifications")

#: Table 2's columns, left to right: (id, front bays, rear bays).
CAGES: tuple[tuple[str, str, str], ...] = (
    ("no-bp", "No backplane", "none"),
    ("8x25-u2", "8 x 2.5-inch U.2", "none"),
    ("4x35", "4 x 3.5-inch", "none"),
    ("4x35-rear-e3s", "4 x 3.5-inch", "2 x E3.S"),
    ("10x25-sas", "10 x 2.5-inch SAS", "none"),
    ("10x25-sas-rear-sas", "10 x 2.5-inch SAS", "2 x 2.5-inch SAS"),
    ("10x25-sas-rear-e3s", "10 x 2.5-inch SAS", "2 x E3.S"),
    ("10x25-nvme", "10 x 2.5-inch NVMe", "none"),
    ("10x25-nvme-rear-e3s", "10 x 2.5-inch NVMe", "2 x E3.S"),
    ("e3s", "14 or 16 x E3.S", "none"),
)
CAGE_IDS = tuple(c[0] for c in CAGES)
DEFAULT_CAGE = "8x25-u2"

#: Table 3 has one column per front cage, all without rear drives, and one
#: "10 x 2.5-inch" column for both kinds of ten-drive cage.
GPU_COLUMN = {
    "no-bp": 0, "8x25-u2": 1, "4x35": 2, "10x25-sas": 3, "10x25-nvme": 3, "e3s": 4,
}

#: Shorthand for the tables below: 35 and 30 are °C, D is "Require DLC", N is
#: "Not Supported".
D, N = "D", "N"

_W240 = (35, 35, 35, 30, 35, 35, 35, 35, 35, 35)
_W300 = (35, 35, N, N, 30, 30, 30, 30, 30, 30)


def _w400(open_cages: int | str, e3s: int | str) -> tuple[int | str, ...]:
    """A 400 W row. Six cells are the same for every one: the 3.5-inch cage
    is refused, the ten-drive SAS cage needs liquid, and the next four are
    refused. Only the first two and the last differ by processor."""
    return (open_cages, open_cages, N, N, D, N, N, N, N, e3s)


#: Table 2's processor rows in Dell's order: (models, cores, cTDP W, cells).
CPU_ROWS: tuple[tuple[tuple[str, ...], int, int, tuple[int | str, ...]], ...] = (
    (("9334",), 32, 240, _W240),
    (("9224",), 24, 240, _W240),
    (("9254",), 24, 240, _W240),
    (("9124",), 16, 240, _W240),
    (("9634",), 84, 300, _W300),
    (("9534",), 64, 300, _W300),
    (("9454", "9454P"), 48, 300, _W300),
    (("9354", "9354P"), 32, 300, _W300),
    (("9654", "9654P"), 96, 400, _w400(30, N)),
    (("9554", "9554P"), 64, 400, _w400(D, N)),
    (("9474F",), 48, 400, _w400(D, N)),
    (("9374F",), 32, 400, _w400(30, N)),
    (("9274F",), 24, 400, _w400(30, 30)),
    (("9174F",), 16, 400, _w400(30, 30)),
    (("9754",), 128, 400, _w400(D, N)),
    (("9734",), 112, 400, _w400(30, 30)),
    (("9684X",), 96, 400, _w400(D, N)),
    (("9384X",), 32, 400, _w400(30, 30)),
    (("9184X",), 16, 400, _w400(30, 30)),
)
ROW_BY_CPU = {m: row for row in CPU_ROWS for m in row[0]}

#: Table 2's memory rows, by module size in GB.
_ALL_35 = (35,) * 10
DIMM_ROWS: dict[int, tuple[int | str, ...]] = {
    16: _ALL_35, 32: _ALL_35, 64: _ALL_35, 96: _ALL_35,
    128: (35, 35, 35, 30, 35, 35, 35, 35, 35, 35),
    256: (35, 35, 30, N, 35, 30, 30, 35, 30, 35),
}

#: Table 3, by cTDP band, then the memory rows (the same for every size).
GPU_ROWS: dict[int, tuple[int | str, ...]] = {
    240: (N, 35, 30, 35, 35),
    300: (N, 30, N, 30, 30),
    400: (N, N, N, N, N),
}
GPU_DIMM_ROW: tuple[int | str, ...] = (N, 35, 30, 35, 35)


def _cell(value: int | str, table: str) -> dict[str, Cell]:
    if value == D:
        return {"A2": Cell("liquid", "Require DLC", table)}
    if value == N:
        return {"A2": Cell("not-supported", "Not Supported", table)}
    return {"A2": Cell(f"max:{value}", "", table)}


def _parts() -> dict[str, dict[str, Cell]]:
    parts: dict[str, dict[str, Cell]] = {}
    for column, cage in enumerate(CAGE_IDS):
        for models, _cores, ctdp, cells in CPU_ROWS:
            for model in models:
                parts[f"{model}@{cage}"] = _cell(cells[column], "Table 2")
                if cage in GPU_COLUMN:
                    parts[f"{model}@{cage}+gpu"] = _cell(
                        GPU_ROWS[ctdp][GPU_COLUMN[cage]], "Table 3")
        for gb, cells in DIMM_ROWS.items():
            parts[f"{gb}gb@{cage}"] = _cell(cells[column], "Table 2")
            if cage in GPU_COLUMN:
                parts[f"{gb}gb@{cage}+gpu"] = _cell(GPU_DIMM_ROW[GPU_COLUMN[cage]], "Table 3")
    return parts


MATRIX = Matrix(product="PowerEdge R6615, air cooling", source=MANUAL, classes=(A2,),
                parts=_parts(), ceilings={})

INTRO = L(
    novice=(
        "How warm may the room be? A server drinks in room air to cool itself, and this box is only "
        "one unit high, so there is little space to move air through. Dell publishes a table that "
        "answers for every processor and every arrangement of drives. Three answers are possible: the "
        "air may be up to 35 degrees, or up to 30, or air alone is not enough. In that last case "
        "either the processor must be cooled by liquid, or Dell does not sell the combination at all. "
        "Pick a drive cage below and see which answer your processor gets."
    ),
    plain=(
        "Dell's table says how warm the incoming air may be for each processor and drive cage: up to "
        "35 °C, up to 30 °C, or not with air at all. Some of the biggest processors need liquid "
        "cooling, and some cages refuse them outright."
    ),
    standard=(
        "In a 1U box the processor and the drive cage together decide the room. Dell's thermal "
        "restriction matrix gives each pair one of four answers: 35 °C, 30 °C, Require DLC (direct "
        "liquid cooling) or Not Supported. The 240 W band runs almost anywhere, the 300 W band loses "
        "the 3.5-inch cage, and most of the cages turn the 400 W band away."
    ),
    technical=(
        "Thermal restriction matrix, air, ASHRAE A2: maximum inlet per CPU cTDP band and backplane, "
        "with Require DLC and Not Supported cells. The module size and a GPU carry their own rows; "
        "the strictest one binds."
    ),
    expert="A2 inlet limit by cTDP x backplane; DIMM and GPU rows on top. Strictest binds.",
)

WARMER = (
    "These limits hold at or below 900 m; above that the manual takes off 1 °C for every 300 m. "
    "For a 40 °C or 45 °C room the manual keeps a separate list, which allows an air-cooled "
    "processor of at most 240 W or 200 W."
)


def _label(part: str) -> str:
    name = part.split("@")[0]
    return f"{name[:-2]} GB modules" if name.endswith("gb") else f"EPYC {name}"


def _named(part: str) -> str:
    """The part inside a sentence: "the EPYC 9754", "256 GB modules"."""
    label = _label(part)
    return f"the {label}" if label.startswith("EPYC") else label


def _reason(part: str) -> ThermalReason:
    cell = MATRIX.parts[part]["A2"]
    limit = float(cell.verdict[4:]) if cell.verdict.startswith("max:") else None
    return ThermalReason(part=_label(part), answer=_answer(cell.verdict), max_inlet_c=limit,
                         table=cell.table)


def _answer(verdict: str) -> str:
    if verdict == "liquid":
        return "Require DLC"
    if verdict == "not-supported":
        return "Not Supported"
    return f"{verdict[4:]} °C"


def cage_label(cage: str) -> str:
    front, rear = next((f, r) for i, f, r in CAGES if i == cage)
    return front if rear == "none" else f"{front} and {rear} at the rear"


def verdict(req: ThermalRequest) -> ThermalVerdict:
    """The strictest of the processor's cell and the module's. ``KeyError``
    for an id the matrix has no row or column for. A GPU beside rear drives
    is not in Table 3, so it is answered "not listed"."""
    if req.cpu not in ROW_BY_CPU:
        raise KeyError(f"cpu {req.cpu}")
    if req.cage not in CAGE_IDS:
        raise KeyError(f"cage {req.cage}")
    if req.dimm_gb not in DIMM_ROWS:
        raise KeyError(f"dimm_gb {req.dimm_gb}")
    where = cage_label(req.cage)
    ctdp = ROW_BY_CPU[req.cpu][2]
    base = dict(request=req, ctdp_watts=ctdp, cage_label=where)
    if req.gpu and req.cage not in GPU_COLUMN:
        return ThermalVerdict(
            **base, answer="not-listed", max_inlet_c=None, binding="GPU", reasons=[],
            text=f"Dell's GPU table has no column for {where}: it lists only cages without rear drives.",
        )
    suffix = "+gpu" if req.gpu else ""
    parts = [f"{req.cpu}@{req.cage}{suffix}", f"{req.dimm_gb}gb@{req.cage}{suffix}"]
    v = build_verdict(MATRIX, parts, "A2")
    reasons = [_reason(p) for p in parts]
    gpu = " with a GPU" if req.gpu else ""
    if v.verdict == "not-supported":
        answer, limit = "not-supported", None
        text = f"Not sold this way: Dell does not support {_named(v.part)} in {where}{gpu}."
    elif v.verdict == "liquid":
        answer, limit = "liquid", None
        text = (
            f"Needs direct liquid cooling: Dell's air table reads Require DLC for {_named(v.part)} "
            f"in {where}{gpu}."
        )
    else:
        answer, limit = "air", v.limit_c
        binds = min(reasons, key=lambda r: r.max_inlet_c or 0)
        text = f"Air cooling works with the inlet at up to {limit:g} °C"
        both = reasons[0].max_inlet_c == reasons[1].max_inlet_c
        text += "." if both else f", and the {binds.part} set that limit." if binds is reasons[1] \
            else f", and the {binds.part} sets that limit."
        return ThermalVerdict(**base, answer=answer, max_inlet_c=limit,
                              binding="" if both else binds.part, reasons=reasons, text=text)
    return ThermalVerdict(**base, answer=answer, max_inlet_c=limit, binding=_label(v.part),
                          reasons=reasons, text=text)


def _row(label: str, ids: list[str], note: str, prefix: str) -> ThermalRow:
    return ThermalRow(label=label, ids=ids, note=note,
                      cells=[_answer(MATRIX.parts[f"{prefix}@{c}"]["A2"].verdict) for c in CAGE_IDS])


def table() -> ThermalMatrix:
    """Dell's Table 2, cell by cell, for the page to draw."""
    return ThermalMatrix(
        intro=INTRO, warmer=WARMER, source=MANUAL, default=ThermalRequest(),
        cages=[ThermalCage(id=i, front=f, rear=r, label=cage_label(i), gpu=i in GPU_COLUMN)
               for i, f, r in CAGES],
        cpus=[_row("EPYC " + "/".join(models), list(models), f"{cores} cores, {ctdp} W cTDP", models[0])
              for models, cores, ctdp, _ in CPU_ROWS],
        modules=[_row(f"{gb} GB modules", [str(gb)], "", f"{gb}gb") for gb in DIMM_ROWS],
    )
