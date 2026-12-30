"""The DLm8700's tour: up to the step where thrown away tapes free nothing, and what that is good and bad for."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "thrown-away-and-still-there"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through a tape library with no tape in it, to see what throwing a tape away means there.",
            standard="Seven stops through a library that plays tape on disk, up to the night when tapes are thrown away.", expert="DLm8700: emulation, scratch and reclaim."),
    beats=[
        beat("a-mainframe-and-its-tapes", "An old program asks for a tape", "Programs that write to tape", ["mainframe"], dict(
            novice="On the left is a mainframe, the kind of computer that banks run on. Its night programs were written to store things on tape, and they still ask for one.",
            standard="A mainframe on the left, with nightly jobs that write to tape. Nobody wants to rewrite them, so everything to its right has to behave like tape.",
            expert="z/OS batch writing tape. The rest has to emulate."), ms=20_000),
        beat("drives-that-are-not-there", "Thousands of drives, and none", "3,072 tape drives, none of them real", ["engines", "robot", "real-drives"], dict(
            novice="These six computers each say: I am 512 tape machines. The mainframe believes them. Below, in outline, is what a real tape library would have, an arm, shelves and drives. None of "
                   "it is there.",
            standard="Six engines answer as 512 drives each, so the mainframe sees 3,072. Below, in outline, are the robot, shelves and drives of a real library. The count of real drives is zero.",
            expert="6 × 512 emulated, 0 physical."), whole=True, ms=24_000),
        beat("a-tape-is-a-file", "A tape is a file", "Every tape is a file", ["storage", "folder"], dict(
            novice="So where does the data go? To ordinary disks. Each tape is one file, and each square here is 5 TB of them.",
            standard="Each tape is one file on the storage at the right. The grid is the whole library, 5 TB to a square.", expert="One file per VOLSER; grid cell 5 TB."), ms=18_000),
        beat("a-month-later", "A month later", "A month of tapes", ["folder", "fullness"], dict(
            novice="After a month there are 300 TB of tapes, in blue, and 200 TB of free room. Tomorrow the oldest 120 TB will no longer be needed, and the mainframe will mark them as "
                   "thrown away.",
            standard="300 TB in use and 200 free. Tomorrow the tape manager will mark the oldest 120 TB as scratch, which is what tape people call a tape that may be written over.",
            expert="300 active, 200 free. Next: 120 TB scratched."), whole=True, ms=24_000,
             question=question(L, dict(novice="Tomorrow 120 TB of tapes are marked as thrown away. How much room does that free on the disks at that moment?",
                                       standard="The tape manager marks 120 TB as scratch. How much disk space is freed at that moment?", expert="120 TB scratched: free space delta?"),
                               [(dict(novice="120 TB, the size of the tapes", standard="120 TB", expert="+120 TB"), False),
                                (dict(novice="Nothing at all", standard="None", expert="0"), True),
                                (dict(novice="It depends on the kind of tape machine", standard="It depends on the tape type", expert="Depends on device type"), False)],
                               dict(novice="Only a mark in a list has changed. The files are still on the disks with everything in them.",
                                    standard="Scratch is a mark on the tape. The file keeps its data until the library erases it.", expert="Status change; no erase, no reclaim."))),
        beat(SIGNATURE_STEP_ID, "Thrown away, and still there", "Thrown away, and still there", ["tape-list", "folder"], dict(
            novice="Compare the two ends of the picture. On the left the list says 120 TB thrown away. On the right those squares have turned yellow, and the number under them still says 200 TB "
                   "free. With real tape this habit costs nothing, because a cartridge nobody needs just stays on its shelf. The library plays its part so well that it copies this too, and here "
                   "the shelf is a disk that somebody paid for.",
            standard="The list on the left says 120 TB released. On the right the squares have only changed colour, and 200 TB are free as before. On a shelf a scratched tape costs nothing. Here "
                     "it is a file that keeps its place, because the library follows the habits of tape to the letter.",
            expert="Catalog: 120 TB scratched. File system: unchanged, 200 TB free. Faithful emulation includes the reclaim semantics."), whole=True, ms=36_000),
        beat("a-mistake-undone", "What it is good for", "One of them was a mistake", ["folder"], dict(
            novice="Ten days later somebody finds that one of those tapes was thrown away by mistake. It is still among the yellow ones, with everything in it.",
            standard="Ten days on, a tape scratched by mistake is still there with its data. The yellow squares are a safety net as well as a waste.", expert="An erroneous scratch is still recoverable here."),
             whole=True, ms=18_000),
        beat("the-oldest-go-first", "And then they are gone", "Room is needed, and the oldest go", ["folder", "fullness"], dict(
            novice="New tapes keep coming. When the bar reaches 85% the library erases the oldest yellow ones, and those can't be brought back. Nobody chooses the day. You can play with the amounts under "
                   "the map on the first page.",
            standard="At 85% full the library starts to erase, the oldest first, until it is back at 80%. That is final, and the day depends on how much is written. Try other amounts under the map on "
                     "the first page.",
            expert="Space policy trips at 85%, reclaims 5%, oldest first. Irreversible."), whole=True, ms=26_000),
    ],
)
