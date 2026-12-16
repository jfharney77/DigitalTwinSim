"""Presets and the teaching layer for the resilience simulator."""

from __future__ import annotations

from .leveling import L
from .models import (
    ConfigPreset,
    Explain,
    GuidedScenario,
    ResilienceConfig,
    Scenario,
    SimEvent,
    System,
)

# --- Config presets --------------------------------------------------------

VAULTED = ResilienceConfig(
    product="powerprotect", estate_tb=200, change_gb_day=500,
    backup_every_h=24, retention_copies=14, dedupe_ratio=10,
    vault=True, vault_sync_every_h=24, restore_gbps=1.0,
)
REPO_ONLY = VAULTED.model_copy(update={"vault": False})
DETECTING = ResilienceConfig(
    product="cyberdetect", estate_tb=200, change_gb_day=500,
    backup_every_h=24, retention_copies=30, vault=True,
    detection=True, sensitivity=6, restore_gbps=1.0,
)
BLIND = DETECTING.model_copy(update={"detection": False, "product": "powerprotect"})
MDR_247 = ResilienceConfig(
    product="mdr", estate_tb=100, detection=True, sensitivity=6,
    response="mdr", noise_alerts_day=40, vault=True,
)
INHOUSE = MDR_247.model_copy(update={"response": "inhouse"})
ZT = ResilienceConfig(
    product="fortzero", architecture="zerotrust", assets=100,
    grants_per_user=3, microseg_segments=5, review_cadence_days=30,
)
PERIMETER = ZT.model_copy(update={"architecture": "perimeter",
                                  "microseg_segments": 1})

# The estate split into five named systems (DCI-090). Sizes and costs are
# illustrative scenario inputs, chosen so the order visibly matters; they
# describe no real company. Every system needs identity back first.
ILLUSTRATIVE_SYSTEMS = [
    System(id="identity", name="Identity", tb=2, cost_per_h=5),
    System(id="erp", name="ERP", tb=20, cost_per_h=40, needs=["identity"]),
    System(id="email", name="Email", tb=30, cost_per_h=10, needs=["identity"]),
    System(id="files", name="File shares", tb=100, cost_per_h=4, needs=["identity"]),
    System(id="analytics", name="Analytics", tb=48, cost_per_h=1, needs=["identity"]),
]
ORDERED = ResilienceConfig(
    **VAULTED.model_dump(), systems=ILLUSTRATIVE_SYSTEMS,
    restore_order="as-planned",
)

CONFIG_PRESETS = [
    ConfigPreset(id="vaulted", compare_preset_id="repo-only", name="PowerProtect + vault", config=VAULTED,
                 blurb="Repository plus the air-gapped, locked copy."),
    ConfigPreset(id="repo-only", name="Repository only", config=REPO_ONLY,
                 blurb="Backups without isolation — the cautionary preset."),
    ConfigPreset(id="ordered", name="Restore in order", config=ORDERED,
                 blurb="The vaulted estate as five systems with illustrative sizes and costs, restored one at a time."),
    ConfigPreset(id="detecting", compare_preset_id="blind", name="Cyber Detect on", config=DETECTING,
                 blurb="Content analysis naming the last clean point."),
    ConfigPreset(id="blind", name="No detection", config=BLIND,
                 blurb="Restore-and-pray — the doubled-RTO branch."),
    ConfigPreset(id="mdr", compare_preset_id="inhouse", name="MDR 24/7", config=MDR_247,
                 blurb="Managed detection and response: an outside team on watch around the clock."),
    ConfigPreset(id="inhouse", name="In-house security team", config=INHOUSE,
                 blurb="Your own analysts: capable, office hours only, and behind a queue."),
    ConfigPreset(id="zerotrust", compare_preset_id="perimeter", name="Fort Zero · zero trust", config=ZT,
                 blurb="Blast radius = the grant list, divided by segments."),
    ConfigPreset(id="perimeter", name="Fort Zero · perimeter", config=PERIMETER,
                 blurb="Inside means trusted — the flood map."),
]

