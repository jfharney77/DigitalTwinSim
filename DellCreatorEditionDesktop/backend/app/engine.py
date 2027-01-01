"""128 GB that a language model shares with Windows and every open program.

The ledger splits the box's memory between the model, the programs and what is
free. A model that doesn't fit is refused, and there is no second box to help.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BIG_SHARE_GB, BYTES_PER_PARAMETER, FILM_GB, GB10_GB, GB10_KEPT_GB, LARGE_B, LEAVE_GB, MEMORY_GB, PROGRAMS_GB, SMALL_B, TOO_LARGE_B
from .leveling import L

ACT_PHASE = "fill"
ACT_TITLE = "Fill one pool of 128 GB, and then ask for more"
INTRO = L(
    novice="This small box runs Windows and can also run a large language model, the kind of program that writes and answers questions. Both live in the same memory of 128 gigabytes. Watch the memory fill up. Then somebody "
           "wants a model that is larger than all of it.",
    standard="The Creator Edition Desktop has 128 GB for Windows, its programs and a language model together. A very large model fits beside an ordinary afternoon's work. A larger one doesn't, and the fast sockets with which its "
             "Linux sister joins a second box are missing here.",
    expert="N1X, 128 GB unified, Windows on Arm, no ConnectX. Capacity is a hard ceiling; the GB10 pairs to 256 GB.")


def weights(billions: int) -> int:
    """Gigabytes a model of so many billion parameters takes at half a byte each."""
    return int(billions * BYTES_PER_PARAMETER)


def fill(model: int, programs: int) -> tuple[int, int, int]:
    """Model, programs and free. A model for which there is no room is not loaded at all."""
    loaded = model if model + programs <= MEMORY_GB else 0
    return loaded, programs, MEMORY_GB - loaded - programs


def room_for_model(programs: int) -> int:
    return MEMORY_GB - programs


def boxes_needed(model: int) -> int:
    """How many GB10 boxes, joined in a pair at most, hold this model; 0 if even two don't."""
    each = GB10_GB - GB10_KEPT_GB
    return 1 if model <= each else 2 if model <= 2 * each else 0


def book(model: int, programs: int, free: int):
    return ledger("Where the box's memory is", "GB", [("The model", model), ("Windows and programs", programs), ("Free", free)], "Memory in the box", "arithmetic")


def _step(label: str, when: str, model: int, programs: int, share: int, prose: dict[str, str], hold: int = 3) -> dict:
    loaded, used, free = fill(model, programs)
    refused = model > 0 and not loaded
    need = boxes_needed(model) if model else 0
    looks = [
        look("model", f"{model} GB" if model else "none yet", tone="warn" if refused else "on" if model else "off", cells=[("warn" if refused else "on", model)]),
        look("programs", f"{used} GB", tone="second", fill=used / MEMORY_GB),
        look("pool", f"{free} GB free", tone="good" if free else "warn", cells=[("on", loaded), ("second", used), ("good", free)]),
        look("share", f"{share} GB", tone="on", fill=share / MEMORY_GB),
        *([look("chip")] if loaded else []),
        look("fast-sockets", "none", tone="warn" if refused else "off"),
        look("gb10-1", f"{model // need} GB" if need else "", tone="on" if need else "off", fill=model / need / GB10_GB if need else 0),
        look("gb10-2", f"{model // 2} GB" if need == 2 else "not needed" if need else "", tone="on" if need == 2 else "off", fill=model / 2 / GB10_GB if need == 2 else 0),
    ]
    lines = [line("programs", "pool", tone="second", weight=used / MEMORY_GB)]
    if model:
        lines.append(line("model", "pool", "too large" if refused else "", tone="warn" if refused else "on", weight=max(0.2, loaded / MEMORY_GB), moving=not refused))
    if need == 2:
        lines.append(line("gb10-1", "gb10-2", "200 Gb/s", tone="good", weight=0.5))
    lit = ["pool", "programs", *(["model"] if model else []), *(["fast-sockets"] if refused else []), *(["chip", "share"] if loaded else []), *(["gb10-1"] if need else []), *(["gb10-2"] if need == 2 else [])]
    sisters = {0: "nothing to hold", 1: "one is enough", 2: "yes, two joined"}[need]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(loaded, used, free),
                readouts=[readout("room for a model", f"{room_for_model(programs)} GB"), readout("would GB10 boxes hold it", sisters)])


