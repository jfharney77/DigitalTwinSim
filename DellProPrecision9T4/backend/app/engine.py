"""A model of 129.3 GB, cards of 96 GB: where it lies, and what that does to the speed.

The ledger lays the model across the first card, the second card and ordinary
memory. The speeds of the published test are used as they are; the split of a
token's time is the twin's own arithmetic from them.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import (CARD_GB, MEMORY_GB, MODEL_GB, ONE_CARD_FIRST_S, ONE_CARD_TPS, SECOND_CARD_USD, SMALL_GB, SMALL_ONE_TPS, SMALL_TWO_TPS, SMALL_ONE_FIRST_S, TWO_CARD_FIRST_S, TWO_CARD_TPS)
from .leveling import L

ACT_PHASE = "fit"
ACT_TITLE = "Give a large model one card, and then two"
MOVING_TOTAL = "the last step lays a smaller model, of 60.9 GB, on the first card alone"
#: Squares of the model bar.
BAR_CELLS = 129
#: Where the speed gauge is full.
TOP_TPS = 200

INTRO = L(
    novice="An AI model of the kind that writes text is one very large file. To write each word, the computer has to go through it. A graphics card can do that very fast, but only for what fits in its own memory. "
           "This model is too big for one card. Watch where the part that doesn't fit has to wait, and what a second card does about it.",
    standard="A model of 129.3 GB has to answer one person. One graphics card holds 96 GB, and the rest waits in ordinary memory. A published test of this tower gave 2.8 times the speed with a second card. "
             "Follow the model through the machine to see why.",
    expert="129.3 GB MoE at 4 bits, 96 GB cards: 30.3 tok/s with offload, 83.7 split over two.")


def place(model_gb: float, cards: int) -> tuple[float, float, float]:
    """GB of the model on the first card, on the second card and in ordinary memory."""
    first = min(model_gb, CARD_GB) if cards >= 1 else 0.0
    second = min(model_gb - first, CARD_GB) if cards >= 2 else 0.0
    return round(first, 1), round(second, 1), round(model_gb - first - second, 1)


#: Milliseconds per GB, from the two published speeds.
CARD_MS = 1000 / TWO_CARD_TPS / MODEL_GB
MEMORY_MS = (1000 / ONE_CARD_TPS - CARD_GB * CARD_MS) / (MODEL_GB - CARD_GB)


def token_ms(model_gb: float, cards: int) -> tuple[float, float]:
    """Milliseconds a token takes on the cards and in ordinary memory, by the twin's rule."""
    first, second, waiting = place(model_gb, cards)
    return (first + second) * CARD_MS, waiting * MEMORY_MS


def speed(model_gb: float, cards: int) -> float:
    return 1000 / sum(token_ms(model_gb, cards))


def book(model_gb: float, cards: int):
    a, b, c = place(model_gb, cards)
    return ledger("Where the model lies", "GB", [("On the first card", a), ("On the second card", b), ("In ordinary memory", c)], "The whole model", "arithmetic")


def _bar(cards: int):
    a, b, c = place(MODEL_GB, cards)
    text = f"{a:g} on a card, {c:g} waiting" if cards == 1 else f"{a:g} and {b:g} on two cards" if cards == 2 else "all of it in memory"
    return look("model", text, tone="on" if cards else "warn", cells=[("on", round(a)), ("second", round(b)), ("warn", BAR_CELLS - round(a) - round(b))])


def _meters(cards: int) -> list:
    if not cards:
        return [look("speed", "nothing yet", tone="off", fill=0), look("first-word", "nothing yet", tone="off")]
    tps, first = (TWO_CARD_TPS, TWO_CARD_FIRST_S) if cards == 2 else (ONE_CARD_TPS, ONE_CARD_FIRST_S)
    on, waiting = token_ms(MODEL_GB, cards)
    one = min(on, CARD_GB * CARD_MS)
    return [look("speed", f"{tps} a second", tone="good" if cards == 2 else "warn", fill=tps / TOP_TPS), look("first-word", f"{first} s", tone="good" if cards == 2 else "warn"),
            look("token-time", f"{on + waiting:.1f} ms", tone="good" if cards == 2 else "warn", cells=[("on", round(one)), ("second", round(on - one)), ("warn", round(waiting))])]


def _step(label: str, when: str, cards: int, prose: dict[str, str], extra: list, lines: list, lit: list[str], hold: int = 3) -> dict:
    a, b, c = place(MODEL_GB, cards)
    looks = [_bar(cards), look("card-1", f"{a:g} of {CARD_GB} GB" if a else "empty", tone="on" if a else "off", fill=a / CARD_GB),
             look("memory", f"{c:g} GB" if c else "none of it", tone="warn" if c else "good", fill=c / MEMORY_GB), *_meters(cards), *extra]
    if not any(k.region_id == "card-2" for k in extra):
        looks.append(look("card-2", f"{b:g} of {CARD_GB} GB" if b else "not fitted", tone="second" if b else "off", fill=b / CARD_GB))
    tps = {0: "none yet", 1: str(ONE_CARD_TPS), 2: str(TWO_CARD_TPS)}[cards]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["model", "card-1", "card-2", "memory", "speed", "first-word", "token-time", *lit], looks=looks, lines=lines, hold=hold,
                book=book(MODEL_GB, cards), readouts=[readout("tokens a second, one person", tps), readout("GB waiting in ordinary memory", f"{c:g}")])