# --- Guided scenarios ------------------------------------------------------

GUIDED_SCENARIOS = [
    GuidedScenario(
        id="backups-arent-enough",
        title="Backups aren't enough",
        narration=[
            L(
                novice=(
                    "Two places hold backup copies here. The backup "
                    "repository sits on the same network as the "
                    "systems it protects. The vault sits behind a gap "
                    "that opens only briefly, once a day, to take in a "
                    "new copy. At hour 240 (day ten) corruption starts "
                    "spreading through production, and the repository "
                    "goes with it because production can reach it. In "
                    "Instruments, watch the row 'copies intact · repo "
                    "/ vault': the first number drops to 0 and the "
                    "second holds at 9. Copies pile up as the run "
                    "goes, one a day, so ten exist by hour 240. All ten "
                    "are in the vault, but only nine are good: the "
                    "tenth was taken in the hour the corruption "
                    "started, and the gap let it in without looking "
                    "at it. The vault takes whatever is newest, so "
                    "later damaged copies follow it in, one a day. "
                    "At h+290 the "
                    "restore is ordered, "
                    "and the log names the vault as the source. Then "
                    "run it a second time: under Architecture press "
                    "'Repository only' and play again. Same incident, "
                    "no vault, and the log at h+290 reads 'No backup "
                    "exists intact'. A backup only helps if the "
                    "incident cannot reach it, and only while good "
                    "copies are still kept."
                ),
                standard=(
                    "Run it twice. First with the vault: corruption "
                    "at 500 GB/h from h+240 marks every repository "
                    "copy corrupt in the first hour, because the "
                    "repository is reachable from production. The "
                    "copies already behind the operational air gap "
                    "stay intact; the row 'copies intact · repo / "
                    "vault' reads 0 / 9 when the restore is ordered "
                    "at h+290, and the log names the vault as the "
                    "source. Nine, not ten: ten daily copies exist "
                    "by hour 240 and the vault holds all ten, but the "
                    "one taken as the incident began crossed the gap "
                    "already corrupt. The gap does not inspect what "
                    "it takes in, so by h+290 the vault shelf shows 9 "
                    "intact and 3 corrupt. Left unnoticed past 14 "
                    "days of retention, it would hold no clean copy "
                    "at all. Recovery takes the hours the "
                    "Architecture panel quoted before the run. Now "
                    "press 'Repository only' under Architecture and "
                    "play again. With no vault, no intact copy exists "
                    "at h+290, the restore cannot start, and the RTO "
                    "row reads 'no intact copy'. The backup policy "
                    "did not change between the two runs — same "
                    "cadence, same retention. What changed is "
                    "whether any clean copy sits somewhere "
                    "production cannot reach."
                ),
                expert=(
                    "Repo copies → 0 intact at onset; the row reads "
                    "0 / 9 at h+290, with 3 corrupt copies synced in "
                    "behind the 9. Vault restore at the quoted "
                    "RTO. Repository-only rerun: the vault side of "
                    "that row is 0 throughout, so nothing to "
                    "restore. Same policy, different reach."
                ),
            ),
        ],
        question="How many intact copies existed on each side of the gap when the restore began?",
        scenario=Scenario(
            config=VAULTED, duration_h=720,
            events=[
                SimEvent(at_h=240, action="incident", value=500),
                SimEvent(at_h=280, action="contain"),
                SimEvent(at_h=290, action="attempt-restore"),
            ],
        ),
    ),
    GuidedScenario(
        id="rto-surprise",
        title="The RTO surprise",
        narration=[
            L(
                novice=(
                    "The restore works perfectly. It also takes more "
                    "than two days. RTO means recovery time "
                    "objective: the hours from ordering the restore "
                    "to having the systems back. It has two parts, "
                    "and Instruments shows them as two rows. 'RTO · "
                    "deciding' is the 6 hours people spend choosing "
                    "a copy and checking it is safe. 'RTO · moving "
                    "data' is plain division: 200 TB is 200,000 GB, and "
                    "200,000 GB ÷ 1 GB/s ÷ 3,600 seconds per hour ≈ "
                    "56 hours. 6 + 56 ≈ 62 hours. The restore is "
                    "ordered at h+120; the 'restore progress' row "
                    "reads 'deciding' for six hours, then counts "
                    "bytes. "
                    "The incident began at h+100, so the row 'down "
                    "since onset' ends at 82 hours, longer than the "
                    "RTO. When the run finishes, find the 'Restore "
                    "pipe' slider under Architecture, drag it to 4 "
                    "GB/s, and play again."
                ),
                standard=(
                    "The RTO has two terms and Instruments shows "
                    "them as separate rows: 6 h deciding and "
                    "validating + 200 TB ÷ 1 GB/s ≈ 55.6 h moving "
                    "data ≈ 61.6 h, which the hourly tick rounds to "
                    "62. The Architecture panel stated the sum "
                    "before the run, and the log repeats it when the "
                    "restore is ordered at h+120. The RTO clock "
                    "starts at that order. The outage started at "
                    "h+100, so 'down since onset' ends at 82 h. "
                    "Bandwidth divides the larger term and leaves "
                    "the 6 h alone. Drag 'Restore pipe' to 4 GB/s "
                    "and rerun to see how much of the 62 h a bigger "
                    "pipe can reach."
                ),
                expert=(
                    "RTO = 6 h + 200 TB ÷ 1 GB/s ≈ 61.6 h from the "
                    "restore order; 82 h from onset. The pipe scales "
                    "one term only. Rerun at 4 GB/s."
                ),
            ),
        ],
        question=(
            "What fraction of the RTO was decision time, and how many "
            "hours does dragging Restore pipe to 4 GB/s save?"
        ),
        scenario=Scenario(
            config=VAULTED, duration_h=480,
            events=[
                SimEvent(at_h=100, action="incident", value=500),
                SimEvent(at_h=110, action="contain"),
                SimEvent(at_h=120, action="attempt-restore"),
            ],
        ),
    ),
    GuidedScenario(
        id="ordered-recovery",
        title="Restore in order",
        narration=[
            L(
                novice=(
                    "This is the same restore as 'The RTO surprise': "
                    "200 TB through a 1 GB/s pipe, ordered at h+120, "
                    "finished about 62 hours later. The difference is "
                    "that the estate is now five named systems, and "
                    "the pipe brings them back one at a time. Each "
                    "system has a size and a cost for every hour it "
                    "is down. The costs are made-up inputs on a "
                    "relative scale, and you can change them under "
                    "Architecture. Identity, the sign-in system, goes "
                    "first because the other four need it. After "
                    "that the rule is: restore next whichever system "
                    "has the most cost per hour of pipe. ERP is small "
                    "and expensive to lose, so it lands 12.1 hours "
                    "after the order, and by then 75% of the hourly "
                    "cost is running again. Email follows at 20.4 "
                    "hours and brings it to 92%. The last system "
                    "still lands at 61.6 hours, so the RTO has not "
                    "moved. What moved is the bill: add up cost × "
                    "hours down for every system and this order "
                    "comes to 976, against 3,693 when everything "
                    "returns together at the end. Under Architecture, "
                    "change 'Restore order' to 'Largest first' or "
                    "'Shared pipe' and watch the recovery curve in "
                    "Instruments."
                ),
                standard=(
                    "The pipe and the 61.6 h are the ones from 'The "
                    "RTO surprise'. The estate is split into five "
                    "systems with a size, an hourly cost of being "
                    "down and a dependency on identity. The sizes "
                    "and costs are illustrative inputs, editable "
                    "under Architecture, on a relative scale. The "
                    "planned order is Smith's rule under precedence: "
                    "identity first, then the ready system with the "
                    "largest cost per hour of pipe. ERP is back 12.1 "
                    "h after the order with 75% of the hourly cost, "
                    "email at 20.4 h with 92%, file shares at 48.2 h "
                    "and analytics at 61.6 h, the same last hour as "
                    "the one-block restore. Weighted downtime, the "
                    "sum of cost × hours until back, is 976 "
                    "unit-hours against 3,693 for one block: about "
                    "a quarter. Largest first costs 3,240. Starting "
                    "every job at once, so the four share the pipe, "
                    "costs 1,848, nearly twice the planned order. "
                    "Change 'Restore order' under Architecture; the "
                    "recovery curve in Instruments keeps the "
                    "one-block step as a dashed ghost."
                ),
                expert=(
                    "Same pipe, same 61.6 h. Five systems, w/p order "
                    "after the identity root: Σ w·C = 976 unit-hours "
                    "vs 3,693 one block, 3,240 largest first, 1,848 "
                    "processor sharing. 75% of weight back at 12.1 "
                    "h. Weights are inputs."
                ),
            ),
        ],
        question=(
            "The last system lands at the same hour under every order, "
            "so what did restoring in the planned order change?"
        ),
        scenario=Scenario(
            config=ORDERED, duration_h=480,
            events=[
                SimEvent(at_h=100, action="incident", value=500),
                SimEvent(at_h=110, action="contain"),
                SimEvent(at_h=120, action="attempt-restore"),
            ],
        ),
    ),
    GuidedScenario(
        id="slow-burn",
        title="Slow burn",
        narration=[
            L(
                novice=(
                    "This corruption doesn't announce itself — it "
                    "creeps at twenty gigabytes an hour for two "
                    "weeks. With content-level detection, the "
                    "scanner notices within days and names the last "
                    "clean copy and the vault stops taking new "
                    "copies; the eventual restore works the first "
                    "time. Without it, the vault goes on taking in "
                    "damaged copies and nobody knows anything until "
                    "the newest one restores ruined, and "
                    "recovery starts over from an older copy at "
                    "double the time. Same incident, same backups — "
                    "the difference is entirely in knowing which "
                    "copy to trust."
                ),
                standard=(
                    "Low-and-slow at 20 GB/h: detection latency "
                    "doubles (the quiet signal), but sensitivity 6 "
                    "still fires within ~20 h, pins the clean point "
                    "and suspends the vault sync (this model's "
                    "choice), after one corrupt copy has crossed. "
                    "The blind rerun restores the newest (corrupt) "
                    "vault copy first and pays the failed-"
                    "restore penalty — RTO roughly doubles, the "
                    "branch the tests compare directly. Two weeks of "
                    "quiet corruption is also an RPO lesson: the "
                    "clean point is dated days before anyone acted."
                ),
                expert=(
                    "20 GB/h × 2 weeks; detect ≈ 20 h, clean point "
                    "named, sync halted. Blind: vault fills with bad "
                    "copies, corrupt-first restore, RTO ×~2 "
                    "(compared in tests). The date is old; that IS "
                    "the RPO."
                ),
            ),
        ],
        question="How much older is the named clean point than the detection moment — and what did blindness cost in RTO?",
        scenario=Scenario(
            config=DETECTING, duration_h=1080,
            events=[
                SimEvent(at_h=200, action="slow-incident", value=20),
                SimEvent(at_h=560, action="contain"),
                SimEvent(at_h=570, action="attempt-restore"),
            ],
        ),
    ),
    GuidedScenario(
        id="two-am",
        title="The 2 a.m. problem",
        narration=[
            L(
                novice=(
                    "The incident begins at two in the morning on a "
                    "Saturday — hour 122 of the simulated week. The "
                    "detector fires promptly; nobody is at a desk "
                    "until Monday at eight. Watch the blast-radius "
                    "counter integrate all weekend. Then rerun on "
                    "the MDR preset: the same detection, a 24/7 "
                    "clock, containment in minutes (the simulator's "
                    "assumption, not a published Dell figure). The service "
                    "isn't buying better detection; it is buying "
                    "the hours between an alert and a human."
                ),
                standard=(
                    "Incident at t=122 (Saturday 02:00; the engine's "
                    "week starts Monday 00:00). In-house: detection "
                    "fires, containment waits for Monday 08:00 plus "
                    "queue drain — blast radius = rate × ~135 h on this "
                    "run. "
                    "MDR: triage in 15 minutes (this model's estimate "
                    "— Dell publishes no figure), contained ~11 h after "
                    "onset (10 h of it detection), radius about an order "
                    "of magnitude smaller. Same estate, same detector; the "
                    "response clock is the entire difference, and "
                    "the tests pin the ordering."
                ),
                expert=(
                    "t=122 = Sat 02:00. In-house TTC ≈ 135 h; MDR ≈ "
                    "11 h (10 h detection + 0.25 h triage, a model "
                    "estimate, on a 1 h tick). Radius ∝ TTC. The "
                    "clock is the product."
                ),
            ),
        ],
        question="What was the time-to-contain on each preset, and what did each hour cost in gigabytes?",
        scenario=Scenario(
            config=INHOUSE, duration_h=336,
            events=[SimEvent(at_h=122, action="incident", value=300)],
        ),
    ),
    GuidedScenario(
        id="alert-fatigue",
        title="Alert fatigue",
        narration=[
            L(
                novice=(
                    "The same in-house team, but now the tools cry "
                    "wolf three hundred times a day — far more than "
                    "anyone can read. Watch the queue grow through "
                    "every night and weekend, and when the real "
                    "alert arrives mid-week, it waits its turn "
                    "behind the noise. Adding alerts without adding "
                    "readers doesn't add security; it adds queue. "
                    "Tuning the noise down, or hiring a night shift, "
                    "are the only two exits."
                ),
                standard=(
                    "Noise at 300/day against 60/day of capacity, "
                    "worked business hours only: the backlog "
                    "integrates upward and the mid-week incident's "
                    "containment waits behind it (the engine gates "
                    "in-house triage on a drained queue). The "
                    "validation panel called it before the run: "
                    "alert fatigue is a queueing problem, the same "
                    "1/(1−ρ) family as every knee in this suite, "
                    "wearing a SIEM's clothes."
                ),
                expert=(
                    "300/day vs 60/day, diurnal service: backlog "
                    "diverges, TTC gated behind it. ρ > 1 in a "
                    "SIEM costume."
                ),
            ),
        ],
        question="How deep was the queue when the real alert arrived, and how long did it wait?",
        scenario=Scenario(
            config=INHOUSE.model_copy(update={"noise_alerts_day": 300}),
            duration_h=336,
            events=[SimEvent(at_h=100, action="incident", value=300)],
        ),
    ),
    GuidedScenario(
        id="stolen-laptop",
        title="One stolen laptop",
        narration=[
            L(
                novice=(
                    "One identity is marked hostile — a stolen "
                    "laptop, reduced to a flag on the map. Inside "
                    "the perimeter model, watch the reachable-asset "
                    "counter flood toward ninety percent of "
                    "everything, because inside means trusted. Rerun "
                    "under zero trust: the same theft reaches only "
                    "what that one identity was explicitly granted, "
                    "divided further by segmentation — single "
                    "digits. The cost meter is honest too: every "
                    "session now clears nine checks instead of one. "
                    "Security bought with friction, priced on two "
                    "gauges."
                ),
                standard=(
                    "The compromise event under both architectures: "
                    "perimeter floods to ~0.9 × assets (hop rate 8/h "
                    "— an abstract reachability flood, no technique); "
                    "zero trust caps at grants ÷ segments + stale-"
                    "grant decay. The friction meter (9 vs 1 checks "
                    "per session) keeps the argument honest, and the "
                    "no-review preset shows the radius quietly "
                    "regrowing — least-privilege decay, prunable by "
                    "the access-review event. The DellFortZero twin "
                    "argues this; here it is counted."
                ),
                expert=(
                    "Perimeter: → 0.9N. ZT: grants/segments + decay. "
                    "Friction 9 vs 1. Review prunes. Counted, not "
                    "argued."
                ),
            ),
        ],
        question="What did the flood reach under each architecture, and what does a session cost in checks?",
        scenario=Scenario(
            config=PERIMETER, duration_h=336,
            events=[SimEvent(at_h=100, action="compromise")],
        ),
    ),
]

