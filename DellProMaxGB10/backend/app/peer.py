"""The ``peer-lost`` scenario's page copy and drawing declarations (TI-012).

The trace itself is ``engine.simulate_peer_lost``; this is the prose around it.
Pure data, like every other content module here."""

from __future__ import annotations

from twinkit.viz import ChartSpec, HeroCounterSpec, TimelineSpec, Viz

from .engine import PEER_LOST
from .leveling import L
from .models import ScenarioInfo

SCENARIOS = [
    ScenarioInfo(
        id=PEER_LOST,
        title=L(
            novice="One box goes away",
            plain="The second box is lost",
            standard="The second unit is lost",
            technical="Peer loss under a layer split",
            expert="Peer loss",
        ),
        summary=L(
            novice=(
                "The two boxes are answering with the big model, then the "
                "second one restarts. See what stops, what comes back without "
                "help, and what else the first box could do."
            ),
            plain=(
                "The second unit drops out. The big model stops, comes back "
                "after a reload, and on a second loss a smaller model takes "
                "over on one box."
            ),
            standard=(
                "Two boxes are one node and also one failure domain: losing "
                "either stops the split model. The outage, the recovery, and "
                "the fallback to a model one box can serve."
            ),
            technical=(
                "Layer split with no replica: outage, boot / retrain / reload "
                "recovery, single-unit fallback model."
            ),
            expert="No-replica split: outage, reload, fallback.",
        ),
    ),
]

INTRO_TITLE = L(
    novice="Two boxes working as one also stop as one",
    plain="Lose either box and the big model stops",
    standard="Two boxes make one node and also one failure domain",
    technical="Peer loss: a layer split with one copy of each half",
    expert="GB10 pair, peer loss",
)

INTRO = L(
    novice=(
        "Each box holds half of the big model and there is no spare of either "
        "half. So when the second box restarts, or the cable comes out, the "
        "first box is left holding half a model and can write nothing at all. "
        "Watch the count of words not written, then watch the pieces come back "
        "one at a time: the second box, the cable's connection and last of all "
        "the model. The final step shows the other choice, a smaller model that "
        "one box can run on its own."
    ),
    plain=(
        "Each unit holds one half of the model and nothing holds a second "
        "copy. When the second unit is lost the big model stops completely. "
        "The unit boots, the link trains and the model is loaded again, about "
        "a minute and a half in all. The last step serves a smaller model on "
        "the surviving unit instead."
    ),
    standard=(
        "A layer split has no spare half. Lose the second unit and the "
        "survivor's half of the model generates nothing: the token rate goes to "
        "zero, not to half. The recovery is the pairing trace's own steps again, "
        "boot, link and split load, and the fallback is a smaller model that one "
        "unit can hold."
    ),
    technical=(
        "One replica per shard, one link: peer loss is total loss of the split "
        "model. Recovery cost from the pairing trace's durations; fallback is a "
        "model substitution."
    ),
    expert="Shard loss is model loss. Reload, or substitute a smaller model.",
)

ASSUMPTIONS = [
    L(
        novice=(
            "The program running the model cannot carry on with one box "
            "missing, and loads both halves again when the other returns. How "
            "real programs behave differs; NVIDIA's guide to joining two of "
            "these machines does not say."
        ),
        standard=(
            "The serving software cannot continue without its peer and reloads "
            "both halves when the peer returns. Runtimes differ, and NVIDIA's "
            "clustering guide says nothing about losing a link."
        ),
        expert="Assumed: no peer-loss tolerance; full reload. Undocumented by NVIDIA.",
    ),
    L(
        novice=(
            "Something restarts the program by itself as soon as the two boxes "
            "can talk again. Without that, the wait lasts until a person does it."
        ),
        standard=(
            "A supervisor restarts the server as soon as the link is up. Without "
            "one the outage lasts until someone does it by hand."
        ),
        expert="Assumed: supervised restart, zero latency.",
    ),
    L(
        novice=(
            "The times are made-up but consistent: they are the same ones the "
            "pairing story uses, and they leave out how long it takes to notice."
        ),
        standard=(
            "Durations are the pairing trace's illustrative timings. Time to "
            "detect the fault is not counted."
        ),
        expert="Illustrative timings; detection excluded.",
    ),
]

VIZ = Viz(
    hero_counters=[
        HeroCounterSpec(
            field="switchesBetweenUnits",
            label="Switches between the units",
            unit="switches",
            meaning="the two units are joined through a network switch, not one cable",
        ),
    ],
    charts=[
        ChartSpec(fields=["tokensPerSecond"], unit="tokens/s", labels=["token rate"]),
        ChartSpec(fields=["tokensLost"], unit="tokens", labels=["tokens not produced"]),
        ChartSpec(fields=["unitsAbleToServe"], unit="units", labels=["units able to serve"]),
        ChartSpec(
            fields=["memoryPoolGb", "requestedModelGb"],
            unit="GB",
            title="Memory pool against the model asked for",
            labels=["memory pool", "model requested"],
        ),
        ChartSpec(
            fields=["weightsFirstGb", "weightsSecondGb"],
            unit="GB",
            title="Weights resident, by unit",
            labels=["first unit", "second unit"],
        ),
    ],
    timeline=TimelineSpec(),
)
