"""Use cases for the Pro 7 Webcam twin. Numbers come from the engine with the
twin's illustrative sensor; the ratios are the lesson, the lux thresholds
move with the unpublished sensor figures."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="evening-sales-call",
        title="An evening call in a home office",
        summary=L(
            novice="A salesperson's room gets dark during a late call. Switching down to Full HD at 30 makes the picture about three times cleaner.",
            standard="The room falls to about 77 lux by minute 30; 2160p60 is at SNR 10.3 there, and 1080p30 at the same lux gives 29.3.",
            expert="Min 30, 77 lx: 2160p60 SNR 10.3 vs 1080p30 29.3 (2.85×).",
        ),
        narrative=[
            "The call starts at 400 lux, where every mode looks clean.",
            "By minute 7 the 4K60 picture is below SNR 20; by minute 31 it is below 10.",
            "Switching to 1080p30 at minute 30 lifts SNR from 10.3 to 29.3 at the same lux.",
        ],
        config=[
            UseCaseItem(category_id="mode", option_id="1080p30", qty=1, rationale="Twice the exposure and four sensor pixels per output pixel."),
        ],
        outcomes=[
            Stat(label="SNR at minute 30, 2160p60", value="10.3"),
            Stat(label="SNR at minute 30, 1080p30", value="29.3"),
        ],
    ),
    UseCase(
        id="lit-desk",
        title="A desk with a lamp",
        summary="A 200-lux lamp keeps 4K at 60 fps above SNR 17 to the end of the call.",
        narrative=[
            "More light on the face is the only change that keeps 4K60.",
            "With the lamp on from minute 30, SNR ends at 17.3 instead of 4.2.",
        ],
        config=[
            UseCaseItem(category_id="room", option_id="lamp", qty=1, rationale="Photons are the budget; the lamp adds them."),
            UseCaseItem(category_id="mode", option_id="2160p60", qty=1, rationale="Kept, because the light now pays for it."),
        ],
        outcomes=[Stat(label="SNR at the end, lamp on", value="17.3")],
    ),
]
