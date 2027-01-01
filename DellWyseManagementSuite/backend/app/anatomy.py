"""Six layers of settings on the left, four devices to look at in the middle, a thousand on the right.

The layers stand in Dell's order, the whole company at the top. The filled part
of a layer is the share of the devices it speaks about. One cell on the right is
four devices, colored by the layer that decided.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _sheet(i: int, id: str, label: str, desc: dict[str, str]) -> IdeaRegion:
    return _r(id, "layer", label, (2, 2 + 9.2 * i, 36, 7.6), desc, gauge="right")


def _sample(i: float, id: str, label: str, desc: dict[str, str]) -> IdeaRegion:
    return _r(id, "sample", label, (47, i, 18, 10.5), desc)


REGIONS = [
    _sheet(0, "sheet-company", "1. The whole company", dict(
        novice="The top sheet. What is said here holds for every device in the firm, unless somebody nearer to the device says something else. Its color is yellow.",
        standard="Dell calls it the global level policy. It holds for every device about which no other layer speaks.",
        expert="Global level policy, inherited by default.")),
    _sheet(1, "sheet-group", "2. A group of devices", dict(
        novice="The devices of one department, for example the call center. Its color is blue. To change a group is one step, however many devices are in it.",
        standard="The device group level policy. It overrides the company for all devices in the group. Groups can lie inside groups.",
        expert="Device group policy; nested child groups.")),
    _sheet(2, "sheet-device", "3. One device", dict(
        novice="An exception for a single device, made on that device's own page. It is quick to make and easy to forget. Its color is orange.",
        standard="A device exception, made on the page of that one device. A dot on the page marks each setting that overrides one from above.",
        expert="Device exception, set in Device Details, marked as override.")),
    _sheet(3, "sheet-users", "4. A group of people", dict(
        novice="What holds for some people, whichever device they use. In this story nobody uses this sheet, so it stays clear.",
        standard="The user group level policy. It belongs to people and not to devices, and it beats all three layers above it. Not used in this story.",
        expert="User group policy. Unset here.")),
    _sheet(4, "sheet-person", "5. One person", dict(
        novice="An exception for one person. It goes with them to any device they sit down at. Its color is orange as well.",
        standard="A user exception. It follows the person to the device they sign in on, so the devices it covers change from day to day.",
        expert="User exception, roams with the sign-in.")),
    _sheet(5, "sheet-own", "6. What the person has set", dict(
        novice="What someone has chosen on their own screen, as far as they are allowed to. It lies nearest to them. In this story nobody has touched the lock.",
        standard="The user's own personalization, the last layer in Dell's order. Clear in this story.",
        expert="User personalization. Unset here.")),
    _sample(3, "office", "A desk in an office", dict(
        novice="One of many ordinary desks. Nobody has said anything special about it, so it follows the company.",
        standard="A device with no rule of its own. It takes whatever the company says today.",
        expert="Inherits global.")),
    _sample(16, "call-centre", "A desk in the call center", dict(
        novice="One of three hundred desks in the call center. After March it follows its group and no longer the company.",
        standard="A device in the group for the call center. The group speaks nearer to it than the company does.",
        expert="Device group member.")),
    _sample(29, "reception", "The screen at a reception", dict(
        novice="A screen that shows visitors the way. It has an exception of its own: it never locks.",
        standard="One of four screens with a device exception that switches the lock off.",
        expert="Device exception: lock disabled.")),
    _sample(42, "manager", "Where a manager sits", dict(
        novice="Whichever desk a manager is sitting at today. The device has nothing special about it. The person does.",
        standard="The device on which one of the ten managers has signed in. Its rule comes in with the person and leaves with them.",
        expert="Any endpoint with a user-exception holder signed in.")),
    _r("field", "field", "All 1,000 devices", (73, 2, 25, 54), dict(
        novice="Every thin client in the firm, four to a square. A yellow square follows the company, a blue one its group, an orange one an exception.",
        standard="All 1,000 devices, four to a square, colored by the layer that has the last word. Yellow is the company, blue the group, orange an exception.",
        expert="Fleet by deciding level, 4 devices per cell."), grid=[10, 25]),
]

ANATOMY = IdeaAnatomy(
    id="wyse-management-suite", name="Wyse Management Suite", tagline="A program that hands out settings to thin clients",
    height=58, left_caption="Who may say something", right_caption="Who listens to whom",
    kind_labels={"layer": "layers, farthest from the person first", "sample": "a device to look at", "field": "all devices"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A thin client is a small computer that keeps nothing itself and only shows what a server is doing. Everything about it is a setting that somebody else hands out, and this "
               "program does the handing. You can say something once for the whole company. You can say it differently for one department, for one device, or for one person. When two of them "
               "disagree, the one nearest to the person wins. That is handy until the day when a new rule for everyone is needed. It reaches only those who never had a rule of their own, "
               "and the others have to be looked for.",
        plain="A program that tells thousands of small desk computers how to behave. Rules can come from the company, a department, a device or a person, and the nearest one wins. So a new rule "
              "for everyone doesn't reach those who have an old one of their own.",
        standard="Wyse Management Suite hands settings to thin clients in six layers: company, device group, device exception, user group, user exception, and what the person has set. Where "
                 "they differ, the lowest wins. A department can go its own way with one entry. But a new rule at the top is heard only where nothing lies below it, and old "
                 "exceptions stay as they are.",
        technical="Hierarchical policy with six levels, global to user personalization, lowest level first in precedence. Overrides are marked in the console. Device exceptions can be "
                  "removed in bulk by a job.",
        expert="WMS 5.0: global, device group, device exception, user group, user exception, personalization. Lowest wins; global changes don't reach overridden endpoints."),
    stats=[Stat(label="Layers", value="6"), Stat(label="Which one wins", value="the lowest, nearest to the person"), Stat(label="Sign of an override", value="a dot beside the setting"),
           Stat(label="Sending in stages", value="waves, some groups first"), Stat(label="Clearing exceptions", value="a job for whole groups of devices"), Stat(label="Guide read", value="version 5.0")],
)
