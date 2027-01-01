"""Five hundred and twelve people ask at once, and how many of them get an answer in time.

The ledger counts people: answered in time, answered late, asked to wait. The
three always add to the crowd.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ANSWER_WORDS, GOOD_MS, MACHINE, PEOPLE, SLOW_MS, TRIED
from .leveling import L

ACT_PHASE = "serve"
ACT_TITLE = "The same crowd, five times, and two ways to count"
INTRO = L(
    novice="A firm wants its own chat program, on its own server. This site gives it one, together with the settings, and says how many people each setting is good for. That number is counted in an unusual way: an answer that "
           "comes too slowly doesn't count at all. Watch a crowd of 512 people and two counters over the exit.",
    standard="Dell Enterprise Hub gives a language model, a server and the settings for the pair. It rates a setting by the answers that keep their limits, which is called goodput. Here 512 people ask at the same moment, and "
             "two counters disagree about how many were served.",
    expert="Goodput against raw throughput: 512 concurrent users, one H100 server, three published scenarios.")

LIMITS = TRIED[MACHINE]
NAMES = {"balanced": "balanced", "many": "many people", "long": "long texts"}


def tried(accelerator: str, setting: str) -> int | None:
    """How many people at once the site's table names for a pair, or None if nobody has tried it."""
    return TRIED.get(accelerator, {}).get(setting)


