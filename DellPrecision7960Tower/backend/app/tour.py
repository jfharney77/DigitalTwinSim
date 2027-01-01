"""The 7960 Tower's tour: one day from the safe and back, and then the drive that nobody thought of."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-project-goes-in-the-safe"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one working day of a fast computer whose project sleeps in a safe.",
            standard="Eight stops through a day with the Precision 7960 Tower, whose project spends the night in a safe.", expert="Precision 7960: removable project drives, a day in the life."),
    beats=[
        beat("drives-at-the-front", "A computer with its drives at the front", "A computer with its drives at the front", ["front", "processor", "graphics"], dict(
            novice="This is a desk computer for heavy work, drawn as blocks. On the right is what does the work: a processor, memory and graphics cards. On the left, right behind the front, are four small bays for the drives that "
                   "keep the files. Each drive slides out on a tray.",
            standard="The Precision 7960 Tower, seen from the side. The processor, memory and graphics cards are on the right. The drives are right behind the front, on trays that slide out.", expert="7960 Tower: front NVMe carriers left, compute right."),
             ms=20_000),
        beat("three-drives", "One stays, two travel", "One drive for the system, two for the project", ["safe", "front"], dict(
            novice="The top drive holds Windows and the programs. The next two bays are for a film that nobody outside may see yet. It has spent the night in the safe on the left.",
            standard="Bay 1 holds the system. Bays 2 and 3 belong to the project, a film under contract, and it has spent the night in the safe.", expert="Bay 1 boot, bays 2 and 3 project, currently off-machine."), whole=True, ms=20_000),
        beat("morning", "Out of the safe, into the front", "The drives go in, then the power", ["safe", "bay-2", "bay-3"], dict(
            novice="At eight, two drives go from the safe into the computer. That is the whole film, 5,000 gigabytes, and it is there at once. To copy as much over the network would take more than an hour.",
            standard="Two drives with 5,000 GB slide in before the power comes on. Copying that over the 10 Gb/s port would take at least 67 minutes.", expert="Seat both carriers, power on. Saves a 67-minute copy at 10 Gb/s."), whole=True, ms=20_000),
        beat("all-day", "All day beside the processor", "A day at full speed", ["bay-2", "bay-3", "processor", "graphics"], dict(
            novice="All day the film is read from drives inside the computer. Nobody waits for a network. That is the reason for keeping it here and not on a server far away.",
            standard="The project is read from drives inside the machine all day. No network is involved, and that is what this way has over a thin client.", expert="Local NVMe throughput all day, versus a remote desktop."), whole=True, ms=18_000),
        beat("shut-down", "First switch off, then pull", "Shut down before anything is pulled", ["bay-2", "bay-3", "lock"], dict(
            novice="At six the film is closed and the computer is switched off. Dell's manual asks for that before a drive is taken out. Then the front is unlocked, and the safe is waiting.",
            standard="The project is closed, the machine is shut down as Dell's manual asks, and the front is unlocked. Next the two drives go in the safe.", expert="Clean shutdown, bezel open. Carriers next."), whole=True, ms=24_000,
             question=question(L, dict(novice="In a moment both project drives will be locked in the safe. What may still be on the computer then?", standard="The two project drives are about to be locked away. What may still be on the workstation after that?",
                                       expert="Project volumes gone: what may remain on the host?"),
                               [(dict(novice="Nothing at all, because the whole film was on those two drives", standard="Nothing at all", expert="Nothing"), False),
                                (dict(novice="Copies of parts of it, which the programs left on the other drive", standard="Copies that the programs left on the system drive", expert="Derived data on the boot drive"), True),
                                (dict(novice="The whole film, because Windows keeps a copy of everything", standard="The whole project, as a copy kept by Windows", expert="A full copy"), False)],
                               dict(novice="Programs write previews and temporary files while they work, and most put them on the drive with Windows.",
                                    standard="Previews, cache and temporary files usually land on the system drive, and that one hasn't moved.", expert="Media cache, temp and page file default to the system volume."))),
        beat(SIGNATURE_STEP_ID, "The project goes in the safe", "The project goes in the safe", ["safe", "front", "left"], dict(
            novice="Both drives are in the safe now, drawn in green, and the whole film is with them. The two bays are empty. Somebody who breaks in tonight finds a fast computer without its film. But look at the top bay. It "
                   "is orange. That drive stayed where it was, and all day the programs have been writing small copies on it.",
            standard="All 5,000 GB of the project are in the safe, and the two bays are empty. That is what this front is for. One bay has turned orange, though. The system drive stayed, and there are 210 GB of copies on it.",
            expert="5,000 of 5,000 GB off the machine. Boot drive still in bay 1 with 210 GB of derived data."), whole=True, ms=36_000),
        beat("what-stayed", "The list of what stayed", "What stayed behind", ["bay-1", "left"], dict(
            novice="Most of it is previews, ready-made pictures that the program keeps so that it can show the film quickly. The rest is temporary files. In this story it comes to 210 gigabytes. It isn't the film, and it is enough to show somebody what the film looks like.",
            standard="200 GB of previews and cache, and 10 GB of temporary files and page file. The sizes are made up, and the places are where these programs usually write.", expert="200 GB cache, 10 GB temp and page file; sizes illustrative."), whole=True),
        beat("nothing-left", "The way out, and its price", "The next evening, the system drive goes too", ["safe", "bay-1", "left"], dict(
            novice="The top drive slides out as well. If it goes in the safe too, nothing is left on the desk. But then the computer can't start in the morning until somebody opens the safe. On the first page you can try "
                   "which choices leave something behind.",
            standard="With the system drive in the safe as well, nothing is left. The price is a computer that nobody can start before the safe is opened. Try the other ways under the map on the first page.",
            expert="Pull the boot carrier: zero residue, no boot. Try the alternatives on the first page."), ms=26_000),
    ],
)
