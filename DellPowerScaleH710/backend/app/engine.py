"""Pure engine for the PowerScale H710 and A310 twin.

``simulate()`` returns the deterministic trace of one file's life on a OneFS
cluster of three node pools: written to flash, moved to the H710 (hybrid)
pool by a SmartPools file pool policy, moved again to the A310 (archive)
pool, read where it lies, and moved back. Same purity rule as every other
twin in this repo: no FastAPI, no IO, no timers. The frontend owns the
playback clock.

The idea this twin exists to teach: **a tier is the computer in front of the
disks, not the disks.** Dell's pages give the H710 and the A310 the same
chassis (four nodes, sixty 3.5-inch hard drives). The H710 node has sixteen
cores and the A310 node eight. So the same file on the same disks reads at a
different rate, and the state names why.

The read-rate model (README.md, "The model"). A sequential read striped
across every node of a pool can go no faster than the least of three
ceilings, each linear in the node count ``n``:

    disk     n x drives_per_node x drive_seq_mbps
    cpu      n x cores_per_node  x mbps_per_core
    network  n x front_end_ports x front_end_gbps x 125

Hardware counts are from Dell's product pages. The two per-drive rates and
``mbps_per_core`` are illustrative constants (``CONSTANTS``, each flagged
``estimated``); ``mbps_per_core`` is deliberately the same for every node
kind, so sixteen cores against eight is the only difference between the two
hard-disk pools. Because all three ceilings scale with ``n``, which one
binds does not depend on the node count: it depends on the node.

The policy is a pure function too (``target_pool``): three rules tried in
order, first match wins, evaluated only on the steps where the SmartPools
job runs. A move changes ``file_pool`` and nothing else about the file.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    Constant,
    FileState,
    Limiter,
    NodeKind,
    PolicyRule,
    Pool,
    SweepPool,
    SweepRow,
)

# --- constants ---------------------------------------------------------------

_DELL_H710 = "https://www.dell.com/en-us/shop/ipovw/powerscale-h710"
_DELL_A310 = "https://www.dell.com/en-us/shop/ipovw/powerscale-a310"
_DELL_F910 = "https://www.dell.com/en-us/shop/ipovw/powerscale-f910"

CONSTANTS: dict[str, Constant] = {
    c.id: c
    for c in [
        Constant(
            id="hdd_seq_mbps",
            value=200,
            unit="MB/s per drive",
            source=(
                "estimate. The order of magnitude drive makers publish for a "
                "3.5-inch hard drive streaming sequentially; PhysicsME5's "
                "hdd_rebuild_mbps blurb uses the same ~200 MB/s figure. "
                "Neither Dell page gives a throughput figure."
            ),
            estimated=True,
            blurb="Sequential read rate of one hard drive.",
        ),
        Constant(
            id="nvme_seq_mbps",
            value=3000,
            unit="MB/s per drive",
            source=(
                "estimate. A round figure for one enterprise NVMe SSD "
                "streaming sequentially. Dell's F910 page gives none."
            ),
            estimated=True,
            blurb="Sequential read rate of one NVMe drive in the flash pool.",
        ),
        Constant(
            id="mbps_per_core",
            value=250,
            unit="MB/s per core",
            source=(
                "estimate, with no published basis. How many megabytes a "
                "second one processor core can check, reassemble and hand to "
                "a client. One value for every node kind, so the core count "
                "is the only difference. The sweep moves it."
            ),
            estimated=True,
            blurb="Read work one processor core can carry.",
        ),
        Constant(
            id="mbps_per_gbps",
            value=125,
            unit="MB/s per Gb/s",
            source="arithmetic: 1 Gb/s = 1000 Mb/s = 125 MB/s",
            estimated=False,
            blurb="Unit conversion for the network ceiling.",
        ),
        Constant(
            id="hdd_drives_per_node",
            value=15,
            unit="drives",
            source=f"{_DELL_H710} and {_DELL_A310}: 'HDD drives per node: 15'",
            estimated=False,
            blurb="Hard drives in one H710 or A310 node.",
        ),
        Constant(
            id="nodes_per_chassis",
            value=4,
            unit="nodes",
            source=f"{_DELL_A310}: 'Nodes per chassis: 4'; 60 drives / 15 per node",
            estimated=False,
            blurb="Nodes in one H710 or A310 chassis.",
        ),
    ]
}

MBPS_PER_CORE_DEFAULT = int(CONSTANTS["mbps_per_core"].value)

#: Values of the per-core constant the sweep reports, low to high.
SWEEP_MBPS_PER_CORE = (100, 150, 200, 250, 300, 400, 500)

#: Hard-drive sizes Dell's pages offer for both products, in TB.
HDD_SIZES_TB = (2, 4, 8, 12, 16, 20, 24)
DRIVES_PER_CHASSIS = 60

# --- the cluster -------------------------------------------------------------

#: Hardware of each pool. Counts are Dell's; ``drive_tb`` is the size this
#: twin's cluster was built with (one of the offered sizes).
_POOL_SPECS: tuple[dict, ...] = (
    dict(
        id="flash", name="Flash pool", platform="PowerScale F910", nodes=3,
        drives_per_node=24, drive_kind="NVMe SSD", drive_tb=7.68,
        cores_per_node=48, memory_gb=512, front_end_ports=2, front_end_gbps=100,
        cpu_label="2 Intel Xeon CPUs, 2.6GHz/24C",
    ),
    dict(
        id="h710", name="H710 pool", platform="PowerScale H710", nodes=4,
        drives_per_node=15, drive_kind="3.5-inch HDD", drive_tb=16,
        cores_per_node=16, memory_gb=192, front_end_ports=2, front_end_gbps=100,
        cpu_label="Single socket Intel 5416S (2GHz / 16C)",
    ),
    dict(
        id="a310", name="A310 pool", platform="PowerScale A310", nodes=4,
        drives_per_node=15, drive_kind="3.5-inch HDD", drive_tb=16,
        cores_per_node=8, memory_gb=96, front_end_ports=2, front_end_gbps=100,
        cpu_label="Single socket Intel 3408U (1.8GHz, 8C)",
    ),
)

POOL_IDS: tuple[NodeKind, ...] = ("flash", "h710", "a310")


def pool_ceilings(
    *,
    nodes: int,
    drives_per_node: int,
    drive_seq_mbps: float,
    cores_per_node: int,
    mbps_per_core: float,
    front_end_ports: int,
    front_end_gbps: float,
) -> dict[Limiter, int]:
    """The three ceilings on a sequential read striped across ``nodes``."""
    return {
        "disk": round(nodes * drives_per_node * drive_seq_mbps),
        "cpu": round(nodes * cores_per_node * mbps_per_core),
        "network": round(
            nodes * front_end_ports * front_end_gbps * CONSTANTS["mbps_per_gbps"].value
        ),
    }


def binding(ceilings: dict[Limiter, int]) -> tuple[int, Limiter]:
    """The least ceiling and its name. A tie goes to the earlier of disk,
    cpu, network, so the answer is deterministic."""
    order: tuple[Limiter, ...] = ("disk", "cpu", "network")
    limiter = min(order, key=lambda k: (ceilings[k], order.index(k)))
    return ceilings[limiter], limiter


def _drive_rate(drive_kind: str) -> float:
    key = "nvme_seq_mbps" if drive_kind == "NVMe SSD" else "hdd_seq_mbps"
    return CONSTANTS[key].value


def build_pool(spec: dict, mbps_per_core: float = MBPS_PER_CORE_DEFAULT, nodes: int | None = None) -> Pool:
    n = spec["nodes"] if nodes is None else nodes
    ceilings = pool_ceilings(
        nodes=n,
        drives_per_node=spec["drives_per_node"],
        drive_seq_mbps=_drive_rate(spec["drive_kind"]),
        cores_per_node=spec["cores_per_node"],
        mbps_per_core=mbps_per_core,
        front_end_ports=spec["front_end_ports"],
        front_end_gbps=spec["front_end_gbps"],
    )
    rate, limiter = binding(ceilings)
    drives = n * spec["drives_per_node"]
    return Pool(
        **{**spec, "nodes": n},
        kind=spec["id"],
        drives=drives,
        raw_tb=round(drives * spec["drive_tb"], 2),
        disk_ceiling_mbps=ceilings["disk"],
        cpu_ceiling_mbps=ceilings["cpu"],
        network_ceiling_mbps=ceilings["network"],
        read_mbps=rate,
        read_limiter=limiter,
    )


def pools(mbps_per_core: float = MBPS_PER_CORE_DEFAULT) -> list[Pool]:
    """The cluster's three node pools, ceilings computed."""
    return [build_pool(spec, mbps_per_core) for spec in _POOL_SPECS]


