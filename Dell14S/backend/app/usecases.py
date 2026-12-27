"""Three buyers, each reading a claim as a wattage. Hours and watts labelled
Dell's are Dell's; the rest is the twin's estimate. Backend data."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem


def _item(category, option, why):
    return UseCaseItem(category_id=category, option_id=option, qty=1, rationale=why)


USE_CASES: list[UseCase] = [
    UseCase(
        id="office-day",
        title="A day of documents away from a socket",
        summary="Read the productivity claim, not the number on the box.",
        narrative=[
            L(
                standard=(
                    "The 39-hour and 29-hour figures are local video, the "
                    "lightest test. Office work is the MobileMark 30 claim: "
                    "24 hours on the 14S and 14 on the 16S."
                ),
                novice=(
                    "The biggest battery number is for playing a saved film. "
                    "For office work, Dell's own figures are much lower: 24 "
                    "hours for the small laptop and 14 for the large."
                ),
                expert="Use MM30 claims (24 h, 14 h), not local video.",
            ),
            L(
                standard=(
                    "The two were tested on different processors, so check "
                    "which one you are ordering before trusting either."
                ),
                novice=(
                    "The two laptops were tested with different processors, "
                    "so first check which processor yours would have."
                ),
                expert="386H vs 322: match the SKU.",
            ),
        ],
        config=[
            _item("machine", "ds14260", "24 hours claimed, the longer of the two."),
            _item("processor", "cu9-386h", "The chip behind that claim; confirm it can be ordered."),
            _item("panel", "lcd", "A white page costs an OLED more, by the twin's estimate."),
        ],
        outcomes=[Stat(label="Dell's claim", value="24 h productivity = 2.92 W")],
    ),
    UseCase(
        id="evening-streaming",
        title="Films on the train and in bed",
        summary="The one case where the larger machine's claim is the longer one.",
        narrative=[
            L(
                standard=(
                    "Streaming: 26 hours on the 16S against 18 on the 14S, "
                    "same processor and brightness. The twin cannot say why "
                    "from Dell's pages, so treat the gap with care."
                ),
                novice=(
                    "For streaming, Dell says the bigger laptop lasts longer: "
                    "26 hours against 18. Nobody can tell why from what Dell "
                    "publishes, so do not rely on the difference."
                ),
                expert="26 h vs 18 h, unexplained.",
            ),
            L(
                standard="Screen brightness above the test's 150 nits shortens both.",
                novice=(
                    "Turning the screen brighter than Dell did in its test "
                    "will make either laptop run out sooner."
                ),
                expert="Above 150 nits the claim no longer applies.",
            ),
        ],
        config=[
            _item("machine", "ds16260", "26 hours of streaming claimed."),
            _item("processor", "cu7-355", "The chip both streaming claims used."),
        ],
        outcomes=[Stat(label="Dell's claim", value="26 h streaming = 2.69 W")],
    ),
    UseCase(
        id="lightest-bag",
        title="The lighter bag",
        summary="Three hundred grams less, and Dell's longest figure.",
        narrative=[
            L(
                standard=(
                    "The 14S starts at 1.49 kg against 1.79 kg for the 16S. "
                    "Its 39-hour local-video claim is the longest of the six."
                ),
                novice=(
                    "The small laptop is 300 grams lighter, and it has the "
                    "longest battery time of all: 39 hours of saved film."
                ),
                expert="1.49 vs 1.79 kg; 39 h local video.",
            ),
            L(
                standard="39 hours is an average of 1.79 W, which only a light workload reaches.",
                novice=(
                    "To last 39 hours the laptop has to sip power, about 1.8 "
                    "watts, which only very light use does."
                ),
                expert="1.79 W average needed.",
            ),
        ],
        config=[
            _item("machine", "ds14260", "Lighter, same pack."),
            _item("battery", "pack-70", "The same 70 Wh as the 16S."),
        ],
        outcomes=[Stat(label="Dell's claim", value="39 h local video = 1.79 W")],
    ),
]
