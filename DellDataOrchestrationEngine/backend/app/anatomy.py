"""The teaching loop: pictures come in on the left, split into sure and unsure, and only the unsure ones pass a table with people."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("raw", "pictures", "New pictures", (2, 10, 13, 15), dict(
        novice="The pictures as they come from the camera, ten thousand each week in this example. Nobody has said yet what is on them.", standard="The raw pictures of a week, 10,000 in the example, without any marks.", expert="Raw dataset, trigger on new items.")),
    _r("program", "machine", "The program", (21, 10, 14, 15), dict(
        novice="A computer program that has learned to tell good welds from bad ones. For every picture it gives an answer and says how sure it is. Being sure and being right are two different things.",
        standard="The model that marks each picture first, with an answer and a figure for its confidence. That figure decides which way the picture goes.", expert="Pre-annotation model with confidence score.")),
    _r("sure", "machine", "Sure: passes alone", (41, 2, 15, 13), dict(
        novice="The upper way. Here go the pictures of which the program is sure. No person stands beside it.", standard="Pictures above the threshold. They go into the store with the program's answer, unseen.", expert="Above threshold, auto-accepted.")),
    _r("unsure", "hands", "Unsure: asks a person", (41, 20, 15, 13), dict(
        novice="The lower way. Here go the pictures of which the program isn't sure. They wait for a person.", standard="Pictures below the threshold, in a queue for people. The length of this queue is what everybody watches.", expert="Below threshold, human queue.")),
    _r("people", "hands", "The table with people", (41, 38, 15, 14), dict(
        novice="The people who know what a good weld looks like. They decide the pictures that were sent to them, and they can't see the ones that weren't. The block fills with the hours they need.",
        standard="People who mark the pictures and check each other's work. The fill shows their hours, with the first week as full.", expert="Labelling and QA tasks. Fill: hours against no-model baseline."), gauge="up"),
    _r("lesson", "machine", "The next lesson", (21, 38, 14, 14), dict(
        novice="What the people decided is used to teach a new version of the program. The hard cases teach it the most.", standard="A copy of the program is trained on the pictures that people have marked.", expert="Fine-tuning on new labels.")),
    _r("scales", "machine", "Scales: old against new", (2, 38, 13, 14), dict(
        novice="Before a new version may work, it takes the same test as the old one, on pictures kept aside for that. The better one gets the job.", standard="Both versions are tested on the same 10% of pictures that were kept aside. The new one takes over only if it wins. The test pictures are old ones, so they don't know the new camera either.",
        expert="Compare on held-out test split; promote on win. The split shares the old distribution.")),
    _r("store", "result", "The finished store: all 10,000, 50 to a square", (62, 2, 36, 31), dict(
        novice="All the pictures with their answers. Green ones were settled by the program and are right. Blue ones were seen by a person. Orange ones were settled by the program and are wrong. In the factory the orange ones look just like the green ones. Only this page shows you the difference.",
        standard="Every picture with its mark. Green is settled alone and right, blue was seen by a person, orange is settled alone and wrong. Orange is visible to you and not to the factory.", expert="Labelled set: green auto-correct, blue human, orange confident errors, invisible in production."), grid=[20, 10]),
    _r("lot", "check", "Drawn by lot from the sure ones", (62, 38, 17, 14), dict(
        novice="Some pictures are picked blindly from the ones the program was sure of, and people look at those too. It is the only way to find out how often it is sure and wrong.", standard="A random check of pictures that passed alone. Dataloop's page calls it random validation samples. Somebody has to set it up.",
        expert="Random audit of auto-accepted items.")),
    _r("engine", "product", "Data Orchestration Engine", (81, 38, 17, 14), dict(
        novice="Dell's software. It isn't one of the stations. It connects them all, starts each one at the right moment and remembers which version of what was used.", standard="Dell's engine is what links the stations on this map, runs them in order and keeps track of data and versions. It is built on Dataloop.",
        expert="The orchestrator behind every arrow here. Based on Dataloop.")),
]

ANATOMY = IdeaAnatomy(
    id="doe", name="Data Orchestration Engine", tagline="Dell's software that runs the loop between data, models and people",
    height=54, left_caption="Pictures come in", right_caption="Pictures with answers",
    kind_labels={"pictures": "raw data", "machine": "done by the program", "hands": "done by people", "result": "the result", "check": "a check you add", "product": "Dell's software"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Computer programs that recognise things have to be taught by people, and that is slow work. This software organises the teaching. A half-trained program looks at each picture first and asks a person only when it is unsure. The answers teach the next version, and the people have less and less to do. "
               "But a program can also be sure and wrong. Those pictures are never shown to anybody, and when something in the world changes, there can suddenly be a lot of them.",
        plain="Software that organises how people teach a program. The program sorts first and asks only when it is unsure, so people see far fewer pictures. Pictures where it is sure and wrong are seen by nobody. Checking a few at random is the way to find them.",
        standard="The Data Orchestration Engine is the part of Dell's AI Data Platform that links data, models and human feedback. In the example a program settles what it is sure of and passes the rest to people. In three weeks their work falls from 27.8 hours to 5.0. Then a new camera arrives, and 1,600 pictures are settled wrongly "
                 "with full confidence. The people's queue hardly grows.",
        technical="Orchestrates pre-annotation, human labelling and QA, retraining and model comparison, based on Dataloop. With a confidence gate human load drops 82%. Confident errors skip review. Drift raises them from 1.8% to 20% with a 6% longer queue. A random audit of 250 finds it.",
        expert="Active learning loop with a confidence gate. Confident errors are unobserved; drift is silent. Budget a random audit."),
    stats=[Stat(label="What it is", value="Software, part of Dell's AI Data Platform"), Stat(label="Based on", value="Dataloop, bought by Dell"), Stat(label="Data", value="Documents, pictures, video, sound, sensors"), Stat(label="In the example", value="27.8 hours of people fall to 5.0"),
           Stat(label="The gap", value="Mistakes made with confidence")],
)
