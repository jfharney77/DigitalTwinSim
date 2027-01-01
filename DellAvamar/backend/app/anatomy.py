"""A server, the two lists at its door, a thin line and the store at the other end, drawn as blocks."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("server", "machine", "The server, 5 GB to a square", (2, 2, 28, 50), dict(
        novice="The branch's server and everything on it, a thousand gigabytes. A green square was not even opened. A blue one was read, and headquarters had it. A yellow one goes over the line.",
        standard="The branch's 1,000 GB, five to a square. Green is unchanged and not opened, blue is read and known, yellow crosses the line. Anything that crosses shows as one square at least.",
        expert="Client data, 5 GB a cell: file-cache hits (green), known chunks (blue), sent (yellow)."), grid=[10, 20]),
    _r("file-list", "list", "First list: files", (37, 2, 18, 14), dict(
        novice="A list on the server of all files that were saved before, with their size and date. A file that looks the same as on the list is left alone.",
        standard="Dell calls it the file cache. It lies on the server itself. A file that is on it has not changed and isn't opened.",
        expert="f_cache: hashes of file attributes. A hit skips the file.")),
    _r("piece-list", "list", "Second list: pieces", (37, 20, 18, 14), dict(
        novice="A list of the numbers of all pieces that were sent from here before. It saves asking headquarters about those again.",
        standard="Dell calls it the hash cache. It holds the numbers of pieces this server has sent, so that only the others have to be asked about.",
        expert="p_cache: hashes of chunks already sent.")),
    _r("sender", "program", "Avamar's program", (37, 38, 18, 14), dict(
        novice="The small program on the server that does the work: it looks at the lists, cuts files into pieces, asks, and sends what is new. On the way back it puts the files together again.",
        standard="Runs on the server that is being saved. It packs and scrambles new pieces and sends them. In a restore it receives everything.",
        expert="avtar on the client: chunk, hash, compress, encrypt, send.")),
    _r("question", "ask", "Do you know this one?", (61, 20, 15, 14), dict(
        novice="The question to headquarters. It carries only the piece's number, twenty characters long, and not the piece. So asking costs next to nothing. It uses the thin line too and is drawn apart because it takes so little of it.",
        standard="Asks the store whether it has a piece, by a number of 20 bytes. A piece itself can be up to 64 KB. The questions use the thin line as well and are drawn apart.",
        expert="is-present request, 20-byte hash.")),
    _r("wire", "wire", "The thin line", (61, 38, 15, 14), dict(
        novice="The connection between the branch and headquarters. It carries 40 gigabytes an hour, so a thousand would take more than a day.",
        standard="The line to headquarters, 40 GB an hour, about 90 megabits a second.",
        expert="WAN, 40 GB/h, about 89 Mb/s.")),
    _r("store", "keeper", "The store at headquarters", (82, 2, 16, 50), dict(
        novice="The place where all copies are kept. Each piece is kept once, however many servers have it. Each night still counts as a full copy, put together from pieces.",
        standard="The Avamar server. It keeps each piece once for all branches. Every backup is a list of pieces and can be restored by itself.",
        expert="Avamar server: global chunk store. Every backup is a synthetic full.")),
    _r("other-branches", "others", "Other branches", (61, 2, 15, 14), dict(
        novice="Other servers of the same company send their copies to the same store. What one has sent, no other has to send.",
        standard="Other machines that save to the same store. Their pieces count as known for everyone.",
        expert="Other clients of the same Avamar server; dedupe is global.")),
]

ANATOMY = IdeaAnatomy(
    id="avamar", name="Dell Avamar", tagline="Backup software that asks headquarters about each piece before sending it",
    height=54, left_caption="A branch office", right_caption="Headquarters",
    kind_labels={"machine": "the branch's server", "list": "lists on the server", "program": "program on the server", "ask": "question", "wire": "line", "keeper": "store",
                 "others": "other branches"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Avamar makes copies of servers, so that a fire or a mistake doesn't cost the files. It is made for places with a thin line to headquarters. Every night it makes a complete "
               "copy and sends hardly anything. It skips files that haven't changed, cuts the others into pieces, and asks headquarters about each: do you know this one? Only the "
               "new pieces travel. The other side of it comes when the server is lost. Then everything has to come back over the same thin line, and that takes as long as it takes.",
        plain="Backup software for places with a slow connection. It sends only pieces of files that headquarters has never seen, so a full backup of a big server takes minutes of the line. "
              "Getting everything back takes the full time.",
        standard="Avamar does its saving on the machine that is being saved. Two lists there rule out most of the data, and a question of 20 bytes rules out most of the rest. In this story a "
                 "full backup of 1,000 GB sends 2 GB in three minutes. A restore of the whole server sends all 1,000 in 25 hours. If that is too long, a small store belongs in the branch.",
        technical="Source-side deduplication with a file cache, a hash cache and is-present requests. Nightly fulls at the cost of unique new chunks. Restores are compressed and not "
                  "deduplicated, so RTO over a WAN is data size over line rate.",
        expert="avtar: f_cache, p_cache, is-present. 0.2% on the wire for a nightly full; 100% for a restore. Size the RTO, not the backup window."),
    stats=[Stat(label="Each night", value="a full copy"), Stat(label="Less traffic", value="up to 99%, says Dell"), Stat(label="A question", value="20 bytes"),
           Stat(label="A piece", value="up to 64 KB"), Stat(label="Newest version", value="19.12"),
           Stat(label="Sold today?", value="Dell's page now shows PowerProtect Data Manager; ask"), Stat(label="The story's server", value="1,000 GB, line of 40 GB an hour (illustrative)")],
)
