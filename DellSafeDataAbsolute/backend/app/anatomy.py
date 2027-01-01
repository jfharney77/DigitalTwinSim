"""One laptop cut open, what is on its disk above and what is in its firmware below, and the 100 laptops it belongs to."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import CALL_MINUTES, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("disk", "storage", "On its disk", (2, 2, 42, 25), dict(
        novice="The disk of one laptop. Everything in this box is a file. A thief can wipe it or put another disk in, and then all of it is gone.",
        standard="The laptop's drive with Windows and all programs. Wiping it or replacing it removes everything in this box.",
        expert="System drive. Lost on reimage or swap.")),
    _r("windows", "os", "Windows", (4, 6, 18, 9), dict(
        novice="The system that runs the laptop. A thief who wants to sell the laptop puts a fresh one on.",
        standard="The operating system. The pages read describe the program's return for Windows only.",
        expert="Windows. Persistence elsewhere not confirmed."), parent="disk"),
    _r("other-programs", "application", "Other safety programs", (4, 16.5, 18, 9), dict(
        novice="Virus protection and the like. Absolute can put some of these back as well, if the company has asked for it. In this story it hasn't.",
        standard="Other security programs. With the Resilience plan Absolute can also repair or reinstall chosen ones, among them Dell Trusted Device and CrowdStrike. Not used in this trace.",
        expert="Third-party agents; application persistence needs Resilience."), parent="disk"),
    _r("program", "agent", "The program that reports", (25, 6, 17, 19.5), dict(
        novice=f"A small program that calls the company's server every {CALL_MINUTES} minutes and says: here I am. It can also lock the laptop when it is told to.",
        standard=f"Absolute's program, called the agent. It calls in every {CALL_MINUTES} minutes, reports where the laptop is, and carries out orders such as lock or delete.",
        expert=f"Secure Endpoint Agent, {CALL_MINUTES} min call interval."), parent="disk"),
    _r("firmware", "firmware", "In its firmware", (2, 34, 42, 18), dict(
        novice="A chip on the main board. It holds the software that wakes the laptop up before Windows starts. Changing the disk doesn't change anything in here.",
        standard="The BIOS on the main board. It isn't part of the disk, so wiping or replacing the disk leaves it alone.",
        expert="BIOS flash, independent of the drive.")),
    _r("bios-setting", "config", "BIOS entry \"Absolute\"", (4, 38, 18, 12.5), dict(
        novice="A line in the laptop's settings menu. \"Enabled\" sounds as if the protection were on, but it only means that it may be switched on. \"Locked\" means that nobody at the laptop can change it any more.",
        standard="Three settings: enabled, disabled, permanently disabled. It comes enabled, which only allows the part to be woken. Once that has happened the entry is greyed out.",
        expert="Enable / Disable / Permanently Disable. Greyed out after activation."), parent="firmware"),
    _r("seed", "security", "Absolute's part, the seed", (25, 38, 17, 12.5), dict(
        novice="The seed. Dell puts it there at the factory. Grey means that it is asleep, green means that it is awake. When it is awake, it looks at each start whether the program is still there, "
               "and puts it back if it isn't.",
        standard="Absolute's persistence module. Asleep until the program has reached its server once. Awake, it restores the program whenever it is missing.",
        expert="Persistence module. Activated by first call; self-heals the agent."), parent="firmware"),
    _r("server", "server", "Absolute's server", (54, 2, 19, 14), dict(
        novice="A computer on the internet that all the laptops call. It also sends the signed message that wakes the seed.",
        standard="Absolute's monitoring center. The laptops reach it over any internet connection. It signs the packet that activates the part in the firmware.",
        expert="Absolute Monitoring Center. Any internet path will do.")),
    _r("console", "console", "What the owner sees", (79, 2, 19, 14), dict(
        novice="A web page where the company sees its laptops, locks a stolen one, and lets go of one that has been sold.",
        standard="The web console: place, lock, delete, and \"Unenroll Device\" for a laptop that leaves the company.",
        expert="cc.absolute.com: geolocation, Freeze, Delete, Unenroll.")),
    _r("fleet", "fleet", "All 100 laptops of the company", (54, 21, 44, 31), dict(
        novice="One square for each laptop. Green reports, yellow is silent and can still come back, orange is lost. Blue, at the very end, is one that was sold. The laptop cut open on the left is one of the last squares.",
        standard="Each square is one laptop: green reports, yellow is silent but can return, orange is lost to the owner, blue has been sold. The last squares are the stolen or sold ones, and the laptop on the left is one of them.",
        expert="Fleet state: green calling, yellow dark, orange unrecoverable."), grid=[10, 10]),
]

ANATOMY = IdeaAnatomy(
    id="safedata", name="Dell SafeData with Absolute", tagline="A program that watches over laptops, with a spare in the firmware",
    height=54, left_caption="One of these laptops, cut open", right_caption="The company it belongs to",
    kind_labels={"storage": "the disk", "os": "Windows", "application": "other programs", "agent": "the program that reports", "firmware": "firmware on the main board", "config": "a BIOS setting",
                 "security": "Absolute's part in the firmware", "server": "server on the internet", "console": "the owner's web page", "fleet": "the company's laptops"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Companies put a program on their laptops that tells them where each one is. The trouble is that a thief wipes the disk first, and the program goes with it. Absolute has an answer: a small part "
               "of it, like a seed, sits in the laptop's firmware, below the disk. If the program is gone, the seed grows it again. But a seed has to be planted. It is asleep until somebody has "
               "installed the program and gone online once. A laptop stolen from its box has a seed that never woke, and it will never call home.",
        plain="A program tells a company where its laptops are. If a thief wipes the disk, a small part in the firmware puts the program back. That only works on a laptop where the program was installed and "
              "went online once before the theft.",
        standard="Dell SafeData with Absolute watches over laptops with a program on the disk and a small part in the firmware. If the program is wiped, the part in the firmware brings it back, and the laptop "
                 "reports again. The part is delivered asleep, even though the BIOS says \"enabled\". It wakes at the program's first contact with its server. A laptop stolen from its box never made "
                 "that contact.",
        technical="Absolute Persistence is embedded in Dell's BIOS and restores the agent after reimaging or a drive swap. It ships enabled but inactive, and is activated by a signed packet on the "
                  "agent's first call. Devices stolen before that call can't self-heal.",
        expert="Firmware persistence for the Absolute agent. Enabled is not activated; first call required. Unenroll before resale."),
    stats=[Stat(label="Sold as", value="Visibility, Control or Resilience"), Stat(label="In the BIOS", value="enabled when new, and asleep"), Stat(label="Wakes", value="at the first contact with the server"),
           Stat(label="Survives", value="a wiped disk, a new disk"), Stat(label="Calls in", value=f"every {CALL_MINUTES} minutes"), Stat(label="Needs", value="an internet connection")],
)
