"""Two R470 orders, as data. Representative scenarios, not Dell customer
accounts; every verdict comes from ``engine.validate``."""

from __future__ import annotations

from .engine import Config, validate
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

_EDGE = validate(Config("6521P", "e3s-8", ambient="A3"))
_VIRT = validate(Config("6787P", "sff-10", fan="hpr-silver", heatsink="remote"))

USE_CASES: list[UseCase] = [
    UseCase(
        id="warm-edge-room",
        title="A warm equipment room",
        summary="A room that reaches 40 °C caps the processor at 225 W behind eight E3.S drives.",
        narrative=[
            L(
                novice="This server will sit in a small equipment room that can reach 40 degrees in summer, Dell's A3 class.",
                standard="An A3 (40 °C) site: Dell's air-restriction page applies.",
                expert="A3 site.",
            ),
            L(
                novice="Behind eight E3.S drives Dell allows at most 225 watts there, so the buyer picks the 225-watt 6521P, two power supplies and memory sticks under 128 gigabytes.",
                standard=f"The 6521P (225 W) behind 8 x E3.S at A3: {_EDGE.status.replace('_', ' ')}, {_EDGE.headroom_w} W spare; two PSUs, no RDIMM of 128 GB or more.",
                expert=f"6521P @ A3: {_EDGE.status}, {_EDGE.headroom_w} W spare.",
            ),
        ],
        config=[
            UseCaseItem(category_id="front-cage", option_id="e3s-8", qty=1, rationale="The cage with the higher A3 limit."),
            UseCaseItem(category_id="processor", option_id="cpu-6521p", qty=1, rationale="225 W: at the A3 limit."),
            UseCaseItem(category_id="fans", option_id="fan-std", qty=1, rationale="Table 3: STD for this part."),
        ],
        outcomes=[Stat(label="Verdict", value=_EDGE.status.replace("_", " ")), Stat(label="Spare", value=f"{_EDGE.headroom_w} W")],
    ),
    UseCase(
        id="dense-virtualization",
        title="A dense virtualization host with spinning drives",
        summary="The biggest P-core part behind ten 2.5-inch drives: remote heat sink and silver fans.",
        narrative=[
            L(
                novice="A virtualization host wants the most cores and ten ordinary drives at the front.",
                standard="An 86-core 6787P behind 10 x 2.5-inch SAS/SATA.",
                expert="6787P, 10 x 2.5-inch.",
            ),
            L(
                novice="At 350 watts it needs both the remote heat sink and the silver fans; with them, Dell's tables support it in a normal room.",
                standard=f"Remote heat sink and HPR SLVR fans at A2: {_VIRT.status.replace('_', ' ')}.",
                expert=f"Remote + HPR, A2: {_VIRT.status}.",
            ),
        ],
        config=[
            UseCaseItem(category_id="front-cage", option_id="sff-10", qty=1, rationale="Ten 2.5-inch bays."),
            UseCaseItem(category_id="processor", option_id="cpu-6787p", qty=1, rationale="86 cores."),
            UseCaseItem(category_id="heatsink", option_id="hsk-remote", qty=1, rationale="Over 250 W."),
            UseCaseItem(category_id="fans", option_id="fan-hpr", qty=1, rationale="350 W needs HPR SLVR."),
        ],
        outcomes=[Stat(label="Verdict", value=_VIRT.status.replace("_", " "))],
    ),
]
