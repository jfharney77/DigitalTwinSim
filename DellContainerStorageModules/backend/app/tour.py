"""The resiliency module's tour: a silent server, a witness, and a day on which nothing is done."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "the-array-knows"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk through one bad night: a server stops answering, and somebody has to find out whether it is dead.",
            standard="Seven stops around one silent server and the four databases that were running on it.", expert="Node loss with StatefulSets: who validates the fence?"),
    beats=[
        beat("three-and-twelve", "Three servers, twelve databases", "Twelve databases, twelve disks", ["server-1", "server-2", "server-3", "array"], dict(
            novice="Three servers in the middle run four databases each. Their data lies below, in a storage box they all share. Each database has a disk of its own there.",
            standard="Three servers with four databases each, and below them the shared array with a disk for every database.", expert="3 nodes, 12 volumes, one array."), ms=20_000),
        beat("one-exception", "Kubernetes and its one exception", "Kubernetes keeps them running", ["kubernetes", "server-1", "server-2", "server-3"], dict(
            novice="At the top is Kubernetes, which decides what runs where. When a server disappears it starts the programs elsewhere, but not a database. If the old copy were still writing, two copies would ruin the disk.",
            standard="Kubernetes starts lost programs elsewhere, except for databases with their own disk. It won't risk two copies on one disk.", expert="At-most-one semantics for StatefulSets.")),
        beat("silence", "A server stops answering", "One server falls silent", ["kubernetes", "server-2", "disks-2", "person"], dict(
            novice="Server 2 has gone silent. Its four databases are in orange, because nobody knows what they are doing. Is the server dead, or is only its line broken? From up here the two look the same. So someone is telephoned "
                   "in the middle of the night.",
            standard="Server 2 no longer answers. Kubernetes can't tell a dead server from a broken line, so four databases stay in doubt and an administrator is called.",
            expert="NotReady: dead or partitioned? Kubernetes can't tell; admin paged."), whole=True, ms=26_000,
             question=question(L, dict(novice="Suppose somebody finds out that the silent server is still writing to its disks. Should its databases be started on another server?",
                                       standard="A silent server is still writing to its disks. Should its databases be started elsewhere?", expert="NotReady node, live I/O. Fail over?"),
                               [(dict(novice="Yes, at once, because every minute without them costs money", standard="Yes, at once", expert="Yes, force it"), False),
                                (dict(novice="No, because then two copies would write to the same disk", standard="No, or two copies write to one disk", expert="No, split brain"), True),
                                (dict(novice="Yes, but give each of them a new, empty disk", standard="Yes, with new disks", expert="Yes, on fresh volumes"), False)],
                               dict(novice="The server isn't dead, it only can't be heard. A second copy would ruin the data, and on a new disk the database would have no data at all.",
                                    standard="It is alive and at work. A second copy on the same disk ruins the data, and a new disk has none.",
                                    expert="Two writers corrupt the volume; fresh volumes are empty."))),
        beat(SIGNATURE_STEP_ID, "The array knows", "The module asks the array", ["module", "record", "server-2", "disks-2"], dict(
            novice="Here is the same night with Dell's module, on the right. It sends its question down and not across. The silent server can't answer. The storage box below can, because nothing gets onto a disk without passing "
                   "through it. It says that the server isn't connected and that nothing is being written. Now somebody knows, and nobody had to get out of bed for it.",
            standard="The module asks the array and not the server. Every write passes through the array, so it knows whether server 2 is still at work. It answers that the server isn't connected and that nothing is being written. "
                     "That is the one fact that Kubernetes was missing.",
            expert="Ask the storage, not the node: no host connection, no recent I/O. That settles dead against partitioned."), whole=True, ms=36_000),
        beat("lock-the-door", "First the lock, then the move", "Cut off first, then deleted", ["module", "server-2", "disks-2"], dict(
            novice="Even so the module takes no chances. It has the server locked out of the four disks first. The line between them is gone. If the server wakes up now, it can do no harm.",
            standard="Server 2 loses its access to the four disks before its databases are deleted. A server that comes back can't write any more.", expert="Fence before force-delete."), whole=True, ms=20_000),
        beat("on-the-others", "Two here, two there", "Started on the other two", ["server-1", "server-3", "disks-2"], dict(
            novice="The four databases start again on the other servers, in blue, and find their own disks. All twelve are working. Each server now has six to carry, so there must be room.",
            standard="Two go to server 1 and two to server 3, on their old disks. All twelve work, with six on each server.", expert="2 + 2 rescheduled on the same volumes; needs spare capacity."), whole=True, ms=20_000),
        beat("hands-off", "The day when nothing is right", "Another day, and this server is alive", ["module", "record", "server-2", "person"], dict(
            novice="On another day the server is silent and still writing. The array says so, and the module leaves it alone. It looks as if it had failed, and it has just saved four disks. Somebody has to come and mend the line. On the first page you "
                   "can try what else might go silent.",
            standard="This time the array still sees writes, so the module does nothing, and a person has to repair the line. It depends on the array's answer in both cases. Try the other cases under the map on the first page.",
            expert="Live I/O: abort. The safe outcome still needs an admin."), ms=26_000),
    ],
)
