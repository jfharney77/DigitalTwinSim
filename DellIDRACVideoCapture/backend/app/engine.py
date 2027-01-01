"""Eight starts in one night, and a memory that holds the films of three.

The ledger splits the eight starts into those still on film, those whose film is
gone and those that haven't happened yet. A restart of the iDRAC empties the lot.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import KEPT, PICTURES_PER_MINUTE, PLAYED_PER_SECOND, START_MINUTES, STARTS
from .leveling import L

ACT_PHASE = "night-film"
ACT_TITLE = "Crash at two, eight tries, and somebody comes at eight"
INTRO = L(
    novice="Every server of this kind has a small second computer inside that watches over it. It can see what the server would show on a screen, and it keeps short films of it. Follow one bad night, and see "
           "which films are still there in the morning, and what wipes them all out.",
    standard="The iDRAC, the management chip in a PowerEdge server, films the last three starts and the last crash. The films of the starts are in its working memory. Follow a night with eight starts, "
             "and then the one click that empties the shelf.",
    expert="iDRAC9 boot capture: three boot videos in RAM plus the last crash video. Retention across boot loops and racreset.")


def films(done: int, *, filming: bool = True, chip_restarted: bool = False, total: int = STARTS) -> tuple[int, int, int]:
    """Starts on film, starts whose film is gone or was never made, starts still to come."""
    on_film = min(done, KEPT) if filming and not chip_restarted else 0
    return on_film, done - on_film, total - done


def pictures(minutes: float) -> int:
    return round(minutes * PICTURES_PER_MINUTE)


def playing_seconds(minutes: float) -> float:
    return pictures(minutes) / PLAYED_PER_SECOND


def book(parts: tuple[int, int, int]):
    return ledger("The eight starts of the night", "starts", [("On film", parts[0]), ("Gone, or never filmed", parts[1]), ("Still to come", parts[2])], "All starts of the night", "arithmetic")


SHELF = ("film-newest", "film-middle", "film-oldest")


def _step(label: str, when: str, done: int, prose: dict[str, str], *, clock: str, server: tuple[str, str], camera: bool, crash: tuple[str, str] = ("is there", "second"), restarted: bool = False,
          visitor: tuple[str, str] = ("", "off"), hold: int = 3) -> dict:
    parts = films(done, chip_restarted=restarted)
    on_film, gone, coming = parts
    looks = [look("server", server[0], tone=server[1]), look("clock", clock, tone="on"), look("crash-film", *crash),
             look("starts", f"{on_film} on film, {gone} gone" if gone else f"{on_film} on film", tone="warn" if gone else "good", cells=[("warn", gone), ("good", on_film)]),
             look("log", "says when", tone="on"), look("camera", "filming" if camera else "idle", tone="on" if camera else "off")]
    for i, place in enumerate(SHELF):
        there = i < on_film
        looks.append(look(place, f"start {done - i}" if there else "empty", tone="good" if there else "off"))
    lines = []
    lit = ["server", "clock", "crash-film", "starts", "log", "idrac", *SHELF]
    if camera:
        lit.append("camera")
        lines += [line("server", "camera", tone="on", weight=0.5), line("camera", "film-newest", tone="good", weight=0.5)]
    if gone:
        lit.append("basket")
        looks.append(look("basket", f"{gone} film{'s' if gone != 1 else ''}", tone="warn"))
        if camera:
            lines.append(line("film-oldest", "basket", tone="warn", weight=0.5))
    if visitor[0]:
        lit.append("visitor")
        looks.append(look("visitor", *visitor))
    if restarted:
        lit.append("restart")
        looks.append(look("restart", "pressed", tone="warn"))
        lines.append(line("restart", "idrac", tone="warn", weight=0.6))
    elif visitor[0]:
        lines.append(line("crash-film", "visitor", tone="second", weight=0.6))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("first start after the crash", "on film" if on_film == done else "gone"), readout("film of the crash", "Dell doesn't say" if restarted else "kept")])


def simulate() -> list[IdeaState]:
    minutes, seconds = divmod(round(playing_seconds(START_MINUTES)), 60)
    return number([
        step(L, SETUP, "A server that nobody is looking at", dict(
            novice="A server is a computer without a screen. It stands in a locked room and works. If it would like to say something, it writes it on a screen that isn't there.",
            standard="A server in a locked room, with no screen connected. It still makes a picture, as any computer does, and that picture goes to nobody.",
            expert="Headless host, video output with no monitor attached."),
             when="any evening", lit=["server"], looks=[look("server", "running")]),
        step(L, SETUP, "The chip that sees the picture", dict(
            novice="Inside is a second, very small computer, called iDRAC. It is always on, and people use it to look after the server from their desk. The server's picture passes through it. So it can take "
                   f"{PICTURES_PER_MINUTE} photographs a minute while the server starts and string them together. It has four places for such films: three for starts and one for a crash.",
            standard=f"The iDRAC, the management chip, sees the server's picture so that people can look at it from afar. While the server starts, it takes {PICTURES_PER_MINUTE} pictures a minute. There are places for the films of "
                     f"three starts and for one of the last crash. A start of {START_MINUTES} minutes makes {pictures(START_MINUTES)} pictures, and playing them takes {minutes} minutes and {seconds} seconds.",
            expert=f"iDRAC9 taps the console video: {PICTURES_PER_MINUTE} fpm on boot, playback at 1 fps, three boot slots plus one crash slot."),
             when="the same evening", lit=["server", "idrac", "camera", "crash-film", *SHELF],
             looks=[look("camera", "ready"), look("crash-film", "empty", tone="off"), *[look(f, "empty", tone="off") for f in SHELF]],
             lines=[line("server", "camera", moving=False)]),
        _step("The crash, and a first try", "02:00", 1, dict(
            novice="At two o'clock the server breaks down. On its last picture stands a line that would explain everything. The little computer keeps the film of it, in blue. Then the server starts again, and "
                   "that is filmed too, in green.",
            standard="At two the server crashes, and the film of that, with the line that explains it, goes to its own place, in blue. The server starts again by itself, and the first start is filmed, in green.",
            expert="Crash at 02:00: crash video stored. Boot 1 captured."),
              clock="02:00", server=("crashed", "warn"), camera=True),
        _step("Two more tries", "02:10", 3, dict(
            novice="It doesn't get up. It tries a second time and a third. Each try is a new film, and now the three places are full.",
            standard="The server fails to come up and tries twice more. Three starts, three films, and the shelf is full.",
            expert="Boots 2 and 3 captured; all three slots in use."),
              clock="02:10", server=("starting", "on"), camera=True),
        _step("Five more, and five are taped over", "02:30", STARTS, dict(
            novice="Five more tries. For each new film the oldest is thrown away, in orange. At last, at the eighth try, the server stays up. Only the films of the last three tries are left, and the first ones, "
                   "right after the crash, are gone.",
            standard="Five more starts, and each new film pushes out the oldest. The eighth start succeeds. Tries six, seven and eight are on film, and the first five are gone, among them the one right after the crash.",
            expert="Boots 4 to 8: FIFO over three slots. 1 to 5 overwritten; boot 8 completes."),
              clock="02:30", server=("running", "on"), camera=True),
        _step("Somebody reads the line", "08:00", STARTS, dict(
            novice="At eight somebody comes to work. The written log says only that the server was off for half an hour. Then they open the film of the crash, and on its last picture stands the line. Nobody was "
                   "there at two o'clock, and there was no screen, and still it can be read.",
            standard="At eight somebody opens the film of the crash and reads the line that stood on a screen that wasn't there, six hours earlier. The written log only says when the server was off. The film says why.",
            expert="08:00: crash video replayed, the panic message is legible. The Lifecycle Log has timestamps only."),
              clock="08:00", server=("running", "on"), camera=False, visitor=("reads it", "second"), hold=5),
        _step("Or the chip is restarted first", "08:00, the other way", STARTS, dict(
            novice="Here is the same morning with one click more. The little computer is slow today, so somebody restarts it first, as one does. Its films of the starts were in its working memory, and that is "
                   "empty after a restart. All three are gone. Whether the blue film survives, Dell doesn't say.",
            standard="The same morning, but the iDRAC is slow, and somebody restarts it before looking. The films of the starts were in its working memory, and all three are gone. Dell doesn't say whether the film "
                     "of the crash survives. Only the written log is sure to be there.",
            expert="racreset first: boot videos in RAM are lost. Crash video persistence is undocumented. The Lifecycle Log remains."),
              clock="08:00", server=("running", "on"), camera=False, crash=("not known", "off"), restarted=True, visitor=("too late", "warn"), hold=4),
    ])


def _answer(done: int, first: str, filming: bool):
    parts = films(done, filming=filming, chip_restarted=first == "restart")
    on_film, gone, _ = parts
    if not filming:
        said, tone = "No start was filmed, because filming is switched off.", "off"
    elif first == "restart":
        said, tone = f"The restart of the iDRAC has wiped the film{'s' if done != 1 else ''} of {'the one start' if done == 1 else f'all {done} starts'} so far.", "warn"
    elif gone:
        said, tone = f"The last three starts are on film. The first {'one is' if gone == 1 else f'{gone} are'} taped over, and with {'it' if gone == 1 else 'them'} the start right after the crash.", "warn"
    else:
        said, tone = f"{'The one start' if done == 1 else f'All {done} starts'} so far {'is' if done == 1 else 'are'} on film, the first one after the crash too.", "good"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Come earlier, or press the wrong button",
    L(novice="Choose after which of the eight starts somebody comes to look, what that person does first, and whether the filming is switched on. Look for the last moment at which nothing is lost yet.",
      standard="Choose after which start somebody looks, what they do first, and whether starts are filmed at all. The first film is lost with the fourth start.",
      expert="Boots elapsed, first action, capture on or off. Loss begins at boot 4."),
    [("done", "Somebody comes after start", [(str(n), n) for n in range(1, STARTS + 1)], STARTS - 1),
     ("first", "And does this first", [("Looks at the films", "look"), ("Restarts the iDRAC", "restart")], 0),
     ("filming", "Filming of starts", [("Until the end of the self-test", True), ("Disabled", False)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="At work now, and the log that stays",
    second="The film of the crash, and who reads it",
    good="A start on film",
    warn="The crash, or films that are gone",
    off="Empty, idle or not known",
    ledger={"On film": "good", "Gone, or never filmed": "warn", "Still to come": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
