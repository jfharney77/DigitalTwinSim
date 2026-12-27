"""Three places an XE8545 is considered for, as data. Representative, not Dell
customer accounts; every outcome is read from the engine, and the model sizes
are the twin's round numbers, not any named model's."""

from __future__ import annotations

from .engine import evaluate
from .leveling import L
from .models import BuildRequest, Stat, UseCase, UseCaseItem
from .rules import Build

BUILDS: dict[str, Build] = {
    "big-model": Build(gpu="80", cpu="7763", inlet_c=24, altitude_m=0),
    "warm-hall": Build(gpu="40", cpu="7713", inlet_c=30, altitude_m=0),
    "mountain-lab": Build(gpu="80", cpu="75F3", inlet_c=26, altitude_m=1_600),
}


def _outcomes(case_id: str) -> list[Stat]:
    v = evaluate(BUILDS[case_id])
    status = {"in-support": "in support", "warning": "in support, iDRAC warns", "out-of-support": "out of support"}
    return [
        Stat(label="Room ceiling", value=f"{v.ceiling_c:g} °C, set by {v.ceiling_set_by}"
             + (" (slope assumed)" if v.slope_assumed else "")),
        Stat(label="At this inlet", value=f"{v.build.inlet_c} °C: {status[v.status]}"),
        Stat(label="GPU memory", value=f"{v.gpu_memory_gb} GB in four GPUs"),
        Stat(label="The other module here", value=f"{v.other_memory_gb} GB, {v.other_ceiling_c:g} °C"),
    ]


def _req(case_id: str) -> BuildRequest:
    return BuildRequest(**BUILDS[case_id]._asdict())


USE_CASES: list[UseCase] = [
    UseCase(
        id="big-model",
        title="A model too big for 160 GB",
        summary=L(
            novice="A team whose model needs about 250 GB of GPU memory must take the 80 GB GPUs, and a hall kept at 24 °C.",
            standard="About 250 GB of weights and state fits in 320 GB, not 160: the 80 GB build, in a 24 °C hall, in support.",
            expert="~250 GB working set: 80 GB build; 24 °C OK.",
        ),
        narrative=[
            L(novice="A research group trains a model whose weights and working memory come to about 250 GB.",
              standard="A training job with a working set of about 250 GB (the twin's figure).",
              expert="250 GB working set."),
            L(novice="Only the 80 GB GPUs hold it in one server, so the hall has to stay at or below 28 °C; theirs runs at 24.",
              standard="Only 4 x 80 GB holds it; the hall must stay at or below 28 °C, and at 24 °C it has 4 °C of margin.",
              expert="80 GB forced; 4 °C margin at 24 °C."),
        ],
        config=[UseCaseItem(category_id="gpu", option_id="80", qty=4, rationale="Memory."),
                UseCaseItem(category_id="processor", option_id="7763", qty=2, rationale="Data loading."),
                UseCaseItem(category_id="room", option_id="cool", qty=1, rationale="28 °C ceiling.")],
        outcomes=_outcomes("big-model"), build=_req("big-model"),
    ),
    UseCase(
        id="warm-hall",
        title="Inference in a warm hall",
        summary=L(
            novice="A hall that runs at 30 °C in summer keeps the 40 GB build in support; the 80 GB build would be out of it.",
            standard="A 30 °C hall: the 40 GB build has 5 °C left; the 80 GB build would be 2 °C past its 28 °C.",
            expert="30 °C: 40 GB OK, 80 GB out.",
        ),
        narrative=[
            L(novice="A hosting company runs its halls warm to save on cooling, up to 30 °C in summer.",
              standard="A colocation hall run warm, 30 °C at the inlet in summer.",
              expert="30 °C inlet."),
            L(novice="Its inference models fit in 40 GB per GPU, so the smaller module keeps the server inside what Dell supports.",
              standard="The models fit in 40 GB per GPU; the 40 GB module stays in support where the 80 GB one would not.",
              expert="40 GB fits; stays in A2."),
        ],
        config=[UseCaseItem(category_id="gpu", option_id="40", qty=4, rationale="Fits the models."),
                UseCaseItem(category_id="processor", option_id="7713", qty=2, rationale="Cores at 225 W."),
                UseCaseItem(category_id="room", option_id="a2", qty=1, rationale="35 °C ceiling.")],
        outcomes=_outcomes("warm-hall"), build=_req("warm-hall"),
    ),
    UseCase(
        id="mountain-lab",
        title="A university lab at 1,600 m",
        summary=L(
            novice="High up, thinner air cools less. At 1,600 m the 80 GB build's limit falls below the lab's 26 °C.",
            standard="At 1,600 m the 80 GB ceiling is about 25.7 °C on the twin's assumed slope: a 26 °C lab is just out of support.",
            expert="1600 m: 80 GB ~25.7 °C (assumed); 26 °C out.",
        ),
        narrative=[
            L(novice="A university's machine room sits 1,600 m above sea level and runs at 26 °C.",
              standard="A machine room at 1,600 m, 26 °C at the inlet.",
              expert="1600 m, 26 °C."),
            L(novice="Dell takes one degree off for every 300 m above 900 m. Dell prints that only for the normal range; applied to the 80 GB limit too, it leaves the lab just too warm.",
              standard="Table 28's slope takes 2.3 °C off at 1,600 m. Dell prints it for A2 only; applied to the 28 °C cell (the twin's assumption) the 80 GB build is out by about 0.3 °C.",
              expert="-2.3 °C; 80 GB out by ~0.3 °C (assumed slope)."),
        ],
        config=[UseCaseItem(category_id="gpu", option_id="80", qty=4, rationale="Memory."),
                UseCaseItem(category_id="processor", option_id="75F3", qty=2, rationale="Fast cores."),
                UseCaseItem(category_id="room", option_id="cool", qty=1, rationale="Altitude.")],
        outcomes=_outcomes("mountain-lab"), build=_req("mountain-lab"),
    ),
]