_WAIT = line("memory", "card-1", tone="warn", weight=0.3)


def _small(prose: dict[str, str]) -> dict:
    """The last step: a model that fits on one card, shown on one, with what the second would add."""
    first, second, waiting = place(SMALL_GB, 1)
    return step(L, ACT_PHASE, "When the second card does very little", prose, when="the next day", hold=4, book=book(SMALL_GB, 1),
                lit=["model", "card-1", "card-2", "memory", "speed", "first-word", "token-time"],
                looks=[look("model", f"a smaller one, {SMALL_GB} GB", cells=[("on", round(first)), ("off", BAR_CELLS - round(first))]),
                       look("card-1", f"{first:g} of {CARD_GB} GB", fill=first / CARD_GB), look("card-2", f"adds {100 * (SMALL_TWO_TPS / SMALL_ONE_TPS - 1):.0f}%", tone="off", fill=second / CARD_GB),
                       look("memory", "none of it", tone="good", fill=waiting / MEMORY_GB), look("speed", f"{SMALL_ONE_TPS} a second", tone="good", fill=SMALL_ONE_TPS / TOP_TPS),
                       look("first-word", f"{SMALL_ONE_FIRST_S} s", tone="good"), look("token-time", f"{1000 / SMALL_ONE_TPS:.1f} ms", tone="good", cells=[("on", round(1000 / SMALL_ONE_TPS))])],
                readouts=[readout("this model on one card", f"{SMALL_ONE_TPS} a second"), readout("this model on two cards", f"{SMALL_TWO_TPS} a second")])


