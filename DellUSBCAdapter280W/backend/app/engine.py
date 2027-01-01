"""One plug and a queue of devices: how much of 280 watts each knows how to ask for.

What flows is the smallest of four numbers: what the device wants, what the
charger has, what the rules allow, and what the laptop lets a stranger's charger
give. Only Dell with Dell gets past the rules.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ADAPTER_W, BATTERY_WH, DELL_A, LADDER, OLD_CAP_W, RULES_W
from .leveling import L

ACT_PHASE = "ask"
ACT_TITLE = "Who asks for how much, on the same plug"
INTRO = L(
    novice="Most telephones, tablets and laptops now charge through the same small plug, called USB-C. A rulebook says how much power may flow through it: 240 watts at most. This adapter from Dell has "
           "280. Watch one device after another ask for power, and see which of them gets the last forty watts.",
    standard="The USB rules end at 240 W. Dell's adapter gives 280 W through the same plug. Everything can use it up to the end of the rules, and only Dell's own large machines know how to ask for the "
             "rest.",
    expert="240 W EPR ceiling, 280 W brick. The last 40 W is a vendor-private contract.")


def flowing(want: int, charger: int, *, dell_charger: bool, dell_laptop: bool, cap: int | None = None) -> int:
    """Watts through the plug. ``cap`` is what a Dell laptop accepts from another maker's charger, if it holds it back."""
    most = min(want, charger)
    if not (dell_charger and dell_laptop):
        most = min(most, RULES_W)
    if dell_laptop and not dell_charger and cap is not None:
        most = min(most, cap)
    return most


def hours(short: int) -> float:
    """How long a full battery of the Dell laptop makes up for ``short`` watts."""
    return BATTERY_WH / short


def volts_for(watts: int) -> int:
    """The lowest fixed step that carries this much under the rules; 48 volts is the last."""
    return next((v for v, w in LADDER.items() if watts <= w), 48)


def amps_text(watts: int) -> str:
    return f"{DELL_A} A" if watts > RULES_W else f"{watts / volts_for(watts):g} A"


def book(flows: int, want: int, charger: int):
    """The watts that flow, those the charger has beyond the device's wish, and those the device goes without."""
    beyond = max(0, flows - RULES_W)
    total = max(want, charger)
    return ledger(f"What becomes of {total} watts", "W",
                  [("Flowing, inside the USB rules", flows - beyond), ("Flowing, beyond the USB rules", beyond), ("More than the device wants", max(0, charger - want)), ("Missing at the device", want - flows)],
                  "What the charger has" if charger >= want else "What the device wants", "arithmetic")


#: The queue: block, and what it wants.
QUEUE = {"older": LADDER[20], "newer": LADDER[28], "strong": RULES_W, "dell": ADAPTER_W}


