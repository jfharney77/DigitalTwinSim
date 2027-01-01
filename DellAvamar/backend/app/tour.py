"""The tour: a full copy that sends almost nothing, and the day all of it comes back."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "do-you-know-this-one"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A short walk along a thin line, to see how a full copy fits through it every night, and why it doesn't fit on the way back.",
            standard="Seven stops: the first night, the second, a film everybody was sent, and a fire.", expert="Avamar: source dedupe on the way in, none on the way out."),
    beats=[
        beat("a-thin-line", "A full server and a thin line", "A full server at the end of a thin line", ["server", "wire", "store"], dict(
            novice="On the left is a branch office's server. Headquarters is on the right, where copies are kept. The line between them is thin. To send everything would take more than "
                   "a day, and you would like a copy every night.",
            standard="1,000 GB on the left, the store on the right, and a line of 40 GB an hour between them. A plain full copy would need 25 hours.",
            expert="1 TB, 40 GB/h, 25 h for a naive full."), ms=20_000),
        beat("two-lists", "Two lists at the door", "Two lists at the door", ["file-list", "piece-list", "sender"], dict(
            novice="On the server sits a small program with two lists. One is of files, the other of pieces of files. Tonight both are still empty.",
            standard="The program on the server keeps a list of files and a list of pieces. It works on the server, before anything reaches the line.",
            expert="File cache and hash cache, client side."), whole=True, ms=18_000),
        beat("the-long-first-night", "The long first night", "The first night: most of it travels", ["server", "wire", "store"], dict(
            novice="The first time, almost everything has to go. The yellow squares travel, and the line is busy for more than seventeen hours. The blue ones stay here, because other servers with the "
                   "same Windows have already sent them.",
            standard="The first copy: 700 GB in yellow travel for 17.5 hours. 300 GB in blue were known from other machines.",
            expert="Initial full: 700 GB sent, 300 GB deduplicated."), whole=True, ms=26_000,
             question=question(L, dict(novice="The next night, headquarters gets another complete copy. Since yesterday, 20 of the 1,000 gigabytes have changed. How much goes over the line?",
                                       standard="Second night, another full backup. 20 of 1,000 GB have changed. How much crosses the line?", expert="Second full, 20 GB changed. Bytes on the wire?"),
                               [(dict(novice="All 1,000 gigabytes, since it is a complete copy", standard="1,000 GB", expert="1 TB"), False),
                                (dict(novice="The 20 gigabytes that have changed", standard="20 GB", expert="20 GB, the changed files"), False),
                                (dict(novice="About 2, because headquarters knows most pieces of those as well", standard="About 2 GB", expert="About 2 GB of new chunks"), True)],
                               dict(novice="In a changed file most pieces are still the old ones, or somebody else has sent them. Only pieces nobody has seen need to travel.",
                                    standard="Most pieces of a changed file are old, or came from another machine. In this story a tenth is new.", expert="Chunk-level, global dedupe on the changed 2%."))),
        beat(SIGNATURE_STEP_ID, "Do you know this one?", "The second night: do you know this one?", ["file-list", "piece-list", "question", "store"], dict(
            novice="Look at the server now. It is nearly all green: those files are on the first list, and nobody opened them. For the rest, the program asks headquarters: do you know this one? It "
                   "sends only a short number, and the answer is nearly always yes. One yellow square is left at the top. It is on the line for three minutes, and headquarters has another "
                   "complete copy.",
            standard="980 GB are ruled out by the first list and 18 GB by the question. The question is 20 bytes long, and the piece it asks about up to 64 KB. What is left is 2 GB, three minutes "
                     "of the line, for a full backup of 1,000 GB.",
            expert="98% file-cache hits, 1.8% known chunks, 0.2% sent. A full in three minutes of WAN."), whole=True, ms=38_000),
        beat("sent-once-for-all", "Sent once, for everybody", "A film that headquarters already has", ["question", "store", "other-branches"], dict(
            novice="On Monday the whole company got the same film. Another branch has sent it already, so this one only says its number and gets a yes.",
            standard="A film that all branches received travels once. Every other branch only asks.", expert="Global dedupe across clients."), whole=True, ms=18_000),
        beat("all-of-it-comes-back", "All of it comes back", "The server burns down, and all of it comes back", ["store", "wire", "sender", "server"], dict(
            novice="Then the branch burns down. The new server is empty and has nothing to compare with, so every gigabyte travels. The same line that needed three minutes a night now "
                   "needs 25 hours. If a branch can't wait that long, it needs a store of its own.",
            standard="A restore isn't deduplicated: 1,000 GB, 25 hours. Dell's own remedy is a small store in the branch. Whoever plans the backup has to plan this day too.",
            expert="Restore: 1 TB, 25 h. If the RTO is shorter, put a server on site."), whole=True, ms=28_000),
        beat("quick-again", "One slow night, then quick again", "The night after: all read, nothing sent", ["server", "question", "store"], dict(
            novice="The lists burned too. The next night everything is opened once more, and headquarters knows all of it. After that it is quick again. Try your own line under the map on the "
                   "first page.",
            standard="Without the lists everything is read, for 10.5 hours, and nothing is sent. The panel on the first page works out your own line.",
            expert="Cold caches: full read, zero sent."), whole=True, ms=18_000),
    ],
)
