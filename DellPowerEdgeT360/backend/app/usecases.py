"""Representative offices, not reported customers. Every category and option
id resolves against the catalog (tests/test_catalog.py)."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem


def _i(category, option, qty, rationale) -> UseCaseItem:
    return UseCaseItem(category_id=category, option_id=option, qty=qty, rationale=rationale)


USE_CASES: list[UseCase] = [
    UseCase(
        id="reception-desk-server",
        title="A small practice, under the reception desk",
        summary="Files, bookings and backups on a server a person sits next to.",
        narrative=[
            "A six-person practice has no server room and a receptionist who is on the phone all day. The server will stand beside that desk, on an ordinary socket.",
            L(
                standard="So the practice takes the volume build and nothing that moves it along the table: a 65 W processor, two 16 GB modules, two drives and two 600 W supplies. Dell's figure is 3.8 bels, category 1 by the twin's placing.",
                novice="So they choose a modest version: a lower-power processor, two memory modules, two drives and two power supplies, so one can fail. It gives off 3.8 bels, quiet enough to sit on a desk.",
                expert="Volume build: 3.8/3.8 B, cat 1, 2 x 600 W.",
            ),
        ],
        config=[
            _i("placement", "beside-a-desk", 1, "The only place there is."),
            _i("processor", "e-2400-65w", 1, "Enough for files and bookings."),
            _i("memory", "udimm-16", 2, "One per channel."),
            _i("storage", "perc-h355", 1, "Mirrors the two drives."),
            _i("storage", "sata-hdd-2tb", 2, "A mirrored pair."),
            _i("power", "psu-600", 2, "A failed supply does not close the practice."),
        ],
        outcomes=[Stat(label="Rooms ruled out", value="0"), Stat(label="Sound power, operating (Dell)", value="3.8 B")],
    ),
    UseCase(
        id="shop-video-analysis",
        title="A warehouse that counts pallets from its cameras",
        summary="The GPU build, and the room it therefore needs.",
        narrative=[
            "A distributor wants video analysis at the site. That needs a graphics card, and the only one the T360 takes is the 60 W NVIDIA A2.",
            L(
                standard="With the card the build is category 5, or category 4 with power capping, so it does not go in the dispatch office. It goes in the comms room, where nobody sits, on a 120 V socket with the two 600 W supplies.",
                novice="With the card the server is too loud to sit near. So it does not go in the office. It goes in the small equipment room, where nobody works.",
                expert="GPU build: cat 5 (cat 4 capped). Comms room.",
            ),
        ],
        config=[
            _i("placement", "equipment-room", 1, "The card chooses the room."),
            _i("processor", "e-2400-95w", 1, "Dell's tested GPU build."),
            _i("memory", "udimm-32", 4, "128 GB."),
            _i("cards", "nvidia-a2", 1, "The inference card."),
            _i("storage", "perc-h755", 1, "As tested."),
            _i("power", "psu-600", 2, "700 W will not run at 120 V."),
        ],
        outcomes=[Stat(label="Rooms ruled out", value="4 (3 with capping)"), Stat(label="Sound power, operating (Dell)", value="7.5 B; 5.9 B capped")],
    ),
    UseCase(
        id="file-server-in-a-closet",
        title="A studio's archive in a cupboard",
        summary="Eight drives, no card: it could be anywhere, and goes in the closet for tidiness.",
        narrative=[
            "A design studio keeps years of project files. It wants eight drives and plenty of memory, and it has a ventilated cupboard.",
            "The Max Storage build is category 1, so the cupboard is a choice and not a need. What the cupboard must provide is air: Dell's range ends at 35 °C, and a warm, shut cupboard is where the fans speed up.",
        ],
        config=[
            _i("placement", "closet-or-shared-space", 1, "Out of the way."),
            _i("processor", "e-2400-95w", 1, "As tested."),
            _i("memory", "udimm-32", 4, "File cache."),
            _i("storage", "sas-25", 8, "Eight spindles."),
            _i("storage", "perc-h755", 1, "RAID across them."),
            _i("power", "psu-600", 2, "Redundant."),
        ],
        outcomes=[Stat(label="Rooms ruled out", value="0"), Stat(label="Sound power, idle / operating (Dell)", value="3.5 / 4.7 B")],
    ),
]
