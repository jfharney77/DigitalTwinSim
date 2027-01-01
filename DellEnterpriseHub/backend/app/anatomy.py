"""A crowd at the left, a gate, a server with three settings, and two counters over the exit. Drawn, not a picture of the website."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import LIMITS
from .facts import ANSWER_WORDS, FACTS, GOOD_MS, PEOPLE
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("crowd", "crowd", f"{PEOPLE} people ask at once", (2, 2, 25, 37), dict(
        novice="One square stands for four people. Green gets an answer in time, orange gets one too late, and dark waits outside.",
        standard="The people who press the button at the same moment, four to a square: green answered in time, orange answered too late, dark waiting.",
        expert=f"{PEOPLE} concurrent requests, 4 per cell. Green within the objective, orange late, dark queued."), grid=[8, 16]),
    _r("gate", "gate", "The gate", (33, 2, 13, 37), dict(
        novice="It lets a certain number of people in and no more. The number isn't a wish. It should be the one that the setting was tried with.",
        standard="A limit on how many questions the server works on at the same time. Whether the rest wait or are turned away wasn't said on the pages that were read, so here they wait.",
        expert="Admission limit, as with the maximum number of sequences in the serving engine.")),
    _r("server", "machine", "The server", (52, 2, 20, 37), dict(
        novice="The firm's own computer with the graphics chips that do the work. The same machine can be set in three ways, and only one at a time.",
        standard="A Dell server with NVIDIA H100 accelerators. Which of the three settings runs is decided by the command that starts it.",
        expert="H100 platform, one scenario at a time.")),
    _r("set-balanced", "setting", "Balanced", (53.2, 6, 17.6, 10), dict(
        novice="For ordinary conversations, with some room for longer texts.",
        standard=f"Questions of 256 to 8,192 tokens, tried with {LIMITS['balanced']} people at once on H100.",
        expert=f"Balanced: 16,384-token context, {LIMITS['balanced']} virtual users."), parent="server"),
    _r("set-many", "setting", "For many people", (53.2, 17, 17.6, 10), dict(
        novice="For short questions from a great number of people. A long text doesn't go in.",
        standard=f"Questions of 32 to 2,048 tokens, tried with {LIMITS['many']:,} people at once on H100.",
        expert=f"High concurrency: 2,048-token context, {LIMITS['many']:,} virtual users."), parent="server"),
    _r("set-long", "setting", "For long texts", (53.2, 28, 17.6, 10), dict(
        novice="For contracts, reports and whole folders. Each person takes up a lot of the machine's memory, so only a few fit in.",
        standard=f"Questions of 8,192 to 12,000 tokens, tried with {LIMITS['long']} people at once on H100.",
        expert=f"Long context: 65,536-token context, {LIMITS['long']} virtual users."), parent="server"),
    _r("all-answers", "tally", "Counter: every answer", (78, 2, 20, 17), dict(
        novice="Counts everybody who comes out with an answer, however long it took. Drawn here, not a part.",
        standard="Drawn here, not a part. The usual count, in which a slow answer is worth as much as a quick one.",
        expert="Throughput. Not a part."), gauge="up"),
    _r("in-time", "tally", "Counter: in time", (78, 22, 20, 17), dict(
        novice="Counts only those whose answer came before the sand had run through. Drawn here, not a part. This is the count that the site goes by.",
        standard=f"Drawn here, not a part. The site's own count, called goodput: only answers that keep their limit, here {GOOD_MS} milliseconds a word.",
        expert="Goodput. Not a part."), gauge="up"),
    _r("models", "library", "Models tried on this machine", (2, 44, 25, 10), dict(
        novice="The shelf with the models. Each has a tag that names the machines on which it has been tried. If yours isn't on the tag, nobody can tell you a number.",
        standard="Open language models with the platforms they were tested on. A star marks the pairs whose settings were tuned. A pair that isn't listed has no number.",
        expert="Validated models by platform, with tuned pairs starred.")),
    _r("command", "text", "The line to type", (33, 44, 39, 10), dict(
        novice="One line of text for the server. It fetches the model and starts it with the right settings, so nobody has to try them out.",
        standard="The command from the site. It starts a tested container with the model and the settings of the chosen scenario.",
        expert="Container run command with scenario parameters.")),
    _r("glass", "clock", f"An answer of {ANSWER_WORDS} words", (78, 44, 20, 10), dict(
        novice="A sand-glass for a single answer. Ten seconds is quick enough to read along. Drawn here, not a part.",
        standard=f"Drawn here, not a part. {ANSWER_WORDS} words at {GOOD_MS} milliseconds each take ten seconds, and at 200 milliseconds they take forty.",
        expert="Time to stream 200 tokens. Not a part.")),
]

ANATOMY = IdeaAnatomy(
    id="enterprise-hub", name="Dell Enterprise Hub", tagline="A website that fits language models to Dell servers", vendor="Dell Technologies and Hugging Face",
    height=56, left_caption="Those who ask", right_caption="Those who got an answer",
    kind_labels={"crowd": "people", "gate": "the gate", "machine": "the server", "setting": "its three settings", "tally": "a count, not a part", "library": "models", "text": "command", "clock": "sand-glass, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A firm that doesn't want to send its letters to a chat program on the internet can run one on its own server. That takes a language model and dozens of settings, and most people would get them wrong. This site has tried them out. You choose a "
               "model and a machine, and you get one line to type. With it comes a number: how many people can ask at once. It isn't the largest number the server survives. It is the number for which the answers still come quickly. And it depends "
               "on what they ask, because a contract takes up far more of the machine than a short question.",
        plain="A website with language models that were tried out on Dell servers, each with ready settings. It says how many people a setting is good for, and counts only answers that come quickly enough. For long texts that number is much smaller than for short questions.",
        standard="Dell Enterprise Hub, built with Hugging Face, offers open language models with tested settings for certain Dell machines. A setting is rated by its goodput: the answers that keep their limits, and no others. On NVIDIA H100 the three "
                 "settings were tried with 256, 1,024 and 128 people at once. Which one applies depends on the length of the texts.",
        technical="Catalog of validated model containers with goodput scenarios per platform. H100: balanced 16k context and 256 virtual users, high concurrency 2k and 1,024, long context 64k and 128. Past the rated concurrency throughput may still rise while the "
                  "latency objective is missed.",
        expert="Validated model and platform pairs with SLO-bound vLLM presets. H100: 256 / 1,024 / 128 VUs at 16k / 2k / 64k context."),
    stats=[Stat(label="What it is", value="a website and a command line tool"), Stat(label="Run with", value="Hugging Face"), Stat(label="Accelerators listed", value="nine, from NVIDIA, AMD and Intel"),
           Stat(label="Settings", value="balanced, many people, long texts"), Stat(label="Tried on H100 with", value="256, 1,024 and 128 people"), Stat(label="Tried on L40s with", value="128, 1,024 and 64 people"),
           Stat(label="Limit in Dell's example", value="50 ms for each word")],
)
