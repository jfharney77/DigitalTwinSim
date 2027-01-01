"""The strip of pictures, and the calendar that shows how far back it goes.

One square of the strip is four pictures, because 1,024 of them would be too
small to see. One square of the calendar is an hour, the newest at the bottom
right. The calendar and the fault are drawn here and are not parts.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import CALENDAR_H, FACTS, MAX_PICTURES, PICTURES_PER_SQUARE, SHORTEST_GAP_MIN
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("disks", "disks", "The bank's disks", (2, 2, 18, 22), dict(
        novice="The disks on which the bank keeps its accounts and payments. They are one group, and every picture shows all of them at the same moment.",
        standard="The disks of the mainframe that belong together, inside a PowerMax storage array. One picture always covers the whole group in one instant.",
        expert="A versioned data group on PowerMax. Consistent across all volumes.")),
    _r("strip", "pictures", f"{MAX_PICTURES:,} fields for pictures, {PICTURES_PER_SQUARE} to a square", (26, 2, 72, 22), dict(
        novice="The pictures that are kept. Yellow ones are ordinary, blue ones are locked, dark fields are empty. When all fields are taken, the oldest ordinary picture makes room for the new one.",
        standard=f"Up to {MAX_PICTURES:,} pictures for one group of disks. Yellow is ordinary, blue is locked. The squares are sorted by kind and not by age, and one square is {PICTURES_PER_SQUARE} "
                 "pictures.",
        expert=f"Snapsets, {MAX_PICTURES:,} per VDG at most. Yellow non-secure, blue secure; sorted by kind."), grid=[64, MAX_PICTURES // PICTURES_PER_SQUARE // 64]),
    _r("gap", "setting", "Minutes apart", (2, 29, 18, 7), dict(
        novice="The dial: how many minutes lie between two pictures. A fault can cost at most that much work.",
        standard=f"The cycle. The shortest is {SHORTEST_GAP_MIN} minutes. The gap is also the most work that a fault noticed at once can cost.",
        expert=f"CYCLE_TIME, {SHORTEST_GAP_MIN} min at least. Sets the RPO.")),
    _r("locks", "setting", "Locked for two days", (2, 37, 18, 7), dict(
        novice="Some pictures get a lock. Until its time is up nobody can remove one, neither a thief nor an angry employee.",
        standard="Locked pictures, which Dell calls secure. Nobody can delete them before their time, and a full array doesn't remove them either. Here it is the first one of each hour.",
        expert="Secure snapsets, time to live 2 days. Not terminable early, not failed at 90% SRP.")),
    _r("room", "setting", "Room for changes", (2, 45, 18, 7), dict(
        novice="A picture only stores what was changed after it was taken. That still needs room, and on a busy day it needs more.",
        standard="The room that old versions take in the array. When the array is 90% full, the ordinary pictures are given up and the locked ones stay.",
        expert="Delta space in the SRP. Non-secure snapsets fail at 90% usage.")),
    _r("calendar", "time", "The last 8 days, a square for each hour", (26, 29, 46, 23), dict(
        novice="A calendar, not a part. Each row is a day and each square an hour, and now is at the bottom right. Lit squares are hours one can go back to. Dark ones are out of reach. Orange "
               "is the hour in which a fault began.",
        standard="Drawn here, not a part. Each row is 24 hours, with now at the bottom right. Lit hours are covered by pictures, the blue ones by locked pictures too. Dark hours are out of "
                 "reach, and orange is the hour a fault began.",
        expert="Reach of the snapsets, 1 h cells, newest bottom right. Orange: onset of corruption."), grid=[24, CALENDAR_H // 24]),
    _r("old-picture", "pictures", "Old picture on spare disks", (77, 29, 21, 10.5), dict(
        novice="A picture is only looked at on other disks, so that the bank can go on working while somebody compares old and new.",
        standard="To use a picture it is linked to a second set of disks, at least as many and as large as the first. There it is read, and the good amounts are taken from it.",
        expert="Target set for LINK. Same count and size as the VDG or larger.")),
    _r("fault", "event", "When the wrong amounts began", (77, 41.5, 21, 10.5), dict(
        novice="Not a part. It is the moment a faulty program began to write wrong amounts. What counts is how long ago that was when somebody noticed.",
        standard="An event, not a part. How long a fault goes unnoticed is decided by the bank's own checks. zDP doesn't look for wrong amounts.",
        expert="Onset of logical corruption. Detection is outside zDP.")),
]

ANATOMY = IdeaAnatomy(
    id="zdp", name="zDP for PowerMax", tagline="Takes a picture of a mainframe's disks every few minutes, up to 1,024 of them",
    height=54, left_caption="The disks and the settings", right_caption="The way back",
    kind_labels={"disks": "disks", "pictures": "pictures of the disks", "setting": "settings", "time": "a calendar, not a part", "event": "an event, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A bank's big computer books payments all day. Now and then a program goes wrong and writes wrong amounts. A second copy of the disks doesn't help, because it has the same wrong "
               "amounts. What helps is a picture from just before. zDP takes one every few minutes and keeps up to 1,024. If the bank takes them twice as often, less work is lost, but "
               "the pictures only go back half as far. A fault that nobody notices for some days is then in all of them.",
        plain="zDP takes a picture of a mainframe's disks every few minutes, so that one can go back to before a mistake. It keeps at most 1,024. Taking them twice as often halves how far back "
              "they go.",
        standard="zDP takes pictures of all disks of a mainframe application in the same instant, in a fixed cycle of five minutes or more, and keeps up to 1,024. The gap decides how much work "
                 "a fault can cost. The gap times the number decides how far back one can go. At the full number, less of the one means less of the other.",
        technical="Consistent snapsets per versioned data group, interval 5 min or more, up to 1,024. Reach in hours is interval times count over 60: 170.7 h at 10 min, 85.3 h at 5. Secure "
                  "snapsets can't be ended early.",
        expert="SnapVX snapsets, ≥ 5 min, ≤ 1,024 per VDG. RPO × 1,024 = reach."),
    stats=[Stat(label="Most pictures", value=f"{MAX_PICTURES:,} for one group of disks"), Stat(label="Shortest gap", value=f"{SHORTEST_GAP_MIN} minutes"),
           Stat(label="Reach at 10 minutes", value="7 days 2 hours"), Stat(label="Reach at 5 minutes", value="3 days 13 hours"),
           Stat(label="Locked pictures", value="can't be deleted before their time"), Stat(label="Runs on", value="a PowerMax array behind a mainframe")],
)
