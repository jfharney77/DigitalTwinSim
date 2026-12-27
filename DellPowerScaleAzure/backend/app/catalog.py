"""Catalog: what you actually choose when you put OneFS in Azure, as backend
data.

Written for a technically skilled reader new to the product: OneFS, SyncIQ,
managed disks, virtual networks and protection levels are spelled out on first
use. Categories map to the map regions in ``anatomy.py`` via ``region_ids``,
and ``tests/test_catalog.py`` enforces that every id resolves.

The ordering says something. The first decision is who operates the cluster,
because the two editions are different products at the infrastructure layer
and the same product above it. There is no "data conversion" or "application
integration" category, because the product's claim is that neither exists.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_NODES = [f"node-{i}" for i in range(1, 5)]
_DRIVES = [f"drives-{i}" for i in range(1, 5)]
_VMS = [f"vm-{i}" for i in range(1, 5)]
_DISKS = [f"disks-{i}" for i in range(1, 5)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="edition",
        name="Edition: who runs it",
        blurb=(
            "The same OneFS either way. What differs is whose Azure "
            "subscription holds the virtual machines and who patches them."
        ),
        limits="Two editions; Dell-managed is in the East US region only at general availability",
        region_ids=["azure-platform", *_VMS],
        options=[
            CatalogOption(
                id="customer-managed",
                name="Dell PowerScale for Azure — customer-managed",
                summary=(
                    "You deploy OneFS into your own subscription with "
                    "Terraform and operate it yourself."
                ),
                details=(
                    L(
                        standard=(
                            "Launched in April 2024 as Dell APEX File Storage for "
                            "Microsoft Azure and since renamed. It is bought through "
                            "the Azure Marketplace and deployed with a Terraform "
                            "module, "
                            + term("Terraform module", "a script that describes cloud resources so a tool can create them")
                            + ". The virtual machines, disks and network sit in your "
                            "subscription, so you see and pay for each of them "
                            "directly, and you carry out OneFS upgrades and capacity "
                            "changes as you would on an appliance cluster. This is the "
                            "edition whose architecture Dell documents in detail, and "
                            "the one the map and the trace draw: 4 to 18 nodes and 10 "
                            "to 5,760 TiB of raw capacity."
                        ),
                        novice=(
                            "This is the version you run yourself. It was launched in "
                            "April 2024 under the name Dell APEX File Storage for "
                            "Microsoft Azure and has been renamed since. You buy it "
                            "through the Azure Marketplace, Microsoft's shop for "
                            "software that runs in its cloud. You set it up with a "
                            "Terraform module, which is a script that describes the "
                            "cloud resources you want so that a tool can create them "
                            "for you. The virtual machines (rented computers), the "
                            "disks and the network all sit in your own Azure account, "
                            "which Azure calls a subscription. You can see each one "
                            "and you pay for each one directly. Upgrading OneFS and "
                            "changing the amount of storage are your jobs, just as "
                            "they would be on a cluster of Dell's physical machines. "
                            "Dell documents the design of this version in detail, and "
                            "it is the one this twin draws and plays back: between 4 "
                            "and 18 nodes, and between 10 and 5,760 TiB of storage "
                            "before protection is taken off."
                        ),
                        expert=(
                            "Launched April 2024 as Dell APEX File Storage for "
                            "Microsoft Azure, since renamed. Azure Marketplace "
                            "purchase, Terraform deployment; VMs, disks and network "
                            "in your subscription, OneFS upgrades and capacity "
                            "changes yours. The documented edition the map and trace "
                            "draw: 4 to 18 nodes, 10 to 5,760 TiB raw."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="dell-managed",
                name="Dell Managed PowerScale for Microsoft Azure",
                summary=(
                    "Dell runs the infrastructure in its own tenant; you "
                    "create a file system from the Azure portal."
                ),
                details=(
                    L(
                        standard=(
                            "Announced at Microsoft Ignite in November 2024 with a "
                            "public preview planned for the first half of 2025. The "
                            "preview arrived in November 2025, and Microsoft's Azure "
                            "Storage blog reported general availability on September "
                            "10, 2026, in the East US region. It is an Azure Native "
                            "ISV Service: a partner product that appears as a "
                            "resource in the Azure portal, command line and "
                            "PowerShell, and is billed through the Azure account. "
                            "Dell implements and operates the infrastructure and "
                            "performs upgrades; the customer mounts and administers "
                            "the file system. Microsoft cites up to 8.4 PB in a "
                            "single namespace. Blocks & Files reported that it runs "
                            "on custom compute with non-volatile memory that is "
                            "exclusive to Dell, and that Dell claims up to four "
                            "times the performance of an unnamed closest competitor. "
                            "Dell has not published the node count, disk layout or "
                            "protection scheme behind the service, so this twin does "
                            "not draw them."
                        ),
                        novice=(
                            "This is the version Dell runs for you. It was announced "
                            "at Microsoft's Ignite conference in November 2024, with "
                            "a trial open to the public (a public preview) planned "
                            "for the first half of 2025. The preview actually arrived "
                            "in November 2025. Microsoft's Azure Storage blog "
                            "reported that it became generally available on September "
                            "10, 2026, in one Azure region, East US. It is what "
                            "Microsoft calls an Azure Native ISV Service. That means "
                            "a product from a partner company that shows up as an "
                            "item in Azure's own control screens and command-line "
                            "tools, and is charged on the Azure bill. Dell builds and "
                            "runs the machinery underneath and does the upgrades. The "
                            "customer connects to the file system and manages what is "
                            "in it. Microsoft says a single file system can hold up "
                            "to 8.4 PB. The trade publication Blocks & Files reported "
                            "that it runs on specially built computers, exclusive to "
                            "Dell, that include a kind of memory that keeps its "
                            "contents without power, and that Dell claims up to four "
                            "times the performance of its closest competitor, which "
                            "Dell did not name. Dell has not published how many nodes "
                            "are behind the service, how the disks are arranged, or "
                            "how the data is protected. So this twin does not draw "
                            "them."
                        ),
                        expert=(
                            "Announced at Ignite, November 2024; preview November "
                            "2025; GA September 10, 2026 in East US per Microsoft's "
                            "Azure Storage blog. An Azure Native ISV Service: Dell "
                            "operates and upgrades, the customer mounts and "
                            "administers. Up to 8.4 PB in one namespace (Microsoft). "
                            "Blocks & Files reports Dell-exclusive custom compute "
                            "with non-volatile memory and an unattributed 4x "
                            "performance claim. Node count, disk layout and "
                            "protection are unpublished and not drawn."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cloud-nodes",
        name="Cloud nodes",
        blurb=(
            "A node is a virtual machine. Its size sets the processors, "
            "memory and network bandwidth each node contributes."
        ),
        limits="4 to 18 nodes; every node the same size; 32 virtual CPUs minimum (Dell's deployment guide)",
        region_ids=_VMS,
        options=[
            CatalogOption(
                id="general-purpose-vm",
                name="General-purpose virtual machines (Ddv5 / Ddsv5 series)",
                summary="Balanced processor and memory per node.",
                details=(
                    L(
                        standard=(
                            "Azure groups virtual machine sizes into series. The D "
                            "series balances processors against memory. Dell's "
                            "deployment guide lists the Ddv5 and Ddsv5 series as "
                            "supported, with a minimum of 32 virtual CPUs per node; "
                            "the 's' in Ddsv5 marks sizes that can attach premium "
                            "SSD disks. A node's network bandwidth follows its size, "
                            "so the size also sets how fast clients can read from "
                            "it. Every node in a cluster must be the same size, "
                            "which keeps the nodes identical in role, as OneFS "
                            "expects."
                        ),
                        novice=(
                            "In Azure you rent virtual machines, and they come in "
                            "sizes that Microsoft groups into named series. The D "
                            "series is the all-rounder, with a balance of processing "
                            "power and memory. Dell's deployment guide says two D "
                            "series are supported, called Ddv5 and Ddsv5, and that "
                            "each node needs at least 32 virtual processors. The "
                            "letter \"s\" in Ddsv5 marks the sizes that can have "
                            "Azure's faster premium SSD disks attached. How much "
                            "network traffic a virtual machine can carry depends on "
                            "its size, so the size you pick also decides how fast "
                            "clients can read from that node. Every node in a cluster "
                            "has to be the same size. That keeps all the nodes doing "
                            "the same job, which is how OneFS expects a cluster to "
                            "be."
                        ),
                        expert=(
                            "Dell's guide supports Ddv5 and Ddsv5, minimum 32 vCPUs "
                            "per node; the 's' sizes can attach premium SSD. Network "
                            "bandwidth follows size, so size sets client read rate. "
                            "All nodes must be the same size."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="memory-optimized-vm",
                name="Memory-optimized virtual machines (Edv5 / Edsv5 series)",
                summary="More memory per processor, for cache-heavy workloads.",
                details=(
                    L(
                        standard=(
                            "The E series carries more memory for each virtual CPU. "
                            "OneFS uses memory as a read cache, so workloads that "
                            "re-read the same data — a training job making many "
                            "passes over a corpus — benefit. Dell's guide lists Edv5 "
                            "and Edsv5 as supported. The cost per node is higher, "
                            "and because all nodes must match, the choice applies to "
                            "the whole cluster."
                        ),
                        novice=(
                            "Azure's E series of virtual machines has more memory for "
                            "each virtual processor than the D series. OneFS uses a "
                            "node's memory to keep copies of data that was read "
                            "recently, so the next read of the same data is quick. "
                            "This is called a read cache. Work that reads the same "
                            "data again and again gains from it. A good example is a "
                            "job that teaches an AI model by going over the same "
                            "collection of files many times. Dell's guide says the "
                            "Edv5 and Edsv5 series are supported. Each node costs "
                            "more than a D series one. And since every node in a "
                            "cluster has to be the same, choosing the E series means "
                            "paying more for all of them."
                        ),
                        expert=(
                            "More memory per vCPU; OneFS uses it as read cache, which "
                            "helps workloads that re-read the same data, such as "
                            "multi-pass training. Edv5 and Edsv5 supported. Costs "
                            "more per node, and the choice applies cluster-wide."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="managed-disks",
        name="Managed disks",
        blurb=(
            "The drives are rented block devices that Azure already stores "
            "redundantly. OneFS treats them as ordinary drives."
        ),
        limits="Same disk count and size on every node; 10 to 5,760 TiB raw per cluster",
        region_ids=_DISKS,
        options=[
            CatalogOption(
                id="premium-ssd",
                name="Premium SSD managed disks",
                summary="Flash-backed disks with provisioned performance.",
                details=(
                    L(
                        standard=(
                            "A managed disk is "
                            + term("managed disk", "a virtual drive Azure provisions and maintains")
                            + ". Premium SSD disks come in fixed sizes — a P50 is 4 TiB, "
                            "a P70 is 16 TiB — each with a set throughput. Dell's "
                            "guide supports them only on the Ddsv5 and Edsv5 series. "
                            "Not every combination is allowed: the guide's own example "
                            "is that 18 nodes with 25 P70 disks each would exceed the "
                            "5,760 TiB maximum. The trace uses 20 P50-class disks per "
                            "node as an illustration. Azure keeps three copies of each "
                            "locally redundant disk, which OneFS neither knows about "
                            "nor relies on."
                        ),
                        novice=(
                            "A managed disk is a storage drive that exists only in "
                            "software. Azure creates it and looks after it, and your "
                            "virtual machine uses it as if it were a real drive. "
                            "Premium SSD is the faster kind. It comes in fixed sizes "
                            "with code names. A P50 holds 4 TiB and a P70 holds 16 "
                            "TiB, and each size has a set limit on how fast data can "
                            "move. Dell's guide allows premium SSD only on two series "
                            "of virtual machine, Ddsv5 and Edsv5. Not every mix of "
                            "nodes and disks is allowed. The guide's own example is "
                            "that 18 nodes with 25 P70 disks each would go over the "
                            "maximum of 5,760 TiB. The sequence this twin plays uses "
                            "20 disks of the P50 size on each node, as an "
                            "illustration. One more thing to know: Azure quietly "
                            "keeps three copies of each of these disks in its data "
                            "centre. OneFS does not know that and does not depend on "
                            "it."
                        ),
                        expert=(
                            "Fixed sizes with set throughput: P50 is 4 TiB, P70 is 16 "
                            "TiB. Supported only on Ddsv5 and Edsv5. Not every "
                            "combination fits: 18 nodes × 25 P70 exceeds the 5,760 "
                            "TiB maximum. The trace uses 20 P50-class disks per node "
                            "(illustrative). Azure's three LRS copies are invisible "
                            "to OneFS."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="standard-disks",
                name="Standard managed disks",
                summary="Cheaper, slower disks for capacity-led clusters.",
                details=(
                    "Azure's standard disk tiers cost less per tebibyte and "
                    "deliver less throughput. They suit a replica held for "
                    "disaster recovery that is rarely read. Dell's guide "
                    "ties premium SSD to the 's' virtual machine sizes; "
                    "check the current guide for which standard tiers each "
                    "series supports, since this twin has not verified the "
                    "full matrix."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protection",
        name="Protection level",
        blurb=(
            "OneFS protects files across nodes with erasure coding, on top "
            "of disks Azure already protects. The capacity is paid for "
            "twice; the two layers cover different failures."
        ),
        limits="+2n by default; +2d:1n supported with capacity restrictions (Dell's deployment guide)",
        region_ids=[*_VMS, *_DISKS],
        options=[
            CatalogOption(
                id="plus-2n",
                name="+2n — survive two node failures",
                summary="The default: any two nodes can be lost.",
                details=(
                    L(
                        standard=(
                            "Erasure coding stores computed parity alongside data "
                            "so that lost pieces can be rebuilt. At +2n OneFS "
                            "writes two parity units per stripe on separate nodes, "
                            "so the cluster keeps serving with any two nodes down. "
                            "On four nodes that is two data units and two parity "
                            "units per stripe, about half the raw capacity; the "
                            "overhead falls as nodes are added. In Azure a node "
                            "failure usually means a virtual machine or its host "
                            "went away, which the redundancy inside a managed disk "
                            "does nothing about, and that is why the second layer "
                            "exists. The usable figures in this twin are "
                            "illustrative."
                        ),
                        novice=(
                            "Erasure coding is a way of protecting data. Alongside "
                            "the data, the system stores some extra calculated pieces "
                            "called parity. If part of the data is lost, it can be "
                            "worked out again from what is left. OneFS writes each "
                            "file in rows called stripes. At the level named +2n, "
                            "every stripe gets two parity pieces, and they are put on "
                            "different nodes. The cluster can then keep working with "
                            "any two nodes out of action. On four nodes that means "
                            "each stripe is two pieces of data and two of parity, so "
                            "about half of the storage you rent holds your files. The "
                            "share lost to parity gets smaller as you add nodes. Why "
                            "protect the data again when Azure already keeps copies "
                            "of every disk? Because in Azure a node usually fails "
                            "when a virtual machine, or the computer it runs on, goes "
                            "away. Copies inside a disk do nothing about that. The "
                            "figures for usable space in this twin are illustrative."
                        ),
                        expert=(
                            "Two parity units per stripe on separate nodes; any two "
                            "nodes can be down. On four nodes that is 2+2, about half "
                            "of raw, with overhead falling as nodes are added. An "
                            "Azure node failure is a VM or host loss, which "
                            "disk-level redundancy does not cover. Usable figures "
                            "here are illustrative."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="plus-2d-1n",
                name="+2d:1n — survive two disk failures or one node",
                summary="Less overhead, less node-failure tolerance.",
                details=(
                    L(
                        standard=(
                            "This level tolerates two failed drives or one failed "
                            "node. It spends less capacity on parity. Since Azure "
                            "already makes each managed disk redundant, protecting "
                            "against drive loss a second time buys little, and the "
                            "argument for this level is that it reduces what is "
                            "paid twice. Dell supports it with additional capacity "
                            "restrictions described in the deployment guide."
                        ),
                        novice=(
                            "This protection level lets the cluster carry on if two "
                            "drives fail, or if one whole node fails. It uses less of "
                            "the storage for parity, the extra pieces from which lost "
                            "data is rebuilt. There is a reasonable case for it in "
                            "the cloud. Azure already keeps copies of every managed "
                            "disk, so guarding against a lost drive a second time "
                            "gains little. Choosing this level cuts down the amount "
                            "of protection you pay for twice. Dell supports it, with "
                            "some extra limits on capacity that are set out in the "
                            "deployment guide."
                        ),
                        expert=(
                            "Tolerates two drives or one node, with less parity. "
                            "Since Azure already makes each disk redundant, the case "
                            "for it is paying twice for less. Supported with "
                            "additional capacity restrictions in the deployment "
                            "guide."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="onefs",
        name="OneFS data services",
        blurb=(
            "The features above the machines arrive with the software, "
            "because it is the same software."
        ),
        limits="One namespace per cluster, rooted at /ifs",
        region_ids=["ns-azure", "ns-onprem"],
        options=[
            CatalogOption(
                id="single-namespace",
                name="One file system, no volumes",
                summary="The whole cluster is one tree under /ifs.",
                details=(
                    L(
                        standard=(
                            "OneFS does not divide capacity into volumes. Every "
                            "node holds part of every file and the cluster presents "
                            "one directory tree. The DellPowerScale twin in this "
                            "repo is about that property and what it does for "
                            "growth. Here it matters for a narrower reason: a "
                            "replicated directory lands in a file system with the "
                            "same shape as the one it left, so its path can be the "
                            "same."
                        ),
                        novice=(
                            "Many storage systems make you divide the space into "
                            "separate containers, called volumes. OneFS does not. "
                            "Every node holds a part of every file, and the whole "
                            "cluster shows up as a single tree of folders. The "
                            "DellPowerScale twin in this repo is about that feature "
                            "and how it makes growing easy. In this twin it matters "
                            "for a smaller reason. When a folder is copied from the "
                            "cluster at home to the cluster in Azure, it arrives in a "
                            "file system laid out the same way as the one it came "
                            "from. So the folder can keep exactly the same path, and "
                            "programs that look for it there will find it."
                        ),
                        expert=(
                            "No volumes: every node holds part of every file under "
                            "one tree (see the DellPowerScale twin). Here it matters "
                            "because a replicated directory lands in a file system of "
                            "the same shape, so its path is unchanged."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="data-reduction",
                name="Compression and deduplication",
                summary="Inline data reduction, as on the appliances.",
                details=(
                    L(
                        standard=(
                            "Microsoft's announcement lists compression and "
                            "deduplication among the cloud offering's capabilities. "
                            "Compression re-encodes data to take less space; "
                            "deduplication stores identical blocks once. In a cloud "
                            "cluster, where every tebibyte is rented by the month "
                            "and then reduced again by protection overhead, the "
                            "saving is worth more than on owned hardware. Neither "
                            "vendor publishes a reduction ratio for Azure, and the "
                            "twin does not assume one."
                        ),
                        novice=(
                            "Microsoft's announcement lists compression and "
                            "deduplication among the things the cloud version can do. "
                            "Both make data take up less room. Compression rewrites "
                            "data in a more compact form. Deduplication notices when "
                            "the same block of data appears more than once and stores "
                            "it a single time. In a cloud cluster this saves more "
                            "money than it would on equipment you own. Every unit of "
                            "storage is rented by the month, and then some of it is "
                            "used up again by protection. Neither Dell nor Microsoft "
                            "publishes how much space is saved in Azure, and this "
                            "twin does not assume a figure."
                        ),
                        expert=(
                            "Compression and deduplication, listed by Microsoft. "
                            "Worth more in the cloud, where every tebibyte is rented "
                            "monthly and then cut again by protection overhead. No "
                            "reduction ratio is published for Azure and none is "
                            "assumed."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cloudpools",
                name="CloudPools tiering to Azure Blob Storage",
                summary="Cold files move to object storage; their paths stay.",
                details=(
                    L(
                        standard=(
                            "CloudPools is "
                            + term("CloudPools", "OneFS's tiering to object storage")
                            + ": files that match a policy, usually by age, have their "
                            "data moved to a bucket while a small stub stays in the "
                            "file system at the original path. Microsoft lists tiering "
                            "to Azure Blob Storage for cost optimization. This is the "
                            "one place where data managed by the product is held in an "
                            "object store, and the file system, not the application, "
                            "deals with it: a read of a tiered file recalls the data."
                        ),
                        novice=(
                            "CloudPools is a OneFS feature that moves files nobody is "
                            "using to cheaper storage. You set a rule, usually based "
                            "on how old a file is. For files that match, OneFS moves "
                            "the contents into object storage, a simpler and cheaper "
                            "kind of storage where data is kept in containers called "
                            "buckets. It leaves a small placeholder, called a stub, "
                            "in the file system at the file's original path. "
                            "Microsoft lists this kind of move to Azure Blob Storage "
                            "as a way to cut costs. It is the only place where data "
                            "looked after by this product sits in object storage. And "
                            "it is the file system that handles it, not your program. "
                            "When something reads a file that was moved, OneFS "
                            "fetches the contents back."
                        ),
                        expert=(
                            "OneFS tiering to object storage by policy, usually age: "
                            "data moves to a bucket, a stub stays at the original "
                            "path. Microsoft lists tiering to Azure Blob Storage. The "
                            "one place product-managed data sits in an object store, "
                            "and the file system handles it: a read recalls the data."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="protocols",
        name="Access protocols",
        blurb=(
            "The same protocol stack as an appliance cluster, served by "
            "every node."
        ),
        limits="NFS, SMB and S3 are the protocols Dell and Microsoft list for Azure",
        region_ids=["proto-azure", "proto-onprem"],
        options=[
            CatalogOption(
                id="nfs",
                name="NFS",
                summary="The Network File System, for Linux and Unix clients.",
                details=(
                    L(
                        standard=(
                            "Linux compute — which is what most GPU training runs "
                            "on — mounts an export and reads files with ordinary "
                            "system calls. The mount in Azure takes the same "
                            "options and exposes the same path as the mount "
                            "on-premises. That is the mechanism behind the trace's "
                            "zero for application changes."
                        ),
                        novice=(
                            "NFS is the usual way computers running Linux use files "
                            "that are kept on another machine. Most AI training runs "
                            "on Linux. The computer attaches a shared folder, which "
                            "NFS calls an export, and this attaching is called "
                            "mounting. Programs then open and read the files with the "
                            "same ordinary operations they use for files on their own "
                            "disk. In Azure the mount is set up with the same options "
                            "and shows the same path as the mount back in the "
                            "company's data centre. That is why the count of "
                            "application changes in this twin's sequence stays at "
                            "zero."
                        ),
                        expert=(
                            "Linux compute mounts an export and reads with ordinary "
                            "system calls. The Azure mount takes the same options and "
                            "exposes the same path as on-premises, which is the "
                            "mechanism behind the trace's zero application changes."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="smb",
                name="SMB",
                summary="Server Message Block, for Windows clients.",
                details=(
                    L(
                        standard=(
                            "Windows workstations and servers map shares over SMB. "
                            "OneFS stores Windows access control lists and Unix "
                            "permissions on the same files and maps identities "
                            "between the two. Since SyncIQ replicates those "
                            "permissions, a share re-created in Azure enforces the "
                            "same access as the one at home, provided the cloud "
                            "cluster is joined to the same directory service."
                        ),
                        novice=(
                            "SMB is the way Windows computers use shared folders on "
                            "another machine. OneFS keeps two kinds of permission on "
                            "the same files: the access lists Windows uses and the "
                            "simpler permissions Unix and Linux use. It also matches "
                            "up a person's identity between the two. SyncIQ, the "
                            "feature that copies data between clusters, copies those "
                            "permissions along with the files. So a shared folder set "
                            "up again in Azure lets in and keeps out exactly the same "
                            "people as the one at home. There is one condition. The "
                            "cloud cluster has to be connected to the same directory "
                            "service, the system that holds the list of users, as the "
                            "cluster at home."
                        ),
                        expert=(
                            "OneFS stores Windows ACLs and Unix permissions on the "
                            "same files and maps identities. SyncIQ replicates them, "
                            "so a share re-created in Azure enforces the same access, "
                            "provided the cloud cluster joins the same directory "
                            "service."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="s3",
                name="S3",
                summary="Object-style access to the same files over HTTP.",
                details=(
                    L(
                        standard=(
                            "The S3 interface presents directories as buckets and "
                            "files as objects. It is another way in to the same "
                            "data, not a second copy. Microsoft describes mounting "
                            "this endpoint as a shortcut in Microsoft Fabric "
                            "OneLake, which lets Azure analytics services read "
                            "OneFS data in place."
                        ),
                        novice=(
                            "S3 is a way of reaching stored data over the web that "
                            "was made popular by cloud object storage. Through this "
                            "interface OneFS presents its folders as \"buckets\" and "
                            "its files as \"objects\". It is a different door into the "
                            "same data. Nothing is copied into another form. "
                            "Microsoft describes one use for it. Its analytics "
                            "product, Microsoft Fabric, has a storage layer called "
                            "OneLake, and the S3 address of the cluster can be "
                            "attached there as a shortcut. Azure's analytics services "
                            "can then read the OneFS data where it sits."
                        ),
                        expert=(
                            "Directories as buckets, files as objects: another way in "
                            "to the same data, not a copy. Microsoft describes "
                            "mounting the endpoint as a Microsoft Fabric OneLake "
                            "shortcut for in-place analytics."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="replication",
        name="Replication",
        blurb=(
            "SyncIQ joins a directory on one cluster to a directory on "
            "another. Both ends are OneFS, so files travel as files."
        ),
        limits="Asynchronous; the target is read-only while the policy is active",
        region_ids=["synciq", "ns-onprem", "ns-azure"],
        options=[
            CatalogOption(
                id="synciq-scheduled",
                name="SyncIQ scheduled replication",
                summary=(
                    "A full first copy, then scheduled runs that send only "
                    "changes."
                ),
                details=(
                    L(
                        standard=(
                            "A SyncIQ policy names a source directory, a target "
                            "cluster and a target directory. The first run copies "
                            "everything. Later runs compare the source with a "
                            "snapshot kept from the previous run and send the "
                            "difference. It is asynchronous, so the target trails "
                            "the source by up to one schedule interval plus one "
                            "job's run, and that sum is the recovery point if "
                            "the source is lost. "
                            "It is also faithful: deletions and corrupted files "
                            "replicate like any other change. Replication keeps a "
                            "second copy current; it is not a backup, and the "
                            "DellPowerProtect twin covers the difference."
                        ),
                        novice=(
                            "SyncIQ copies a folder from one OneFS cluster to another "
                            "and keeps the copy up to date. You write a rule, called "
                            "a policy, that names the folder to copy, the cluster to "
                            "copy it to, and the folder to put it in there. The first "
                            "time the policy runs, it copies everything. Each later "
                            "run compares the folder with a frozen picture of it (a "
                            "snapshot) kept from the run before, and sends only what "
                            "changed. The copying is not instant. The copy can be "
                            "behind the original by as much as the time between two "
                            "runs plus the time one run takes. If the original "
                            "is lost, that is how much recent "
                            "work is lost too, a figure known as the recovery point. "
                            "The copying is also completely faithful. If a file is "
                            "deleted or damaged at the source, the deletion or the "
                            "damage is copied across like any other change. So this "
                            "keeps a second copy current, and it is not a backup. The "
                            "DellPowerProtect twin explains the difference."
                        ),
                        expert=(
                            "A policy names source directory, target cluster and "
                            "target directory. First run copies everything; later "
                            "runs send the difference against the previous run's "
                            "snapshot. Asynchronous: the target trails by up to one "
                            "interval plus one job's run, which is the RPO. Faithful: deletions and "
                            "corruption replicate. Not a backup; see the "
                            "DellPowerProtect twin."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="failover-failback",
                name="Failover and failback",
                summary="Make the Azure copy writable, and later reverse it.",
                details=(
                    L(
                        standard=(
                            "While a policy is active its target is read-only. "
                            "Failover is the administrative act of allowing writes "
                            "on the target, after which clients can be pointed at "
                            "the Azure cluster and work continues there. Failback "
                            "replicates the changes made in Azure back to the "
                            "repaired source and returns the roles. Both are "
                            "deliberate operations with a person deciding. The "
                            "extension trace never fails over; two further traces "
                            "play a failover and the way back."
                        ),
                        novice=(
                            "While a SyncIQ policy is copying into a folder, that "
                            "folder can be read and cannot be changed. Failover is "
                            "the name for what an administrator does when the "
                            "original site is lost: they switch the copy so that it "
                            "accepts changes. People and programs are then pointed at "
                            "the Azure cluster and carry on working there. Failback "
                            "is the return journey. Once the original cluster is "
                            "repaired, the changes made in Azure are copied back to "
                            "it and the two clusters go back to their usual roles. "
                            "Neither happens automatically. A person decides, on "
                            "purpose, each time. In the main sequence this twin "
                            "plays, nobody fails over. Two other sequences show "
                            "a failover and the journey home."
                        ),
                        expert=(
                            "An active policy's target is read-only. Failover allows "
                            "writes on the target so clients can move to Azure; "
                            "failback replicates the Azure changes home and restores "
                            "the roles. Both are deliberate, human-initiated "
                            "operations. Traced separately: outage and cluster-lost."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="connectivity",
        name="Connectivity",
        blurb=(
            "Every replicated byte crosses one circuit. It sets the length "
            "of the first sync, and no cluster setting can shorten it."
        ),
        limits="Illustrative in this twin: a 10 Gb/s circuit with 8 Gb/s available to replication",
        region_ids=["link"],
        options=[
            CatalogOption(
                id="expressroute",
                name="Azure ExpressRoute",
                summary="A private circuit between your site and Azure.",
                details=(
                    L(
                        standard=(
                            "ExpressRoute is Microsoft's private connection service: "
                            + term("ExpressRoute", "a dedicated circuit from a customer site or colocation facility into Azure that does not cross the public internet")
                            + ". Circuits are sold at fixed bandwidths. The arithmetic "
                            "is simple and unforgiving: gigabits per second divided by "
                            "eight gives gigabytes per second, so 8 Gb/s moves 3.6 TB "
                            "an hour and a 108 TB dataset takes 30 hours. Halve the "
                            "circuit and the first sync takes 60. Cloud providers also "
                            "charge for data leaving the cloud, which matters if "
                            "results flow back; the failover traces price that with an "
                            "editable list figure."
                        ),
                        novice=(
                            "ExpressRoute is a service from Microsoft that gives a "
                            "company its own private line into Azure. The line runs "
                            "from the company's building, or from a shared data "
                            "centre, and does not travel over the public internet. "
                            "Lines are sold at set speeds. Working out how long a "
                            "copy will take is simple, and the answer cannot be "
                            "argued with. A speed in gigabits per second, divided by "
                            "eight, gives gigabytes per second. So a line carrying 8 "
                            "gigabits per second moves 3.6 TB in an hour, and 108 TB "
                            "takes 30 hours. With a line half as fast, the first copy "
                            "takes 60 hours. Cloud providers also charge for data "
                            "that leaves the cloud. That matters if results are sent "
                            "back home. The sequences that play a failover put a price "
                            "on it, which you can change."
                        ),
                        expert=(
                            "Private dedicated circuit into Azure at fixed "
                            "bandwidths. Gb/s ÷ 8 = GB/s: 8 Gb/s moves 3.6 TB an "
                            "hour, so 108 TB takes 30 hours; half the circuit, 60. "
                            "Egress is charged, which matters if results flow back; "
                            "priced only in the failover traces."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="site-to-site-vpn",
                name="Site-to-site VPN",
                summary="An encrypted tunnel over the internet.",
                details=(
                    L(
                        standard=(
                            "A virtual private network tunnel is quicker to set up "
                            "than a private circuit and usually much slower, with "
                            "throughput that varies with the internet path. It can "
                            "carry the nightly incremental comfortably and make the "
                            "first sync take weeks. For a large first copy some "
                            "organisations seed over a temporary faster circuit and "
                            "then drop to a tunnel for the daily changes."
                        ),
                        novice=(
                            "A virtual private network, or VPN, is an encrypted "
                            "tunnel across the ordinary internet between the "
                            "company's network and Azure. It can be set up much "
                            "sooner than a private line. It is usually much slower, "
                            "and its speed goes up and down with conditions on the "
                            "internet. A tunnel like this can easily carry one day's "
                            "changes each night. Used for the first full copy, it can "
                            "make that copy take weeks. For that reason some "
                            "organizations hire a faster line for a short time to "
                            "send the first big copy, and then switch to a tunnel for "
                            "the daily changes."
                        ),
                        expert=(
                            "Quicker to set up than a private circuit, usually much "
                            "slower and variable. Fine for the nightly incremental; "
                            "can stretch the first sync to weeks. Some sites seed "
                            "over a temporary faster circuit, then drop to a tunnel."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="source",
        name="Where the data comes from",
        blurb=(
            "The cloud cluster is useful by itself, but the product's "
            "argument depends on there being OneFS at the other end."
        ),
        limits="An on-premises cluster scales to 252 nodes; the cloud cluster to 18",
        region_ids=["apps-onprem", *_NODES, *_DRIVES, "datacenter"],
        options=[
            CatalogOption(
                id="onprem-cluster",
                name="An existing on-premises PowerScale cluster",
                summary="The source of the replicated dataset.",
                details=(
                    L(
                        standard=(
                            "Most deployments start from data that already lives "
                            "on PowerScale appliances. The on-premises cluster "
                            "stays in service: applications there are not cut "
                            "over, and SyncIQ reads from snapshots without "
                            "interrupting them. The size difference is the thing "
                            "to plan around. An on-premises cluster can be far "
                            "larger than any cloud cluster, so what is replicated "
                            "is a directory chosen for a cloud workload, not the "
                            "estate."
                        ),
                        novice=(
                            "Most setups begin with data that already sits on "
                            "PowerScale machines in the company's own data centre. "
                            "That cluster carries on working as before. The programs "
                            "that use it are not moved, and SyncIQ reads from frozen "
                            "pictures of the data (snapshots), so it does not get in "
                            "their way. The thing to plan for is the difference in "
                            "size. A cluster in a company's own building can be far "
                            "bigger than any cluster in the cloud. So what gets "
                            "copied is one folder, picked because some piece of work "
                            "in the cloud needs it. It is not everything the company "
                            "has."
                        ),
                        expert=(
                            "Most deployments start from data on PowerScale "
                            "appliances. The source stays in service: no cutover, and "
                            "SyncIQ reads from snapshots. Plan around size: "
                            "on-premises can far exceed any cloud cluster, so a "
                            "chosen directory replicates, not the estate."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cloud-only",
                name="No on-premises source",
                summary="A cloud cluster used as shared file storage in Azure.",
                details=(
                    "Nothing requires an appliance at the other end. A "
                    "team can deploy the cloud cluster as a file system "
                    "for Azure workloads that need NFS and SMB against the "
                    "same data. The zero-conversion argument does not "
                    "apply, since there is nothing to move, and the choice "
                    "is then between this and Azure's own file services on "
                    "features and cost. This twin takes no position on "
                    "that comparison."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cloud-consumers",
        name="What reads it in Azure",
        blurb=(
            "The reason to put the file system next to the compute. All of "
            "these mount the same paths over the same protocols."
        ),
        limits="Clients reach the cluster from inside the virtual network or networks peered with it",
        region_ids=["gpu-azure"],
        options=[
            CatalogOption(
                id="gpu-vms",
                name="GPU virtual machines",
                summary="Training and inference against the replicated corpus.",
                details=(
                    L(
                        standard=(
                            "GPU capacity is the usual reason data needs to be in "
                            "a cloud: it can be rented there for a few weeks. A "
                            "training job reads the same files many times, so the "
                            "storage must be close; reading across a WAN would "
                            "leave the processors waiting. With the corpus on a "
                            "cluster in the same virtual network the job mounts it "
                            "over NFS at its usual path. The GPU twin in this repo "
                            "shows why a starved accelerator is the expensive "
                            "failure."
                        ),
                        novice=(
                            "The usual reason data has to be in a cloud is graphics "
                            "processors (GPUs), the chips that do AI work. In a cloud "
                            "they can be rented for a few weeks. A job that teaches a "
                            "model reads the same files many times over, so the "
                            "storage has to be close to the GPUs. If the files had to "
                            "be read over a long-distance link (a WAN), the GPUs "
                            "would spend much of their time waiting. With the files "
                            "on a cluster inside the same private network in Azure, "
                            "the job attaches them over NFS at the path it always "
                            "uses. The GPU twin in this repo shows why an expensive "
                            "processor left waiting for data is the costly way to "
                            "fail."
                        ),
                        expert=(
                            "Rentable GPU capacity is the usual reason data must be "
                            "in a cloud. Training re-reads the same files, so storage "
                            "must be close; a WAN read starves the processors. On a "
                            "cluster in the same virtual network the job mounts NFS "
                            "at its usual path. See the GPU twin on starved "
                            "accelerators."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="azure-ai-analytics",
                name="Azure AI and analytics services",
                summary="Azure's own services reading OneFS data in place.",
                details=(
                    "Microsoft's 2024 announcement describes adding OneFS "
                    "data to Azure AI Studio as a data source and mounting "
                    "the S3 endpoint as a OneLake shortcut for Microsoft "
                    "Fabric. Those are Microsoft's descriptions of "
                    "integrations; the twin does not model them beyond "
                    "listing the option."
                ),
            ),
            CatalogOption(
                id="burst-compute",
                name="Burst compute",
                summary="Short-lived render or simulation capacity.",
                details=(
                    L(
                        standard=(
                            "Rendering, chip-design verification and similar "
                            "batch work arrives in peaks. Compute for a peak is "
                            "rented, pointed at the replicated project directory, "
                            "and released afterward. The storage can be released "
                            "too, which no appliance purchase allows: a cloud "
                            "cluster that is no longer needed is deleted and its "
                            "charges stop."
                        ),
                        novice=(
                            "Some work comes in bursts. Turning 3D scenes into "
                            "finished film frames (rendering) and checking the design "
                            "of a computer chip are two examples. When a burst "
                            "arrives, the company rents computers for it, points them "
                            "at the copied project folder, and gives them back when "
                            "the burst is over. The storage can be given back as "
                            "well. That is something buying a storage machine never "
                            "allows. A cloud cluster that is no longer needed is "
                            "deleted, and the charges for it stop."
                        ),
                        expert=(
                            "Rendering, chip-design verification and similar batch "
                            "work peaks. Compute is rented, pointed at the replicated "
                            "directory and released. So is the storage: a cloud "
                            "cluster no longer needed is deleted and its charges "
                            "stop."
                        ),
                    )
                ),
            ),
        ],
    ),
]
