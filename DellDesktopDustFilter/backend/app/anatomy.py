"""Three computers in three rooms, each with a calendar above and a mat below, and no line between the two."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import BARE, FACTS, OFFICES, WORKSHOP
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_CALENDAR = dict(novice="A count of days inside the computer, drawn as a calendar. Somebody chooses a number between 15 and 180 in the menu that opens before Windows starts. When the days are over, the message is due. It has no idea what the mat looks like, and no idea "
                        "whether there is one.",
                 standard="Dust Filter Maintenance in the BIOS: a number of days from 15 to 180, or off. It counts days and measures nothing.",
                 expert="BIOS day counter, 15 to 180 or disabled.")
_SCREEN = dict(novice="What the computer says when it starts: the dust filter is due. It appears only then, before Windows, and not while somebody is working.",
               standard="The message before Windows starts. It appears only at a restart. The reading counts how often it came in 90 days.",
               expert="Preboot alert, at POST only.")
_FAN = dict(novice="The fan inside draws in the air that keeps the computer cool. The thinner the arrow, the less air comes through the mat.",
            standard="The fan that cools the computer. All of its air comes through the filter. The thickness of the arrow shows how much.",
            expert="Chassis fan, intake through the filter.")
_MAT = dict(
    workshop=dict(novice="A mat of fine mesh, clipped onto the front from outside. In the workshop it is full of sawdust after 45 days in this story. It is cleaned with a brush or a gentle vacuum cleaner.",
                  standard="The dust filter on a computer in the workshop, clipped onto the front. Here it is full after 45 days, which is an assumption.",
                  expert="Front mesh filter, 45 days to full, assumed."),
    office=dict(novice="The same mat in an office. There is little dust, and it takes a year until it is full.",
                standard="The dust filter on a computer in an office. Here it takes a year to fill, which is an assumption too.",
                expert="Front mesh filter, 365 days to full, assumed."),
    bare=dict(novice="Here there is nothing. This computer was sold without a mat, as many are. Its owner may look for it for quite a while.",
              standard="An empty place. This computer never had a dust filter.",
              expert="No filter fitted."))
_ROOM = dict(
    workshop=("In the workshop", WORKSHOP, dict(novice="A computer between a saw and a sander, in a room where everything is covered with fine dust.", standard="A computer in a dusty workshop. It stands for 20.", expert="Heavy dust, 20 units.")),
    office=("In an office", OFFICES, dict(novice="A computer in an ordinary clean office.", standard="A computer in an ordinary office. It stands for 60.", expert="Light dust, 60 units.")),
    bare=("Without a filter", BARE, dict(novice="A computer in some room or other. It has no mat on its front, and it has the same menu as the others.", standard="A computer without a dust filter. Its BIOS has the reminder all the same. It stands for 20.",
                                       expert="No filter, same BIOS option, 20 units.")))
_ALL = dict(
    workshop=dict(novice="One square for each of the 20 computers in the workshop. Orange means that the mat got full before anybody cleaned it.", standard="The 20 computers in the workshop. Orange: the filter got full before anybody cleaned it. Green: it didn't.",
                  expert="Workshop units by filter state."),
    office=dict(novice="One square for each of the 60 computers in the offices. Green means that the mat never got full.", standard="The 60 computers in the offices, with the same colors.", expert="Office units by filter state."),
    bare=dict(novice="One square for each of the 20 computers that have no mat. There is nothing to get full here.", standard="The 20 computers without a filter.", expert="Units without a filter."))


def _room(room: str, x: float) -> list[IdeaRegion]:
    label, size, desc = _ROOM[room]
    return [
        _r(room, "room", label, (x, 2, 27, 54), desc),
        _r(f"{room}-calendar", "calendar", "Calendar", (x + 1.2, 6, 10.3, 13), _CALENDAR, parent=room),
        _r(f"{room}-screen", "message", "Message", (x + 15.5, 6, 10.3, 13), _SCREEN, parent=room),
        _r(f"{room}-mat", "mat", "Dust filter", (x + 1.2, 23, 10.3, 14), _MAT[room], parent=room, gauge="up"),
        _r(f"{room}-fan", "blower", "Air to the fan", (x + 15.5, 23, 10.3, 14), _FAN, parent=room),
        _r(f"{room}-all", "count", f"All {size} of them", (x + 1.2, 41, 24.6, 13.8), _ALL[room], parent=room, grid=[20, 3] if size == OFFICES else [10, 2]),
    ]


REGIONS = [
    *[r for i, room in enumerate(_ROOM) for r in _room(room, 2 + 28.7 * i)],
    _r("counter", "tally", "Messages by day 90", (89, 2, 9, 54), dict(
        novice="A count, not a part. It adds up all the messages on all 100 computers in the first 90 days. The more there are, the fewer are read.",
        standard="Drawn here, not a part: all reminders on all 100 computers in 90 days. A full bar is 300.",
        expert="Fleet alert count over 90 days, scale 0 to 300."), gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="desktop-dust-filter", name="Dell desktop dust filter", tagline="A mesh mat on the front of a desktop, and a reminder that counts days",
    height=58, left_caption="Much dust", right_caption="No filter, and the count of all messages",
    kind_labels={"room": "computers in three rooms", "calendar": "the count of days", "message": "the message at the start", "mat": "the dust filter", "blower": "the fan", "count": "a count, not a part", "tally": "all messages together"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="For a desktop computer in a dusty room there is a mat of fine mesh that is clipped onto the front. It keeps the dust off the fan. When it is full it lets too little air through, so it has to be cleaned. The computer can remind you of that, and one would "
               "think that it notices the dust. It doesn't. It counts days, as many as you have chosen. So a computer in a workshop and one in a clean office get the message on the same day, and so does one that never had a mat. The reminder is useful only if "
               "a person has looked at the room first and chosen the number for it.",
        plain="A mat on the front of a computer catches dust and has to be cleaned. The computer can remind you, but it only counts days. It doesn't know how dusty the mat is, or whether there is one. Somebody who knows the room has to choose the number.",
        standard="Some Dell desktops can be fitted with a dust filter on the front, and their BIOS can remind you to clean it every 15 to 180 days. It is off as delivered. The reminder counts days and measures neither dust nor air, and it appears on computers without "
                 "a filter too. It shows only when the computer restarts. Chosen by somebody who knows the room, it works.",
        technical="Dust Filter Maintenance is a BIOS option with seven intervals from 15 to 180 days, disabled by default. The alert is shown preboot, at a restart only. There is no sensor for the filter or for airflow, so the interval has to come from the site. "
                  "Set it per room and leave it off where no filter is fitted.",
        expert="A preboot day counter, 15 to 180 days, off by default, no sensing. Set per site, and only with regular reboots."),
    stats=[Stat(label="Can be set to", value="15, 30, 60, 90, 120, 150 or 180 days"), Stat(label="As delivered", value="off"), Stat(label="Appears", value="only when the computer restarts"), Stat(label="Measures", value="nothing"),
           Stat(label="Cleaning", value="a brush or a gentle vacuum cleaner"), Stat(label="In this story", value="100 computers, 90 days")],
)