def _own_adapter(label: str, when: str, who: str, prose: dict[str, str], *, hold: int = 3) -> dict:
    """A step in which ``who`` stands at Dell's adapter."""
    flows = flowing(QUEUE[who], ADAPTER_W, dell_charger=True, dell_laptop=who == "dell")
    above = max(0, flows - RULES_W)
    inside = flows - above
    looks = [
        look("inside", f"{inside} W", tone="second", fill=inside / RULES_W),
        look("beyond", f"{above} W", tone="on" if above else "off", fill=above / (ADAPTER_W - RULES_W)),
        look("cable", f"{flows} W", tone="on" if above else "second"),
        look("volts", f"{volts_for(min(flows, RULES_W))} V", tone="on" if above else "second"),
        look("amps", amps_text(flows), tone="on" if above else "second"),
        look(who, f"gets {flows} W", tone="on" if above else "second"),
        *([look("battery", "stays full", tone="good", fill=1.0)] if who == "dell" else []),
    ]
    lines = [line("inside", "cable", tone="second", weight=inside / ADAPTER_W), line("cable", who, tone="on" if above else "second", weight=flows / ADAPTER_W)]
    if above:
        lines.append(line("beyond", "cable", tone="on", weight=0.3))
    lit = ["inside", "cable", "volts", "amps", who, *(["beyond"] if above else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(flows, QUEUE[who], ADAPTER_W),
                readouts=[readout("volts times amperes", f"{volts_for(min(flows, RULES_W))} V x {amps_text(flows)}"), readout("above the rules", f"{above} W")])


def _colleague(label: str, when: str, cap: int | None, prose: dict[str, str], *, hold: int = 4) -> dict:
    """A step in which the Dell laptop hangs on another maker's 240 W charger."""
    flows = flowing(ADAPTER_W, RULES_W, dell_charger=False, dell_laptop=True, cap=cap)
    short = ADAPTER_W - flows
    looks = [look("inside", "at home", tone="off"), look("beyond", "at home", tone="off"), look("cable", tone="off"),
             look("volts", f"{volts_for(flows)} V", tone="second"), look("amps", amps_text(flows), tone="second"),
             look("stranger", f"{flows} W", tone="second"), look("dell", "wants 280 W", tone="warn"),
             look("battery", f"gives {short} W", tone="warn", fill=0.75 if short < 100 else 0.35)]
    lines = [line("stranger", "dell", tone="second", weight=flows / ADAPTER_W), line("battery", "dell", tone="warn", weight=max(0.2, short / ADAPTER_W))]
    left = hours(short)
    return step(L, ACT_PHASE, label, prose, when=when, lit=["stranger", "dell", "battery", "volts", "amps"], looks=looks, lines=lines, hold=hold, book=book(flows, ADAPTER_W, RULES_W),
                readouts=[readout("from the battery", f"{short} W"), readout("a full battery lasts", f"{left:.1f} hours" if left >= 1 else f"{left * 60:.0f} minutes")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One adapter, one small plug", dict(
            novice="On the left is the adapter that comes with Dell's largest laptops. It is drawn as a tank with 280 watts in it. The plug at the end of its cable is USB-C, the same one that a telephone has. "
                   "The line in the tank at 240 watts marks the end of the common rules.",
            standard="Dell's 280 W adapter, drawn as a tank, with an ordinary USB-C plug. The lower part is the 240 W that the USB rules know. The strip above it is Dell's addition.",
            expert="280 W USB-C brick: 240 W EPR plus 40 W on top."),
             when="on the desk", lit=["inside", "beyond", "cable"],
             looks=[look("inside", "240 W", tone="second", fill=1.0), look("beyond", "40 W", tone="on", fill=1.0), look("cable", "USB-C", tone="second")]),
        step(L, SETUP, "The device asks first", dict(
            novice="Nothing dangerous can happen when you plug something in. The adapter begins with a small voltage and tells the device what it can offer. The device chooses, and only then does the "
                   "adapter turn up. Volts times amperes gives the watts. So a device gets what it knows how to ask for, and no more.",
            standard="Adapter and device make a bargain before much power flows. The adapter lists its voltages, from 5 up to 48 volts, and the device picks one and a current. Volts times amperes are the "
                     "watts. A device that doesn't know a voltage never asks for it.",
            expert="USB PD contract: source advertises 5 to 48 V, sink requests. V x I."),
             when="at each plugging in", lit=["volts", "amps", "cable"],
             looks=[look("volts", "5 to 48 V", tone="second"), look("amps", "up to 5 A", tone="second"), look("cable", "USB-C", tone="second")]),
        _own_adapter("An older laptop", "first in the queue", "older", dict(
            novice="The first laptop is some years old. Its rulebook ended at 20 volts and 5 amperes, which makes 100 watts. It asks for that and gets it. The other 180 watts stay in the adapter and do no harm.",
            standard="A laptop that knows the rules from before 2021 asks for 20 V and 5 A. That is 100 W, and the other 180 stay where they are.", expert="SPR sink: 20 V / 5 A, 100 W.")),
        _own_adapter("A newer one", "second in the queue", "newer", dict(
            novice="The next laptop is newer and knows the first of the higher voltages, 28 volts. With the same 5 amperes that makes 140 watts. The adapter offers that voltage too.",
            standard="A newer laptop knows the 28 V step and asks for 140 W. Dell's adapter has that step, so by the rules it gets it.", expert="28 V EPR: 140 W.")),
        _own_adapter("One that goes to the end of the rules", "third in the queue", "strong", dict(
            novice="The third is a strong laptop from another maker. It asks for the highest voltage in the rulebook, 48 volts, and gets 240 watts. More than that it can't ask for, because there is no word for it "
                   "in the rules. Forty watts are left.",
            standard="A strong laptop from another maker asks for 48 V and 5 A, the last entry in the rules. It gets 240 W. The last 40 stay in the adapter, because the rules have no way of asking for them.",
            expert="48 V / 5 A, 240 W: end of the spec.")),
        _own_adapter("The Dell Pro Max at full load", "last in the queue", "dell", dict(
            novice="Now comes the laptop that the adapter was made for. Its processor and graphics chip are working as hard as they can. It asks for 48 volts like the last one, and for more current than the rules "
                   "allow: 5.83 amperes. Adapter and laptop both come from Dell, and they know this word. The yellow strip flows too, and nothing is left over.",
            standard="Dell's own laptop at full load asks for 48 V and 5.83 A, more current than the rules know. Adapter and laptop agree on it between themselves. All 280 W flow, 40 of them outside the rulebook.",
            expert="48 V / 5.83 A = 280 W by private agreement."), hold=5),
        _colleague("The adapter was left at home", "at a customer's office", None, dict(
            novice="The adapter was forgotten. A colleague lends a charger from another maker, the strongest that the rules allow: 240 watts. The plug fits, and the laptop runs. At full load forty "
                   "watts are missing, so they come out of the battery. If the laptop goes on like that, a full battery lasts two hours and twenty-four minutes. Nothing on the plug tells you. Some Dell laptops show a warning on the screen.",
            standard="Another maker's 240 W charger is the best that the rules can offer, and it is 40 W short. If the laptop accepts all of it, the battery adds the rest and lasts 2.4 hours at full load. The plug "
                     "fits either way, and at best a warning on the screen tells you.",
            expert="240 W source, 280 W sink: 40 W battery supplement, 2.4 h on 96 Wh.")),
        _colleague("Perhaps the laptop takes even less", "the same office", OLD_CAP_W, dict(
            novice="It may be worse. Dell writes that many of its laptops take only part of what a charger from another maker could give, to protect themselves. For the generation before this one the limit is 96 watts. "
                   "Whether that holds for this laptop too, we couldn't find out. If it does, 184 watts are missing. The battery would be empty after half an hour, or the laptop has to work more slowly.",
            standard="Dell limits other makers' chargers on many of its laptops, and to 96 W on the Precision generation before this one. For the Pro Max no figure was found. If it is the same, 184 W are missing at "
                     "full load: half an hour of battery, or a slower computer.",
            expert="Precision xx90 caps non-Dell adapters at 96 W; Pro Max cap unpublished. Worst case 184 W short.")),
    ])


