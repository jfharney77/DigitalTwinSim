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
                    "Launched in April 2024 as Dell APEX File Storage for "
                    "Microsoft Azure and since renamed. It is bought through "
                    "the Azure Marketplace and deployed with a Terraform "
                    "module, a script that describes cloud resources so a "
                    "tool can create them. The virtual machines, disks and "
                    "network sit in your subscription, so you see and pay "
                    "for each of them directly, and you carry out OneFS "
                    "upgrades and capacity changes as you would on an "
                    "appliance cluster. This is the edition whose "
                    "architecture Dell documents in detail, and the one the "
                    "map and the trace draw: 4 to 18 nodes and 10 to 5,760 "
                    "TiB of raw capacity."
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
            ),
            CatalogOption(
                id="memory-optimized-vm",
                name="Memory-optimized virtual machines (Edv5 / Edsv5 series)",
                summary="More memory per processor, for cache-heavy workloads.",
                details=(
                    "The E series carries more memory for each virtual CPU. "
                    "OneFS uses memory as a read cache, so workloads that "
                    "re-read the same data — a training job making many "
                    "passes over a corpus — benefit. Dell's guide lists Edv5 "
                    "and Edsv5 as supported. The cost per node is higher, "
                    "and because all nodes must match, the choice applies to "
                    "the whole cluster."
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
                    "A managed disk is a virtual drive Azure provisions and "
                    "maintains. Premium SSD disks come in fixed sizes — a "
                    "P50 is 4 TiB, a P70 is 16 TiB — each with a set "
                    "throughput. Dell's guide supports them only on the "
                    "Ddsv5 and Edsv5 series. Not every combination is "
                    "allowed: the guide's own example is that 18 nodes with "
                    "25 P70 disks each would exceed the 5,760 TiB maximum. "
                    "The trace uses 20 P50-class disks per node as an "
                    "illustration. Azure keeps three copies of each "
                    "locally redundant disk, which OneFS neither knows about "
                    "nor relies on."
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
            ),
            CatalogOption(
                id="plus-2d-1n",
                name="+2d:1n — survive two disk failures or one node",
                summary="Less overhead, less node-failure tolerance.",
                details=(
                    "This level tolerates two failed drives or one failed "
                    "node. It spends less capacity on parity. Since Azure "
                    "already makes each managed disk redundant, protecting "
                    "against drive loss a second time buys little, and the "
                    "argument for this level is that it reduces what is "
                    "paid twice. Dell supports it with additional capacity "
                    "restrictions described in the deployment guide."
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
                    "OneFS does not divide capacity into volumes. Every "
                    "node holds part of every file and the cluster presents "
                    "one directory tree. The DellPowerScale twin in this "
                    "repo is about that property and what it does for "
                    "growth. Here it matters for a narrower reason: a "
                    "replicated directory lands in a file system with the "
                    "same shape as the one it left, so its path can be the "
                    "same."
                ),
            ),
            CatalogOption(
                id="data-reduction",
                name="Compression and deduplication",
                summary="Inline data reduction, as on the appliances.",
                details=(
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
            ),
            CatalogOption(
                id="cloudpools",
                name="CloudPools tiering to Azure Blob Storage",
                summary="Cold files move to object storage; their paths stay.",
                details=(
                    "CloudPools is OneFS's tiering to object storage: "
                    "files that match a policy, usually by age, have their "
                    "data moved to a bucket while a small stub stays in the "
                    "file system at the original path. Microsoft lists "
                    "tiering to Azure Blob Storage for cost optimization. "
                    "This is the one place where data managed by the "
                    "product is held in an object store, and the file "
                    "system, not the application, deals with it: a read of "
                    "a tiered file recalls the data."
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
                    "Linux compute — which is what most GPU training runs "
                    "on — mounts an export and reads files with ordinary "
                    "system calls. The mount in Azure takes the same "
                    "options and exposes the same path as the mount "
                    "on-premises. That is the mechanism behind the trace's "
                    "zero for application changes."
                ),
            ),
            CatalogOption(
                id="smb",
                name="SMB",
                summary="Server Message Block, for Windows clients.",
                details=(
                    "Windows workstations and servers map shares over SMB. "
                    "OneFS stores Windows access control lists and Unix "
                    "permissions on the same files and maps identities "
                    "between the two. Since SyncIQ replicates those "
                    "permissions, a share re-created in Azure enforces the "
                    "same access as the one at home, provided the cloud "
                    "cluster is joined to the same directory service."
                ),
            ),
            CatalogOption(
                id="s3",
                name="S3",
                summary="Object-style access to the same files over HTTP.",
                details=(
                    "The S3 interface presents directories as buckets and "
                    "files as objects. It is another way in to the same "
                    "data, not a second copy. Microsoft describes mounting "
                    "this endpoint as a shortcut in Microsoft Fabric "
                    "OneLake, which lets Azure analytics services read "
                    "OneFS data in place."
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
                    "A SyncIQ policy names a source directory, a target "
                    "cluster and a target directory. The first run copies "
                    "everything. Later runs compare the source with a "
                    "snapshot kept from the previous run and send the "
                    "difference. It is asynchronous, so the target trails "
                    "the source by up to one schedule interval, and that "
                    "interval is the recovery point if the source is lost. "
                    "It is also faithful: deletions and corrupted files "
                    "replicate like any other change. Replication keeps a "
                    "second copy current; it is not a backup, and the "
                    "DellPowerProtect twin covers the difference."
                ),
            ),
            CatalogOption(
                id="failover-failback",
                name="Failover and failback",
                summary="Make the Azure copy writable, and later reverse it.",
                details=(
                    "While a policy is active its target is read-only. "
                    "Failover is the administrative act of allowing writes "
                    "on the target, after which clients can be pointed at "
                    "the Azure cluster and work continues there. Failback "
                    "replicates the changes made in Azure back to the "
                    "repaired source and returns the roles. Both are "
                    "deliberate operations with a person deciding. The "
                    "trace never fails over; its target stays read-only "
                    "throughout."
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
                    "ExpressRoute is Microsoft's private connection "
                    "service: a dedicated circuit from a customer site or "
                    "colocation facility into Azure that does not cross the "
                    "public internet. Circuits are sold at fixed "
                    "bandwidths. The arithmetic is simple and unforgiving: "
                    "gigabits per second divided by eight gives gigabytes "
                    "per second, so 8 Gb/s moves 3.6 TB an hour and a 108 "
                    "TB dataset takes 30 hours. Halve the circuit and the "
                    "first sync takes 60. Cloud providers also charge for "
                    "data leaving the cloud, which matters if results flow "
                    "back; this twin does not model prices."
                ),
            ),
            CatalogOption(
                id="site-to-site-vpn",
                name="Site-to-site VPN",
                summary="An encrypted tunnel over the internet.",
                details=(
                    "A virtual private network tunnel is quicker to set up "
                    "than a private circuit and usually much slower, with "
                    "throughput that varies with the internet path. It can "
                    "carry the nightly incremental comfortably and make the "
                    "first sync take weeks. For a large first copy some "
                    "organisations seed over a temporary faster circuit and "
                    "then drop to a tunnel for the daily changes."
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
                    "Rendering, chip-design verification and similar "
                    "batch work arrives in peaks. Compute for a peak is "
                    "rented, pointed at the replicated project directory, "
                    "and released afterward. The storage can be released "
                    "too, which no appliance purchase allows: a cloud "
                    "cluster that is no longer needed is deleted and its "
                    "charges stop."
                ),
            ),
        ],
    ),
]
