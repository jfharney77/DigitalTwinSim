"""Presets and the teaching layer — backend data.

Dataset presets, guided scenarios (scripted walkthroughs that set the
scenario and narrate what to watch), and Explain-mode entries (the
arithmetic behind each key readout, live-substituted in the UI). Teaching
prose carries reading levels 1/3/5 via the shared leveling mechanism.
"""

from __future__ import annotations

from .leveling import L
from .models import (
    Dataset,
    DatasetPreset,
    Explain,
    GuidedScenario,
    Scenario,
    Schedule,
    SimEvent,
)

# --- Dataset presets --------------------------------------------------------

BRANCH = Scenario(
    appliance="dd3410",
    dataset=Dataset(full_tb=8, daily_change_pct=1.0, entropy_pct=25),
    schedule=Schedule(retention_days=30),
    duration_days=60,
)

DATACENTER = Scenario(
    appliance="dd9910",
    dataset=Dataset(full_tb=200, daily_change_pct=2.0, entropy_pct=30),
    schedule=Schedule(retention_days=60),
    duration_days=120,
)

THIRTY_FULLS = Scenario(
    appliance="dd9910",
    dataset=Dataset(full_tb=50, daily_change_pct=1.0, entropy_pct=30),
    schedule=Schedule(retention_days=30),
    duration_days=30,
)

HIGH_CHURN_DB = Scenario(
    appliance="dd9910",
    dataset=Dataset(full_tb=100, daily_change_pct=8.0, entropy_pct=40),
    schedule=Schedule(retention_days=30),
    duration_days=90,
)

DATASET_PRESETS = [
    DatasetPreset(
        id="branch-office", name="Branch office",
        blurb="8 TB of file shares on the edge appliance — 1%/day change, "
              "30 generations. The quiet baseline.",
        appliance=BRANCH.appliance, dataset=BRANCH.dataset, schedule=BRANCH.schedule,
    ),
    DatasetPreset(
        id="datacenter", name="Datacenter estate",
        blurb="200 TB mixed estate on the DD9910 — 2%/day, 60 generations. "
              "Watch the ratio climb with retention.",
        appliance=DATACENTER.appliance, dataset=DATACENTER.dataset,
        schedule=DATACENTER.schedule,
    ),
    DatasetPreset(
        id="thirty-fulls", name="Thirty fulls",
        blurb="The classic demo: 50 TB backed up in full for 30 days — and "
              "it all fits in under 2× one backup's footprint.",
        appliance=THIRTY_FULLS.appliance, dataset=THIRTY_FULLS.dataset,
        schedule=THIRTY_FULLS.schedule,
    ),
    DatasetPreset(
        id="database-churn", name="High-churn database",
        blurb="100 TB of databases at 8%/day change — dedupe still works, "
              "but churn is the ratio's enemy. Compare with the file share.",
        appliance=HIGH_CHURN_DB.appliance, dataset=HIGH_CHURN_DB.dataset,
        schedule=HIGH_CHURN_DB.schedule,
    ),
]

# --- Guided scenarios --------------------------------------------------------

