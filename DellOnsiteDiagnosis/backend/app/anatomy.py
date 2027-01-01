"""Two ways to a repaired server side by side, and below them how ten faults ended."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_TOP, _LOW, _H = 6, 21.5, 11.5
_PHONE, _SERVICE = (3.4, 18.6, 34.8), (53.4, 68.6, 84.8)
_W = 11.8

REGIONS = [
    _r("phone", "way", "First ask by telephone, then send", (2, 2, 46, 33), dict(
        novice="The usual way. Somebody on the spot helps to find the fault by telephone. Only then does a technician set off, with the right part if all went well.",
        standard="The ordinary repair contract: the fault is found by telephone, and then a technician comes with the part.",
        expert="ProSupport default: remote triage, then dispatch.")),
    _r("person", "person", "Your own person", (_PHONE[0], _TOP, _W, _H), dict(
        novice="Somebody who works there and kneels in front of the server with a telephone at their ear.",
        standard="The customer's own person, who does by hand what the voice on the telephone asks for.",
        expert="Customer's hands on site."), parent="phone"),
    _r("voice", "dell", "Dell on the telephone", (_PHONE[1], _TOP, _W, _H), dict(
        novice="A voice at Dell that asks questions and finds out bit by bit what is broken.",
        standard="Dell's support, which narrows the fault down with the person's help.",
        expert="Remote support engineer."), parent="phone"),
    _r("phone-part", "part", "The broken part is", (_PHONE[2], _TOP, _W, _LOW + _H - _TOP), dict(
        novice="What the telephone call is for: to know which part is broken before anybody gets into a van.",
        standard="The result of the call. With an expert on the spot it is known, otherwise it is partly a guess.",
        expert="Part identified before dispatch."), parent="phone"),
    _r("phone-visit", "van", "Visit with a part", (_PHONE[1], _LOW, _W, _H), dict(
        novice="The technician comes and has the part along.",
        standard="A technician's visit with the part. If it was the wrong one, there is another.",
        expert="Onsite dispatch with part."), parent="phone"),
    _r("phone-server", "machine", "The server", (_PHONE[0], _LOW, _W, _H), dict(
        novice="The broken server, repaired the usual way.",
        standard="The customer's server on the usual way.",
        expert="Asset, remote triage path."), parent="phone"),
    _r("service", "way", "Onsite Diagnosis: first look, then order", (52, 2, 46, 33), dict(
        novice="The way this page is about. A technician comes to look before anybody knows what is broken.",
        standard="Dell's Onsite Diagnosis, an addition to a ProSupport contract. The fault is found on the spot.",
        expert="Onsite triage add-on.")),
    _r("nobody", "person", "Your own person", (_SERVICE[0], _TOP, _W, _H), dict(
        novice="Somebody has to ring up and open the door. More isn't asked of them, and they needn't know what a server is.",
        standard="The customer's person rings up and lets the technician in. That is taken to be a quarter of an hour.",
        expert="Site contact only."), parent="service"),
    _r("first-visit", "van", "First visit, to look", (_SERVICE[1], _TOP, _W, _H), dict(
        novice="A technician comes with tools and no part, and finds out what is broken, with help from Dell on the telephone.",
        standard="The first visit: within four hours on the same business day, or on the next one, depending on what was bought. The technician looks for the fault together with Dell's support.",
        expert="Same-day 4 h or NBD, business hours. Diagnosis only."), parent="service"),
    _r("service-part", "part", "The broken part is", (_SERVICE[2], _TOP, _W, _LOW + _H - _TOP), dict(
        novice="Only now is it known which part is needed. It is ordered and has to be sent.",
        standard="Found on the first visit and ordered then. It is free only with a contract for repairs on the spot.",
        expert="Part dispatched after onsite diagnosis."), parent="service"),
    _r("second-visit", "van", "Second visit", (_SERVICE[1], _LOW, _W, _H), dict(
        novice="The technician comes again and has the part along this time.",
        standard="The second visit, under the ordinary repair contract, whenever a part was needed.",
        expert="Return visit under the base contract."), parent="service"),
    _r("service-server", "machine", "The server", (_SERVICE[0], _LOW, _W, _H), dict(
        novice="The broken server, repaired the other way.",
        standard="The customer's server on the way with Onsite Diagnosis.",
        expert="Asset, onsite triage path."), parent="service"),
    _r("place", "place", "The server stands in", (2, 39, 20, 16), dict(
        novice="Where the server is. At head office there is somebody who knows it. In the branch it stands under the stairs, and nobody does.",
        standard="The place decides who would hold the telephone: an expert at head office, a shop assistant in a branch.",
        expert="Site type, hence local skill.")),
    _r("faults", "count", "Ten faults in a year", (26, 39, 44, 16), dict(
        novice="Drawn here and not a part of anything. Each square is one fault. Green took one visit or none, blue took two, orange was never put right.",
        standard="A count. Green is one visit at most, blue is two, orange stays open.",
        expert="Outcome per incident: ≤ 1 visit, 2 visits, open."), grid=[10, 1]),
    _r("hours", "count", "Hours of your own people", (74, 39, 24, 16), dict(
        novice="How many hours in the year your own people spent on the server, not counting the technician. The bar is full at 40.",
        standard="The customer's own working hours for all ten faults. Full is 40.",
        expert="Customer labor, 40 h full scale."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="onsite-diagnosis", name="Dell Onsite Diagnosis", tagline="A service that sends somebody to find the fault in a server",
    height=57, left_caption="By telephone", right_caption="With Onsite Diagnosis",
    kind_labels={"way": "the two ways", "person": "your own people", "dell": "Dell at the other end", "part": "the part", "van": "a technician's visit", "machine": "the server", "place": "the place", "count": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="If a server breaks down, somebody usually has to stand beside it with a telephone and try things out until it is clear which part is broken. Then a technician comes with that part. In a small branch there is often nobody who can do that. Dell's Onsite Diagnosis "
               "sends a technician right away, who does the looking. Your people are spared the hours. But the technician comes without the part, since nobody knows yet which one is needed, and so usually has to come twice.",
        plain="With this service a technician comes to find out what is wrong with a server, so nobody on the spot has to. The part is ordered after that, and a second visit brings it. That suits places where nobody knows servers.",
        standard="Onsite Diagnosis is an addition to a ProSupport contract. In place of troubleshooting by telephone, a technician comes and finds the fault. If a part is needed, it is ordered and a second visit follows. In the example it saves a branch 37.5 hours a year and "
                 "puts two more faults right. At head office, where an expert is on the spot, the same service saves time and makes six more faults take two visits.",
        technical="Add-on to ProSupport: onsite troubleshooting by a technician together with remote support, same business day within four hours or next business day. Parts are dispatched after diagnosis, with a second visit under the base contract. Within 100 road miles of a service location. Dell can refuse overuse.",
        expert="Onsite triage in place of remote triage. Saves customer labor, adds a return visit for every part fault. Pays where local skill is missing."),
    stats=[Stat(label="Sold as", value="an addition to ProSupport"), Stat(label="First visit", value="4 hours on the same business day, or the next"), Stat(label="If a part is needed", value="it is ordered, second visit"),
           Stat(label="Distance", value="100 miles by road from a Dell location"), Stat(label="Parts", value="free only with an onsite repair contract"), Stat(label="Price", value="not published")],
)
