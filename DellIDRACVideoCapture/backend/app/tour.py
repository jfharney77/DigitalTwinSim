"""The tour: up to the line that nobody saw, and the click that wipes the films."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-line-nobody-saw"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one bad night of a server, to find out what can still be seen of it in the morning.",
            standard="Seven stops, from the crash at two to the person who comes at eight, and the one click that undoes it all.", expert="iDRAC9 boot and crash capture, and what a reset costs."),
    beats=[
        beat("no-screen", "A computer without a screen", "A server that nobody is looking at", ["server"], dict(
            novice="On the left is a server, a computer that works in a locked room. It has no screen. If it breaks down at night and writes the reason on a screen, nobody is there to read it.",
            standard="On the left is a server in a locked room, with no screen attached. Whatever it writes at night is written for nobody.",
            expert="Headless server, left."), ms=18_000),
        beat("the-chip-looks-on", "The small chip looks on", "The chip that sees the picture", ["camera", "crash-film", "film-newest", "film-middle", "film-oldest"], dict(
            novice="But inside the server sits a small second computer, the iDRAC, and it sees that picture. While the server starts, it takes a photograph about once a second. It has room for three films of "
                   "starts, and one place for the film of a crash.",
            standard="The iDRAC, the server's management chip, sees the picture and takes fifty photographs a minute while the server starts. It keeps the last three starts and, apart from them, the last crash.",
            expert="Boot capture at 50 fpm, three boot slots, one crash slot."), whole=True),
        beat("crash-at-two", "Two in the morning", "The crash, and a first try", ["server", "camera", "crash-film", "film-newest"], dict(
            novice="The server crashes, and the film of that is put in its own place, in blue. Then the server tries to start again, and that is a film as well, in green.",
            standard="The crash goes to its own place, in blue. The first try to start again is the first green film.", expert="Crash video stored; boot 1 in slot 1."), whole=True, ms=20_000),
        beat("five-taped-over", "Only three films fit", "Five more, and five are taped over", ["film-oldest", "basket", "starts"], dict(
            novice="The server needs eight tries. Look at the row of squares at the bottom. The first five are orange, because their films were thrown away to make room. Three are left.",
            standard="Eight tries, and room for three films. The first five were pushed out, in orange. That is the price of a short memory: the start right after the crash is the first to go.",
            expert="FIFO over three: boots 1 to 5 lost."), whole=True, ms=24_000),
        beat("before-you-touch-it", "Eight in the morning", "Five more, and five are taped over", ["visitor", "idrac", "restart"], dict(
            novice="Now somebody comes to work. The server is running again. The small chip answers slowly this morning, and a web page that hangs is annoying.",
            standard="At eight somebody sits down to find out what happened. The server is up. The iDRAC is slow to answer this morning.", expert="08:00, host up, iDRAC UI sluggish."), whole=True, ms=24_000,
             question=question(L, dict(novice="The server crashed in the night, and the small chip that watches it is slow this morning. What should be done first?",
                                       standard="A server crashed in the night, and its iDRAC is slow this morning. What do you do first?", expert="Host crashed overnight, iDRAC sluggish. First action?"),
                               [(dict(novice="Restart the small chip, so that it is quick again", standard="Restart the iDRAC", expert="racreset"), False),
                                (dict(novice="Look at the films, slow or not", standard="Look at the films", expert="Replay the captures"), True),
                                (dict(novice="Restart the server, to be on the safe side", standard="Restart the server", expert="Reboot the host"), False)],
                               dict(novice="The films of the starts are forgotten when the small chip restarts, and another start of the server would push out one more of them. Looking changes nothing.",
                                    standard="A restart of the iDRAC deletes the films of the starts, and another start of the server pushes out the oldest. Looking costs nothing.",
                                    expert="racreset drops the boot videos; a reboot overwrites one. Look first."))),
        beat(SIGNATURE_STEP_ID, "The line nobody saw", "Somebody reads the line", ["crash-film", "visitor", "log"], dict(
            novice="They open the blue film. On the last picture stands the line that the server wrote at two o'clock, on a screen that was never there. The log below only says that it was off for half an hour. "
                   "The film says why, six hours later.",
            standard="They open the film of the crash, and on its last picture is the message. It stood for a moment, six hours ago, on a screen that doesn't exist. The log knows the time, and the film knows the reason.",
            expert="Crash video replayed: the message is readable six hours on, with no monitor ever attached."), whole=True, ms=34_000),
        beat("one-click-too-early", "One click too early", "Or the chip is restarted first", ["restart", "idrac", "basket", "starts"], dict(
            novice="And this is the same morning with the chip restarted first. All the squares are orange. The films of the starts lay in a memory that forgets when it is restarted. Nobody knows whether the blue one "
                   "is still there, because Dell doesn't say. So look first, and restart afterwards.",
            standard="The same morning with the restart first: no start of that night is on film any more, and Dell doesn't say what becomes of the film of the crash. The log is left. Look first, then restart.",
            expert="racreset first: 0 of 8 boots retained, crash video undocumented. Order matters."), whole=True, ms=26_000),
    ],
)