def pool_spec(pool_id: str) -> dict:
    return next(s for s in _POOL_SPECS if s["id"] == pool_id)


def chassis_raw_tb(hdd_tb: float) -> float:
    """Raw capacity of one sixty-drive chassis at a given drive size."""
    return DRIVES_PER_CHASSIS * hdd_tb


def ceiling_sweep() -> list[SweepRow]:
    """Each pool's binding ceiling as the one illustrative constant moves."""
    return [
        SweepRow(
            mbps_per_core=c,
            is_default=(c == MBPS_PER_CORE_DEFAULT),
            pools=[
                SweepPool(pool_id=p.id, read_mbps=p.read_mbps, read_limiter=p.read_limiter)
                for p in pools(c)
            ],
        )
        for c in SWEEP_MBPS_PER_CORE
    ]


# --- the policy --------------------------------------------------------------

YOUNG_DAYS = 30          # rule 1: files newer than this stay on flash
COLD_DAYS = 180          # rule 2: not read for this long goes to archive

POLICY: list[PolicyRule] = [
    PolicyRule(
        order=1, name="new work",
        matches=f"created less than {YOUNG_DAYS} days ago", target="flash",
    ),
    PolicyRule(
        order=2, name="cold",
        matches=f"not accessed for {COLD_DAYS} days or more", target="a310",
    ),
    PolicyRule(
        order=3, name="everything else",
        matches="any other file", target="h710",
    ),
]