_DEVICES = [("An older laptop, 100 W", (100, False)), ("A newer one, 140 W", (140, False)), ("Another maker's strong one, 240 W", (240, False)),
            ("Dell Pro Max, writing letters, 60 W", (60, True)), ("Dell Pro Max at full load, 280 W", (280, True))]


def _answer(charger: tuple[int, bool], device: tuple[int, bool], cap: int | None):
    watts, dell_charger = charger
    want, dell_laptop = device
    flows = flowing(want, watts, dell_charger=dell_charger, dell_laptop=dell_laptop, cap=cap)
    short = want - flows
    made = book(flows, want, watts)
    if not short:
        spare = watts - flows
        said = f"It gets all {want} W it wants, and {spare} W stay in the charger." if spare else f"It gets all {want} W it wants, and the charger has nothing left."
        return made, said, "good"
    said = f"{short} W are missing."
    if dell_laptop:
        left = hours(short)
        said += f" If the battery makes up for them, a full one lasts {f'{left:.1f} hours' if left >= 1 else f'{left * 60:.0f} minutes'}."
    else:
        said += " The plug fits, and the laptop has to work more slowly or use its battery."
    return made, said, "warn"


WHAT_IF = what_if(
    "Any charger, any device",
    L(novice="Choose a charger and a device. The last knob is about something we couldn't find out: how much this Dell laptop takes from a charger that isn't Dell's. Look for the only pair in which the laptop at full "
             "load gets everything.",
      standard="A charger, a device, and what the Dell laptop accepts from other makers. At full load only Dell's own adapter is enough. For letters almost anything will do.",
      expert="Source, sink, and the unpublished non-Dell cap."),
    [("charger", "Charger", [("Dell, 280 W", (280, True)), ("Another maker, 240 W", (240, False)), ("Another maker, 140 W", (140, False)), ("Another maker, 65 W", (65, False))], 1),
     ("device", "Device", _DEVICES, 4),
     ("cap", "What the Dell laptop takes from another maker's charger", [("All it has", None), ("96 W, like the generation before", OLD_CAP_W)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Beyond the USB rules, only Dell with Dell",
    second="Inside the USB rules",
    good="The battery stays full",
    warn="Missing, so the battery has to help",
    ledger={"Flowing, inside the USB rules": "second", "Flowing, beyond the USB rules": "on", "More than the device wants": "rest", "Missing at the device": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
