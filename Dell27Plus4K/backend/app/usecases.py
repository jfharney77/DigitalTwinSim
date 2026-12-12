"""Three ways to set this monitor up."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="office",
        title="Documents and video calls",
        summary="120 Hz at 8 bits: smooth scrolling, and 8 bits is what office work uses.",
        narrative=[
            L(
                standard="A laptop on DisplayPort, scrolling through documents all day, wants the higher refresh rate.",
                novice="Someone who reads and writes all day benefits from smooth scrolling, so they choose 120 pictures a second.",
                expert="4K120 8 bpc over DP.",
            ),
            L(
                standard="Set the refresh rate to 120 Hz in the operating system and check that the colour depth reads 8 bits.",
                novice="In the computer's display settings, pick 120. The colour setting will show 8 bits, which is normal here.",
                expert="Confirm 120 Hz / 8 bpc in the OS.",
            ),
        ],
        config=[
            UseCaseItem(category_id="inputs", option_id="dp14", qty=1, rationale="The laptop's cable."),
            UseCaseItem(category_id="modes", option_id="120-8", qty=1, rationale="Motion over depth."),
        ],
        outcomes=[Stat(label="Mode", value="4K, 120 Hz, 8 bits")],
    ),
    UseCase(
        id="photo",
        title="Editing photographs",
        summary="60 Hz at 10 bits: finer gradients, on an sRGB panel.",
        narrative=[
            L(
                standard="Smooth gradients matter more than motion, so the refresh rate drops to 60 Hz and the link has room for 10 bits.",
                novice="When looking closely at a sky or a skin tone, fine steps of colour matter more than smooth motion, so 60 pictures a second is the better choice.",
                expert="4K60 10 bpc.",
            ),
            L(
                standard="The panel covers 99% of sRGB, not a wide gamut, and Dell does not say whether it shows 10 bits natively.",
                novice="This screen covers the ordinary range of colours, not the wider range some photo screens have, and Dell does not say whether it shows every fine step directly.",
                expert="99% sRGB; native depth unpublished.",
            ),
        ],
        config=[
            UseCaseItem(category_id="inputs", option_id="dp14", qty=1, rationale="The workstation's cable."),
            UseCaseItem(category_id="modes", option_id="60-10", qty=1, rationale="Depth over motion."),
        ],
        outcomes=[Stat(label="Mode", value="4K, 60 Hz, 10 bits")],
    ),
    UseCase(
        id="console",
        title="A games console on HDMI",
        summary="120 Hz over HDMI 2.1; check the depth the console reports.",
        narrative=[
            L(
                standard="A console asks for 120 Hz over HDMI. The guide lists that mode.",
                novice="A games console plugged into an HDMI socket can ask for 120 pictures a second, and Dell's guide lists that setting.",
                expert="4K120 over HDMI 2.1.",
            ),
            L(
                standard="Whether 10 bits travels with it depends on the link rate, which Dell does not publish, so read it from the console's video settings.",
                novice="How fine the colour is depends on the speed of the connection, which Dell does not state. The console's video settings will tell you what it managed.",
                expert="FRL rate unpublished; verify at the source.",
            ),
        ],
        config=[
            UseCaseItem(category_id="inputs", option_id="hdmi21", qty=1, rationale="The console's cable."),
            UseCaseItem(category_id="power", option_id="speakers", qty=1, rationale="Sound without a second cable."),
        ],
        outcomes=[Stat(label="Mode", value="4K, 120 Hz; depth not established")],
    ),
]
