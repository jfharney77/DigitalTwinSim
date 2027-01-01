"""A tower with room for five cards of 300 W, plugged into four different outlets.

The ledger counts the five cards: those that the supply covers at full load, those
that are put in all the same, and those that are left out. The number follows from the volts and the watts.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CARD_W, EFFICIENCY, FITS, PROCESSOR_W, RANGES, RATED_W, REST_W, SMALL_PROCESSOR_W
from .leveling import L

ACT_PHASE = "outlet"
ACT_TITLE = "Plug it in, and count the cards the wall can feed"
INTRO = L(
    novice="This is a very large desktop computer. It has room for five powerful graphics cards, and its power supply is strong enough for all of them, or so it says on the sheet. The sheet has a second line. How strong the supply is depends on the "
           "outlet in the wall. Watch how many cards it can feed in Denver, in Tokyo and in Frankfurt.",
    standard="The Pro Precision 9 T6 has room for five graphics cards of 300 W and a supply of 2,400 W. The 2,400 hold from 200 volts upwards. At the 120 volts of an American office the supply gives 1,500, and that feeds three cards.",
    expert="Five 300 W slots, 2,400 W PSU at 200 V and up. 1,500 W at 120 V covers three; 1,200 W at 100 V covers two.")

CARDS = FITS[CARD_W]


def gives(volts: int) -> int:
    """Watts the supply gives at this voltage, from Dell's table."""
    return next((watts for lowest, watts in RANGES if volts >= lowest), 0)


def asks(cards: int, card_w: int = CARD_W, processor_w: int = PROCESSOR_W) -> int:
    return processor_w + REST_W + cards * card_w


