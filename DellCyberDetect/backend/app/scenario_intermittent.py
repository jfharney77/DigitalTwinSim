"""The ``intermittent`` scenario (DCI-223): the baseline incident with an
attacker who encrypts one 4 KiB block in each file.

The arithmetic is in ``intermittent.py``; this module turns it into a trace,
the scan-policy panel and the page copy. Same purity rule as the engine. Every
model figure is an estimate and the prose says so; the scan policies are
modelled alternatives, not a description of Cyber Detect.
"""

from __future__ import annotations

from functools import lru_cache

from . import intermittent as m
from . import restore
from .engine import BASELINE_RECOVERY_POINT_AGE_HOURS, SNAPSHOT_INTERVAL_HOURS, simulate
from .anatomy import TOTAL_SNAPSHOTS
from .leveling import L
from .models import (
    AttackOption,
    DetectState,
    DripRow,
    IntermittentPanel,
    ScanOption,
    ScanRow,
    ScenarioInfo,
    SourceLink,
    SweepRow,
)

INTERMITTENT = "intermittent"
PATTERN = "one-block"
SAMPLE = "sample-8"
#: New ruined files per snapshot shown against the changed-block scan's line.
DRIP_RATES = (1, 5, 8, 10, 11)

RUINED = m.RUINED_BY_SNAPSHOT
CLEAN_ENTROPY = m.mixture_entropy(0)
ATTACKED_ENTROPY = m.mixture_entropy(1 / m.N_BLOCKS)


@lru_cache(maxsize=None)
def facts() -> dict:
    """The numbers the prose quotes, all computed."""
    sample = m.verdict(PATTERN, SAMPLE)
    changed = m.verdict(PATTERN, "changed")
    full = m.verdict(PATTERN, "full")
    p_sample = m.alarm_by_snapshot(PATTERN, SAMPLE)
    p_changed = m.alarm_by_snapshot(PATTERN, "changed")
    pd = m.restore_posterior(PATTERN, "changed")
    advice = restore.restore_advice(pd, 1_000.0)
    return {
        "sample": sample,
        "changed": changed,
        "full": full,
        "p_sample": p_sample,
        "p_changed": p_changed,
        "sample_first": m.first_alarm(PATTERN, SAMPLE),
        "changed_first": m.first_alarm(PATTERN, "changed"),
        "sample_pick": m.threshold_pick(PATTERN, SAMPLE),
        "sample_counts": m.expected_flags(PATTERN, SAMPLE),
        "changed_counts": m.expected_flags(PATTERN, "changed"),
        "p_dirty": pd,
        "named": advice["snapshot"],
        "fewer_reads": sample.reads / changed.reads,
        "drip_5": m.slow_drip(5),
        "stripe_block": m.mean_statistic(0.5),
    }


def intermittent_tables() -> dict:
    """What ``GET /api/intermittent`` serves."""
    return {
        "parameters": {
            "blocksPerFile": m.N_BLOCKS,
            "cleanEntropyBits": CLEAN_ENTROPY,
            "chiSquareThreshold": m.TAU,
            "falseFlagPerBlock": m.FB,
            "files": m.FILES,
            "changedFiles": m.CHURN_FILES,
            "changedBlocksPerFile": m.CHURN_BLOCKS,
            "falseAlarmPerSnapshot": m.ALPHA,
            "source": "estimate",
        },
        "entropy": [{"encrypted": r, "bits": h} for r, h in m.entropy_table()],
        "entropyCrossing": m.entropy_crossing(),
        "pDetectBlock": m.P_DETECT,
        "thresholds": {str(k): v for k, v in m.thresholds_table().items()},
        "columns": list(m.TABLE_PATTERNS),
        "filesToAlarm": {str(k): v for k, v in m.sampled_table().items()},
        "falseFlagSweep": {str(k): v for k, v in m.fb_sweep().items()},
        "churnSweep": m.churn_sweep(),
    }


