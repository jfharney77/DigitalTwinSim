"""Three ways the Pro Max with GB10 is bought, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
Quantities count units or parts; token rates and model sizes are the
trace's illustrative figures unless the anatomy sources say otherwise.
"""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="the-model-one-box-refuses",
        title="Running a model one box refuses, on documents that cannot leave",
        summary=(
            "A legal team wants a larger open-weights model than one unit "
            "holds, on premises, without building a server room."
        ),
        narrative=[
            "The team already runs a 120-billion-parameter model on one "
            "unit and finds it too weak for long contracts. The model they "
            "want is about 235 billion parameters, 141 GB in a 4-bit "
            "format. One unit has 128 GB, and the load fails.",
            "They buy a second unit and the 50 cm cable, and join the two "
            "ConnectX-7 adapters port to port. There is no switch to buy, "
            "configure or secure, and the link between the boxes carries "
            "nothing but the pair's own traffic. A runtime splits the model "
            "by layer; the first load takes under a minute while half the "
            "weights cross the cable.",
            "The trade-off is visible on the first answer. The pair "
            "produces about 13.5 tokens per second where the smaller model "
            "produced about 55. Most of that is the size of the model, not "
            "the cable, and for a document review that runs unattended it "
            "is acceptable. They keep the smaller model for interactive "
            "work.",
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="promax-gb10", qty=2,
                        rationale="Two units hold 256 GB between them; one cannot hold the model."),
            UseCaseItem(category_id="memory", option_id="lpddr5x-128", qty=2,
                        rationale="The 141 GB model needs both 128 GB pools."),
            UseCaseItem(category_id="cable", option_id="qsfp-dac", qty=1,
                        rationale="The whole network between the units."),
            UseCaseItem(category_id="topology", option_id="pair-direct", qty=1,
                        rationale="Port to port, no switch."),
            UseCaseItem(category_id="quantization", option_id="four-bit", qty=1,
                        rationale="At 8 bits the same model would not fit in two units either."),
            UseCaseItem(category_id="runtime", option_id="layer-split", qty=1,
                        rationale="Keeps cable traffic to kilobytes per token."),
            UseCaseItem(category_id="storage", option_id="nvme-4tb-sed", qty=2,
                        rationale="Several large models kept locally, encrypted at rest."),
        ],
        outcomes=[
            Stat(label="Largest model resident", value="141 GB across two units (illustrative)"),
            Stat(label="Switches between the units", value="0"),
            Stat(label="Token rate", value="About 13.5 per second, against about 55 for the model that fits one unit (illustrative)"),
        ],
    ),
    UseCase(
        id="stay-with-one",
        title="A model that fits: stay with one box",
        summary=(
            "A developer running a coding assistant locally asks whether a "
            "second unit would make it faster. It would not."
        ),
        narrative=[
            "The developer's model is 60 GB and fits in one unit with room "
            "for a long conversation. It generates about 55 tokens per "
            "second. A second unit looks like an obvious upgrade.",
            "The arithmetic says otherwise. Split by layer across two "
            "units, each token still reads the same bytes from memory, "
            "first in one box and then in the other, and adds two cable "
            "crossings. The trace's own formula puts the split version "
            "slightly slower than the single box, and one community "
            "measurement of a 120-billion-parameter model found the same: "
            "a few percent slower on two units at best.",
            "A second unit does help with other things: a second model "
            "loaded at the same time, more simultaneous users, or a model "
            "that does not fit. For one stream of one model that fits, the "
            "developer keeps one box.",
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="promax-gb10", qty=1,
                        rationale="The model fits; a second unit adds crossings, not speed."),
            UseCaseItem(category_id="memory", option_id="lpddr5x-128", qty=1,
                        rationale="60 GB of weights with headroom for context."),
            UseCaseItem(category_id="topology", option_id="single-unit", qty=1,
                        rationale="One address space is the fastest arrangement for a model that fits."),
            UseCaseItem(category_id="storage", option_id="nvme-2tb", qty=1,
                        rationale="A few models and their variants."),
            UseCaseItem(category_id="software", option_id="dgx-os", qty=1,
                        rationale="The inference stack is preinstalled."),
        ],
        outcomes=[
            Stat(label="Token rate, one unit", value="About 55 per second (illustrative)"),
            Stat(label="Token rate, same model split across two", value="About 52 per second (the trace's arithmetic)"),
            Stat(label="Cables", value="0"),
        ],
    ),
    UseCase(
        id="two-desks-one-night",
        title="Two units that are two computers by day and one node at night",
        summary=(
            "A small research group gives each of two people a unit and "
            "cables them together for the weekly large-model run."
        ),
        narrative=[
            "Two researchers each have a unit on their desk. During the "
            "day each runs models that fit in 128 GB, independently, at "
            "full single-box speed.",
            "Once a week they evaluate a model that needs both. The units "
            "are moved side by side and joined with one cable. Because "
            "there is no switch, there is no shared network equipment to "
            "book or reconfigure: plugging in the cable is the whole "
            "change, and NVIDIA's setup tool brings the link up in about "
            "ten minutes the first time.",
            "The overnight run is slower per token than their daytime "
            "work, as the trace predicts, and nobody is waiting on it. In "
            "the morning the cable comes out and the pair is two computers "
            "again. Nothing about either unit was changed by having been "
            "half of a node.",
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="promax-gb10", qty=2,
                        rationale="Two independent workstations most of the time."),
            UseCaseItem(category_id="link", option_id="connectx-7", qty=2,
                        rationale="Already in each unit; pairing needs no added hardware but the cable."),
            UseCaseItem(category_id="cable", option_id="qsfp-dac", qty=1,
                        rationale="Plugged in for the weekly run, removed after."),
            UseCaseItem(category_id="topology", option_id="pair-direct", qty=1,
                        rationale="No switch means no shared equipment to schedule."),
            UseCaseItem(category_id="power", option_id="usbc-280w", qty=2,
                        rationale="Each unit keeps its own adapter and socket."),
        ],
        outcomes=[
            Stat(label="By day", value="Two units, 128 GB each, independent"),
            Stat(label="By night", value="One node, 256 GB pooled, two address spaces"),
            Stat(label="Equipment added to pair them", value="One cable"),
        ],
    ),
]
