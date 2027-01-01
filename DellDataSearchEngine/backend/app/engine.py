"""One question to a hundred million passages: which are looked at, and in which form.

The ledger counts passages: looked at as a short note only, opened in the
original, or not looked at. It adds to all passages on every step.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ANSWERS, LOOKED_AT, NOTE_BYTES, ORIGINAL_BYTES, PASSAGES, SECOND_LOOK, SERVER_GB
from .leveling import L

ACT_PHASE = "notes"
ACT_TITLE = "Search the notes, then open thirty originals"
INTRO = L(
    novice="Some searches look for words. This one looks for meaning: ask for \"trouble breathing\" and it finds a letter that says \"short of breath\". To do that a machine keeps a "
           "thousand numbers for every passage of text. Watch how it gets by with very short notes of them, and why it still opens a few originals at the end.",
    standard="Searching by meaning compares lists of a thousand numbers, and for a hundred million passages the lists fill 410 GB. The search keeps notes of one bit for each number in "
             "memory, and checks thirty originals on disk for ten answers.",
    expert="Binary-quantized vectors in RAM, 3× oversampled rescore from float32 on disk: 409.6 GB becomes 14.2 GB.")

#: The true rank of the thirty passages that the notes put first, in the notes' order (illustrative).
#: Number 8 is missing: the notes placed it further down.
BY_NOTES = [2, 1, 5, 13, 3, 9, 17, 4, 24, 6, 7, 10, 12, 11, 16, 14, 21, 15, 19, 18, 26, 20, 23, 22, 25, 31, 27, 30, 28, 29]


def gigabytes(passages: int, notes: bool) -> float:
    """Memory for the passages. It depends on how many there are and never on the question."""
    return round(passages * (NOTE_BYTES if notes else ORIGINAL_BYTES) / 1e9, 1)


def opened(answers: int, times: int = SECOND_LOOK) -> int:
    """Originals fetched for the second look."""
    return answers * times


def second_look(candidates: list[int], answers: int) -> list[int]:
    """The candidates put in their true order. What the notes did not bring can't come back here."""
    return sorted(candidates)[:answers]


def right(found: list[int], answers: int = ANSWERS) -> int:
    return sum(rank <= answers for rank in found)


def book(note_only: int, original: int, passages: int = PASSAGES):
    return ledger("Passages for one question", "passages",
                  [("Looked at as a note only", note_only), ("Opened in the original", original), ("Not looked at", passages - note_only - original)],
                  "All passages", "arithmetic")


#: Squares in the cellar: one for each opened original, as far as there is room.
_CELLAR = 300
#: A strip of notes, black and white: a pattern, not data.
_BITS = "1011001110100101100011101001011100101101001110010110100110"


def _bits():
    return [("on" if b == "1" else "off", 1) for b in (_BITS * 2)[:72]]


def _answers(found: list[int]):
    return [("good" if rank <= ANSWERS else "warn", 1) for rank in found]


def _memory(gb: float):
    return look("memory", f"{gb:g} of {SERVER_GB} GB", tone="warn" if gb > SERVER_GB else "good", fill=min(1, gb / SERVER_GB))


def _disk(n: int) -> str:
    kb = n * ORIGINAL_BYTES / 1000
    return f"{kb:.0f} KB" if kb < 1000 else f"{kb / 1000:.1f} MB"


