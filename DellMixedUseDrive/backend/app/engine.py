"""The same 4,096 GB of flash with two labels, and a database that writes 8 TB a day.

The ledger splits the flash into what is filled with data, what is still free for
data, and what the drive keeps to itself. The years come from the writes that the
maker allows, and never from how full the drive is.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import (ARCHIVE_GB, ARCHIVE_TB_A_DAY, DATABASE_GB, DATABASE_TB_A_DAY, FLASH_GB, GROWN_GB, LABEL_GB, RATED_TB, SERVER_YEARS)
from .leveling import L

ACT_PHASE = "spare"
ACT_TITLE = "Put the same database on both drives, and count the years"
INTRO = L(
    novice="For its servers Dell sells flash drives in pairs. One shows 3.84 terabytes, and the other shows only 3.2 and usually costs more. That looks like a mistake. It isn't one, because the second drive "
           "keeps the missing part for itself and wears out more slowly with it. Put a busy database on both and see how long each may be used.",
    standard="A Read Intensive drive shows 3.84 TB, and its Mixed Use sister 3.2 TB. Both are taken to hold 4,096 GB of flash. What Mixed Use doesn't show, it uses to wear more slowly: its maker lets it be "
             "written two and a half times as much.",
    expert="Same flash, different over-provisioning: 1 against 3 DWPD, 7,008 against 17,520 TBW.")

#: One square of a drawn drive, in gigabytes.
SQUARE_GB = 64
NAMES = {"read": "Read Intensive", "mixed": "Mixed Use"}


def hidden(kind: str) -> int:
    """What the drive keeps to itself, in gigabytes."""
    return FLASH_GB - LABEL_GB[kind]


def split(kind: str, data_gb: int) -> tuple[int, int, int]:
    """Filled, free for data, hidden. Data past the label doesn't get in."""
    filled = min(data_gb, LABEL_GB[kind])
    return filled, LABEL_GB[kind] - filled, hidden(kind)


def years(kind: str, tb_a_day: float) -> float:
    """How long the writes that the maker allows last at this pace."""
    return RATED_TB[kind] / tb_a_day / 365


def book(filled: int, free: int, kept: int):
    return ledger("Where the drive's flash is", "GB", [("Filled with data", filled), ("Free for data", free), ("Kept hidden by the drive", kept)], "Flash in the drive", "arithmetic")