GUIDED_SCENARIOS = [
    GuidedScenario(
        id="thirty-fulls",
        title="Why 30 backups fit in 2×",
        narration=[
            L(
                novice=(
                    "Thirty nights in a row, the same 50 terabytes are "
                    "backed up in full. Naively that needs 1,500 terabytes "
                    "of disk. Watch the physical-capacity line instead: "
                    "after the first night, almost nothing gets added, "
                    "because almost nothing changed — the appliance "
                    "recognizes the pieces it already holds and just "
                    "points at them. By night thirty, all thirty backups "
                    "together occupy less than twice what the first one "
                    "did. Nobody configured that. It emerged from how "
                    "little the data changes day to day."
                ),
                standard=(
                    "Thirty daily fulls of 50 TB at 1%/day change. Logical "
                    "protected data climbs linearly to 1,500 TB; physical "
                    "creeps: first full ≈ 50/cf TB, then ~1% of that per "
                    "day. The final store is under 2× the first backup's "
                    "footprint, and the dedupe-ratio dial ends near 30× "
                    "for generational data — a number that emerged from "
                    "change rate × retention, configured nowhere."
                ),
                expert=(
                    "30 fulls, c = 1%: physical = (F/cf)·(1+29c) ≈ "
                    "1.29 F/cf < 2 F/cf. Ratio ≈ R·cf/(1+(R−1)c). Emergent, "
                    "linear in R for small c."
                ),
            ),
        ],
        question="How many terabytes did backup #30 actually add to the store?",
        scenario=THIRTY_FULLS,
    ),
    GuidedScenario(
        id="encrypted-source",
        title="The encrypted-source mistake",
        narration=[
            L(
                novice=(
                    "A well-meaning security team turns on encryption on "
                    "the servers — before backup — on day 30. Encrypted "
                    "data looks completely random, and it looks like "
                    "*different* random data every night, because the "
                    "encryption keys change per session. So the appliance "
                    "can never say 'seen this before.' Watch the physical "
                    "line: for a month it crawls, then it turns into a "
                    "ramp climbing a full dataset every night. The dedupe "
                    "ratio collapses toward 1, and a store sized for a "
                    "year of backups fills in weeks. Encrypt after "
                    "deduplication, not before."
                ),
                standard=(
                    "100 TB at 2%/day on the DD9910; on day 30 the source "
                    "enables host-side encryption. Fresh session keys mean "
                    "every backup is unique ciphertext: novelty jumps from "
                    "~2% to 100%, local compression dies too (cf → 1), and "
                    "the physical curve breaks from a crawl to +100 TB per "
                    "night. The capacity forecast that justified this "
                    "appliance is void from that day — the store fills "
                    "mid-simulation. This is why encryption belongs at the "
                    "target (or in DDOS itself), downstream of dedupe."
                ),
                expert=(
                    "Day 30: session-keyed ciphertext ⇒ novelty 1.0, cf 1.0. "
                    "dPhys/dt: c·F/cf → F. Ratio → retention-weighted 1:1; "
                    "store full ≈ day 30 + (usable − used)/F. Encrypt "
                    "downstream of dedupe."
                ),
            ),
        ],
        question="On what day does the store hit 100% — and how many months early is that versus the pre-encryption trend?",
        scenario=Scenario(
            appliance="dd9910",
            dataset=Dataset(full_tb=100, daily_change_pct=2.0, entropy_pct=30),
            schedule=Schedule(retention_days=30),
            duration_days=60,
            events=[SimEvent(at_day=30, action="enable-host-encryption")],
        ),
    ),
    GuidedScenario(
        id="entropy-alarm",
        title="Entropy as a smoke alarm",
        narration=[
            L(
                novice=(
                    "On day 40, ransomware starts quietly encrypting about "
                    "three percent of the files every day. Watch the entropy "
                    "instrument. It measures how random the data that "
                    "changed today looks. Ordinary edits look like "
                    "documents; ransomware's writes look like static. The "
                    "alarm fires within a day or two of the attack, and the "
                    "event log records the day. Now look at the small chart "
                    "under the capacity chart. It zooms in on the amber "
                    "stored-data line and draws a dashed line showing where "
                    "storage would have gone without the attack. The "
                    "simulator logs a capacity notice on the first day the "
                    "amber line climbs more than 20% above the dashed one, "
                    "and marks that day on the chart. Compare the two days. "
                    "One more thing to watch: when the attack stops on day "
                    "70, the daily new data drops to a tenth of normal. "
                    "That is not good news. By then 90% of the files are "
                    "scrambled and nobody can edit them, so only the last "
                    "10% still produces ordinary changes. This same physics, "
                    "read from the storage side, is one of the signals "
                    "Dell's Cyber Detect uses to find corrupted snapshots. "
                    "The alarm and the 20% rule are this simulator's "
                    "illustrations, not shipping Data Domain features."
                ),
                standard=(
                    "Ransomware begins at day 40, encrypting 3% of the "
                    "dataset per day. The stream-entropy instrument watches "
                    "what changed today: churn at baseline entropy plus "
                    "ciphertext at ~98%, and the blend crosses the alarm "
                    "threshold almost immediately. Capacity is slower. The "
                    "strip under the capacity chart plots physical on its "
                    "own axis against the pre-attack trend (a straight line "
                    "fitted to the 10 days before the event), and the log "
                    "records a capacity notice on the first day physical "
                    "runs more than 20% above it. That margin is this "
                    "simulator's estimate of an alert loose enough to ride "
                    "through a month-end batch. A tighter alert fires "
                    "sooner, and an alert on daily novel data would see the "
                    "jump on day 40 itself, but a busy day of honest churn "
                    "trips that one too. Entropy is the signal that says "
                    "the new data is ciphertext. After the halt on day 70, "
                    "daily novel data falls to a tenth of baseline and the "
                    "ratio recovers: the model stops churning encrypted "
                    "files, so only the clean 10% still changes. The estate "
                    "is not healthier; most of it has stopped being used. "
                    "The lesson pairs with the encrypted-source scenario: "
                    "the same entropy that ruins your dedupe ratio is the "
                    "earliest honest signal of an attack. Cyber Detect (see "
                    "the DellCyberDetect twin) reads content signals like it "
                    "from snapshots; this simulator reads it from the ingest "
                    "stream (an illustrative instrument, not a shipping Data "
                    "Domain alarm)."
                ),
                expert=(
                    "rw 3%/day from d40. Entropy of deltas: (c·e + r·98)/"
                    "(c+r) ≈ 71% at d40 ⇒ alarm in O(1) days. Capacity "
                    "notice = first day phys > 1.2 × (phys(d40) + slope₁₀·"
                    "(d − 40)); margin and window are estimates, shown on "
                    "the trend strip. Daily novel steps ×3.5 at d40, but "
                    "that is a volume signal, not a content one. Post-halt "
                    "churn = c·(1 − F)·full with F = 0.9: encrypted data "
                    "does not churn in this model. Same signal as Cyber "
                    "Detect, opposite endpoint."
                ),
            ),
        ],
        question="The event log records an entropy alarm and a capacity notice. How many days apart are they, and which would you rather be paged by?",
        scenario=Scenario(
            appliance="dd9910",
            dataset=Dataset(full_tb=100, daily_change_pct=2.0, entropy_pct=30),
            schedule=Schedule(retention_days=45),
            duration_days=90,
            events=[
                SimEvent(at_day=40, action="ransomware-start", value=3.0),
                SimEvent(at_day=70, action="ransomware-stop"),
            ],
        ),
    ),
    GuidedScenario(
        id="index-knee",
        title="The index is on disk, and the disk gets slower",
        narration=[
            L(
                novice=(
                    "The small branch-office appliance backs up 20 terabytes "
                    "that change 3% a day, and keeps sixty days of copies. "
                    "Watch the ingest time, not the capacity bar. To spot a "
                    "duplicate the appliance must look every piece up in a "
                    "catalog of fingerprints, and that catalog is far too big "
                    "for memory, so it lives on the disks. Two shortcuts in "
                    "memory keep most lookups off the disks. The first is a "
                    "compact summary that can say 'definitely new' without "
                    "looking. The second remembers the neighbours of a piece "
                    "it has just found, because backups repeat in the same "
                    "order. Both shortcuts wear out as the weeks pass. The "
                    "summary gets crowded as more pieces are stored, so it "
                    "is wrong more often. And yesterday's unchanged data is "
                    "now scattered across the days it was written on, so the "
                    "neighbours are no longer next to each other on disk. By "
                    "day 60 the same backup takes about three and a half "
                    "times as long as it did on day 2, and nobody added any "
                    "data or took away any memory. The drive counts and "
                    "memory sizes here are this simulator's estimates, not "
                    "Dell figures."
                ),
                standard=(
                    "A 20 TB, 3%/day dataset on the DD3410 with 60-day "
                    "retention. The full fingerprint index is on disk by "
                    "design; RAM holds a Bloom filter (the Summary Vector) "
                    "and a cache of container metadata. A novel chunk costs "
                    "a disk read only when the filter gives a false "
                    "positive. A duplicate costs two reads when it misses "
                    "the cache: one in the index, one to load its "
                    "container's fingerprints. Both get worse with time. "
                    "The cache misses more because today's unchanged data "
                    "sits in containers written on many different days, so "
                    "each container loaded serves fewer of today's chunks: "
                    "misses per duplicate chunk go from 0.0012 on day 2 to "
                    "0.0028 on day 60. The filter thins from 12.7 to 4.7 "
                    "bits per chunk as unique chunks accumulate, and its "
                    "false-positive rate climbs from 0.5% to 11%. The disk "
                    "ceiling falls from 4.0 to 1.2 GB/s and the nightly "
                    "ingest time grows from 1.4 to 4.8 hours. The drive "
                    "count, the RAM split and the region size are estimates; "
                    "the mechanism is the published one (Zhu, Li and "
                    "Patterson, FAST 2008)."
                ),
                expert=(
                    "L = ν·f + (1−ν)·2m; G_disk = Q·S/L with Q = 12 × 100 "
                    "IOPS. Day 2 → 60: m 0.0012 → 0.0028 (fragmentation, "
                    "n = 59), f 0.5% → 11% (b 12.7 → 4.7, k = 4). L 0.0025 "
                    "→ 0.0085, window 1.4 → 4.8 h, store 85% full. No "
                    "cleaning defragmentation: upper bound."
                ),
            ),
        ],
        question="How many times longer does the day-60 backup take than the day-2 one, and which of the two shortcuts lost more?",
        scenario=Scenario(
            appliance="dd3410",
            dataset=Dataset(full_tb=20, daily_change_pct=3.0, entropy_pct=30),
            schedule=Schedule(retention_days=60),
            duration_days=60,
        ),
    ),
    GuidedScenario(
        id="retention-dial",
        title="Retention is the ratio's engine",
        narration=[
            L(
                novice=(
                    "Ninety days of backups are kept instead of thirty. "
                    "Watch the dedupe ratio climb the whole time "
                    "generations accumulate: every extra night of history "
                    "adds a full backup's worth of *logical* protection "
                    "while adding only a day's small changes to the disk. "
                    "Then, on day 91, the oldest backup expires, the "
                    "cleaner wakes up for the first time, and everything "
                    "levels off. More history makes deduplication look "
                    "better — which is the opposite of how most storage "
                    "intuition works."
                ),
                standard=(
                    "50 TB at 1%/day with 90-generation retention, run for "
                    "180 days. The ratio rises for exactly 90 days — the "
                    "numerator (logical) gains a full 50 TB per night, the "
                    "denominator gains ~0.3 TB — then generation 1 expires, "
                    "GC reclaims its stranded chunks, and both curves "
                    "plateau. The steady-state ratio is roughly R·cf/"
                    "(1+(R−1)c): retention length is a *first-order* input "
                    "to the ratio, which is why quoted dedupe figures are "
                    "meaningless without the retention behind them."
                ),
                expert=(
                    "Ratio(t) = t·cf/(1+(t−1)c) until t = R, then flat; "
                    "GC begins at R+1. Quoted ratios embed R — 'we get "
                    "40×' means nothing without it."
                ),
            ),
        ],
        question="What is the ratio on day 30, day 90, and day 180 — and why does the middle number never improve again?",
        scenario=Scenario(
            appliance="dd9910",
            dataset=Dataset(full_tb=50, daily_change_pct=1.0, entropy_pct=30),
            schedule=Schedule(retention_days=90),
            duration_days=180,
        ),
    ),
    GuidedScenario(
        id="licence-bump",
        title="The licence fills before the disks do",
        narration=[
            L(
                novice=(
                    "This appliance, the DD6410, is sold in an unusual way. "
                    "The disks inside it could hold 40 terabytes, but the "
                    "customer has only paid to use 24 of them. The paid "
                    "amount is called the licence, and the appliance treats "
                    "it as full. Watch the capacity chart: it has two "
                    "lines, a red one for the licence and a grey one above "
                    "it for the disks that are really installed. The "
                    "stored data climbs toward the red line and a warning "
                    "appears on day 24. Left alone, backups would start "
                    "failing on day 34, with 16 terabytes of empty disk "
                    "still in the box. On day 26 the customer buys a "
                    "bigger licence. Nobody visits, nothing is plugged in, "
                    "and the red line jumps up to meet the grey one the "
                    "same day. The problem is gone, and it was solved with "
                    "a key, not a delivery. The capacity figures are "
                    "Dell's published ones; the dataset is invented."
                ),
                standard=(
                    "A DD6410 with ten 8 TB drives, which Dell's Table 3 "
                    "rates at 40 TBu, licensed for 24 TBu. Capacity on "
                    "this model is a licence sold in 4 TBu steps from a "
                    "12 TBu minimum, on top of disks installed in fixed "
                    "configurations. The store is full at the licence: 20 "
                    "TB at 3%/day crosses 85% of 24 TBu on day 24 and "
                    "would fill it on day 34. On day 26 the licence is "
                    "raised by 16 TBu. The denominator of the capacity "
                    "readout steps from 24 to 40, the store drops from 88% "
                    "to 54% full, and no hardware changed. The installed "
                    "ceiling did not move, so the next increase would need "
                    "disks. The licence step, minimum and tier capacities "
                    "are from Dell's DD6410 white paper; the dataset and "
                    "the days are this scenario's."
                ),
                expert=(
                    "DD6410, 10 × 8 TB (40 TBu), licence 24 TBu. 85% on "
                    "day 24; full day 34 without action. add-licence 16 on "
                    "day 26: 88% → 54%, ceiling unchanged at 40 TBu, "
                    "headroom now zero."
                ),
            ),
        ],
        question="How many days did the key buy, and how much more could a second key add?",
        scenario=Scenario(
            appliance="dd6410",
            dataset=Dataset(full_tb=20, daily_change_pct=3.0, entropy_pct=30),
            schedule=Schedule(retention_days=45),
            duration_days=60,
            events=[SimEvent(at_day=26, action="add-licence", value=16)],
            licensed_tbu=24,
            installed_tier=0,
        ),
    ),
    GuidedScenario(
        id="installed-ceiling",
        title="Past the licence, a shelf has to arrive",
        narration=[
            L(
                novice=(
                    "Here the DD6410 has twenty drives and the customer "
                    "has already paid for everything they can hold, 80 "
                    "terabytes. The red licence line and the grey "
                    "installed-disk line sit on top of each other, so "
                    "there is nothing left for a key to unlock. The data "
                    "grows a little every day. On day 49 the event log "
                    "prints a planning line: at this rate the disks run "
                    "out around day 70, and a new shelf of drives takes "
                    "about three weeks to arrive, so it has to be ordered "
                    "now. In this run the order goes in on day 60, eleven "
                    "days late. The store fills on day 70 and backups "
                    "fail until the shelf turns up on day 81. Even then "
                    "the appliance is still full, because new disks do "
                    "not raise the licence by themselves. A key bought "
                    "the same day does that. A full licence is fixed in "
                    "an afternoon; a full set of disks is fixed by a "
                    "lorry. The three-week delivery time is this "
                    "simulator's estimate."
                ),
                standard=(
                    "A DD6410 with 20 × 8 TB (80 TBu), fully licensed, "
                    "protecting 55 TB at 2%/day with 120-day retention. "
                    "Growth is 0.67 TB a day. On day 49 the projected "
                    "time to the installed ceiling drops under the shelf "
                    "lead time (21 days, an estimate) and the log says "
                    "so. The shelf is ordered on day 60 and arrives on "
                    "day 81; the store reaches 100% of the licence on day "
                    "70 and stays over it for eleven days. On arrival the "
                    "installed ceiling rises from 80 to 120 TBu (one "
                    "ES120 shelf of twelve drives) and the licence does "
                    "not: a second event raises it by 40 TBu. The extra "
                    "twelve drives also add random reads, so the ingest "
                    "time drops the same day."
                ),
                expert=(
                    "80 TBu tier, licence = ceiling. Slope 0.67 TB/day; "
                    "planning line day 49 (≤ 21 days to 80 TBu). add-shelf "
                    "day 60 (+21) → arrives 81; full day 70. Ceiling 80 → "
                    "120 on arrival, licence only on add-licence 40. Q "
                    "rises 20 → 32 drives."
                ),
            ),
        ],
        question="On what day should the shelf have been ordered, and how many days of failed backups did the delay cost?",
        scenario=Scenario(
            appliance="dd6410",
            dataset=Dataset(full_tb=55, daily_change_pct=2.0, entropy_pct=30),
            schedule=Schedule(retention_days=120),
            duration_days=120,
            events=[
                SimEvent(at_day=60, action="add-shelf", value=21),
                SimEvent(at_day=81, action="add-licence", value=40),
            ],
            licensed_tbu=80,
            installed_tier=1,
        ),
    ),
]

