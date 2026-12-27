"""The PowerProtect DM5500, annotated: the software, the licence and the
Cloud Tier above, the 24 drive slots of the server in number order in the
middle, and up to three enclosures below.

The slots are drawn 0 to 23 from left to right so the jobs can be read in
order. That is a diagram of the numbering, not of the front panel: Dell says
the server has two bays of twelve drives, and no page read gives their
positions.
"""

from __future__ import annotations

from .capacity import (
    BASE,
    BASE_HDDS,
    BASE_USABLE_TB,
    CACHE_RULE_TB,
    CLOUD_PER_ACTIVE,
    DEFAULT_LICENCE_DAYS,
    DEFAULT_LICENCE_TB,
    ENCLOSURE_HDDS,
    ENCLOSURE_HDD_TB,
    EXPANSION_HDDS,
    FULL_HDDS,
    FULL_SERVER,
    LADDER,
    LICENCE_STEP_TB,
    MAX_LICENCE_TB,
    MAX_USABLE_TB,
    SERVER_HDD_TB,
    UI_INSTALLED_TWO_ENCLOSURES_TB,
    Fitted,
    cache_gb_per_tb,
    cache_tb,
    raw_tb,
)
from .leveling import L
from .models import ApplianceAnatomy, ApplianceRegion, OpenQuestion, SourceLink, Stat

BEST_PRACTICES = "https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-manager-appliance-configuration-best-practices"
GUIDE_COPY = "https://www.manualslib.com/manual/3724283/Dell-Dm5500.html"
SUPPORT_NOTE = "https://www.dell.com/support/kbdoc/en-us/000219227/power-protect-data-manager-appliance-dm5500-an-additional-12tb-is-available-when-capacity-is-expanded-with-2-enclosures"
SPEC_SHEET = "https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-manager-appliance-spec-sheet.pdf"

_RAW0, _RAW1 = raw_tb(BASE), raw_tb(FULL_SERVER)
_F3 = Fitted(FULL_HDDS, True, 3)
_RAW4 = raw_tb(_F3)
_ENC_TB = ENCLOSURE_HDDS * ENCLOSURE_HDD_TB
_TOP = MAX_LICENCE_TB
_FULL = MAX_USABLE_TB[0]

#: The slot row: slot 0 starts at x = 2 and each slot is 4 wide.
SLOT_X0, SLOT_W, SLOT_Y, SLOT_H = 2.0, 4.0, 17.0, 15.0


def _slots(id_: str, kind: str, label: str, first: int, count: int, description: str) -> ApplianceRegion:
    """A block covering ``count`` slots from ``first``."""
    return ApplianceRegion(
        id=id_, kind=kind, label=label, x=SLOT_X0 + first * SLOT_W, y=SLOT_Y,
        w=count * SLOT_W, h=SLOT_H, description=description,
    )


def _enclosure(n: int) -> ApplianceRegion:
    before, now = MAX_USABLE_TB[n - 1], MAX_USABLE_TB[n]
    return ApplianceRegion(
        id=f"enclosure-{n}", kind="array", label=f"Enclosure {n}",
        x=2 + (n - 1) * 32.5, y=38, w=31, h=10,
        description=L(
            novice=(
                f"An extra 2U box of {ENCLOSURE_HDDS} hard drives, "
                f"{ENCLOSURE_HDD_TB} TB each, joined to the server by cable. "
                f"It comes full. It can only be added once the server's own "
                f"slots are all in use. This one raises the space you may "
                f"use from {before} to {now} TB."
            ),
            standard=(
                f"Expansion enclosure {n} of 3: {ENCLOSURE_HDDS} x "
                f"{ENCLOSURE_HDD_TB} TB drives in 2U, daisy-chained from a SAS "
                f"adapter in the server (Dell InfoHub). Every bay holds a "
                f"hard drive, so it brings no cache. It takes the allowance "
                f"from {before} to {now} TB, licensed in {LICENCE_STEP_TB} TB "
                f"steps"
                + (f" and one last step of {now - LADDER[-2]}." if n == 3 else ".")
            ),
            expert=f"Enc {n}: {ENCLOSURE_HDDS} x {ENCLOSURE_HDD_TB} TB SAS, allowed {before} -> {now}.",
        ),
    )


