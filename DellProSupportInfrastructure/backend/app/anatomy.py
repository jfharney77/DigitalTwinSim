"""A repair as a road from left to right, with a gate in the middle, and the night under it as three bars."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("server", "machine", "The server", (2, 2, 13, 12), dict(
        novice="The computer that stops at ten in the evening. Until it works again, whatever runs on it is missing.", standard="The machine under contract. It fails at 22:00 on every night of this page.", expert="Covered asset, fails 22:00.")),
    _r("noticing", "before", "Somebody notices", (20, 2, 13, 12), dict(
        novice="The time until a person sees that something is wrong. At night that can be long. No contract with Dell can shorten it.", standard="Time to notice, one hour in the first night. It belongs to the customer alone.", expert="Detection delay, customer side.")),
    _r("telephone", "before", "On the telephone", (38, 2, 13, 12), dict(
        novice="Someone from the company and someone from Dell look for the fault together. It goes faster if Dell already has the technical details of the machine.", standard="The search for the fault, by telephone. Its length depends on what Dell knows when it begins.", expert="Remote troubleshooting and isolation.")),
    _r("gate", "gate", "Fault found", (56, 2, 8, 12), dict(
        novice="Think of a gate across the road. It opens when both sides know what is broken. The four hours are counted from here.", standard="Drawn as a gate. The contract counts from \"completion of troubleshooting and isolating the issue\".", expert="SLA start event: isolation complete.")),
    _r("van", "after", "The van", (69, 2, 12, 12), dict(
        novice="A technician on the way to you. This is the part that the contract gives a number for. The number has the word \"typically\" in front of it.", standard="The technician's way to the door: four hours, typically, or the next business day, depending on the contract.",
        expert="Onsite response, 4 h or NBD, 'typically'.")),
    _r("fitting", "after", "Putting it in", (86, 2, 12, 12), dict(
        novice="The technician changes the broken part and starts the server.", standard="The repair itself, an hour in this example. The contract gives no time for it.", expert="Replacement and restart, 60 min assumed.")),
    _r("gateway", "helper", "Gateway: tells Dell by itself", (2, 19, 31, 8.5), dict(
        novice="A program from Dell that runs in the company's own network. When a machine is ill, it tells Dell and sends the technical details along, even at night.",
        standard="Dell's secure connect gateway. With it a machine can open its own case, and its logs go along. It comes with the contract and has to be set up and looked after by the customer.", expert="SCG: automatic case creation and log upload.")),
    _r("early-road", "helper", "The road round the gate", (38, 19, 26, 8.5), dict(
        novice="A second road for the van, only in the dearest contract. The van leaves while the telephone call is still going on.", standard="ProSupport Plus can send an engineer in parallel with the call, for the most serious failures and when Dell thinks it necessary.", expert="Rapid Dispatch, ProSupport Plus, severity 1.")),
    _r("part", "after", "The part", (86, 19, 12, 8.5), dict(
        novice="The new piece that is put in. It travels on its own and can come from somewhere else than the technician.", standard="The replacement part. Depots nearby stock what Dell counts as essential, and the rest can come overnight.", expert="Parts logistics, separate from labour.")),
    _r("limit", "rule", "Dell nearby?", (69, 19, 12, 8.5), dict(
        novice="Four hours can only be bought if Dell has a depot nearby: at most 160 kilometres by road, and in the same country.", standard="Four-hour service is sold only within 160 km by road of a Dell service location in the same country, or 150 km in Europe, the Middle East and Africa.",
        expert="4-hour zone: 160 km drivable, 150 km EMEA.")),
    _r("night-strip", "record", "What the night was spent on, from 22:00 to 10:00, half an hour to a cell", (2, 31.5, 96, 9.5), dict(
        novice="The night as a bar. Yellow means that people are finding out what is wrong. Blue means waiting for the van and fitting the part. Green means that the server works again.",
        standard="Twelve hours in half hours. Yellow is finding out, blue is waiting and fitting, green is working again.", expert="Timeline: yellow detection and isolation, blue response and repair, green up."), grid=[24, 1]),
    _r("contract-strip", "record", "What the contract promises, on its own clock", (2, 42, 96, 8.5), dict(
        novice="The same bar, with only the promised time on it, in blue. See where it begins.", standard="The contract's four hours, on the same scale as the bar above. They begin where its yellow part ends.", expert="SLA window on the same axis."), grid=[24, 1]),
    _r("hope-strip", "record", "The four hours as the manager counted them", (2, 51.5, 96, 8.5), dict(
        novice="What the manager thought at ten in the evening. It never happens on this page, and it is here so that you can compare.", standard="Four hours from the moment the server stopped. Nobody promised that.", expert="Naive reading: SLA from failure."), grid=[24, 1]),
]

ANATOMY = IdeaAnatomy(
    id="prosupport-infra", name="ProSupport for Infrastructure", tagline="Dell's repair and support contract for servers, storage and network gear",
    height=60, left_caption="22:00, the server stops", right_caption="10:00, people come to work",
    kind_labels={"machine": "the server", "before": "before the fault is found", "gate": "where the four hours begin", "after": "after the fault is found", "helper": "ways to save time", "rule": "a condition", "record": "the night, drawn here"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is not a machine but a contract. A company pays Dell, and when one of its servers breaks, somebody comes and repairs it. One version says that this person comes within four hours. What people often miss is where the counting starts: not when the server stops and not when somebody rings, but when it is "
               "known what is broken. Finding that out takes time, and no contract gives a number for it. That is the part a company can make shorter by itself.",
        plain="A repair contract for a company's servers. It can promise a technician within four hours, counted from the moment the fault has been found by telephone. Noticing the failure and finding the fault come before that. A server that reports itself makes this part shorter.",
        standard="ProSupport for Infrastructure covers servers, storage and network gear, with help by telephone at any hour and a technician on site within four hours or on the next business day. The four hours are counted from the end of the search for the fault. In the example that makes eight and a half hours in the "
                 "dark on a contract for four. A server that opens its own case saves two and a half of them.",
        technical="Onsite response 4 h, 24x7 including holidays, or NBD, after completed isolation. 4 h only within 160 km by road (150 km EMEA). SCG can open cases and attach logs. ProSupport Plus adds dispatch in parallel for severity 1 and a 6-hour repair figure within 80 km.",
        expert="SLA starts at isolation, not failure. MTTR = detect + isolate + 4 h + fit. SCG cuts the first two, Rapid Dispatch overlaps them. Response, not restoration."),
    stats=[Stat(label="What it is", value="A contract, version 17, July 2026"), Stat(label="Four hours begin", value="When the fault has been found"), Stat(label="Four hours are sold", value="Within 160 km by road of a Dell location"), Stat(label="Cheaper choice", value="Next business day"),
           Stat(label="Dearer choice", value="ProSupport Plus"), Stat(label="In the example", value="8.5 hours dark, or 6 if the server reports itself")],
)
