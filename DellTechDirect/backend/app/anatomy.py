"""Three roads from a broken laptop to the part that cures it, and the road back for the wrong part."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("faults", "laptops", "100 faults in a month", (2, 2, 22, 31), dict(
        novice="A square is one broken laptop. Green ones are cured by the first part that comes. Orange ones got the wrong part and need another. Blue ones can't go by form at all.",
        standard="The month's faults, one to a cell. Green: cured by the first part. Orange: back for a second one. Blue: not covered by the form.", expert="100 incidents. Green first-time fix, orange repeat, blue ineligible."), grid=[10, 10]),
    _r("ring-up", "phone", "Ring up", (30, 2, 13, 9), dict(
        novice="The call to Dell. You say which laptop it is, by the number on its underside.", standard="The start of a call: the laptop's service tag, and whether it is in warranty.", expert="Entitlement check by phone.")),
    _r("questions", "phone", "Questions", (47, 2, 13, 9), dict(
        novice="Dell's helper asks what the laptop does and what it does not do. It feels slow when you know the answer. It is the place where wrong guesses are found.",
        standard="Dell's agent asks what is wrong. This is where a wrong guess is noticed.", expert="Scripted diagnosis; filters misdiagnoses.")),
    _r("try-this", "phone", "Try this first", (64, 2, 13, 9), dict(
        novice="Before a part is sent you have to try something: start again, unplug, press three keys.", standard="A few things to try while on the call. Sometimes the fault is gone afterwards and no part is needed.", expert="Guided troubleshooting.")),
    _r("course", "form", "Free course", (30, 13, 13, 9), dict(
        novice="A lesson on the web with a test at the end. It has to be passed once, before the first order. It is the only gate on this road.", standard="Dell's free training. A technician has to pass it before the first order.",
        expert="Certification, once per technician.")),
    _r("form", "form", "The form in TechDirect", (47, 13, 30, 9), dict(
        novice="A page on Dell's website. You enter the laptop's number, what is wrong and which part you want. Dell believes you.", standard="The request itself, up to three minutes. It names the laptop and the part, and Dell does not question the choice.",
        expert="Self-dispatch request, up to 3 min.")),
    _r("program", "form", "A program that orders by itself", (30, 24, 47, 9), dict(
        novice="Some companies let a computer program watch their laptops and order parts with no person in between. It is as clever as the rule that somebody gave it.",
        standard="TechDirect has interfaces for programs, so that a company's own software can check a warranty, open a case or order a part.", expert="TechDirect APIs: warranty, support case, dispatch.")),
    _r("van", "van", "The van with the part", (83, 2, 15, 31), dict(
        novice="The part arrives, whichever road the order took. The van brings what was ordered and doesn't know whether it was right.",
        standard="All three roads end here. The reading says how many of the hundred parts were the wrong ones.", expert="Part delivery, with count of wrong parts.")),
    _r("second-part", "back", "The way back, for a wrong part", (2, 38, 96, 8), dict(
        novice="If the part does not cure the laptop, everything begins again: look, order, wait. Meanwhile somebody has no laptop.",
        standard="A wrong part means a second order and at least one more day of waiting for the person whose laptop it is.", expert="Repeat dispatch loop, at least a day.")),
    _r("hours", "tally", "Hours the help desk spends on ordering", (2, 49, 96, 8), dict(
        novice="A tally, not a part of TechDirect. It adds the minutes of every call and every form in the month.",
        standard="A tally drawn here: 27 minutes for a call and 3 for a form. The full bar is 45 hours.", expert="27 min × calls + 3 min × forms. Full scale 45 h."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="techdirect", name="Dell TechDirect", tagline="A website where a company's own technicians order spare parts from Dell",
    height=59, left_caption="Broken", right_caption="The part is there",
    kind_labels={"laptops": "broken laptops", "phone": "the road by telephone", "form": "the road without questions", "van": "delivery", "back": "the way back", "tally": "a tally, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="TechDirect is a website from Dell for companies that repair their own computers. When a laptop breaks, the company needs a part. It can ring Dell and answer questions for about half an hour. Or somebody who has "
               "passed a free course can fill in a form in three minutes, and the part is sent. The form is so quick because nobody checks. If you know what is broken, that saves a lot of time. If you only guess, "
               "the wrong part comes, and the laptop stays broken for at least another day.",
        plain="A website where a company's technicians order parts from Dell without ringing up. It takes three minutes and not 27, because nobody asks whether you are right. So use it for the faults you know, and ring up for the "
              "strange ones.",
        standard="In TechDirect trained technicians order parts under warranty by form. Dell puts the form at up to three minutes and a call at 27 on average. The call's questions catch wrong guesses, and the form's do not. For "
                 "a hundred faults a month the form saves up to 40 hours, and it pays to keep the telephone for the ones nobody has seen before.",
        technical="TechDirect self-dispatch: certified technicians request in-warranty parts by form or API. Up to 3 min against a mean of 27 min by phone. Dell does no diagnosis, so the repeat rate follows the desk's own accuracy. Most client and "
                  "PowerEdge products are eligible, most storage is not.",
        expert="Self-dispatch trades Dell's triage for 24 min per case. Route known faults by form, unknown by phone. No storage."),
    stats=[Stat(label="By form", value="Up to 3 minutes"), Stat(label="By telephone", value="27 minutes on average"), Stat(label="Before the first order", value="A free course"), Stat(label="Covered", value="Most laptops, desktops and servers"),
           Stat(label="Left out", value="Most storage"), Stat(label="In the example", value="100 faults a month, 80 seen before")],
)
