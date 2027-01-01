"""The tour: from the line to type to the counter that stays at nought, and to the crowd with contracts."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import LIMITS, simulate
from .facts import GOOD_MS, PEOPLE, SLOW_MS
from .leveling import L

SIGNATURE_STEP_ID = "late-does-not-count"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk with a crowd of 512 people who all ask a computer something at the same moment.",
            standard="Seven stops with one server, 512 people and two counters that don't agree.", expert="Goodput in seven stops: rated concurrency, admission, workload."),
    beats=[
        beat("one-line", "One line, tried out beforehand", "A model, a machine and a line to type", ["models", "command", "server"], dict(
            novice="A firm wants a chat program of its own. On this website it picks a model and says which server it has. It gets a line to type. Behind that line are settings that somebody has already tested on just such a server.",
            standard="The site gives a command for a pair of model and machine. The server can run in one of three settings, and each says for how many people it was tried.",
            expert="Command per model and platform, three scenarios."), whole=True, ms=20_000),
        beat("two-counters", "Two counters over the exit", "Two counters over the exit", ["all-answers", "in-time", "glass"], dict(
            novice=f"There are two ways to count. The upper counter takes every answer. The lower one takes an answer only if the words came fast enough to read along, one every {GOOD_MS} thousandths of a second.",
            standard=f"The upper counter takes every answer. The lower one takes only those that stayed below {GOOD_MS} milliseconds a word. The site goes by the lower one.",
            expert=f"Throughput and goodput, objective {GOOD_MS} ms per token."), ms=26_000,
             question=question(L, dict(novice=f"A server takes in {PEOPLE} people at once and answers them all, but each answer is too slow to read. What does the lower counter show?",
                                       standard=f"A server answers {PEOPLE} people at once, each too slowly. What does the lower counter show?", expert=f"{PEOPLE} concurrent, all past the latency objective. Goodput?"),
                               [(dict(novice=f"{PEOPLE}, because everybody got an answer", standard=f"{PEOPLE}", expert=f"All {PEOPLE}"), False),
                                (dict(novice=f"{PEOPLE // 2}, because half of them will put up with it", standard=f"{PEOPLE // 2}", expert=f"Half, {PEOPLE // 2}"), False),
                                (dict(novice="Nought", standard="None", expert="Zero"), True)],
                               dict(novice="An answer counts if it came in time. None of these did, so none of them counts.",
                                    standard="Only answers that keep the limit are counted, and here every one has missed it.", expert="No request met the objective."))),
        beat(SIGNATURE_STEP_ID, "Late doesn't count", "Everybody is let in", ["crowd", "gate", "server", "all-answers", "in-time"], dict(
            novice=f"The gate is wide open, and all {PEOPLE} go in. The upper counter is full, and somebody could print that number in a brochure. But every square in the crowd is orange. They share one machine, so each word takes {SLOW_MS} thousandths of a second. The lower "
                   "counter stays at nought, and the people would agree with it.",
            standard=f"All {PEOPLE} are inside, and the setting was tried with {LIMITS['balanced']}. The usual count reports a record. Each word takes {SLOW_MS} milliseconds and an answer forty seconds, so by the count that asks for a limit nobody was served.",
            expert=f"{PEOPLE} on a setting rated {LIMITS['balanced']}: throughput at its peak, goodput zero."), whole=True, ms=36_000),
        beat("a-gate", "Let in fewer, serve more", "A gate at 256", ["crowd", "gate", "server", "in-time"], dict(
            novice=f"Close the gate a little. {LIMITS['balanced']} go in and the others wait. The upper counter falls by half, and the lower one jumps from nought to {LIMITS['balanced']}. Ten seconds later it is the turn of those outside.",
            standard=f"With the gate at {LIMITS['balanced']} half of the crowd is served in time and the other half waits its turn. By the usual count this is worse, and for the people it is better.",
            expert=f"Admission at {LIMITS['balanced']}: goodput {LIMITS['balanced']}."), whole=True, ms=22_000),
        beat("short-questions", "A setting for short questions", "The setting for many people", ["set-many", "in-time", "crowd"], dict(
            novice="If the questions are short, the server can be set differently. Everybody gets less room, and so everybody fits in. The machine is the same one as before.",
            standard=f"The setting for many people was tried with {LIMITS['many']:,}. It allows only short texts, and with those the whole crowd is served by the same machine.",
            expert=f"High concurrency at 2k context: rated {LIMITS['many']:,}."), whole=True, ms=20_000),
        beat("long-contracts", "The same crowd with contracts", "Now everybody sends a long contract", ["set-long", "gate", "in-time", "crowd"], dict(
            novice=f"In the afternoon each of them sends in a long contract. Now the server is good for {LIMITS['long']} people, an eighth of the number before. The large number wasn't wrong. It was the answer to another question.",
            standard=f"With long texts the same machine is good for {LIMITS['long']} at once. A number of people without the size of their texts beside it says nothing.",
            expert=f"8k to 12k input: rated {LIMITS['long']}."), whole=True, ms=22_000),
        beat("four-of-them", "What the bill depends on", "Four servers for the same crowd", ["command", "server", "in-time"], dict(
            novice="Four servers bring everybody back into the green. In the morning one was enough. So before you buy, find out what people will ask. Under the map on the first page you can open the gate one notch at a time and see where the counter falls to nought.",
            standard="It takes four servers for contracts and one for short questions, with the same people and the same model. Try the gate yourself under the map on the first page.",
            expert="4 replicas for long context against 1 for short. Size by workload."), whole=True, ms=22_000),
    ],
)
