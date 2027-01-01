"""1,000 PCs of 20 models: which are ready, which lack their drivers, which wait for an image.

A fixed image makes only its own model ready. An image without drivers goes on
every PC, and the PC is ready once somebody has added its drivers.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CHANGES_A_YEAR, MISSED_ORDER, MODELS, PCS, PCS_PER_MODEL
from .leveling import L

ACT_PHASE = "image"
ACT_TITLE = "One Windows for twenty kinds of PC"
INTRO = L(
    novice="A company wants the same Windows with the same programs on all its PCs, so it makes one finished copy and puts it on each. But PCs are built from different parts, "
           "and each part needs its own small piece of software, a driver. This page shows how one copy can fit twenty kinds of PC, and what has to happen at the end so that it does.",
    standard="Dell Image Assist can build a finished Windows on a virtual PC with no drivers in it. One such image fits all 20 models, where the old way needs 20 images. It is "
             "complete only when somebody adds the drivers at the end, and the customer has to ask Dell's factory to do it.",
    expert="Hardware-agnostic image built on a VM, drivers injected at the factory on opt-in. 1 image, not 20.")


def deliver(models: int, with_image: int, universal: bool, pcs_without_drivers: int) -> tuple[int, int, int]:
    """PCs that are ready, that lack drivers, and that wait for an image.

    ``with_image`` counts the models that have a fixed image; a universal image serves them all.
    """
    pcs = models * PCS_PER_MODEL
    if not universal:
        ready = with_image * PCS_PER_MODEL
        return ready, 0, pcs - ready
    return pcs - pcs_without_drivers, pcs_without_drivers, 0


def rebuilds(images: int, changes: int = CHANGES_A_YEAR) -> int:
    return images * changes


def book(ready: int, missing: int, waiting: int):
    return ledger("The year's new PCs", "PCs",
                  [("Ready to use", ready), ("Drivers missing", missing), ("Waiting for an image", waiting)], "All PCs bought in the year", "arithmetic")


def _step(label: str, when: str, rows: tuple[int, int, int], images: int, prose: dict[str, str], *, lit: list[str], looks: list, lines: list, hold: int = 3) -> dict:
    ready, missing, waiting = rows
    work = rebuilds(images)
    text = f"{missing} without drivers" if missing else f"{waiting} waiting" if waiting else "all ready"
    shared = [
        look("pcs", text, tone="warn" if missing or waiting else "good",
             cells=[("good", ready // PCS_PER_MODEL), ("warn", missing // PCS_PER_MODEL), ("off", waiting // PCS_PER_MODEL)]),
        look("rebuild-counter", str(work), tone="second" if images > 1 else "good", fill=work / rebuilds(MODELS)),
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=[*looks, *shared], lines=lines, hold=hold, book=book(*rows),
                readouts=[readout("images to look after", str(images)), readout("rebuilds in a year", str(work))])


def simulate() -> list[IdeaState]:
    first_line = line("virtual-pc", "one-image", weight=0.4)
    to_copy = line("one-image", "copy-station", weight=0.8)
    return number([
        step(L, SETUP, "A finished Windows, made once", dict(
            novice="Setting up a PC by hand takes hours: Windows, the office programs, the company's settings. So companies do it once, take a complete copy of the result and put "
                   "that copy on every new PC. The copy is called an image. The company here buys a thousand PCs a year in twenty models, and one square stands for one model.",
            standard="An image is a complete copy of a finished Windows with programs and settings. It is made once and copied onto each new PC. This company buys 1,000 PCs a year, "
                     "50 each of 20 models. One square is one model.",
            expert="1,000 PCs a year, 20 models × 50. One cell per model."),
             when="before the first order", lit=["copy-station", "pcs"],
             looks=[look("copy-station", "copies", tone="on"), look("pcs", "20 models", tone="second", cells=[("second", MODELS)])]),
        step(L, SETUP, "Two ways to make the copy", dict(
            novice="A driver is the small piece of software that lets Windows use one particular part, such as a network chip. In the first way every model gets a copy of its own, with "
                   "its own drivers inside. In the second way the copy is made on a virtual PC, which is a PC that exists only as a program. It has no real parts, so no drivers get in.",
            standard="Dell calls the first kind static: it holds one model's drivers and works only there. The second is dynamic: it is built on a virtual PC and holds no drivers. "
                     "A checking tool looks for anything that would tie it to one model.",
            expert="Static: per-model drivers. Dynamic: VM-built, driverless, validated for hardware neutrality."),
             when="IT decides", lit=["fixed-images", "virtual-pc", "one-image", "checker"],
             looks=[look("fixed-images", "with drivers", tone="second", cells=[("second", MODELS)]), look("one-image", "no drivers"), look("virtual-pc", "no real parts"),
                    look("checker", "nothing found", tone="good")],
             lines=[first_line]),
        _step("One image for each model", "the old way", deliver(MODELS, MODELS, False, 0), MODELS, dict(
            novice="Twenty models, twenty copies. Each fits its own model exactly, and all thousand PCs are ready. The work comes afterward. When the mail program gets a new version, "
                   "somebody has to make all twenty copies again. Once a month, that is 240 times a year.",
            standard="Twenty fixed images, one for each model, and all 1,000 PCs are ready. With one change a month somebody rebuilds twenty images twelve times, 240 rebuilds a year.",
            expert="20 static images, 1,000 ready. 20 × 12 = 240 rebuilds a year."),
              lit=["fixed-images", "copy-station", "pcs", "rebuild-counter"],
              looks=[look("fixed-images", "20 to look after", tone="second", cells=[("second", MODELS)]), look("copy-station", "copies", tone="second"),
                     look("driver-station", "not needed", tone="off")],
              lines=[line("fixed-images", "copy-station", tone="second", weight=0.8), line("copy-station", "pcs", tone="second", weight=0.8)]),
        _step("One model is replaced", "spring", deliver(MODELS, MODELS - 1, False, 0), MODELS, dict(
            novice="Dell stops making one of the twenty models and sells a new one in its place. The old copy doesn't fit it, because the parts inside are different. Fifty new laptops "
                   "stand in their boxes until somebody has made a copy for them.",
            standard="Dell replaces one model with a newer one. The old image has the wrong drivers for it, so 50 PCs wait until the twentieth image has been made again.",
            expert="Model refresh: no matching static image, 50 PCs blocked."),
              lit=["fixed-images", "pcs"],
              looks=[look("fixed-images", "19 fit", tone="warn", cells=[("second", MODELS - 1), ("warn", 1)]), look("copy-station", "copies", tone="second"),
                     look("driver-station", "not needed", tone="off")],
              lines=[line("fixed-images", "copy-station", tone="second", weight=0.8), line("copy-station", "pcs", tone="second", weight=0.8)]),
        _step("One image with the drivers left out", "the new way", deliver(MODELS, 0, True, 0), 1, dict(
            novice="Now there is only one copy. It has no drivers in it, so it suits every model equally. At the end of the line Dell's factory adds the drivers, because the factory "
                   "knows which model is in front of it. All thousand PCs are ready, and a change means making one copy again and not twenty.",
            standard="One image without drivers goes onto all 20 models, and Dell's factory adds the right drivers to each PC. All 1,000 are ready. A monthly change now means 12 "
                     "rebuilds a year. Dell still advises testing it on each model.",
            expert="1 dynamic image plus factory driver injection: 1,000 ready, 12 rebuilds. Still test per model."),
              lit=["one-image", "copy-station", "driver-station", "pcs", "rebuild-counter"], hold=5,
              looks=[look("virtual-pc", "no real parts"), look("one-image", "1 for all"), look("copy-station", "copies"), look("driver-station", "adds drivers", tone="good"),
                     look("order-option", "ticked", tone="good"), look("fixed-images", "not needed", tone="off", cells=[("off", MODELS)])],
              lines=[first_line, to_copy, line("copy-station", "driver-station", weight=0.8), line("driver-station", "pcs", tone="good", weight=0.8),
                     line("order-option", "driver-station", tone="good", weight=0.2)]),
        _step("An order without the option", "autumn", deliver(MODELS, 0, True, MISSED_ORDER), 1, dict(
            novice="The factory adds drivers only if the customer has asked for it. Somebody new places an order for a hundred PCs and leaves that out. The PCs arrive with the "
                   "company's Windows and without the drivers for their own parts. They start, because Windows brings a few drivers of its own, but perhaps without network or sound.",
            standard="Dell's data sheet says customers must opt in to the drivers. On an order for 100 PCs nobody does. The PCs arrive with the right image and without their drivers. "
                     "They usually start, and Windows finds some drivers later, but parts of them don't work.",
            expert="Opt-in missed on 100 units: driverless image shipped. Inbox drivers and Windows Update cover some of it."),
              lit=["order-option", "driver-station", "pcs"], hold=4,
              looks=[look("virtual-pc", "no real parts"), look("one-image", "1 for all"), look("copy-station", "copies"), look("driver-station", "skips 100", tone="warn"),
                     look("order-option", "left empty", tone="warn"), look("fixed-images", "not needed", tone="off", cells=[("off", MODELS)])],
              lines=[first_line, to_copy, line("copy-station", "driver-station", weight=0.7), line("driver-station", "pcs", tone="good", weight=0.7),
                     line("copy-station", "pcs", tone="warn", weight=0.2)]),
        _step("IT adds the drivers itself", "a week later", deliver(MODELS, 0, True, 0), 1, dict(
            novice="Dell also gives the drivers away in large packs, each for a whole generation of models. IT fetches the packs and adds the drivers to the hundred PCs by hand. "
                   "They are ready now, a week late, and somebody has done the work that the factory would have done.",
            standard="Dell offers driver packs for whole generations of models. IT puts them on the 100 PCs, which are then ready too. The image was never wrong. The last step had moved "
                     "from the factory to the company's own desk.",
            expert="Family driver packs applied on site: 100 recovered. Injection moved from factory to IT."),
              lit=["driver-packs", "pcs"],
              looks=[look("virtual-pc", "no real parts"), look("one-image", "1 for all"), look("copy-station", "done", tone="off"), look("driver-station", "not asked", tone="off"),
                     look("order-option", "left empty", tone="off"), look("driver-packs", "used on 100 PCs", tone="good"),
                     look("fixed-images", "not needed", tone="off", cells=[("off", MODELS)])],
              lines=[line("driver-packs", "pcs", tone="good", weight=0.4)]),
    ])


_FIXED, _FACTORY, _OWN, _NOBODY = "fixed", "factory", "own", "nobody"


def _answer(models: int, way: str, changes: int):
    pcs = models * PCS_PER_MODEL
    images = models if way == _FIXED else 1
    work = rebuilds(images, changes)
    times = "1 rebuild" if work == 1 else f"{work} rebuilds"
    kinds = "1 image" if images == 1 else f"{images} images"
    if way == _FIXED:
        rows = deliver(models, models, False, 0)
        more = work - changes
        extra = "One image without drivers would take just as many." if not more else f"One image without drivers would take {more} fewer."
        said, tone = f"All {pcs:,} PCs are ready, with {kinds} and {times} a year. {extra}", "good" if not more else "second"
    elif way == _NOBODY:
        rows = deliver(models, 0, True, pcs)
        said, tone = f"All {pcs:,} PCs have the company's Windows, and none has its drivers. {times.capitalize()} a year is little work for an unfinished PC.", "warn"
    elif way == _OWN:
        rows = deliver(models, 0, True, 0)
        said, tone = f"All {pcs:,} PCs are ready with 1 image and {times} a year, after IT has added drivers to every one of them.", "second"
    else:
        rows = deliver(models, 0, True, 0)
        said, tone = f"All {pcs:,} PCs are ready with 1 image and {times} a year, and the factory adds the drivers.", "good"
    return book(*rows), said, tone


WHAT_IF = what_if(
    "Your own number of models",
    L(novice="Choose how many models your company buys, how often the image changes, and who puts the drivers in. With one or two models the old way is hardly more work.",
      standard="Choose the number of models, the changes in a year and who adds the drivers. Each model is 50 PCs. The work of the old way grows with the models; the new way depends on "
               "somebody adding the drivers.",
      expert="Models × changes against a single image, by who injects drivers. Break-even is one model."),
    [("models", "Models in the company", [(str(n), n) for n in (1, 2, 5, 10, MODELS, 30)], 4),
     ("way", "The image", [("one for each model", _FIXED), ("one, the factory adds drivers", _FACTORY), ("one, IT adds drivers", _OWN), ("one, nobody adds them", _NOBODY)], 0),
     ("changes", "Changes in a year", [(str(n), n) for n in (2, 4, CHANGES_A_YEAR)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The one image, and the way it takes",
    second="An image for each model, and the work of it",
    good="Ready to use, or drivers added",
    warn="Drivers missing, or an image that doesn't fit",
    off="Waiting for an image, or not needed",
    ledger={"Ready to use": "good", "Drivers missing": "warn", "Waiting for an image": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert PCS == 1000
