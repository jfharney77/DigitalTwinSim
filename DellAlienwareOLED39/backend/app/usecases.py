"""Use cases for the Alienware 39 5K OLED (AW3926QW) twin — backend data.
Every ``category_id``/``option_id`` must resolve against catalog.py (enforced
in tests/test_catalog.py). Watts and wear figures in the outcomes are the
twin's illustrative arithmetic unless they are labelled as reported."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="dark-room-hdr",
        title="A dark single-player game in HDR",
        summary=(
            "Night scenes, caves and space: mostly black with small bright "
            "highlights, the content an OLED is cheapest and best at."
        ),
        narrative=[
            (
                "This player's games are dark most of the time. On this "
                "panel a black pixel is switched off, so the black parts "
                "of the picture draw nothing and are not wearing, and the "
                "few bright things on screen (a torch, a star, a "
                "headlight) are small enough to reach the full 1,300-nit "
                "peak. In the twin's dark scene the whole screen averages "
                "under 25 nits and needs about 12 W of light-making power "
                "on top of the electronics floor."
            ),
            (
                "The limiter rarely matters here, because it acts on how "
                "much of the screen is bright at once. It shows itself "
                "only in the occasional whiteout: an explosion that fills "
                "the screen is held to about 300 nits, less than the torch "
                "reached a moment before. Wear is low and fairly even, "
                "because nothing bright stays in one place for long."
            ),
        ],
        config=[
            UseCaseItem(category_id="panel", option_id="rgb-stripe-tandem", qty=1,
                        rationale="Every pixel is its own light, so black is off and highlights sit against true black."),
            UseCaseItem(category_id="modes", option_id="mode-5k-165", qty=1,
                        rationale="All 11 million pixels addressed; detail matters more than frame rate in this kind of game."),
            UseCaseItem(category_id="brightness", option_id="hdr-peak", qty=1,
                        rationale="Small highlights are what the 1,300-nit figure is for."),
            UseCaseItem(category_id="hdr", option_id="true-black-500", qty=1,
                        rationale="The certification tier written for panels that can switch pixels off."),
            UseCaseItem(category_id="inputs", option_id="dp21", qty=1,
                        rationale="5K at 165 Hz needs the fast DisplayPort link."),
        ],
        outcomes=[
            Stat(label="Dark scene emission (illustrative)", value="about 12 W at 24.7 nits average"),
            Stat(label="Black zones", value="0 W and 0 wear"),
            Stat(label="Torch highlight", value="1,300 nits at 1.5% of the screen"),
            Stat(label="A full-screen whiteout", value="held to 300 nits by the limiter"),
        ],
    ),
    UseCase(
        id="competitive-with-a-hud",
        title="A competitive shooter, every night, same HUD",
        summary=(
            "The 330 Hz mode for motion, and the one habit an OLED "
            "punishes: a bright static HUD in the same place for hours."
        ),
        narrative=[
            (
                "This player wants frame rate, so the monitor runs in its "
                "dual mode: 2560 x 1080 at up to 330 Hz. The source "
                "addresses a quarter of the pixels twice as often. The "
                "panel still lights every emitter, so the mode changes "
                "motion clarity and nothing about power or wear, which "
                "still follow the picture."
            ),
            (
                "The picture is the issue. A shooter's HUD is bright, and "
                "it never moves. In the twin's three-hour stretch the HUD "
                "zone books 750 nit-hours against 180 for the rest of the "
                "screen. One evening of that is invisible, and the "
                "compensation cycle hides the difference afterwards. The "
                "same lead every night is how burn-in happens, which is "
                "why the build sheet below includes habits and a warranty "
                "beside the hardware."
            ),
        ],
        config=[
            UseCaseItem(category_id="modes", option_id="mode-fhd-330", qty=1,
                        rationale="Twice the frames per second, a quarter of the addressed pixels."),
            UseCaseItem(category_id="motion", option_id="response", qty=1,
                        rationale="Emitters respond far faster than one 330 Hz frame, so the refresh rate is what the eye gets."),
            UseCaseItem(category_id="care", option_id="pixel-shift", qty=1,
                        rationale="Softens the HUD's edges; it cannot move the HUD out of its zone."),
            UseCaseItem(category_id="care", option_id="pixel-refresh", qty=1,
                        rationale="Hides tonight's uneven wear, provided the monitor stays plugged in."),
            UseCaseItem(category_id="wear", option_id="habits", qty=1,
                        rationale="HUD transparency or scaling lowers the one number that leads the ledger."),
            UseCaseItem(category_id="wear", option_id="burn-in-warranty", qty=1,
                        rationale="Three years of cover for the risk the ledger describes."),
            UseCaseItem(category_id="power", option_id="stay-plugged-in", qty=1,
                        rationale="The compensation cycle runs after the screen goes dark, on mains power."),
        ],
        outcomes=[
            Stat(label="Addressed pixels per frame", value="2,764,800, a quarter of native"),
            Stat(label="Emitters lit", value="all 11,059,200, as at 5K"),
            Stat(label="HUD zone wear, 3 h (illustrative)", value="750 nit-hours against 180 elsewhere"),
            Stat(label="After compensation", value="spread hidden; wear not refunded"),
        ],
    ),
    UseCase(
        id="white-documents-by-day",
        title="A work desk by day: white pages on an OLED",
        summary=(
            "Spreadsheets and documents are the opposite of a dark game: "
            "most of the screen is white, most of the time."
        ),
        narrative=[
            (
                "A laptop on the 90 W USB-C port, a keyboard and mouse on "
                "the KVM switch, and eight hours of documents. On an LCD "
                "the picture would not matter to the power bill. Here it "
                "does: a mostly white screen at 300 nits needs about 150 W "
                "of light-making power in the twin's model, and the same "
                "work in a dark theme needs a fraction of that. Turning "
                "SDR brightness down saves power in direct proportion, "
                "because there is no backlight running underneath."
            ),
            (
                "It is also the content that wears the panel most evenly "
                "and most quickly: every zone is lit all day, and a "
                "taskbar or menu bar sits still at the edge. The limiter "
                "keeps a full white screen at the typical-brightness "
                "level, so nothing dims unexpectedly at desktop "
                "brightness, and the text benefits from the RGB-stripe "
                "subpixel order."
            ),
        ],
        config=[
            UseCaseItem(category_id="panel", option_id="rgb-stripe-tandem", qty=1,
                        rationale="Red, green and blue stripes in the order text rendering expects."),
            UseCaseItem(category_id="brightness", option_id="sdr-typical", qty=1,
                        rationale="Desktop work lives at or below the 300-nit typical figure."),
            UseCaseItem(category_id="brightness", option_id="abl", qty=1,
                        rationale="A white page is the case the limiter exists for."),
            UseCaseItem(category_id="usb", option_id="usbc-90w", qty=1,
                        rationale="One cable for the laptop's video, data and charging."),
            UseCaseItem(category_id="usb", option_id="kvm", qty=1,
                        rationale="The same keyboard and mouse for the work laptop and the gaming PC."),
            UseCaseItem(category_id="wear", option_id="habits", qty=1,
                        rationale="A dark theme and a hidden taskbar cut both the watts and the wear."),
            UseCaseItem(category_id="power", option_id="internal-psu", qty=1,
                        rationale="Panel power is the floor plus the light the page needs."),
        ],
        outcomes=[
            Stat(label="White page at 300 nits (illustrative)", value="about 150 W emission + 24 W electronics"),
            Stat(label="Black screen (illustrative)", value="24 W, the electronics floor"),
            Stat(label="Halving brightness", value="halves the light-making power"),
            Stat(label="Laptop charging", value="up to 90 W over USB-C, not counted as panel power"),
        ],
    ),
]