@lru_cache(maxsize=None)
def intermittent_panel() -> IntermittentPanel:
    rows = [
        ScanRow(
            pattern=p.id,
            policy=q.id,
            p_file=m.verdict(p.id, q.id).p_file,
            threshold=m.verdict(p.id, q.id).threshold_j,
            files_to_alarm=m.verdict(p.id, q.id).files_to_alarm,
            p_alarm=m.alarm_by_snapshot(p.id, q.id),
            first_alarm=m.first_alarm(p.id, q.id),
            threshold_pick=m.threshold_pick(p.id, q.id),
            p_dirty=m.restore_posterior(p.id, q.id),
        )
        for p in m.PATTERNS
        for q in m.POLICIES
    ]
    return IntermittentPanel(
        snapshots=list(range(1, TOTAL_SNAPSHOTS + 1)),
        ruined_by_snapshot=list(RUINED),
        patterns=[
            AttackOption(
                id=p.id,
                label=p.label,
                blocks_encrypted=p.blocks,
                work=p.work,
                entropy_bits=m.mixture_entropy(p.blocks * p.block_fraction / m.N_BLOCKS),
            )
            for p in m.PATTERNS
        ],
        policies=[
            ScanOption(id=q.id, label=q.label, reads=m.verdict(PATTERN, q.id).reads)
            for q in m.POLICIES
        ],
        rows=rows,
        drip=[DripRow(new_files=r, p_alarm=m.slow_drip(r)) for r in DRIP_RATES],
        sweep=[
            SweepRow(
                fb=fb,
                sample=v["sample-8 one-block"],
                full=v["full one-block"],
                changed=v["changed one-block"],
            )
            for fb, v in m.fb_sweep().items()
        ],
        default_pattern=PATTERN,
        default_policy=SAMPLE,
        note=L(
            novice=(
                "Every figure here is an estimate made for this model, and "
                "the ways of scanning are choices we compare. Dell does not "
                "say which parts of which files Cyber Detect reads. The "
                "company that makes its analysis says it reads content in "
                "full and lists partial encryption among what it finds, "
                "without saying how. So none of this describes the product."
            ),
            standard=(
                "Estimates: 1 MiB files of 256 blocks, clean bytes at 5.0 "
                "bits each (uncompressed, text-like), a wrongly flagged clean "
                "block 1 time in 10,000, 100,000 files, 2,000 changed files "
                "of 16 changed blocks per snapshot, one false alarm in 1,000 "
                "clean snapshots. The scan policies are modelled "
                "alternatives. Dell does not publish what Cyber Detect reads; "
                "Index Engines describes full content analysis and lists "
                "partial encryption among the corruption it identifies, "
                "without saying how. Files that are already compressed (zip "
                "containers, images) look random to this block test, so it "
                "would not work on them."
            ),
            expert=(
                "All parameters estimated (256 x 4 KiB, H0 = 5.0, f_b 1e-4, "
                "M 1e5, churn 2000 x 16, alpha 1e-3). Policies are modelled, "
                "not Cyber Detect's, which are unpublished. Block chi-square "
                "is useless on compressed containers."
            ),
        ),
    )