def _squares(kind: str, data_gb: int) -> list:
    kept = hidden(kind) // SQUARE_GB
    filled = round(split(kind, data_gb)[0] / SQUARE_GB)
    return [("on", filled), ("good", FLASH_GB // SQUARE_GB - kept - filled), ("second", kept)]


def _long(y: float) -> str:
    return "over 100 years" if y > 100 else f"{y:.1f} years" if round(y, 1) % 1 else f"{y:.0f} years"


def _drive(kind: str, data_gb: int, pace: float | None) -> list:
    looks = [look(f"{kind}-flash", cells=_squares(kind, data_gb), text=f"{split(kind, data_gb)[0]:,} GB of data", tone="on"), look(f"{kind}-label", f"{LABEL_GB[kind]:,} GB", tone="on"),
             look(f"{kind}-hidden", f"{hidden(kind)} GB", tone="second")]
    if pace:
        y = years(kind, pace)
        looks.append(look(f"{kind}-years", _long(y), tone="good" if y >= SERVER_YEARS else "warn", fill=min(1.0, y / 6)))
    return looks


def _step(label: str, when: str, kind: str, data_gb: int, pace: float, prose: dict[str, str], *, lit, looks=(), lines=(), hold: int = 3) -> dict:
    return step(L, ACT_PHASE, label, prose, when=when, lit=[f"{kind}-flash", f"{kind}-years", *lit], hold=hold, looks=looks, lines=lines, book=book(*split(kind, data_gb)),
                readouts=[readout("the ledger shows", NAMES[kind]), readout(f"may be written for, at {pace:g} TB a day", _long(years(kind, pace)))])


def simulate() -> list[IdeaState]:
    r, m = years("read", DATABASE_TB_A_DAY), years("mixed", DATABASE_TB_A_DAY)
    life = look("server-life", f"{SERVER_YEARS} years", tone="on")
    base = f"{DATABASE_GB:,} GB"
    return number([
        step(L, SETUP, "Two lines on one price list", dict(
            novice="A server keeps its data on drives that slide in at the front. On the price list there are two that look alike. The left one is called Read Intensive and shows 3,840 gigabytes. The right one is "
                   "called Mixed Use and shows 3,200. As a rule the one with less room costs more.",
            standard="Two flash drives for the same slot in a server. Read Intensive shows 3,840 GB, Mixed Use 3,200. The maker says itself that Mixed Use is typically the more expensive one.",
            expert="CM7 for Dell: RI 3.84 TB, MU 3.2 TB. MU usually costs more."),
             when="choosing the server", lit=["read", "mixed", "read-label", "mixed-label"],
             looks=[look("read-label", f"{LABEL_GB['read']:,} GB", tone="on"), look("mixed-label", f"{LABEL_GB['mixed']:,} GB", tone="on")]),
        step(L, SETUP, "The lids come off", dict(
            novice="Inside both lies the same amount of flash, the chips that hold the data. Each square is 64 gigabytes, and there are 64 squares on the left and 64 on the right. The label tells only a part of "
                   "it. That both hold the same is worked out from the sizes, since the maker doesn't say it for these drives.",
            standard="Both hold 4,096 GB of flash, drawn as 64 squares of 64 GB. That is worked out from the sizes and not said by the maker. Of the generation before, a dealer writes that the two kinds are the same "
                     "drive inside.",
            expert="Both taken as 4,096 GB raw. Inferred for CM7; a reseller states it for CM6."),
             when="on a workbench", lit=["read-flash", "mixed-flash"], looks=[look("read-flash", f"{FLASH_GB:,} GB", tone="on"), look("mixed-flash", f"{FLASH_GB:,} GB", tone="on")]),
        _step("Read Intensive, new", "the first day", "read", 0, DATABASE_TB_A_DAY, dict(
            novice="The left drive is new and empty. Green squares are free for data. The four blue ones are not on the label. Flash can't be written over; it has to be wiped first, and always in large pieces. So a "
                   "drive needs some empty places to move things to, as in a sliding puzzle. This one has few.",
            standard=f"3,840 GB are free for data, in green. {hidden('read')} GB, in blue, aren't on the label. The drive needs them, because flash can be wiped only in large blocks and whatever is still good in a "
                     "block has to be moved away first. The database will write 8 TB a day.",
            expert=f"{hidden('read')} GB of spare area for garbage collection. 7,008 TBW."), lit=["read-label", "read-hidden"], looks=[*_drive("read", 0, DATABASE_TB_A_DAY), life]),
        _step("The database moves in", "the first week", "read", DATABASE_GB, DATABASE_TB_A_DAY, dict(
            novice="A shop's database moves in. It isn't very large, but it changes all day long and writes 8 terabytes a day. Every write wears the flash a little. At this pace the drive has had all the writing that "
                   "its maker allows after less than two and a half years. The server is meant to run for five.",
            standard=f"The database fills {base} and writes {DATABASE_TB_A_DAY} TB a day. The maker allows 7,008 TB, and those are used up after 876 days, or {r:.1f} years. The server is meant to last "
                     f"{SERVER_YEARS}. A drive that goes past its limit doesn't stop on that day, but nobody promises anything any more.",
            expert=f"{DATABASE_TB_A_DAY} TB a day against 7,008 TBW: {r:.1f} years, short of the server's {SERVER_YEARS}."), lit=["database"],
              looks=[*_drive("read", DATABASE_GB, DATABASE_TB_A_DAY), life, look("database", base, tone="on")], lines=[line("database", "read-flash", weight=0.6)]),
        _step("The same database on Mixed Use", "the other order", "mixed", DATABASE_GB, DATABASE_TB_A_DAY, dict(
            novice="Now the same database lies on the right drive. Fourteen squares are blue here, where the left drive has four. With so many empty places the drive has much less to push about, so the same work wears "
                   "it less. Its maker allows two and a half times as much writing, and it lasts for six years. The server will be gone first.",
            standard=f"The same {base}, and the same {DATABASE_TB_A_DAY} TB a day. Mixed Use keeps {hidden('mixed')} GB hidden, three and a half times as much. It has to move less, and its maker allows 17,520 TB. "
                     f"That is enough for {m:.0f} years. The label shows less, and the years are two and a half times as many.",
            expert=f"{hidden('mixed')} GB spare area, lower write amplification, 17,520 TBW: {m:.0f} years."), lit=["mixed-label", "mixed-hidden", "database"], hold=5,
              looks=[*_drive("read", DATABASE_GB, DATABASE_TB_A_DAY), *_drive("mixed", DATABASE_GB, DATABASE_TB_A_DAY), life, look("database", base, tone="on")],
              lines=[line("database", "mixed-flash", weight=0.6)]),
        _step("It grows, and it no longer fits", "two years later", "mixed", GROWN_GB, DATABASE_TB_A_DAY, dict(
            novice=f"The database has grown to {GROWN_GB:,} gigabytes. The drive shows 3,200 and is full, so 100 gigabytes stay outside. Nearly 900 gigabytes of flash in it hold none of your data, and there's no way to "
                   "get at them. On the other drive the database would have fitted.",
            standard=f"At {GROWN_GB:,} GB the database is 100 GB too large. The drive is full at its label, with {hidden('mixed')} GB of flash that no user can reach. The larger label of Read Intensive would have held "
                     "it. That is the price of the years.",
            expert=f"{GROWN_GB:,} GB against a 3,200 GB namespace: 100 GB short, {hidden('mixed')} GB of spare area not addressable."), lit=["mixed-label", "mixed-hidden", "database"], hold=4,
              looks=[*_drive("mixed", GROWN_GB, DATABASE_TB_A_DAY), life, look("database", "100 GB too big", tone="warn")], lines=[line("database", "mixed-flash", tone="warn", weight=0.6)]),
        _step("A photo archive takes the first drive", "in another server", "read", ARCHIVE_GB, ARCHIVE_TB_A_DAY, dict(
            novice=f"An archive of photographs is different. It holds {ARCHIVE_GB:,} gigabytes, and only a few pictures are added each day. At that pace the cheaper drive with more room would last longer than anybody "
                   "will want it. For this archive the extra money for Mixed Use would be thrown away.",
            standard=f"The archive needs {ARCHIVE_GB:,} GB, which Mixed Use couldn't hold, and writes {ARCHIVE_TB_A_DAY} TB a day. On that work the writing limit of Read Intensive will never be reached. Here the plain drive is "
                     "the better one in every way.",
            expert=f"{ARCHIVE_TB_A_DAY} TB a day against 7,008 TBW: endurance is irrelevant, capacity decides."), lit=["archive", "read-label"], hold=4,
              looks=[*_drive("read", ARCHIVE_GB, ARCHIVE_TB_A_DAY), life, look("archive", f"{ARCHIVE_GB:,} GB", tone="on")], lines=[line("archive", "read-flash", weight=0.1)]),
    ])


def _answer(kind: str, data_gb: int, pace: float):
    y, b = years(kind, pace), book(*split(kind, data_gb))
    other = "mixed" if kind == "read" else "read"
    if data_gb > LABEL_GB[kind]:
        return b, f"{data_gb - LABEL_GB[kind]} GB don't fit, although {hidden(kind)} GB of flash in the drive hold no data. {NAMES[other]} would take them.", "warn"
    if y < SERVER_YEARS:
        longer = "Mixed Use would last longer." if data_gb <= LABEL_GB["mixed"] else "Mixed Use would last longer, but the data don't fit on it."
        rest = f" {longer}" if kind == "read" else " Even three writes a day aren't enough for this."
        return b, f"It fits, but at {pace:g} TB a day the allowed writes are used up after {_long(y)}, before the server's {SERVER_YEARS}.{rest}", "warn"
    if kind == "mixed" and years("read", pace) >= SERVER_YEARS:
        return b, f"It fits and lasts {_long(y)}. Read Intensive would also have lasted, with more room and usually for less money.", "second"
    return b, f"It fits, and at {pace:g} TB a day the allowed writes last {_long(y)}.", "good"


WHAT_IF = what_if(
    "Which of the two for your data",
    L(novice="Choose a drive, how much data there is and how much is written each day. Look for the amount of writing at which the cheaper drive no longer lasts for the server's five years.",
      standard="Choose a drive, the size of the data and the writing a day. Read Intensive covers a server's five years up to 3.84 TB a day, and Mixed Use up to 9.6.",
      expert="Label, data set, TB a day. Break-even for five years: 3.84 and 9.6 TB a day."),
    [("drive", "Drive", [("Read Intensive, 3.84 TB", "read"), ("Mixed Use, 3.2 TB", "mixed")], 0),
     ("data", "Data on it", [(f"{n:,} GB", n) for n in (500, 1500, 3000, 3300, 3800)], 2),
     ("pace", "Written each day", [(f"{n:g} TB", n) for n in (0.1, 1, 3, 4, 6, 8, 10)], 5)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Filled with data, or what the label says",
    second="Kept hidden by the drive",
    good="Free for data, or years enough",
    warn="Too few years, or too much data",
    ledger={"Filled with data": "on", "Free for data": "good", "Kept hidden by the drive": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
