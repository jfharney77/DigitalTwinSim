"""From the factory over the shelf to the table at home, and under it the laptop's drive in half gigabytes.

Yellow was loaded in the factory, blue at home. Orange can no longer be used.
The drawing is made up for this twin.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("factory-line", "network", "Dell's line in the factory", (2, 2, 28, 10), dict(
        novice="The fast line in Dell's building. Windows and the company's programs come through it, before the laptop is packed.",
        standard="Dell's own network. Each laptop is plugged into it by cable and gets its programs here.", expert="Wired factory network, UEM reachable.")),
    _r("calendar", "calendar", "Months since the sealing", (36, 2, 28, 10), dict(
        novice="A calendar with eight leaves, one for each month in the box. The first six are safe. After that the passes inside the laptop may have run out.",
        standard="Drawn here, not a part. Months since the factory closed the box. Microsoft wants the person to sign in within six.", expert="Elapsed time against Microsoft's six-month window."), grid=[8, 1]),
    _r("home-line", "network", "The line at home", (70, 2, 28, 10), dict(
        novice="The internet line in the employee's living room. In this story it brings fifty megabits a second, if nobody else is using it.",
        standard="The employee's own connection, 50 Mb/s in this story.", expert="User WAN, 50 Mb/s assumed.")),
    _r("bench", "bench", "Bench in the factory", (2, 18, 28, 14), dict(
        novice="Where the laptop is loaded and signed in to the company, and then packed.", standard="Dell's technicians start the loading here and close the box when it is done. They have at most four hours for it.",
        expert="Factory technician flow, 4 h ceiling by service terms.")),
    _r("shelf", "shelf", "On the road or a shelf", (36, 18, 28, 14), dict(
        novice="The time between the factory and the first morning. It can be a week in a truck, or months in a cupboard at the company.",
        standard="Transport and storage. The laptop is off, so it can't fetch anything or renew its certificates.", expert="In transit or in stock, powered off.")),
    _r("table", "desk", "Table at home", (70, 18, 28, 14), dict(
        novice="Where the employee opens the box, signs in and wants to begin.", standard="The first start. The person signs in, and the personal part follows.", expert="User flow.")),
    _r("drive", "drive", "What is on the laptop, 17 GB in half gigabytes", (2, 38, 62, 18), dict(
        novice="The laptop's memory for programs, cut into squares of half a gigabyte. The first twenty are Windows. Yellow came on in the factory, blue at home. Orange is there and can't be used any more. A dark "
               "square is still missing.",
        standard="The 17 GB of an average image, half a gigabyte to a square: 20 of Windows, 13 of common programs, one personal. Yellow is from the factory, blue from the home line, orange expired, dark missing.",
        expert="34 cells of 0.5 GB: 20 OS, 13 device-targeted, 1 user-targeted."), grid=[17, 2]),
    _r("minutes", "ledger", "Download on the first morning", (70, 38, 28, 18), dict(
        novice="How many minutes the employee waits for the home line. It counts the download only. Putting the programs in place takes longer.",
        standard="Drawn here, not a part. Gigabytes over the home line, divided by its speed. Full is 18.7 minutes, all 7 GB of programs. Installing comes on top.",
        expert="WAN transfer time only, scale 18.7 min."), gauge="up"),
]

ANATOMY = IdeaAnatomy(
    id="connected-provisioning", name="Dell Connected Provisioning", tagline="A Dell service that loads a company's programs onto new PCs in the factory",
    height=58, left_caption="The factory", right_caption="The living room",
    kind_labels={"network": "lines", "calendar": "time, not a part", "bench": "factory", "shelf": "road and storage", "desk": "home", "drive": "the laptop's drive", "ledger": "a count, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A new laptop comes with Windows and little else. The company's own programs still have to get onto it, and that can cost a new employee the first morning. With this service Dell loads them in the "
               "factory. The laptop is signed in to the company there, gets its programs and rules, and is packed. At home only the few things are missing that belong to one person. But a laptop prepared like "
               "this doesn't keep for ever. It carries passes with a date, and after about six months in the box they may no longer work.",
        plain="Dell puts a company's programs on new laptops in the factory. The employee signs in at home and only a small rest is loaded. This works for about six months after the box was closed. Later the laptop may have "
              "to start from the beginning.",
        standard="With Connected Provisioning a PC is registered, enrolled and filled with its company's programs in Dell's factory. Of an average 17 GB, 16.5 are on it when it is packed in this story, and half a gigabyte "
                 "follows when the person signs in. The condition is time. Microsoft wants that sign-in within six months, because certificates expire. A spare that waits longer can lose all that was gained.",
        technical="Factory execution of the Autopilot technician flow against the customer's UEM tenant: OS, enrollment, device-targeted apps and policies, reseal. The user flow brings user-targeted content. Window: 90 "
                  "minutes to six months. Beyond it certificates may be invalid, and re-enrollment needs the old Intune record deleted.",
        expert="Factory pre-provisioning. 97% of the payload off the WAN in this example, provided user flow runs within six months."),
    stats=[Stat(label="What it is", value="A service, ordered with the PCs"), Stat(label="Average image", value="17 GB, 10 of them Windows"), Stat(label="Loaded in the factory here", value="16.5 GB"),
           Stat(label="Sign in within", value="6 months, says Microsoft"), Stat(label="Loading in the factory", value="4 hours at most"), Stat(label="Price", value="Not on the pages read")],
)
