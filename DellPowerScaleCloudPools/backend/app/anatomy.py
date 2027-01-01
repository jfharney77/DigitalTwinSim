"""CloudPools drawn as a shelf at home, the same shelf in the cloud, and a folder that sees neither."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("rule", "setting", "Archive rule", (2, 2, 16, 9.5), dict(
        novice="A sentence that an administrator writes once. Here it says: send away whatever nobody has opened for a year. The cluster then follows it every night.",
        standard="A policy that picks files by age, size, name or place. The job that carries it out runs once a day by default.",
        expert="File pool policy, evaluated by the daily SmartPools job.")),
    _r("recall", "setting", "Recall command", (2, 13.5, 16, 9.5), dict(
        novice="The way to bring a file home for good. An administrator has to type it. Clicking on a film only borrows it for a day.",
        standard="Recall puts the whole file back on the cluster and removes the slip. It can be started only from the command line.",
        expert="isi cloud recall. CLI only; cloud objects kept 1 week by default.")),
    _r("folder", "viewer", "What a person sees in the folder", (2, 31, 16, 21), dict(
        novice="The list of names on somebody's screen. It is drawn here because it is all that most people ever see. A whole film and a slip look alike in it.",
        standard="The folder as a user sees it. Slips are listed under the old names, so the list doesn't show what has left.",
        expert="Directory listing. Stubs appear as the original files.")),
    _r("cloud", "faraway", "Cloud: 100 places of 1 TB", (26, 2, 46, 21), dict(
        novice="Rented storage in somebody else's building. A film that is sent here is cut into small pieces first. Blue squares hold pieces that can be fetched. Orange squares "
               "hold pieces that nobody can reach any more.",
        standard="Object storage at a cloud provider, or on a second storage system of one's own. Drawn with the same 100 places as the cluster, so that the two can be compared.",
        expert="Object target: AWS S3, Azure, Google, Alibaba, ECS or another PowerScale."), grid=[20, 5]),
    _r("cluster", "shelf", "Cluster at home: 100 places of 1 TB", (26, 31, 46, 21), dict(
        novice="The company's own storage. A yellow square is full of whole films. A blue square holds only slips, which take almost no room, so the space can be used again.",
        standard="The PowerScale cluster, one terabyte to a square. Yellow squares hold whole films. Blue ones are drawn where films used to be. Their slips take 64 MB in all, so "
                 "the room is free.",
        expert="OneFS cluster. Yellow is resident data, blue is stubbed."), grid=[20, 5]),
    _r("account", "paper", "Account with the cloud provider", (79, 2, 19, 9.5), dict(
        novice="The contract for the rented space. Somebody pays it every month. If it ends, whatever lies in the cloud under this account is gone for the cluster.",
        standard="The cloud account that every slip depends on. Dell warns against deleting one that archived files still use.",
        expert="Cloud storage account. Deleting it orphans every stub bound to it.")),
    _r("pieces", "detail", "One film in the cloud", (79, 13.5, 19, 9.5), dict(
        novice="A film of 10 gigabytes doesn't travel in one go. It is cut into 5,000 pieces of 2 megabytes, and only the slip knows how they belong together.",
        standard="The content goes up in pieces of 2 MB, each with a checksum. A 10 GB film makes 5,000 of them.",
        expert="2 MB cloud data objects with checksums.")),
    _r("cache", "detail", "Cache for films just watched", (79, 31, 19, 9.5), dict(
        novice="A small space on the cluster where a film that somebody has just watched stays for a day. If it is wanted again the next hour, it needn't travel twice.",
        standard="What was read stays on the cluster for one day by default, and changes to it go up every nine hours.",
        expert="Stub cache: 1 d expiry, 9 h write-back, both adjustable.")),
    _r("slip", "detail", "One slip left at home", (79, 42.5, 19, 9.5), dict(
        novice="What stays behind when a film leaves: a tiny file with the old name that says where the pieces are. It is the only way back to the film, and it is no copy of it.",
        standard="A SmartLink file of 8 KB with a map of the pieces. It is the only way to the content, so it has to be protected from being deleted.",
        expert="SmartLink stub, 8 KB: CDO map plus cache header. Sole access path.")),
]

ANATOMY = IdeaAnatomy(
    id="cloudpools", name="PowerScale CloudPools", tagline="Moves old files from a storage cluster to the cloud and keeps their names at home",
    height=54, left_caption="Who asks", right_caption="What it hangs on",
    kind_labels={"setting": "what an administrator sets", "viewer": "a person's screen", "faraway": "rented storage", "shelf": "storage at home", "paper": "a contract",
                 "detail": "a closer look"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Many files are kept for years and hardly ever opened. CloudPools takes those from a company's own storage and sends them to rented storage in the cloud, which costs "
               "less. In the folder everything stays as it was, because a tiny slip is left under each name that says where the content is. Open the file and it comes back. The "
               "slip is no copy, though. If the rented storage is given up by mistake, the folder looks complete and the files are gone.",
        plain="Old files move to cheaper storage in the cloud. A small slip with the same name stays behind, so the folder looks unchanged. It also looks unchanged when the cloud "
              "account has been closed and the files can't be opened.",
        standard="CloudPools is a licensed function of PowerScale storage clusters. It sends files that nobody opens to cloud storage in pieces of 2 MB and leaves an 8 KB slip under "
                 "the old name. Of 100 TB in the example, 80 leave and 10,000 names stay. If the account is deleted, the same 10,000 names stay too, and the content can't be opened.",
        technical="Policy-driven archive from OneFS to object storage. SmartLink stubs of 8 KB hold the object map and a cache. They are the only access path, and they outlive a "
                  "deleted cloud account without any change in the listing.",
        expert="OneFS CloudPools: 2 MB CDOs, 8 KB stubs, 1 d cache. Namespace invariant under archive and under account loss."),
    stats=[Stat(label="Slip left behind", value="8 KB"), Stat(label="Pieces", value="2 MB each"), Stat(label="Kept after reading", value="1 day by default"),
           Stat(label="Smallest file to send", value="32 KB, by Dell's advice"), Stat(label="Licences on each node", value="SmartPools and CloudPools")],
)