def serve(people: int, gate: int | None, limit: int, servers: int = 1) -> tuple[int, int, int]:
    """In time, late and waiting. ``gate`` is how many each server lets in, None for everybody."""
    inside = people if gate is None else min(people, gate * servers)
    each = -(-inside // servers)
    return (inside, 0, people - inside) if each <= limit else (0, inside, people - inside)


def answer_seconds(late: int) -> int:
    return (SLOW_MS if late else GOOD_MS) * ANSWER_WORDS // 1000


def book(in_time: int, late: int, waiting: int):
    return ledger("What becomes of the crowd", "people", [("Answered in time", in_time), ("Answered too late", late), ("Asked to wait", waiting)], "People who ask at the same moment", "illustrative")


_SQUARE = 4


def _cells(in_time: int, late: int, waiting: int):
    return [("good", in_time // _SQUARE), ("warn", late // _SQUARE), ("off", waiting // _SQUARE)]


def _step(label: str, when: str, prose: dict[str, str], setting: str, gate: int | None, servers: int = 1, hold: int = 3) -> dict:
    in_time, late, waiting = result = serve(PEOPLE, gate, LIMITS[setting], servers)
    inside = in_time + late
    tone = "warn" if late else "good"
    looks = [
        look("crowd", f"{waiting} wait" if waiting else "all inside", tone="on" if waiting else tone, cells=_cells(*result)),
        look("gate", "wide open" if gate is None else f"{gate:,} for each" if servers > 1 else f"{gate:,} at most", tone="warn" if gate is None else "on"),
        *(look(f"set-{name}", f"for {limit:,}", tone=("warn" if late else "on") if name == setting else "off") for name, limit in LIMITS.items()),
        look("all-answers", f"{inside}", tone="second", fill=inside / PEOPLE),
        look("in-time", f"{in_time}", tone="good" if in_time else "warn", fill=in_time / PEOPLE),
        look("models", "one model", tone="second"),
        look("command", f"typed on {servers} servers" if servers > 1 else "typed on 1 server", tone="on" if servers > 1 else "second"),
        look("glass", f"{answer_seconds(late)} seconds", tone=tone),
    ]
    lines = [line("crowd", "gate", f"{inside}", tone=tone, weight=inside / PEOPLE), line("gate", "server", tone=tone, weight=inside / PEOPLE), line("server", "all-answers", tone="second", weight=inside / PEOPLE)]
    if in_time:
        lines.append(line("server", "in-time", tone="good", weight=in_time / PEOPLE))
    lit = ["crowd", "gate", "server", f"set-{setting}", "all-answers", "in-time", "glass", *(["command"] if servers > 1 else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*result),
                readouts=[readout("by the usual count", f"{inside} served"), readout("by this count", f"{in_time} served"), readout(f"an answer of {ANSWER_WORDS} words", f"{answer_seconds(late)} s")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A model, a machine and a line to type", dict(
            novice="A language model is the part of a chat program that writes the answers. On this site a firm chooses a model and the server it owns, and gets one line of text. Typed into the server, that line fetches the model and starts it, "
                   "with settings that somebody has already tried out for just this pair.",
            standard="On the site one picks a model and a Dell machine. The result is a command that starts a container, which is a ready packed program, with the settings that were tested for this pair. Three settings are on offer: "
                     "balanced, for many people, and for long texts.",
            expert="Model plus platform yields a container command with tuned vLLM parameters. Three scenarios."),
             when="on the website", lit=["models", "command", "server", *(f"set-{n}" for n in LIMITS)],
             looks=[look("models", "one model"), look("command", "one line of text"), *(look(f"set-{n}", f"for {v:,}") for n, v in LIMITS.items())],
             lines=[line("models", "command"), line("command", "server")]),
        step(L, SETUP, "Two counters over the exit", dict(
            novice=f"Over the exit hang two counters. The first counts everybody who gets an answer. The second counts only those whose answer came quickly enough to read along: one word every {GOOD_MS} thousandths of a second. An answer of "
                   f"{ANSWER_WORDS} words then takes ten seconds. The sand-glass measures that.",
            standard=f"The upper counter is the usual one and counts every answer. The lower one counts an answer only if it kept its limit, here {GOOD_MS} milliseconds a word, or ten seconds for {ANSWER_WORDS} words. The site calls this second count goodput.",
            expert=f"Throughput above, goodput below. Objective: under {GOOD_MS} ms per token."),
             when="before the doors open", lit=["all-answers", "in-time", "glass"], looks=[look("all-answers", "takes all", tone="second"), look("in-time", "only quick ones", tone="good"), look("glass", "10 seconds", tone="good"),
                                                                                           look("crowd", "one square is 4", tone="off", cells=[("off", PEOPLE // _SQUARE)])]),
        _step("Everybody is let in", "nine o'clock", dict(
            novice=f"{PEOPLE} people press the button at the same moment, and the server takes them all. It answers all of them, too. But the words drip out four times slower than they should. Nobody wants to wait forty seconds for a few lines. The "
                   f"upper counter shows {PEOPLE}, and the lower one shows nought.",
            standard=f"The balanced setting was tried with {LIMITS['balanced']} people, and here are {PEOPLE}. All of them share the same chips, so each gets a word only every {SLOW_MS} milliseconds. By the usual count that is a record. By the other one nobody has been served.",
            expert=f"{PEOPLE} concurrent on a setting rated for {LIMITS['balanced']}: {SLOW_MS} ms per token, throughput peak, goodput zero."), "balanced", None, hold=5),
        _step("A gate at 256", "the same minute, again", dict(
            novice=f"Now a gate stands in front of the server. It lets {LIMITS['balanced']} in and asks the others to wait. Those inside read their answers as they are written. After ten seconds the next ones can go in. With fewer people inside, those who are in are served well.",
            standard=f"The gate is set to the number that the setting was tried with. {LIMITS['balanced']} people get their words in time, and the other {PEOPLE - LIMITS['balanced']} wait outside. For an answer of ten seconds that isn't long.",
            expert=f"Admission capped at {LIMITS['balanced']}: goodput {LIMITS['balanced']}, the rest queued."), "balanced", LIMITS["balanced"], hold=4),
        _step("The setting for many people", "a different line", dict(
            novice="These people ask short questions. For that there is another setting on the same server. It gives each person less room for text, and so it has room for more people. The whole crowd fits in, and everybody is answered in time. All that has changed is one "
                   "line of text.",
            standard=f"For short questions, up to 2,048 tokens, the site has a setting that was tried with {LIMITS['many']:,} people on this machine. The whole crowd fits, with no new hardware. A token is a word or a piece of one.",
            expert=f"High concurrency, 2,048-token context: rated {LIMITS['many']:,}, all {PEOPLE} inside the objective."), "many", LIMITS["many"], hold=4),
        _step("Now everybody sends a long contract", "in the afternoon", dict(
            novice=f"In the afternoon the same people don't ask short questions. Each sends in a contract of a dozen pages or more. The setting for many people can't even take in such a text. The one for long texts can, but it was tried with only {LIMITS['long']} people. "
                   "Three quarters of the crowd have to wait.",
            standard=f"With texts of 8,192 to 12,000 tokens only the setting for long texts will do, and it is good for {LIMITS['long']} people on the same server. The number of the morning, {LIMITS['many']:,}, belonged to short questions. It says nothing about contracts.",
            expert=f"Long context, 8k to 12k input: rated {LIMITS['long']}. Same silicon, an eighth of the users."), "long", LIMITS["long"], hold=4),
        _step("Four servers for the same crowd", "next year's budget", dict(
            novice=f"To read contracts for all {PEOPLE} at once the firm needs four such servers. In the morning one was enough. The people are the same, and so is the model. Only the questions have changed, and with them the bill.",
            standard=f"Four servers with the setting for long texts let in {LIMITS['long']} each, and that is just the crowd. Whoever buys by the largest number in the table and then sends in contracts has bought a quarter of what is needed.",
            expert=f"4 × {LIMITS['long']} = {PEOPLE}. Size by workload, not by the headline scenario."), "long", LIMITS["long"], servers=4, hold=3),
    ])


_TEXTS = {"balanced": "chats of middling length", "many": "short questions", "long": "long texts"}


def _answer(setting: str, servers: int, gate: int | None):
    in_time, late, waiting = result = serve(PEOPLE, gate, LIMITS[setting], servers)
    if late:
        said, tone = f"{late} people get an answer, and every one of them comes too late, because the setting was tried with {LIMITS[setting]:,} on each server.", "warn"
    elif waiting:
        said, tone = f"{in_time} people with {_TEXTS[setting]} are answered in time, and {waiting} wait.", "on"
    else:
        said, tone = f"All {in_time} people with {_TEXTS[setting]} are answered in time.", "good"
    return book(*result), said, tone


WHAT_IF = what_if(
    "Your own crowd control",
    L(novice="Choose a setting, the number of servers, and how many people each server lets in. Open the gate a little more each time and watch the first row grow. Then it drops to nothing.",
      standard="Choose the setting, the servers and the gate. The first row grows with the gate up to the number that the setting was tried with, and one notch further it is nought.",
      expert="Scenario, replicas and admission limit. Goodput collapses past the rated concurrency."),
    [("setting", "Setting", [("balanced", "balanced"), ("many people, short questions", "many"), ("long texts", "long")], 0),
     ("servers", "Servers", [(str(n), n) for n in (1, 2, 3, 4)], 0),
     ("gate", "Each server lets in", [("64", 64), ("128", 128), ("256", 256), ("384", 384), ("everybody", None)], 4)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The setting in use, and a gate that holds",
    second="The model, and every answer counted",
    good="Answered in time",
    warn="Too many let in, and answered too late",
    off="Waiting outside, or a setting not in use",
    ledger={"Answered in time": "good", "Answered too late": "warn", "Asked to wait": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
