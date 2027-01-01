"""The retainer drawn as a glass of 120 hours with three ways out, and a company that has no glass.

A service has no housing, so nothing here is a machine.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("glass", "account", "120 hours, one a square", (2, 2, 27, 50), dict(
        novice="The hours that the company has bought, one square for each. Yellow ones are still there. Blue ones were used on the attack and green ones on advice. Orange ones have run out.",
        standard="The hours in the contract. Yellow is still there, blue went into the attack, green into advice, orange has lapsed.",
        expert="Prepaid hours. Yellow open, blue IR, green advisory, orange forfeited."), grid=[10, 12]),
    _r("attack", "use", "The attack", (36, 2, 19, 14), dict(
        novice="The day the hours were bought for. Every hour that Dell's people work on it leaves the glass, always in blocks of four.",
        standard="Work on the incident. From afar it is counted in blocks of at least four hours, on the spot in blocks of forty and for an extra fee.",
        expert="Incident response: 4 h minimum increments remote, 40 h on site plus fees.")),
    _r("advice", "use", "Tests and advice", (36, 20, 19, 14), dict(
        novice="The other good use. Dell's people can look for weak places and test whether the copies of the data can really be read back.",
        standard="Hours that no attack needed may go into planning, readiness and closing gaps. Somebody has to ask for it before the year ends.",
        expert="IR advisory: planning, readiness, gap closure, from the unused balance.")),
    _r("drain", "use", "Lapsed", (36, 38, 19, 14), dict(
        novice="Where the hours go that nobody used within the year. Nothing comes back from here.",
        standard="Hours left when the twelve months are over. They are not refunded and not carried over.", expert="Forfeited at term end.")),
    _r("helper", "readiness", "First helper at work", (62, 2, 16, 14), dict(
        novice="How long it takes from the call until somebody who knows this trouble is at work. By Dell's own targets it is a meeting after two hours and a helper six hours after that.",
        standard="2 hours to the first meeting and 6 more to work from afar. These are averages that Dell aims for, and there is no penalty for missing them.",
        expert="Objectives: 2 h react, 6 h remote after the initiation meeting. No SLA.")),
    _r("plan", "readiness", "Plan from the first week", (62, 20, 16, 14), dict(
        novice="A folder with the answers that nobody can find in a panic: whom to call, what to save first, where the copies are.",
        standard="The report from the first week, on plans, backups and the network. Its hours are counted apart from those in the glass.",
        expert="Upfront readiness assessment, at most 40 h, separate from the tier.")),
    _r("calendar", "months", "Twelve months", (62, 38, 36, 14), dict(
        novice="The hours are good for one year. Each yellow leaf is a month that is still to come. When the last one has gone, so have the hours.",
        standard="The term: twelve months from the purchase. Yellow leaves are the present month and those still to come.", expert="12-month term from purchase."), grid=[12, 1]),
    _r("other-company", "neighbour", "No contract", (83, 2, 15, 32), dict(
        novice="A company next door that didn't buy anything. It is here for comparison and isn't part of the service.", standard="A second company without a contract, drawn for comparison.",
        expert="Control case without a retainer.")),
    _r("other-clock", "neighbour", "First helper", (84.2, 6, 12.6, 13), dict(
        novice="How long the neighbour waits for help. Another team that does this work says hours to days. Nobody can say it exactly in advance, and that is part of the trouble.",
        standard="\"Hours to days\", by the word of another incident team that sells such contracts too.", expert="On demand: variable, hours to days (vendor claim)."), parent="other-company"),
    _r("other-paper", "neighbour", "Their paper", (84.2, 20.5, 12.6, 12), dict(
        novice="The contract that lies on a desk next door. On the bad morning it has to be found, read, priced and signed first.", standard="An unsigned contract. Price, terms and access all have to be settled during the attack.",
        expert="Unsigned: procurement happens mid-incident."), parent="other-company"),
]

ANATOMY = IdeaAnatomy(
    id="ir-retainer", name="Incident Recovery Retainer", tagline="Hours of an incident team, bought for a year before anything happens",
    height=54, left_caption="What was bought", right_caption="How ready each company is",
    kind_labels={"account": "hours", "use": "where hours go", "readiness": "what was prepared", "months": "the calendar", "neighbour": "a company without a contract"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This isn't a machine. It is a contract for people's time. When criminals break into a company's computers and lock its files, the company needs experts the same day. Finding them, "
               "agreeing a price and signing papers takes long, and nothing gets better meanwhile. With this contract all of that is done months before. The company buys 60, 120 or 240 hours "
               "of help for a year. The other side of it is that hours which are not used within the year are gone.",
        plain="A contract with a team that helps after a break-in into computers. The company buys hours in advance, so that help can start the same day. Hours that are not used within a year are "
              "lost, unless somebody uses them for tests and advice in time.",
        standard="Dell's Incident Recovery Retainer is 60, 120 or 240 hours of an incident team for one year. Dell aims for a first meeting 2 hours after the call and remote work 6 hours after that. "
                 "It starts with a week of planning, counted apart. Hours that no attack needs can go into advice, and what is left after twelve months is neither paid back nor carried over.",
        technical="Prepaid incident response in three sizes with a 12-month term. Targets of 2 h to react and 6 h to remote work are averages without penalties. Remote work is counted in 4 h blocks, "
                  "on-site work in 40 h blocks at extra cost. Unused hours convert to advisory work or lapse.",
        expert="60/120/240 h IR retainer, 12 months. 2 h + 6 h objectives, no SLA, 4 h increments, advisory conversion, no rollover."),
    stats=[Stat(label="Hours", value="60, 120 or 240"), Stat(label="Good for", value="12 months"), Stat(label="First meeting", value="2 hours, on average"),
           Stat(label="First helper from afar", value="6 hours after that"), Stat(label="Counted in", value="blocks of 4 hours"), Stat(label="First week", value="planning, at most 40 hours, apart")],
)
