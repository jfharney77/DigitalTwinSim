"""A question, the notes above, the cellar with the originals below, and ten answers.

What is in memory is on the upper floor; what is on disk is on the lower one. In
the cellar a square is one opened original, as far as there is room for squares.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("question", "question", "Question", (2, 2, 15, 16), dict(
        novice="What somebody typed, in their own words. It is turned into a list of 1,024 numbers, just as every passage was.",
        standard="A question in plain words, turned into 1,024 numbers by the same model as the passages.",
        expert="Query vector, same embedding model.")),
    _r("links", "links", "Web of links", (22, 2, 17, 16), dict(
        novice="Passages that are alike are linked to each other. By following the links the search gets to the right corner without looking at everything.",
        standard="Links between similar passages. The search follows them and sees a few thousand out of a hundred million.",
        expert="HNSW graph.")),
    _r("notes", "notes", "Notes, in memory", (45, 2, 29, 16), dict(
        novice="A very short note for every passage: for each of its numbers one mark, large or small. Yellow stands for large and grey for small. The pattern is only a picture. All the "
               "notes together are small enough to stay in memory.",
        standard="One bit for each number and 14 bytes of corrections, 142 bytes for a passage. Yellow and grey stand for the two values; the pattern is only a picture.",
        expert="bbq_hnsw codes: 1 bit per dimension plus 14 bytes, resident."), grid=[24, 3]),
    _r("cellar", "originals", "Originals, in full", (22, 24, 52, 21), dict(
        novice="The full lists of numbers, 29 times longer than the notes. They lie on disk, which is large and slow, and are copied into memory only if they fit and are wanted there. One blue square is one original that was opened. There is room for "
               "300 squares, so all are blue when more are opened.",
        standard="The full lists, 4,096 bytes for a passage. A blue square is one original read for this question. The drawing ends at 300, so every square is blue when more are read.",
        expert="float32 vectors on disk. One cell per rescored vector, 300 at most."), grid=[30, 10]),
    _r("answers", "answers", "Answers", (80, 2, 18, 43), dict(
        novice="The answers in order, the best on top. Green ones belong in the list. Orange ones got in by mistake. A real search can't show you this, since it doesn't know. It is "
               "drawn from tests in which the right answers were known.",
        standard="The ten answers, best first. Green belongs there, orange does not. Only a test with known answers can tell, and the pattern here follows such tests.",
        expert="Top k. Green true neighbours, orange false, patterned on published recall."), grid=[1, 10]),
    _r("files", "files", "Files", (2, 24, 15, 21), dict(
        novice="The documents of the company, kept on storage systems. The search reads them once, cuts them into passages and leaves them where they are.",
        standard="Documents on PowerScale or ObjectScale. They stay there; the search keeps passages and numbers.",
        expert="Source files on PowerScale or ObjectScale.")),
    _r("changes", "files", "What has changed", (2, 48, 15, 9), dict(
        novice="A list of files that are new or different, so that only those are read again.",
        standard="MetadataIQ tells the search which files have changed, and only those are read in again.",
        expert="MetadataIQ change feed, incremental ingest.")),
    _r("memory", "memory", "Memory needed, out of one server's 256 GB", (22, 48, 52, 9), dict(
        novice="How much of the server's fast memory the lists take up. Orange means that they do not fit.",
        standard="What has to be in memory, against the 256 GB of the server drawn here. Links and the search program itself come on top.",
        expert="Vector data resident against 256 GB; graph and heap extra."), gauge="right"),
    _r("disk", "disk", "Read from disk", (80, 48, 18, 9), dict(
        novice="How much is fetched from the slow disk for this one question.",
        standard="Bytes read from disk for one question. Small in sum, but each original is a trip of its own.",
        expert="Rescore reads for one query, random I/O.")),
]

ANATOMY = IdeaAnatomy(
    id="data-search-engine", name="Data Search Engine", tagline="A search by meaning over a company's files, made with Elastic",
    height=59, left_caption="What comes in", right_caption="What comes out",
    kind_labels={"question": "the question", "links": "links between passages", "notes": "short notes", "originals": "full lists", "answers": "the answers", "files": "files",
                 "memory": "memory", "disk": "disk"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This program searches a company's documents by meaning. You ask in your own words, and it finds passages that mean the same even if they use other words. For that it "
               "keeps a thousand numbers for every passage. With a hundred million passages the numbers are too many for a server's memory. So it keeps very short notes in memory "
               "and the full lists on disk. It searches the notes first, picks three times as many as you asked for, and checks those in the originals.",
        plain="A search by meaning. It keeps short notes of every passage in memory and the full lists of numbers on disk. The notes find thirty candidates, the originals pick the best "
              "ten. That needs 14 GB of memory and not 410.",
        standard="The Data Search Engine finds passages by meaning in files on PowerScale and ObjectScale. The engine inside is Elasticsearch. It can shorten each passage's 1,024 numbers to "
                 "one bit each, so a hundred million passages need 14.2 GB of memory and not 409.6. The notes err, so three times as many candidates as answers are checked in the "
                 "originals on disk. Every extra answer costs three more reads.",
        technical="Elasticsearch on Dell's data engines. Binary-quantized vectors with 14 corrective bytes, HNSW, 3× oversampling and float32 rescoring from disk. 29:1 in memory, before "
                  "the graph. A disk-based variant keeps the codes on disk as well.",
        expert="Elasticsearch BBQ on the Dell AI Data Platform: RAM traded for rescoring I/O."),
    stats=[Stat(label="An original", value="4,096 bytes"), Stat(label="A note", value="142 bytes, 29 times shorter"), Stat(label="Memory for 100 million", value="14.2 GB, not 409.6"),
           Stat(label="Opened for ten answers", value="30 originals"), Stat(label="Engine inside", value="Elasticsearch"), Stat(label="Files stay on", value="PowerScale or ObjectScale")],
)