def simulate() -> list[IdeaState]:
    full, small = gigabytes(PASSAGES, False), gigabytes(PASSAGES, True)
    thirty, many = opened(ANSWERS), opened(100)
    first_ten, sorted_ten = BY_NOTES[:ANSWERS], second_look(BY_NOTES, ANSWERS)
    q = line("question", "links", weight=0.2)
    return number([
        step(L, SETUP, "Every passage becomes a list of numbers", dict(
            novice="The files are cut into passages, about a paragraph each. A trained program reads each one and turns it into 1,024 numbers that stand for its meaning. Passages that mean "
                   "nearly the same get nearly the same numbers. These lists are the originals of this story, and they lie on disk.",
            standard="Files are cut into passages, and a trained model turns each into 1,024 numbers. Passages with a similar meaning get similar numbers. The full lists, 4,096 bytes "
                     "each, are the originals here.",
            expert="Chunk, embed, 1,024-dim float32: 4,096 bytes a vector."),
             when="when the files are read in", lit=["files", "changes", "cellar"],
             looks=[look("files", "letters", tone="second"), look("changes", "new ones only", tone="second"), look("cellar", "100 million", tone="second", cells=[("second", _CELLAR)])],
             lines=[line("files", "cellar", tone="second", weight=0.5)]),
        step(L, SETUP, "A note keeps one bit of each number", dict(
            novice="Of each number the machine writes down only whether it is large or small. That is a yes or a no, drawn here as yellow and grey. The note is 142 bytes long where the "
                   "original has 4,096, so it is 29 times shorter. It is also a little wrong, as notes are.",
            standard="Each number is reduced to one bit, large or small, and 14 bytes of corrections are added. A note has 142 bytes for the original's 4,096: 29 times shorter, and "
                     "slightly wrong.",
            expert="1-bit quantization plus 14 bytes corrective: 142 against 4,096 bytes, 29:1."),
             when="a moment later", lit=["cellar", "notes"],
             looks=[look("cellar", "4,096 bytes each", tone="second", cells=[("second", _CELLAR)]), look("notes", "142 bytes each", cells=_bits())],
             lines=[line("cellar", "notes", weight=0.15)]),
        step(L, ACT_PHASE, "Compare with everything", dict(
            novice="The simplest way is to compare the question with all hundred million originals. The ten answers are exactly the closest ones. But all the lists have to be in memory "
                   "to be fast enough. They need 410 gigabytes, more than this server has, and the reader waits.",
            standard="The question is compared with every original. The result is exact and slow, and it wants 409.6 GB in memory. The server drawn here has 256.",
            expert="Brute force over float32: exact, 409.6 GB resident, 100 M distances a query."),
             when="first way", lit=["question", "cellar", "memory", "answers"], book=book(0, PASSAGES),
             looks=[look("question", "asked"), look("links", "not used", tone="off"), look("notes", "not used", tone="off"), look("cellar", "all 100 million", tone="second", cells=[("second", _CELLAR)]),
                    look("answers", "10 of 10 right", tone="good", cells=_answers(list(range(1, 11)))), _memory(full), look("disk", "nothing", tone="off")],
             lines=[line("question", "cellar", weight=0.9), line("cellar", "answers", tone="second", weight=0.9)],
             readouts=[readout("in memory", f"{full} GB"), readout("originals compared", f"{PASSAGES:,}")]),
        step(L, ACT_PHASE, "Follow the links", dict(
            novice="Passages that are alike are linked to each other, like streets in a town. The search walks along these links towards the question and looks at 5,000 passages on the "
                   "way, nearly always the right part of town. It is quick now. The memory is as full as before, because nobody knows beforehand which 5,000 it will be.",
            standard="Similar passages are linked, and the search follows the links to about 5,000 likely ones. That is fast and nearly as good. Any of the hundred million may be next, so "
                     "all of them still have to be in memory.",
            expert="HNSW: about 5,000 visits. Random access, so 409.6 GB must still be resident."),
             when="second way", lit=["question", "links", "cellar", "memory"], book=book(0, LOOKED_AT),
             looks=[look("question", "asked"), look("links", "to 5,000"), look("notes", "not used", tone="off"), look("cellar", "5,000 compared", tone="second", cells=[("second", _CELLAR)]),
                    look("answers", "10 of 10 right", tone="good", cells=_answers(list(range(1, 11)))), _memory(full), look("disk", "nothing", tone="off")],
             lines=[q, line("links", "cellar", weight=0.3), line("cellar", "answers", tone="second", weight=0.3)],
             readouts=[readout("in memory", f"{full} GB"), readout("originals compared", f"{LOOKED_AT:,}")]),
        step(L, ACT_PHASE, "Look at the notes only", dict(
            novice="Now the same walk, but over the notes. All hundred million notes fit into 14 gigabytes, a small part of the server's memory. The originals stay in the cellar, on disk. "
                   "The price is in the list on the right. Only about seven of the ten are right, and the orange ones do not belong there.",
            standard="The links now lead through the notes, and all of them take 14.2 GB. The originals stay on disk. In one of Elastic's tests notes alone found 74% of the right answers, so "
                     "three of these ten are drawn as wrong, in orange.",
            expert="Quantized HNSW, no rescore: 14.2 GB, recall around 74% on E5-small."),
             when="third way", lit=["question", "links", "notes", "answers", "memory"], book=book(LOOKED_AT, 0),
             looks=[look("question", "asked"), look("links", "to 5,000"), look("notes", "5,000 compared", cells=_bits()), look("cellar", "none opened", tone="off", cells=[("off", _CELLAR)]),
                    look("answers", f"{right(first_ten)} of 10 right", tone="warn", cells=_answers(first_ten)), _memory(small), look("disk", "nothing", tone="off")],
             lines=[q, line("links", "notes", weight=0.3), line("notes", "answers", weight=0.3)],
             readouts=[readout("in memory", f"{small} GB"), readout("originals opened", "0")]),
        step(L, ACT_PHASE, "Open thirty originals", dict(
            novice="The search does not trust its notes blindly. It wants ten answers, so it takes the thirty best notes and fetches those thirty originals from the cellar, one square each. "
                   "It compares them properly and keeps the ten best. The three wrong ones fall out, and about nine are right. One stays lost, because its note was not among the thirty.",
            standard="For ten answers the search takes the thirty best notes, reads those thirty originals from disk and sorts them properly. In another of Elastic's tests that gave above "
                     "90% of the right answers. Memory stays at 14.2 GB. A right answer whose note was not among the thirty does not come back.",
            expert="k = 10, 3× oversampling: 30 float32 rescored from disk, recall above 90% on CohereV3 1 M. Misses outside the 30 are final."),
             when="fourth way", lit=["notes", "cellar", "answers", "memory", "disk"], hold=5, book=book(LOOKED_AT - thirty, thirty),
             looks=[look("question", "asked"), look("links", "to 5,000"), look("notes", "30 best", cells=_bits()),
                    look("cellar", "30 opened", tone="second", cells=[("second", thirty), ("off", _CELLAR - thirty)]),
                    look("answers", f"{right(sorted_ten)} of 10 right", tone="good", cells=_answers(sorted_ten)), _memory(small), look("disk", _disk(thirty), tone="second")],
             lines=[q, line("links", "notes", weight=0.3), line("notes", "cellar", weight=0.12), line("cellar", "answers", tone="second", weight=0.12)],
             readouts=[readout("in memory", f"{small} GB"), readout("originals opened", str(thirty))]),
        step(L, ACT_PHASE, "A hundred answers, please", dict(
            novice="A lawyer wants a hundred passages and not ten. Now three hundred originals come up from the cellar, and each one is a trip to the disk. That is what the small memory "
                   "costs: every answer more is three trips more. And in a very large collection three for one may not be enough to be right.",
            standard="A hundred answers mean 300 originals from disk. What was saved in memory is paid there, three reads for each answer. Three may also be too few: on 138 million "
                     "passages Elastic opened 50 originals for ten answers and had seven right, and 200 to have nine.",
            expert="k = 100: 300 random reads. At 138 M vectors, rescoring 50 gave 70% recall at 10 and 200 gave 90%, so oversampling needs tuning."),
             when="the same way, another reader", lit=["question", "notes", "cellar", "disk", "answers"], hold=4, book=book(LOOKED_AT - many, many),
             looks=[look("question", "100 wanted"), look("links", "to 5,000"), look("notes", "300 best", cells=_bits()), look("cellar", "300 opened", tone="second", cells=[("second", many)]),
                    look("answers", "100, ten a row", tone="on", cells=[("on", ANSWERS)]), _memory(small), look("disk", _disk(many), tone="warn")],
             lines=[q, line("links", "notes", weight=0.3), line("notes", "cellar", weight=0.6), line("cellar", "answers", tone="second", weight=0.6)],
             readouts=[readout("in memory", f"{small} GB"), readout("originals opened", str(many))]),
    ])