# --- Explain-mode entries -----------------------------------------------------

EXPLAINS = [
    Explain(
        id="dedupe-ratio",
        title="Dedupe ratio",
        equation="ratio = logical protected ÷ physical stored",
        inputs=["retained generations", "logical TB", "physical TB", "ratio"],
        explanation=L(
            novice=(
                "The headline number is just a division: all the data you "
                "are protecting (every kept backup counted at full size) "
                "divided by the disk actually used. Nothing sets it "
                "directly — it gets better when backups repeat unchanged "
                "data, and worse when data churns or arrives encrypted."
            ),
            standard=(
                "Logical is the sum of retained generations at full size; "
                "physical is the ledger of unique chunks plus metadata "
                "overhead. The ratio is their quotient and nothing else — "
                "it emerges from change rate, retention, and entropy, "
                "approximately R·cf/(1+(R−1)·c) at steady state."
            ),
            expert=(
                "ratio = Σ_gens logical / ledger phys ≈ R·cf/(1+(R−1)c). "
                "Emergent; quoting it without R and c is marketing."
            ),
        ),
    ),
    Explain(
        id="novelty",
        title="Today's novel data",
        equation="novel = churn/cf + encrypted-writes × 1.0",
        inputs=["change rate", "entropy", "novel TB", "physical TB"],
        explanation=L(
            novice=(
                "Each night, only the pieces the appliance has never seen "
                "get stored. Normally that is just what changed since "
                "yesterday, squeezed smaller by compression. Encrypted "
                "writes are the exception: they are always brand new to "
                "the appliance, and they refuse to compress."
            ),
            standard=(
                "The day's physical addition: changed clean data enters "
                "at 1/cf (it compresses), while ciphertext enters at full "
                "size (novel by construction, incompressible by "
                "definition). Host-side encryption makes the entire "
                "stream take the second path."
            ),
            expert=(
                "novel = c·(1−F)·full/cf + r·full. Session-keyed "
                "ciphertext ⇒ novel = full, cf = 1."
            ),
        ),
    ),
    Explain(
        id="compression",
        title="Local compression vs entropy",
        equation="cf = 1 + (cf_max − 1) × (1 − entropy/100)",
        inputs=["entropy", "compression factor", "novel TB"],
        explanation=L(
            novice=(
                "After deduplication, the appliance also compresses what "
                "it stores — like zipping a file. Orderly data (text, "
                "databases) shrinks well; random-looking data (already-"
                "compressed video, encrypted anything) barely shrinks at "
                "all. The entropy dial is exactly this randomness."
            ),
            standard=(
                "Novel chunks get lz-class local compression on top of "
                "dedupe. The factor runs from ~2× on low-entropy business "
                "data down to 1× at entropy 100 — ciphertext and "
                "pre-compressed media are already at maximum density."
            ),
            expert=(
                "cf ∈ [1, cf_max], linear in (1 − H). Ciphertext: H ≈ 98 "
                "⇒ cf ≈ 1. Dedupe and lz die of the same disease."
            ),
        ),
    ),
    Explain(
        id="index-pressure",
        title="Disk reads per chunk",
        equation="reads per chunk = novel share × f + duplicate share × 2 × m",
        inputs=["unique chunks", "Summary Vector bits per chunk",
                "cache misses per duplicate chunk", "disk reads per chunk",
                "disk ceiling GB/s"],
        explanation=L(
            novice=(
                "Every piece of every backup raises one question: has the "
                "appliance seen this before? The full catalog of "
                "fingerprints is on the disks, and a disk can answer only "
                "about a hundred questions a second, so the appliance "
                "works hard not to ask. A new piece is usually waved "
                "through by a compact summary kept in memory; only when "
                "the summary is wrong (the share written f) does it cost a "
                "disk read. A repeated piece is usually found in a small "
                "memory of recently loaded neighbours; when it is not (the "
                "share written m) it costs two reads. The summary is wrong "
                "more often as more pieces are stored. The neighbours miss "
                "more often as the data ages and scatters across the "
                "disks. Either one makes backups slower with no change in "
                "the amount of data."
            ),
            standard=(
                "The order of checks is the published one: segment cache, "
                "then Summary Vector, then the on-disk index. A novel "
                "chunk reaches disk only on a Bloom-filter false positive, "
                "f = (1 − e^(−k/b))^k for b bits per stored chunk and k = "
                "4 hashes. A duplicate that misses the cache costs an "
                "index read and a container-metadata read; m is misses "
                "per duplicate chunk, and it rises as the image "
                "fragments: a segment written k days ago still holds "
                "(1 − c)^k of what it held, so each container loaded "
                "serves fewer of today's chunks. The disk ceiling is "
                "random reads per second × chunk size ÷ reads per chunk."
            ),
            expert=(
                "L = ν·f(b,k) + (1−ν)·2·m_∞. m_∞ = Σ containers touched ÷ "
                "duplicate chunks over the log's segments; bounded by "
                "1/K ≤ m ≤ 1/s. G_disk = Q·S/L. SISL as published; no "
                "cleaning defrag, no SSD metadata tier."
            ),
        ),
    ),
    Explain(
        id="backup-window",
        title="Appliance ingest time",
        equation="ingest time = logical TB ÷ min(disk, write, CPU ceilings)",
        inputs=["logical TB", "disk ceiling", "write ceiling", "CPU ceiling",
                "window hours"],
        explanation=L(
            novice=(
                "How long the appliance spends taking in tonight's backup. "
                "Three things can hold it back, and the slowest one sets "
                "the pace. The disks can only answer so many fingerprint "
                "lookups a second. The disks can only write new data so "
                "fast, which matters when a lot of it is new. And the "
                "appliance has a top speed of its own, which is Dell's "
                "published figure. The readout names which of the three "
                "is in charge tonight. This is only the appliance's share "
                "of the night: the backup clients still have to read and "
                "fingerprint every file first, and this simulator does "
                "not model that time. The morning after encryption is "
                "turned on, everything is new, every piece has to be "
                "checked and written, and the ingest time grows from "
                "under an hour to many hours as the store fills."
            ),
            standard=(
                "Logical ingest is the lowest of three ceilings. Disk: "
                "the drives' random reads over the reads each chunk "
                "needs. Write: the drives' sequential rate over the "
                "physical bytes each logical byte adds, which is tiny on "
                "a quiet night and one for ciphertext. CPU: Dell's "
                "published maximum with DD Boost for the model. Ingest "
                "time is the night's logical size over that rate. It is "
                "the appliance-side share of the backup window only. DD "
                "Boost moves the read and fingerprint work to the "
                "clients; it does not delete it, and the source-read "
                "time is not modelled here."
            ),
            expert=(
                "t = L_TB ÷ min(Q·S/L, W ÷ (novel/logical), G_boost). "
                "Ciphertext: ν = 1, so t → max(f(b)/(Q·S), 1/W)·L_TB and "
                "f climbs as b falls. Appliance side only; client read + "
                "hash of all L bytes is unmodelled, so t is a lower "
                "bound on the real window."
            ),
        ),
    ),
    Explain(
        id="restore-time",
        title="Getting it all back (modelled)",
        equation="restore hours = logical TB ÷ min(container reads/s × "
                 "logical MB per read, DD Boost maximum)",
        inputs=["containers the backup is spread over", "MB per container read",
                "disk restore ceiling", "DD Boost maximum", "restore hours"],
        explanation=L(
            novice=(
                "A backup is only useful if you can get it back. To rebuild "
                "tonight's backup the appliance has to fetch every piece of "
                "it, and the pieces sit in boxes of about 4 MB that were "
                "written on many different days. A fresh full backup is "
                "packed in order, so one box hands back a lot. After weeks "
                "of changes the pieces are scattered, each box holds only a "
                "few that are still wanted, and the drives spend their time "
                "jumping between boxes. These hours are this simulator's "
                "own estimate, not Dell's. A real appliance reads ahead and "
                "tidies its boxes, which would help; it also has to share "
                "its drives, its network and the machine being restored, "
                "which would hurt. So the real figure can be higher or "
                "lower. Dell's own test of the all-flash box restored up to "
                "51 TB an hour, well under half of what this simulator "
                "allows that box."
            ),
            standard=(
                "A restore reads every chunk of the chosen backup. Each "
                "container it lives in is loaded once, at one seek plus a "
                "4 MiB transfer, on every data drive at once; the logical "
                "data one load returns is the chunk size over containers "
                "per chunk, and it shrinks as the image fragments across "
                "the log. The result is capped at Dell's DD Boost maximum, "
                "a backup figure reused here as the appliance's ceiling. "
                "Every restore figure is modelled. It leaves out "
                "read-ahead, restore caches and cleaning's copy-forward "
                "(which speed a real restore up) and stream count, "
                "network, client and RAID overhead (which slow it down), "
                "so it is not a bound in either direction. It differs "
                "widely from what Dell publishes for flash: a Dell and "
                "Commvault test of the DD9910F reports up to 51 TB/hr "
                "restoring, against the 130 TB/hr cap used here."
            ),
            expert=(
                "t = L ÷ min(D/(t_seek + C/W_r) × S/χ, G_boost), χ = "
                "containers per live chunk over all log segments, depth 0 "
                "at 1/K. Large restore cache, no prefetch or copy-forward, "
                "all spindles busy. Modelled; not a bound. DD9910F "
                "published: ≤ 51 TB/hr (Dell/Commvault), model cap 130."
            ),
        ),
    ),
]
