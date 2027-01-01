"""The service drawn as a funnel lying on its side: messages on the left, tickets on the right.

Yellow, blue and green stand for the three real troubles everywhere on the map.
The rule hangs under the second fold. The strip of real troubles is drawn for the
reader; the service has no such thing.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .engine import SQUARE
from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("source-1", "source", "Cloud monitor", (2, 2, 11, 10), dict(
        novice="A program that watches the computers a company rents in somebody else's hall. It reports what it finds and doesn't know what the other tools say.",
        standard="A monitoring tool of the cloud provider, CloudWatch in the makers' example.",
        expert="CloudWatch.")),
    _r("source-2", "source", "Own scripts", (2, 14, 11, 10), dict(
        novice="Small programs that the company's own people wrote over the years. Each repeats its complaint every few seconds until somebody helps.",
        standard="Home-made checks, the second source in the makers' example.",
        expert="Home-grown monitoring.")),
    _r("source-3", "source", "Sensu", (2, 26, 11, 10), dict(
        novice="A bought program that watches the company's own computers.",
        standard="Sensu, a monitoring tool, the third source in the makers' example.",
        expert="Sensu.")),
    _r("messages", "event", "Messages", (18, 2, 20, 34), dict(
        novice=f"Everything the three tools said that night. Each small square stands for {SQUARE} messages, and its colour shows which of the three troubles they are about.",
        standard=f"The raw events. One square is {SQUARE} messages, coloured by the trouble that caused them.",
        expert=f"Raw events, {SQUARE} per cell, coloured by root cause."), grid=[20, 17]),
    _r("gate-1", "gate", "First fold: the same", (43, 8, 11, 20), dict(
        novice="Here the service asks whether it has heard exactly this before: the same tool, the same part, the same complaint. If so, it only counts one more.",
        standard="Puts messages together when source, class and check match completely, and counts them. The makers call it deduplication.",
        expert="Deduplication on dedupe_key: source, class, check, and service if present.")),
    _r("alerts", "alert", "Alerts", (59, 2, 13, 34), dict(
        novice="What is left after the first fold, one square for each different complaint. Every message can still be found inside one of them.",
        standard="One square for each alert. An alert carries a counter and keeps its messages.",
        expert="Deduplicated alerts, one per cell."), grid=[5, 6]),
    _r("gate-2", "gate", "Second fold: alike", (76, 8, 8, 20), dict(
        novice="Here the service can only guess. It puts alerts together that look alike and come close together, because such alerts often have one cause.",
        standard="Puts alerts together when they fit the rule below. The makers call it correlation.",
        expert="Correlation engine, driven by the definition below.")),
    *[_r(f"ticket-{i + 1}", "ticket", f"Ticket {i + 1}", (88, 2 + 8.75 * i, 10, 7.75), dict(
        novice=f"The {word} thing that somebody has to open and deal with. When it is closed, everything inside it counts as mended.",
        standard=f"The {word} incident of the night. Closing it closes every alert in it.",
        expert=f"Incident {i + 1}.")) for i, word in enumerate(("first", "second", "third", "fourth"))],
    _r("troubles", "truth", "What is really wrong that night", (2, 41, 36, 13), dict(
        novice="Not a part of the service. It is drawn here so that you can compare: three things are broken, and each has its colour. The service has no way to look at this strip.",
        standard="Drawn here, not a part: the three real troubles. Yellow is the sign-in, blue the shop, green the mail. The rule can't read it.",
        expert="Ground truth for the reader. Not visible to the engine."), grid=[3, 1]),
    _r("rule", "rule", "The rule that somebody wrote", (43, 41, 41, 13), dict(
        novice="A few settings that a person chose. They say what counts as alike and how close together is close enough. The service follows them exactly.",
        standard="The rule for the second fold: which fields are compared, how alike they must be, and for how long alerts can join.",
        expert="Correlation definition: fields, similarity thresholds, time window.")),
    _r("rule-region", "setting", "Region", (45, 45, 11.5, 7.5), dict(
        novice="How much alike the names of two places must be. At 75 percent, a missing hyphen does no harm.",
        standard="How alike two region names must be. 75% forgives a spelling without its hyphen.",
        expert="Region similarity threshold."), parent="rule", gauge="right"),
    _r("rule-service", "setting", "Service", (58, 45, 11.5, 7.5), dict(
        novice="Whether two alerts must be about the same service, such as the shop or the mail.",
        standard="Whether both alerts must name the same service.",
        expert="Service match, 100% or off."), parent="rule"),
    _r("rule-window", "setting", "Joins within", (71, 45, 11.5, 7.5), dict(
        novice="How long a ticket stays open for more alerts to join. An alert late in that time makes it a little longer.",
        standard="The time in which alerts can join a ticket. One in its second half prolongs it by half its length, up to 24 hours.",
        expert="Correlation window, 65 minutes by default, auto-extended to 24 h."), parent="rule"),
    _r("on-duty", "person", "For one person to open", (87, 41, 11, 13), dict(
        novice="One person looks after everything at night. The number is how many things they have to open.",
        standard="The person on duty and the number of things they have to open. This is the figure in the ledger.",
        expert="On-call load: items to open.")),
]

ANATOMY = IdeaAnatomy(
    id="aiops-incidents", name="Dell AIOps Incident Management", tagline="A service that folds many warnings about computers into few tickets",
    height=56, left_caption="What the tools say", right_caption="What a person has to do",
    kind_labels={"source": "watching tools", "event": "messages", "gate": "folds", "alert": "alerts", "ticket": "tickets", "truth": "the truth, for the reader", "rule": "the rule",
                 "setting": "settings of the rule", "person": "the person on duty"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Large companies have programs that watch their computers. When something important breaks, everything that needs it breaks too, and all the programs complain at once and keep on complaining. One trouble can bring hundreds of messages. This service reads "
               "them all and puts together what belongs together, so that a person gets a few tickets. What belongs together is decided by a rule that somebody wrote. If the rule is too strict, one trouble makes two tickets. If it is too loose, two troubles hide in one, and that "
               "is worse.",
        plain="A service that reads the warnings of many watching programs and folds them into a few tickets. A rule decides what goes together. A rule that is too loose puts two troubles into one ticket, and one of them can be forgotten.",
        standard="Dell AIOps Incident Management, which was Moogsoft, folds messages twice. The same message from the same source becomes one alert with a counter. Alerts that are alike and close in time become one incident. In the makers' example 1,700 messages become 29 "
                 "alerts and 3 incidents. The rule for the second fold is written by people. Too strict, it makes double work. Too loose, it hides one trouble behind another, and the number of tickets looks better than ever.",
        technical="Deduplication on source, class and check, then correlation on field similarity within an auto-extending window, 65 minutes by default. 1,700 events, 29 alerts, 3 incidents. Over-correlation is the dangerous error: fewer incidents than causes, and one closed unresolved.",
        expert="Event deduplication and correlation, formerly Moogsoft. Tune against labelled nights, not against incident count."),
    stats=[Stat(label="Makers' example", value="1,700 to 29 to 3"), Stat(label="Same message", value="source, class and check match"), Stat(label="Region in the example", value="75% alike"),
           Stat(label="Alerts can join for", value="65 minutes, prolonged up to 24 hours"), Stat(label="Sold", value="by the year, paid in advance"), Stat(label="Price", value="not published")],
)
