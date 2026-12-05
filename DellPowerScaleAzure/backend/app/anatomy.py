"""Map data: an on-premises PowerScale cluster, the same file system running in
Azure, and what joins them.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized coordinate space the frontend renders as SVG. Geometry is
stylized — favor a correct mental model over accuracy (project scope
guardrail).

The drawing is two columns and a narrow gap. The left column is a PowerScale
cluster in a data centre; the right column is Dell PowerScale for Microsoft
Azure (launched as APEX File Storage for Microsoft Azure) in a customer's
virtual network. Each left-hand block has a right-hand twin of identical size
at the mirrored position. Read the rows from the top:

    clients       the same kind on both sides
    protocols     the same kind on both sides
    namespace     the same kind on both sides
    ------------- the machine row: everything from here down is replaced
    node          becomes  vm
    media         becomes  manageddisk
    facility      becomes  platform

That is the twin's one idea in a picture — the same file system with the
hardware deleted — and ``tests/test_anatomy.py`` pins it: same kinds above the
machine row, different kinds from it down, identical sizes throughout. The
gap between the columns holds the SyncIQ policy (level with the namespaces it
joins) and the WAN link (level with the machines it connects), and the link
is drawn narrower than anything it feeds, because it is the bottleneck.

Four nodes are drawn on each side. Four is the Azure product's minimum; its
customer-managed maximum is 18. A real on-premises cluster runs to 252.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import ClusterAnatomy, ClusterRegion, Photo, SourceLink, Stat

MIRROR_ILLO = Photo(
    url="/powerscale-azure-mirror.svg",
    caption=(
        "The map's argument in one frame: protocols and the OneFS namespace "
        "are identical on both sides; appliance nodes, drives and the data "
        "centre are replaced by virtual machines, managed disks and a virtual "
        "network."
    ),
    credit="Schematic illustration by this project — not a Dell or Microsoft product image",
)

# Column geometry. The right column is the left one shifted by MIRROR_DX.
LEFT_X = 2.0
COLUMN_W = 38.0
MIRROR_DX = 58.0
GAP_X = 44.0
GAP_W = 12.0
_SLOT_X = [2.0, 12.0, 22.0, 32.0]
_SLOT_W = 8.0

_NODE_DESC = (
    L(
        standard=(
            "A PowerScale appliance node: a rack-mounted box Dell builds, carrying "
            "processors, memory, network ports and drives, running OneFS — the "
            "operating system that joins every node into one cluster presenting one "
            "file system. Every node is identical in role: each holds pieces of every "
            "file, answers clients over every protocol, and takes part in every "
            "repair. This is the hardware the Azure side does without. Its "
            "counterpart at the mirrored position on the right is a virtual machine, "
            "and the software running on the two is the same."
        ),
        novice=(
            "A PowerScale node of the physical kind: a box that Dell "
            "builds and that is bolted into a rack. Inside are "
            "processors, memory, network sockets and storage drives. "
            "It runs OneFS, the operating system that joins all the "
            "nodes into one cluster and makes them appear as a single "
            "file system. Every node does the same job as every "
            "other. Each one holds pieces of every file, answers "
            "requests from clients in every supported way, and helps "
            "with every repair. This box is the hardware that the "
            "Azure side manages without. Its partner, at the matching "
            "position on the right of the drawing, is a virtual "
            "machine, a computer rented in software. The software "
            "running on the two is the same."
        ),
        expert=(
            "A PowerScale appliance node running OneFS. Nodes are "
            "identical in role: each holds pieces of every file, "
            "serves every protocol and joins every repair. This is "
            "the hardware the Azure side lacks; its mirrored "
            "counterpart is a VM running the same software."
        ),
    )
)

_MEDIA_DESC = (
    L(
        standard=(
            "The drives inside one appliance node. OneFS does not arrange them into "
            "RAID groups: protection is applied per file, across nodes, with erasure "
            "coding — parity from which a lost piece can be recomputed — so these "
            "drives hold fragments of every file in the cluster. When one fails, the "
            "cluster rebuilds its contents onto the others and someone replaces the "
            "part. On the Azure side the drives are managed disks, and nobody "
            "replaces anything."
        ),
        novice=(
            "The storage drives inside one physical node. Many "
            "storage systems tie drives together in fixed sets called "
            "RAID groups. OneFS does not. It protects each file "
            "separately and spreads it across the nodes, using a "
            "method called erasure coding. That method stores some "
            "extra calculated pieces, called parity, from which a "
            "lost piece can be worked out again. The result is that "
            "these drives hold fragments of every file in the "
            "cluster. When a drive fails, the cluster rebuilds what "
            "was on it onto the other drives, and a person comes and "
            "replaces the broken part. On the Azure side the drives "
            "are managed disks that exist in software, and nobody "
            "replaces anything."
        ),
        expert=(
            "Drives in one appliance node. No RAID groups: per-file "
            "erasure coding across nodes, so they hold fragments of "
            "every file. A failed drive is rebuilt onto the others "
            "and replaced by hand. The Azure counterpart is managed "
            "disks, with nothing to replace."
        ),
    )
)

_VM_DESC = (
    L(
        standard=(
            "An Azure virtual machine running OneFS — a cloud node. Dell's deployment "
            "guide for the customer-managed edition supports the Ddv5, Ddsv5, Edv5 "
            "and Edsv5 virtual machine series, requires every node in a cluster to "
            "use the same size, and allows 4 to 18 nodes. OneFS on this machine is "
            "the same operating system an appliance node runs: it joins the cluster, "
            "holds pieces of every file, and answers every protocol. What it lacks is "
            "anything Dell manufactured. The node is rented by the hour, and it can "
            "be deleted when the work is done, which no appliance can."
        ),
        novice=(
            "A cloud node: a virtual machine in Azure, which is a "
            "computer rented in software, with OneFS running on it. "
            "For the version the customer runs, Dell's deployment "
            "guide says which kinds of virtual machine are supported "
            "(the series named Ddv5, Ddsv5, Edv5 and Edsv5). It also "
            "says that every node in a cluster must be the same size, "
            "and that a cluster can have between 4 and 18 nodes. "
            "OneFS here is the same operating system that runs on a "
            "physical node. It joins the cluster, holds pieces of "
            "every file and answers requests in every supported way. "
            "What is missing is anything that Dell made in a factory. "
            "The node is rented by the hour. When the work is "
            "finished it can be deleted, which cannot be done with a "
            "machine you have bought."
        ),
        expert=(
            "An Azure VM running OneFS. Customer-managed edition: "
            "Ddv5, Ddsv5, Edv5 or Edsv5, one size per cluster, 4 to "
            "18 nodes. The same OneFS as an appliance node, minus "
            "anything Dell manufactured. Rented by the hour and "
            "deletable."
        ),
    )
)

_DISK_DESC = (
    L(
        standard=(
            "The Azure managed disks attached to one virtual machine — block devices "
            "that Azure provisions and keeps redundant on its own storage (locally "
            "redundant storage keeps three copies inside the data centre). Each node "
            "must carry the same number and size of disks, and premium SSD disks "
            "require the Ddsv5 or Edsv5 series. This is where the honest cost of the "
            "design sits: OneFS still applies its own protection across nodes (+2n "
            "by default, which survives two failed nodes), on top of disks Azure has "
            "already protected. The layering is deliberate — OneFS protects against "
            "losing a node, Azure against losing a device — but the capacity is "
            "paid for twice. The trace's disk count and size are illustrative."
        ),
        novice=(
            "The managed disks attached to one virtual machine. A "
            "managed disk is a storage drive that exists in software. "
            "Azure creates it and keeps its contents safe on Azure's "
            "own storage. In the basic arrangement, called locally "
            "redundant storage, Azure keeps three copies inside the "
            "data centre. Every node must have the same number of "
            "disks, of the same size. The faster premium SSD disks "
            "can only be used with two series of virtual machine, "
            "Ddsv5 and Edsv5. This block is where the honest cost of "
            "the design shows. OneFS still adds its own protection "
            "across the nodes. The standard level, called +2n, "
            "survives two nodes failing. It does this on top of disks "
            "that Azure has already protected. The doubling is "
            "deliberate. OneFS guards against losing a whole node, "
            "and Azure guards against losing a storage device. But "
            "the storage is paid for twice. The number and size of "
            "disks used in this twin's sequence are illustrative."
        ),
        expert=(
            "Azure managed disks on one VM, redundant on Azure's side "
            "(LRS keeps three copies). Same count and size on every "
            "node; premium SSD needs Ddsv5 or Edsv5. OneFS still "
            "applies +2n across nodes on top: node loss versus device "
            "loss, deliberately layered, with capacity paid for "
            "twice. Trace disk figures are illustrative."
        ),
    )
)


def _slot(prefix: str, kind: str, label: str, idx: int, x: float, y: float,
          h: float, desc: str) -> ClusterRegion:
    return ClusterRegion(
        id=f"{prefix}-{idx}", kind=kind, label=f"{label} {idx}",
        x=x, y=y, w=_SLOT_W, h=h, description=desc,
    )


_PROTO_ONPREM = (
    L(
        standard=(
            "The access protocols the on-premises cluster serves: NFS (the Network "
            "File System, mounted by Linux and Unix clients), SMB (Server Message "
            "Block, the Windows file-sharing protocol) and S3 (object-style access "
            "over HTTP). Every node answers all of them, and all of them reach the "
            "same files. On-premises OneFS also speaks HDFS, the Hadoop interface; "
            "Dell and Microsoft list NFS, SMB and S3 for the Azure offering, so "
            "those three are what this map draws on both sides."
        ),
        novice=(
            "The different ways a computer can ask the cluster at the "
            "company's own site for files. Each way is called a "
            "protocol. NFS, the Network File System, is used by "
            "computers running Linux and Unix. SMB, Server Message "
            "Block, is the way Windows shares files. S3 treats files "
            "as \"objects\" fetched over the web. Every node answers "
            "all three, and all three reach the same files. The "
            "cluster at the company's site also speaks a fourth, "
            "HDFS, used by the Hadoop data-processing software. Dell "
            "and Microsoft list only NFS, SMB and S3 for the version "
            "in Azure. So those three are what this drawing shows on "
            "both sides."
        ),
        expert=(
            "On-premises access protocols: NFS, SMB and S3, every "
            "node, same files. On-premises OneFS also speaks HDFS; "
            "Dell and Microsoft list NFS, SMB and S3 for Azure, so "
            "the map draws those three on both sides."
        ),
    )
)

_PROTO_AZURE = (
    L(
        standard=(
            "The same protocol stack, running in Azure: NFS, SMB and S3, served by "
            "every cloud node. This block is the same size and the same kind as its "
            "on-premises twin on purpose. A Linux training job mounts an NFS export "
            "here exactly as it would in the data centre, with the same mount "
            "options and the same path beneath the mount point; Microsoft also "
            "describes mounting the S3 endpoint as a shortcut in Microsoft Fabric "
            "OneLake. Nothing translates between file and object formats — S3 here "
            "is a second way in to the same files, not a copy in another shape."
        ),
        novice=(
            "The same set of ways to ask for files, now running in "
            "Azure. They are NFS for Linux, SMB for Windows and S3 "
            "for access over the web, and every cloud node answers "
            "all of them. This block is drawn the same size and kind "
            "as its partner on the left on purpose. A job on a Linux "
            "computer that teaches an AI model attaches a shared "
            "folder here over NFS exactly as it would in the "
            "company's own data centre. The settings are the same, "
            "and the path to the files is the same. Microsoft also "
            "describes attaching the cluster's S3 address as a "
            "shortcut in OneLake, the storage layer of its analytics "
            "product Microsoft Fabric. Nothing here converts files "
            "into objects or back. S3 is a second door to the same "
            "files. It is not a copy in another form."
        ),
        expert=(
            "The same stack in Azure: NFS, SMB, S3 on every cloud "
            "node, drawn identical to its on-premises twin. An NFS "
            "mount takes the same options and path; Microsoft also "
            "describes the S3 endpoint as a Fabric OneLake shortcut. "
            "No file-to-object translation: S3 is a second way in."
        ),
    )
)

ANATOMY = ClusterAnatomy(
    id="powerscale-azure",
    name="Dell PowerScale for Microsoft Azure — OneFS on virtual machines",
    vendor="Dell Technologies, on Microsoft Azure",
    form_factor="Software: OneFS on Azure virtual machines with managed disks, in a customer virtual network",
    generation="Launched April 2024 as Dell APEX File Storage for Microsoft Azure; Dell-managed edition generally available September 2026",
    year=2026,
    width=100,
    height=64,
    overview=L(
        novice=(
            "Dell PowerScale is a storage system made of several computers, "
            "called nodes, that work together to offer one very large shared "
            "folder. The software that makes them act as one is called OneFS. "
            "Normally you buy the nodes as boxes and put them in your own "
            "building. This product is the same software with no boxes: "
            "OneFS runs on rented computers inside Microsoft's cloud, Azure, "
            "and stores its data on rented cloud disks. The picture shows "
            "both. On the left is a cluster of real boxes in a company's own "
            "data centre. On the right is the cloud version. Look at the top "
            "three rows: the programs that use the files, the ways they ask "
            "for files, and the shared folder itself are drawn the same on "
            "both sides, because they are the same. Only the bottom three "
            "rows differ: boxes become rented virtual machines, drives become "
            "rented disks, and the building becomes Azure's network. In the "
            "narrow gap between the two sides are a copying service called "
            "SyncIQ and the network line the copies travel over. Because both "
            "ends run the same software, files copied across keep their "
            "names, their folders and their permissions, and a program in the "
            "cloud opens them exactly as it would at home. The costs are real "
            "and the picture shows them too: the line in the middle is "
            "narrow, so the first copy takes a long time, and the cloud "
            "version cannot grow nearly as large as the one made of boxes."
        ),
        plain=(
            "Dell PowerScale for Microsoft Azure is PowerScale's operating "
            "system, OneFS, running on Azure virtual machines with Azure "
            "managed disks attached, inside your own virtual network. Dell "
            "launched it in April 2024 as APEX File Storage for Microsoft "
            "Azure and has since renamed it. The map puts an on-premises "
            "PowerScale cluster on the left and the Azure cluster on the "
            "right, row for row. The top three rows — clients, protocols, "
            "and the single file system rooted at /ifs — are the same kind "
            "of thing on both sides, because the software is the same. The "
            "bottom three rows are where the hardware is replaced: appliance "
            "nodes become virtual machines, drives become managed disks, and "
            "the data centre becomes a virtual network. Between the columns "
            "sit SyncIQ, OneFS's replication service, and the WAN link it "
            "sends data over. Since both ends are OneFS, a replicated "
            "dataset arrives with the same paths and permissions and is read "
            "over the same protocols, so nothing is converted and no "
            "application is rewritten. The costs: the link limits how fast "
            "data arrives, OneFS protects data on disks Azure already "
            "protects, and a cloud cluster tops out at 18 nodes where an "
            "on-premises one reaches 252."
        ),
        standard=(
            "Dell PowerScale for Microsoft Azure is OneFS — the operating "
            "system of Dell's scale-out network-attached storage — running "
            "as software on Azure virtual machines with managed disks, in a "
            "customer's virtual network. Dell launched it in April 2024 as "
            "APEX File Storage for Microsoft Azure; the current names are "
            "Dell PowerScale for Azure (customer-managed, deployed with "
            "Terraform into your own subscription) and Dell Managed "
            "PowerScale for Microsoft Azure (an Azure Native ISV Service "
            "that Dell operates, which Microsoft's Azure Storage blog "
            "reported generally available on September 10, 2026, in the East "
            "US region). The map draws the customer-managed edition, whose "
            "architecture Dell publishes, beside an on-premises cluster. "
            "Each block on the left has a twin of identical size on the "
            "right. Above the machine row the twins are the same kind — "
            "clients, protocols, one namespace rooted at /ifs — and from the "
            "machine row down they are different kinds: node becomes virtual "
            "machine, drives become managed disks, the data centre becomes "
            "an Azure virtual network. OneFS does not know which column it "
            "is in. That is why a dataset replicated with SyncIQ, OneFS's "
            "asynchronous replication, arrives as the same tree with the "
            "same paths, permissions and protocols, and why the trace's "
            "format-conversion and application-change counters stay at zero. "
            "The honest costs are drawn as well: the link in the gap is the "
            "narrowest block in its row and bounds every sync; OneFS's +2n "
            "protection is layered on disks Azure already keeps redundant; "
            "and Microsoft cites 18 nodes and 5.6 PiB for the "
            "customer-managed edition, against 252 nodes on-premises. Four "
            "nodes are drawn per side; the layout is a stylized mental model."
        ),
        technical=(
            "OneFS on Azure IaaS. Customer-managed edition (Dell PowerScale "
            "for Azure, ex-APEX File Storage for Microsoft Azure, April "
            "2024): Terraform-deployed into the customer subscription, 4–18 "
            "nodes of one VM size from the Ddv5/Ddsv5/Edv5/Edsv5 series, "
            "uniform managed-disk count and size per node, 10–5,760 TiB raw, "
            "+2n default protection, nodes in an availability set tied to a "
            "proximity placement group, internal and external subnets with "
            "network security groups. Dell-managed edition (Azure Native ISV "
            "Service, GA per Microsoft September 10, 2026, East US): up to "
            "8.4 PB in one namespace per Microsoft; its node internals are "
            "not published. The map mirrors an on-premises cluster against "
            "the cloud cluster: client, protocol and namespace kinds are "
            "shared; node/vm, media/manageddisk and facility/platform are "
            "the substituted pairs. SyncIQ (asynchronous, policy-based, "
            "read-only target) carries a directory tree across the WAN with "
            "paths, ACLs and protocol access intact — zero format "
            "conversions, zero application changes. Costs: link-bounded "
            "sync, double-layered redundancy, a scale ceiling an order of "
            "magnitude under the 252-node on-premises limit."
        ),
        expert=(
            "OneFS on Azure VMs and managed disks. Customer-managed: 4–18 "
            "nodes, ≤5,760 TiB raw, +2n default, availability set plus "
            "proximity placement group. Dell-managed: Azure Native ISV "
            "Service, GA September 2026 (East US), ≤8.4 PB per Microsoft, "
            "internals unpublished. Mirrored map: client/protocol/namespace "
            "identical; node→VM, media→managed disk, facility→VNet. SyncIQ "
            "across a bounded WAN, read-only target, same paths and ACLs. "
            "Zero conversions, zero application changes."
        ),
    ),
    regions=[
        # --- clients -------------------------------------------------------
        ClusterRegion(
            id="apps-onprem", kind="client", label="On-premises applications",
            x=LEFT_X, y=2, w=COLUMN_W, h=6,
            description=(
                L(
                    standard=(
                        "Whatever uses the file system in the data centre: "
                        "instruments writing results, render nodes, analytics jobs, "
                        "people's home directories. They mount a path over NFS or "
                        "SMB and keep doing so for the whole trace. Nothing in this "
                        "twin cuts them over, pauses them, or asks them to change — "
                        "the Azure cluster is an extension of this estate, not a "
                        "replacement for it."
                    ),
                    novice=(
                        "Everything in the company's own data centre that uses "
                        "the file system. That might be laboratory instruments "
                        "saving results, computers producing film frames, "
                        "programs analysing data, or people's personal folders. "
                        "Each of them attaches a path on the cluster, over NFS or "
                        "SMB, and goes on using it all the way through this "
                        "twin's sequence. Nothing here moves them somewhere else, "
                        "stops them for a while, or asks them to change. The "
                        "cluster in Azure is an addition to what the company has. "
                        "It does not replace it."
                    ),
                    expert=(
                        "On-premises consumers: instruments, render nodes, "
                        "analytics, home directories, mounted over NFS or SMB "
                        "throughout the trace. No cutover, pause or change; Azure "
                        "extends this estate."
                    ),
                )
            ),
        ),
        ClusterRegion(
            id="gpu-azure", kind="client", label="Azure compute and GPUs",
            x=LEFT_X + MIRROR_DX, y=2, w=COLUMN_W, h=6,
            description=(
                L(
                    standard=(
                        "Compute that lives in Azure and was never going to be "
                        "shipped to the data centre: GPU virtual machines for "
                        "training and inference, burst rendering, Azure's analytics "
                        "and AI services. This is the reason to put the file system "
                        "here at all. The job mounts the same path over the same "
                        "protocol it would use on-premises and reads data that sits "
                        "a few network hops away inside the same virtual network, "
                        "instead of across a WAN. The trace's application-changes "
                        "counter is about this block: it stays at zero."
                    ),
                    novice=(
                        "Computing power that lives in Azure and was never going "
                        "to be delivered to the company's data centre. It "
                        "includes rented machines with graphics processors (GPUs) "
                        "for teaching and running AI models, extra machines hired "
                        "for bursts of film rendering, and Azure's own services "
                        "for analysing data and for AI. This is the whole reason "
                        "for putting the file system here. A job attaches the "
                        "same path, in the same way, as it would at the company's "
                        "own site. The data it reads sits a few short steps away "
                        "inside the same private network in Azure, and not at the "
                        "far end of a long-distance link. One of the counters in "
                        "this twin's sequence counts how many changes had to be "
                        "made to the application. It is about this block, and it "
                        "stays at zero."
                    ),
                    expert=(
                        "Azure-resident compute: GPU VMs, burst rendering, Azure "
                        "analytics and AI services. The reason the file system is "
                        "here. Same path, same protocol, data a few hops away in "
                        "the same virtual network, not across a WAN. The "
                        "application-changes counter is about this block and "
                        "stays at zero."
                    ),
                )
            ),
        ),
        # --- protocols -----------------------------------------------------
        ClusterRegion(
            id="proto-onprem", kind="protocol", label="NFS · SMB · S3",
            x=LEFT_X, y=11, w=COLUMN_W, h=6, description=_PROTO_ONPREM,
        ),
        ClusterRegion(
            id="proto-azure", kind="protocol", label="NFS · SMB · S3",
            x=LEFT_X + MIRROR_DX, y=11, w=COLUMN_W, h=6, description=_PROTO_AZURE,
        ),
        # --- namespaces and the policy between them --------------------------
        ClusterRegion(
            id="ns-onprem", kind="namespace", label="One namespace — /ifs",
            x=LEFT_X, y=20, w=COLUMN_W, h=7,
            description=(
                L(
                    standard=(
                        "The on-premises cluster's single file system, rooted at "
                        "/ifs. OneFS never carves capacity into volumes — that "
                        "argument belongs to the DellPowerScale twin — so this is "
                        "one tree spanning every node. For this twin it is the "
                        "source: one directory beneath it, with every file, "
                        "permission and timestamp it contains, is what SyncIQ "
                        "replicates to Azure. It is the only left-hand block that "
                        "spans all four nodes."
                    ),
                    novice=(
                        "The single file system of the cluster at the company's "
                        "own site. Its top-level folder is always called /ifs. "
                        "OneFS never divides its storage into separate containers "
                        "(volumes), so this is one tree of folders spread over "
                        "every node. The DellPowerScale twin makes that argument "
                        "in full. In this twin, the tree is where the data comes "
                        "from. One folder somewhere under /ifs is what SyncIQ "
                        "copies to Azure, complete with every file in it, every "
                        "permission and every date stamp. This is the only block "
                        "on the left that stretches across all four nodes."
                    ),
                    expert=(
                        "The on-premises namespace, rooted at /ifs: one tree "
                        "across every node, no volumes (see the DellPowerScale "
                        "twin). Here it is the source; one directory with its "
                        "files, permissions and timestamps is what SyncIQ "
                        "replicates. The only left-hand block spanning all four "
                        "nodes."
                    ),
                )
            ),
        ),
        ClusterRegion(
            id="synciq", kind="replication", label="SyncIQ",
            x=GAP_X, y=20, w=GAP_W, h=7,
            description=(
                L(
                    standard=(
                        "SyncIQ is "
                        + term("SyncIQ", "OneFS's built-in asynchronous replication")
                        + ". A policy names a source directory on one cluster and a "
                        "target directory on another, and runs on a schedule: the "
                        "first run copies everything, and later runs send only the "
                        "blocks that changed since the last one. It is drawn level "
                        "with the two namespaces because that is what it joins — "
                        "it understands files, permissions and directory "
                        "structure, since both ends are OneFS, so nothing is "
                        "repackaged on the way. Two limits are worth knowing. The "
                        "target directory is read-only while the policy is in "
                        "force; making it writable is a deliberate failover. And "
                        "replication is not a backup: a file deleted or encrypted "
                        "at the source is deleted or encrypted at the target on "
                        "the next run. The DellPowerProtect twin covers what a "
                        "backup is."
                    ),
                    novice=(
                        "SyncIQ is the part of OneFS that copies data from one "
                        "cluster to another. It does this a little after the "
                        "fact, not at the same instant the data is written. You "
                        "give it a rule, called a policy, naming a folder on one "
                        "cluster and a folder on another. It then runs at set "
                        "times. The first run copies everything, and each later "
                        "run sends only the parts that have changed since the run "
                        "before. The drawing puts it level with the two file "
                        "systems because those are what it connects. Both ends "
                        "are OneFS, so it understands files, permissions and the "
                        "layout of folders, and nothing has to be repacked along "
                        "the way. There are two limits to know about. While the "
                        "policy is active, the folder at the receiving end can be "
                        "read and cannot be changed. Making it changeable is a "
                        "deliberate step called failover. And this copying is not "
                        "a backup. A file that is deleted or scrambled at the "
                        "source will be deleted or scrambled in the copy on the "
                        "next run. The DellPowerProtect twin explains what a "
                        "backup is."
                    ),
                    expert=(
                        "OneFS's built-in asynchronous replication: a policy from "
                        "source directory to target directory, full copy first, "
                        "changed blocks after. Drawn level with the namespaces it "
                        "joins; both ends are OneFS, so nothing is repackaged. "
                        "The target is read-only until a deliberate failover, and "
                        "replication is not a backup; see the DellPowerProtect "
                        "twin."
                    ),
                )
            ),
        ),
        ClusterRegion(
            id="ns-azure", kind="namespace", label="One namespace — /ifs",
            x=LEFT_X + MIRROR_DX, y=20, w=COLUMN_W, h=7,
            description=(
                L(
                    standard=(
                        "The Azure cluster's single file system, also rooted at "
                        "/ifs, because it is the same OneFS. It is drawn the same "
                        "size and kind as its on-premises twin and spans all four "
                        "cloud nodes. When the SyncIQ policy has run, the replicated "
                        "directory exists here at the same path with the same "
                        "access controls, and it is one file system at four nodes "
                        "or at eighteen. Microsoft cites a ceiling of 5.6 PiB for "
                        "the customer-managed edition and up to 8.4 PB in a single "
                        "namespace for the Dell-managed service."
                    ),
                    novice=(
                        "The single file system of the cluster in Azure. Its "
                        "top-level folder is also called /ifs, because this is "
                        "the same OneFS. The drawing makes it the same size and "
                        "kind as its partner on the left, and it stretches across "
                        "all four cloud nodes. Once the SyncIQ policy has run, "
                        "the copied folder exists here at the same path as at "
                        "home, with the same rules about who may open what. It is "
                        "still one file system whether the cluster has four nodes "
                        "or eighteen. Microsoft gives an upper limit of 5.6 PiB "
                        "for the version the customer runs, and up to 8.4 PB in "
                        "one file system for the service that Dell runs."
                    ),
                    expert=(
                        "The Azure namespace, also /ifs, drawn identical to its "
                        "on-premises twin across all four cloud nodes. After a "
                        "SyncIQ run the directory exists at the same path with "
                        "the same ACLs. Microsoft cites 5.6 PiB for "
                        "customer-managed and up to 8.4 PB in one namespace for "
                        "Dell-managed."
                    ),
                )
            ),
        ),
        # --- machines and the link between them ------------------------------
        *[_slot("node", "node", "Node", i + 1, x, 30, 12, _NODE_DESC)
          for i, x in enumerate(_SLOT_X)],
        ClusterRegion(
            id="link", kind="link", label="WAN link",
            x=GAP_X, y=30, w=GAP_W, h=12,
            description=(
                L(
                    standard=(
                        "The network circuit between the data centre and the Azure "
                        "virtual network — a private ExpressRoute circuit or a "
                        "site-to-site VPN. Every replicated byte crosses it, and it "
                        "is the slowest thing in the picture, which is why it is "
                        "drawn as the narrowest block in its row. The trace uses an "
                        "illustrative 10 Gb/s circuit of which replication gets 8 "
                        "Gb/s, about 3.6 terabytes an hour: a 108 TB dataset takes "
                        "30 hours for its first sync however many nodes sit at "
                        "either end. After that, only changes cross."
                    ),
                    novice=(
                        "The network connection between the company's data centre "
                        "and its private network in Azure. It is either a private "
                        "line that Microsoft calls ExpressRoute, or an encrypted "
                        "tunnel over the internet (a site-to-site VPN). Every "
                        "piece of copied data has to pass through it. It is also "
                        "the slowest thing in the picture, and that is why it is "
                        "drawn as the narrowest block in its row. The sequence "
                        "uses an illustrative line of 10 gigabits per second, of "
                        "which the copying is given 8. That moves about 3.6 "
                        "terabytes an hour. A collection of 108 TB therefore "
                        "takes 30 hours to copy the first time, no matter how "
                        "many nodes there are at either end. After that first "
                        "copy, only the changes cross."
                    ),
                    expert=(
                        "ExpressRoute circuit or site-to-site VPN: every "
                        "replicated byte crosses it, and it is the bottleneck, "
                        "drawn narrowest. Illustrative 10 Gb/s with 8 Gb/s for "
                        "replication, about 3.6 TB an hour: 108 TB is a 30-hour "
                        "first sync regardless of node count. Then only changes."
                    ),
                )
            ),
        ),
        *[_slot("vm", "vm", "VM", i + 1, x + MIRROR_DX, 30, 12, _VM_DESC)
          for i, x in enumerate(_SLOT_X)],
        # --- media ---------------------------------------------------------
        *[_slot("drives", "media", "Drives", i + 1, x, 44, 6, _MEDIA_DESC)
          for i, x in enumerate(_SLOT_X)],
        *[_slot("disks", "manageddisk", "Disks", i + 1, x + MIRROR_DX, 44, 6, _DISK_DESC)
          for i, x in enumerate(_SLOT_X)],
        # --- what is underneath ------------------------------------------------
        ClusterRegion(
            id="datacenter", kind="facility", label="Your data centre",
            x=LEFT_X, y=53, w=COLUMN_W, h=7,
            description=(
                L(
                    standard=(
                        "The building under the appliances: racks, power feeds, "
                        "cooling, a back-end network switch pair, and the people "
                        "who replace failed parts. It is bought ahead of need and "
                        "it stays whether or not the cluster is busy. This row "
                        "exists in the drawing so that its Azure counterpart has "
                        "something to be compared with — an on-premises cluster's "
                        "cost is mostly here and in the row above, and it is the "
                        "part the cloud edition rents instead."
                    ),
                    novice=(
                        "The building underneath the physical machines. It means "
                        "the racks, the electricity supply, the cooling, a pair "
                        "of network switches that connect the nodes to each "
                        "other, and the people who come and replace parts that "
                        "fail. All of it is bought before it is needed, and all "
                        "of it stays there whether the cluster is busy or idle. "
                        "This row is in the drawing so that the matching row on "
                        "the Azure side has something to be compared with. Most "
                        "of what a cluster at a company's own site costs is here "
                        "and in the row above. This is the part that the cloud "
                        "version rents."
                    ),
                    expert=(
                        "The facility: racks, power, cooling, a back-end switch "
                        "pair, and the people who swap parts. Bought ahead of "
                        "need and fixed regardless of load. Drawn for comparison; "
                        "this row and the one above are most of an on-premises "
                        "cluster's cost, and what the cloud edition rents."
                    ),
                )
            ),
        ),
        ClusterRegion(
            id="azure-platform", kind="platform", label="Azure virtual network",
            x=LEFT_X + MIRROR_DX, y=53, w=COLUMN_W, h=7,
            description=(
                L(
                    standard=(
                        "What stands in for the building. For the customer-managed "
                        "edition Dell's deployment guide describes a virtual network "
                        "with an internal subnet (the cluster's back-end traffic) "
                        "and an external subnet (client access), network security "
                        "groups on the cluster's interfaces, and an availability "
                        "set tied to a proximity placement group: the availability "
                        "set spreads the nodes across racks so one rack failing "
                        "does not take the cluster down, and the placement group "
                        "keeps them close enough for back-end latency. A Terraform "
                        "module creates all of it in the customer's subscription. "
                        "In the Dell-managed edition these resources sit in Dell's "
                        "tenant and the customer sees one Azure resource; Dell has "
                        "not published that edition's internal layout."
                    ),
                    novice=(
                        "What takes the place of the building. For the version "
                        "the customer runs, Dell's deployment guide describes "
                        "several pieces. There is a private network in Azure, "
                        "split into two parts (subnets): an internal one for the "
                        "traffic between the nodes, and an external one that "
                        "clients connect to. There are rules that filter traffic "
                        "on the cluster's network connections, called network "
                        "security groups. And there are two settings that control "
                        "where Azure puts the nodes. An availability set spreads "
                        "them over different racks, so that one rack failing does "
                        "not stop the cluster. A proximity placement group keeps "
                        "them near enough to each other that the traffic between "
                        "nodes stays fast. A Terraform module, a script that "
                        "creates cloud resources, builds all of this in the "
                        "customer's own Azure account. In the version Dell runs, "
                        "these pieces are in Dell's account, and the customer "
                        "sees a single item in Azure. Dell has not published how "
                        "that version is laid out inside."
                    ),
                    expert=(
                        "Customer-managed: a virtual network with internal "
                        "(back-end) and external (client) subnets, NSGs on the "
                        "cluster interfaces, and an availability set tied to a "
                        "proximity placement group for rack spread with low "
                        "back-end latency, all created by Terraform in the "
                        "customer's subscription. Dell-managed: in Dell's tenant, "
                        "one Azure resource, internals unpublished."
                    ),
                )
            ),
        ),
    ],
    stats=[
        Stat(label="What it is", value="PowerScale OneFS as software on Azure virtual machines and managed disks"),
        Stat(label="Names", value="Launched April 2024 as APEX File Storage for Microsoft Azure; now Dell PowerScale for Microsoft Azure"),
        Stat(label="Editions", value="Customer-managed (Terraform, your subscription) and Dell-managed (Azure Native ISV Service)"),
        Stat(label="Dell-managed status", value="Generally available September 10, 2026, East US only (Microsoft's Azure Storage blog)"),
        Stat(label="Customer-managed scale", value="4 to 18 nodes; 10 to 5,760 TiB raw (5.6 PiB)"),
        Stat(label="Dell-managed scale", value="Up to 8.4 PB in one namespace (Microsoft's figure)"),
        Stat(label="On-premises scale, for comparison", value="3 to 252 nodes"),
        Stat(label="Protocols", value="NFS, SMB, S3"),
        Stat(label="Protection", value="+2n by default, on disks Azure already keeps redundant"),
        Stat(label="Replication", value="SyncIQ, asynchronous; target read-only while the policy is active"),
        Stat(label="Format conversions to move a dataset", value="Zero"),
        Stat(label="Not published", value="The Dell-managed edition's node and disk layout; pricing"),
    ],
    photo=MIRROR_ILLO,
    sources=[
        SourceLink(
            label="Unveiling APEX File Storage for Microsoft Azure — running PowerScale OneFS on Azure (Dell InfoHub)",
            url="https://infohub.delltechnologies.com/p/unveiling-apex-file-storage-for-microsoft-azure-running-powerscale-onefs-on-azure/",
        ),
        SourceLink(
            label="Dell PowerScale for Microsoft Azure: Deployment Guide (Dell InfoHub) — 4–18 nodes, VM series, disk rules, 10–5,760 TiB raw, +2n default, availability set and proximity placement group",
            url="https://www.dell.com/en-us/infohub/articles/dell-powerscale-for-microsoft-azure-deployment-guide",
        ),
        SourceLink(
            label="Dell APEX File Storage for Microsoft Azure brings a powerful new option to our customers (Microsoft Azure Storage blog, November 19, 2024) — 18 nodes and 5.6 PiB; Dell-managed preview planned for the first half of 2025",
            url="https://techcommunity.microsoft.com/blog/azurestorageblog/-/4297031",
        ),
        SourceLink(
            label="Dell Managed PowerScale for Microsoft Azure is now generally available (Microsoft Azure Storage blog, September 10, 2026) — East US, up to 8.4 PB in one namespace, NFS/SMB/S3",
            url="https://techcommunity.microsoft.com/blog/azurestorageblog/dell-managed-powerscale-for-microsoft-azure-is-now-generally-available/4555367",
        ),
        SourceLink(
            label="Introducing Dell PowerScale for Azure, now in public preview (Microsoft partner blog, November 2025)",
            url="https://techcommunity.microsoft.com/blog/partnernews/introducing-dell-powerscale-for-azure-now-in-public-preview/4467749",
        ),
        SourceLink(
            label="Dell ignites Azure PowerScale portation (Blocks & Files, November 18, 2025) — 8.4 PB, SyncIQ, Dell's unattributed 4x performance claim",
            url="https://blocksandfiles.com/2025/11/18/dell-ignites-azure-powerscale-portation-puts-powerstore-in-azure-local-private-cloud/",
        ),
        SourceLink(
            label="Dell adds APEX file and protection services for Azure (Blocks & Files, November 20, 2024)",
            url="https://blocksandfiles.com/2024/11/20/dell-adds-apex-file-and-protection-services-for-azure/",
        ),
        SourceLink(
            label="Dell APEX File Storage for Microsoft Azure — solution brief (Dell)",
            url="https://www.delltechnologies.com/asset/en-us/products/storage/briefs-summaries/dell-apex-file-storage-for-microsoft-azure-solution-brief.pdf",
        ),
        SourceLink(
            label="Dell press release, Microsoft Ignite, November 2024 — the Dell-managed edition announced",
            url="https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2024~11~microsoft-ignite.htm",
        ),
        SourceLink(
            label="Dell PowerScale for Azure — Microsoft Learn (Azure Native ISV Services)",
            url="https://learn.microsoft.com/en-us/azure/partner-solutions/dell/overview",
        ),
    ],
)


# --- Flow paths (future_enhancements/11) -----------------------------------
# The SyncIQ run's data, for the moving markers on the trace page: from the
# on-premises node row to the WAN link, and from the link to the Azure
# virtual machines, along the wire the map already draws. Each line sits in
# the gap between a column and the link block, so no marker crosses a label.
# Both share one label and one field, ``link_gbps``, which is zero on every
# step where nothing is being replicated.
from twinkit.flow import FlowPath  # noqa: E402

_SYNC = dict(
    kind="data", label="SyncIQ data over the WAN link",
    rate_field="link_gbps", unit="Gb/s",
)


def _flow_paths() -> list[FlowPath]:
    link = next(r for r in ANATOMY.regions if r.kind == "link")
    nodes = [r for r in ANATOMY.regions if r.kind == "node"]
    vms = [r for r in ANATOMY.regions if r.kind == "vm"]
    y = link.y + link.h / 2
    return [
        FlowPath(
            id="nodes-to-link", **_SYNC,
            points=[(max(r.x + r.w for r in nodes), y), (link.x, y)],
        ),
        FlowPath(
            id="link-to-azure", **_SYNC,
            points=[(link.x + link.w, y), (min(r.x for r in vms), y)],
        ),
    ]


ANATOMY = ANATOMY.model_copy(update={"flow_paths": _flow_paths()})
