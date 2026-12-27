"""Three buyers, and which of the two panels suits each."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="slow-and-detailed",
        title="Strategy, role-playing games and desktop work",
        summary="The AW2725Q: the picture is still or slow most of the time, and that is where its pixels show.",
        narrative=[
            L(
                standard="Text, maps and menus stand still, and a camera that drifts stays under 55 mm a second. Below that speed the AW2725Q shows finer detail, and standing still it is 1.5 times finer.",
                novice="Words, maps and menus do not move, and a slow camera moves only a little between one picture and the next. When things are still or slow, the screen with smaller dots shows a sharper picture. Standing still it is one and a half times sharper.",
                expert="Below 55 mm/s the 0.153 mm pitch wins; 1.50x at rest.",
            ),
            L(
                standard="The cost is the graphics card's: 1,990,656,000 pixels a second at 240 Hz, 1.93 times the AW2725D's. Upscaling and frame generation are how a card pays it; the NvidiaDLSS twin follows exactly this panel's second.",
                novice="The price is paid by the computer, which has to work out almost twice as many dots every second. Graphics cards have tricks for that: they work out fewer dots and fill in the rest. Another page in this collection, NvidiaDLSS, follows one second of exactly this screen.",
                expert="1.99 Gpx/s, 1.93x the QHD panel. See NvidiaDLSS for the same 4K240 second.",
            ),
        ],
        config=[
            UseCaseItem(category_id="panel", option_id="aw2725q", qty=1, rationale="The smaller pixel is what a still picture shows."),
            UseCaseItem(category_id="inputs", option_id="dp", qty=1, rationale="The input Dell lists DSC on, for 240 Hz."),
        ],
        outcomes=[
            Stat(label="Finest detail, still", value="0.153 mm"),
            Stat(label="A pixel is 1 arcminute at", value="526 mm"),
            Stat(label="Pixels a second", value="1,990,656,000"),
        ],
    ),
    UseCase(
        id="fast-shooter",
        title="Fast shooters and racing",
        summary="The AW2725D: above about 55 mm a second it shows more, for about half the pixels.",
        narrative=[
            L(
                standard="A quick turn moves the whole picture at hundreds of millimetres a second. Above 64 mm a second both panels are limited by movement per frame, and the AW2725D's 280 Hz leaves 0.86 of the AW2725Q's smear.",
                novice="When you turn quickly in a game, everything on the screen moves fast. At those speeds the size of the dots no longer matters; what matters is how many pictures a second the screen shows. The sister screen shows 280 where the 4K screen shows 240, so it smears a little less.",
                expert="Above 64 mm/s both motion-limited; 240/280 = 0.857 of the smear at 280 Hz.",
            ),
            L(
                standard="It also asks the graphics card for 1,032,192,000 pixels a second, 0.52 of the 4K panel's, so the card is more likely to reach the refresh rate at all. A panel shows no more frames than it is sent.",
                novice="It also asks much less of the computer, about half as many dots every second. That matters, because a screen can only show as many pictures as the computer manages to send it.",
                expert="1.03 Gpx/s, 0.52x. The refresh rate is a ceiling, not a delivery.",
            ),
        ],
        config=[
            UseCaseItem(category_id="panel", option_id="aw2725d", qty=1, rationale="More frames a second, fewer pixels to fill."),
            UseCaseItem(category_id="inputs", option_id="dp", qty=1, rationale="280 Hz with DSC, as Dell lists."),
        ],
        outcomes=[
            Stat(label="Finest detail at one screen width a second", value="2.10 mm, against 2.45 mm"),
            Stat(label="Pixels a second", value="1,032,192,000"),
            Stat(label="Price read 2026-12-18", value="$549.99"),
        ],
    ),
    UseCase(
        id="console",
        title="A console on HDMI beside a computer on DisplayPort",
        summary="Either panel takes both; the question is what the HDMI link carries.",
        narrative=[
            L(
                standard="Both monitors have two HDMI 2.1 inputs and one with eARC for a soundbar. Dell lists 280 Hz at 10 bit over HDMI for the AW2725D, and by this twin's arithmetic that stream fits the link uncompressed, 37.76 of 42.67 Gb/s.",
                novice="Both screens have two HDMI sockets, the kind a games console uses, and one of them can pass sound on to a soundbar. For the sister screen, Dell says the HDMI socket takes its full picture, and by this page's sums the cable can carry it without squeezing.",
                expert="AW2725D on HDMI 2.1: 37.76 of 42.67 Gb/s at 10 bpc, uncompressed.",
            ),
            L(
                standard="For the AW2725Q at 240 Hz the same sum gives 54.8 Gb/s at 8 bits, more than the link carries. Dell's page lists FRL, HDR and VRR on those inputs and does not say how the picture is fitted. A console sends far less than 240 Hz at 4K, so this matters for a computer on HDMI and not for the console.",
                novice="For the 4K screen at its fastest, the same sum comes to more than an HDMI cable can carry. Dell does not say how the screen deals with that. A games console sends far fewer pictures a second than this, so it is a question for a computer plugged into HDMI and not for the console.",
                expert="AW2725Q 4K240 RGB: 54.8 Gb/s at 8 bpc vs 42.67. Dell does not state DSC on HDMI.",
            ),
        ],
        config=[
            UseCaseItem(category_id="inputs", option_id="hdmi", qty=1, rationale="The console's cable."),
            UseCaseItem(category_id="inputs", option_id="dp", qty=1, rationale="The computer's cable."),
            UseCaseItem(category_id="care", option_id="warranty", qty=1, rationale="A console's fixed menus are the burn-in case the warranty names."),
        ],
        outcomes=[
            Stat(label="AW2725D, HDMI, 10 bit", value="37.76 of 42.67 Gb/s (Dell's pixel clock)"),
            Stat(label="AW2725Q, HDMI, 8 bit", value="54.8 of 42.67 Gb/s (estimated pixel clock)"),
            Stat(label="Warranty", value="3 years, burn-in included (Dell)"),
        ],
    ),
]
