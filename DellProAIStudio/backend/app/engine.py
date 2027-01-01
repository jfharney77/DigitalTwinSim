"""1,000 laptops, three makers of chips, and one name for each model.

The ledger sorts the laptops into those where it works, those for whose chip the
shelf has no file, and those too old for the product. The total never moves.
"""

from __future__ import annotations

from typing import Iterable

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import AMD, FLEET, INTEL, LAPTOPS, MAKERS, OLD, QUALCOMM, SHELF
from .leveling import L

ACT_PHASE = "fetch"
ACT_TITLE = "Ask for the same model on a thousand laptops"
INTRO = L(
    novice="Some laptops have a special part for artificial intelligence, so that a program can write or listen without the internet. Every maker builds that part differently, and a model made for "
           "one is no use on another. Here a program asks for a model by its name, and each laptop fetches the file that fits. Watch what happens when a file is missing.",
    standard="Intel, AMD and Qualcomm each build the AI part of a laptop's processor their own way, and a model prepared for one doesn't run on the others. Dell Pro AI Studio keeps a file "
             "for each under one name. Where the shelf has no file for a chip, the name brings nothing.",
    expert="One model alias, one build per NPU vendor. Portability ends where the catalogue has a hole: Whisper has no AMD build.")

#: Ten laptops to a square on the map.
PER_SQUARE = 10
#: The three boards of the drawn shelf.
BOARDS = {"writing": "Phi-3.5", "dictation": "Whisper", "search": "Nomic"}
_WORD = {"phi3.5": ("writing",), "whisper": ("dictation",), "nomic": ("search",), "all three": tuple(BOARDS)}


def fits(models: Iterable[str]) -> set[str]:
    """The makers for whose chips every one of these models has a file."""
    makers = set(MAKERS)
    for m in models:
        makers &= SHELF[m]
    return makers


def count(makers: set[str], fleet: dict[str, int]) -> tuple[int, int, int]:
    """Laptops where it works, laptops with no file for their chip, laptops too old."""
    works = sum(fleet[m] for m in MAKERS if m in makers)
    return works, sum(fleet[m] for m in MAKERS) - works, fleet[OLD]


def book(works: int, none: int, old: int):
    return ledger("The company's laptops", "laptops", [("It works", works), ("No file for this chip", none), ("Laptop too old", old)], "All laptops", "arithmetic")


