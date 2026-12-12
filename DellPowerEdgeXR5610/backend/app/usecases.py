"""Three places an XR5610 gets ordered, as data. Representative scenarios,
not Dell customer accounts; ceilings come from ``rules.py``."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem
from .rules import BUILDS, ceiling

_INF = BUILDS["inference"].parts
_TEL = BUILDS["telco"].parts
_NVME = BUILDS["nvme"].parts


def _g(parts, chassis) -> str:
    return f"{ceiling(parts, chassis).limit_c:g} °C"


USE_CASES: list[UseCase] = [
    UseCase(
        id="telco-cabinet",
        title="A cell-site cabinet open only at the front",
        summary="A wall-mounted outdoor cabinet: every cable has to be reachable from the door.",
        narrative=[
            L(
                novice=(
                    "A street cabinet beside a phone mast has one door. Anything "
                    "a technician must reach, cables, power, the server's "
                    "service side, has to face that door. So the front-accessed "
                    "box is the only one that fits, and it happens to be the one "
                    "that lets graphics cards run in a hotter cabinet."
                ),
                standard=(
                    "A front-access-only cabinet forces the front-accessed "
                    f"chassis. With the telco build's SAS SSDs the line is "
                    f"{_g(_TEL, 'front')} in either chassis: the drive binds, "
                    "not the orientation."
                ),
                expert=f"Front-only cabinet; telco build {_g(_TEL, 'front')} either way (SAS binds).",
            ),
            L(
                novice=(
                    "Power there is usually the -48 volt DC supply the "
                    "telephone equipment already uses, so the server takes "
                    "that directly."
                ),
                standard="Feed from the site's -48 V DC plant with a redundant 1,100 W pair; above 50 °C Dell requires the pair.",
                expert="-48 VDC pair; pair required above 50 °C.",
            ),
        ],
        config=[
            UseCaseItem(category_id="chassis", option_id="front-accessed", qty=1, rationale="The cabinet opens only at the front."),
            UseCaseItem(category_id="power", option_id="psu-48v-1100", qty=2, rationale="The site's DC plant."),
            UseCaseItem(category_id="storage", option_id="sas-25", qty=2, rationale="SAS keeps the line at 45 °C; NVMe would drop it to 35 °C."),
        ],
        outcomes=[Stat(label="Line", value=f"{_g(_TEL, 'front')} (SAS SSD binds)")],
    ),
    UseCase(
        id="factory-vision",
        title="Machine vision on a factory floor",
        summary="Two L4s inspecting a line in a hot, dusty hall.",
        narrative=[
            L(
                novice=(
                    "Cameras on a production line feed two small graphics cards "
                    "that spot faulty parts. The hall gets hot in summer. In the "
                    "front-accessed box the cards are allowed up to 50 °C; in "
                    "the back-accessed box only 40 °C. The dust filter in the "
                    "bezel needs changing on a schedule."
                ),
                standard=(
                    f"The inference build: {_g(_INF, 'front')} front accessed, "
                    f"{_g(_INF, 'rear')} rear accessed, the L4 binding in both. "
                    "Ordering rear accessed for rack convenience would cost "
                    "10 °C of summer margin, for good."
                ),
                expert=f"Inference build: {_g(_INF, 'front')} vs {_g(_INF, 'rear')}; L4 binds.",
            ),
            L(
                novice="Adding fast NVMe drives would pull the limit down to 35 °C whichever way it faces.",
                standard=f"NVMe drives would set {_g(_NVME, 'front')} in either chassis; this build boots over the network.",
                expert=f"NVMe -> {_g(_NVME, 'front')} both.",
            ),
        ],
        config=[
            UseCaseItem(category_id="chassis", option_id="front-accessed", qty=1, rationale="10 °C more line for the L4s."),
            UseCaseItem(category_id="accelerator", option_id="nvidia-l4", qty=2, rationale="Vision inference."),
        ],
        outcomes=[Stat(label="Line", value=f"{_g(_INF, 'front')} front, {_g(_INF, 'rear')} rear")],
    ),
    UseCase(
        id="ship",
        title="A rack on a ship",
        summary="A conventional rear-cabled rack in an engine-room-adjacent space.",
        narrative=[
            L(
                novice=(
                    "On a ship, the rack may be a normal one cabled from the "
                    "back. The rear-accessed box fits it. Without graphics "
                    "cards or NVMe drives, the choice of box costs nothing in "
                    "heat."
                ),
                standard=(
                    f"Rear accessed for a rear-cabled rack. The telco build is "
                    f"{_g(_TEL, 'rear')} either way; the orientation cost "
                    "appears only once an A2 or L4 is added."
                ),
                expert=f"Rear accessed; telco build {_g(_TEL, 'rear')}; cost 0 without GPUs.",
            ),
            L(
                novice="Above 50 °C the server must have both power supplies working together.",
                standard="An Edge2 room (55 °C) would need the redundant supply pair and no drives or GPUs that stop at a lower class.",
                expert="Edge2 needs the PSU pair and no lower-class parts.",
            ),
        ],
        config=[
            UseCaseItem(category_id="chassis", option_id="rear-accessed", qty=1, rationale="The rack is cabled from the back."),
            UseCaseItem(category_id="power", option_id="psu-ac", qty=2, rationale="Ship's AC supply."),
        ],
        outcomes=[Stat(label="Line", value=f"{_g(_TEL, 'rear')} (SAS SSD binds)")],
    ),
]
