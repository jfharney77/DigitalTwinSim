"""A branch's terabyte, saved every night over a thin line, and fetched back once.

The ledger sorts the server's 1,000 GB into what isn't opened, what is read and
turns out to be known at headquarters, and what crosses the line. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CHANGED_GB, FILES, FILES_PER_HOUR, FILM_GB, LINE_GB_PER_HOUR, NEW_GB, READ_GB_PER_HOUR, SERVER_GB, SHARED_GB
from .leveling import L

ACT_PHASE = "save"
ACT_TITLE = "Save a terabyte every night, and fetch it back once"
INTRO = L(
    novice="A branch office has a server full of files and only a thin line to headquarters. A copy of everything would take more than a day to send. This program makes a full copy "
           "every night all the same, because it asks before it sends: do you have this already? The answer is nearly always yes. Then the server burns down, and there "
           "is nothing left to compare with.",
    standard="Avamar cuts files into pieces on the machine that is being saved and sends only pieces that headquarters has never seen. A full backup of 1,000 GB costs three minutes of a "
             "40 GB an hour line. A restore of the same server costs 25 hours of it.",
    expert="Source-side dedupe: file cache, hash cache, is-present checks. Nightly full at 0.2% of the traffic; restores are not deduplicated.")

#: One square of the server block stands for this many gigabytes.
PER_CELL = 5


def night(changed: float, new: float, lists: bool = True) -> tuple[float, float, float]:
    """Not opened, read and known, over the line. Without the lists every file is opened."""
    read = changed if lists else SERVER_GB
    return SERVER_GB - read, read - new, new


def restore() -> tuple[float, float, float]:
    """Everything comes back over the line, whatever it cost to send."""
    return 0, 0, SERVER_GB


def line_hours(gb: float, speed: float = LINE_GB_PER_HOUR) -> float:
    return gb / speed


def server_hours(read_gb: float) -> float:
    """Looking through all files, then reading and cutting those that changed."""
    return FILES / FILES_PER_HOUR + read_gb / READ_GB_PER_HOUR


def spell(hours: float) -> str:
    if hours * 60 < 0.5:
        return "nothing"
    if hours < 2:
        n = round(hours * 60)
        return "1 minute" if n == 1 else f"{n} minutes"
    return f"{hours:.1f}".removesuffix(".0") + " hours"


def _g(v: float) -> float:
    return round(v, 3)


def book(split: tuple[float, float, float]):
    return ledger("What happens to the server's data", "GB",
                  [("Not opened", _g(split[0])), ("Read, and headquarters has it", _g(split[1])), ("Over the line", _g(split[2]))],
                  "Everything on the server", "illustrative")


def _cells(split: tuple[float, float, float]) -> list[tuple[str, int]]:
    """Squares of 5 GB; anything that crosses the line shows as at least one."""
    sent = -(-split[2] // PER_CELL)
    shut = split[0] // PER_CELL
    return [("on", int(sent)), ("second", int(SERVER_GB // PER_CELL - sent - shut)), ("good", int(shut))]


def _step(label: str, when: str, split: tuple[float, float, float], prose: dict[str, str], *, lit: list[str], looks=(), lines=(), hold: int = 3, back: bool = False) -> dict:
    shut, known, sent = split
    on_line = spell(line_hours(sent))
    wire = look("wire", on_line, tone="warn" if back else "on" if sent else "off")
    busy = "waits for its files" if back else spell(server_hours(known + sent))
    return step(L, ACT_PHASE, label, prose, when=when, lit=["server", "wire", *lit], looks=[wire, *looks], lines=lines, hold=hold, book=book(split),
                readouts=[readout("the line is busy", on_line), readout("the server is busy", busy)])


def simulate() -> list[IdeaState]:
    first = night(SERVER_GB, SERVER_GB - SHARED_GB)
    second = night(CHANGED_GB, NEW_GB)
    film = night(CHANGED_GB + FILM_GB, NEW_GB)
    after = night(CHANGED_GB, 0, lists=False)

    def saving(weight, first=False):
        return [line("server", "file-list", tone="second" if first else "good", weight=0.6), line("file-list", "piece-list", tone="second", weight=0.4),
                line("piece-list", "question", tone="second", weight=0.1), line("question", "store", tone="second", weight=0.1),
                line("sender", "wire", tone="on", weight=weight), line("wire", "store", tone="on", weight=weight), line("piece-list", "sender", tone="on", weight=weight)]

    return number([
        step(L, SETUP, "A full server at the end of a thin line", dict(
            novice="The tall block on the left is a server in a branch office, with a thousand gigabytes of files on it. On the right is headquarters, where the copies are kept. Between "
                   "them is a thin line. Sending everything would take 25 hours, and a night has eight.",
            standard="1,000 GB in a branch, a store at headquarters, and a line that carries 40 GB an hour. A plain full copy takes 25 hours.",
            expert="1 TB client, central Avamar server, 40 GB/h WAN. Naive full: 25 h."),
             when="before the first night", lit=["server", "wire", "store"],
             looks=[look("server", "1,000 GB"), look("wire", "40 GB an hour", tone="second"), look("store", "no copy yet", tone="off")]),
        step(L, SETUP, "Two lists at the door", dict(
            novice="A small program is installed on the server. It keeps two lists there. The first says which files it has saved before. The second says which pieces of files it has sent "
                   "before. A piece is a small snippet, and each has a number that belongs to it alone, like a fingerprint.",
            standard="Avamar's program on the server keeps two lists: one of files it has saved, one of the pieces it has sent. Every piece is known by a number of 20 bytes, worked out from "
                     "its content.",
            expert="Client-side f_cache (file attributes) and p_cache (chunk hashes), 20-byte hashes."),
             when="before the first night", lit=["file-list", "piece-list", "sender"],
             looks=[look("file-list", "still empty", tone="off"), look("piece-list", "still empty", tone="off")]),
        _step("The first night: most of it travels", "Friday night", first, dict(
            novice="Both lists are empty, so every file is opened and cut into pieces. Headquarters is asked about each piece. It knows some of them already, since other servers have the "
                   "same Windows. The rest, 700 gigabytes, goes over the line and takes until Saturday afternoon.",
            standard="Everything is read. 300 GB are known at headquarters from other machines, mostly the operating system. 700 GB travel for 17.5 hours. Dell's advice for a very thin line is to "
                     "bring the first copy on a disk.",
            expert="Cold caches: 1,000 GB read, 300 GB deduplicated against other clients, 700 GB sent. Seed offline if the WAN is thin."),
            lit=["sender", "question", "store"], hold=4,
            looks=[look("server", "all opened", tone="on", cells=_cells(first)), look("file-list", "fills up", tone="second"), look("piece-list", "fills up", tone="second"),
                   look("question", "300 yes, 700 no", tone="second"), look("sender", "700 GB", tone="on"), look("store", "1 full copy", tone="good")],
            lines=saving(0.9, first=True)),
        _step("The second night: do you know this one?", "Saturday night", second, dict(
            novice="Again a full copy. The program looks at the first list: 980 gigabytes have not changed, so those files stay shut. That is the green part. It cuts up the other 20 and asks "
                   "headquarters about each piece, with nothing but its number. For 18 the answer is yes. Only 2 gigabytes are new, and they need the line for three minutes.",
            standard="980 GB are on the list of files and aren't opened. 20 GB are read and cut up. Headquarters knows 18 of them by their numbers. 2 GB travel, in three minutes, and "
                     "headquarters has a second full copy.",
            expert="980 GB file-cache hits, 18 GB known chunks, 2 GB sent. Three minutes of WAN for a full."),
            lit=["file-list", "piece-list", "question", "sender", "store"], hold=5,
            looks=[look("server", "980 not opened", tone="good", cells=_cells(second)), look("file-list", "980 unchanged", tone="good"), look("piece-list", "20 GB cut up", tone="second"),
                   look("question", "18 yes, 2 no", tone="second"), look("sender", "2 GB", tone="on"), look("store", "2 full copies", tone="good")],
            lines=saving(0.05)),
        _step("A film that headquarters already has", "Monday night", film, dict(
            novice="On Monday somebody sent a film to the whole company, one gigabyte. It lies on this server now too. The program opens it, cuts it up and asks. Headquarters got the same film from "
                   "another branch an hour ago. So it answers yes, and the film doesn't travel a second time.",
            standard="One more gigabyte has changed than on other days, a film that everybody was sent. Another branch has sent it already. It is read here, recognised, and left where it is.",
            expert="Global dedupe across clients: 1 GB read, 0 sent."),
            lit=["piece-list", "question", "store", "other-branches"],
            looks=[look("server", "979 not opened", tone="good", cells=_cells(film)), look("file-list", "979 unchanged", tone="good"), look("piece-list", "21 GB cut up", tone="second"),
                   look("question", "19 yes, 2 no", tone="second"), look("sender", "2 GB", tone="on"), look("store", "3 full copies", tone="good"),
                   look("other-branches", "sent the film", tone="second")],
            lines=[*saving(0.05), line("other-branches", "store", tone="second", weight=0.2)]),
        _step("The server burns down, and all of it comes back", "a week later", restore(), dict(
            novice="The branch burns. A new server is brought in, and it is empty. Now there is nothing to compare, because the new server has none of the pieces. All thousand gigabytes come "
                   "back over the same thin line. It was busy for three minutes each night. Now it is busy for 25 hours.",
            standard="The new server has nothing on it, so there is nothing to leave out. Dell says it plainly: a restore is not deduplicated. 1,000 GB at 40 GB an hour make 25 hours, five hundred "
                     "times a night's share.",
            expert="Restores are compressed, not deduplicated. 1 TB at 40 GB/h: 25 h RTO."),
            lit=["store", "sender"], hold=4, back=True,
            looks=[look("server", "all comes back", tone="warn", cells=_cells(restore())), look("file-list", "burned", tone="off"), look("piece-list", "burned", tone="off"),
                   look("sender", "1,000 GB", tone="warn"), look("store", "all is here", tone="good")],
            lines=[line("store", "wire", tone="warn", weight=1.0), line("wire", "sender", tone="warn", weight=1.0), line("sender", "server", tone="warn", weight=1.0)]),
        _step("The night after: all read, nothing sent", "two days later", after, dict(
            novice="The files are back. The two lists burned with the old server, so the program opens everything again, and that takes over ten hours. Then it asks headquarters, which "
                   "knows every piece. Nothing travels. From the next night on it is quick again.",
            standard="Without the lists everything is read and cut up again: 10.5 hours of work for the server. Headquarters knows every piece, so nothing is sent. The next night is an "
                     "ordinary one.",
            expert="Cold caches again: 1,000 GB chunked and hashed, 0 sent."),
            lit=["file-list", "piece-list", "question", "store"],
            looks=[look("server", "all opened", tone="second", cells=_cells(after)), look("file-list", "fills up", tone="second"), look("piece-list", "fills up", tone="second"),
                   look("question", "1,000 yes", tone="second"), look("sender", "nothing", tone="off"), look("store", "1 more copy", tone="good")],
            lines=[line("server", "file-list", tone="second", weight=0.6), line("file-list", "piece-list", tone="second", weight=0.6), line("piece-list", "question", tone="second", weight=0.2),
                   line("question", "store", tone="second", weight=0.2)]),
    ])


#: How long a night is, for the panel's verdict.
NIGHT_HOURS = 8


def _answer(back: bool, changed: int, speed: int):
    if back:
        split = restore()
        hours = line_hours(split[2], speed)
        return book(split), f"All {SERVER_GB:,} GB come back, and the line is busy for {spell(hours)}. What changed yesterday makes no difference.", "warn" if hours > NIGHT_HOURS else "good"
    split = night(changed, changed * NEW_GB / CHANGED_GB)
    on_line, busy = line_hours(split[2], speed), server_hours(changed)
    sent = f"{split[2]:.0f} GB travel in {spell(on_line)}, and the server is busy for {spell(busy)}."
    if max(on_line, busy) > NIGHT_HOURS:
        return book(split), f"{sent} That is longer than a night of {NIGHT_HOURS} hours.", "warn"
    return book(split), f"{sent} It fits into the night.", "good"


WHAT_IF = what_if(
    "Your own server and your own line",
    L(novice="Choose an ordinary night or a restore, how much changes in a day, and how fast your line is. One gigabyte in ten that changes is taken to be new. Find the line that brings "
             "everything back within a night.",
      standard="Choose a night or a restore, the changed files and the speed of the line. A tenth of what changes is new to headquarters. For a restore only the line counts.",
      expert="Backup is bound by change rate and scan time, restore by WAN rate alone. 10% of changed data unique."),
    [("what", "What happens", [("an ordinary night", False), ("a restore of everything", True)], 0),
     ("changed", "Files that change in a day", [("10 GB", 10), ("20 GB", 20), ("30 GB", 30), ("100 GB", 100), ("all 1,000 GB", 1000)], 1),
     ("speed", "The line carries, each hour", [("10 GB", 10), ("40 GB", 40), ("100 GB", 100), ("400 GB, as in one building", 400)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Sent over the line",
    second="Looked up in a list, and known already",
    good="Not opened, or safe at headquarters",
    warn="All of it has to come back",
    ledger={"Not opened": "good", "Read, and headquarters has it": "second", "Over the line": "on"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