def target_pool(age_days: int, days_since_access: int) -> NodeKind:
    """Where the file pool policy puts a file. First matching rule wins."""
    if age_days < YOUNG_DAYS:
        return "flash"
    if days_since_access >= COLD_DAYS:
        return "a310"
    return "h710"


def restripe(path: str, pool: NodeKind) -> str:
    """Move a file's blocks to ``pool``. A node pool is a set of nodes, not
    a directory, so the path that comes back is the path that went in."""
    return path


def separate_system_path(pool: NodeKind) -> str:
    """The same file's address if each tier were its own system with its own
    namespace: the system is part of the address, so a move changes it."""
    return f"//{pool}-system{FILE_PATH.removeprefix('/ifs')}"


# --- the file ----------------------------------------------------------------

FILE_PATH = "/ifs/research/survey-2026/pass-0417.h5"
FILE_SIZE_GB = 2000

#: Other data already on each pool, in TB (illustrative).
_BASE_USED_TB = {"flash": 300.0, "h710": 500.0, "a310": 600.0}

#: Regions lit while the file sits on a pool, and while the job runs.
def _pool_regions(pool_id: str) -> list[str]:
    ids = [f"pool-{pool_id}", f"cpu-{pool_id}", f"media-{pool_id}"]
    if pool_id != "flash":
        ids.append(f"cache-{pool_id}")
    ids.append(f"ceil-{pool_id}")
    return ids


#: The file's history: (phase, day, days since last read, reads per day,
#: whether the SmartPools job runs on this step, dwell).
_TIMELINE: tuple[tuple[str, int, int, int, bool, int], ...] = (
    ("ingest", 0, 0, 400, False, 2),
    ("age-flash", 30, 0, 12, False, 3),
    ("policy-h", 31, 0, 12, True, 2),
    ("age-hybrid", 214, 180, 0, False, 6),
    ("policy-a", 215, 181, 0, True, 2),
    ("recall", 400, 0, 60, False, 3),
    ("steady", 401, 1, 4, True, 2),
)


def _n(value: float) -> str:
    return f"{value:,.0f}"


