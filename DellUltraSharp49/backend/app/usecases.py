"""Three desks, and which cabling suits each."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="recent-laptop",
        title="A recent laptop on one cable",
        summary="High Data Speed: 60 Hz, a full-speed hub and 90 W, with 8-bit colour.",
        narrative=[
            L(
                standard="A laptop whose USB-C port carries DisplayPort 1.4 can send the full 60 Hz picture on two lanes, so the other two pairs are free for USB 3.2.",
                novice="A newer laptop can fit the whole picture on two of the cable's four fast lines. That leaves the other two for the webcam, the network and anything else plugged into the screen.",
                expert="HBR3 host: 2 lanes carry 5120 x 1440 at 60 Hz, 8 bpc; USB 3.2 Gen2 on the rest.",
            ),
            L(
                standard="Set USB-C Prioritization to High Data Speed, as Dell's guide advises for this laptop. The guide lists 8 bits per colour over USB-C under either setting.",
                novice="In the screen's menu, set USB-C Prioritization to High Data Speed. That is what Dell's guide recommends for a newer laptop. The colour is the ordinary kind either way, according to the guide.",
                expert="High Data Speed per the guide. 8 bpc listed on USB-C regardless.",
            ),
        ],
        config=[
            UseCaseItem(category_id="upstream", option_id="usbc", qty=1, rationale="One cable for picture, data and charging."),
            UseCaseItem(category_id="prioritization", option_id="high-data-speed", qty=1, rationale="The picture fits two lanes on this laptop."),
            UseCaseItem(category_id="hub", option_id="ethernet", qty=1, rationale="The network port keeps its 2.5 Gb/s."),
        ],
        outcomes=[
            Stat(label="Picture", value="5120 x 1440, 60 Hz, 8 bits"),
            Stat(label="Network port", value="2.5 Gb/s"),
            Stat(label="Given up", value="10-bit colour"),
        ],
    ),
    UseCase(
        id="older-laptop",
        title="An older laptop on one cable",
        summary="High Resolution: 60 Hz, with the hub on USB 2.0.",
        narrative=[
            L(
                standard="A laptop limited to DisplayPort 1.2 needs all four pairs for 60 Hz. On two, Dell's guide lists 30 Hz.",
                novice="An older laptop sends less picture down each line, so it needs all four fast lines to redraw the screen 60 times a second. With only two, the screen is redrawn 30 times a second, which looks jerky.",
                expert="HBR2 host: 4 lanes for 60 Hz; 2 lanes give 30 Hz (guide).",
            ),
            L(
                standard="Set High Resolution and accept a USB 2.0 hub: fine for a keyboard and mouse, slow for the network port, at about 0.3 Gb/s by this twin's estimate.",
                novice="Choose High Resolution in the menu. A keyboard and mouse will not notice. The network socket will: it drops to roughly an eighth of its speed, by this page's estimate.",
                expert="High Resolution; hub USB 2.0, 2.5GbE about 0.3 Gb/s (est.).",
            ),
        ],
        config=[
            UseCaseItem(category_id="upstream", option_id="usbc", qty=1, rationale="Still one cable, with charging."),
            UseCaseItem(category_id="prioritization", option_id="high-resolution", qty=1, rationale="60 Hz needs four lanes on this laptop."),
        ],
        outcomes=[
            Stat(label="Picture", value="5120 x 1440, 60 Hz, 8 bits"),
            Stat(label="Network port", value="about 0.3 Gb/s (estimate)"),
            Stat(label="Given up", value="10-bit colour, a USB 3 hub"),
        ],
    ),
    UseCase(
        id="two-cables",
        title="Colour work, or a fast network, on two cables",
        summary="DisplayPort for the picture and the data-only USB-C port for the hub.",
        narrative=[
            L(
                standard="Dell's guide lists 8 bits plus 2 bits of dithering on the DisplayPort and HDMI inputs, and 8 bits on USB-C. Someone grading colour uses the DisplayPort input.",
                novice="Dell's guide lists the finer colour only on the picture-only sockets, not on the single-cable socket. Someone who edits photographs or video would use a DisplayPort cable for the picture.",
                expert="8 + 2 FRC on DP/HDMI, 8 bpc on USB-C (guide).",
            ),
            L(
                standard="The hub then needs its own path: the data-only USB-C port, assigned to the DisplayPort input in the monitor's USB menu. The laptop charges from its own adapter.",
                novice="The webcam and network then need their own cable, into the socket marked for data only. A menu setting ties that socket to the picture socket. The laptop needs its own charger.",
                expert="Hub via data-only upstream, mapped to DP in the USB menu. No PD listed there.",
            ),
        ],
        config=[
            UseCaseItem(category_id="upstream", option_id="dp", qty=1, rationale="Four lanes for picture alone."),
            UseCaseItem(category_id="upstream", option_id="data-only", qty=1, rationale="USB 3.2 for the hub."),
            UseCaseItem(category_id="hub", option_id="ethernet", qty=1, rationale="The network port keeps its 2.5 Gb/s."),
        ],
        outcomes=[
            Stat(label="Picture", value="5120 x 1440, 60 Hz, 8 bits + 2 bits FRC"),
            Stat(label="Network port", value="2.5 Gb/s"),
            Stat(label="Given up", value="nothing of the three; one more cable and a charger"),
        ],
    ),
]
