"""Three desks this monitor could sit on."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="laptop-one-cable",
        title="A laptop on one Thunderbolt cable",
        summary="Picture, hub, network and up to 140 W on one cable. The picture is compressed to fit.",
        narrative=[
            L(
                standard="A Thunderbolt 4 laptop uses the cable from the box. The monitor powers the laptop and its hub, camera and network port reach the laptop on the same cable.",
                novice="A laptop with a Thunderbolt socket needs only the one cable from the box. It charges the laptop, and the screen's camera, USB sockets and network socket all work through it.",
                expert="TB4: video, USB, 2.5GbE, 140 W PD.",
            ),
            L(
                standard="The picture needs 41.36 Gb/s and DisplayPort 1.4 carries 25.92, so the laptop must support DSC. Without it Dell lists 30 Hz.",
                novice="The picture is too big for this cable, so the laptop squeezes it. Most recent laptops can. One that cannot will show only 30 pictures a second, which makes the mouse feel slow.",
                expert="DSC required; 30 Hz without.",
            ),
        ],
        config=[
            UseCaseItem(category_id="inputs", option_id="thunderbolt", qty=1, rationale="One cable for everything."),
            UseCaseItem(category_id="scaling", option_id="two-x", qty=1, rationale="A 3072 x 1728 desktop."),
            UseCaseItem(category_id="power", option_id="hub", qty=1, rationale="Keyboard, drives and network through the monitor."),
        ],
        outcomes=[Stat(label="Picture", value="6144 x 3456, 60 Hz, compressed"), Stat(label="Cables to the laptop", value="1")],
    ),
    UseCase(
        id="workstation-mini-dp",
        title="A workstation on Mini DisplayPort",
        summary="The full picture at 10 bits with nothing compressed, in 79.2% of the link.",
        narrative=[
            L(
                standard="A desktop with a DisplayPort 2.1 output uses the Mini DisplayPort cable. At UHBR13.5 the link carries 52.22 Gb/s and the 41.36 Gb/s picture is sent as it is.",
                novice="A desktop computer with a recent graphics card uses the Mini DisplayPort cable. That link is wide enough to send the whole picture with nothing squeezed.",
                expert="UHBR13.5, uncompressed 10 bpc.",
            ),
            L(
                standard="The cable matters. On one that reaches only HBR3, Dell lists 30 Hz without DSC. A second USB cable is needed for the hub and camera.",
                novice="The cable matters here. A slower DisplayPort cable drops the picture to 30 a second unless the computer squeezes it. The camera and USB sockets need a second cable to the computer.",
                expert="HBR3 cable: 30 Hz without DSC. Separate USB upstream.",
            ),
        ],
        config=[
            UseCaseItem(category_id="inputs", option_id="mini-dp", qty=1, rationale="The only uncompressed 60 Hz path the guide lists."),
            UseCaseItem(category_id="panel", option_id="colour", qty=1, rationale="Ten bits per colour, uncompressed."),
        ],
        outcomes=[Stat(label="Picture", value="6144 x 3456, 60 Hz, 10 bits, uncompressed"), Stat(label="Share of the link", value="79.2%")],
    ),
    UseCase(
        id="where-to-sit",
        title="Choosing between this and a 32-inch 4K",
        summary="Measure from your eyes to the screen. Under 624 mm, 6K shows detail 4K cannot. Past it, 6K pays as desktop room.",
        narrative=[
            L(
                standard="By the one-arc-minute line, a 32-inch 4K panel's pixels can be separated up to 624 mm and this panel's up to 390 mm. Between those two distances this panel is visibly finer.",
                novice="Measure from your eyes to your screen. By the usual rule for normal sight, the dots of a 32-inch 4K screen can be picked out up to 624 mm away, and the dots of this one only up to 390 mm. If you sit between those, this screen looks finer.",
                expert="Advantage band: 390 to 624 mm.",
            ),
            L(
                standard="Past 624 mm both are beyond the line. The difference left is the desktop: 3072 x 1728 at 2x here against 1920 x 1080 at 2x, or 2560 x 1440 at 1.5x, on 4K. The line is a convention, so try both if you can.",
                novice="Farther back than 624 mm, neither screen shows its dots. What is left is room: this one gives a bigger desktop with cleaner text. The rule is a rough guide and eyes differ, so look at both if you get the chance.",
                expert="Past 624 mm: workspace only. 60 ppd is a convention.",
            ),
        ],
        config=[
            UseCaseItem(category_id="chair", option_id="near", qty=1, rationale="Inside the band where 6K shows."),
            UseCaseItem(category_id="chair", option_id="desk", qty=1, rationale="Past it: both panels merge."),
            UseCaseItem(category_id="scaling", option_id="two-x", qty=1, rationale="What 6K still gives at a desk."),
        ],
        outcomes=[Stat(label="6K pixels merge at", value="390 mm"), Stat(label="4K pixels merge at", value="624 mm")],
    ),
]
