"""Where "battery health" comes from (DCI-063): calendar and cycle aging of a
laptop pack under Dell's charge modes.

Pure (AST-checked like the engine). The model lives in
``twinkit/battery_aging.py``; this module turns the API's ``AgingProfile``
into its inputs, holds the six worked profiles, and writes the notes the
panel shows. The simulator never reads any of it: the build panel uses an
``AgingResult`` only to set ``battery_health_pct``.
"""

from __future__ import annotations

from twinkit import battery_aging as BA

from .leveling import L
from .models import (
    AgingApplied,
    AgingInfo,
    AgingPreset,
    AgingProfile,
    AgingResult,
    AgingSegment,
)

MODEL = BA.DEFAULT_MODEL

#: Pack temperatures for the worked profiles. Estimates: this twin's engine
#: computes skin and component temperatures under load, not a pack
#: temperature over a day, so these are round figures for a docked machine in
#: an office (30 C), one docked with the lid closed (40 C), and a mobile day.
DOCKED_C = 30.0
LID_CLOSED_C = 40.0
MOBILE_C = 30.0

NOTES: list[str] = [
    "Constants fitted to one laboratory study of 18650 NMC cells (Schmalstieg et al., "
    "J. Power Sources 257, 2014), as written down in DCI-063; they were not checked "
    "against the paper, so the numbers are estimates and only the comparisons are tested.",
    "Calendar and cycle fade are added, the paper's form; their interaction is ignored.",
    "Charge rate and cold charging are not modelled: ExpressCharge ages exactly like "
    "Standard here, which says nothing about lithium plating at high rates.",
    "Adaptive is Dell's own unpublished algorithm; here it holds 50 % and tops up to "
    "100 % in the last hour before unplugging, an approximation of its intent.",
    "A laptop's 'battery health' is a fuel-gauge estimate, not a measured capacity; do "
    "not compare this number with your own laptop's reading without that in mind.",
    "The open-circuit voltage table is illustrative NMC values, not a published curve.",
    "Pack temperatures in the worked profiles are estimates (30 C docked or mobile, "
    "40 C docked with the lid closed).",
]


def _uses(segments: list[AgingSegment]) -> list[BA.Use]:
    return [BA.Use(s.kind, s.hours, s.temp_c, s.cycles, s.dod) for s in segments]


def age_profile(profile: AgingProfile) -> AgingResult:
    """Age the pack. Raises ``ValueError`` for a day the charge mode cannot
    run (a discharge deeper than the level it holds) or a custom mode
    without a stop threshold; ``main.py`` turns that into a 422."""
    if profile.charge_mode == "custom" and profile.custom_start_pct is not None and profile.custom_stop_pct is not None:
        if profile.custom_start_pct >= profile.custom_stop_pct:
            raise ValueError("custom start threshold must be below the stop threshold")
    segs = BA.segments(
        _uses(profile.segments), profile.charge_mode, profile.ac_hold_pct, profile.custom_stop_pct
    )
    r = BA.age(segs, profile.days, MODEL)
    health = 100.0 * r.health
    return AgingResult(
        health_pct=round(health, 2),
        calendar_loss_pct=round(100.0 * r.calendar_loss, 2),
        cycle_loss_pct=round(100.0 * r.cycle_loss, 2),
        monthly=[round(100.0 * h, 2) for h in r.monthly],
        years_to_80=None if r.years_to_80 is None else round(r.years_to_80, 2),
        battery_health_pct=int(min(100, max(50, round(health)))),
        applied=[
            AgingApplied(hours=s.hours, soc_pct=round(s.soc_pct, 2), temp_c=s.temp_c, cycles=round(s.cycles, 6),
                         dod=s.dod, mean_soc_pct=round(s.mean_soc_pct, 2))
            for s in segs
        ],
        model_label=MODEL.label,
        model_source=MODEL.source,
        estimated=MODEL.estimated,
        notes=NOTES,
    )