ANATOMY = ApplianceAnatomy(
    id="powerprotect-dm5500",
    name="PowerProtect DM5500 · one box, three capacities",
    vendor="Dell Technologies",
    form_factor="2U server, with up to three 2U enclosures",
    generation="PowerProtect Data Manager Appliance",
    year=2025,
    width=100,
    height=50,
    overview=L(
        novice=(
            "A company's backups need two things: a program that decides what "
            "to copy and when, and somewhere to put the copies. The "
            "PowerProtect DM5500 is a single box with both inside. This page "
            "is about one question people ask when they buy it: how much does "
            "it hold? There are three honest answers. The first is how much "
            "disk is in the box. The second is how much of that Dell allows "
            "you to use. The third is how much you have paid for. The picture "
            f"shows the {24} drive slots from left to right. Two start the "
            "machine, two are fast drives for the appliance's own notes, two "
            f"belong to the appliance, and the other {FULL_HDDS} hold "
            "backups. Underneath are the extra boxes that can be added later."
        ),
        plain=(
            "The PowerProtect DM5500 puts Dell's backup software, Data "
            "Manager, and the storage it writes to in one 2U server. The map "
            "shows its 24 drive slots by job, the licence that says how much "
            "may be used, and up to three enclosures. Fully built it has "
            f"{_RAW4} TB of drives for backups and may use {_TOP}. The twin "
            "follows the three numbers that answer 'how big is it': fitted, "
            "allowed and licensed."
        ),
        standard=(
            "The PowerProtect Data Manager Appliance DM5500 is an integrated "
            "backup appliance: PowerProtect Data Manager and its protection "
            f"storage in one 2U server with 24 drive slots. Two slots boot "
            "it, two hold metadata cache SSDs, two are internal, and "
            f"{FULL_HDDS} take 12 TB customer drives. Dell sells it from "
            f"{DEFAULT_LICENCE_TB} to {_TOP} TB usable: up to {_FULL} TB in "
            "the server and the rest with one to three enclosures of twelve 8 "
            "TB drives. Three capacities run through this twin: fitted (raw "
            "drives), allowed (Dell's table for that hardware) and licensed "
            f"(steps of {LICENCE_STEP_TB} TB). They agree only at the top of "
            "a build."
        ),
        technical=(
            "DM5500: Data Manager and protection storage in 2U, 24 bays (2 "
            f"boot, 2 metadata cache, 2 internal, {FULL_HDDS} x "
            f"{SERVER_HDD_TB} TB customer), 0 to 3 SAS enclosures of "
            f"{ENCLOSURE_HDDS} x {ENCLOSURE_HDD_TB} TB. Usable maxima "
            f"{BASE_USABLE_TB} / {' / '.join(map(str, MAX_USABLE_TB))} TB on "
            f"{_RAW0} to {_RAW4} TB raw; licences in {LICENCE_STEP_TB} TB "
            f"rungs; slot 3 SSD mandatory above {CACHE_RULE_TB} TB."
        ),
        expert=(
            f"DM5500: 24 bays + 0-3 enclosures, {_RAW0}-{_RAW4} TB raw, "
            f"{BASE_USABLE_TB}-{_TOP} TB usable, {LICENCE_STEP_TB} TB rungs, "
            f"slot 3 SSD above {CACHE_RULE_TB} TB."
        ),
    ),
    regions=[
        ApplianceRegion(
            id="data-manager", kind="control", label="PowerProtect Data Manager",
            x=2, y=2, w=31, h=9,
            description=L(
                novice=(
                    "The backup program. It finds what needs protecting, "
                    "decides when to copy it and how long to keep it. On this "
                    "appliance it comes already installed, and the same web "
                    "pages that run the backups also show the storage they "
                    "land on."
                ),
                standard=(
                    "PowerProtect Data Manager, installed on the appliance. "
                    "Dell's documentation puts storage and appliance "
                    "management in the same web interface as policies and "
                    "assets. The software and its protection storage ship as "
                    "one system; what a policy does is the subject of the "
                    "DellPowerProtectOne twin."
                ),
                expert="Data Manager on-box; storage managed in the same UI as policies.",
            ),
        ),
        ApplianceRegion(
            id="licence", kind="license", label="Capacity licence",
            x=34.5, y=2, w=31, h=9,
            description=L(
                novice=(
                    "A file that says how many terabytes you have paid to "
                    f"use. The box comes with {DEFAULT_LICENCE_TB} TB for the "
                    f"first {DEFAULT_LICENCE_DAYS} days. After that you buy "
                    f"more in steps of {LICENCE_STEP_TB} TB. Buying a step "
                    "changes nothing inside the box, and a step cannot go "
                    "past what the drives in the box are allowed to hold."
                ),
                standard=(
                    f"Licences come in {LICENCE_STEP_TB} TB increments to a "
                    f"maximum of {_TOP} TB (Dell InfoHub). The default is "
                    f"{DEFAULT_LICENCE_TB} TB, valid for "
                    f"{DEFAULT_LICENCE_DAYS} days. That makes {len(LADDER)} "
                    f"possible sizes, {LADDER[0]} to {LADDER[-1]}, and every "
                    f"step is {LICENCE_STEP_TB} TB except the last, which is "
                    f"{LADDER[-1] - LADDER[-2]}."
                ),
                expert=f"{len(LADDER)} rungs, {LADDER[0]}..{LADDER[-2]} by {LICENCE_STEP_TB}, then {_TOP}.",
            ),
        ),
        ApplianceRegion(
            id="cloud-tier", kind="cloud", label="Cloud Tier",
            x=67, y=2, w=31, h=9,
            description=L(
                novice=(
                    "Space outside the box. Older copies can be moved to "
                    "storage rented from a cloud company. Dell lets this "
                    f"hold up to {CLOUD_PER_ACTIVE} times as much as the box "
                    "itself. A copy that has been moved out cannot be used "
                    "for the quickest kind of recovery."
                ),
                standard=(
                    "Object storage the appliance can move older copies to. "
                    "Dell's paper gives '12 TB to 96 TB usable at capacity in "
                    f"2U (cloud tier @ 2:1)', so up to {CLOUD_PER_ACTIVE} TB "
                    "out for each usable TB in the box. Copies in the Cloud "
                    "Tier cannot be used for quick recovery. The trace counts "
                    "its ceiling and puts nothing in it."
                ),
                expert=f"Object tier at {CLOUD_PER_ACTIVE}:1; no quick recovery from it.",
            ),
        ),
        _slots(
            "boot", "boot", "Boot", 0, 2,
            L(
                novice=(
                    "Two matching fast drives that hold the software the "
                    "machine starts from. They are not backup space and are "
                    "never counted as any."
                ),
                standard=(
                    "Slots 0 and 1: two SSDs for the operating system and "
                    "boot. Dell's papers differ on their size: 960 GB in the "
                    "InfoHub paper, 1.92 TB in the 5.15 installation guide. "
                    "They are not capacity either way."
                ),
                expert="Slots 0-1: boot SSDs; 960 GB or 1.92 TB depending on the document.",
            ),
        ),
        _slots(
            "cache-slot-2", "cache", "Cache", 2, 1,
            L(
                novice=(
                    "A fast drive where the appliance keeps its notes: which "
                    "pieces of data it already has, and where they are. "
                    "Looking those up on a slow hard drive would hold "
                    "everything up. Every DM5500 has this one."
                ),
                standard=(
                    "Slot 2: a 1.92 TB SSD that caches protection-storage "
                    f"metadata. It is fitted in every build and covers up to "
                    f"{CACHE_RULE_TB} TB: "
                    f"{cache_gb_per_tb(BASE, BASE_USABLE_TB):.0f} GB for each "
                    "usable terabyte."
                ),
                expert=f"Slot 2: 1.92 TB metadata cache, enough to {CACHE_RULE_TB} TB.",
            ),
        ),
        _slots(
            "cache-slot-3", "cache", "Cache", 3, 1,
            L(
                novice=(
                    "The slot this twin is about. In the smaller build it has "
                    "a blank cover. Before the appliance may use more than "
                    f"{CACHE_RULE_TB} TB, a second fast drive has to go in "
                    "here for the growing pile of notes. It adds no backup "
                    "space of its own, and no amount of hard drives can "
                    "stand in for it."
                ),
                standard=(
                    f"Slot 3: a filler in the {BASE_USABLE_TB} TB build. "
                    "Dell's installation guide requires a 3.84 TB cache SSD "
                    f"here above {CACHE_RULE_TB} TB usable. With it the cache "
                    f"is {cache_tb(FULL_SERVER):.2f} TB, "
                    f"{cache_gb_per_tb(FULL_SERVER, _FULL):.0f} GB a terabyte "
                    f"at {_FULL} TB. Both cache slots are then full and the "
                    "enclosures have none, so the figure falls to "
                    f"{cache_gb_per_tb(_F3, _TOP):.1f} GB at {_TOP} TB. Why "
                    "an index needs fast storage is worked out in the "
                    "PhysicsDataDomain app."
                ),
                expert=f"Slot 3: 3.84 TB, required >{CACHE_RULE_TB} TB; cache then fixed at {cache_tb(FULL_SERVER):.2f} TB.",
            ),
        ),
        _slots(
            "internal", "hostdrive", "Internal", 4, 2,
            L(
                novice=(
                    "Two hard drives the appliance keeps for itself. They "
                    "are the same kind as the backup drives, but nothing you "
                    "back up goes on them and they are not in any of the "
                    "three numbers."
                ),
                standard=(
                    f"Slots 4 and 5: two {SERVER_HDD_TB} TB drives for "
                    "internal storage (Dell InfoHub: '2 for internal "
                    f"storage'). {2 * SERVER_HDD_TB} TB of disk that no "
                    "capacity figure in this twin includes."
                ),
                expert=f"Slots 4-5: {2 * SERVER_HDD_TB} TB internal, outside every count.",
            ),
        ),
        _slots(
            "customer-base", "drive", "Backup drives", 6, BASE_HDDS,
            L(
                novice=(
                    f"The first {BASE_HDDS} drives that hold backups, "
                    f"{_RAW0} TB of disk between them. Every DM5500 has "
                    f"these. With only these, Dell allows {BASE_USABLE_TB} "
                    "TB to be used, a quarter of what is there."
                ),
                standard=(
                    f"Slots 6 to 13: {BASE_HDDS} x {SERVER_HDD_TB} TB, "
                    f"{_RAW0} TB raw. Dell's paper writes this group as '6+2 "
                    "base for protection storage' and does not explain the "
                    f"notation. The allowance is {BASE_USABLE_TB} TB, "
                    f"{BASE_USABLE_TB / _RAW0:.2f} of raw."
                ),
                expert=f"Slots 6-13: {BASE_HDDS} x {SERVER_HDD_TB} TB ('6+2'), allowed {BASE_USABLE_TB}.",
            ),
        ),
        _slots(
            "customer-expansion", "drive", "Expansion drives", 14, EXPANSION_HDDS,
            L(
                novice=(
                    f"Ten more drives for backups, {EXPANSION_HDDS * SERVER_HDD_TB} "
                    "TB of disk. Blank covers sit here until the box is "
                    f"expanded. They count only if slot 3 is filled. With "
                    f"both in place Dell allows {_FULL} TB."
                ),
                standard=(
                    f"Slots 14 to 23: fillers in the smaller build, "
                    f"{EXPANSION_HDDS} x {SERVER_HDD_TB} TB in the larger. "
                    f"Customer drives are then {FULL_HDDS} x {SERVER_HDD_TB} "
                    f"= {_RAW1} TB raw and the allowance is {_FULL} TB, "
                    f"{_FULL / _RAW1:.2f} of it, provided slot 3 holds its "
                    "SSD."
                ),
                expert=f"Slots 14-23: +{EXPANSION_HDDS} x {SERVER_HDD_TB} TB; raw {_RAW1}, allowed {_FULL}.",
            ),
        ),
        _enclosure(1),
        _enclosure(2),
        _enclosure(3),
    ],
    stats=[
        Stat(label="Form factor", value="2U server, two bays of 12 drives (Dell InfoHub)"),
        Stat(label="Usable capacity offered",
             value=f"{DEFAULT_LICENCE_TB} to {_TOP} TB; up to {_FULL} TB in the server (Dell InfoHub)"),
        Stat(label="Hard drives in a full server",
             value="20 x 12 TB: 2 internal, 8 base, 10 expansion (Dell InfoHub)"),
        Stat(label="Metadata cache",
             value=f"1.92 TB, plus 3.84 TB in slot 3 above {CACHE_RULE_TB} TB (Dell InfoHub, installation guide 5.19)"),
        Stat(label="Boot drives",
             value="2 SSDs: 960 GB (Dell InfoHub) or 1.92 TB (installation guide 5.15, quoted)"),
        Stat(label="Enclosures", value="1 to 3, each twelve 8 TB drives in 2U (Dell InfoHub)"),
        Stat(label="Customer drives, raw",
             value=f"{_RAW0} TB to {_RAW4} TB (computed)"),
        Stat(label="Usable over raw",
             value=(f"{BASE_USABLE_TB / _RAW0:.2f} in the smaller server, {_FULL / _RAW1:.2f} in the "
                    f"larger, {_TOP / _RAW4:.2f} with three enclosures (computed)")),
        Stat(label="Licence steps",
             value=f"{LICENCE_STEP_TB} TB, to a maximum of {_TOP} TB (Dell InfoHub)"),
        Stat(label="Default licence",
             value=f"{DEFAULT_LICENCE_TB} TB, valid {DEFAULT_LICENCE_DAYS} days (Dell InfoHub)"),
        Stat(label="Cloud Tier", value=f"{CLOUD_PER_ACTIVE}:1 against usable capacity (Dell InfoHub)"),
        Stat(label="Drive protection",
             value="'a new software-defined RAID technology in the form of protection pools' (Dell InfoHub)"),
    ],
    open_questions=[
        OpenQuestion(
            title="Open question: how raw terabytes become usable ones",
            detail=(
                f"{_RAW0} TB of customer drives give {BASE_USABLE_TB} TB, {_RAW1} give {_FULL}, "
                f"and {_RAW4} give {_TOP}. Dell's paper says the drives are protected by "
                f"'protection pools', a software-defined RAID that does away with separate "
                f"spare drives, and writes the first eight drives as '6+2'. It gives no "
                f"overhead figure. If 6+2 meant two drives in eight for protection, the full "
                f"server would have {_RAW1 * 6 // 8} TB left, well above {_FULL}, so that alone "
                f"does not account for the table. The twin shows the ratio and leaves it there."
            ),
        ),
        OpenQuestion(
            title="Open question: the third enclosure is worth more",
            detail=(
                f"Each enclosure holds the same {_ENC_TB} TB of drives. The first and second "
                f"raise the allowance by {MAX_USABLE_TB[1] - _FULL} TB each and the third by "
                f"{MAX_USABLE_TB[3] - MAX_USABLE_TB[2]}. No page read says why."
            ),
        ),
        OpenQuestion(
            title="Open question: installed capacity against licensed capacity",
            detail=(
                f"A Dell support article, known here only through a search engine's summary, "
                f"says that with two enclosures the appliance's expansion page shows "
                f"{UI_INSTALLED_TWO_ENCLOSURES_TB} TB of installed hardware capacity although "
                f"the largest active-tier licence is {MAX_USABLE_TB[2]} TB, and that Dell plans to "
                f"fix the display. Whether a release has done so was not found."
            ),
        ),
        OpenQuestion(
            title="Open question: the size of the boot drives",
            detail=(
                "Dell's InfoHub paper lists '2 x 1 TB (960 GB) SSD for operating system/boot'. "
                "The 5.15 installation guide, quoted from this project's note of 2026-12-12, "
                "lists 1.92 TB. The documents cover different releases. Neither size is "
                "counted as capacity."
            ),
        ),
        OpenQuestion(
            title="Not found: power, speed, and drive counts in between",
            detail=(
                "No page read gives the appliance's power or cooling figures, so the twin has "
                "none. Dell describes servers with 8 and with 18 customer drives; whether a "
                "customer can fit, say, four more was not found, and the twin does not allow "
                "it. Dell's spec sheet refused this project's request (HTTP 403, 2026-12-19)."
            ),
        ),
    ],
    sources=[
        SourceLink(
            label="Dell InfoHub — PowerProtect Data Manager Appliance: Configuration Best Practices (read 2026-12-19): 24 drives, 20 x 12 TB split 2 + 8 + 10, cache SSDs, twelve 8 TB drives an enclosure, 12 TB licence steps to 256 TB, default licence, cloud tier 2:1, protection pools",
            url=BEST_PRACTICES,
        ),
        SourceLink(
            label="Dell — DM5500 Installation Guide 5.19, April 2025, in ManualsLib's copy (read 2026-12-19): the 3.84 TB cache SSD required in slot 3 above 24 TB, enclosures on a full 96 TB server, 12 TB steps to 256 TB",
            url=GUIDE_COPY,
        ),
        SourceLink(
            label="Dell support article 000219227 (search summary only, 2026-12-19; not opened): 204 TB shown as installed with two enclosures, 192 TB the largest licence",
            url=SUPPORT_NOTE,
        ),
        SourceLink(
            label="Dell — PowerProtect Data Manager Appliance spec sheet (refused 403 on 2026-12-19; nothing in this twin is taken from it)",
            url=SPEC_SHEET,
        ),
    ],
)


