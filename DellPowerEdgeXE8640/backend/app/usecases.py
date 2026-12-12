"""Use-case build sheets for the XE8640. Every id resolves against catalog.py
(tests/test_catalog.py). Quantities beyond the chassis's fixed ones, and the
buyers, are illustrative."""

from __future__ import annotations

from .leveling import L
from .models import Stat, UseCase, UseCaseItem


def _item(category: str, option: str, qty: int, rationale: str) -> UseCaseItem:
    return UseCaseItem(category_id=category, option_id=option, qty=qty, rationale=rationale)


_BASE = [
    _item("platform", "xe8640-4u", 1, "Fits the room as it is: no water to plumb."),
    _item("gpus", "hgx-h100-4", 1, "Four GPUs that can reach each other's memory directly."),
    _item("processors", "xeon-4th", 2, "The generation both Dell documents list."),
    _item("cooling", "laac", 1, "Gets 700 W off each GPU inside 4U."),
]

USE_CASES: list[UseCase] = [
    UseCase(
        id="training-node",
        title="A training node in a room with no water",
        summary=L(
            standard="A team fine-tunes models on a few of these in an existing air-cooled room.",
            novice="A team teaches AI models using a few of these servers in the computer room they already have.",
            expert="Fine-tuning, air-cooled room.",
        ),
        narrative=[
            L(
                standard=(
                    "A research group has rack space and power but no coolant "
                    "plant, and no budget to build one. Each XE8640 asks for "
                    "about 4,850 W at full load (an estimate) and puts all of "
                    "it into the hot aisle. The room's air handling, not the "
                    "server's plumbing, sets how many they can run."
                ),
                novice=(
                    "A research team has space and electricity but no water "
                    "pipes for cooling. Each of these servers uses about 4,850 "
                    "watts when busy, our estimate, and all of it becomes warm "
                    "air. So the room's air conditioning decides how many they "
                    "can have."
                ),
                expert="About 4.85 kW per node to air (estimate); CRAH capacity sets count.",
            ),
            L(
                standard=(
                    "A job that fits on four GPUs stays on NVLink. One that "
                    "does not goes out through the network cards to other "
                    "servers, which is slower, so model size decides whether "
                    "four GPUs per box is enough."
                ),
                novice=(
                    "If a job fits on the four chips, they can talk to each "
                    "other very quickly. A bigger job has to use the network "
                    "to other servers, which is slower."
                ),
                expert="Four-GPU NVLink domain; larger jobs go over the NICs.",
            ),
        ],
        config=[
            *_BASE,
            _item("memory", "ddr5-rdimm", 32, "All slots filled to stage training data."),
            _item("storage", "nvme-u2", 8, "Room for datasets and checkpoints."),
            _item("networking", "nic-400", 4, "One card per GPU for jobs across servers."),
            _item("power", "psu-2800", 4, "3+1: a failed supply does not stop a long run."),
        ],
        outcomes=[
            Stat(label="Heat to the room", value="all of the input, about 4,850 W at full load (estimate)"),
            Stat(label="Facility water", value="none"),
        ],
    ),
    UseCase(
        id="inference-node",
        title="An inference node near the people who use it",
        summary=L(
            standard="One server answers requests for a company's own models.",
            novice="One server answers people's questions using the company's own AI models.",
            expert="On-premises inference.",
        ),
        narrative=[
            L(
                standard=(
                    "A company runs its models on its own premises, in a small "
                    "data room that is air cooled. Four GPUs can each serve a "
                    "separate model, or share one too big for a single GPU."
                ),
                novice=(
                    "A company keeps its AI in its own small computer room, "
                    "cooled by air. The four chips can each run a different "
                    "model, or work together on one large one."
                ),
                expert="Air-cooled server room; 4 x 80 GB, split or pooled.",
            ),
            L(
                standard=(
                    "The room must hold the inlet at or below 35 °C, or lower "
                    "at altitude: 33 °C at 1,500 m. Inference load rises and "
                    "falls, but the cooling has to be sized for the peak."
                ),
                novice=(
                    "The air going into the server must be 35 degrees or "
                    "cooler, and cooler still high above sea level: 33 degrees "
                    "at 1,500 metres. The cooling has to cope with the busiest "
                    "moment."
                ),
                expert="A2 35 °C, 33 °C at 1,500 m; size for peak.",
            ),
        ],
        config=[
            *_BASE,
            _item("memory", "ddr5-rdimm", 16, "Half the slots: serving stages less data than training."),
            _item("storage", "nvme-u2", 2, "Model weights and logs."),
            _item("networking", "nic-400", 2, "Requests in and answers out, with a spare path."),
            _item("power", "psu-2800", 4, "3+1 for a service people depend on."),
        ],
        outcomes=[
            Stat(label="Inlet limit at 1,500 m", value="33 °C"),
            Stat(label="Usable power", value="8,400 W (3+1)"),
        ],
    ),
]
