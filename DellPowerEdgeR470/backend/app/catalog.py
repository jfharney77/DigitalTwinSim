"""The PowerEdge R470 as a menu: the four choices Dell's thermal tables tie
together. Verdict summaries come from ``engine.validate``; figures from
Dell's R470 manual and configurator (read 2026-12-10, ``sources.json``)."""

from __future__ import annotations

from .engine import Config, validate
from .leveling import L
from .matrix import CAGES, CPU
from .models import CatalogCategory, CatalogOption


def _cage(c) -> CatalogOption:
    v = validate(Config("6730P", c.id))
    note = f"Dell's note caps standard fans at {c.note_std_fan_w} W." if c.note_std_fan_w else "No note names a standard-fan cap for this cage."
    return CatalogOption(
        id=c.id, name=c.label,
        summary=f"A 250 W 6730P on standard fans: {v.status.replace('_', ' ')}.",
        details=f"{note} At A3 Dell refuses processors above {c.a3_max_w} W here, at A4 above {c.a4_max_w} W.",
    )


def _cpu(model: str) -> CatalogOption:
    c = CPU[model]
    return CatalogOption(
        id=f"cpu-{model.lower()}", name=f"Xeon 6 {model}",
        summary=f"{c.cores} {'P' if c.kind == 'P' else 'E'}-cores, {c.tdp_w} W.",
        details=f"Behind 8 x E3.S on standard fans and the extended heat sink: {validate(Config(model, 'e3s-8')).status.replace('_', ' ')}.",
    )


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="front-cage", name="Front drive cage",
        blurb=L(
            novice="The drives at the front. They are the first thing the air meets, so they decide how much reaches the processor.",
            standard="Five cages, one column each in Dell's Table 3. The column decides which fan a processor needs.",
            expert="5 cages = 5 Table 3 columns.",
        ),
        limits="Every row of Table 3 is at 35 °C (A2).",
        region_ids=["front-cage"],
        options=[_cage(c) for c in CAGES],
    ),
    CatalogCategory(
        id="fans", name="Fans",
        blurb=L(
            novice="Standard fans, or stronger high-performance silver ones that Dell sells as a small extra.",
            standard="\"PowerEdge 1U Standard Fan\" (default) or \"PowerEdge 1U High Performance Silver Fan\".",
            expert="STD or HPR SLVR.",
        ),
        limits="Table 3 names the fan each processor needs behind each cage.",
        region_ids=["fans"],
        options=[
            CatalogOption(id="fan-std", name="1U Standard Fan", summary="Dell's default.", details="No label on the fan module."),
            CatalogOption(id="fan-hpr", name="1U High Performance Silver Fan", summary="Needed by every processor above 250 W, and by the 250 W parts behind 10 x 2.5-inch.", details="A silver label on the fan module."),
        ],
    ),
    CatalogCategory(
        id="heatsink", name="Heat sink",
        blurb=L(
            novice="The block of metal fins on the processor. A bigger, remote one is needed above 250 watts.",
            standard="Table 2: extended heat sink up to 250 W, remote heat sink above.",
            expert="Extended <= 250 W; remote > 250 W.",
        ),
        limits="Only the extended heat sink was visible on Dell's US configurator when read.",
        region_ids=["heatsink", "cpu"],
        options=[
            CatalogOption(id="hsk-extended", name="Extended heat sink", summary="Up to 250 W.", details="\"Extended heatsink and shroud can support CPU TDP up to 250 W.\""),
            CatalogOption(id="hsk-remote", name="Remote heat sink", summary="Above 250 W.", details="Table 2: \"Remote HSK >250 W\"."),
        ],
    ),
    CatalogCategory(
        id="processor", name="Processor",
        blurb=L(
            novice="One Intel Xeon 6 chip. Bigger ones use more power and need more cooling.",
            standard="One Xeon 6 from 135 W to 350 W. E-core parts hold 1 TB of memory at most, P-core parts 4 TB (Dell).",
            expert="1S Xeon 6, 135-350 W; 1 TB E / 4 TB P.",
        ),
        limits="The 6503P is sold and has no row in Table 3.",
        region_ids=["cpu"],
        options=[_cpu(m) for m in ("6505P", "6521P", "6730P", "6731P", "6787P", "6780E", "6503P")],
    ),
]