def simulate() -> list[IdeaState]:
    one_on, one_wait = token_ms(MODEL_GB, 1)
    return number([
        step(L, SETUP, "A tower with room for two large cards", dict(
            novice="This is a big desktop computer, seen from the side with its cover off. It has a processor, a lot of ordinary memory, and two long slots for graphics cards. A graphics card is a small computer of "
                   "its own, with its own very fast memory.",
            standard="The tower from the side: processor, 16 memory slots, drives, and two Gen5 x16 slots for graphics cards. Each card here has 96 GB of fast memory of its own. The machine tested had 256 GB of "
                     "ordinary memory.",
            expert="T4: Xeon 600, 16 DIMMs, 2 × Gen5 x16. As tested: 256 GB, RTX PRO 6000 Max-Q 96 GB."),
             when="on the desk", lit=["processor", "memory", "card-1", "card-2", "drive", "supply", "fans"],
             looks=[look("card-1", "96 GB"), look("card-2", "96 GB", tone="second"), look("memory", "256 GB", tone="second"), look("processor", "86 cores", tone="second"), look("supply", "2,400 W", tone="second")]),
        step(L, SETUP, "A model of 129.3 GB", dict(
            novice="The bar at the top is the AI model, with a square for each gigabyte. To write one token, which is a word or a piece of one, the computer goes through the model once. The faster it can read it, the faster it "
                   "writes.",
            standard="The bar at the top is the model, 129.3 GB at a square for each GB. Every token, a word or part of one, needs a pass through it. A card holds 96 GB, so the model is a third too big for one.",
            expert="MiniMax M2.7 at 4 bits, 129.3 GB. One pass per token. 1.35 × a card."),
             when="before the start", lit=["model", "drive"],
             looks=[look("model", "129.3 GB", cells=[("on", BAR_CELLS)]), look("drive", "it lies here", tone="second")]),
        _step("Read from the drive into memory", "09:00", 0, dict(
            novice="The computer reads the model from its drive into its ordinary memory. There is plenty of room there. But ordinary memory is slow for this kind of work, so nobody wants to leave it there.",
            standard="The model is read from the drive into ordinary memory, where 129.3 of 256 GB are no trouble. It is the wrong place to work from: ordinary memory is many times slower than a card's own.",
            expert="Load: 129.3 GB into host RAM. Nothing on the GPUs yet."),
              [], [line("drive", "processor", tone="warn", weight=0.6), line("processor", "memory", tone="warn", weight=0.6)], ["drive", "processor"]),
        _step("One card takes what it can hold", "09:01", 1, dict(
            novice="The first card takes 96 gigabytes and is full. The last quarter of the model, in orange, stays behind in ordinary memory. For every single word the machine now has to go there too. It writes about 30 "
                   "words a second, and most of that time it is waiting for the orange part.",
            standard=f"The card fills up at 96 GB, and 33.3 GB stay in ordinary memory. Every token has to pass through both. The test measured 30.3 tokens a second, 33.0 ms each. By the twin's arithmetic about "
                     f"{one_wait:.0f} of those go on the quarter that waits, in orange.",
            expert=f"96 GB on GPU, 33.3 GB offloaded: 30.3 tok/s, TTFT 16.2 s. ≈ {one_on:.1f} ms GPU + {one_wait:.1f} ms host per token."),
              [look("processor", "on the rest", tone="warn")], [_WAIT], ["processor"]),
        _step("The second card takes the rest", "09:10", 2, dict(
            novice="Now a second card. It takes the orange part, and nothing is left in the slow memory. The machine writes almost 84 words a second and not 30. The second card is no faster than the first. It has simply "
                   "taken away the slow part. The first word also comes after 3 seconds and not 16.",
            standard="The second card takes the 33.3 GB that were waiting. The test measured 83.7 tokens a second, 2.8 times as many, and the first after 3.1 seconds. Two of anything seldom gives more than twice the speed. "
                     "Here it does, because the slow part is gone.",
            expert="Fully resident on 2 × 96 GB: 83.7 tok/s, 2.76×, TTFT 3.1 s. The host term drops out."),
              [], [line("card-1", "card-2", tone="on", weight=0.5)], [], hold=5),
        _step("The second card is lent to a colleague", "14:00", 1, dict(
            novice="In the afternoon a colleague needs the second card. The orange part has to go back to ordinary memory, and the speed falls straight back to 30 words a second. Nothing else in the machine has changed.",
            standard="A colleague borrows the second card for the afternoon. The 33.3 GB go back to ordinary memory, and it is 30.3 tokens a second again.", expert="Card 2 reassigned: back to 30.3 tok/s."),
              [look("card-2", "lent out", tone="off", fill=0), look("processor", "on the rest", tone="warn")], [_WAIT], ["processor"]),
        _small(dict(
            novice=f"Here is a smaller model, and it fits on the first card. The second card adds ${SECOND_CARD_USD:,} to the price. For this model it does almost nothing for one person. The same test measured 167 words a second "
                   "with one card and 171 with two. So look at the size of your model before you buy.",
            standard=f"Now a smaller model, of {SMALL_GB} GB, which fits on one card. The second card adds ${SECOND_CARD_USD:,} on Dell's page, and in the same test it gave one user {SMALL_TWO_TPS} tokens a second where one card gave {SMALL_ONE_TPS}. "
                     "For a model that fits, the second card is there for more people at once.",
            expert=f"+${SECOND_CARD_USD:,}. gpt-oss 120B, {SMALL_GB} GB: {SMALL_ONE_TPS} against {SMALL_TWO_TPS} tok/s single-user. Then the second card buys concurrency, 1.85 to 2.02×.")),
    ])


def _answer(model_gb: float, cards: int):
    waiting = place(model_gb, cards)[2]
    now, other = speed(model_gb, cards), speed(model_gb, 1)
    said = f"About {now:.0f} tokens a second for one person"
    if model_gb == SMALL_GB:  # the review measured this one, so the rule is not needed
        now, other = (SMALL_ONE_TPS, SMALL_TWO_TPS)[cards - 1], SMALL_ONE_TPS
        said = f"{now:g} tokens a second for one person"
    if cards == 1:
        tail = f", with {waiting:g} GB waiting in ordinary memory." if waiting else ". The whole model is on the card."
        tone = "warn" if waiting else "good"
    elif now / other < 1.05:
        tail, tone = ". A second card adds next to nothing, because the model fits on one.", "off"
    else:
        tail = f", {now / other:.1f} times as many as with one card" + (f", and {waiting:g} GB still wait." if waiting else ".")
        tone = "warn" if waiting else "good"
    return book(model_gb, cards), said + tail, tone


WHAT_IF = what_if(
    "Your model, one card or two",
    L(novice="Choose how big the model is, and one card or two. The jump comes when the model is bigger than one card and fits on two. The speeds are worked out from the two that were measured.",
      standard="Choose a model size and one card or two. Up to 96 GB the second card adds next to nothing for one person; from there to 192 GB it does the most. Speeds are worked out from the published pair.",
      expert="Linear per-GB model fitted to the two published points. Knees at 96 and 192 GB."),
    [("model", "Size of the model", [(f"{g:g} GB", g) for g in (30, SMALL_GB, 96, 105, MODEL_GB, 160, 192, 230)], 4),
     ("cards", "Cards of 96 GB", [("One", 1), ("Two", 2)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="On the first card",
    second="On the second card",
    good="Nothing waits in ordinary memory",
    warn="In ordinary memory, or kept waiting",
    ledger={"On the first card": "on", "On the second card": "second", "In ordinary memory": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