_BUSY = PROGRAMS_GB + FILM_GB


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A small Windows computer", dict(
            novice="The box in the middle is as wide and deep as a paperback is tall, and about five centimeters high. Here its lid is off. It runs Windows like any office computer. At the back are its sockets: one for the network, one for a "
                   "screen, three small ones for everything else and one for power.",
            standard="The Creator Edition Desktop from above, 150 by 150 by 51 mm. It runs Windows 11 on NVIDIA's N1X chip. At the back are a 10-gigabit network socket, HDMI, three USB-C sockets and one for power.",
            expert="DM1273: N1X, 20 cores, 6,144 CUDA cores, Windows 11 Pro. 10GbE, HDMI, 3 × USB-C, 280 W USB-C in."),
             when="lid off", lit=["box", "chip", "network", "hdmi", "usb-c", "power-in"], looks=[look("network", "1"), look("hdmi", "1"), look("usb-c", "3"), look("fast-sockets", "none", tone="off")]),
        step(L, SETUP, "One memory for everybody", dict(
            novice="The squares are the memory, one square for each gigabyte, 128 in all. Windows, its programs and a language model all have to fit in there together. A setting says how much of it the graphics part may "
                   "keep for itself. More memory can't be added.",
            standard="One square is one gigabyte, and there are 128. Processor and graphics share them, so Windows and a language model draw on the same pool. A setting keeps a part of it for graphics. Dell offers no other size.",
            expert="128 GB unified LPDDR5X, one cell a GB, GPU carveout adjustable in the NVIDIA App. No other SKU, no slots."),
             when="the memory", lit=["pool", "chip", "share"], looks=[look("fast-sockets", "none", tone="off"), look("pool", "128 GB", tone="on"), look("share", f"{BIG_SHARE_GB} GB", fill=BIG_SHARE_GB / MEMORY_GB)]),
        step(L, SETUP, "Its sister, the GB10", dict(
            novice="On the right is a relative, the Pro Max GB10. It is the same size and has the same amount of memory. It runs Linux, and it has two very fast sockets at the back. With one cable, two of them can hold a "
                   "language model together, each taking half.",
            standard="The Pro Max GB10 has the same size and the same 128 GB. It runs Linux, and through its two 200-gigabit sockets a second box can be joined, so that a model is split between the two.",
            expert="GB10: same envelope, 128 GB, DGX OS, ConnectX-7 with 2 × 200 Gb/s. Pairs to 256 GB."),
             when="next to it on the shelf", lit=["gb10-1", "gb10-2"], looks=[look("fast-sockets", "none", tone="off"), look("gb10-1", "128 GB"), look("gb10-2", "128 GB")],
             lines=[line("gb10-1", "gb10-2", "200 Gb/s", tone="good", weight=0.5)]),
        _step("Windows and the usual programs", "Monday, 09:00", 0, PROGRAMS_GB, BIG_SHARE_GB, dict(
            novice="Windows is running, with a picture editor and the mail. They take 24 of the 128 squares, in blue. The rest is green, which means free.",
            standard="Windows with a picture editor and mail takes 24 GB, in blue. 104 GB are free.",
            expert="OS and apps: 24 GB. 104 free.")),
        _step("A model moves in beside them", "Monday, 10:00", weights(SMALL_B), PROGRAMS_GB, BIG_SHARE_GB, dict(
            novice="A language model of 60 gigabytes is loaded, in yellow. The picture editor stays open and work goes on. Nobody has to choose between the two.",
            standard="A model of 120 billion parameters takes 60 GB. The programs stay open beside it, and 44 GB are still free.",
            expert="120B at 4 bits: 60 GB beside 24. 44 free.")),
        _step("The largest that Dell names", "Tuesday", weights(LARGE_B), PROGRAMS_GB, BIG_SHARE_GB, dict(
            novice="Now a model of 100 gigabytes, about the largest Dell says it can run. It fits, with the editor and the mail still open. Four squares are left. All of this happens in a box you can lift with one hand.",
            standard="A model of 200 billion parameters takes 100 GB, and with 24 GB of programs that makes 124 of 128. Four of the model's gigabytes lie outside the 96 kept for graphics, in the part both can use.",
            expert="200B at 4 bits: 100 GB, 96 in the carveout and 4 shared. 4 GB free."), hold=4),
        _step("A film project needs room", "Wednesday", weights(SMALL_B), _BUSY, MEMORY_GB - _BUSY, dict(
            novice="A film project is opened and wants 40 gigabytes. They have to come from the same squares. The large model must go, and the small one of 60 comes back. Whatever the programs take, the model loses.",
            standard="A film project adds 40 GB, so the programs hold 64 and only 64 are left for a model. The one of 100 GB has to give way to the one of 60. The setting for graphics goes down to 64 GB as well.",
            expert="Apps grow to 64 GB; model cut to 60 GB, carveout to 64. Capacity is zero-sum.")),
        _step("A model larger than the box", "Thursday", weights(TOO_LARGE_B), _BUSY, MEMORY_GB - _BUSY, dict(
            novice="Somebody wants a model of 150 gigabytes. It is longer than the whole memory, so it is refused, even with every program closed. Two of the sister boxes would join and take 75 each. This box has no such socket. Where the sister has two, "
                   "it has none.",
            standard="A model of 300 billion parameters needs 150 GB, 22 more than the whole memory. It isn't loaded. Two GB10 boxes on one cable would take 75 GB each. Here the two fast sockets don't exist, so no second box can be joined that way.",
            expert="300B at 4 bits: 150 GB, 22 over capacity with zero OS. A GB10 pair takes it at 75 each. No ConnectX here."), hold=5),
        _step("The way that is left", "Friday", weights(LARGE_B), PROGRAMS_GB, BIG_SHARE_GB, dict(
            novice="What is left is a smaller model. The film is closed, and the model of 100 gigabytes comes back. It knows less than the one that was wanted. There is free software that spreads a model over ordinary network cables, but it is "
                   "slow, and no test of it with this box was found.",
            standard="The film is closed and the 200-billion model returns. That is two thirds of what was wanted. Free software can spread a model over the 10-gigabit socket. A test with other machines gave 6 words a second where one of them alone gave 11, and "
                     "nobody was found who had tried it with this box.",
            expert="Back to 200B. Layer splitting over 10GbE with llama.cpp exists, 6 against 11 tokens/s in one test on other hardware; untested here."), hold=4),
    ])