# The trace page's landing prose, leveled like everything else.
CAPACITY_INTRO_TITLE = L(
    novice="How big is the box? Three answers, and only the smallest one counts",
    plain="Drives fitted, terabytes allowed, terabytes licensed: three sizes for one box",
    standard="One backup appliance has three capacities, and the 25th terabyte waits for a cache drive",
    technical="DM5500: raw, allowed and licensed TB, with a cache gate at 24 TB",
    expert="DM5500: raw / allowed / licensed, cache gate at 24 TB",
)

CAPACITY_INTRO = L(
    novice=(
        f"Watch one backup box grow from its smallest size to its largest. "
        f"Keep an eye on the three bars under the picture. The first is how "
        f"much disk is in the box, the second is how much Dell allows you to "
        f"use, and the third is how much you have paid for. They are almost "
        f"never the same. At {BASE_USABLE_TB} TB the box fills up, and the "
        f"first thing to buy turns out not to be a hard drive. At the very "
        f"end, one step is a different size from all the others."
    ),
    plain=(
        f"The trace grows one DM5500 from {BASE_USABLE_TB} to {_TOP} TB. "
        f"Three bars follow it: drives fitted, capacity allowed and capacity "
        f"licensed. Growth past {BASE_USABLE_TB} TB starts with a cache SSD "
        f"that adds no space, then ten hard drives, then licences of "
        f"{LICENCE_STEP_TB} TB, then enclosures. Two counters, for a licence "
        f"ahead of the hardware and for space ahead of the cache, stay at 0."
    ),
    standard=(
        f"The trace grows one DM5500 from {BASE_USABLE_TB} to {_TOP} TB and "
        f"shows three capacities on every step: raw terabytes of drives "
        f"fitted ({_RAW0} to {_RAW4}), the most Dell allows for that hardware, "
        f"and what is licensed. The order matters. A 3.84 TB cache SSD has to "
        f"be in slot 3 before anything above {CACHE_RULE_TB} TB counts; then "
        f"drives, licences in {LICENCE_STEP_TB} TB steps, and three "
        f"enclosures. Drive counts, licence steps and limits are Dell's; how "
        f"much is stored and how long it takes are illustrative."
    ),
    technical=(
        f"Growth path {BASE_USABLE_TB} to {_TOP} TB: slot 3 SSD, +"
        f"{EXPANSION_HDDS} HDD, {LICENCE_STEP_TB} TB rungs, 3 enclosures. Raw "
        f"{_RAW0} to {_RAW4} TB. Guards held at 0: licensed above allowed, "
        f"capacity above the cache rule. Stored TB and days illustrative."
    ),
    expert=f"{BASE_USABLE_TB} -> {_TOP} TB: SSD, HDDs, rungs, 3 enclosures; raw {_RAW0}-{_RAW4}.",
)
