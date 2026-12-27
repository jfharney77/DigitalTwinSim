"""Use cases: three ways an estate puts OneFS in Azure, as backend data.

Each is a build sheet whose category and option ids must resolve against
``catalog.py`` — enforced in ``tests/test_catalog.py``. The narratives are
written for a reader who knows file storage and has moved data to a cloud
the hard way at least once.

All three are representative scenarios, not named customers, and their
figures are illustrative. Each leans on the same property — the file system
at the far end is the one at the near end — for a different reason: to feed
rented GPUs, to have somewhere to fail over to, or to borrow capacity for a
season and give it back.
"""

from __future__ import annotations

from .failback import DEFAULT_DAYS, EGRESS_USD_PER_GB, failback_rows
from .leveling import L
from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="train-in-azure",
        title="A research corpus that has to sit beside rented GPUs",
        summary=(
            "A 108 TB dataset replicated from an on-premises cluster to four "
            "cloud nodes, and read by a training job that was not changed."
        ),
        narrative=[
            "A research group keeps its imaging corpus on a PowerScale "
            "cluster in its own data centre. It has won a three-month "
            "allocation of GPU virtual machines in Azure. The GPUs cannot "
            "come to the data, and reading 108 TB across a WAN for every "
            "training pass would leave them idle most of the time, so the "
            "data has to go to them.",
            L(
                standard=(
                    "The familiar route is to upload the corpus to an object store. "
                    "That turns a directory tree into keys in a bucket, replaces "
                    "file permissions with a different access model, and requires "
                    "the training code to use an object client where it used to "
                    "open files. Each of those is a small project, and each has to "
                    "be undone or maintained in parallel when the work comes home."
                ),
                novice=(
                    "The route most people know is to upload the files to "
                    "object storage, the cloud's basic kind of storage. That "
                    "changes three things. A tree of folders becomes a flat "
                    "list of names (keys) in a container called a bucket. The "
                    "permissions on the files are replaced by a different "
                    "system for controlling access. And the program that "
                    "teaches the model can no longer just open files. It has "
                    "to be changed to use special code for talking to object "
                    "storage. Each of those is a small project of its own. "
                    "And when the work comes home again, each one has to be "
                    "reversed, or else kept going side by side with the "
                    "original."
                ),
                expert=(
                    "The familiar route is an object store: tree becomes "
                    "keys, file permissions become a different access model, "
                    "and the training code needs an object client. Three "
                    "small projects, each undone or maintained in parallel on "
                    "the way home."
                ),
            ),
            L(
                standard=(
                    "With OneFS at both ends none of that happens. The group "
                    "deploys four cloud nodes, creates one SyncIQ policy from the "
                    "corpus directory to the same path in Azure, and waits. The "
                    "wait is the real cost: at an illustrative 8 Gb/s the first "
                    "sync takes 30 hours, and no setting on either cluster shortens "
                    "it. After that a nightly run of about 36 minutes carries the "
                    "day's changes. The job mounts the same path over NFS and "
                    "starts. This is the scenario the trace plays."
                ),
                novice=(
                    "When both ends run OneFS, none of that is needed. The "
                    "group sets up four cloud nodes. It creates one SyncIQ "
                    "policy, a rule that copies the folder holding the files "
                    "to the same path in Azure. Then it waits. The waiting is "
                    "the real cost. At the illustrative speed of 8 gigabits "
                    "per second, the first copy takes 30 hours, and no "
                    "setting on either cluster makes it shorter. After that, "
                    "a run of about 36 minutes each night carries across "
                    "whatever changed during the day. The training job "
                    "attaches the same path over NFS and starts working. This "
                    "is the story this twin's sequence plays."
                ),
                expert=(
                    "With OneFS at both ends: four cloud nodes, one SyncIQ "
                    "policy to the same path, then the wait. At an "
                    "illustrative 8 Gb/s the first sync is 30 hours and no "
                    "setting shortens it; nightly runs of about 36 minutes "
                    "follow. The job mounts the same path over NFS. This is "
                    "the trace."
                ),
            ),
            L(
                standard=(
                    "Two limits shape the design. The replica is read-only while "
                    "the policy is active, so checkpoints are written to a separate "
                    "directory on the cloud cluster. And the cloud cluster is "
                    "sized for this corpus, not for the estate: four nodes here, "
                    "eighteen at most."
                ),
                novice=(
                    "Two limits shape the design. First, the copy in Azure "
                    "can be read and cannot be changed for as long as the "
                    "policy is active. The training job needs somewhere to "
                    "save its progress (its checkpoints), so those go into a "
                    "separate folder on the cloud cluster. Second, the cloud "
                    "cluster is sized to hold this one collection of files "
                    "and not everything the group owns. It has four nodes "
                    "here, and a cloud cluster can have eighteen at most."
                ),
                expert=(
                    "Two limits: the replica is read-only under an active "
                    "policy, so checkpoints go to a separate directory; and "
                    "the cluster is sized for this corpus, four nodes here, "
                    "eighteen at most."
                ),
            ),
        ],
        config=[
            UseCaseItem(
                category_id="edition", option_id="customer-managed", qty=1,
                rationale=(
                    "The group already runs OneFS and wants the cluster in "
                    "its own subscription beside the GPU allocation."
                ),
            ),
            UseCaseItem(
                category_id="source", option_id="onprem-cluster", qty=1,
                rationale="The corpus lives here and stays in service.",
            ),
            UseCaseItem(
                category_id="cloud-nodes", option_id="memory-optimized-vm", qty=4,
                rationale=(
                    "Training re-reads the same files each epoch, so node "
                    "memory used as cache is worth paying for. Four is the "
                    "minimum cluster."
                ),
            ),
            UseCaseItem(
                category_id="managed-disks", option_id="premium-ssd", qty=80,
                rationale=(
                    "Twenty 4 TiB disks per node, 320 TiB raw "
                    "(illustrative), which holds the corpus after +2n "
                    "overhead with room to spare."
                ),
            ),
            UseCaseItem(
                category_id="protection", option_id="plus-2n", qty=1,
                rationale="The default; a lost virtual machine does not stop a run.",
            ),
            UseCaseItem(
                category_id="replication", option_id="synciq-scheduled", qty=1,
                rationale="One policy, same path at both ends, nightly schedule.",
            ),
            UseCaseItem(
                category_id="connectivity", option_id="expressroute", qty=1,
                rationale=(
                    "The first sync is 30 hours at 8 Gb/s; over a slower "
                    "tunnel it would consume weeks of a three-month "
                    "allocation."
                ),
            ),
            UseCaseItem(
                category_id="protocols", option_id="nfs", qty=1,
                rationale="The training hosts are Linux and mount the usual path.",
            ),
            UseCaseItem(
                category_id="cloud-consumers", option_id="gpu-vms", qty=1,
                rationale="The reason the data moved.",
            ),
        ],
        outcomes=[
            Stat(label="Format conversions", value="0"),
            Stat(label="Lines of training code changed", value="0"),
            Stat(label="First sync", value="30 hours at 8 Gb/s (illustrative)"),
            Stat(label="Nightly sync", value="About 36 minutes for a 2% change (illustrative)"),
            Stat(label="When the allocation ends", value="The cloud cluster is deleted"),
        ],
    ),
    UseCase(
        id="cloud-dr",
        title="A disaster-recovery site without a second building",
        summary=(
            "An Azure cluster as the SyncIQ target for the directories a "
            "business cannot work without."
        ),
        narrative=[
            "A design firm has one data centre and no second site. Its "
            "project shares live on a PowerScale cluster. A fire or a "
            "long power failure would stop the firm, and building a second "
            "data centre to guard against that is out of proportion to the "
            "risk.",
            L(
                standard=(
                    "An Azure cluster is the second site. SyncIQ replicates the "
                    "active project directories every hour. If the building is "
                    "lost, an administrator allows writes on the target, the "
                    "firm's laptops connect to the Azure cluster over SMB, and "
                    "the same shares appear with the same folder structure and the "
                    "same permissions, because the access control lists replicated "
                    "with the files. Nobody is retrained and no file is restored "
                    "from another format."
                ),
                novice=(
                    "A cluster in Azure acts as the second site. Every hour, "
                    "SyncIQ copies the folders for the firm's current "
                    "projects to it. Suppose the building is lost. An "
                    "administrator switches the copy in Azure so that it "
                    "accepts changes. The firm's laptops connect to the Azure "
                    "cluster over SMB, the Windows way of sharing files. The "
                    "same shared folders appear, laid out the same way, and "
                    "the same people can open the same things, because the "
                    "lists that control access were copied along with the "
                    "files. Nobody needs to learn anything new. And no file "
                    "has to be converted back from some other form."
                ),
                expert=(
                    "The Azure cluster is the second site, replicated hourly. "
                    "On loss of the building an administrator allows writes "
                    "on the target and laptops connect over SMB to the same "
                    "shares, structure and permissions, since the ACLs "
                    "replicated with the files. No retraining, no restore "
                    "from another format."
                ),
            ),
            L(
                standard=(
                    "The limits need saying as plainly as the benefit. The Azure "
                    "copy trails the source by up to the hour between runs plus "
                    "one run's own time, so a little over an hour of work can "
                    "be lost. Failing over is a decision a person makes, "
                    "not something that happens automatically. And this is not a "
                    "backup: ransomware that encrypts the shares at the source "
                    "will have its changes replicated on the next run. The firm "
                    "keeps separate, isolated backups for that case, which is the "
                    "subject of the DellPowerProtect twin."
                ),
                novice=(
                    "The limits deserve to be stated as clearly as the "
                    "benefit. The copy in Azure can be behind the original by "
                    "the hour between runs plus the few minutes a run takes, "
                    "so a little over an hour of work can be lost. "
                    "Switching over to Azure is a decision a person takes. It "
                    "does not happen by itself. And this is not a backup. "
                    "Ransomware is malicious software that scrambles files "
                    "and demands payment. If it scrambles the shared folders "
                    "at the original site, the next hourly run copies the "
                    "scrambled files to Azure. For that case the firm keeps "
                    "separate backups that are cut off from the network. "
                    "Those are the subject of the DellPowerProtect twin."
                ),
                expert=(
                    "Limits: RPO about 68 min on hourly runs (estimate); failover "
                    "is a human decision; "
                    "and it is not a backup, since ransomware encryption at "
                    "the source replicates on the next run. Separate isolated "
                    "backups cover that case; see the DellPowerProtect twin."
                ),
            ),
            L(
                standard=(
                    "Getting home is the part to plan for. Failing over moves "
                    "nothing, but failing back moves whatever the failure "
                    "destroyed. If the building was only unreachable, the "
                    "changes made in Azure return in under two hours in the "
                    "table below. If the cluster was lost, everything returns "
                    "over the same link and takes more than a day, after a "
                    "replacement has been bought."
                ),
                novice=(
                    "Coming home deserves as much planning as leaving. Moving "
                    "work to Azure sends nothing, because the files are "
                    "already there. Moving back has to send whatever the "
                    "company's site no longer has. If the building was only "
                    "out of reach, that is just the new work, and in the table "
                    "below it takes under two hours. If the storage computers "
                    "were destroyed, it is every file, and that takes more "
                    "than a day after new computers have arrived."
                ),
                expert=(
                    "Failover moves no data; failback is incremental if the "
                    "source survived and a full copy if it did not."
                ),
            ),
            "The cloud cluster costs money every hour whether or not "
            "disaster strikes. Standard disks and the lighter protection "
            "level keep that down, since the replica is rarely read.",
        ],
        config=[
            UseCaseItem(
                category_id="edition", option_id="customer-managed", qty=1,
                rationale="The firm's administrator controls failover directly.",
            ),
            UseCaseItem(
                category_id="source", option_id="onprem-cluster", qty=1,
                rationale="The only site; everything replicates from here.",
            ),
            UseCaseItem(
                category_id="cloud-nodes", option_id="general-purpose-vm", qty=4,
                rationale="The minimum cluster; it is idle until it is needed.",
            ),
            UseCaseItem(
                category_id="managed-disks", option_id="standard-disks", qty=1,
                rationale="A replica that is rarely read does not need flash.",
            ),
            UseCaseItem(
                category_id="protection", option_id="plus-2d-1n", qty=1,
                rationale=(
                    "Azure already protects each disk; lighter OneFS "
                    "protection reduces what is paid for twice."
                ),
            ),
            UseCaseItem(
                category_id="replication", option_id="synciq-scheduled", qty=1,
                rationale="Hourly runs; the recovery point is the hour plus one job.",
            ),
            UseCaseItem(
                category_id="replication", option_id="failover-failback", qty=1,
                rationale="The procedure that makes the replica usable, and reverses it.",
            ),
            UseCaseItem(
                category_id="connectivity", option_id="site-to-site-vpn", qty=1,
                rationale=(
                    "Hourly changes are small; the first sync is slow over "
                    "a tunnel and is done once."
                ),
            ),
            UseCaseItem(
                category_id="protocols", option_id="smb", qty=1,
                rationale="Windows laptops reconnect to the same shares.",
            ),
        ],
        outcomes=[
            Stat(label="Second data centres built", value="0"),
            Stat(label="Recovery point", value="One schedule interval plus one job (about 68 minutes here, estimated)"),
            Stat(label="Shares and permissions after failover", value="The same"),
            Stat(label="Protection against ransomware", value="None from replication; a separate backup is required"),
        ],
        failback=failback_rows(),
        failback_note=L(
            standard=(
                f"For {DEFAULT_DAYS} days of work in Azure on the 108 TB example, "
                "copied home at 8 Gb/s, a rate that assumes an ExpressRoute "
                "circuit: the VPN in this build sheet would be slower. The "
                f"charge assumes {EGRESS_USD_PER_GB} USD per GB, Microsoft's "
                "metered ExpressRoute list price for Zone 1 read in December "
                "2026; a VPN is billed at internet rates, which are higher. "
                "The copy times are floors."
            ),
            novice=(
                f"These figures suppose {DEFAULT_DAYS} days of work in Azure on "
                "the 108 TB example, sent back at 8 gigabits a second. That "
                "speed needs a private line to Azure. The tunnel over the "
                "internet listed in this build sheet would be slower. The cost "
                f"uses {EGRESS_USD_PER_GB} US dollars for each gigabyte leaving "
                "Azure, Microsoft's published price for its private line in one "
                "group of regions, as read in December 2026. Over the internet "
                "tunnel the price is higher. Real copies may take longer."
            ),
            expert=(
                f"{DEFAULT_DAYS} days, 8 Gb/s (ExpressRoute, not the VPN listed), "
                f"{EGRESS_USD_PER_GB} USD/GB Zone 1 metered. Floors."
            ),
        ),
    ),
    UseCase(
        id="seasonal-burst",
        title="A render season that needs storage for ten weeks",
        summary=(
            "A studio with no storage team uses the Dell-managed service "
            "for a production peak, then hands it back."
        ),
        narrative=[
            "A small animation studio finishes one feature a year. For ten "
            "weeks before delivery its render demand is several times what "
            "its own farm can supply. It rents render nodes in Azure for "
            "the peak. Those nodes need the show's assets, and the studio "
            "has two administrators who are fully occupied already.",
            L(
                standard=(
                    "The Dell-managed edition fits that constraint. The studio "
                    "creates a file system from the Azure portal and Dell operates "
                    "what is underneath: the infrastructure, the upgrades and the "
                    "support. What the studio sees is a OneFS cluster it can "
                    "replicate to, with the same administration interface as the "
                    "one in its machine room. SyncIQ sends the show directory "
                    "across, the cloud render nodes mount it over NFS at the path "
                    "the pipeline's scripts already use, and frames are written to "
                    "a separate output directory that replicates home."
                ),
                novice=(
                    "The version that Dell runs suits a studio with no spare "
                    "staff. The studio creates a file system from Azure's "
                    "control screen. Dell looks after everything underneath "
                    "it: the machinery, the upgrades and the support. What "
                    "the studio gets is a OneFS cluster it can copy data to, "
                    "managed through the same screens as the cluster in its "
                    "own machine room. SyncIQ copies the folder for the film "
                    "across. The rented render computers attach that folder "
                    "over NFS, at the same path the studio's scripts already "
                    "use. The finished frames are written into a separate "
                    "output folder, and that folder is copied back home."
                ),
                expert=(
                    "The Dell-managed edition fits: a file system created "
                    "from the Azure portal, with Dell operating "
                    "infrastructure, upgrades and support. The studio sees a "
                    "OneFS replication target with the familiar interface. "
                    "SyncIQ sends the show directory, render nodes mount it "
                    "over NFS at the pipeline's existing path, and frames go "
                    "to an output directory that replicates home."
                ),
            ),
            "When the show delivers, the studio deletes the resource and "
            "the charges stop. That is the thing an appliance cannot do, "
            "and for a workload that exists ten weeks a year it decides "
            "the matter.",
            "What is known about this edition is narrower than for the "
            "customer-managed one. Microsoft reports it generally "
            "available since September 2026 in the East US region only, "
            "with up to 8.4 PB in one namespace. Dell has not published "
            "the node or disk layout behind it or its prices, and a studio "
            "elsewhere in the world should check which regions are offered "
            "before planning around it.",
        ],
        config=[
            UseCaseItem(
                category_id="edition", option_id="dell-managed", qty=1,
                rationale="No one at the studio has time to operate a second cluster.",
            ),
            UseCaseItem(
                category_id="source", option_id="onprem-cluster", qty=1,
                rationale="The show's assets live on the studio's own cluster.",
            ),
            UseCaseItem(
                category_id="replication", option_id="synciq-scheduled", qty=2,
                rationale=(
                    "One policy sends assets to Azure; a second returns "
                    "finished frames."
                ),
            ),
            UseCaseItem(
                category_id="connectivity", option_id="expressroute", qty=1,
                rationale="Assets go out and frames come back every day of the peak.",
            ),
            UseCaseItem(
                category_id="protocols", option_id="nfs", qty=1,
                rationale="Render nodes are Linux; pipeline paths are unchanged.",
            ),
            UseCaseItem(
                category_id="onefs", option_id="single-namespace", qty=1,
                rationale="One tree, so asset and output directories sit side by side.",
            ),
            UseCaseItem(
                category_id="cloud-consumers", option_id="burst-compute", qty=1,
                rationale="The rented render nodes.",
            ),
        ],
        outcomes=[
            Stat(label="Pipeline scripts changed", value="0"),
            Stat(label="Storage hardware bought for the peak", value="None"),
            Stat(label="Clusters the studio operates", value="Still one"),
            Stat(label="After delivery", value="Resource deleted; charges stop"),
            Stat(label="Regions at general availability", value="East US only (Microsoft, September 2026)"),
        ],
    ),
]
