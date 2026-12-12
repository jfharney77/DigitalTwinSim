"""The narrated tour of OneFS extended into Azure — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: nine beats that
move a camera across the two-column map, peel it from the clients down to the
machines, pin the trace at the moments that carry the story, and narrate each
one. The frontend player owns the clock; nothing here knows about time, IO or
the web (AST-checked in ``tests/test_tour.py``, the same rule as
``engine.py``).

The storyboard follows the twin's one idea — the same file system with the
hardware deleted: the estate on the left and the empty cloud on the right,
machines that are rented, not shipped, OneFS forming the same file system on
them, the same protocols, one replication policy with the same path at both
ends, the link that bounds it, the cheap incremental, and cloud GPUs mounting
an unchanged path. The signature beat is ``hardware-deleted``, pinned to the
trace step in which OneFS forms a cluster on virtual machines. Every claim
the scripts make is one the engine, the anatomy, or ``tests/test_engine.py``
already makes.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``ClusterAnatomy`` is unchanged:

    0  what users touch: clients and protocols
    1  the file systems and the policy that joins them
    2  the machines, and the link between the sites
    3  what the machines stand on: drives, disks, building, virtual network
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import ClusterAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "hardware-deleted"

_FACE = 0
_FILESYSTEM = 1
_MACHINES = 2
_BENEATH = 3

_NODES = [f"node-{i}" for i in range(1, 5)]
_DRIVES = [f"drives-{i}" for i in range(1, 5)]
_VMS = [f"vm-{i}" for i in range(1, 5)]
_DISKS = [f"disks-{i}" for i in range(1, 5)]


def layer_map(anatomy: ClusterAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    by_kind = {
        "client": _FACE,
        "protocol": _FACE,
        "namespace": _FILESYSTEM,
        "replication": _FILESYSTEM,
        "node": _MACHINES,
        "vm": _MACHINES,
        "link": _MACHINES,
        "media": _BENEATH,
        "manageddisk": _BENEATH,
        "facility": _BENEATH,
        "platform": _BENEATH,
    }
    return {r.id: by_kind.get(r.kind, _FILESYSTEM) for r in anatomy.regions}


def build_tour(anatomy: ClusterAnatomy) -> Tour:
    """The tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    steps = [
        TourStep(
            id="two-estates",
            title="A cluster at home, and an empty cloud",
            script=L(
                novice=(
                    "The left half of this picture is a storage system a "
                    "company owns: a Dell PowerScale cluster in its own "
                    "building. Four storage computers, called nodes, work "
                    "together to offer one big shared folder, and the "
                    "company's programs open files in it. The right half is "
                    "Microsoft's cloud, Azure, where the company wants to "
                    "rent powerful graphics processors for a while. It is "
                    "dark, because nothing is there yet. Those processors "
                    "need the company's data next to them. The usual way to "
                    "get it there changes the data into a different form "
                    "and forces the programs to change too. This tour "
                    "follows a way that changes neither."
                ),
                standard=(
                    "On the left, an on-premises Dell PowerScale cluster: "
                    "four nodes presenting one file system, rooted at /ifs, "
                    "to applications over NFS and SMB. On the right, Azure, "
                    "dark for now. The organisation wants to run GPU work "
                    "there against a 108 terabyte dataset. The usual route "
                    "puts the data in an object store, which means a new "
                    "format, new paths, new permissions and a changed "
                    "application. Watch for those steps. This tour has none "
                    "of them."
                ),
                expert=(
                    "Left: four-node on-premises OneFS, /ifs over NFS and "
                    "SMB. Right: Azure, empty. Goal: GPU compute on a 108 "
                    "TB tree with no conversion."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=["apps-onprem", "proto-onprem", "ns-onprem"],
            layer_reveal=_FACE,
            trace_cursor=0,
            duration_ms=27_000,
        ),
        TourStep(
            id="rented-not-shipped",
            title="Machines that are rented, not shipped",
            script=L(
                novice=(
                    "No delivery van comes. An administrator runs a script "
                    "and Azure creates four virtual machines, which are "
                    "computers rented by the hour that live inside "
                    "Microsoft's much larger computers. Each one is given "
                    "twenty rented disks, called managed disks. Around them "
                    "Azure builds a private network, and it places the four "
                    "machines on separate racks so one rack failing cannot "
                    "stop them all. Four is the fewest this product allows "
                    "and eighteen is the most. One thing to notice now, "
                    "because it matters later: Azure already keeps spare "
                    "copies of every rented disk, before any storage "
                    "software has started."
                ),
                standard=(
                    "A Terraform module creates the cloud cluster's "
                    "infrastructure in the customer's subscription: four "
                    "virtual machines of one size, twenty 4 tebibyte "
                    "managed disks on each, a virtual network with internal "
                    "and external subnets, and an availability set that "
                    "spreads the machines across racks. Dell supports 4 to "
                    "18 nodes and up to 5,760 tebibytes raw. Nothing was "
                    "manufactured or shipped. Each managed disk is already "
                    "stored redundantly by Azure, a fact the next beat "
                    "comes back to."
                ),
                expert=(
                    "Terraform: four uniform VMs, 20 × 4 TiB managed disks "
                    "each, VNet, availability set. Limits 4–18 nodes, "
                    "5,760 TiB raw. Disks already redundant."
                ),
            ),
            camera=frame(*_VMS, *_DISKS, "azure-platform", pad=3.0),
            region_ids=[*_VMS, *_DISKS, "azure-platform"],
            layer_reveal=_FILESYSTEM,
            trace_cursor=1,
            duration_ms=27_000,
            # Asked when this beat's narration ends; the signature beat that
            # follows is the answer.
            question=TourQuestion(
                prompt=L(
                    novice=(
                        "The rented computers and their disks now exist, and Azure "
                        "already keeps spare copies of every disk. The file system "
                        "software, OneFS, is about to start on them. It has its own "
                        "way of protecting files against failures. How much of the "
                        "rented disk space do you think will be left for files?"
                    ),
                    standard=(
                        "The virtual machines and managed disks exist, and Azure "
                        "already stores each disk redundantly. OneFS is about to "
                        "boot on four nodes. How much of the raw capacity will be "
                        "usable?"
                    ),
                    expert=(
                        "Four nodes on LRS managed disks, OneFS default protection. "
                        "Usable share of raw?"
                    ),
                ),
                choices=[
                    TourChoice(text=L(
                        novice=(
                            "Nearly all of it, because OneFS leaves the protecting to "
                            "Azure's spare copies"
                        ),
                        standard=(
                            "Nearly all of it, because OneFS relies on Azure's disk "
                            "redundancy"
                        ),
                        expert=(
                            "Nearly all; Azure protects"
                        ),
                    )),
                    TourChoice(correct=True, text=L(
                        novice=(
                            "About half of it, because OneFS adds its own protection "
                            "across the four computers on top of what Azure does"
                        ),
                        standard=(
                            "About half, because OneFS applies +2n across nodes on top "
                            "of Azure's redundancy"
                        ),
                        expert=(
                            "About half; +2n on top"
                        ),
                    )),
                    TourChoice(text=L(
                        novice=(
                            "About three quarters, because OneFS sets aside one "
                            "computer's worth out of four"
                        ),
                        standard=(
                            "About three quarters, with one node's worth of four given "
                            "to parity"
                        ),
                        expert=(
                            "About three quarters; +1n"
                        ),
                    )),
                ],
                explanation=L(
                    novice=(
                        "OneFS is the same software that runs on Dell's physical "
                        "machines, and it does not know the hardware is gone. So it "
                        "protects files the way it always does, across the "
                        "computers, at a level called +2n that survives two of them "
                        "failing. On four computers that uses about half of the raw "
                        "space. It sits on top of disks that Azure already keeps "
                        "spare copies of. The two layers guard against different "
                        "failures, a lost computer and a lost disk, but the space "
                        "is paid for twice."
                    ),
                    standard=(
                        "About half is the honest cost of the design. "
                        "It is the same code the appliances run, and it does not "
                        "know the hardware is gone. OneFS applies +2n across nodes, "
                        "about half of raw capacity at four nodes, on disks Azure "
                        "already keeps redundant. The layers answer different "
                        "failures, a lost node versus a lost device, but protection "
                        "is paid twice."
                    ),
                    expert=(
                        "Same OneFS, unaware of the substrate: +2n across nodes, "
                        "about half of raw at four nodes, above already-redundant "
                        "disks. Protection paid twice."
                    ),
                ),
            ),
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="The same file system, with the hardware deleted",
            script=L(
                novice=(
                    "This is the heart of it. Each rented machine starts "
                    "the same software the boxes at home run, called OneFS. "
                    "The four find each other and join into one cluster, "
                    "and that cluster offers one shared folder starting at "
                    "/ifs, exactly as the one at home does. Compare the two "
                    "sides. The bars across the top are the shared folders, "
                    "and they are drawn the same because they are the same. "
                    "Below them, boxes on the left are matched by rented "
                    "machines on the right, and drives by rented disks. "
                    "OneFS cannot tell the difference. The cost is that "
                    "OneFS adds its own protection against losing two "
                    "machines, on top of disks Azure was already keeping "
                    "safe, so about half the rented space goes to safety."
                ),
                standard=(
                    "The four virtual machines boot OneFS, join over the "
                    "internal subnet, and lay one file system across all of "
                    "them, rooted at /ifs. It is the same code the "
                    "appliances run, and it does not know the hardware is "
                    "gone. On the map the two namespaces are identical in "
                    "size and kind. Beneath them the kinds change: node "
                    "becomes virtual machine, drives become managed disks. "
                    "The cloud namespace count goes to one and stays there. "
                    "The honest cost is protection paid twice: OneFS "
                    "applies +2n across nodes, about half of raw capacity "
                    "at four nodes, on disks Azure already keeps redundant."
                ),
                expert=(
                    "OneFS forms a four-node cluster on VMs; /ifs over "
                    "managed disks. Same code, namespace count 1. +2n over "
                    "locally redundant disks: about 50% usable at four "
                    "nodes, illustrative."
                ),
            ),
            camera=frame(
                "ns-onprem", "ns-azure", *_NODES, *_VMS, *_DRIVES, *_DISKS, pad=1.5,
            ),
            region_ids=[
                "ns-onprem", "ns-azure", *_NODES, *_VMS, *_DRIVES, *_DISKS,
            ],
            layer_reveal=_FILESYSTEM,
            trace_cursor=2,
            duration_ms=32_000,
        ),
        TourStep(
            id="same-protocols",
            title="The same ways in",
            script=L(
                novice=(
                    "Computers ask for files in agreed languages called "
                    "protocols. The cluster at home speaks NFS for Linux "
                    "machines, SMB for Windows, and S3 for web-style "
                    "programs. The cloud cluster now speaks the same three, "
                    "and nothing extra was installed to make it so: they "
                    "are part of OneFS and came along with it. So did the "
                    "rules about who may open which file. The two protocol "
                    "blocks are drawn the same size for that reason. The "
                    "shared folder in the cloud is still empty."
                ),
                standard=(
                    "NFS, SMB and S3 come up on every cloud node. This is "
                    "OneFS's own protocol stack, not a gateway in front of "
                    "another store, and it brings the same permissions "
                    "model and identity mapping. A client in the virtual "
                    "network could mount /ifs now and find an ordinary, "
                    "empty PowerScale file system. The two protocol blocks "
                    "are the same size and kind, like the namespaces below "
                    "them."
                ),
                expert=(
                    "Native NFS, SMB, S3 on all cloud nodes; same ACL and "
                    "identity model. /ifs mountable, empty."
                ),
            ),
            camera=frame("proto-onprem", "proto-azure", "ns-onprem", "ns-azure", pad=2.5),
            region_ids=["proto-onprem", "proto-azure", "ns-onprem", "ns-azure"],
            layer_reveal=_FILESYSTEM,
            trace_cursor=3,
            duration_ms=24_000,
        ),
        TourStep(
            id="one-policy-same-path",
            title="One policy, the same path at both ends",
            script=L(
                novice=(
                    "Between the two shared folders sits a copying service "
                    "called SyncIQ, which is part of OneFS. The "
                    "administrator writes one rule: keep a copy of the "
                    "folder at /ifs/research/corpus on the cloud cluster, "
                    "at /ifs/research/corpus. The path is the same on both "
                    "sides, on purpose, so programs find the data where "
                    "they have always looked. Because both ends run the "
                    "same software, the rule says nothing about changing "
                    "the data's form. Files are copied as files, with their "
                    "names, folders and permissions. Nothing has moved yet. "
                    "And while the rule is in force, the cloud copy can be "
                    "read but not changed."
                ),
                standard=(
                    "SyncIQ is OneFS's asynchronous replication. One policy "
                    "names the source directory, /ifs/research/corpus, and "
                    "the same path on the Azure cluster as its target. Both "
                    "ends are OneFS, so files replicate as files, with "
                    "directory structure, ownership and access control "
                    "lists intact, and the policy has nothing to say about "
                    "format. No data has crossed yet. The target directory "
                    "is read-only while the policy is in force."
                ),
                expert=(
                    "SyncIQ policy: /ifs/research/corpus to the same path "
                    "in Azure. Native data, structure, ACLs. Target "
                    "read-only."
                ),
            ),
            camera=frame("ns-onprem", "synciq", "ns-azure", pad=3.0),
            region_ids=["ns-onprem", "synciq", "ns-azure"],
            layer_reveal=_FILESYSTEM,
            trace_cursor=4,
            duration_ms=26_000,
        ),
        TourStep(
            id="bounded-by-the-link",
            title="Thirty hours, because the link says so",
            script=L(
                novice=(
                    "Now the bill arrives. The first copy has to send "
                    "everything across one network line between the "
                    "building and the cloud. In this example the copying "
                    "gets eight gigabits each second, which is about 3.6 "
                    "terabytes an hour. The folder holds 108 terabytes, and "
                    "108 divided by 3.6 is 30 hours. The picture is paused "
                    "halfway. More machines at either end would not speed "
                    "it up, because the line in the middle is the narrow "
                    "part, and it is drawn as the thinnest block in its row "
                    "to say so. This is the longest stage of the story. The "
                    "programs at home keep working throughout."
                ),
                standard=(
                    "The first run is a full sync, and the WAN link sets "
                    "its length. With 8 gigabits per second available to "
                    "replication, the rate is 3.6 terabytes an hour, so "
                    "108 terabytes takes 30 hours. This beat is the "
                    "midpoint, 54 terabytes across. Adding nodes at either "
                    "end changes nothing; the link is the narrowest block "
                    "in its row for that reason. It is the trace's longest "
                    "stage and the honest price of the claim: the data is "
                    "not converted, but it still has to travel."
                ),
                expert=(
                    "Full sync, link-bound: 8 Gb/s effective, 3.6 TB/h, "
                    "108 TB in 30 h. Midpoint shown. Longest stage."
                ),
            ),
            camera=frame(*_NODES, "link", *_VMS, "synciq", pad=2.0),
            region_ids=[*_NODES, "link", *_VMS, "synciq"],
            layer_reveal=_MACHINES,
            trace_cursor=5,
            duration_ms=30_000,
        ),
        TourStep(
            id="only-the-changes",
            title="After that, only the changes",
            script=L(
                novice=(
                    "A day later the rule runs again. This time SyncIQ "
                    "compares the folder with a saved picture of how it "
                    "looked last time and sends only what is different. "
                    "About two percent changed, which is 2.16 terabytes, "
                    "and that takes 36 minutes where the first copy took 30 "
                    "hours. Be clear about what this is. The cloud copy is "
                    "only as fresh as the last run, so you can lose the time "
                    "between runs plus the time a run takes. And it follows the "
                    "original faithfully, mistakes included: a file deleted "
                    "at home is deleted in the cloud at the next run. A "
                    "copy kept in step is not a backup. The PowerProtect "
                    "twin in this collection explains what a backup needs."
                ),
                standard=(
                    "The next scheduled run is incremental: SyncIQ compares "
                    "the source with its snapshot from the previous run and "
                    "sends only changed blocks. A 2% daily change is 2.16 "
                    "terabytes, 36 minutes at the same rate. The target "
                    "trails the source by up to one interval plus one job's "
                    "run. "
                    "Replication is not a backup: deletions and encrypted "
                    "files replicate too. The PowerProtect twin covers what "
                    "an isolated copy requires."
                ),
                expert=(
                    "Incremental: 2.16 TB, 36 min. RPO = schedule interval + "
                    "job time. Replication is not backup."
                ),
            ),
            camera=frame("ns-onprem", "synciq", "ns-azure", "link", *_NODES, *_VMS, pad=2.0),
            region_ids=["ns-onprem", "synciq", "ns-azure", "link"],
            layer_reveal=_MACHINES,
            trace_cursor=7,
            duration_ms=27_000,
        ),
        TourStep(
            id="gpus-mount-the-path",
            title="Cloud GPUs mount the path they always used",
            script=L(
                novice=(
                    "This is what it was all for. The company starts its "
                    "rented graphics processors in the same private network "
                    "as the cloud cluster. The training program on them is "
                    "the one the team already runs at home. It looks for "
                    "its data at /ifs/research/corpus, asks for files using "
                    "NFS as it always has, and finds the same folders, the "
                    "same file names and the same permissions. Nobody "
                    "edited the program. The line between the sites is not "
                    "involved now, because the processors read from "
                    "machines a few steps away. The copy is read-only, "
                    "which is fine for training data; results are written "
                    "to a different folder."
                ),
                standard=(
                    "GPU virtual machines in the same virtual network mount "
                    "the Azure cluster over NFS and run the on-premises "
                    "training job unmodified: same path, same protocol, "
                    "same permissions. The application-changes counter "
                    "reads zero at the one step that could have moved it. "
                    "Reads are served inside Azure, so the WAN link is idle "
                    "and out of the training loop. The replica is "
                    "read-only; checkpoints go to a directory outside the "
                    "policy's target."
                ),
                expert=(
                    "GPU VMs mount /ifs/research/corpus over NFS; job "
                    "unmodified. Reads in-region, WAN idle. Read-only "
                    "replica."
                ),
            ),
            camera=frame("gpu-azure", "proto-azure", "ns-azure", *_VMS, pad=2.5),
            region_ids=["gpu-azure", "proto-azure", "ns-azure", *_VMS],
            layer_reveal=_MACHINES,
            trace_cursor=8,
            duration_ms=27_000,
        ),
        TourStep(
            id="what-it-cost",
            title="What it took, and what it cost",
            script=L(
                novice=(
                    "Step back and add it up. Nothing from Dell was shipped "
                    "to the cloud. The data was never changed into another "
                    "form. No program was rewritten. The cloud cluster "
                    "offers exactly one shared folder. Now the costs. The "
                    "first copy took 30 hours, and only a faster line would "
                    "shorten that. The rented disks are protected twice, "
                    "once by Azure and once by OneFS. And the cloud cluster "
                    "stops at eighteen machines, where one made of boxes "
                    "can reach 252. Dell also offers a version it runs for "
                    "you, which Microsoft says became generally available "
                    "in September 2026 in one region; how that version is "
                    "built inside has not been published. The PowerScale "
                    "twin in this collection covers the file system itself."
                ),
                standard=(
                    "The whole picture. Zero Dell hardware in Azure, zero "
                    "format conversions, zero application changes, one "
                    "cloud namespace. Against that: a 30-hour first sync "
                    "set by the link, protection layered on disks that were "
                    "already redundant, and a ceiling of 18 nodes against "
                    "252 on-premises. The Dell-managed edition, generally "
                    "available since September 2026 in East US according to "
                    "Microsoft, hands the operation to Dell; its internal "
                    "layout is not published. The PowerScale twin covers "
                    "the file system, and the PowerProtect twin covers why "
                    "this replica is not a backup."
                ),
                expert=(
                    "Zeroes held; one cloud namespace. Costs: link-bound "
                    "seed, double redundancy, 18-node ceiling. "
                    "Dell-managed internals unpublished."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_FACE,
            trace_cursor=9,
            duration_ms=30_000,
        ),
    ]

    return Tour(
        id="powerscale-azure-tour",
        title="The same file system, with the hardware deleted",
        intro=L(
            novice=(
                "A guided walk through putting a company's shared file "
                "system into Microsoft's cloud without changing the data or "
                "the programs that use it, narrated beat by beat. Sit back "
                "and watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through extending an on-premises OneFS "
                "file system into Azure. Watch it play, or pause and "
                "explore; Resume tour brings the camera back."
            ),
            expert="Narrated OneFS-to-Azure walk-through. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: ClusterAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
