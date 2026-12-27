"""Three builds an R760xd2 is considered for, as data: the spec's three
guided scenarios. Representative, not Dell customer accounts. Every outcome
is read from the engine for the build the case names, so a use case cannot
promise what the tables or the twin's air do not give."""

from __future__ import annotations

from .engine import SETTER_NAME, judge, simulate
from .leveling import L
from .models import BuildRequest, Stat, UseCase, UseCaseItem
from .rules import Build

#: use case id -> the build it describes.
BUILDS: dict[str, Build] = {
    "full-of-disks": Build(tdp=125, config="cfg1-4x35", rear=True, room_c=35),
    "same-box-hot-room": Build(tdp=185, config="cfg2", rear=True, room_c=45),
    "add-a-gpu": Build(tdp=150, config="cfg3", rear=True, gpu="a2", room_c=30),
}


def request_for(build: Build) -> BuildRequest:
    return BuildRequest(**build._asdict())


def _outcomes(case_id: str) -> list[Stat]:
    s = judge(BUILDS[case_id])
    out = [Stat(label="Dell's tables", value=s.reason)]
    if s.ceiling_c is not None:
        out.append(Stat(label="Highest room temperature the tables allow",
                        value=f"{s.ceiling_c:g} °C" + (f", set by the {s.ceiling_part}" if s.ceiling_part else "")))
    if not s.refused:
        last = simulate(BUILDS[case_id])[-1]
        out += [
            Stat(label="Fan duty, and the part it is for (twin)", value=f"{SETTER_NAME[s.sets_fans]} at {s.fan_duty_pct:g} %"),
            Stat(label="Heat out of the back", value=f"{last.system_watts:g} W at {last.exhaust_c} °C (estimates beyond disks and processors)"),
        ]
    return out


