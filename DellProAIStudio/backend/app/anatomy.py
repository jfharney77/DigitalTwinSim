"""A name at the left, a shelf with a row for each maker's chips, and the laptops at the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import AMD, FACTS, INTEL, QUALCOMM
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


#: Where each maker's row is, and how high.
_ROWS = {INTEL: ("Intel", 2, 16), AMD: ("AMD", 21, 11), QUALCOMM: ("Qualcomm", 35, 11)}

_SHELF = {
    INTEL: dict(novice="The files that were made for Intel's chips. All three places are filled.",
                standard="Files for Intel's AI part. Dell's list for version 1.1 has every one of the drawn models here.", expert="Intel NPU builds, x64."),
    AMD: dict(novice="The files that were made for AMD's chips. The place for dictation is empty.",
              standard="Files for AMD's AI part. The list has the writing models and the search model, and nothing for dictation.", expert="AMD NPU builds, x64. No Whisper, no Clip."),
    QUALCOMM: dict(novice="The files that were made for Qualcomm's chips, which work in a very different way from the other two.",
                   standard="Files for Qualcomm's AI part. These laptops have Arm processors, so even files for the ordinary processor are different ones.", expert="Qualcomm NPU builds, arm64."),
}
_BOX = {
    "writing": ("Writing", lambda who: dict(
        novice=f"Phi-3.5, a small model that writes and answers questions, in the form that {who}'s chip understands.",
        standard=f"Phi-3.5-mini, prepared for {who}'s AI part. It needs about 4 GB of memory while it runs.", expert=f"Phi-3.5-mini-instruct, {who} NPU.")),
    "dictation": ("Dictation", lambda who: dict(
        novice="A place with nothing in it. For AMD's chips Dell's list has no model that writes down speech.",
        standard="Empty: Dell's catalogue and its support article both list Whisper for Intel and Qualcomm only.", expert="No Whisper-small.en build for AMD in v1.1.") if who == "AMD" else dict(
        novice=f"Whisper, a model that listens and writes down English speech, in the form for {who}'s chip.",
        standard=f"Whisper-small.en, prepared for {who}'s AI part. It turns English speech into text.", expert=f"Whisper-small.en, {who} NPU.")),
    "search": ("Search", lambda who: dict(
        novice=f"Nomic, a model that helps to find the right passage in many documents. It runs on the ordinary processor of a laptop with {who}'s chip.",
        standard=f"Nomic-embed-text for the ordinary processor, here for laptops with {who} chips. It doesn't use the AI part.", expert=f"Nomic-embed-text-v1.5, CPU, {who}.")),
}
_GROUP = {
    INTEL: dict(novice="Five hundred laptops with chips from Intel, ten to a square. Green means that the program works there, orange that it doesn't.",
                standard="500 laptops with Intel chips and an AI part of 40 TOPS or more. Ten to a square.", expert="500 × Intel with a 40 TOPS NPU."),
    AMD: dict(novice="Two hundred laptops with chips from AMD, ten to a square.", standard="200 laptops with AMD chips and a fast AI part. Ten to a square.", expert="200 × AMD."),
    QUALCOMM: dict(novice="Two hundred laptops with chips from Qualcomm, ten to a square.", standard="200 laptops with Qualcomm's Arm chips and a fast AI part. Ten to a square.",
                   expert="200 × Qualcomm, Arm."),
}


def _row(maker: str) -> list[IdeaRegion]:
    who, y, h = _ROWS[maker]
    return [
        _r(f"{maker}-shelf", "shelf", f"Files made for {who} chips", (37, y, 33.5, h), _SHELF[maker]),
        *[_r(f"{maker}-{key}", "file", label, (37.9 + 10.7 * i, y + 3.2, 10.3, h - 4.2), desc(who), parent=f"{maker}-shelf") for i, (key, (label, desc)) in enumerate(_BOX.items())],
        _r(f"{maker}-laptops", "laptops", f"Laptops with {who}", (75.5, y, 22.5, h), _GROUP[maker], grid=[10, 5 if maker == INTEL else 2]),
    ]


REGIONS = [
    _r("program", "app", "The company's own program", (2, 2, 13, 44), dict(
        novice="A program that somebody in the company has written, for example a helper for letters. It only knows the name of the model it wants.",
        standard="A program written in the company. It asks for a model by name and talks to it on the laptop itself, as it would talk to a service on the internet.",
        expert="Client app using the local OpenAI-style REST API.")),
    _r("studio", "studio", "Dell Pro AI Studio on each laptop", (19.5, 2, 12, 44), dict(
        novice="The product on this page. It runs on every laptop, takes the name, looks at the chip and fetches the file that fits. Then it runs the model without the internet.",
        standard="Software on every laptop. It fetches the version of a model that suits the chip, runs it there, and answers programs in one uniform way.",
        expert="dpais service: resolves an alias to the NPU build and serves it locally over REST.")),
    _r("reach", "count", "It works on", (2, 50, 29.5, 9), dict(
        novice="Not a part. It counts the laptops on which the program works.",
        standard="Drawn here, not a part: laptops where the program works, out of 1,000.",
        expert="Fleet coverage. A count."), gauge="right"),
    *_row(INTEL), *_row(AMD), *_row(QUALCOMM),
    _r("floor", "rule", "What Dell asks of a laptop: an AI part of 40 TOPS or more", (37, 50, 33.5, 9), dict(
        novice="A rule, not a thing. Dell wants the laptop to have a part for artificial intelligence that can do at least 40 million million small sums in a second. Laptops from a few "
               "years ago don't have one.",
        standard="A requirement in Dell's support article. TOPS are trillions of operations per second. Older laptops often fall short.",
        expert="NPU of 40 TOPS or more, Windows 11 Pro.")),
    _r("old-laptops", "laptops", "Older laptops", (75.5, 50, 22.5, 9), dict(
        novice="A hundred laptops without a special part for artificial intelligence. They are too old for this product.",
        standard="100 older laptops without a fast AI part. Dell's requirement leaves them out.",
        expert="100 × legacy, no qualifying NPU."), grid=[10, 1]),
]

ANATOMY = IdeaAnatomy(
    id="pro-ai-studio", name="Dell Pro AI Studio", tagline="Free software that brings the same AI model to laptops with different chips",
    height=61, left_caption="One name", right_caption="1,000 laptops, ten to a square",
    kind_labels={"app": "the program that asks", "studio": "the product", "count": "a count, not a part", "shelf": "Dell's shelf of models", "file": "a file, or an empty place",
                 "laptops": "laptops", "rule": "a requirement"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Newer laptops can run small models for writing or listening by themselves, without the internet. They use a special part of the processor for it. Intel, AMD and Qualcomm each build "
               "that part in their own way, so a model needs a separate file for each. Dell Pro AI Studio hides this. A program asks for a model by name, and each laptop fetches the file for "
               "its own chip. The names are the same everywhere, but not every file exists. For AMD's chips there is no model for dictation.",
        plain="Software that lets a program ask for an AI model by name. Each laptop fetches the file that fits its chip. Some files don't exist: there is no dictation for AMD.",
        standard="Dell Pro AI Studio puts one name on several files. Phi-3.5 comes in three versions, for the AI parts of Intel, AMD and Qualcomm chips, and one command fetches the right one. In a "
                 "company with 1,000 mixed laptops that raises the reach from 500 to 900. Where the catalogue has no file for a chip, as with dictation on AMD, the name brings "
                 "nothing, and it's easy to miss.",
        technical="An alias resolves to a build per NPU vendor, served locally over an OpenAI-style REST API. Version 1.1: Phi-3.5-mini on all three, Whisper-small.en on Intel and Qualcomm, "
                  "Nomic on the CPU. Coverage of an app is the intersection of its models.",
        expert="dpais: one alias, per-vendor NPU builds. App reach is the intersection over the matrix; v1.1 has no Whisper for AMD."),
    stats=[Stat(label="Price", value="free"), Stat(label="Catalogue drawn", value="version 1.1, read on 2026-12-30"), Stat(label="Needs", value="an AI part of 40 TOPS, Windows 11 Pro"),
           Stat(label="Memory", value="about 1 GB for each billion parameters"), Stat(label="Runs", value="on the laptop, without the internet"), Stat(label="Laptops in this story", value="1,000, invented")],
)
