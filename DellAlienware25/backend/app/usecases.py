"""Three ways to set this monitor up."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="pc-displayport",
        title="A gaming PC on DisplayPort",
        summary="320 Hz, and the top half of each frame drawn in 1.332 ms (the twin's estimate).",
        narrative=[
            L(
                standard="A PC with a DisplayPort output uses the cable from the box. This is the only port Dell lists at 320 Hz.",
                novice="A gaming PC should use the DisplayPort cable that comes in the box. It is the only socket Dell lists at the full 320 redraws a second.",
                expert="DP 1.4, 320 Hz.",
            ),
            L(
                standard="Set 320 Hz in the operating system. The mode uses 75.1% of the link at 8 bits per colour, so nothing is compressed.",
                novice="Choose 320 in the computer's display settings. The cable is about three quarters full, so the picture is sent as it is, with nothing squeezed.",
                expert="19.46 of 25.92 Gb/s; no DSC.",
            ),
        ],
        config=[
            UseCaseItem(category_id="inputs", option_id="dp14", qty=1, rationale="The only 320 Hz port."),
            UseCaseItem(category_id="modes", option_id="320-dp-8", qty=1, rationale="The panel's listed rate."),
        ],
        outcomes=[Stat(label="Mode", value="1920 x 1080, 320 Hz"), Stat(label="Top half drawn in", value="1.332 ms (estimate)")],
    ),
    UseCase(
        id="console-hdmi",
        title="A console or laptop on HDMI",
        summary="255 Hz at most. Against 240 Hz it draws the top half 0.051 ms sooner (estimate).",
        narrative=[
            L(
                standard="A source with only HDMI gets up to 255 Hz. Dell says these ports run in TMDS mode, which tops out at a 600 MHz pixel clock.",
                novice="A console or a laptop with only an HDMI socket gets up to 255 redraws a second. These HDMI sockets have a top speed, and 255 is what fits under it.",
                expert="TMDS, 255 Hz.",
            ),
            L(
                standard="The 15 extra hertz over 240 buy little: a 255 Hz frame has to squeeze its blank to fit, so its lines are barely shorter.",
                novice="Going from 240 to 255 changes very little you could feel. To fit, the 255 setting shortens the pause between pictures, so each line is painted only a touch faster.",
                expert="1.801 ms against 1.852 ms to mid-screen.",
            ),
        ],
        config=[
            UseCaseItem(category_id="inputs", option_id="hdmi", qty=1, rationale="The source's only output."),
            UseCaseItem(category_id="modes", option_id="255-hdmi", qty=1, rationale="The most this port carries."),
        ],
        outcomes=[Stat(label="Mode", value="1920 x 1080, 255 Hz"), Stat(label="Top half drawn in", value="1.801 ms (estimate)")],
    ),
    UseCase(
        id="two-sources",
        title="A PC and a console together",
        summary="The PC takes DisplayPort; the console takes HDMI; the USB hub follows the PC.",
        narrative=[
            L(
                standard="Give the one DisplayPort to the source that can use 320 Hz and put the other on HDMI.",
                novice="There is one DisplayPort socket. Give it to the machine that can make use of 320 redraws a second, and plug the other machine into HDMI.",
                expert="DP to the 320 Hz source.",
            ),
            L(
                standard="The hub has one upstream port, so a keyboard and mouse plugged into the monitor reach only the computer on the USB cable.",
                novice="The screen's two USB sockets connect to one computer only, the one joined to it by the USB cable.",
                expert="Single upstream USB.",
            ),
        ],
        config=[
            UseCaseItem(category_id="inputs", option_id="dp14", qty=1, rationale="The PC."),
            UseCaseItem(category_id="inputs", option_id="hdmi", qty=1, rationale="The console."),
            UseCaseItem(category_id="power", option_id="usb", qty=1, rationale="Keyboard and mouse to the PC."),
        ],
        outcomes=[Stat(label="PC", value="320 Hz"), Stat(label="Console", value="up to 255 Hz")],
    ),
]