def _prose(phase: str, p: Pool, prev: Pool | None, secs: float) -> tuple[str, str]:
    """Label and leveled description for one step. ``p`` is the pool the file
    is on after the step; ``prev`` the pool it was on before a move."""
    rate, lim = _n(p.read_mbps), p.read_limiter
    size = f"{FILE_SIZE_GB / 1000:g} TB"
    by = {"disk": "the disks", "cpu": "the processors", "network": "the network ports"}[lim]
    if phase == "ingest":
        return "A file is written and lands in the flash pool", L(
            novice=(
                f"A research instrument writes one {size} file. Its address in the "
                f"shared file system, called its path, is {FILE_PATH}. This cluster "
                "is a group of storage computers, called nodes, running Dell's OneFS "
                "software as one file system. The nodes are sorted into three groups "
                "by hardware type, and each group is called a node pool. The rule "
                "for new files sends this one to the flash pool, three nodes filled "
                "with fast solid-state drives. Three things could limit how fast the "
                "file can be read back: the drives, the processors, and the network "
                f"ports. Here the lowest limit is {by}, at {rate} megabytes a second. "
                "That figure is illustrative, not a Dell number."
            ),
            standard=(
                f"An instrument writes a {size} file at {FILE_PATH}. The cluster is "
                "one OneFS file system over three node pools, and the file pool "
                f"policy's first rule (created less than {YOUNG_DAYS} days ago) "
                "places it on the flash pool: three F910 nodes. A sequential read "
                "striped across a pool is capped by the least of three ceilings: "
                f"disk, processor and network. On this pool {by} bind first, at "
                f"{rate} MB/s (illustrative), so the whole file reads in about "
                f"{secs:.0f} seconds."
            ),
            expert=(
                f"{size} file written to {FILE_PATH}; rule 1 (age < {YOUNG_DAYS} d) "
                f"places it on the flash pool. Read ceiling {rate} MB/s, bound by "
                f"{lim} (illustrative)."
            ),
        )
    if phase == "age-flash":
        return "Thirty days pass and the reads fall", L(
            novice=(
                "A month goes by. At first the file was read hundreds of times a "
                "day while people worked on it. Now it is read about a dozen times "
                "a day. Nothing has happened to the file itself: it is still on the "
                "flash pool, still at the same path, and it would still read at "
                f"{rate} megabytes a second. But it is now thirty days old, so the "
                "rule that kept it on flash no longer applies. Fast drives are the "
                "expensive kind, and this file has stopped needing them. Tonight's "
                "housekeeping job will notice."
            ),
            standard=(
                f"Thirty days on, reads have fallen from 400 a day to 12. The file "
                f"has not moved and its ceiling is unchanged at {rate} MB/s. What "
                f"has changed is its age: it no longer matches the {YOUNG_DAYS}-day "
                "rule, so the next run of the SmartPools job will find it matches "
                "a different rule. Dell's SmartPools paper gives the job's default "
                "schedule as daily at 10 p.m."
            ),
            expert=(
                f"Day 30: 12 reads a day, still on flash at {rate} MB/s. Rule 1 no "
                "longer matches; the nightly SmartPools job will re-place it."
            ),
        )
    if phase == "policy-h":
        assert prev is not None
        return "The SmartPools job moves the file to the H710 pool", L(
            novice=(
                "That night the housekeeping job, called the SmartPools job, checks "
                "every file against the rules. This file is older than thirty days "
                "and has been read recently, so the rules send it to the H710 pool: "
                "four nodes sharing one box of sixty spinning hard disks. The "
                "cluster copies the file's pieces over its private network and "
                "frees the space on flash. People can use the file the whole time. "
                f"Its path is still {FILE_PATH}. Nobody has to be told where it "
                f"went, because by name it went nowhere. It now reads at {rate} "
                f"megabytes a second, down from {_n(prev.read_mbps)}, and the "
                f"limit is {by}: sixty hard disks cannot stream any faster."
            ),
            standard=(
                "The SmartPools job runs. Rule 1 no longer matches, rule 2 does "
                "not (the file was read today), so rule 3 places it on the H710 "
                "pool: one chassis, four nodes, sixty hard drives. OneFS restripes "
                "the file's blocks onto those nodes over the back-end network while "
                "it stays available. There is no stub and no second copy, and the "
                f"path is still {FILE_PATH}. The read ceiling falls from "
                f"{_n(prev.read_mbps)} to {rate} MB/s, and it is {by} that bind: "
                f"sixteen cores per node could carry {_n(p.cpu_ceiling_mbps)} MB/s, "
                "more than sixty disks can deliver."
            ),
            expert=(
                f"Job run: rule 3 restripes the file to the H710 pool, online, no "
                f"stub, path unchanged. Ceiling {_n(prev.read_mbps)} to {rate} MB/s, "
                f"bound by {lim} (cpu ceiling {_n(p.cpu_ceiling_mbps)})."
            ),
        )
    if phase == "age-hybrid":
        return "Six months pass with no read", L(
            novice=(
                "The project ends and the file goes quiet. It was last opened a "
                f"few days after the move, and {COLD_DAYS} days have now passed "
                "without anyone reading it. It sits on the H710 pool, at the same "
                f"path, ready to read at {rate} megabytes a second if anyone asks. "
                "Nobody does. The H710's processors are more than this file needs "
                "now. This is the longest stretch in the file's story, and nothing "
                "happens in it except time passing."
            ),
            standard=(
                f"The file was last read on day 34. By day 214 it has gone "
                f"{COLD_DAYS} days without an access, which is what rule 2 looks "
                "for. It is still on the H710 pool at the same path, with the same "
                f"{rate} MB/s ceiling. Access time is one of the file attributes "
                "Dell's SmartPools paper lists as a policy criterion; the "
                f"{COLD_DAYS}-day threshold is this twin's own choice."
            ),
            expert=(
                f"Day 214: {COLD_DAYS} days since last access, still on H710 at "
                f"{rate} MB/s. Rule 2 (access time) now matches."
            ),
        )
    if phase == "policy-a":
        assert prev is not None
        return "The job moves the file to the A310 pool", L(
            novice=(
                "The nightly job runs again and finds the file has not been read "
                "for six months. The rules send it to the A310 pool. Look at what "
                "that pool is: the same kind of box, with the same sixty hard "
                "disks, fifteen for each of four nodes. The difference is the "
                "computer in each node. An H710 node has a sixteen-core processor. "
                "An A310 node has an eight-core one, half as much. The path is "
                f"still {FILE_PATH}. The file now reads at {rate} megabytes a "
                f"second, down from {_n(prev.read_mbps)}. The disks did not get "
                "slower. The limit has moved from the disks to the processors, "
                "which cannot keep up with what sixty disks can deliver."
            ),
            standard=(
                "The job runs and rule 2 matches: the file moves to the A310 pool. "
                "By Dell's own pages the chassis is the same as the H710's, sixty "
                "3.5-inch drives at fifteen per node, and the node is not: an "
                "8-core processor and 96 GB against 16 cores and 192 GB. The path "
                f"is still {FILE_PATH}. The read ceiling falls from "
                f"{_n(prev.read_mbps)} to {rate} MB/s on identical disks, and the "
                f"binding ceiling flips from disk to processor: eight cores per "
                f"node carry {rate} MB/s where the disks could deliver "
                f"{_n(p.disk_ceiling_mbps)}. The tier is the computer in front of "
                "the disks."
            ),
            expert=(
                f"Rule 2 restripes the file to the A310 pool: same sixty drives, "
                f"8 cores a node against 16. Path unchanged. Ceiling "
                f"{_n(prev.read_mbps)} to {rate} MB/s; binding ceiling flips disk "
                f"to cpu (disk ceiling {_n(p.disk_ceiling_mbps)})."
            ),
        )
    if phase == "recall":
        return "A read burst finds the file where it is", L(
            novice=(
                "More than a year after it was written, a new study needs the "
                "file. People open it sixty times in a day, using the same path "
                "they always used. On many archive systems this is the awkward "
                "moment: the old address holds only a pointer, and the file must "
                "be fetched back before anyone can read it. Nothing like that "
                "happens here. The file is in the same file system it was always "
                "in, on the A310 pool, and it is read straight from there. It "
                f"reads at {rate} megabytes a second, so the whole {size} takes "
                f"about {secs:.0f} seconds. The limit is still {by}."
            ),
            standard=(
                f"On day 400 the file is read 60 times through {FILE_PATH}. It is "
                "read in place on the A310 pool. Dell's SmartPools paper is "
                "explicit that file pool tiering involves no file stubbing, so "
                "there is no recall step and no pointer to follow. The cost of "
                f"having been archived is the ceiling: {rate} MB/s, bound by "
                f"{by}, about {secs:.0f} seconds for the whole file."
            ),
            expert=(
                f"Day 400: 60 reads via the unchanged path, served in place from "
                f"A310 at {rate} MB/s ({lim}-bound). No stub, no recall."
            ),
        )
    assert prev is not None
    return "The job moves the file back to the H710 pool, same path", L(
        novice=(
            "That night the job runs once more. The file was read today, so it "
            "no longer counts as cold, and the rules send it back to the H710 "
            "pool. It has now changed hardware three times: flash to H710, H710 "
            "to A310, and back to H710. Its path has changed zero times. It is "
            f"{FILE_PATH}, exactly as on the day it was written. Its read limit "
            f"is back to {rate} megabytes a second and the limit is {by} again. "
            "Whether a real cluster moves a file back like this depends on the "
            "rules its administrator writes. This is one set of rules, chosen to "
            "show a move in each direction."
        ),
        standard=(
            "The job runs again. The file was accessed a day ago, so rule 2 no "
            "longer matches and rule 3 returns it to the H710 pool. Three moves, "
            f"zero path changes: it is still {FILE_PATH}. The ceiling returns to "
            f"{rate} MB/s, bound by {by}. Moving a file back on access is this "
            "twin's stated policy, built from the Access Time attribute; Dell's "
            "paper shows only moves toward the archive tier, and a real "
            "administrator may prefer to leave the file where it is."
        ),
        expert=(
            f"Job run: last access 1 day ago, rule 3 returns the file to H710. "
            f"Three moves, zero path changes. Ceiling {rate} MB/s ({lim}-bound). "
            "Promotion on access is this twin's policy choice."
        ),
    )


