"""Presets and the teaching layer for the storage simulator — config
presets (one per product), workload presets (spec 02's generator
presets), guided scenarios covering every product, and Explain entries.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    ConfigPreset,
    Explain,
    FlashSettings,
    GuidedScenario,
    Scenario,
    SimEvent,
    StorageConfig,
    Workload,
    WorkloadPreset,
)

# --- Config presets --------------------------------------------------------

POWERSTORE_2 = StorageConfig(
    product="powerstore", units=2, drives_per_unit=12, drive_tb=15.36,
    drive_class="nvme", protection="raid6",
)
POWERMAX_4 = StorageConfig(
    product="powermax", units=4, drives_per_unit=24, drive_tb=15.36,
    drive_class="nvme", protection="raid6", srdf="off",
)
POWERSCALE_20 = StorageConfig(
    product="powerscale", units=20, drives_per_unit=15, drive_tb=15.36,
    drive_class="nvme", protection="ec8+2",
)
OBJECTSCALE_12 = StorageConfig(
    product="objectscale", units=12, drives_per_unit=24, drive_tb=20.0,
    drive_class="hdd", protection="ec16+4", immutable=True,
)
POWERFLEX_20 = StorageConfig(
    product="powerflex", units=20, drives_per_unit=10, drive_tb=7.68,
    drive_class="nvme", protection="mirror", nic_gbps=100,
)
EXASCALE_32 = StorageConfig(
    product="exascale", units=32, drives_per_unit=12, drive_tb=15.36,
    drive_class="nvme", protection="ec8+2",
    lightning_units=16, file_units=6, object_units=6, block_units=4,
)

# DCI-087: the PowerStore 3200Q, QLC NVMe. The same 768 TB raw two ways: the
# base enclosure's 25 slots full of 30.72 TB drives, or 50 drives of
# 15.36 TB (base enclosure plus expansion shelves). RAID 6 as POWERSTORE_2.
POWERSTORE_3200Q_25X30 = StorageConfig(
    product="powerstore", units=1, drives_per_unit=25, drive_tb=30.72,
    drive_class="qlc", protection="raid6",
)
POWERSTORE_3200Q_50X15 = StorageConfig(
    product="powerstore", units=1, drives_per_unit=50, drive_tb=15.36,
    drive_class="qlc", protection="raid6",
)

CONFIG_PRESETS = [
    ConfigPreset(id="powerstore", compare_preset_id="powerflex", name="PowerStore ×2", config=POWERSTORE_2,
                 blurb="Dual-controller mid-range — the knee's natural habitat."),
    ConfigPreset(id="powermax", compare_preset_id="powerscale", name="PowerMax ×4 node pairs", config=POWERMAX_4,
                 blurb="Dell's six-nines claim as a personality; add SRDF and a distance."),
    ConfigPreset(id="powerscale", name="PowerScale ×20", config=POWERSCALE_20,
                 blurb="Scale-out NAS — rebuilds get faster as it grows."),
    ConfigPreset(id="objectscale", name="ObjectScale ×12", config=OBJECTSCALE_12,
                 blurb="HDD-dense S3 with object lock on."),
    ConfigPreset(id="powerflex", name="PowerFlex ×20 @100G", config=POWERFLEX_20,
                 blurb="SDS block — the network is the array."),
    ConfigPreset(id="exascale", name="Exascale rack ×32", config=EXASCALE_32,
                 blurb="The meta-sim: partition the pool, feed the GPUs."),
    ConfigPreset(id="powerstore-3200q-25x30", compare_preset_id="powerstore-3200q-50x15",
                 name="PowerStore 3200Q, 25 × 30.72 TB QLC", config=POWERSTORE_3200Q_25X30,
                 blurb="QLC flash: the base enclosure full of 30.72 TB drives."),
    ConfigPreset(id="powerstore-3200q-50x15", compare_preset_id="powerstore-3200q-25x30",
                 name="PowerStore 3200Q, 50 × 15.36 TB QLC", config=POWERSTORE_3200Q_50X15,
                 blurb="The same raw terabytes on twice as many half-size drives."),
]

# --- Workload presets (spec 02's generator) --------------------------------

OLTP = Workload(iops_demand_k=300, block_kb=8, read_pct=70, sequential_pct=5,
                working_set_fit_pct=80, ingest_tb_day=1, reduction_ratio=3)
VDI = Workload(iops_demand_k=200, block_kb=16, read_pct=60, sequential_pct=10,
               working_set_fit_pct=70, ingest_tb_day=0.5, reduction_ratio=6)
BACKUP = Workload(iops_demand_k=40, block_kb=512, read_pct=5, sequential_pct=95,
                  working_set_fit_pct=5, ingest_tb_day=40, reduction_ratio=8)
STREAMING = Workload(iops_demand_k=60, block_kb=1024, read_pct=98,
                     sequential_pct=98, working_set_fit_pct=10,
                     ingest_tb_day=2, reduction_ratio=1.2)
AI_READ = Workload(iops_demand_k=2000, block_kb=1024, read_pct=95,
                   sequential_pct=90, working_set_fit_pct=15,
                   ingest_tb_day=5, reduction_ratio=1.5)
ANALYTICS = Workload(iops_demand_k=500, block_kb=128, read_pct=90,
                     sequential_pct=70, working_set_fit_pct=30,
                     ingest_tb_day=8, reduction_ratio=2.5)

WORKLOAD_PRESETS = [
    WorkloadPreset(id="oltp", name="OLTP database", workload=OLTP),
    WorkloadPreset(id="vdi", name="VDI", workload=VDI),
    WorkloadPreset(id="backup", name="Backup target", workload=BACKUP),
    WorkloadPreset(id="streaming", name="Media streaming", workload=STREAMING),
    WorkloadPreset(id="ai", name="AI training read", workload=AI_READ),
    WorkloadPreset(id="analytics", name="Analytics scan", workload=ANALYTICS),
]

# TI-142: a database's commit log. One write at a time, each waiting for the
# one before it. Not a button preset: it belongs to one guided scenario.
COMMIT_LOG = Workload(
    iops_demand_k=0, block_kb=8, read_pct=0, sequential_pct=100,
    working_set_fit_pct=70, ingest_tb_day=1, reduction_ratio=3,
    outstanding=1,
)

# --- Guided scenarios ------------------------------------------------------

GUIDED_SCENARIOS = [
    GuidedScenario(
        id="find-the-knee",
        title="Find the knee",
        narration=[
            L(
                novice=(
                    "A database asks this two-controller array for more "
                    "and more work: the demand doubles twice during the "
                    "run. Watch the response-time chart. For a long "
                    "while, more work costs almost nothing — then, past "
                    "a point, the same small increase in demand doubles "
                    "and redoubles the wait. That bend is the knee, and "
                    "it is the single most important shape in storage: "
                    "every sizing argument is an argument about where "
                    "the knee sits."
                ),
                standard=(
                    "OLTP demand steps 300k → 600k → 780k IOPS against "
                    "a two-appliance PowerStore (ceiling ≈ 800k). "
                    "Latency = service × 1/(1−ρ): flat through ρ=0.5, "
                    "×2 by ρ=0.75, vertical past 0.9 — the knee. Note "
                    "the delivered-vs-demanded gap opening only after "
                    "saturation: the array protects itself by queueing, "
                    "and the queue is the latency. Same curve, every "
                    "product in this app; only the ceiling moves."
                ),
                expert=(
                    "ρ steps 0.37/0.75/0.97 on 1/(1−ρ). Flat, ×2, "
                    "vertical. The ceiling varies by product; the "
                    "curve never does."
                ),
            ),
        ],
        question="At what fraction of the ceiling did latency double from its floor?",
        scenario=Scenario(
            config=POWERSTORE_2, workload=OLTP, duration_h=72,
            events=[
                SimEvent(at_h=24, action="set-workload",
                         workload=OLTP.model_copy(update={"iops_demand_k": 600})),
                SimEvent(at_h=48, action="set-workload",
                         workload=OLTP.model_copy(update={"iops_demand_k": 780})),
            ],
        ),
    ),
    GuidedScenario(
        id="controller-failover",
        title="Controller failover under load",
        narration=[
            L(
                novice=(
                    "Halfway through a busy day, one of the array's two "
                    "controller computers dies. Nothing goes offline — "
                    "that is the design working — but the survivor now "
                    "does both jobs, and the response-time curve bends "
                    "at half the old demand. The array didn't get "
                    "slower; its ceiling got lower. Watch the same "
                    "workload land on the other side of the knee."
                ),
                standard=(
                    "VDI at ~50% of the pair's ceiling; at hour 24 one "
                    "controller fails. Front-end capability halves, the "
                    "same demand becomes ρ≈1, and latency jumps from "
                    "the flat part of the curve to the wall — availability "
                    "preserved, headroom spent. This is why arrays are "
                    "sized to run each controller below 50%: the spare "
                    "half is the failover plan."
                ),
                expert=(
                    "ρ 0.5 → ~1.0 on failover. Uptime kept, knee "
                    "crossed. The 50%-per-controller sizing rule, "
                    "demonstrated."
                ),
            ),
        ],
        question="What did latency do at the failover instant, and what would it have done at 40% load?",
        scenario=Scenario(
            config=POWERSTORE_2, workload=VDI.model_copy(update={"iops_demand_k": 400}),
            duration_h=72,
            events=[SimEvent(at_h=24, action="fail-controller")],
        ),
    ),
    GuidedScenario(
        id="snapshot-bill",
        title="The snapshot bill",
        narration=[
            L(
                novice=(
                    "This run lasts ninety simulated days. The array "
                    "ingests data steadily, and every half hour it "
                    "takes a snapshot — a frozen copy that quietly "
                    "keeps old blocks alive. Watch the capacity gauge: "
                    "the data grows linearly, but the snapshot share "
                    "compounds, and the 80/90/95% alarms arrive months "
                    "before anyone planned. Snapshots are not free; "
                    "they are a mortgage on change."
                ),
                standard=(
                    "90 sim-days, steady ingest, 48 snapshots/day: "
                    "used = ingest/reduction + snapshot overhead, and "
                    "the snapshot term compounds with the change rate "
                    "until the 80/90/95% alerts fire in sequence. The "
                    "fix is policy, not hardware — retention and "
                    "schedule are capacity decisions. Check the "
                    "final-used figure against the same run with 4 "
                    "snapshots/day."
                ),
                expert=(
                    "used = ingest/DRR + Σsnap(change); aggressive "
                    "schedule compounds → alert ladder. Retention "
                    "policy is a capacity dial."
                ),
            ),
        ],
        question="On which sim-day does the 90% alert fire, and what fraction of used capacity is snapshots by then?",
        scenario=Scenario(
            config=POWERSTORE_2,
            workload=OLTP.model_copy(update={
                "ingest_tb_day": 8.0, "snapshots_per_day": 48,
            }),
            duration_h=2160,
        ),
    ),
    GuidedScenario(
        id="sync-distance",
        title="Why sync replication has a distance limit",
        narration=[
            L(
                novice=(
                    "This array refuses to acknowledge a write until a "
                    "second array — hundreds of kilometers away — also "
                    "has it. Light in glass fiber travels about two "
                    "hundred kilometers per millisecond, and the "
                    "confirmation must come back, so every kilometer "
                    "of distance taxes every single write, forever. "
                    "The run moves the partner site from next door to "
                    "800 km away: watch write latency climb with "
                    "nothing but geography changing. This is why "
                    "'zero data loss' protection has a radius."
                ),
                standard=(
                    "Sync SRDF at 0, then 300, then 800 km (workload "
                    "events swap the config's distance via demand — "
                    "here, three runs in one: watch the srdf-latency "
                    "instrument). The penalty is distance × 0.005 ms/km "
                    "× 2 on the write fraction — speed of light in "
                    "fiber, the one constant in this app that is not "
                    "an estimate. Past ~100–200 km the tax dominates "
                    "flash latency entirely, which is why metro sync "
                    "pairs are metro."
                ),
                expert=(
                    "+d×0.01 ms on writes. 800 km = +8 ms against a "
                    "0.1 ms medium. c is the vendor nobody negotiates "
                    "with."
                ),
            ),
        ],
        question="At what distance does the light tax exceed 10× the media latency?",
        scenario=Scenario(
            config=POWERMAX_4.model_copy(update={"srdf": "sync", "distance_km": 800}),
            workload=OLTP, duration_h=48,
        ),
    ),
    GuidedScenario(
        id="async-rpo",
        title="Async RPO under a write burst",
        narration=[
            L(
                novice=(
                    "The faraway copy is now updated in the background "
                    "— writes acknowledge locally and replicate when "
                    "the link allows. The cost is honesty about loss: "
                    "the RPO gauge shows how many seconds of recent "
                    "data would vanish if the site died right now. "
                    "Watch a six-hour write burst outrun the "
                    "replication link: the backlog grows, the RPO "
                    "climbs, and it takes hours after the burst for "
                    "the gauge to fall back to near zero."
                ),
                standard=(
                    "Async SRDF: RPO = backlog ÷ link rate. At hour 12 "
                    "a ×5 write burst outruns the 2 GB/s link for six "
                    "hours; the backlog integrates the excess and the "
                    "RPO gauge climbs, then drains after the burst. "
                    "Sync mode's distance tax bought zero RPO; async "
                    "buys back latency and pays in this gauge. There "
                    "is no third option — only this trade at different "
                    "prices."
                ),
                expert=(
                    "RPO = ∫max(0, W−link)/link. Burst ×5 for 6 h → "
                    "climb, then drain. Sync vs async is one trade, "
                    "priced two ways."
                ),
            ),
        ],
        question="What peak RPO did the burst buy, and how long did the drain take?",
        scenario=Scenario(
            config=POWERMAX_4.model_copy(update={"srdf": "async"}),
            workload=OLTP.model_copy(update={"read_pct": 40, "iops_demand_k": 150}),
            duration_h=72,
            events=[SimEvent(at_h=12, action="write-burst", value=5)],
        ),
    ),
    GuidedScenario(
        id="scale-out-rebuild",
        title="Scale-up vs scale-out rebuild",
        narration=[
            L(
                novice=(
                    "A fifteen-terabyte drive dies at hour 6 in a "
                    "twenty-node cluster. Until its data is recreated "
                    "somewhere else, the system has one less layer of "
                    "protection than it was built with. Here the other "
                    "nineteen nodes each rebuild a small slice at the "
                    "same time, so the repair takes about 27 minutes. "
                    "One step of this sim is a whole hour, so both "
                    "lines in the event log carry the same stamp, h+6. "
                    "The real length is written inside the second "
                    "line: \"Rebuild complete after 0.45 h\". The "
                    "rebuild row under Instruments keeps that figure "
                    "too. Now pick the PowerStore preset in the Build "
                    "panel. The same failure replays at hour 6, but "
                    "one controller pair does all the work, and the "
                    "log reports hours. Reset brings the cluster back. "
                    "A bigger cluster would be faster "
                    "still. Growth making repair faster is the deepest "
                    "argument for scale-out."
                ),
                standard=(
                    "A 15.36 TB drive fails at hour 6 in a 20-node "
                    "PowerScale. The engine rebuilds at the per-node "
                    "contribution × the 19 peer nodes (the node that "
                    "owns the dead drive is left out of the count; it "
                    "is the one being repaired) ≈ 9.5 GB/s, so the "
                    "rebuild lands in about 27 minutes. That is "
                    "shorter than the one-hour tick: the rebuild row "
                    "never shows a percentage and no rebuild band is "
                    "drawn on the timeline. Read the duration from "
                    "the log line \"Rebuild complete after 0.45 h\" "
                    "or from the rebuild row, which keeps the last "
                    "rebuild's length. The identical event on the "
                    "PowerStore preset runs at the controller's fixed "
                    "1.2 GB/s ≈ 3.6 h, visible as a yellow band from "
                    "h+6 to h+9. With protection that survives two "
                    "failures, one dead drive does not raise the red "
                    "EXPOSURE WINDOW flag on either platform; the "
                    "rebuild time is how long a second and third "
                    "failure would have to race. Scale-out shrinks it "
                    "with every node added. Rates are illustrative."
                ),
                expert=(
                    "Drive loss, so rate = 0.5 GB/s × 19 peers (owner "
                    "excluded) ≈ 9.5 vs 1.2 fixed → 0.45 h vs 3.6 h. "
                    "Sub-tick on scale-out: read the completion log "
                    "line or the rebuild row's last-rebuild figure. "
                    "EC 8+2 and RAID 6 both survive 2, so one failure "
                    "never lights the exposure flag; rebuild time is "
                    "the race clock."
                ),
            ),
        ],
        question=L(
            novice=(
                "Read the \"Rebuild complete after\" line in the event "
                "log, or the rebuild row under Instruments, which "
                "keeps the same figure. For how long was the data "
                "short of full protection here, and for how long on "
                "the PowerStore preset?"
            ),
            standard=(
                "From the two \"Rebuild complete after\" log lines, how "
                "long did the rebuild take here versus on the PowerStore "
                "preset?"
            ),
            expert="Rebuild time here vs the PowerStore preset, and the ratio?",
        ),
        scenario=Scenario(
            config=POWERSCALE_20, workload=ANALYTICS, duration_h=24,
            events=[SimEvent(at_h=6, action="fail-drive")],
        ),
    ),
    GuidedScenario(
        id="network-is-the-array",
        title="The network IS the array",
        narration=[
            L(
                novice=(
                    "Twenty fast servers full of fast drives — "
                    "connected, in this run, by modest 10-gigabit "
                    "network cards. Watch the ceiling: the pool "
                    "delivers a fraction of what its drives could, "
                    "because every byte must cross the network and "
                    "the network is full. Re-run with the 100-gigabit "
                    "preset and the same drives go seven times "
                    "faster. In software-defined storage, the network "
                    "card is the component that decides what you "
                    "bought."
                ),
                standard=(
                    "PowerFlex at 10 GbE: aggregate = min(node "
                    "ceilings ≈ 3000k, NIC term ≈ 1500k at 8K after "
                    "the mirror-write share) — network-bound, and the "
                    "fabric block on the map saturates first. The "
                    "100 GbE preset moves the min() back to the "
                    "nodes. The validation panel says it before the "
                    "run does: buy bandwidth before drives."
                ),
                expert=(
                    "cap = min(Σnode, ΣNIC/2/blk): 10G binds at ~½ "
                    "node ceiling; 100G frees it. The NIC is the "
                    "array."
                ),
            ),
        ],
        question="Where did the ceiling move when the NICs went from 10 to 100 GbE?",
        scenario=Scenario(
            config=POWERFLEX_20.model_copy(update={"nic_gbps": 10}),
            workload=OLTP.model_copy(update={"iops_demand_k": 2500}),
            duration_h=48,
        ),
    ),
    GuidedScenario(
        id="immutable-bucket",
        title="The immutable bucket",
        narration=[
            L(
                novice=(
                    "Twice during this run, something tries to delete "
                    "the archive — once politely, once at the worst "
                    "moment. The bucket refuses both times: it is "
                    "write-once storage, locked by policy that even "
                    "an administrator cannot lift early. The event "
                    "log records the bounces; the capacity line "
                    "doesn't flinch. This is the property backup "
                    "vaults are built on, and the resilience "
                    "simulator (PhysicsResilience) picks the story up "
                    "from here."
                ),
                standard=(
                    "ObjectScale with object lock: attempt-delete "
                    "events at hours 12 and 30 bounce with WORM log "
                    "lines and used capacity unchanged — the negative "
                    "result is the demonstration. Note the object "
                    "personality around it: ms-class latency floor "
                    "nobody minds, HDD-dense EC 16+4, and the "
                    "small-object toggle available to show the "
                    "metadata tax. The vault half of this story is "
                    "PhysicsResilience's."
                ),
                expert=(
                    "WORM: deletes bounce, capacity flat, log tells "
                    "it. 16+4 on HDD, ms floor by design. The vault "
                    "substrate."
                ),
            ),
        ],
        question="What does the log show at hours 12 and 30, and what does the used-capacity line show?",
        scenario=Scenario(
            config=OBJECTSCALE_12, workload=BACKUP, duration_h=48,
            events=[
                SimEvent(at_h=12, action="attempt-delete"),
                SimEvent(at_h=30, action="attempt-delete"),
            ],
        ),
    ),
    GuidedScenario(
        id="right-size-the-mix",
        title="Right-size the mix",
        narration=[
            L(
                novice=(
                    "One rack of storage servers feeds a training "
                    "cluster, and you decide how many servers play "
                    "which role. In this starting split, the "
                    "fast-feed pool is too small: watch the "
                    "GPU-idle gauge — the percentage of time the "
                    "expensive computers wait for data — sit "
                    "stubbornly above zero, and spike when the "
                    "periodic checkpoint bursts land. Repartition in "
                    "the build panel until the gauge sleeps. That "
                    "gauge is the only score that counts here."
                ),
                standard=(
                    "The Exascale meta-sim with a deliberately "
                    "lopsided partition (8 Lightning nodes carrying "
                    "60% of an AI-read-heavy profile): the Lightning "
                    "pool runs past saturation, GPU-idle-due-to-data "
                    "sits above zero, and the 6-hourly checkpoint "
                    "stampedes (writes ×6) spike it. Rebalance toward "
                    "the preset's 16/6/6/4 and the gauge falls to "
                    "~0 — the compute app's data-feed slider, solved "
                    "from the supply side. Build last, the spec says: "
                    "this is why."
                ),
                expert=(
                    "Lopsided partition → Lightning ρ>1 → GPU idle >0, "
                    "checkpoint spikes ×6. Repartition to 16/6/6/4 → "
                    "idle ≈ 0. The capstone dial."
                ),
            ),
        ],
        question="Which pool saturates, and what partition puts the GPU-idle gauge to sleep?",
        scenario=Scenario(
            config=EXASCALE_32.model_copy(update={
                "lightning_units": 8, "file_units": 10,
                "object_units": 10, "block_units": 4,
            }),
            workload=AI_READ, duration_h=48,
        ),
    ),
    GuidedScenario(
        id="same-load-fuller-array",
        title="Same load, fuller array",
        narration=[
            L(
                novice=(
                    "Nothing about the workload changes in this run. The "
                    "same database asks for the same 480 thousand reads "
                    "and writes every second from start to finish. The "
                    "only thing that changes is how full the flash is: "
                    "data arrives at 56 TB a day and the array fills up. "
                    "Flash cannot overwrite in place. It writes new data "
                    "somewhere empty and later tidies up, copying the "
                    "pages that are still wanted out of a block before "
                    "erasing it. The fuller the flash, the more of each "
                    "block is still wanted, so the more copying every "
                    "write causes. Watch the write amplification gauge "
                    "climb and the utilization gauge follow it, with no "
                    "extra demand at all. This is a simple model of one "
                    "idea, not a measurement of any product."
                ),
                standard=(
                    "A constant 480k IOPS at 70/30 read/write on a "
                    "two-appliance array while 56 TB/day of ingest fills "
                    "it. The flash model is on: the live fraction of "
                    "flash α sets write amplification, WA = 1/(1 − x) "
                    "with x = e^(−(1 − x)/α), and each write costs "
                    "WA/WA₅₀ of what it cost at 50% used. Utilization "
                    "is 57% empty, 60% half full, 68% at 73% used and "
                    "past 99% at 95% used. The demand line never moves; "
                    "the ceiling comes down to meet it. The years-to-"
                    "rated-wear read-out falls in the same ratio. One "
                    "log layer, uniform overwrites, oldest-first "
                    "cleaning: a mental model, not any array's measured "
                    "behaviour."
                ),
                expert=(
                    "Constant 480k at 70/30, fill by ingest. FIFO-cleaned "
                    "log: WA(α) from x = e^(−(1−x)/α); write cost WA/WA₅₀ "
                    "in the harmonic mix. ρ 0.57 → 0.60 → 1.0 at 0/50/95% "
                    "used. Wear scales with WA. Illustrative."
                ),
            ),
        ],
        question="At what fill does utilization pass 80%, and which capacity alert has fired by then?",
        scenario=Scenario(
            config=POWERSTORE_2,
            workload=OLTP.model_copy(update={"iops_demand_k": 480, "ingest_tb_day": 56}),
            duration_h=336,
            flash=FlashSettings(),
        ),
    ),
    GuidedScenario(
        id="fewer-bigger-drives",
        title="Fewer, bigger drives",
        narration=[
            L(
                novice=(
                    "This is a PowerStore 3200Q, an all-flash array built on "
                    "QLC drives, which store four bits in every flash cell. "
                    "Its front holds 25 drives of 30.72 TB each. At hour 24 "
                    "one drive fails, and the array rebuilds the missing "
                    "data onto spare space: watch the rebuild take about "
                    "7.1 hours, with latency raised the whole time. Now "
                    "press Compare: the other preset holds exactly the same "
                    "raw capacity on 50 drives of half the size, and its "
                    "rebuild takes about 3.6 hours. Half the drives means "
                    "each one carries twice the data, so losing one costs "
                    "twice the time. The wear readout tells the other half "
                    "of the story. QLC flash survives fewer rewrites than "
                    "older flash, and Dell's 5:1 data reduction means the "
                    "flash only writes a fifth of what the computers send. "
                    "Set the reduction to 1 and watch the years of rated "
                    "life fall to a fifth."
                ),
                standard=(
                    "A PowerStore 3200Q with 25 × 30.72 TB QLC NVMe drives "
                    "(768 TB raw) runs a 250k IOPS, 60/40 mix at Dell's 5:1 "
                    "reduction. A drive fails at hour 24 and rebuilds "
                    "drive_tb × 1000 GB at the controller's estimated "
                    "1.2 GB/s: 7.1 h here, 3.6 h on the compare preset's "
                    "50 × 15.36 TB, the same raw capacity. The ratio is "
                    "exactly the drive-size ratio; the hours are estimates. "
                    "Steady latency is the same on both, which is Dell's "
                    "'same NVMe performance' claim, and this twin's "
                    "per-appliance ceiling hides any per-drive limit. Wear: "
                    "flash writes are host × protection × WA ÷ reduction, "
                    "so 5:1 leaves a fifth of the 1:1 wear against QLC's "
                    "smaller cycle budget. That budget is an estimate from "
                    "another maker's drive; Dell publishes none."
                ),
                expert=(
                    "3200Q, 25 × 30.72 TB QLC, RAID 6, 250k @ 60/40, DRR 5. "
                    "fail-drive @24 h: T = 30,720 GB / 1.2 GB/s ≈ 7.1 h vs "
                    "3.6 h at 50 × 15.36 TB (ratio 2, rate est.). Flash "
                    "TB/day = host·m·WA/r; r 5→1 multiplies wear by 5. "
                    "QLC P/E 1,710 is a proxy."
                ),
            ),
        ],
        question="How long does each preset's rebuild take, and what happens to the years-to-rated-wear readout at 1:1 reduction?",
        scenario=Scenario(
            config=POWERSTORE_3200Q_25X30,
            workload=Workload(iops_demand_k=250, block_kb=16, read_pct=60,
                              sequential_pct=10, working_set_fit_pct=70,
                              ingest_tb_day=4, reduction_ratio=5),
            duration_h=72,
            events=[SimEvent(at_h=24, action="fail-drive")],
            flash=FlashSettings(),
        ),
    ),
    GuidedScenario(
        id="one-thread-commit-log",
        title="One thread, one commit log",
        narration=[
            L(
                novice=(
                    "A database writes every change to a log and waits until "
                    "the array says it is safe before writing the next one. "
                    "So there is only ever one request in flight, and the "
                    "database gets as many commits per second as one second "
                    "divided by the wait for each. Here the second array is "
                    "100 km away and each write waits for it: about 1.06 "
                    "milliseconds, so about 940 commits a second, on an array "
                    "that could do millions. Set the distance to 0 and it is "
                    "about 15,300. At hour 24 the database is allowed 64 "
                    "requests in flight at once and gets about 64 times the "
                    "work. At hour 48 the array is made twice as big, and "
                    "nothing happens: the array was not what the database "
                    "was waiting for."
                ),
                standard=(
                    "A closed-loop workload, all writes, on PowerMax with "
                    "sync SRDF at 100 km. Demand is not a dial here: "
                    "throughput solves X = N / R(X), with R the engine's own "
                    "latency. At N = 1, R is 0.065 ms of service plus 1.0 ms "
                    "of round trip, so X is about 940 a second (about 15,300 "
                    "at 0 km). Hour 24 sets N = 64 and X rises about 64 "
                    "times at the same latency. Hour 48 adds four node "
                    "pairs, doubling the ceiling, and X does not move. Only "
                    "N, or the latency, moves it. The model charges one "
                    "fibre round trip per write, which is an assumption, and "
                    "the 0.005 ms/km and service times are the app's own."
                ),
                expert=(
                    "N = 1, 100% write, SRDF/S 100 km: X = 1/(0.065 + 1.0 ms) "
                    "≈ 940/s. N = 64 @24 h scales X ×64; units 4 → 8 @48 h "
                    "is a no-op (ρ < 2%). One round trip per write assumed."
                ),
            ),
        ],
        question=(
            "Which of the two changes, 64 requests in flight or twice the "
            "array, moved the commit rate, and why?"
        ),
        scenario=Scenario(
            config=POWERMAX_4.model_copy(update={"srdf": "sync", "distance_km": 100}),
            workload=COMMIT_LOG,
            duration_h=72,
            events=[
                SimEvent(at_h=24, action="set-workload",
                         workload=COMMIT_LOG.model_copy(update={"outstanding": 64})),
                SimEvent(at_h=48, action="add-nodes", value=4),
            ],
        ),
    ),
]

# --- Explain-mode entries --------------------------------------------------

EXPLAINS = [
    Explain(
        id="queueing",
        title="The queueing knee",
        equation="latency = service_time × 1 / (1 − ρ),  ρ = demand / capacity",
        inputs=["demand", "capacity", "utilization ρ", "latency", "p99"],
        explanation=L(
            novice=(
                "Response time has two parts: the work itself, and the "
                "waiting in line. The line is the interesting part — "
                "nearly empty until the system approaches full, then "
                "growing without bound. Halve the load on a struggling "
                "system and it usually becomes instant; that is the "
                "knee working in reverse. The band under the map draws "
                "that line: the dot is this hour, and the curve is "
                "every other load the same machine could be asked for."
            ),
            standard=(
                "The M/M/1-shaped multiplier 1/(1−ρ) on the "
                "cache-weighted service time: ×2 at ρ=0.5, ×10 at "
                "ρ=0.9, clamped at 0.98 to keep the sim finite. The "
                "same curve prices the fabric app's links — spec 03 "
                "points at this equation deliberately. Every product "
                "here changes only the denominator. The band under the "
                "map draws this curve for the current ceiling, with "
                "this hour's demand and latency as the dot on it."
            ),
            expert=(
                "service/(1−min(ρ,0.98)); p99 ≈ ×3. Products move "
                "capacity; the curve is universal (see PhysicsFabric's "
                "links). Drawn under the map; the dot is (demand, mean)."
            ),
        ),
    ),
    Explain(
        id="closed-loop",
        title="Requests in flight set the throughput",
        equation="N = X × R(X),  so X = N / R(X);  with nothing added, X = N·C / (C·s + N)",
        inputs=["outstanding N", "latency R", "throughput X", "ceiling C"],
        explanation=L(
            novice=(
                "Many programs send a request, wait for the answer, and only "
                "then send the next. If each answer takes one millisecond, "
                "such a program gets a thousand answers a second, however "
                "large the array is. To get more it has to keep more "
                "requests waiting at once, or each wait has to get shorter. "
                "This is Little's law: the number in flight equals the rate "
                "times the time each one takes. Distance makes each wait "
                "longer, so a copy in another city slows a program like "
                "this even when the array is almost idle. The model counts "
                "one trip there and back for each write; a real link can "
                "need two."
            ),
            standard=(
                "Little's law, N = X·R. A closed-loop application holds N "
                "requests outstanding, so throughput is the root of "
                "X = N / R(X) with R this app's own latency curve, not "
                "clamped, so X stays below the ceiling C. While N is small "
                "against C × service, X is N over the idle latency and array "
                "IOPS are irrelevant; as N grows X approaches C and latency "
                "grows as N / C. Sync replication adds its round trip to R. "
                "The model charges one round trip per write. That is an "
                "assumption: a plain Fibre Channel SCSI write takes two, one "
                "for transfer-ready and one for data and status, and Dell's "
                "SiRT feature removes the first on SRDF/S. Whether a current "
                "PowerMax does so by default was not confirmed."
            ),
            expert=(
                "X = N/R(X); M/M/1 with no added delay gives NC/(Cs + N), "
                "else bisection. R unclamped. SRDF/S charged at 1 RTT per "
                "write (assumes SiRT-like single round trip; plain FC SCSI "
                "is 2)."
            ),
        ),
    ),
    Explain(
        id="capacity",
        title="Capacity arithmetic",
        equation="usable = raw × (1 − protection);  effective = usable × reduction",
        inputs=["raw TB", "protection", "usable TB", "reduction ratio", "effective TB"],
        explanation=L(
            novice=(
                "Three numbers get called 'capacity'. Raw is the sum "
                "of the drives. Usable subtracts the redundancy that "
                "survives failures. Effective multiplies by how well "
                "your data squeezes — a hopeful number, workload-"
                "dependent, and the one on the brochure. Buy usable; "
                "hope for effective."
            ),
            standard=(
                "Raw → usable via the protection scheme's arithmetic "
                "(mirror 50%, RAID 6 25%, EC 8+2 20%) → effective via "
                "the reduction ratio, which is a property of the data, "
                "not the array (the workload presets carry honest "
                "ones: OLTP 3:1, media 1.2:1). Used fills at "
                "ingest/reduction plus the snapshot term, and the "
                "80/90/95 ladder fires on usable — the number that "
                "cannot be negotiated with."
            ),
            expert=(
                "raw·(1−ovh)·DRR; DRR is the workload's property. "
                "Alerts ladder on usable. Snapshots compound with "
                "change rate."
            ),
        ),
    ),
    Explain(
        id="rebuild",
        title="Rebuild time & the exposure window",
        equation="hours = drive_TB × 1000 / (rate_GB/s × 3600);  rate ∝ survivors (scale-out)",
        inputs=["drive size", "rebuild rate", "survivors", "hours", "exposure"],
        explanation=L(
            novice=(
                "After a drive dies, the system is racing: it must "
                "recreate that drive's data before a second failure "
                "lands. A traditional array rebuilds through one "
                "controller — hours, growing with every drive-size "
                "generation. A cluster rebuilds everywhere at once, "
                "so bigger clusters finish faster. The time spent "
                "racing is the exposure window, and it is the number "
                "that should keep planners honest."
            ),
            standard=(
                "Controller arrays rebuild at a fixed ~1.2 GB/s "
                "budget (host I/O competing, the ×1.6 latency "
                "penalty); scale-out rebuilds at per-node rate × "
                "survivors — PowerScale ~0.5 GB/s/node, PowerFlex "
                "~2 GB/s/node (both illustrative), which is how a "
                "rebuild lands in minutes. The exposure flag marks when failures-in-"
                "window equal what the protection survives: that "
                "duration, not IOPS, is the resilience spec."
            ),
            expert=(
                "Fixed-budget vs ∝survivors; PFlex ~4× NAS/node. "
                "Exposure = window at survives-limit. Drive growth "
                "made R5 obsolete; this is the same clock."
            ),
        ),
    ),
    Explain(
        id="srdf",
        title="Replication: light and backlog",
        equation="sync: +d × 0.005 × 2 ms per write;  async: RPO = backlog / link",
        inputs=["distance", "write fraction", "latency tax", "backlog", "RPO"],
        explanation=L(
            novice=(
                "Keeping a second copy far away costs one of two "
                "currencies. Wait for the far copy on every write and "
                "you pay in speed — light needs a millisecond per "
                "hundred kilometers of round trip. Copy in the "
                "background and you pay in honesty: some seconds of "
                "recent work would be lost in a disaster, and the RPO "
                "gauge says how many. Pick a currency; there is no "
                "free one."
            ),
            standard=(
                "Sync: distance × 0.005 ms/km each way on the write "
                "fraction — fiber-optic light speed, this app's only "
                "non-estimate performance constant. Async: the "
                "backlog integrates writes minus link and RPO = "
                "backlog/link, growing under bursts and draining "
                "after. The two modes are one trade priced in "
                "latency or in loss; the distance slider and the "
                "write-burst event let you shop both."
            ),
            expert=(
                "c/1.5 ≈ 200 km/ms → 0.01 ms/km RT. RPO = ∫(W−L)/L. "
                "Latency or loss; geography sets the exchange rate."
            ),
        ),
    ),
    Explain(
        id="gpu-idle",
        title="GPU idle due to data",
        equation="idle % = 1 − delivered_reads / demanded_reads",
        inputs=["read demand", "pool capacity", "delivered", "GPU idle %"],
        explanation=L(
            novice=(
                "The Exascale scoreboard: what fraction of the time "
                "the training computers sit waiting because this "
                "rack couldn't feed them. Storage people watch IOPS; "
                "the people paying for GPUs watch this. When it is "
                "zero, the storage is invisible — which is the only "
                "compliment storage gets."
            ),
            standard=(
                "The supply-side view of PhysicsCompute's data-feed "
                "slider: undelivered read demand, as a percentage. "
                "Each partitioned pool serves its share; the "
                "Lightning pool carries the training feed, so its "
                "saturation shows up here first. The checkpoint "
                "stampede (writes ×6, every 6 h) tests whether the "
                "mix survives its own success."
            ),
            expert=(
                "1 − min(D,C)/D on the read stream, pool-shared. "
                "Compute app's feed slider, inverted. Lightning "
                "binds first; checkpoints stress-test the split."
            ),
        ),
    ),
    Explain(
        id="flash-wear",
        title="Flash write amplification",
        equation="WA = 1 / (1 − x),  x = e^(−(1 − x)/α);  ceiling = ceiling₅₀ / (reads + writes × WA / WA₅₀)",
        inputs=["used %", "over-provisioning", "live fraction α", "WA", "write cost", "ceiling", "wear"],
        explanation=L(
            novice=(
                "Flash cannot change data where it sits. A changed page "
                "is written somewhere empty and the old copy is marked "
                "stale. Empty space is recovered a whole block at a time, "
                "and before a block is erased every page in it that is "
                "still wanted has to be copied somewhere else first. So "
                "one write from the application becomes more than one "
                "write to the flash. That ratio is write amplification "
                "(WA). When the flash is half empty, a block is mostly "
                "stale by the time it is erased and little is copied. "
                "When the flash is nearly full, most of each block is "
                "still wanted and nearly all of it is copied. Every copy "
                "takes time the array could have spent on your writes, "
                "and every copy wears the flash. The curve here is a "
                "simple model with estimated inputs, not a measurement "
                "of any product."
            ),
            standard=(
                "One log-structured layer, cleaned oldest-first under "
                "uniform random overwrites. α is live data over physical "
                "flash, used % ÷ (1 + over-provisioning). A block still "
                "holds a fraction x of valid pages when the cleaner "
                "reaches it, where x = e^(−(1 − x)/α), and WA = 1/(1 − x). "
                "Write cost is taken relative to 50% used, so the ceiling "
                "is the reference ceiling over (reads + writes × WA/WA₅₀). "
                "Flash written per day is host writes × protection "
                "multiplier × WA ÷ reduction, and years to rated wear is "
                "rated cycles over cycles per year. Over-provisioning and "
                "rated cycles are estimates and vary widely by drive. Real "
                "arrays stack two log layers and separate hot from cold "
                "data; this is a mental model, not a product's behaviour."
            ),
            expert=(
                "FIFO-cleaned log, uniform overwrites: x = e^(−(1−x)/α), "
                "WA = 1/(1−x), α = used/(1+OP). Cost g = WA/WA₅₀ in the "
                "harmonic mix. Wear = host × m × WA / r over physical "
                "flash. One layer, no hot/cold split; OP and P/E are "
                "estimates."
            ),
        ),
    ),
    Explain(
        id="tail",
        title="The tail: p99 from the queue",
        equation=(
            "p99 = s + ln(100ρ) / θ  (constant service);  "
            "p99 = ln 100 × s/(1 − ρ)  (exponential);  θ = 2(1 − ρ) / (s(1 + c²))"
        ),
        inputs=["utilization ρ", "service time s", "variability c²", "mean", "p99"],
        explanation=L(
            novice=(
                "The average response time hides the slow requests. p99 "
                "is the time that 99 requests in 100 beat: the slowest "
                "one in a hundred is slower than this. Those are the "
                "requests that arrived when a line had already formed. "
                "As the array gets busier, a line forms more often and "
                "is longer when it does, so the slow requests get slower "
                "more quickly than the average does. How much more "
                "quickly depends on how even the work is: if every "
                "request takes the same time to serve, the gap between "
                "the slowest and the average widens a lot on the way to "
                "full; if service times already vary widely, the gap is "
                "large from the start and stays put. The evenness "
                "setting (c²) is an estimate, and the result is an "
                "approximation that reads a little high over most of "
                "the range."
            ),
            standard=(
                "The same single-server queue that gives the mean gives "
                "a tail. The mean wait is Pollaczek–Khinchine, "
                "s·ρ(1 + c²)/(2(1 − ρ)), where c² is the service time's "
                "variance over its mean squared; at c² = 1 the mean is "
                "s/(1 − ρ), the knee above. A request waits at all with "
                "probability ρ, and the wait is taken as exponential "
                "with the rate θ that makes that mean right. For "
                "exponential service (c² = 1) this is exact and p99 is "
                "ln 100 ≈ 4.6 times the mean at every load. For constant "
                "service (c² = 0) p99 over the mean climbs with load: "
                "about 3.3 at half busy, 4.3 at 90%. An SRDF round trip "
                "is waited for by writes only, so it enters as a mixture "
                "and not as a shift. c² is an estimate, 1 for every "
                "product until it is sourced. The exponential wait is an "
                "approximation: checked against the exact queue with "
                "constant service it reads high by 3% at 90% busy and "
                "13% at half busy, and reads low below about 5% busy. "
                "Real arrays have many servers in parallel, which this "
                "single-queue model overstates."
            ),
            expert=(
                "M/G/1: P–K mean wait, P(W > t) ≈ ρ·e^(−θt) with θ = "
                "ρ/E[W], S ~ Gamma(1/c², s·c²); p99 by bisection on the "
                "closed-form convolution. Exact at c² = 1 (ln 100 × "
                "mean). At c² = 0 high by ≤ 19%, low under ρ ≈ 0.05. "
                "SRDF hold is a write-only mixture. c² estimated."
            ),
        ),
    ),
    Explain(
        id="qlc",
        title="QLC flash and data reduction",
        equation="flash TB/day = host TB/day × m × WA / r; years = PE / (365 × cycles/day)",
        inputs=["host writes", "protection multiplier m", "write amplification WA",
                "data reduction r", "rated P/E cycles"],
        explanation=L(
            novice=(
                "QLC flash stores four bits in each memory cell instead of "
                "three. That packs more terabytes into each drive and costs "
                "less per terabyte, but each cell can be rewritten fewer "
                "times before it wears out. Two things help. First, data "
                "reduction: if the array shrinks data 5 to 1 before "
                "writing it, the flash writes only a fifth as much, so the "
                "same wear budget lasts five times longer. Second, bigger "
                "drives mean fewer drives, which has its own cost: when "
                "one fails, its rebuild has twice as much to copy. Dell "
                "publishes no wear rating for these drives, so the "
                "simulator borrows one from another maker's QLC drive."
            ),
            standard=(
                "Four bits per cell make QLC denser and cheaper per TB, "
                "with a smaller program/erase budget than TLC. The flash "
                "programs host writes × protection × write amplification "
                "÷ reduction, so Dell's 5:1 reduction leaves exactly a "
                "fifth of the 1:1 flash writes and five times the years "
                "to rated wear. The QLC budget here, 1,710 cycles, is an "
                "estimate: the Solidigm D5-P5430 30.72 TB rating (0.57 "
                "DWPD over 5 years) put through the same relation as the "
                "TLC figure, not a Dell number. Drive size sets the "
                "rebuild window, drive_tb × 1000 GB over the rebuild "
                "rate, so a 30.72 TB drive takes twice a 15.36 TB one."
            ),
            expert=(
                "QLC: 4 b/cell, lower PE (1,710 est., from P5430 0.57 "
                "DWPD×5 y at WA 1.81). Flash = host·m·WA/r ⇒ r=5 is 0.2× "
                "wear. Rebuild ∝ drive_tb."
            ),
        ),
    ),
]