USE_CASES: list[UseCase] = [
    UseCase(
        id="full-of-disks",
        title="Full of disks at 35 °C",
        summary=L(
            novice="An archive server with 28 hard disks in a normal data-hall room, where a disk ends up deciding how fast the fans spin.",
            standard="28 hard disks and two 125 W processors at 35 °C: allowed by Dell, and in the twin it is a rear disk, not a processor, that sets the fans.",
            expert="cfg 1, 4 x 3.5-inch rear, 2 x 125 W, 35 °C: rear disk sets the fans.",
        ),
        narrative=[
            L(
                novice=(
                    "A company keeps years of video and backups and wants as many disks per "
                    "rack slot as it can get. It fills the R760xd2 completely: twelve disks "
                    "at the front, twelve in the middle and four at the back, with two modest "
                    "125 watt processors because the work is mostly moving data, not computing."
                ),
                standard=(
                    "An object store wants the most capacity per rack unit: 28 x 3.5-inch disks "
                    "(configuration 1 with the four-bay rear module) and two 125 W processors, "
                    "since the workload is I/O-bound."
                ),
                expert="Capacity-first object store: 28 x 3.5-inch, 2 x 125 W.",
            ),
            L(
                novice=(
                    "Dell's tables allow it at 35 °C. In the twin the processors are fine; the "
                    "part the fans have to work for is one of the four disks at the back, "
                    "breathing the processors' warm exhaust."
                ),
                standard=(
                    "Table 3 allows 125 W in configuration 1 at 35 °C. In the twin's air the "
                    "rear disks, sitting in the processors' exhaust, reach their limit before "
                    "the processors reach theirs, so a disk sets the fan speed."
                ),
                expert="Allowed at A2; twin: rear HDD binds before the CPU.",
            ),
        ],
        config=[
            UseCaseItem(category_id="configurations", option_id="cfg1-4x35", qty=1, rationale="The four-bay rear module: 28 disks in all."),
            UseCaseItem(category_id="processors", option_id="cpu125", qty=2, rationale="I/O-bound work; configuration 1 takes 150 W at most anyway."),
            UseCaseItem(category_id="drives", option_id="hdd22", qty=28, rationale="The largest 3.5-inch disk Dell lists."),
        ],
        outcomes=_outcomes("full-of-disks"),
        build=request_for(BUILDS["full-of-disks"]),
    ),
    UseCase(
        id="same-box-hot-room",
        title="The same kind of box in a 45 °C room",
        summary=L(
            novice="A server room with no air conditioning. Dell says no to the big processors and to the drives at the back.",
            standard="At 45 °C (ASHRAE A4) the tables refuse 185 W processors and the rear module; the build has to shrink to run there.",
            expert="A4: 185 W and the rear module refused.",
        ),
        narrative=[
            L(
                novice=(
                    "A site wants to save energy by running its servers in warm outside air, "
                    "up to 45 °C. It orders the faster processors, 185 watts each, and keeps "
                    "the two drives at the back."
                ),
                standard=(
                    "A free-cooled site runs at up to 45 °C, ASHRAE A4. The order is "
                    "configuration 2 with two 185 W processors and the 2 x 2.5-inch rear module."
                ),
                expert="Free-cooled site, A4; cfg 2, 2 x 185 W, rear 2 x 2.5-inch.",
            ),
            L(
                novice=(
                    "Dell's list for hot rooms says no twice: no processors of 185 watts or "
                    "more, and no drive module at the back. Drop to 165 watt processors and "
                    "remove the rear drives, and the tables allow it."
                ),
                standard=(
                    "The A4 list refuses both: \"CPU TDP equal or greater than 185 W are not "
                    "supported\" and \"Rear storage module is not supported.\" With 165 W "
                    "processors and no rear module the tables allow it, two PSUs in redundant "
                    "mode and no BOSS-N1."
                ),
                expert="Refused twice; 165 W, no rear, 2 PSUs, no BOSS passes A4.",
            ),
        ],
        config=[
            UseCaseItem(category_id="configurations", option_id="cfg2", qty=1, rationale="Room for 185 W processors in Table 3."),
            UseCaseItem(category_id="processors", option_id="cpu185", qty=2, rationale="The fastest parts Table 3 lists; refused at A4."),
            UseCaseItem(category_id="extras", option_id="psu-pair", qty=1, rationale="Required at A3 and A4."),
        ],
        outcomes=_outcomes("same-box-hot-room"),
        build=request_for(BUILDS["same-box-hot-room"]),
    ),
    UseCase(
        id="add-a-gpu",
        title="Add a GPU for video analytics",
        summary=L(
            novice="Putting a small graphics card in for video work: only one layout allows it, and only in a 30 °C room.",
            standard="An NVIDIA A2 for video analytics: configuration 3 only, and the room limit drops to 30 °C.",
            expert="A2 GPU: cfg 3 only, 30 °C.",
        ),
        narrative=[
            L(
                novice=(
                    "A video-surveillance company records to the disks and wants to look for "
                    "objects in the footage on the same server, with a small NVIDIA A2 card."
                ),
                standard=(
                    "A surveillance archive wants inference beside the recordings: one NVIDIA "
                    "A2 in the full-height riser of configuration 3."
                ),
                expert="VMS archive + A2 inference, cfg 3.",
            ),
            L(
                novice=(
                    "Dell allows the card only in configuration 3, and only up to 30 °C. In a "
                    "35 °C room the same build is refused."
                ),
                standard=(
                    "Table 4 supports GPUs only in configuration 3, at 30 °C. The card, not the "
                    "processor, now sets the build's room limit; at 35 °C the build is refused."
                ),
                expert="Table 4: cfg 3 at 30 °C; GPU sets the ceiling.",
            ),
        ],
        config=[
            UseCaseItem(category_id="configurations", option_id="cfg3", qty=1, rationale="The only configuration Table 4 supports a GPU in."),
            UseCaseItem(category_id="extras", option_id="gpu-a2", qty=1, rationale="A low-profile inference card."),
            UseCaseItem(category_id="processors", option_id="cpu150", qty=2, rationale="Headroom without the 185 W parts."),
        ],
        outcomes=_outcomes("add-a-gpu"),
        build=request_for(BUILDS["add-a-gpu"]),
    ),
]