def simulate() -> list[FileState]:
    """One file's life: flash, H710, A310, read in place, and back."""
    by_id = {p.id: p for p in pools()}
    cluster_raw = round(sum(p.raw_tb for p in by_id.values()), 2)
    file_tb = FILE_SIZE_GB / 1000
    trace: list[FileState] = []
    current: NodeKind = target_pool(0, 0)
    moves = 0
    # The path is carried through every move and compared, not assumed: a
    # restripe hands back the path it was given. The counterfactual is a
    # separate system per tier, where the system is part of the address.
    path, cf_path = FILE_PATH, separate_system_path(current)
    path_changes = cf_path_changes = 0
    for step, (phase, day, idle, reads, job_runs, dwell) in enumerate(_TIMELINE):
        prev_pool = by_id[current]
        moved = False
        if job_runs:
            want = target_pool(day, idle)
            if want != current:
                new_path = restripe(path, want)
                path_changes += new_path != path
                path = new_path
                new_cf = separate_system_path(want)
                cf_path_changes += new_cf != cf_path
                cf_path = new_cf
                current, moved = want, True
                moves += 1
        pool = by_id[current]
        secs = round(FILE_SIZE_GB * 1000 / pool.read_mbps, 1)
        label, description = _prose(phase, pool, prev_pool if moved else None, secs)
        active = ["namespace", *_pool_regions(current)]
        if job_runs:
            active += ["policy", "interconnect"]
            if moved:
                active.append(f"pool-{prev_pool.id}")
        used = {
            pid: round(_BASE_USED_TB[pid] + (file_tb if pid == current else 0.0), 2)
            for pid in POOL_IDS
        }
        trace.append(
            FileState(
                step=step,
                phase=phase,
                label=label,
                description=description,
                active_regions=active,
                elapsed_days=day,
                cycle_cost=dwell,
                file_path=path,
                file_size_gb=FILE_SIZE_GB,
                file_pool=current,
                moved=moved,
                path_changes=path_changes,
                cf_path_changes=cf_path_changes,
                moves_done=moves,
                days_since_access=idle,
                reads_per_day=reads,
                disk_ceiling_mbps=pool.disk_ceiling_mbps,
                cpu_ceiling_mbps=pool.cpu_ceiling_mbps,
                network_ceiling_mbps=pool.network_ceiling_mbps,
                read_mbps=pool.read_mbps,
                read_limiter=pool.read_limiter,
                read_seconds=secs,
                flash_used_tb=used["flash"],
                h710_used_tb=used["h710"],
                a310_used_tb=used["a310"],
                used_tb=round(sum(used.values()), 2),
                cluster_raw_tb=cluster_raw,
            )
        )
    return trace