def simulate_intermittent() -> list[DetectState]:
    """The baseline's nine steps, with one block per file encrypted."""
    f = facts()
    base = {s.phase: s for s in simulate()}
    sample, changed, full = f["sample"], f["changed"], f["full"]
    confidence = min(99, int(f["p_changed"][f["changed_first"] - 1] * 100))
    named = f["named"]
    p_named = f["p_dirty"][named - 1]
    lost = BASELINE_RECOVERY_POINT_AGE_HOURS
    out: list[DetectState] = []

    def add(phase: str, ruined: int, label: str | None = None, description: str | None = None, **update) -> None:
        fields = {
            "step": len(out),
            "ruined_files": ruined,
            "file_entropy_bits": round(ATTACKED_ENTROPY if ruined else CLEAN_ENTROPY, 3),
            **update,
        }
        if label is not None:
            fields["label"] = label
        if description is not None:
            fields["description"] = description
        out.append(base[phase].model_copy(update=fields))

    add("clean", 0)
    add("intrusion", 0)
    add(
        "encrypt", RUINED[3],
        "One block in each file, and nothing else",
        L(
            novice=(
                "This attacker does not scramble whole files. A file here is "
                "256 small pieces called blocks, and they scramble just one "
                "of them. That is 256 times less work, so they can spoil "
                "files much faster. In many file formats one spoiled block is "
                "enough to stop the file opening (we assume it is). A common "
                "warning sign is how random a file's bytes look, called "
                f"entropy. It goes from {CLEAN_ENTROPY:.2f} to "
                f"{ATTACKED_ENTROPY:.2f} bits per byte, which nobody would "
                f"notice. In this copy {RUINED[3]} files are spoiled."
            ),
            standard=(
                "The attacker switches to intermittent encryption: one 4 KiB "
                "block in each 1 MiB file, 1/256 of the work of encrypting "
                "it. In the time a whole-file attacker needs for about "
                f"{m.whole_file_equivalent()} files, this one gets through "
                "100,000 (ignoring the time to open each file, which narrows "
                "the gap). Whole-file entropy, how random the bytes look, "
                f"moves from {CLEAN_ENTROPY:.2f} to {ATTACKED_ENTROPY:.2f} "
                "bits per byte. A threshold of 7.0 would need "
                f"{m.entropy_crossing():.0%} of each file encrypted. We take "
                "one scrambled block to ruin the file, as it can in zip-based "
                f"formats (an estimate). Snapshot 4 holds {RUINED[3]} ruined "
                "files."
            ),
            expert=(
                f"Intermittent, 1/256 blocks. H {CLEAN_ENTROPY:.2f} to "
                f"{ATTACKED_ENTROPY:.3f}; 7.0 needs rho "
                f"{m.entropy_crossing():.3f}. A = {RUINED[3]} in snapshot 4. "
                "One block ruins (est.)."
            ),
        ),
    )
    add(
        "blind", RUINED[6],
        "Thousands of files ruined, and the dials have not moved",
        L(
            novice=(
                f"Four saved copies now hold the damage: {RUINED[3]} spoiled "
                f"files, then {RUINED[4]:,}, then {RUINED[5]:,}, then "
                f"{RUINED[6]:,}. No names changed, no alarm rang, and each "
                "file still looks almost exactly as random as before. The "
                "four copies look like the other three."
            ),
            standard=(
                f"Ruined files by snapshot, 4 to 7: {RUINED[3]}, "
                f"{RUINED[4]:,}, {RUINED[5]:,}, {RUINED[6]:,}. Extensions are "
                "unchanged, the entropy of each attacked file has moved by "
                f"{ATTACKED_ENTROPY - CLEAN_ENTROPY:.2f} bits per byte, and "
                "the metadata detectors are at zero."
            ),
            expert=(
                f"A = {RUINED[3]}/{RUINED[4]}/{RUINED[5]}/{RUINED[6]} in "
                f"snapshots 4-7; delta H {ATTACKED_ENTROPY - CLEAN_ENTROPY:.3f}; "
                "alerts 0."
            ),
        ),
    )
    add(
        "inspect", RUINED[6],
        "A scanner that samples 8 blocks of every file",
        L(
            novice=(
                "One way to save time is to read only a few blocks of each "
                "file: here 8 of the 256, picked at random. If only one block "
                "is spoiled, those 8 find it about 3 times in 100. That is "
                f"{sample.reads:,} blocks read in each copy. This is one "
                "method we are modelling, not what Dell says its product does."
            ),
            standard=(
                "One modelled policy: read 8 random blocks of every file, "
                f"{sample.reads:,} reads per snapshot, and test each block "
                "against uniform random bytes. An encrypted block is caught "
                f"{m.P_DETECT:.1%} of the time, but the sample includes it "
                f"only 8 times in 256, so a ruined file is flagged "
                f"{sample.p_file:.1%} of the time. A clean file is flagged "
                f"{sample.p_clean:.2%} of the time."
            ),
            expert=(
                f"Sample m = 8: P_att {sample.p_file:.4f}, clean "
                f"{sample.p_clean:.5f}, {sample.reads:,} reads."
            ),
        ),
        content_confidence_percent=0,
    )
    counts = f["sample_counts"]
    add(
        "classify", RUINED[6],
        "The sample passes two ruined copies",
        L(
            novice=(
                f"Even a clean copy gets about {counts[0]} files flagged by "
                "mistake, so the alarm line has to sit above that, at "
                f"{sample.threshold_j}. The expected counts are "
                f"{', '.join(f'{c:,}' for c in counts)}. Copies 4 and 5 are "
                "under the line although both are spoiled. It takes "
                f"{sample.files_to_alarm:,} spoiled files before this method "
                "is almost sure (99 in 100) to raise the alarm. Trusting it, "
                f"you would restore copy {f['sample_pick']}, which is spoiled."
            ),
            standard=(
                f"Expected flags per snapshot: "
                f"{', '.join(f'{c:,}' for c in counts)}. The alarm line for "
                "one false alarm in 1,000 clean snapshots is "
                f"{sample.threshold_j}. Snapshots 4 and 5 sit under it and "
                f"are dirty: a 99% alarm needs {sample.files_to_alarm:,} "
                "ruined files. The newest copy that does not alarm is "
                f"snapshot {f['sample_pick']}. Reading every block instead "
                f"needs {full.files_to_alarm:,} files and "
                f"{full.reads:,} reads: every extra clean block read is "
                "another chance of a false flag."
            ),
            expert=(
                f"Counts {counts}; j = {sample.threshold_j}; files to alarm "
                f"{sample.files_to_alarm} (full read: {full.files_to_alarm}, "
                f"{full.reads:,} reads). Threshold pick: snapshot "
                f"{f['sample_pick']}, dirty."
            ),
        ),
        content_confidence_percent=0,
    )
    add(
        "verdict", RUINED[6],
        "Read what changed, and copy 3 is the answer",
        L(
            novice=(
                "The storage system already knows which blocks changed since "
                "the copy before. Reading only those catches every block the "
                "attacker wrote. About 2,000 files change for ordinary "
                f"reasons, so this reads {changed.reads:,} blocks, "
                f"{f['fewer_reads']:.0f} times fewer than the sample, and "
                f"{changed.files_to_alarm} spoiled files are enough to raise "
                f"the alarm. Copy 4 had {RUINED[3]}, so it is caught and the "
                f"answer is copy {named}. It is a likelihood, not a proof: "
                f"the model puts the chance copy {named} is already spoiled "
                f"at about {p_named:.0%}. The limit: an attacker who spoils "
                "only 5 new files between copies is caught about "
                f"{f['drip_5']:.0%} of the time."
            ),
            standard=(
                "Snapshots record which blocks changed, and scanning only "
                f"those reads every block the attacker wrote: {changed.reads:,} "
                f"reads for ordinary churn, {f['fewer_reads']:.0f} times fewer "
                f"than the sample, with the alarm at {changed.files_to_alarm} "
                "newly ruined files whichever whole blocks the attacker picks. Snapshot 4 "
                f"added {RUINED[3]}, so it alarms and the advised restore "
                f"point is snapshot {named}, dirty with probability "
                f"{p_named:.0%} under the restore-point model (DCI-153) fed "
                "with this scan's detection rate. Two limits. The count is "
                "per diff, so 5 new files between snapshots alarm only "
                f"{f['drip_5']:.0%} of the time. And encryption striped "
                "inside every block, a few bytes at a time (LockFile and Black "
                "Basta were reported doing this in 2022), passes the block "
                "test whatever is scanned (expected statistic "
                f"about {f['stripe_block']:,.0f} against a line of "
                f"{m.TAU:.0f})."
            ),
            expert=(
                f"Changed-block: j = {changed.threshold_j}, "
                f"{changed.files_to_alarm} files, {changed.reads:,} reads; "
                f"alarms at snapshot 4; restore {named}, P(dirty) "
                f"{p_named:.3f}. Fails under {changed.files_to_alarm} new "
                "files per diff and on sub-block striping."
            ),
        ),
        content_confidence_percent=confidence,
    )
    add(
        "recover", RUINED[6],
        "Restore from snapshot 3",
        L(
            novice=(
                f"The restore uses copy {named}. The data that comes back is "
                f"{lost} hours old, an example figure. The sample would have "
                f"sent you to copy {f['sample_pick']}, with the spoiled files "
                "still inside it."
            ),
            standard=(
                f"Recovery reads snapshot {named}, {lost} hours old "
                "(illustrative). The sampled scan's newest passing copy was "
                f"snapshot {f['sample_pick']}, which holds "
                f"{RUINED[f['sample_pick'] - 1]:,} ruined files."
            ),
            expert=f"Restore {named}; RPO {lost} h. Sample would pick {f['sample_pick']}.",
        ),
        content_confidence_percent=confidence,
    )
    add(
        "restored", 0,
        "Back, and the question changes from how much to read to what",
        L(
            novice=(
                "The system is running again. What this incident teaches: "
                "the attacker chooses how little of each file to touch. "
                "Reading more random pieces is a poor answer. Reading what "
                "changed is a better one, with the two limits above."
            ),
            standard=(
                "Restored. The attacker's lever is the fraction of each file "
                "it touches; the defender's answer in this model is to scan "
                "what changed instead of sampling more, and to remember what "
                "that still misses: a drip below the per-diff line, and "
                "striping inside blocks."
            ),
            expert="Restored. Scan the diff; accumulate counts across diffs; block chi-square misses sub-block striping.",
        ),
        content_confidence_percent=confidence,
    )
    return out