def _docked(temp_c: float) -> list[AgingSegment]:
    # Plugged in all day, with about one shallow 30 % excursion a week.
    return [
        AgingSegment(kind="hold", hours=24, temp_c=temp_c),
        AgingSegment(kind="cycle", hours=0, temp_c=temp_c, cycles=round(50 / 365, 6), dod=0.3),
    ]


def _mobile() -> list[AgingSegment]:
    # Sixteen hours on the charger, then one 80 % discharge over eight hours.
    return [
        AgingSegment(kind="hold", hours=16, temp_c=MOBILE_C),
        AgingSegment(kind="cycle", hours=8, temp_c=MOBILE_C, cycles=1, dod=0.8),
    ]


def _preset(pid: str, name: str, summary: str, profile: AgingProfile) -> AgingPreset:
    return AgingPreset(id=pid, name=name, summary=summary, profile=profile, result=age_profile(profile))


PRESETS: list[AgingPreset] = [
    _preset(
        "docked-standard", "Docked, Standard",
        L(
            novice="On the desk and plugged in all day, charged to full and kept there, at an office's warmth.",
            standard="Docked 24/7 at 100 % (Standard), 30 C, about one shallow discharge a week.",
            expert="Hold 100 %, 30 C, 50 x 30 % DOD per year.",
        ),
        AgingProfile(charge_mode="standard", segments=_docked(DOCKED_C)),
    ),
    _preset(
        "docked-ac-80", "Docked, Primarily AC Use at 80 %",
        L(
            novice="The same desk laptop, but the battery setting stops charging at 80 %.",
            standard="The same day under Primarily AC Use, held at 80 %.",
            expert="Hold 80 % (Primarily AC Use), else as Standard docked.",
        ),
        AgingProfile(charge_mode="primarily-ac", ac_hold_pct=80, segments=_docked(DOCKED_C)),
    ),
    _preset(
        "docked-ac-50", "Docked, Primarily AC Use at 50 %",
        L(
            novice="The same desk laptop with the battery kept only half full, the lowest level Dell's setting allows.",
            standard="Primarily AC Use at the bottom of Dell's 50 to 80 % range.",
            expert="Hold 50 % (Primarily AC Use), else as Standard docked.",
        ),
        AgingProfile(charge_mode="primarily-ac", ac_hold_pct=50, segments=_docked(DOCKED_C)),
    ),
    _preset(
        "docked-lid-closed", "Docked, lid closed, Standard",
        L(
            novice="Plugged in and charged to full, but closed and tucked away so the battery sits ten degrees warmer.",
            standard="Docked at 100 % with the lid closed: the pack runs at 40 C instead of 30 C.",
            expert="Hold 100 %, 40 C.",
        ),
        AgingProfile(charge_mode="standard", segments=_docked(LID_CLOSED_C)),
    ),
    _preset(
        "mobile-standard", "Mobile, Standard",
        L(
            novice="Carried every day: charged to full overnight, then run down to about a fifth by evening.",
            standard="One 100 to 20 % discharge a day over 8 h, 16 h on the charger at 100 %.",
            expert="16 h hold 100 %, 1 x 80 % DOD per day, 30 C.",
        ),
        AgingProfile(charge_mode="standard", segments=_mobile()),
    ),
    _preset(
        "mobile-adaptive", "Mobile, Adaptive",
        L(
            novice="The same daily carry, with a setting that keeps the battery half full overnight and fills it just before you leave.",
            standard="The mobile day with an Adaptive-style top-up: held at 50 %, full only in the last hour before unplugging.",
            expert="15 h hold 50 % + 1 h at 100 %, then 1 x 80 % DOD.",
        ),
        AgingProfile(charge_mode="adaptive", segments=_mobile()),
    ),
]

PRESET_BY_ID = {p.id: p for p in PRESETS}


def info() -> AgingInfo:
    return AgingInfo(
        presets=PRESETS,
        charge_modes=list(BA.CHARGE_MODES),
        model_label=MODEL.label,
        model_source=MODEL.source,
        ocv_table=[[s, v] for s, v in MODEL.ocv],
        notes=NOTES,
    )
