"""The tour: from a hundred million lists to thirty strips from the cellar."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "thirty-from-the-cellar"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk through a search that looks for meaning, with short notes upstairs and long lists in the cellar.",
            standard="Six stops: why the lists do not fit into memory, what the notes get wrong, and what puts it right.", expert="BBQ, HNSW and rescoring, step by step."),
    beats=[
        beat("numbers-for-meaning", "Meaning, written as numbers", "Every passage becomes a list of numbers", ["files", "cellar"], dict(
            novice="On the left are the company's files. Every paragraph in them has been turned into a thousand numbers that stand for what it means. The lists lie in the cellar, on "
                   "disk. There are a hundred million of them.",
            standard="A hundred million passages from the files on the left, each turned into 1,024 numbers. The full lists lie on disk, in the lower block.",
            expert="100 M passages, 1,024 dims, float32 on disk."), ms=20_000),
        beat("one-bit-notes", "Notes of one bit", "A note keeps one bit of each number", ["notes", "cellar"], dict(
            novice="The machine also makes a short note of every list. Of each number it keeps only whether it is large or small. A note is 29 times shorter than its original, and a little less exact.",
            standard="Beside each full list there is a note, in which each number is one bit. With a few bytes of corrections, a note is 142 bytes long where the original has 4,096.",
            expert="1 bit per dim plus 14 bytes: 29:1."), ms=20_000),
        beat("does-not-fit", "Too long for the memory", "Follow the links", ["links", "cellar", "memory"], dict(
            novice="Why bother with notes? Here is the search without them. Links lead the search quickly to 5,000 likely passages. But the lists must be in memory for that, and all together they are too long. The bar at the bottom is orange, "
                   "because it needs 410 gigabytes and the server has 256.",
            standard="This is the search without notes. Links keep the search short: 5,000 of a hundred million. Yet any list may be next, so all 409.6 GB would have to be in memory. This server has 256.",
            expert="HNSW visits 5,000, but random access needs 409.6 GB resident."), whole=True, ms=22_000),
        beat("seven-of-ten", "Seven of ten", "Look at the notes only", ["notes", "answers", "memory"], dict(
            novice="With the notes the memory is nearly empty. Look at the answers on the right, though. Three of them are orange. The notes were a little wrong, and so is the list.",
            standard="The notes fill 14.2 GB, and the cellar stays shut. But three of the ten answers are wrong, about what Elastic's test with notes alone would lead one to expect.",
            expert="14.2 GB resident, recall about 0.74 without rescoring."), whole=True, ms=26_000,
             question=question(L, dict(novice="The notes are a little wrong. How can the list be put right without filling the memory again?",
                                       standard="The notes are wrong now and then. What puts the answers right without filling the memory again?", expert="How to regain recall at 14.2 GB?"),
                               [(dict(novice="Make the notes longer, with ten marks for each number", standard="Longer notes", expert="More bits per dimension"), False),
                                (dict(novice="Look at a few of the originals before giving the answer", standard="A second look at a few originals", expert="Rescore a few originals"), True),
                                (dict(novice="Buy a faster disk for the cellar", standard="A faster disk", expert="Faster storage"), False)],
                               dict(novice="Only the best few notes need checking. Longer notes would fill the memory again, and a faster disk helps nothing while nobody goes down there.",
                                    standard="Checking the few best candidates is enough. Longer notes cost memory for all passages, and the disk has not been asked yet.",
                                    expert="Oversample and rescore. More bits cost RAM for every vector."))),
        beat(SIGNATURE_STEP_ID, "Thirty from the cellar", "Open thirty originals", ["notes", "cellar", "answers"], dict(
            novice="Ten answers were asked for. The search takes the thirty best notes and fetches those thirty originals. You see them as one blue row in a large dark cellar. It compares them "
                   "properly and sorts them again. Now nine of ten are green, and the memory is as empty as before. Thirty out of a hundred million were enough.",
            standard="Thirty candidates for ten answers: the search reads those originals from disk, one blue row, and sorts them by the full numbers. About nine of ten are right now, and "
                     "memory is still at 14.2 GB. Out of a hundred million originals, thirty were opened.",
            expert="3× oversampling, 30 float32 reads, recall above 0.9 in the 1 M test, RAM unchanged."), whole=True, ms=38_000),
        beat("every-answer-more", "Every answer more", "A hundred answers, please", ["question", "cellar", "disk"], dict(
            novice="Somebody wants a hundred answers, and the whole cellar lights up: three hundred trips to the disk. And in a very large collection it took Elastic twenty originals for each "
                   "answer, not three, to get nine of ten right. The memory that was saved is paid for down there. Try it under the map on the first page.",
            standard="A hundred answers mean 300 reads. In Elastic's test with 138 million passages, nine of ten right took 200 opened originals for ten answers. So test with your own texts, "
                     "and try the numbers under the map on the first page.",
            expert="I/O scales with k × oversampling. 138 M test: 200 rescored for 0.9 recall at 10."), whole=True, ms=28_000),
    ],
)