def covered(volts: int, card_w: int = CARD_W, processor_w: int = PROCESSOR_W) -> int:
    """How many cards of this kind can run at full load with everything else."""
    left = gives(volts) - asks(0, card_w, processor_w)
    return max(0, min(FITS[card_w], left // card_w))


def from_the_wall(watts: int) -> int:
    return round(watts / EFFICIENCY)


def amps(watts: int, volts: int) -> float:
    return watts / EFFICIENCY / volts


def book(volts: int, card_w: int = CARD_W, processor_w: int = PROCESSOR_W, put_in: int = 0):
    """Cards put in beyond what the supply covers are counted apart from those that stay out."""
    fed = covered(volts, card_w, processor_w)
    return ledger("The cards there is room for", "cards", [("Fed at full load", fed), ("Put in, and not covered", max(0, put_in - fed)), ("Left out", FITS[card_w] - max(fed, put_in))], f"Room for {FITS[card_w]} of {card_w} W", "arithmetic")


OUTLETS = {100: "tokyo", 120: "denver", 208: "new", 230: "frankfurt"}


def _step(label: str, when: str, volts: int, put_in: int, prose: dict[str, str], *, hold: int = 3) -> dict:
    fed, given, asked = min(put_in, covered(volts)), gives(volts), asks(put_in)
    over = asked > given
    plug = OUTLETS[volts]
    looks = [look(plug, f"{volts} V", "on"),
             look("supply", f"{given:,} W", "warn" if over else "on", fill=given / RATED_W),
             look("processor", f"{PROCESSOR_W} W", "second"), look("rest", f"{REST_W} W", "second"),
             look("asked", f"{asked:,} of {given:,} W", "warn" if over else "good", fill=min(1, asked / given)),
             look("current", f"{amps(asked, volts):.1f} A", "second"),
             look("heat", f"{from_the_wall(asked):,} W", "warn" if put_in == CARDS else "second")]
    for i in range(1, CARDS + 1):
        looks.append(look(f"card-{i}", "at work" if i <= fed else ("too many" if i <= put_in else "in its box"), "good" if i <= fed else ("warn" if i <= put_in else "off")))
    lines = [line(plug, "supply", tone="on", weight=0.3 + 0.4 * given / RATED_W),
             line("supply", "processor", tone="second", weight=0.3), line("supply", "rest", tone="second", weight=0.15),
             *[line("supply", f"card-{i}", tone="good" if i <= fed else ("warn" if i <= put_in else "off"), weight=0.25 if i <= put_in else 0.05, moving=i <= put_in) for i in range(1, CARDS + 1)]]
    lit = [plug, "supply", "asked", *[f"card-{i}" for i in range(1, put_in + 1)], *(["heat"] if put_in == CARDS else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(volts, put_in=put_in),
                readouts=[readout("asked of the supply", f"{asked:,} W"), readout("it may give", f"{given:,} W")])


def simulate() -> list[IdeaState]:
    denver, tokyo = covered(120), covered(100)
    return number([
        step(L, SETUP, "A tower with room for five cards", dict(
            novice="In the middle is a computer that weighs up to 53 kilograms, as much as a person. Its power supply takes electricity from the wall and passes it on inside. On the right of it are five places for graphics cards, the parts that "
                   "work on films, drawings and artificial intelligence. Each card needs 300 watts.",
            standard=f"The T6 is a 72-litre tower for professional work. It has room for {CARDS} cards of {CARD_W} W, and its supply is rated at {RATED_W:,} W.",
            expert=f"PW9T6260, 72 L: {CARDS} × {CARD_W} W, {RATED_W:,} W PSU."),
             when="on the sheet", lit=["supply", *[f"card-{i}" for i in range(1, CARDS + 1)]],
             looks=[look("supply", f"{RATED_W:,} W", "second", fill=1), *[look(f"card-{i}", f"{CARD_W} W", "second") for i in range(1, CARDS + 1)]]),
        step(L, SETUP, "What the computer wants for itself", dict(
            novice=f"Before any card, the computer needs power for itself. A large processor takes {PROCESSOR_W} watts at full work. Memory, drives, fans and the rest take about {REST_W}. That is {asks(0)} watts, before the first picture is drawn.",
            standard=f"The largest processors take {PROCESSOR_W} W. The twin allows {REST_W} W for memory, drives, fans and board. So {asks(0)} W are spoken for before the first card.",
            expert=f"{PROCESSOR_W} W CPU plus {REST_W} W for the rest: {asks(0)} W base load."),
             when="on the sheet", lit=["processor", "rest", "supply"],
             looks=[look("processor", f"{PROCESSOR_W} W", "second"), look("rest", f"{REST_W} W", "second"), look("supply", f"{RATED_W:,} W", "second", fill=1)],
             lines=[line("supply", "processor", tone="second", weight=0.4), line("supply", "rest", tone="second", weight=0.2),
                    *[line("supply", f"card-{i}", tone="off", weight=0.05, moving=False) for i in range(1, CARDS + 1)]]),
        step(L, SETUP, "The second line on the sheet", dict(
            novice=f"How much the supply can give depends on the outlet. From 200 volts up, as in Europe, it gives all {RATED_W:,} watts. At 115 to 199 volts it gives {gives(120):,}. Below that, as in Japan, {gives(100):,}. An American office has 120 volts.",
            standard=f"Dell's table gives three figures for the one supply: {RATED_W:,} W at 200 volts and more, {gives(120):,} at 115 to 199, and {gives(100):,} at 90 to 114. An American office has 120 volts.",
            expert=f"{RATED_W:,} W at 200 to 264 V, {gives(120):,} at 115 to 199, {gives(100):,} at 90 to 114."),
             when="in the manual", lit=["tokyo", "denver", "new", "frankfurt", "supply"],
             looks=[look("tokyo", f"{gives(100):,} W", "on"), look("denver", f"{gives(120):,} W", "on"), look("new", f"{gives(208):,} W", "on"), look("frankfurt", f"{gives(230):,} W", "on"),
                    look("supply", "it depends", "second")]),
        _step("An office in Denver", "March, 120 volts", 120, denver, dict(
            novice=f"The computer is plugged in at an office in Denver. At 120 volts the supply gives {gives(120):,} watts. The computer keeps {asks(0)} for itself, so {gives(120) - asks(0):,} are left, and that feeds three cards. The other two stay in their boxes. Nothing is broken. "
                   "The wall doesn't give more.",
            standard=f"At 120 volts the supply gives {gives(120):,} W. After {asks(0)} for the computer, {gives(120) - asks(0):,} W are left: three cards of {CARD_W}. Two places stay empty, in a case that has room and with a supply that could do it elsewhere.",
            expert=f"120 V: {gives(120):,} W, less {asks(0)} base, covers {denver} × {CARD_W} W."), hold=5),
        _step("The fourth card all the same", "April, 120 volts", 120, denver + 1, dict(
            novice=f"Somebody puts in the fourth card anyway. Now {asks(4):,} watts are asked of a supply that gives {gives(120):,}. It may work while the cards have little to do. Under full load there are {asks(4) - gives(120)} watts too many. Dell doesn't say "
                   "what happens then. The computer may slow down, or it may switch off in the middle of the work.",
            standard=f"With a fourth card {asks(4):,} W are asked and {gives(120):,} may be given: {asks(4) - gives(120)} too many. What the computer does then is not published. It could refuse the card, slow it down or switch off. No one should plan on finding out.",
            expert=f"{asks(4):,} W against {gives(120):,}: {asks(4) - gives(120)} W over. Behaviour unpublished.")),
        _step("An electrician, and 208 volts", "May, 208 volts", 208, CARDS, dict(
            novice=f"An electrician puts in a new outlet with 208 volts, as many American office buildings have it in the cellar. Now the same supply gives {gives(208):,} watts, and all five cards run. It cost a visit and a permit. And everything the computer takes "
                   f"turns into warmth: {from_the_wall(asks(5)):,} watts, like a fan heater that runs all day.",
            standard=f"A new circuit of 208 volts, and the supply gives {gives(208):,} W. All five cards run with {gives(208) - asks(5)} W to spare. The price is the electrician, and about {from_the_wall(asks(5)):,} W of heat that the room has to get rid of.",
            expert=f"208 V: {gives(208):,} W, five covered, {gives(208) - asks(5)} W spare. {from_the_wall(asks(5)):,} W into the room."), hold=4),
        _step("A trade fair in Tokyo", "September, 100 volts", 100, tokyo, dict(
            novice=f"The same computer goes to a trade fair in Tokyo. The outlets there have 100 volts, and the supply gives {gives(100):,} watts. That feeds two cards. Three of the five have travelled for nothing.",
            standard=f"In Tokyo there are 100 volts and so {gives(100):,} W. After the {asks(0)} for the computer that is enough for two cards.",
            expert=f"100 V: {gives(100):,} W, {tokyo} covered.")),
        _step("On to Frankfurt", "October, 230 volts", 230, CARDS, dict(
            novice=f"Then it goes to Frankfurt, where every ordinary outlet has 230 volts. All five cards run again, and nobody had to call an electrician. The computer never changed. Only the wall did.",
            standard=f"In Frankfurt an ordinary outlet has 230 volts, and the supply gives its full {gives(230):,} W. All five run without any work on the building.",
            expert=f"230 V: {gives(230):,} W, all {CARDS}, from a normal outlet.")),
    ])


def _answer(volts: int, card_w: int, processor_w: int):
    room, fed, given = FITS[card_w], covered(volts, card_w, processor_w), gives(volts)
    spare = given - asks(fed, card_w, processor_w)
    if fed == room:
        said, tone = f"All {room} run. {asks(fed, card_w, processor_w):,} of {given:,} W are asked for, and {spare:,} W are to spare.", "good"
    else:
        said = f"{fed} of {room} can be fed. At {volts} volts the supply gives {given:,} W, and the {spare:,} W left over are too few for another card."
        tone = "warn"
    return book(volts, card_w, processor_w), said, tone


WHAT_IF = what_if(
    "Plug it in where you are",
    L(novice="Choose the voltage of your outlet, the kind of card and the processor. Try the small cards of 50 watts too.",
      standard="Choose the voltage, the cards and the processor. The number changes at 115 and at 200 volts and nowhere between. With cards of 50 W the voltage never matters.",
      expert="Voltage band, card class and CPU against the PSU table. Steps at 115 and 200 V only."),
    [("volts", "Volts at the outlet", [("100, Japan", 100), ("110, a weak line", 110), ("120, North America", 120), ("208, North America, special", 208), ("230, Europe", 230)], 2),
     ("cards", "Cards", [(f"{n} of {w} W", w) for w, n in FITS.items()], 1),
     ("processor", "Processor", [(f"{PROCESSOR_W} W, up to 86 cores", PROCESSOR_W), (f"{SMALL_PROCESSOR_W} W, 18 cores", SMALL_PROCESSOR_W)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The outlet, and the supply on it",
    second="Watts asked for, and what they turn into",
    good="A card at full load, or enough power",
    warn="A card too many, or a lot of heat",
    off="A card that is left out",
    ledger={"Fed at full load": "good", "Put in, and not covered": "warn", "Left out": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