def _groups(makers: set[str], wrong: str) -> list:
    looks = [look(f"{m}-laptops", "works" if m in makers else wrong, tone="good" if m in makers else "warn",
                  cells=[("good" if m in makers else "warn", FLEET[m] // PER_SQUARE)]) for m in MAKERS]
    return [*looks, look("old-laptops", "too old", tone="off", cells=[("off", FLEET[OLD] // PER_SQUARE)])]


def _shelf(boards: tuple[str, ...], ask: bool) -> list:
    """The compartments: the ones asked for in blue, the empty one in orange if somebody wants it."""
    looks = []
    for m in MAKERS:
        for b, model in BOARDS.items():
            there, wanted = m in SHELF[model], b in boards
            looks.append(look(f"{m}-{b}", ("fetched" if wanted and ask else "") if there else "empty",
                              tone=("second" if wanted else "off") if there else ("warn" if wanted else "off")) if wanted or not there else None)
    return [k for k in looks if k]


def _step(label: str, when: str, name: str, makers: set[str], prose: dict[str, str], hold: int = 3) -> dict:
    boards = _WORD[name]
    works, none, old = count(makers, FLEET)
    looks = [look("program", name), look("studio", "finds the file"), *_shelf(boards, True), *_groups(makers, "no file"),
             look("reach", f"{works} of {LAPTOPS:,}", tone="good" if not none else "warn", fill=works / LAPTOPS)]
    lines = [line("program", "studio", weight=0.3)]
    for m in MAKERS:
        ok = m in makers
        lines += [line("studio", f"{m}-shelf", tone="on", weight=0.2),
                  line(f"{m}-shelf", f"{m}-laptops", tone="good" if ok else "warn", weight=0.4 if ok else 0.2, moving=ok)]
    lit = ["program", "studio", "reach", *(f"{m}-{b}" for m in MAKERS for b in boards), *(f"{m}-laptops" for m in MAKERS)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(works, none, old),
                readouts=[readout("The program asks for", name), readout("It works on", f"{works} of {LAPTOPS:,}")])


def simulate() -> list[IdeaState]:
    alone = count({INTEL}, FLEET)
    empty = [look("amd-dictation", "empty", tone="off")]
    return number([
        step(L, SETUP, "A thousand laptops, bought over the years", dict(
            novice="Each square is ten laptops. The company bought them in four rounds, and the chips inside come from three makers: Intel, AMD and Qualcomm. The hundred oldest have no "
                   "special part for artificial intelligence.",
            standard="A thousand laptops, ten to a square: 500 with Intel chips, 200 with AMD and 200 with Qualcomm, each with a fast part for AI work, and 100 older ones without. "
                     "The mix is invented.",
            expert="500 Intel, 200 AMD, 200 Qualcomm, all with a 40 TOPS NPU, plus 100 legacy machines."),
             when="before", lit=[*(f"{m}-laptops" for m in MAKERS), "old-laptops"],
             looks=[*(look(f"{m}-laptops", str(FLEET[m]), cells=[("on", FLEET[m] // PER_SQUARE)]) for m in MAKERS),
                    look("old-laptops", str(FLEET[OLD]), tone="off", cells=[("off", FLEET[OLD] // PER_SQUARE)]), *empty]),
        step(L, SETUP, "A shelf with a place for each chip", dict(
            novice="Dell has prepared a few small models and put them on a shelf on the internet. Each model has a place for every maker's chip. Three models are drawn here: one that writes, "
                   "one that writes down what you say, and one that helps to search. One place is empty.",
            standard="Dell's catalogue, version 1.1, holds each model as separate files for separate chips. Three models are drawn: Phi-3.5 for writing, Whisper for dictation and Nomic for "
                     "searching in documents. For Whisper on AMD there is no file.",
            expert="Catalogue v1.1: Phi-3.5-mini, Whisper-small.en and Nomic-embed-text by silicon. No Whisper for AMD."),
             when="the catalogue", lit=[f"{m}-{b}" for m in MAKERS for b in BOARDS],
             looks=[look(f"{m}-{b}", "a file" if m in SHELF[x] else "empty", tone="second" if m in SHELF[x] else "off") for m in MAKERS for b, x in BOARDS.items()]),
        step(L, ACT_PHASE, "One file for everybody", dict(
            novice="First without Dell's product. A developer prepares the writing model on an Intel laptop. It works, so the file goes to everybody. On the laptops with other chips it's "
                   "like a key for another lock, and nothing happens.",
            standard="Without the product: a developer prepares the writing model on an Intel laptop and sends that file to everyone. It runs on 500 laptops. The 400 with AMD or Qualcomm chips "
                     "can't use it, and the developer would have to prepare it twice more.",
            expert="A single Intel NPU build, shipped fleet-wide: 500 of 1,000."),
             when="without the Studio", hold=3, lit=["program", "intel-writing", "reach", *(f"{m}-laptops" for m in MAKERS)], book=book(*alone),
             looks=[look("program", "one file"), look("studio", "not used", tone="off"), look("intel-writing", "copied", tone="second"), *empty, *_groups({INTEL}, "wrong file"),
                    look("reach", f"{alone[0]} of {LAPTOPS:,}", tone="warn", fill=alone[0] / LAPTOPS)],
             lines=[line("intel-shelf", "intel-laptops", tone="good", weight=0.4)],
             readouts=[readout("The program brings", "its own file"), readout("It works on", f"{alone[0]} of {LAPTOPS:,}")]),
        _step("One name, three files", "with the Studio", "phi3.5", fits(["Phi-3.5"]), dict(
            novice="Now the program only says a name: phi3.5. Dell's Studio on each laptop looks at the chip and fetches the file that was made for it. The three files are different. The program "
                   "doesn't know that, and doesn't have to.",
            standard="Everyone runs the same command with the same name. On each laptop the Studio fetches the file for its chip, so three different files arrive under one name. The writing model "
                     "now works on 900 laptops.",
            expert="One alias resolves to three NPU builds: 900 of 1,000."), hold=5),
        _step("Dictation, and an empty place", "the next week", "whisper", fits(["Whisper"]), dict(
            novice="The developer wants people to dictate, tries it on an Intel laptop, and it works. For AMD chips there is no such file on the shelf. Two hundred colleagues get "
                   "nothing. The developer never had to think about chips, and so doesn't notice.",
            standard="Whisper has files for Intel and Qualcomm and none for AMD. The same kind of command now fails to bring anything on 200 laptops. Because the name hides the chip, it also hides "
                     "this. Dell's pages don't say what message those people see.",
            expert="No AMD build of Whisper-small.en: 200 machines without it, and nothing in the alias says so."), hold=4),
        _step("Search needs only the ordinary chip", "a week later", "nomic", fits(["Nomic"]), dict(
            novice="The model for searching is small, and any ordinary processor can run it. So every place on this board is filled. The oldest laptops might manage it too, but Dell asks for a "
                   "fast AI part before the Studio may be used at all. They aren't counted here.",
            standard="Nomic runs on the ordinary processor. There are two files, one for Qualcomm's kind of chip and one for Intel's and AMD's. It works on 900 laptops. The 100 older ones could "
                     "probably run it, but Dell asks for an AI part of 40 TOPS for the Studio as a whole, so they stay out.",
            expert="CPU embedding model, arm64 and x64: 900. The product's 40 TOPS floor excludes the other 100, although this model doesn't use the NPU.")),
        _step("A program that needs all three", "the finished program", "all three", fits(BOARDS.values()), dict(
            novice="The finished program writes, listens and searches. It works only where all three models exist. That is on 700 laptops, no more than the rarest of the three. Before writing such a "
                   "program, look at the shelf and not at the name.",
            standard="A program that needs all three models reaches as far as the rarest one: 700 laptops. On AMD two of its three parts would work, and the program as a whole wouldn't. The "
                     "catalogue has to be checked before such a program is planned, and again with every new version.",
            expert="Coverage is the intersection: 700. Check the matrix per release."), hold=4),
    ])


NEEDS = {
    "writing (Phi-3.5)": ["Phi-3.5"],
    "newer writing (Phi-4-mini)": ["Phi-4-mini"],
    "dictation (Whisper)": ["Whisper"],
    "search (Nomic)": ["Nomic"],
    "writing and dictation": ["Phi-3.5", "Whisper"],
    "newer writing and dictation": ["Phi-4-mini", "Whisper"],
}
FLEETS = {
    "the mix on this page": FLEET,
    "a third of each": {INTEL: 300, AMD: 300, QUALCOMM: 300, OLD: 100},
    "mostly AMD": {INTEL: 100, AMD: 800, QUALCOMM: 100, OLD: 0},
    "all alike, with Intel": {INTEL: 1000, AMD: 0, QUALCOMM: 0, OLD: 0},
}


def _answer(needs: str, fleet: str, studio: bool):
    people = FLEETS[fleet]
    makers = fits(NEEDS[needs]) if studio else {INTEL}
    works, none, old = count(makers, people)
    if not none:
        said, tone = f"It works on {works:,} laptops" + (f". The other {old} are too old." if old else ", which is all of them."), "good"
        if not studio:
            said += " With one kind of chip, one file is enough."
    elif studio:
        said, tone = f"It works on {works:,} laptops. For the chips in {none:,} others the shelf has no file.", "warn"
    else:
        said, tone = f"The file made for Intel works on {works:,} laptops and is useless on {none:,}.", "warn"
    return book(works, none, old), said, tone


WHAT_IF = what_if(
    "Your program, your laptops",
    L(novice="Choose what the program has to do, which laptops there are, and whether each fetches its own file. Look for the program that the Studio brings to the fewest laptops.",
      standard="Choose the models a program needs, the mix of laptops, and the way the files get there. Two models with different gaps leave only one maker's chips.",
      expert="Model set by silicon mix. Phi-4-mini plus Whisper leaves only Intel."),
    [("needs", "The program needs", [(n, n) for n in NEEDS], 0),
     ("fleet", "The laptops", [(n, n) for n in FLEETS], 0),
     ("way", "How the file arrives", [("one file, made on an Intel laptop", False), ("by name, with the Studio", True)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The program asking, or laptops to be served",
    second="A file on Dell's shelf",
    good="Laptops where it works",
    warn="The wrong file, or none for this chip",
    off="Too old, not used, or an empty place",
    ledger={"It works": "good", "No file for this chip": "warn", "Laptop too old": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