# --- Explain-mode entries --------------------------------------------------

EXPLAINS = [
    Explain(
        id="rpo",
        title="RPO — the last clean point",
        equation="RPO = now − newest intact copy (schedule + detection delay)",
        inputs=["backup cadence", "corruption onset", "clean copies", "RPO"],
        explanation=L(
            novice=(
                "How much work would vanish if you restored right "
                "now? That is the age of the newest copy you can "
                "trust. Backing up nightly makes the best case one "
                "day; quiet corruption makes it worse, because "
                "copies taken after the onset are worthless even "
                "though they exist."
            ),
            standard=(
                "The gauge tracks the newest *intact* copy, which "
                "is the honest definition: cadence sets the floor, "
                "detection latency sets how much history the "
                "incident silently poisons. The slow-burn scenario "
                "is this equation's worst case — weeks of retained, "
                "worthless copies."
            ),
            expert=(
                "RPO = age(newest clean), not age(newest). Cadence "
                "floors it; dwell time poisons it."
            ),
        ),
    ),
    Explain(
        id="rto",
        title="RTO — decision plus bandwidth",
        equation="RTO = decision hours + TB × 1000 ÷ (GB/s × 3600), ×~2 if the first restore is corrupt",
        inputs=["estate TB", "restore throughput", "decision time", "RTO"],
        explanation=L(
            novice=(
                "Recovery time has two parts. First people decide "
                "which copy to use and check it is safe: 6 hours "
                "here. Then the bytes move: two hundred terabytes "
                "through one gigabyte per second is about fifty-six "
                "hours. The two rows above add up to the RTO. If "
                "the chosen copy turns out corrupt, the whole thing "
                "starts again from an older one. The pipe was sized "
                "years before the bad day. This simulator always "
                "restores everything, which is the slowest case."
            ),
            standard=(
                "Two terms, shown as two rows: hours deciding and "
                "validating (a fixed 6 h here, an estimate), then "
                "bytes ÷ restore bandwidth. The clock starts when "
                "the restore is ordered, so 'down since onset' is "
                "always longer. A corrupt first restore pays a "
                "failed-restore penalty and a second full pass, "
                "which is the branch detection removes. Bandwidth "
                "dominates at scale, so RTO is mostly a procurement "
                "decision, and the Architecture panel computes it "
                "before any incident exists. The model always "
                "restores the whole estate at the full pipe rate. "
                "Restoring only damaged volumes, and the cost of "
                "rehydrating deduplicated backups, are not "
                "modelled."
            ),
            expert=(
                "decide + TB/BW (+ retry on corrupt-first). BW "
                "dominates; buy the pipe in peacetime."
            ),
        ),
    ),
    Explain(
        id="restore-order",
        title="Restore order — most cost per hour of pipe first",
        equation=(
            "weighted downtime = Σ cost per hour × hours until that "
            "system is back;  next = the ready system with the largest "
            "cost per hour ÷ pipe hours"
        ),
        inputs=[
            "system size", "your cost per hour", "what it needs first",
            "restore order", "weighted downtime",
        ],
        explanation=L(
            novice=(
                "The pipe can only do so much per hour, so the "
                "systems queue for it. Whatever goes first comes "
                "back first, and everything behind it waits. A "
                "small system that is expensive to lose should not "
                "wait behind a huge one that hardly matters. So "
                "divide each system's cost per hour by the hours "
                "of pipe it needs, and restore the biggest answer "
                "first, after anything it depends on. To see why "
                "that is best, take two neighbours in the queue "
                "and swap them. Nothing else moves. The one that "
                "goes later waits longer by the other's pipe "
                "hours, and the one that goes earlier saves its "
                "own. Putting the higher cost-per-pipe-hour one "
                "first always wins that trade. The total time "
                "never changes, because the pipe is busy until the "
                "last byte either way. The costs are numbers you "
                "enter, not facts about a company."
            ),
            standard=(
                "One pipe is one machine, so this is single-machine "
                "scheduling: each system has a processing time p = "
                "TB ÷ pipe rate and a weight w, your cost per hour "
                "down, and the bill is Σ w × C over completion "
                "times C. Smith's rule sorts by w ÷ p. The exchange "
                "argument: swap two adjacent systems a then b and "
                "only those two completion times move, changing "
                "the bill by w_a × p_b − w_b × p_a, which is "
                "negative exactly when b has the larger w ÷ p. "
                "Repeat until no swap helps and the order is "
                "sorted. With dependencies the rule is applied to "
                "the systems that are ready; that is optimal when "
                "everything hangs off one root, as here, and can "
                "lose on a general dependency graph, so up to "
                "eight systems the simulator also tries every "
                "allowed order and says when a better one exists. "
                "Sharing the pipe among all jobs at once delays "
                "every completion and never beats the best "
                "sequence. The last completion is the same under "
                "every order. Weights are the reader's inputs. "
                "Not modelled: restoring from several targets in "
                "parallel."
            ),
            expert=(
                "1|prec|Σw·C on one pipe. Smith's ratio w/p, "
                "adjacent-exchange proof; optimal for a single "
                "root, greedy otherwise and checked by brute force "
                "to n = 8. Processor sharing is dominated. C_max "
                "invariant."
            ),
        ),
    ),
    Explain(
        id="blast",
        title="Blast radius",
        equation="blast = spread rate × time-to-contain  (or reachable assets, Fort Zero)",
        inputs=["spread rate", "detection", "response clock", "radius"],
        explanation=L(
            novice=(
                "Damage is a rectangle: how fast it spreads, times "
                "how long nobody stops it. Detection shortens one "
                "side, a faster response clock the other. The "
                "access-graph version counts what a stolen identity "
                "can reach instead — same rectangle, different "
                "units."
            ),
            standard=(
                "Rate × time-to-contain (TTC), where TTC = "
                "detection latency + queue wait + "
                "triage, and the queue term is diurnal for in-house "
                "teams. Fort Zero's radius is the graph version — "
                "reachable set, capped by architecture rather than "
                "by clocks."
            ),
            expert=(
                "∫rate dt over TTC; TTC = detect + queue(t) + "
                "triage. Graph mode: |reachable|, architecture-"
                "capped."
            ),
        ),
    ),
    Explain(
        id="roc",
        title="The sensitivity trade",
        equation="detection latency ∝ 1/sensitivity;  false alarms ∝ sensitivity",
        inputs=["sensitivity", "latency", "false alarms", "investigation hours"],
        explanation=L(
            novice=(
                "Turn the detector up and it notices trouble sooner "
                "— and cries wolf more often, and every false cry "
                "costs an afternoon of checking. Turn it down and "
                "the afternoons return, paid for in later "
                "discovery. There is no setting that costs nothing; "
                "tuning is choosing which bill to pay."
            ),
            standard=(
                "The classic ROC trade as one slider: latency = "
                "base ÷ sensitivity, false alarms = rate × "
                "sensitivity at 3 h each. An operations anomaly "
                "detector watching storage latency faces the same "
                "slider, because every detector in every domain "
                "is this trade in different units."
            ),
            expert=(
                "latency ∝ 1/s, FP ∝ s. Same knob as the AIOps "
                "detector — the rhyme is intentional."
            ),
        ),
    ),
]
