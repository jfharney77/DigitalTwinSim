"""Use cases for the PowerEdge R860 twin: build sheets whose category and
option ids must resolve against the catalog (enforced in
``tests/test_catalog.py``). Product facts come from the sources in
``anatomy.py``; the deployments and quantities are representative, not
reported customer builds. Watts other than the processors' TDP are the
twin's estimates. No price is quoted."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="data-hall-full-build",
        title="A full four-socket build in a data hall",
        summary="The build the trace ends on: 2,288 W on two 2,400 W supplies and a 200 to 240 V feed.",
        narrative=[
            L(
                standard=(
                    "A database team wants 240 cores and all 64 DIMM slots "
                    "in 2U. The build's planning figure is 2,288 W: 1,400 W "
                    "of processor TDP from Intel and 888 W of estimates for "
                    "everything else. With two supply bays the question is "
                    "which single supply covers that. Of Dell's five, the "
                    "2,400 W and 2,800 W do."
                ),
                novice=(
                    "A team wants the biggest version of this server: four "
                    "60-core processors and every memory slot filled. The "
                    "parts add up to 2,288 watts on this twin's sums. The "
                    "server has two power supplies, and the team wants it "
                    "to keep running if one fails. So one supply has to "
                    "give at least 2,288 watts by itself. Two of Dell's "
                    "five sizes can."
                ),
                expert="240 cores, 64 DIMMs: 2,288 W DC (1,400 W TDP + 888 W est). 1+1 needs 2,400 or 2,800 W.",
            ),
            L(
                standard=(
                    "On the hall's 200 to 240 V feeds two 2,400 W Platinum "
                    "supplies share 1,144 W each, and either carries the "
                    "build with 112 W spare. The margin is thin against "
                    "the estimates: if the estimated parts were 13% "
                    "larger, 2,400 W would stop being enough "
                    "and the 2,800 W supply, with 512 W spare, would be "
                    "the safer order."
                ),
                novice=(
                    "The data hall provides 200 to 240 volt mains, so each "
                    "2,400 watt supply gives its full rating. Either one "
                    "can run the server with 112 watts left over. That is "
                    "not a large margin. If this twin's estimates for "
                    "memory, drives and fans are an eighth too low, the "
                    "2,400 watt supply would not be enough and the 2,800 "
                    "watt one would be the right choice."
                ),
                expert="High line: 2 x 2,400 W Pt, 112 W headroom, flips at 1.13x estimates; 2,800 W gives 512 W.",
            ),
        ],
        config=[
            UseCaseItem(category_id="processors", option_id="cpu-8490h", qty=4,
                        rationale="60 cores a socket; 1,400 W of TDP between them."),
            UseCaseItem(category_id="memory", option_id="dimm-64", qty=64,
                        rationale="Every slot; two per channel, so 4400 MT/s."),
            UseCaseItem(category_id="rest", option_id="nvme", qty=8,
                        rationale="Data and log drives."),
            UseCaseItem(category_id="rest", option_id="pcie-card", qty=4,
                        rationale="Network and storage cards."),
            UseCaseItem(category_id="power", option_id="psu-2400", qty=2,
                        rationale="The smallest supply that carries 2,288 W alone."),
            UseCaseItem(category_id="feed", option_id="feed-high", qty=2,
                        rationale="One feed per supply; full rating at this voltage."),
        ],
        outcomes=[
            Stat(label="Build", value="2,288 W DC (1,400 W Intel TDP, 888 W estimated)"),
            Stat(label="One supply at 200 to 240 V", value="2,400 W: 112 W spare, 1+1 holds"),
            Stat(label="Margin against the estimates", value="Holds until the estimated parts are 1.13 times larger"),
        ],
    ),
    UseCase(
        id="branch-room-low-line",
        title="A four-socket server in a room with 120 V outlets",
        summary="Where the redundancy question moves to the wall.",
        narrative=[
            L(
                standard=(
                    "A branch site has a comms room with 120 V, 20 A "
                    "circuits and no 208 V feed. On 100 to 120 V the "
                    "1,800 W and 2,800 W supplies are not listed at all, "
                    "and the largest output from the other three is "
                    "1,400 W, from the 2,400 W unit (Dell's technical "
                    "guide). A build has to fit under that "
                    "to be 1+1."
                ),
                novice=(
                    "A small site has only ordinary 120 volt outlets. On "
                    "that voltage Dell's two largest supplies are not "
                    "offered, and the most any of the others can give is "
                    "1,400 watts. So for the server to survive losing a "
                    "supply, everything inside it has to need less than "
                    "1,400 watts."
                ),
                expert="Low line only: largest single-supply output 1,400 W (2,400 W unit).",
            ),
            L(
                standard=(
                    "The light build fits: 1,226 W on two 2,400 W supplies "
                    "leaves 174 W spare on one. The same build on 1,400 W "
                    "supplies does not, because those give 1,050 W here. "
                    "The full build cannot be made redundant in this room "
                    "with any supply: its four processors are 1,400 W by "
                    "Intel's TDP before memory, drives or fans are "
                    "counted. It would run on two supplies and stop being "
                    "protected the moment it was plugged in."
                ),
                novice=(
                    "The light build needs 1,226 watts, so it fits, but "
                    "only with the 2,400 watt supplies, which give 1,400 "
                    "here. The full build needs 2,288 watts. Its four "
                    "processors alone are 1,400. No supply Dell sells can "
                    "protect it on this mains. It would still switch on "
                    "and run on two supplies, and that is the trap: "
                    "nothing looks wrong until one of them fails."
                ),
                expert="Light: +174 W on 2,400 W units, -176 W on 1,400 W units. Full: no supply; TDP alone is 1,400 W.",
            ),
        ],
        config=[
            UseCaseItem(category_id="processors", option_id="cpu-6418h", qty=4,
                        rationale="185 W each keeps the build under one supply's low-line output."),
            UseCaseItem(category_id="memory", option_id="dimm-64", qty=32,
                        rationale="One per channel, 4800 MT/s."),
            UseCaseItem(category_id="rest", option_id="nvme", qty=4,
                        rationale="Boot aside, four data drives."),
            UseCaseItem(category_id="rest", option_id="pcie-card", qty=2,
                        rationale="Two network cards."),
            UseCaseItem(category_id="power", option_id="psu-2400", qty=2,
                        rationale="1,400 W at this voltage; the 1,400 W unit gives 1,050 W."),
            UseCaseItem(category_id="feed", option_id="feed-low", qty=2,
                        rationale="What the room has."),
        ],
        outcomes=[
            Stat(label="Light build on 2,400 W supplies", value="1,226 W against 1,400 W: 174 W spare, 1+1 holds"),
            Stat(label="Light build on 1,400 W supplies", value="1,226 W against 1,050 W: 176 W short"),
            Stat(label="Full build, any supply", value="2,288 W against 1,400 W at most: 888 W short"),
        ],
    ),
]
