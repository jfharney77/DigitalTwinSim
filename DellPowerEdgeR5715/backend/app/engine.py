"""The R5715 backup engine: one night's ingest, one restore, one full verify.

Ten steps, the same shape for every scenario; the numbers are ``clocks.py``'s
for the scenario's build. The engine is pure: a build in, a list of states
out, no clock, no I/O, no randomness. The story's elapsed time is arithmetic
(terabytes over a rate), and the playback clock belongs to the frontend.

The claim the trace exists to show is on every state: ``cpu_bound_stages`` is
the number of stages the processor limits, and it is 0. Beside it,
``largest_cpu_elapsed_hours`` is the same story on Dell's 32-core option, and
it equals ``elapsed_hours`` on every step.
"""

from __future__ import annotations

from .clocks import (
    CHECK_MBS_PER_CORE,
    DATA_DRIVES,
    DISKS_SEQUENTIAL_MBS,
    DRIVE_MEAN_MBS,
    DRIVE_TB,
    DRIVES,
    EXPANSION,
    FILL_FRACTION,
    NIGHTLY_TB,
    READER_COUNTS,
    RESTORE_READERS,
    RESTORE_TB,
    STORED_CHUNK_MIB,
    STRIPS_KIB,
    clock,
    seconds,
)
from .leveling import L
from .models import BackupClock, BackupState, Build, BuildRow, Measured, ProcessorRow
from .product import (
    CPU_BY_ID,
    CPUS,
    FIO_RAND_READ_IOPS,
    FIO_RAND_READ_LATENCY_MS,
    FIO_SEQ_READ_MBS,
    FIO_SEQ_WRITE_MBS,
    LARGEST,
    PBS_VERIFY_READERS_DEFAULT,
    PBS_VERIFY_THREADS_MAX,
    SMALLEST,
    TESTED_NIC_GBE,
)

STORY_ID = "backup-night"
AS_TESTED_ID = "as-tested-1gbe"
TEN_GBE_ID = "ten-gbe"
DEFAULT_READER_ID = "default-read-thread"
WIDE_STRIP_ID = "one-mebibyte-strips"
BIG_CPU_ID = "thirty-two-cores"

#: Scenario id -> the build it plays.
BUILDS: dict[str, Build] = {
    STORY_ID: Build(),
    AS_TESTED_ID: Build(nic_gbe=1),
    TEN_GBE_ID: Build(nic_gbe=10),
    DEFAULT_READER_ID: Build(verify_readers=1),
    WIDE_STRIP_ID: Build(strip_kib=1024),
    BIG_CPU_ID: Build(processor="9335"),
}

PHASES = ("idle", "ingest", "ingest", "ingest", "restore", "restore", "verify", "verify", "verify", "done")
PHASE_ORDER = ("idle", "ingest", "restore", "verify", "done")
SIGNATURE_STEP = 7      # verify, mid-way: the processor waits for the disks

# The drive model's 4 KiB random reads for one drive (twinkit.hdd.random_iops on
# EXOS_X20_CLASS) at the queue depths StorageReview's two FIO runs imply for
# twelve drives: 32 and 128 outstanding, so about 3 and 11 a drive.
MODEL_RANDOM_IOPS_PER_DRIVE = {3: 104.35, 11: 147.14}

ESTIMATES = [
    f"The drive: {DRIVE_MEAN_MBS:.1f} MB/s averaged over the platter, seeks from 0.5 to 16 ms. Only 7,200 rpm is on Dell's page.",
    "Restore and verify rates: the repo's drive model (twinkit.hdd), with chunk starts spread evenly over the array, the pessimistic case.",
    f"The datastore: {FILL_FRACTION:.0%} full, {NIGHTLY_TB:g} TB of new chunks a night, chunks compressed to {STORED_CHUNK_MIB:g} MiB.",
    f"A restore keeps {RESTORE_READERS} chunks outstanding.",
    "Strip sizes of 64 KiB, 256 KiB and 1 MiB: model inputs. Dell's PERC 12 guide could not be read (HTTP 403).",
    "The network delivers 94% of its line rate.",
    "Processor rates: one thread of the sample output in Proxmox's documentation, about a Ryzen 7 2700X. A Zen 5 core is assumed no slower.",
    "RAID 6 writes at the ten data drives' streaming rate; parity arithmetic and the controller's cache are not modelled.",
]


def _t(hours: float) -> str:
    """A duration in the unit a person would say it in."""
    if hours < 1.0:
        return f"{hours * 60.0:.1f} minutes"
    if hours < 48.0:
        return f"{hours:.2f} hours"
    return f"{hours / 24.0:.2f} days"


