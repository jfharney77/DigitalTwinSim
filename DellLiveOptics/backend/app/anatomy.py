"""Six groups of machines, their hours, and the two arrays that two ways of adding would buy."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, ORDINARY
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_GROUPS = {
    "mail": ("Mail", "The machines that carry the company's mail. Everybody opens it at nine in the morning.", "Mail servers. Busiest at 09:00."),
    "files": ("Files", "The shared folders. They are busiest after lunch.", "File servers. Busiest at 14:00."),
    "shop": ("Shop", "The online shop. Its customers come in the evening.", "The online shop. Busiest at 20:00."),
    "reports": ("Reports", "The machines that work out the day's figures before people go home.", "Reporting. Busiest at 16:00."),
    "payroll": ("Payroll", "The wages. A small job on most days and a large one at the end of the month.", "Payroll. Busiest at noon, and all afternoon at month end."),
    "backup": ("Backup", "The nightly copy of everything. Its worst hour is the heaviest of all, and it comes while the others sleep.", "The nightly backup. Busiest at 02:00."),
}
_TOP, _PITCH = 5.05, 3.3

REGIONS = [
    _r("groups", "group", "Worst hour of each", (2, 2, 17, 23.1), dict(
        novice="The company's 344 virtual machines in six groups. The number is how much reading and writing the group does in its worst hour, counted in operations a second.",
        standard="344 virtual machines in six groups, each with its worst hour in operations a second. The split into groups is the twin's own.",
        expert="344 VMs, six illustrative groups, peak IOPS each.")),
    *[_r(f"group-{name}", "group", f"{label} {max(ORDINARY[name]):,}", (3, _TOP + _PITCH * i, 15, 2.8),
         dict(novice=long, standard=short, expert=f"{label}: {max(ORDINARY[name]):,} IOPS peak."), parent="groups")
      for i, (name, (label, long, short)) in enumerate(_GROUPS.items())],
    _r("strips", "hours", "Hour by hour, from midnight to midnight", (23, 2, 46, 23.1), dict(
        novice="One row for each group at the left, one square for each hour of the day. Yellow is a worst hour, blue is some work, and dark is quiet or not watched.",
        standard="A row for each group and a column for each hour. Yellow is at or near the group's worst, blue is more than a quarter of it, dark is quiet or not watched.",
        expert="Group by hour. Yellow above 80% of the group's peak, blue above 25%."), grid=[24, 6]),
    _r("sum", "sum", "The same hour, added up over all six", (23, 29, 46, 25), dict(
        novice="The rows above, added up straight down each column. The higher the column, the more all the machines want in that hour. Orange lies above what the new box can do.",
        standard="Each column adds the six groups in the same hour, 125 operations a second to a square. Orange is above what is planned for.",
        expert="Time-aligned aggregate by hour, 125 IOPS a cell. Orange exceeds the plan."), grid=[24, 16]),
    _r("quick", "asset", "The box for all worst hours added up", (74, 2, 24, 23.1), dict(
        novice="The storage box that the quick way would buy. It would be large enough for a moment in which every group has its worst hour at once.",
        standard="The array the quick sum asks for: 4,454 operations a second.",
        expert="Array sized to Σ peaks."), gauge="up"),
    _r("plan", "asset", "The box for the same hour added up", (74, 29, 24, 25), dict(
        novice="The storage box that the program's answer would buy. How full it is drawn shows its size against the one above.",
        standard="The array the added curve asks for, drawn on the same scale as the one above.",
        expert="Array sized to the aligned aggregate, scaled to Σ peaks."), gauge="up"),
    _r("collector", "tool", "The collector", (2, 29, 17, 11), dict(
        novice="The program this page is about. It runs in memory on one computer, isn't installed anywhere, and looks at every server every two minutes. Every five minutes it sends the "
               "measurements to Dell, or it keeps them in a file for you.",
        standard="Live Optics' collector. It runs in memory, installs nothing and looks every two minutes. Results go to Dell's Live Optics servers every five minutes, or into a local file.",
        expert="Optical Prime collector: in memory, 2-minute samples, streams every 5 minutes or writes a file.")),
    _r("days", "calendar", "Days of one month", (2, 43, 17, 11), dict(
        novice="One square for each day of the month. Yellow days were watched. Orange is the last day, when it wasn't. Drawn here, and not a part of the program.",
        standard="Drawn here, not a part. The thirty days of a month: watched ones in yellow, an unwatched month end in orange.",
        expert="Coverage of the month. Not a part."), grid=[10, 3]),
]

ANATOMY = IdeaAnatomy(
    id="live-optics", name="Live Optics", tagline="A free program that measures what all your servers ask of storage at the same moment",
    height=56, left_caption="The servers, and who watches them", right_caption="What you would buy",
    kind_labels={"group": "groups of machines", "hours": "their hours", "sum": "the hours added up", "asset": "storage to buy", "tool": "the program", "calendar": "a calendar, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A company needs a new storage box, and somebody has to say how much work it will get. The quick way is to ask every server for its busiest hour and add up the answers. But the mail "
               "is busy at nine, the shop in the evening and the backup at night, so those hours never come together. Live Optics watches all of the servers at once and adds up the same "
               "moment on each. The answer is far smaller. It is also only as good as the days it watched.",
        plain="Storage is often bought by adding up every server's busiest hour. Those hours rarely meet. Live Optics watches all servers together and adds up the same moment on each, which "
              "gives a much smaller number. It can only add what it has seen.",
        standard="Adding up every server's worst hour looks careful and asks for storage that no moment ever needs. Live Optics watches all servers at once and adds the same moment on each. In "
                 "Dell's example of 344 virtual machines, 4,454 operations a second become 1,219. The catch is the time: a run that misses the month's end gives a number that fails on it.",
        technical="Time-aligned aggregation against summed peaks: 1,219 against 4,454 IOPS on 344 VMs at the 95th percentile. 2-minute samples, 4 hours to 7 days. The window has to hold the "
                  "backup and the month end.",
        expert="Aligned p95 1,219 IOPS, Σ peaks 4,454. Window ≤ 7 days: choose which."),
    stats=[Stat(label="Dell's example", value="344 virtual machines"), Stat(label="Worst hours added up", value="4,454 operations a second"),
           Stat(label="Same moment added up, busiest 5% left out", value="1,219"), Stat(label="Looks", value="every 2 minutes"),
           Stat(label="Length of a run", value="4 hours to 7 days"), Stat(label="Price", value="free")],
)
