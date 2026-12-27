"""Three orders an R7625 is bought on, as data.

Each is a representative scenario, not a Dell customer. Every verdict and
outcome is read from the engine for the build the use case names
(``tests/test_catalog.py`` re-derives them), so a use case cannot promise a
build the rows do not allow.
"""

from __future__ import annotations

from .engine import build_model, to_rules
from .leveling import L
from .models import BuildRequest, Stat, UseCase, UseCaseItem
from .rules import dimm_slots_usable, memory_bandwidth_gbps, wired

#: use case id -> the build, as the page's option values.
BUILDS: dict[str, dict[str, str]] = {
    "the-store-default": {},
    "two-gpus": {"sockets": "2", "chassis": "24x25", "riser": "4", "gpu": "dw", "gpuCount": "2", "psus": "2"},
    "the-warm-room": {"sockets": "2", "cpu": "9224", "chassis": "24x25", "riser": "2", "dimmGb": "32",
                      "psus": "2", "ashrae": "A3"},
}


def request(case_id: str) -> BuildRequest:
    return BuildRequest.model_validate({**BuildRequest().model_dump(by_alias=True), **BUILDS[case_id]})


def _wire(case_id: str) -> dict[str, str]:
    return {k: str(v) for k, v in request(case_id).model_dump(by_alias=True).items()}


def _outcomes(case_id: str) -> list[Stat]:
    b = to_rules(request(case_id))
    m = build_model(b)
    s1, s2, l1, l2 = wired(b)
    return [
        Stat(label="Verdict", value=m.headline),
        Stat(label="Slots wired to CPU 1 / CPU 2", value=f"{s1} / {s2} ({l1 + l2} lanes)"),
        Stat(label="Usable DIMM sockets", value=f"{dimm_slots_usable(b)} of 24, {memory_bandwidth_gbps(b):.1f} GB/s"),
    ]


def _item(cat: str, opt: str, why: str) -> UseCaseItem:
    return UseCaseItem(category_id=cat, option_id=opt, qty=1, rationale=why)


USE_CASES: list[UseCase] = [
    UseCase(
        id="the-store-default",
        title="The store's starting build",
        summary="One EPYC 9124 and Riser Config 9: half the memory channels and three slots, all on processor 1.",
        narrative=[
            L(
                novice=(
                    "A buyer takes the server the way Dell's shop starts it: one processor, the big "
                    "3.5-inch drives, one power supply. It works. But the empty socket is holding "
                    "twelve memory slots and most of the card slots, and they stay unused until a "
                    "second processor arrives."
                ),
                standard=(
                    "Dell's default: one 200 W EPYC 9124, 12 x 3.5-inch, Riser Config 9, 64 GB "
                    "RDIMMs, one 800 W supply. Config 9 is the only one-processor row in Table 2, "
                    "so the build has three slots and twelve usable DIMM sockets."
                ),
                expert="1P 9124, Cfg 9: 3 slots / 32 lanes on CPU 1, 12 DIMMs, 460.8 GB/s.",
            ),
            L(
                novice=(
                    "Adding the second processor later brings those slots back without changing anything "
                    "else in the box, but the risers have to change too: every other riser configuration "
                    "needs both processors."
                ),
                standard=(
                    "A later second processor doubles the usable DIMM sockets and opens the other fifteen "
                    "riser configurations; Config 9's x16 slot is low profile, so no full-height x16 card "
                    "fits until then."
                ),
                expert="2P later: 24 DIMMs, 15 configs; Cfg 9's x16 is LP only.",
            ),
        ],
        config=[
            _item("processor", "cpu-9124", "The store default: 16 cores, 200 W."),
            _item("riser", "riser-9", "The only configuration for one processor."),
        ],
        outcomes=_outcomes("the-store-default"),
        build=_wire("the-store-default"),
    ),
    UseCase(
        id="two-gpus",
        title="Two double-wide GPUs",
        summary="A second processor, the 24 x 2.5-inch chassis and Riser Config 4 before the GPUs fit.",
        narrative=[
            L(
                novice=(
                    "A team wants two large graphics cards for inference. To get them, the order needs "
                    "a second processor, small drives at the front and riser configuration 4, whose "
                    "full-length slots Dell lists for two double-wide cards."
                ),
                standard=(
                    "Two double-wide GPUs need two processors (Config 4 is a two-processor row), a "
                    "chassis other than 12 x 3.5-inch (guide, as quoted) and Config 4's full-length "
                    "risers, whose card table (Table 8) allows two."
                ),
                expert="2P, 24x2.5, Cfg 4 (Table 8: DW max 2), A2 room.",
            ),
            L(
                novice=(
                    "The finished server must stay in an ordinary room. Dell's list for warmer rooms "
                    "allows no graphics card at all."
                ),
                standard="The build is A2 only: the A3 and A4 lists refuse every SW and DW GPU.",
                expert="A3/A4: no GPU.",
            ),
        ],
        config=[
            _item("riser", "riser-4", "Table 8 lists two double-wide cards in slots 2 and 7."),
            _item("chassis", "chassis-24x25", "Not 12 x 3.5-inch, where the guide allows no GPU."),
        ],
        outcomes=_outcomes("two-gpus"),
        build=_wire("two-gpus"),
    ),
    UseCase(
        id="the-warm-room",
        title="A warm room",
        summary="An A3 room: a 200 W processor, 32 GB DIMMs, two supplies and no GPU.",
        narrative=[
            L(
                novice=(
                    "The server will live in a room that may reach 40 °C. Dell's list for that room "
                    "allows only two of the eighteen processors, memory modules of 32 GB or less, two "
                    "power supplies, and no graphics card at all."
                ),
                standard=(
                    "ASHRAE A3: a 24-core 200 W EPYC 9224, 32 GB RDIMMs, two supplies, Riser Config 2 "
                    "and no GPU. Every line of the manual's A3 list is met."
                ),
                expert="A3: 9224 (200 W), 32 GB, 2 PSU, no GPU, no rear.",
            ),
            L(
                novice=(
                    "The store's default memory module is 64 GB, which that room does not allow, so the "
                    "order has to change it. The second processor is what brings the memory back up."
                ),
                standard=(
                    "The store default's 64 GB DIMMs are refused in A3; with 32 GB DIMMs the second "
                    "processor is what brings capacity back (24 x 32 GB = 768 GB)."
                ),
                expert="64 GB DIMMs refused in A3; 2P x 12 x 32 GB = 768 GB.",
            ),
        ],
        config=[
            _item("processor", "cpu-9224", "One of the two store processors at 200 W or less."),
            _item("memory", "dimm-32", "The largest DIMM the A3 list allows."),
        ],
        outcomes=_outcomes("the-warm-room"),
        build=_wire("the-warm-room"),
    ),
]
