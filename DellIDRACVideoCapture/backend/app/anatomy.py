"""A server without a screen, the chip that films it, and the shelf on which the films lie."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, STARTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("server", "host", "Server, no screen attached", (2, 2, 18, 22), dict(
        novice="The computer that does the real work. Nobody sits in front of it. What it writes on its screen is seen only by the small chip beside it.",
        standard="A PowerEdge server with nothing plugged into its video socket. Its picture goes to the iDRAC all the same.",
        expert="Headless PowerEdge host.")),
    _r("clock", "story", "Time", (2, 27, 18, 9), dict(
        novice="The time in the story. It isn't a part of the server.",
        standard="The time in the story, drawn here and not a part. The films carry the iDRAC's own time, which may differ from the server's.",
        expert="Story time. Videos use the iDRAC time zone.")),
    _r("idrac", "chip", "iDRAC, the management chip", (26, 2, 46, 34), dict(
        novice="A very small computer inside the server. It runs even when the server is switched off or broken. People use it to look after the server from their desk, and it keeps the films.",
        standard="The management chip of the server. It works by itself, whatever the server does, and holds the camera and the films. Filming needs its Enterprise licence.",
        expert="iDRAC9 with the Enterprise license.")),
    _r("camera", "camera", "Camera", (28, 14, 12, 20), dict(
        novice="Not a real camera. It is a program in the small chip that takes a photograph of the server's screen about once a second while the server starts.",
        standard="The program that takes fifty pictures a minute of the server's screen during a start. It can be told to stop when its memory is full or at the end of the server's self-test.",
        expert="Boot capture, 50 fpm; until buffer full or until end of POST."), parent="idrac"),
    _r("crash-film", "film", "Film of the last crash", (44, 5.3, 26, 7), dict(
        novice="A place of its own for the film of the last crash. New starts don't push it out. Only the next crash does.",
        standard="One film, of the last crash. Starts don't touch it, and the next crash replaces it. Dell doesn't say how long it is, nor whether it survives a restart of the iDRAC.",
        expert="Last crash video. Length and persistence across racreset undocumented."), parent="idrac"),
    _r("film-newest", "film", "Newest start", (44, 14, 26, 6.2), dict(
        novice="The film of the last time the server was started. It lies in working memory, which forgets everything when the chip is restarted.",
        standard="The film of the latest start, in the iDRAC's working memory.",
        expert="Boot video, slot 1, RAM."), parent="idrac"),
    _r("film-middle", "film", "The start before", (44, 21, 26, 6.2), dict(
        novice="The film of the start before the last one. Each new start moves the films down by one place.",
        standard="The film of the start before that, in the same memory.",
        expert="Boot video, slot 2."), parent="idrac"),
    _r("film-oldest", "film", "Two starts before", (44, 28, 26, 6.2), dict(
        novice="The oldest film on the shelf. When a new start comes and the shelf is full, this one is thrown away.",
        standard="The oldest of the three films. The next start pushes it out.",
        expert="Boot video, slot 3; next to be overwritten."), parent="idrac"),
    _r("visitor", "story", "Somebody, in the morning", (79, 2, 19, 18), dict(
        novice="The person who finds out in the morning that the server was down. They look at the films from their desk, in a web page of the small chip.",
        standard="Whoever looks after the server. They open the films in the iDRAC's web page under Maintenance, Troubleshooting, Video Capture.",
        expert="Admin with Virtual Console privilege.")),
    _r("basket", "bin", "Taped over or wiped", (79, 26.5, 19, 9.5), dict(
        novice="Drawn here to count the films that are gone. Nothing comes back out of it.",
        standard="Drawn here, not a part: the films of starts that were replaced by newer ones or lost with the working memory. They can't be brought back.",
        expert="Overwritten or lost boot videos. A count.")),
    _r("starts", "count", "The starts of the night, one after the other", (2, 40.5, 43, 13.5), dict(
        novice="One square for each time the server was started that night, from left to right. Green is still on film. Orange was filmed and is gone. Dark hasn't happened yet.",
        standard="Drawn here, not a part: one cell for each start of the night, in order. Green is on film, orange is gone, dark is still to come.",
        expert="Boot sequence 1 to 8: retained green, lost orange."), grid=[STARTS, 1]),
    _r("restart", "button", "Restart the iDRAC", (49, 40.5, 23, 13.5), dict(
        novice="The command that restarts the small chip, and not the server. People use it when its web page is slow. It also empties its working memory.",
        standard="The command that restarts the iDRAC alone. The server goes on running, and the films of the starts are deleted.",
        expert="racreset: host unaffected, boot videos lost.")),
    _r("log", "paper", "Written log", (79, 40.5, 19, 13.5), dict(
        novice="A list of what happened and when, in words. It stays, also after a restart of the chip. But it doesn't show what stood on the screen.",
        standard="The iDRAC's Lifecycle Log. It is made to last and outlives a restart of the iDRAC. In the story it says when the server was off, and not why.",
        expert="Lifecycle Log: persistent, no console content.")),
]

ANATOMY = IdeaAnatomy(
    id="idrac-video", name="iDRAC9 video capture", tagline="Films of a server's last three starts and its last crash",
    height=56, left_caption="The server", right_caption="The morning after",
    kind_labels={"host": "the server", "story": "from the story, not a part", "chip": "management chip", "camera": "what takes the pictures", "film": "places for films", "bin": "films that are gone",
                 "count": "a count, not a part", "button": "a command", "paper": "what is written down"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A server usually has no screen, and nobody is there when it breaks down at night. But it has a small second computer inside, the iDRAC, that sees the picture a screen would show. It keeps a "
               "film of the last crash and films of the last three starts. That is often just enough to find out in the morning what happened. Two things are easy to miss. A server in trouble tries again and "
               "again, and the fourth start tapes over the first. And the films of the starts are in working memory, so they are all gone once somebody restarts the small computer.",
        plain="The small computer inside a server films what its screen would show: the last three starts and the last crash. A fourth start tapes over the first. Restarting the small computer wipes the "
              "films of all starts, so look at them before you restart anything.",
        standard="The iDRAC9 in a PowerEdge server takes fifty pictures a minute while the server starts and keeps the films of the last three starts and of the last crash. So a message can be read in the morning "
                 "that stood on no screen at night. The films of the starts are in working memory: the fourth start replaces the first, and a restart of the iDRAC deletes them all.",
        technical="iDRAC9 Enterprise: boot capture at 50 frames a minute, three boot videos in RAM, newest first, and one crash video. Modes: disabled, until buffer full, until end of POST. An iDRAC reset deletes the boot videos.",
        expert="Three boot videos in RAM plus the last crash video. Watch them before racreset; a boot loop overwrites from boot 4 on."),
    stats=[Stat(label="Films of starts", value="the last 3"), Stat(label="Film of a crash", value="the last one"), Stat(label="Pictures", value="50 a minute, played at 1 a second"),
           Stat(label="Kept in", value="working memory, for the starts"), Stat(label="Lost", value="when the iDRAC is restarted"), Stat(label="Licence", value="Enterprise")],
)