def _net(build: Build) -> str:
    return f"{build.nic_gbe} GbE" if build.ports == 1 else f"two-port {build.nic_gbe} GbE"


def stage_hours(build: Build) -> tuple[float, float, float]:
    """Hours for the night's ingest, the one restore and the full verify."""
    c = clock(build)
    return (seconds(c.nightly_tb, c.ingest_mbs) / 3600.0,
            seconds(c.restore_tb, c.restore_mbs) / 3600.0,
            seconds(c.stored_tb, c.verify_mbs) / 3600.0)


def processor_rows(build: Build) -> list[ProcessorRow]:
    """The scenario's build with each of Dell's four processors in the socket."""
    rows = []
    for cpu in CPUS:
        c = clock(build.model_copy(update={"processor": cpu.id}))
        rows.append(ProcessorRow(
            id=cpu.id, model=cpu.model, cores=cpu.cores, tdp_w=cpu.tdp_w, price_delta_usd=cpu.price_delta_usd,
            ingest_minutes=c.ingest_minutes, restore_hours_per_tb=c.restore_hours_per_tb,
            verify_days=c.verify_days, cpu_peak_cores=c.cpu_peak_cores,
            cpu_idle_cores_at_peak=round(cpu.cores - c.cpu_peak_cores, 2), cpu_bound_stages=c.cpu_bound_stages,
        ))
    return rows


def build_rows() -> list[BuildRow]:
    """Every build a reader can set, with its three times: 288 rows."""
    rows = []
    for cpu in CPUS:
        for strip in STRIPS_KIB:
            for nic in (1, 10, 25):
                for ports in (1, 2):
                    for readers in READER_COUNTS:
                        b = Build(processor=cpu.id, strip_kib=strip, nic_gbe=nic, ports=ports, verify_readers=readers)
                        c = clock(b)
                        rows.append(BuildRow(
                            processor=cpu.id, strip_kib=strip, nic_gbe=nic, ports=ports, verify_readers=readers,
                            ingest_minutes=c.ingest_minutes, restore_hours_per_tb=c.restore_hours_per_tb,
                            verify_days=c.verify_days, ingest_binding=c.binding["ingest"],
                            restore_binding=c.binding["restore"], verify_binding=c.binding["verify"],
                            cpu_peak_cores=c.cpu_peak_cores, cpu_bound_stages=c.cpu_bound_stages,
                        ))
    return rows


def measured() -> list[Measured]:
    """StorageReview's published figures for this array beside the model's."""
    lo, hi = (round(DRIVES * v) for v in MODEL_RANDOM_IOPS_PER_DRIVE.values())
    depth = [round(i * ms / 1000.0) for i, ms in zip(FIO_RAND_READ_IOPS, FIO_RAND_READ_LATENCY_MS)]
    return [
        Measured(
            what="Sequential read, 128K",
            measured=f"{FIO_SEQ_READ_MBS[0]:,.0f} MB/s on one thread, {FIO_SEQ_READ_MBS[1]:,.0f} MB/s on four",
            model=f"{DISKS_SEQUENTIAL_MBS:,.0f} MB/s: ten data drives at {DRIVE_MEAN_MBS:.1f} MB/s each",
            note="The four-thread measurement and the model are 6% apart.",
        ),
        Measured(
            what="Sequential write, 128K",
            measured=f"{FIO_SEQ_WRITE_MBS[0]:,.0f} MB/s on one thread, {FIO_SEQ_WRITE_MBS[1]:,.0f} MB/s on four",
            model=f"{DISKS_SEQUENTIAL_MBS:,.0f} MB/s sustained",
            note=(
                "The four-thread figure is more than twelve of the twin's drives stream at their outer edge "
                "(3,420 MB/s), so a cache took part of that test. The twin keeps the platter rate for a night's ingest."
            ),
        ),
        Measured(
            what="Random read, 4K",
            measured=(
                f"{FIO_RAND_READ_IOPS[0]} IOPS on one thread, {FIO_RAND_READ_IOPS[1]} on four "
                f"(about {depth[0]} and {depth[1]} requests outstanding, from the latencies)"
            ),
            model=f"about {lo:,} and {hi:,} IOPS: twelve drives at those depths",
            note=(
                "The measurement is between a fifth and a half of the model. If chunk reads fall short the same "
                "way, restore and verify take two to five times longer than the twin shows."
            ),
        ),
        Measured(
            what="Proxmox Backup Server 4.2.0, backup and restore",
            measured=f"limited by the test system's {TESTED_NIC_GBE} GbE connection; no rate published",
            model="the as-tested scenario: the link sets ingest and restore",
            note="StorageReview names 10 GbE and 25 GbE OCP cards as the fix. The story assumes one 25 GbE port.",
        ),
    ]