def _answer(passages: int, answers: int, times: int):
    fetch = opened(answers, times)
    looked = max(LOOKED_AT, fetch)
    full, small = gigabytes(passages, False), gigabytes(passages, True)
    b = book(looked - fetch, fetch, passages)
    if full <= SERVER_GB:
        return b, f"The originals need {full:g} GB and fit into the server's {SERVER_GB} GB, so there is no need for notes here.", "off"
    if not fetch:
        return b, f"The notes need {small:g} GB in memory. No original is opened, so expect about a quarter of the answers to be wrong.", "warn"
    if fetch > LOOKED_AT:
        return b, f"The notes need {small:g} GB, but {fetch:,} originals have to come from disk, more than the whole first look. This will be slow.", "warn"
    return b, f"The notes need {small:g} GB in memory where the originals need {full:g}, and {fetch:,} originals are read from disk.", "good"


WHAT_IF = what_if(
    "How much do you ask of the cellar?",
    L(novice="Choose how many passages there are, how many answers you want, and how carefully the notes are checked. A small collection needs no notes at all.",
      standard="Choose the number of passages, the answers wanted, and how many originals are opened for each answer. Memory follows the first, the disk the other two. At ten million "
               "passages the originals fit into memory and the trick is not needed.",
      expert="Corpus size, k and oversampling against RAM and random reads, on a 256 GB node."),
    [("passages", "Passages", [("10 million", 10_000_000), ("100 million", PASSAGES), ("1 billion", 1_000_000_000)], 1),
     ("answers", "Answers wanted", [(f"{n:,}", n) for n in (1, 10, 100, 1000)], 1),
     ("times", "Originals opened for each answer", [("None", 0), ("3", 3), ("5", 5), ("20", 20)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The question, the links and the short notes",
    second="Originals in full, and the files",
    good="A right answer, or memory that is enough",
    warn="A wrong answer, or more than is wise",
    off="Not opened, not used, or a 0 in a note",
    ledger={"Looked at as a note only": "on", "Opened in the original": "second", "Not looked at": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
