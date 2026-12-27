"""Three ways the Pro Max with GB10 is bought, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
Quantities count units or parts; token rates and model sizes are the
trace's illustrative figures unless the anatomy sources say otherwise.
"""

from __future__ import annotations

from .leveling import L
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
            L(
                standard=(
                    "The team already runs a 120-billion-parameter model on one "
                    "unit and finds it too weak for long contracts. The model they "
                    "want is about 235 billion parameters, 141 GB in a 4-bit "
                    "format. One unit has 128 GB, and the load fails."
                ),
                novice=(
                    "The legal team already runs an AI model on one unit. The size "
                    "of a model is counted in parameters, the numbers it is made "
                    "of, and this one has 120 billion. The team finds it is not "
                    "good enough for long contracts. The model they want has about "
                    "235 billion parameters. Stored in a compact format that uses "
                    "about 4 bits for each parameter, it takes 141 GB. One unit has "
                    "128 GB of memory, so when they try to load the model, it "
                    "fails."
                ),
                expert=(
                    "A 120B model on one unit is too weak for long contracts. The "
                    "target is about 235B parameters, 141 GB at 4-bit. One unit has "
                    "128 GB; the load fails."
                ),
            ),
            L(
                standard=(
                    "They buy a second unit and the 50 cm cable, and join the two "
                    "ConnectX-7 adapters port to port. There is no switch to buy, "
                    "configure or secure, and the link between the boxes carries "
                    "nothing but the pair's own traffic. A runtime splits the model "
                    "by layer; the first load takes under a minute while half the "
                    "weights cross the cable."
                ),
                novice=(
                    "They buy a second unit and the 50 cm cable, and plug the cable "
                    "straight from the ConnectX-7 network adapter in one unit to "
                    "the one in the other. There is no network switch to buy, set "
                    "up or protect, and the cable carries nothing except traffic "
                    "between these two boxes. Software called a runtime divides the "
                    "model between the two units, with the first layers in one and "
                    "the rest in the other. The first time the model is loaded "
                    "takes less than a minute, while half of its weights are sent "
                    "across the cable."
                ),
                expert=(
                    "A second unit and the 50 cm cable, ConnectX-7 to ConnectX-7: "
                    "no switch to buy, configure or secure, and a link carrying "
                    "only the pair's traffic. A runtime splits by layer; first load "
                    "takes under a minute while half the weights cross."
                ),
            ),
            L(
                standard=(
                    "The trade-off is visible on the first answer. The pair "
                    "produces about 13.5 tokens per second where the smaller model "
                    "produced about 55. Most of that is the size of the model, not "
                    "the cable, and for a document review that runs unattended it "
                    "is acceptable. They keep the smaller model for interactive "
                    "work."
                ),
                novice=(
                    "The cost shows up in the very first answer. A model writes its "
                    "answer in small pieces called tokens. The pair produces about "
                    "13.5 tokens every second, where the smaller model produced "
                    "about 55. Most of that difference comes from the model being "
                    "bigger, not from the cable. The team uses the big model to "
                    "review documents with nobody waiting at the screen, so the "
                    "speed is acceptable. They keep the smaller model for work "
                    "where a person is waiting for each reply."
                ),
                expert=(
                    "About 13.5 tokens/s on the pair against about 55 on the "
                    "smaller model, mostly model size and not the cable. Acceptable "
                    "for unattended document review; the smaller model stays for "
                    "interactive work."
                ),
            ),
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
            L(
                standard=(
                    "The developer's model is 60 GB and fits in one unit with room "
                    "for a long conversation. It generates about 55 tokens per "
                    "second. A second unit looks like an obvious upgrade."
                ),
                novice=(
                    "The developer's model takes 60 GB. It fits in one unit, with "
                    "memory left over for a long conversation. It writes about 55 "
                    "tokens, small pieces of text, every second. Buying a second "
                    "unit looks like an obvious way to make it faster."
                ),
                expert=(
                    "A 60 GB model fits one unit with room for a long context and "
                    "generates about 55 tokens/s. A second unit looks like an "
                    "upgrade."
                ),
            ),
            L(
                standard=(
                    "The arithmetic says otherwise. Split by layer across two "
                    "units, each token still reads the same bytes from memory, "
                    "first in one box and then in the other, and adds two cable "
                    "crossings. The trace's own formula puts the split version "
                    "slightly slower than the single box, and one community "
                    "measurement of a 120-billion-parameter model found the same: "
                    "a few percent slower on two units at best."
                ),
                novice=(
                    "The arithmetic says it would not be faster. Suppose the model "
                    "is divided between two units, with some of its layers in each. "
                    "For every token, the same amount of data still has to be read "
                    "from memory, first in one box and then in the other. On top of "
                    "that, the token has to cross the cable twice. The formula used "
                    "in the trace puts the divided version slightly slower than a "
                    "single box. One measurement by a member of the user community, "
                    "using a model of 120 billion parameters, found the same thing. "
                    "At best, two units were a few percent slower."
                ),
                expert=(
                    "Split by layer, each token reads the same bytes, first in one "
                    "box then the other, plus two cable crossings. The trace's "
                    "formula puts the split slightly slower, and one community "
                    "measurement of a 120B model agrees: a few percent slower at "
                    "best."
                ),
            ),
            L(
                standard=(
                    "A second unit does help with other things: a second model "
                    "loaded at the same time, more simultaneous users, or a model "
                    "that does not fit. For one stream of one model that fits, the "
                    "developer keeps one box."
                ),
                novice=(
                    "A second unit does help with other things. It can keep a "
                    "second model loaded at the same time, it can serve more people "
                    "at once, and it makes it possible to run a model that is too "
                    "big for one unit. But for one conversation with one model that "
                    "already fits, the developer stays with a single box."
                ),
                expert=(
                    "A second unit helps with a second loaded model, more "
                    "concurrent users or a model that does not fit. For one stream "
                    "of a model that fits, one box."
                ),
            ),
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
            L(
                standard=(
                    "Two researchers each have a unit on their desk. During the "
                    "day each runs models that fit in 128 GB, independently, at "
                    "full single-box speed."
                ),
                novice=(
                    "Two researchers each have a unit on their own desk. During the "
                    "day, each of them runs models that fit in the 128 GB of memory "
                    "in one unit. The two units work separately, and each runs at "
                    "the full speed of a single box."
                ),
                expert=(
                    "Two researchers, a unit each. By day each runs models that fit "
                    "in 128 GB, independently, at single-box speed."
                ),
            ),
            L(
                standard=(
                    "Once a week they evaluate a model that needs both. The units "
                    "are moved side by side and joined with one cable. Because "
                    "there is no switch, there is no shared network equipment to "
                    "book or reconfigure: plugging in the cable is the whole "
                    "change, and NVIDIA's setup tool brings the link up in about "
                    "ten minutes the first time."
                ),
                novice=(
                    "Once a week they test a model that needs both units. They move "
                    "the units next to each other and join them with one cable. "
                    "There is no network switch involved, so there is no shared "
                    "network equipment to reserve or to set up differently. "
                    "Plugging in the cable is the only change. The first time they "
                    "do it, NVIDIA's setup tool gets the connection working in "
                    "about ten minutes."
                ),
                expert=(
                    "Weekly, the units go side by side on one cable. No switch "
                    "means no shared network equipment to book or reconfigure; "
                    "NVIDIA's setup tool brings the link up in about ten minutes "
                    "the first time."
                ),
            ),
            L(
                standard=(
                    "The overnight run is slower per token than their daytime "
                    "work, as the trace predicts, and nobody is waiting on it. In "
                    "the morning the cable comes out and the pair is two computers "
                    "again. Nothing about either unit was changed by having been "
                    "half of a node."
                ),
                novice=(
                    "The run that goes on overnight writes each token, each small "
                    "piece of text, more slowly than their daytime work does. The "
                    "trace predicts exactly that, and it does not matter, because "
                    "nobody is sitting waiting for the result. In the morning they "
                    "unplug the cable and the pair is two separate computers again. "
                    "Neither unit has been changed in any way by having been half "
                    "of a larger machine for a night."
                ),
                expert=(
                    "The overnight run is slower per token, as the trace predicts, "
                    "and nobody waits on it. In the morning the cable comes out; "
                    "neither unit was changed."
                ),
            ),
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