_BIND_WORDS = {
    "disks-sequential": "the drives' streaming rate",
    "disks-seek": "the drives' seeks",
    "network": "the network link",
    "processor": "the processor",
}


def _weekly(days: float) -> str:
    if days < 7.0:
        return f"A job scheduled every week finishes with {7.0 - days:.1f} days to spare"
    return f"A job scheduled every week is still running, {days - 7.0:.1f} days late, when the next one is due"


def simulate_build(build: Build) -> list[BackupState]:
    """The ten-step story for any build."""
    c = clock(build)
    cpu = CPU_BY_ID[build.processor]
    other = SMALLEST if cpu is LARGEST else LARGEST
    t_in, t_re, t_ve = stage_hours(build)
    big = stage_hours(build.model_copy(update={"processor": LARGEST.id}))
    net = _net(build)
    cores = cpu.cores
    busy = {s.stage: s for s in c.cpu}
    in_bind, re_bind, ve_bind = c.binding["ingest"], c.binding["restore"], c.binding["verify"]
    usable, stored = c.usable_tb, c.stored_tb
    seek_restore = clock(build.model_copy(update={"nic_gbe": 25, "ports": 2})).restore_mbs
    alt_strip = 64 if build.strip_kib == 1024 else 1024
    alt = clock(build.model_copy(update={"strip_kib": alt_strip}))
    alt_name = "1 MiB" if alt_strip == 1024 else "64 KiB"
    one_reader = clock(build.model_copy(update={"verify_readers": 1})).verify_days
    most_readers = clock(build.model_copy(update={"verify_readers": PBS_VERIFY_THREADS_MAX})).verify_days
    slower = DISKS_SEQUENTIAL_MBS / seek_restore
    plain = c.verify_mbs * EXPANSION
    watts = abs(other.tdp_w - cpu.tdp_w)
    dollars = abs(other.price_delta_usd - cpu.price_delta_usd)
    ingest_idle = busy["ingest"].idle_cores
    verify_busy, verify_idle = busy["verify"].busy_cores, busy["verify"].idle_cores
    clocks_set_by = sorted({_BIND_WORDS[b] for b in (in_bind, re_bind, ve_bind)})
    set_by = " and ".join(clocks_set_by)

    def state(step: int, label: str, description: str, regions: list[str], written: float, read: float,
              hours: float, big_hours: float, rate: float, binding, busy_cores: float, cost: int = 1) -> BackupState:
        return BackupState(
            step=step, phase=PHASES[step], label=label, description=description, active_regions=regions,
            tb_written=round(written, 3), tb_read=round(read, 3), elapsed_hours=round(hours, 3),
            rate_mbs=rate, binding=binding, cpu_busy_cores=busy_cores,
            cpu_idle_cores=round(cores - busy_cores, 2), cpu_bound_stages=c.cpu_bound_stages,
            largest_cpu_elapsed_hours=round(big_hours, 3), clock=c,
            elapsed_seconds=round(hours * 3600.0), cycle_cost=cost,
        )

    if in_bind == "network":
        ingest_label = f"Ingest: the {net} link sets the pace"
        ingest_mid = L(
            novice=(
                f"The drives could take in {DISKS_SEQUENTIAL_MBS:,.0f} megabytes every second, but the network "
                f"cable only brings {c.network_mbs:,.0f}. So the drives wait for the cable. Half of tonight's "
                f"data has arrived. The processor is hardly working: {ingest_idle:g} of its {cores} cores have nothing to do."
            ),
            plain=(
                f"The array could write {DISKS_SEQUENTIAL_MBS:,.0f} MB/s; the {net} link delivers "
                f"{c.network_mbs:,.0f} MB/s, so the link is the limit. Half the night's data is down and "
                f"{ingest_idle:g} of {cores} cores are idle."
            ),
            standard=(
                f"The ten data drives could stream {DISKS_SEQUENTIAL_MBS:,.0f} MB/s, but the {net} link delivers "
                f"{c.network_mbs:,.0f} MB/s, so the link sets the pace and the array runs at "
                f"{100.0 * c.ingest_mbs / DISKS_SEQUENTIAL_MBS:.0f}% of what it could. Half the night's data is "
                f"down; {ingest_idle:g} of {cores} cores are idle."
            ),
            technical=(
                f"Network-bound: {c.network_mbs:,.0f} MB/s against {DISKS_SEQUENTIAL_MBS:,.0f} MB/s of array "
                f"streaming. {busy['ingest'].busy_cores:g} of {cores} cores busy at the half-way mark."
            ),
            expert=f"Net-bound {c.network_mbs:,.0f} < {DISKS_SEQUENTIAL_MBS:,.0f} MB/s; {busy['ingest'].busy_cores:g}/{cores} cores.",
        )
    else:
        ingest_label = "Ingest: the ten data drives' streaming rate sets the pace"
        ingest_mid = L(
            novice=(
                f"New chunks are written one after another, like filling a notebook from the first page. The "
                f"arm inside each drive hardly has to move, so each drive writes about as fast as it ever can. "
                f"Half of tonight's data is down. The network cable could bring "
                f"{c.network_mbs - c.ingest_mbs:,.0f} megabytes a second more than the drives can take, and "
                f"{ingest_idle:g} of the processor's {cores} cores have nothing to do."
            ),
            plain=(
                f"New chunks are written in order, so the heads barely move and every drive runs near its "
                f"streaming rate. Half the night's data is down. The {net} link has {c.network_mbs - c.ingest_mbs:,.0f} "
                f"MB/s it cannot use, and {ingest_idle:g} of {cores} cores are idle."
            ),
            standard=(
                f"New chunks are written one after another, so the heads barely move and each drive runs near "
                f"its streaming rate: {c.ingest_mbs:,.0f} MB/s across the ten data drives. Half the night's data "
                f"is down. The {net} link has {c.network_mbs - c.ingest_mbs:,.0f} MB/s it cannot use, and "
                f"{ingest_idle:g} of {cores} cores are idle."
            ),
            technical=(
                f"Sequential-bound: {c.ingest_mbs:,.0f} MB/s of array streaming against {c.network_mbs:,.0f} MB/s "
                f"of link. {busy['ingest'].busy_cores:g} of {cores} cores busy (TLS in, decompress and SHA-256 per chunk)."
            ),
            expert=f"Seq-bound {c.ingest_mbs:,.0f} < {c.network_mbs:,.0f} MB/s; {busy['ingest'].busy_cores:g}/{cores} cores.",
        )

    restore_link = (
        f" The {net} link carries {c.network_mbs:,.0f} MB/s, which is less, so the link sets the pace."
        if re_bind == "network" else ""
    )
    restore_link_novice = (
        f" But the network cable only carries {c.network_mbs:,.0f} megabytes a second, which is even less, "
        f"so here the cable is what everyone waits for."
        if re_bind == "network" else ""
    )
    done_label = (
        "Done: three clocks set by the disks, none by the processor"
        if "the network link" not in clocks_set_by
        else "Done: three clocks set by the link and the disks, none by the processor"
    )

    return [
        state(0, f"Idle: twelve drives spinning, {stored:g} TB stored", L(
            novice=(
                f"This server is a backup box. Twelve hard drives of {DRIVE_TB} terabytes each work as one "
                f"store, set up so that any two can fail without losing anything. That leaves room for "
                f"{usable:g} terabytes, and {stored:g} are in use. Right now nothing is happening: the drives "
                f"spin, the {cores}-core processor waits and the {net} network cable is quiet. Three jobs are "
                f"coming: tonight's {NIGHTLY_TB:g} terabytes of new backups, getting one {RESTORE_TB:g} terabyte "
                f"machine back, and checking everything stored."
            ),
            plain=(
                f"Twelve {DRIVE_TB} TB drives in RAID 6 give {usable:g} TB of space, {stored:g} TB of it used. "
                f"Nothing is moving yet. Three jobs follow: tonight's {NIGHTLY_TB:g} TB of new backup data, a "
                f"{RESTORE_TB:g} TB restore and a check of everything stored. The processor is the "
                f"{cores}-core {cpu.model} and the link is {net}."
            ),
            standard=(
                f"Twelve {DRIVE_TB} TB drives in RAID 6 hold {stored:g} TB of chunks in a {usable:g} TB "
                f"datastore, {FILL_FRACTION:.0%} full. Nothing is moving: the drives spin, the {cores}-core "
                f"{cpu.model} is idle and the {net} link is quiet. Three jobs follow: tonight's {NIGHTLY_TB:g} TB "
                f"of new chunks, one {RESTORE_TB:g} TB restore and a verify of everything stored."
            ),
            technical=(
                f"12 x {DRIVE_TB} TB RAID 6: {usable:g} TB usable, {stored:g} TB stored ({FILL_FRACTION:.0%}). "
                f"{cpu.model} ({cores} C), {net}. Jobs: {NIGHTLY_TB:g} TB ingest, {RESTORE_TB:g} TB restore, full verify."
            ),
            expert=f"12 x {DRIVE_TB} TB R6, {stored:g}/{usable:g} TB; {cpu.model}; {net}. Idle.",
        ), ["bays"], 0, 0, 0, 0, 0.0, None, 0.0),

        state(1, f"Ingest starts: {NIGHTLY_TB:g} TB of new chunks arrive on {net}", L(
            novice=(
                f"The night's backups begin. Other computers send {NIGHTLY_TB:g} terabytes of new data, cut "
                f"into pieces called chunks. Two things could hold it up. The {net} network cable can carry "
                f"{c.network_mbs:,.0f} megabytes every second. The ten drives that hold data can write "
                f"{DISKS_SEQUENTIAL_MBS:,.0f} megabytes a second between them, which is this twin's estimate, "
                f"not Dell's figure. The slower one wins: {c.ingest_mbs:,.0f}. The processor checks every "
                f"chunk as it lands, and that keeps {busy['ingest'].busy_cores:g} of its {cores} cores busy."
            ),
            plain=(
                f"Backup clients send {NIGHTLY_TB:g} TB of new chunks. The {net} link can carry "
                f"{c.network_mbs:,.0f} MB/s and the ten data drives can write {DISKS_SEQUENTIAL_MBS:,.0f} MB/s "
                f"(an estimate). The smaller number, {c.ingest_mbs:,.0f} MB/s, is the pace. Checking each "
                f"chunk on arrival uses {busy['ingest'].busy_cores:g} of {cores} cores."
            ),
            standard=(
                f"Backup clients send {NIGHTLY_TB:g} TB of new chunks. The {net} link can carry "
                f"{c.network_mbs:,.0f} MB/s; the ten data drives can stream {DISKS_SEQUENTIAL_MBS:,.0f} MB/s "
                f"between them (an estimate: {DRIVE_MEAN_MBS:.1f} MB/s averaged over each platter). The smaller "
                f"of the two is the pace: {c.ingest_mbs:,.0f} MB/s. The server checks each chunk as it lands, "
                f"which takes {busy['ingest'].busy_cores:g} of the {cores} cores."
            ),
            technical=(
                f"Ingest = min(link {c.network_mbs:,.0f}, array {DATA_DRIVES} x {DRIVE_MEAN_MBS:.1f} = "
                f"{DISKS_SEQUENTIAL_MBS:,.0f}) = {c.ingest_mbs:,.0f} MB/s stored. Upload-time chunk check: "
                f"{busy['ingest'].busy_cores:g} of {cores} cores."
            ),
            expert=f"min({c.network_mbs:,.0f}, {DISKS_SEQUENTIAL_MBS:,.0f}) = {c.ingest_mbs:,.0f} MB/s; {busy['ingest'].busy_cores:g}/{cores} C.",
        ), ["ocp-1", "cpu", "perc"], 0, 0, 0, 0, c.ingest_mbs, in_bind, busy["ingest"].busy_cores),

        state(2, ingest_label, ingest_mid, ["ocp-1", "cpu", "perc", "bays"], NIGHTLY_TB / 2, 0,
              t_in / 2, big[0] / 2, c.ingest_mbs, in_bind, busy["ingest"].busy_cores),

        state(3, f"Ingest done: {NIGHTLY_TB:g} TB in {_t(t_in)}", L(
            novice=(
                f"Tonight's {NIGHTLY_TB:g} terabytes are safely on the drives after {_t(t_in)}. What decided "
                f"that time was {_BIND_WORDS[in_bind]}, not the processor. Put the {other.cores}-core "
                f"{other.model} in the socket instead and the job ends at the same moment."
            ),
            plain=(
                f"{NIGHTLY_TB:g} TB landed in {_t(t_in)}. The time was set by {_BIND_WORDS[in_bind]}. The "
                f"{other.cores}-core {other.model} would not have finished any sooner."
            ),
            standard=(
                f"{NIGHTLY_TB:g} TB landed in {_t(t_in)} at {c.ingest_mbs:,.0f} MB/s. What set that time: "
                f"{_BIND_WORDS[in_bind]}. The {other.cores}-core {other.model} in the same socket would have "
                f"finished at the same moment."
            ),
            technical=(
                f"{NIGHTLY_TB:g} TB / {c.ingest_mbs:,.0f} MB/s = {_t(t_in)}; bound by {in_bind}. Same on the "
                f"{other.model}."
            ),
            expert=f"{NIGHTLY_TB:g} TB in {_t(t_in)}; {in_bind}.",
        ), ["bays", "perc"], NIGHTLY_TB, 0, t_in, big[0], c.ingest_mbs, in_bind, busy["ingest"].busy_cores),

        state(4, "Restore starts: chunks are read in index order, scattered across the platters", L(
            novice=(
                f"Now someone needs a machine back: {RESTORE_TB:g} terabyte of its chunks. The backup's index "
                f"lists the chunks in the order the machine's disk needs them. That is not the order they were "
                f"written in, so they lie all over the drives. For each chunk, the arm in every drive it "
                f"touches has to swing to the right track and wait for the disk to turn. With "
                f"{RESTORE_READERS} chunks asked for at a time, the drive model gives {seek_restore:,.0f} "
                f"megabytes a second, about {slower:.0f} times slower than writing in order.{restore_link_novice}"
            ),
            plain=(
                f"A {RESTORE_TB:g} TB restore reads chunks in the order the index lists them, which is "
                f"scattered over the drives. Every chunk costs a head movement and a wait on each drive it "
                f"touches. With {RESTORE_READERS} chunks in flight the drives manage {seek_restore:,.0f} MB/s, "
                f"about {slower:.0f} times slower than streaming.{restore_link}"
            ),
            standard=(
                f"One virtual machine's {RESTORE_TB:g} TB of chunks must come back. The index names chunks in "
                f"the order the disk image needs them, not the order they were written, so each "
                f"{STORED_CHUNK_MIB:g} MiB chunk begins with a seek and a wait for the platter on every drive "
                f"it touches. With {RESTORE_READERS} chunks outstanding and {build.strip_kib} KiB strips the "
                f"drive model gives {seek_restore:,.0f} MB/s, {slower:.1f} times slower than streaming.{restore_link}"
            ),
            technical=(
                f"Restore: {STORED_CHUNK_MIB:g} MiB chunks at uniformly scattered offsets, {RESTORE_READERS} "
                f"outstanding, {build.strip_kib} KiB strips: {seek_restore:,.0f} MB/s seek-bound "
                f"(streaming / {slower:.1f}).{restore_link}"
            ),
            expert=f"Restore QD{RESTORE_READERS}, {build.strip_kib} KiB: {seek_restore:,.0f} MB/s seek-bound.{restore_link}",
        ), ["bays", "perc"], NIGHTLY_TB, 0, t_in, big[0], c.restore_mbs, re_bind, busy["restore"].busy_cores),

        state(5, f"Restore done: {RESTORE_TB:g} TB in {_t(t_re)}", L(
            novice=(
                f"The machine is back after {_t(t_re)}. The data moved at {c.restore_mbs:,.0f} megabytes a "
                f"second, and what set that speed was {_BIND_WORDS[re_bind]}. The processor only had to pass "
                f"the chunks along, which used {busy['restore'].busy_cores:g} of its {cores} cores. One setting "
                f"on the drive controller matters here: with {alt_name} strips the model puts the drives' own "
                f"limit at {alt.restore_hours_per_tb:g} hours a terabyte."
            ),
            plain=(
                f"{RESTORE_TB:g} TB came back in {_t(t_re)} at {c.restore_mbs:,.0f} MB/s, limited by "
                f"{_BIND_WORDS[re_bind]}. The processor used {busy['restore'].busy_cores:g} of {cores} cores. "
                f"With {alt_name} strips on the controller the model gives {alt.restore_hours_per_tb:g} hours a terabyte."
            ),
            standard=(
                f"{RESTORE_TB:g} TB came back in {_t(t_re)} at {c.restore_mbs:,.0f} MB/s; the limit was "
                f"{_BIND_WORDS[re_bind]}. Sending it took {busy['restore'].busy_cores:g} of the {cores} cores. "
                f"With {alt_name} strips the same build gives {alt.restore_hours_per_tb:g} hours a terabyte."
            ),
            technical=(
                f"{RESTORE_TB:g} TB / {c.restore_mbs:,.0f} MB/s = {_t(t_re)}; {re_bind}; "
                f"{busy['restore'].busy_cores:g} of {cores} cores (TLS out). {alt_name} strips: "
                f"{alt.restore_hours_per_tb:g} h/TB."
            ),
            expert=f"{RESTORE_TB:g} TB in {_t(t_re)}; {re_bind}; {alt_name}: {alt.restore_hours_per_tb:g} h/TB.",
        ), ["bays", "perc", "ocp-1"], NIGHTLY_TB, RESTORE_TB, t_in + t_re, big[0] + big[1],
              c.restore_mbs, re_bind, busy["restore"].busy_cores),

        state(6, "Verify starts: every stored chunk is read, decompressed and hashed", L(
            novice=(
                f"Hard drives can spoil data quietly, so a backup store checks itself. A verify job reads all "
                f"{stored:g} terabytes, unpacks every chunk and works out its fingerprint, which must match "
                f"the chunk's name. It reads in the same scattered order as a restore. This job uses "
                f"{build.verify_readers} read thread{'s' if build.verify_readers != 1 else ''}; the backup "
                f"software starts with {PBS_VERIFY_READERS_DEFAULT} and allows up to {PBS_VERIFY_THREADS_MAX}. "
                f"The drive model gives {c.verify_mbs:,.0f} megabytes a second. No network is needed."
            ),
            plain=(
                f"A verify job reads all {stored:g} TB, decompresses each chunk and checks its SHA-256 "
                f"against its name. The reads are scattered, as in a restore. With {build.verify_readers} read "
                f"thread{'s' if build.verify_readers != 1 else ''} (Proxmox's default is "
                f"{PBS_VERIFY_READERS_DEFAULT}, its maximum {PBS_VERIFY_THREADS_MAX}) the drives give "
                f"{c.verify_mbs:,.0f} MB/s. The network is not used."
            ),
            standard=(
                f"A verify job reads all {stored:g} TB, decompresses each chunk and compares its SHA-256 with "
                f"its name. It reads in the same scattered order as a restore, here with "
                f"{build.verify_readers} read thread{'s' if build.verify_readers != 1 else ''} (Proxmox's "
                f"default is {PBS_VERIFY_READERS_DEFAULT}; it allows 1 to {PBS_VERIFY_THREADS_MAX}). The drive "
                f"model gives {c.verify_mbs:,.0f} MB/s. No network is involved."
            ),
            technical=(
                f"Verify: {stored:g} TB, read-threads {build.verify_readers} (default "
                f"{PBS_VERIFY_READERS_DEFAULT}, max {PBS_VERIFY_THREADS_MAX}), {build.strip_kib} KiB strips: "
                f"{c.verify_mbs:,.0f} MB/s seek-bound. Local; no link."
            ),
            expert=f"Verify {stored:g} TB, {build.verify_readers} readers: {c.verify_mbs:,.0f} MB/s seek-bound.",
        ), ["bays", "perc", "cpu"], NIGHTLY_TB, RESTORE_TB, t_in + t_re, big[0] + big[1],
              c.verify_mbs, ve_bind, verify_busy),

        state(7, f"Verify: {verify_busy:g} of {cores} cores busy, the rest wait for the disks", L(
            novice=(
                f"This is the step the twin was built for. The drives hand over {c.verify_mbs:,.0f} megabytes "
                f"of chunks each second, which unpack to {plain:,.0f}. One processor core can unpack and "
                f"fingerprint about {CHECK_MBS_PER_CORE:,.0f} megabytes a second, going by the sample in the "
                f"backup software's own manual. So the whole job keeps {verify_busy:g} of the {cores} cores "
                f"busy. The other {verify_idle:g} sit and wait for a drive's arm to arrive. A processor with "
                f"more cores would only have more cores waiting. After {_t(t_ve / 2)} half of the {stored:g} "
                f"terabytes is checked."
            ),
            plain=(
                f"The drives deliver {c.verify_mbs:,.0f} MB/s of chunks, {plain:,.0f} MB/s once decompressed. "
                f"A core checks about {CHECK_MBS_PER_CORE:,.0f} MB/s (the sample in Proxmox's documentation), "
                f"so the job uses {verify_busy:g} of {cores} cores and {verify_idle:g} are idle, waiting for "
                f"the heads. Half of the {stored:g} TB is checked after {_t(t_ve / 2)}."
            ),
            standard=(
                f"The drives deliver {c.verify_mbs:,.0f} MB/s of stored chunks, {plain:,.0f} MB/s once "
                f"decompressed. At {CHECK_MBS_PER_CORE:,.0f} MB/s a thread (the sample in Proxmox's "
                f"documentation) that occupies {verify_busy:g} of the {cores} cores. The other {verify_idle:g} "
                f"have nothing to do until a head arrives. Half of the {stored:g} TB is checked after {_t(t_ve / 2)}."
            ),
            technical=(
                f"{c.verify_mbs:,.0f} MB/s stored x {EXPANSION:g} = {plain:,.0f} MB/s plain; / "
                f"{CHECK_MBS_PER_CORE:,.0f} MB/s per thread = {verify_busy:g} of {cores} cores. Seek-bound; "
                f"{stored / 2:g} TB at {_t(t_ve / 2)}."
            ),
            expert=f"{plain:,.0f} MB/s plain / {CHECK_MBS_PER_CORE:,.0f} = {verify_busy:g}/{cores} cores; seek-bound.",
        ), ["bays", "cpu"], NIGHTLY_TB, RESTORE_TB + stored / 2, t_in + t_re + t_ve / 2,
              big[0] + big[1] + big[2] / 2, c.verify_mbs, ve_bind, verify_busy, cost=3),

        state(8, f"Verify done: {stored:g} TB in {_t(t_ve)}", L(
            novice=(
                f"Every chunk has been read once. {stored:g} terabytes at {c.verify_mbs:,.0f} megabytes a "
                f"second took {_t(t_ve)}. {_weekly(c.verify_days)}. The number of read threads matters: with "
                f"one, the backup software's starting value, the model gives {one_reader:g} days, and with "
                f"{PBS_VERIFY_THREADS_MAX} it gives {most_readers:g}. The time also grows in step with how "
                f"much is stored: twice the data, twice the days."
            ),
            plain=(
                f"{stored:g} TB at {c.verify_mbs:,.0f} MB/s took {_t(t_ve)}. {_weekly(c.verify_days)}. With "
                f"one read thread (Proxmox's default) the model gives {one_reader:g} days; with "
                f"{PBS_VERIFY_THREADS_MAX}, {most_readers:g}. The time is proportional to the data stored."
            ),
            standard=(
                f"Every chunk was read once: {stored:g} TB at {c.verify_mbs:,.0f} MB/s is {_t(t_ve)}. "
                f"{_weekly(c.verify_days)}. With Proxmox's default of one read thread the model gives "
                f"{one_reader:g} days; with {PBS_VERIFY_THREADS_MAX}, {most_readers:g}. The time scales with "
                f"the terabytes stored."
            ),
            technical=(
                f"{stored:g} TB / {c.verify_mbs:,.0f} MB/s = {_t(t_ve)}. read-threads 1: {one_reader:g} d; "
                f"{PBS_VERIFY_THREADS_MAX}: {most_readers:g} d. Linear in stored TB."
            ),
            expert=f"Verify {_t(t_ve)}; 1 reader {one_reader:g} d, {PBS_VERIFY_THREADS_MAX} readers {most_readers:g} d.",
        ), ["bays", "cpu"], NIGHTLY_TB, RESTORE_TB + stored, t_in + t_re + t_ve, sum(big),
              c.verify_mbs, ve_bind, verify_busy),

        state(9, done_label, L(
            novice=(
                f"Three jobs, three very different times: {_t(t_in)} to take in a night's data, "
                f"{c.restore_hours_per_tb:g} hours for each terabyte restored, and {c.verify_days:g} days to "
                f"check everything. All three were set by {set_by}. None was set by the processor. The "
                f"{other.cores}-core {other.model} gives exactly the same three times as the {cores}-core "
                f"{cpu.model}; on Dell's page the two are ${dollars:,.2f} apart, and their power ratings "
                f"differ by {watts} watts. The count of jobs the processor limited is 0."
            ),
            plain=(
                f"Ingest took {_t(t_in)}, a restore takes {c.restore_hours_per_tb:g} hours a terabyte and "
                f"the verify took {c.verify_days:g} days, all set by {set_by}. The {other.model} "
                f"({other.cores} cores) gives the same three times as the {cpu.model} ({cores} cores); they "
                f"differ by ${dollars:,.2f} on Dell's page and {watts} W of rated power. Stages limited by the "
                f"processor: 0."
            ),
            standard=(
                f"Ingest {_t(t_in)}, restore {c.restore_hours_per_tb:g} hours a terabyte, verify "
                f"{c.verify_days:g} days; set by {set_by}. The {other.model} ({other.cores} cores, "
                f"{other.tdp_w} W) gives the same three times as the {cpu.model} ({cores} cores, {cpu.tdp_w} W); "
                f"the two differ by ${dollars:,.2f} on Dell's page and {watts} W of rated power. Stages "
                f"limited by the processor: 0."
            ),
            technical=(
                f"Ingest {_t(t_in)} ({in_bind}), restore {c.restore_hours_per_tb:g} h/TB ({re_bind}), verify "
                f"{c.verify_days:g} d ({ve_bind}). {other.model} vs {cpu.model}: identical times, "
                f"${dollars:,.2f}, {watts} W TDP. cpuBoundStages 0."
            ),
            expert=f"{_t(t_in)} / {c.restore_hours_per_tb:g} h/TB / {c.verify_days:g} d; CPU-bound stages 0.",
        ), ["bays"], NIGHTLY_TB, RESTORE_TB + stored, t_in + t_re + t_ve, sum(big), 0.0, None, 0.0),
    ]


def simulate(scenario: str = STORY_ID) -> list[BackupState]:
    """The trace for one scenario id, as pure data. An unknown id is a KeyError."""
    return simulate_build(BUILDS[scenario])


def scenario_clock(scenario: str = STORY_ID) -> BackupClock:
    return clock(BUILDS[scenario])


__all__ = [
    "AS_TESTED_ID", "BIG_CPU_ID", "BUILDS", "DEFAULT_READER_ID", "ESTIMATES", "PHASES", "PHASE_ORDER",
    "SIGNATURE_STEP", "STORY_ID", "TEN_GBE_ID", "WIDE_STRIP_ID", "build_rows", "measured", "processor_rows",
    "scenario_clock", "simulate", "simulate_build", "stage_hours",
]