def _info() -> ScenarioInfo:
    return ScenarioInfo(
        id=INTERMITTENT,
        name="One block in each file",
        summary=(
            "The attacker encrypts one 4 KiB block in each 1 MiB file. A scan "
            "of 8 random blocks per file passes two ruined copies; a scan of "
            "the changed blocks names snapshot 3. Modelled scan policies and "
            "estimated figures, not Cyber Detect's method."
        ),
        hero_label="clean copies on the array",
        hero_value="3",
        retention_hours=SNAPSHOT_INTERVAL_HOURS * TOTAL_SNAPSHOTS,
        heading="Encrypt a little of everything",
        intro=L(
            novice=(
                "The same attack, with one change: the attacker scrambles only "
                "a tiny piece of each file. It is much quicker for them and "
                "much harder to see. Play the trace and watch a scanner that "
                "reads a few pieces of every file miss two spoiled copies. "
                "Then watch what happens when it reads only what changed. The "
                "ways of scanning are ones we made up to compare, and every "
                "figure is an estimate."
            ),
            standard=(
                "The baseline incident with intermittent encryption: one 4 "
                "KiB block in each 1 MiB file, which barely moves the file's "
                "entropy and is taken to ruin it. Compare three ways of "
                "scanning: sample a few blocks of every file, read "
                "everything, or read the blocks that changed since the last "
                "snapshot. The policies are modelled alternatives (Dell does "
                "not publish what Cyber Detect reads) and every figure is an "
                "estimate."
            ),
            expert=(
                "Intermittent 1/256. Sampled vs full vs changed-block scan "
                "under a count alarm. Modelled policies, estimated parameters."
            ),
        ),
        sources=[
            SourceLink(
                label="SentinelLabs, 'Ransomware developers turn to "
                "intermittent encryption' (2022, Cloud Security Alliance "
                "copy): LockFile, BlackCat, PLAY, Black Basta and the "
                "patterns they use",
                url="https://cloudsecurityalliance.org/blog/2022/10/03/crimeware-trends-ransomware-developers-turn-to-intermittent-encryption-to-evade-detection/",
            ),
            SourceLink(
                label="Index Engines: Dell Cyber Detect (content analysis; "
                "partial encryption listed among what it identifies, method "
                "not described)",
                url="https://indexengines.com/products/dell-cyber-detect/",
            ),
        ],
        map_note=L(
            novice=(
                "Once the copies have been read, the panel below the row lets "
                "you choose how the attacker scrambles and how the scanner "
                "reads. Watch how many files are spoiled before the alarm. "
                "The same story with a narrator, for the ordinary attack, is "
                "under Guided tour."
            ),
            standard=(
                "Once the copies are scored, the scan panel lets you pick an "
                "attack pattern and a scan policy and shows, per snapshot, the "
                "chance of an alarm. The narrated version of the baseline is "
                "under Guided tour."
            ),
            expert=(
                "Panel: pattern x policy, P(alarm) and P(dirty) per snapshot. "
                "Baseline tour under Guided tour."
            ),
        ),
        counters_note=L(
            novice=(
                "Confidence stays blank while the sampled scan runs, because "
                "it has not settled which copy is safe. It fills in when the "
                "changed blocks are read, as the chance that this scan raises "
                "the alarm on copy 4."
            ),
            standard=(
                "Confidence stays at zero through the sampled scan, which "
                "names nothing reliable. At the verdict it is the chance the "
                "changed-block scan alarms on snapshot 4, capped at 99%. All "
                "model figures are estimates."
            ),
            expert="Confidence = P(changed-block alarm on snapshot 4), capped at 99. Estimates.",
        ),
    )


INTERMITTENT_INFO = _info()
