"""A thousand laptops sorted by their signs, a line across them, and the way a warning takes, drawn as blocks."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _column(p: int) -> IdeaRegion:
    word = "1 point" if p == 1 else f"{p} points"
    return _r(f"points-{p}", "device", word, (35 + 13 * (p - 1), 15, 11, 26), dict(
        novice=f"The laptops whose disks give signs worth {word}, one to a square. Green was exchanged in time, yellow was healthy and exchanged for nothing, orange died in use, blue is left alone and well.",
        standard=f"Laptops with {word}, one to a square. Green: exchanged in time. Yellow: exchanged for nothing. Orange: died in use. Blue: left alone and well. The counts are invented.",
        expert=f"Risk score {p}. Green TP, yellow FP, orange FN, blue TN. Illustrative."), grid=[3, 7])


REGIONS = [
    _r("program", "software", "Program on each laptop", (2, 2, 21, 9), dict(
        novice="A small program that runs quietly on the laptop. Once a week it looks at the disk and the battery and notes whether anything stumbled.",
        standard="SupportAssist on the laptop. It scans the hardware, once a week in the test that was read, and it can do nothing for a laptop on which nobody installed it.",
        expert="SupportAssist agent; weekly scans by default.")),
    _r("dell", "analytics", "Dell", (29, 2, 18, 9), dict(
        novice="The signs go to Dell. A rule there decides whether they are bad enough for a warning. The rule doesn't know which disk will really die, it only knows what dying disks have looked like.",
        standard="Dell receives the readings and compares them with patterns from other machines. For hard drives, solid state drives and batteries it can warn before a failure.",
        expert="Predictive analysis: HDD, SSD, battery.")),
    _r("mail", "queue", "Your mailbox", (53, 2, 18, 9), dict(
        novice="The warning comes to a person in your company. Until that person answers, nothing happens.",
        standard="A warning opens a case, and Dell's support gets in touch to ship the part. Somebody on your side has to answer.",
        expert="Alert and support request, awaiting the customer.")),
    _r("van", "deployment", "The exchange", (77, 2, 21, 9), dict(
        novice="A new disk arrives, and somebody puts it in on a day that suits. The number says how many were exchanged, rightly or not.",
        standard="The part is sent and put in on a day you choose. The reading counts all exchanges, the right ones and the needless ones.",
        expert="Dispatched and swapped, true and false positives alike.")),
    _r("points-0", "device", "0 points: no sign at all", (2, 15, 31, 26), dict(
        novice="The great majority. Their disks have nothing to report. Each blue square is ten laptops here. Each orange one is a single laptop, whose disk will die without having said a word.",
        standard="Laptops without any sign. A blue square is ten healthy ones here, and an orange one is a single disk that dies without notice. No rule can catch those.",
        expert="Score 0. Blue: ten TN per cell. Orange: one precursor-free failure per cell."), grid=[13, 8]),
    *[_column(p) for p in range(1, 6)],
    _r("rule", "policy", "The line", (2, 45, 96, 8), dict(
        novice="The rule, drawn as a bar under the laptops. Everyone above the blue part is left alone. Everyone above the rest of the bar, further right, gets a new disk.",
        standard="Drawn here, not a part. Laptops above the blue part of the bar are left alone, and above the rest a part is sent. Dell has a rule of its own; you decide which warnings you act on.",
        expert="Alert threshold. Filled: below, no action. Unfilled: dispatch."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="supportassist-business", name="SupportAssist for Business PCs", tagline="A program that sends for a new disk while the laptop still works",
    height=55, left_caption="Healthy by all signs", right_caption="Signs everywhere",
    kind_labels={"software": "a program", "analytics": "Dell's rule", "queue": "a person's mail", "deployment": "the exchange", "device": "laptops", "policy": "the line, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Laptop disks often give small signs before they die, and nobody looks. This program looks, on every laptop of a company, and tells Dell. If the signs are bad enough, a new disk is sent while the "
               "old one still works. That saves many bad mornings. But a sign isn't a promise. Some disks die without any, and some healthy ones look sick and are taken out. A strict rule makes more of the "
               "first mistake and a lenient one more of the second. The numbers of laptops on this page are invented to show that.",
        plain="A program that watches the disks of a company's laptops and has a new one sent before the old one fails. It is sometimes wrong, in two ways, and a stricter rule only trades one for the "
              "other. The numbers here are invented.",
        standard="SupportAssist for Business PCs watches disks and batteries and warns before they fail, so that a part can be exchanged on a day that suits. Dell itself says that a warning is a risk and no "
                 "guarantee. Wherever the line is drawn, some disks die without a warning and some healthy ones are exchanged. The figures for laptops here are invented; Dell publishes none.",
        technical="Fleet agent with weekly scans, telemetry to Dell every 24 hours, predictive alerts for HDD, SSD and battery under ProSupport plans, managed in TechDirect. Shown as a threshold on a risk "
                  "score with illustrative counts.",
        expert="Predictive alerts for HDD, SSD, battery. Threshold moves misses against false positives. Counts invented."),
    stats=[Stat(label="Warns before a failure of", value="Hard drives, solid state drives, batteries"), Stat(label="Looks", value="once a week, unless you change it"), Stat(label="Reports to Dell", value="every 24 hours"),
           Stat(label="Needs", value="a ProSupport plan for warnings"), Stat(label="Run from", value="TechDirect"), Stat(label="Right and wrong warnings", value="Dell gives no figures; these are invented")],
)