def _answer(billions: int, programs: int):
    model = weights(billions)
    loaded, used, free = fill(model, programs)
    if loaded:
        said, tone = f"The model of {model} GB fits beside {used} GB of Windows and programs, and {free} GB stay free.", "good"
        if model + LEAVE_GB > MEMORY_GB or free < 4:
            tone = "second"
    else:
        over = model + used - MEMORY_GB
        if model > MEMORY_GB:
            pair = "Two GB10 boxes on one cable would hold it." if boxes_needed(model) == 2 else "Two GB10 boxes would not hold it either."
            said = f"Refused at any setting: the model alone is {model - MEMORY_GB} GB larger than the memory. {pair}"
        elif MEMORY_GB - model < LEAVE_GB:
            said = f"Refused: {over} GB are missing. Beside this model {MEMORY_GB - model} GB would be left, and Windows wants at least {LEAVE_GB}. Take a smaller model."
        else:
            said = f"Refused: {over} GB are missing. Close programs until they take {MEMORY_GB - model} GB, or take a smaller model."
        tone = "warn"
    return book(loaded, used, free), said, tone


WHAT_IF = what_if(
    "Fill the box yourself",
    L(novice="Choose a model and how much the open programs take. Look for the largest model that still leaves room for your work.",
      standard="Choose a model and what the programs take. With 24 GB of programs the 200-billion model is the last that fits. Above 256 billion no setting helps.",
      expert="Weights at 4 bits against OS and apps in 128 GB. Hard stop at 256B."),
    [("model", "Model, in billions of parameters", [(f"{b} ({weights(b)} GB)", b) for b in (30, 70, SMALL_B, 160, LARGE_B, 220, 240, TOO_LARGE_B, 500)], 4),
     ("programs", "Windows and open programs", [("16 GB, almost nothing open", 16), ("24 GB, pictures and mail", PROGRAMS_GB), ("40 GB, a heavy editor", 40), ("64 GB, a film project", _BUSY)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The model, and the parts it can use",
    second="Windows and open programs",
    good="Free memory, or two boxes joined",
    warn="A model that does not fit, and why",
    ledger={"The model": "on", "Windows and programs": "second", "Free": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
