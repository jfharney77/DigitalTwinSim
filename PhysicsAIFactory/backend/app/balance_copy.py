"""Words for a balancer result, at the reader's level.

``narrate(result, level)`` returns the result with its prose filled in:
one sentence or two per step naming the constraint in plain words, a
headline, a note on the checkpoint interval and the standing caveats. It is
pure and is called from ``main.py``, where every other level is resolved.

The sentences carry the run's own numbers, so they are built per request
rather than registered with ``L(...)``: a registry keyed on text would grow
with every distinct build. The register rule is the shared one. Levels 1
and 2 read the novice text, 3 the standard, 4 and 5 the expert: a tie
breaks away from the standard register, in the direction the reader asked.
"""

from __future__ import annotations

from .models import BalanceResult, BalanceStep

def pick(level: int, novice: str, standard: str, expert: str) -> str:
    if level <= 2:
        return novice
    if level >= 4:
        return expert
    return standard


def _gain(step: BalanceStep) -> str:
    g = step.gain_pct or 0.0
    return f"{abs(g):.1f}%"


def _step_text(step: BalanceStep, level: int) -> str:
    b, a = step.before, step.after
    mb, ma = step.metrics_before, step.metrics
    knob, c = step.knob, step.constraint

    if knob == "storage" and step.direction == "up" and c == "data":
        return pick(
            level,
            f"The GPUs were waiting for data {mb.idle_data_pct:.0f}% of the "
            f"time, so storage was the thing holding the factory back. "
            f"Storage went from {b.storage_gbps:,.0f} to {a.storage_gbps:,.0f} "
            f"GB/s. Waiting fell to {ma.idle_data_pct:.0f}%, and a million "
            f"tokens now costs {_gain(step)} less.",
            f"Data was the constraint: {mb.idle_data_pct:.1f}% of GPU time "
            f"idle for data. Storage {b.storage_gbps:,.0f} to "
            f"{a.storage_gbps:,.0f} GB/s cut that to {ma.idle_data_pct:.1f}% "
            f"and $/Mtok by {_gain(step)}.",
            f"data: S {b.storage_gbps:,.0f} to {a.storage_gbps:,.0f} GB/s, "
            f"idle {mb.idle_data_pct:.1f} to {ma.idle_data_pct:.1f}%, "
            f"$/Mtok down {_gain(step)}.",
        )
    if knob == "storage" and step.direction == "up":
        return pick(
            level,
            f"The GPUs already had all the data they asked for. Saving the "
            f"work also goes through storage, and faster storage makes each "
            f"save shorter. Storage went from {b.storage_gbps:,.0f} to "
            f"{a.storage_gbps:,.0f} GB/s and a million tokens costs "
            f"{_gain(step)} less.",
            f"The GPUs were fed, so the remaining use of storage is the "
            f"checkpoint write. Storage {b.storage_gbps:,.0f} to "
            f"{a.storage_gbps:,.0f} GB/s shortened it and cut $/Mtok by "
            f"{_gain(step)}.",
            f"failures: S {b.storage_gbps:,.0f} to {a.storage_gbps:,.0f} "
            f"GB/s shortens t_ckpt, $/Mtok down {_gain(step)}.",
        )
    if knob == "storage":
        return pick(
            level,
            f"The building was at its power limit, and storage uses power "
            f"too. There was more storage than the GPUs needed, so it went "
            f"from {b.storage_gbps:,.0f} to {a.storage_gbps:,.0f} GB/s. The "
            f"power it gave back went to the GPUs, and a million tokens "
            f"costs {_gain(step)} less.",
            f"Power was the constraint: storage draws watts from the same "
            f"budget as the GPUs. Storage {b.storage_gbps:,.0f} to "
            f"{a.storage_gbps:,.0f} GB/s still covers demand and cut $/Mtok "
            f"by {_gain(step)}.",
            f"power: S {b.storage_gbps:,.0f} to {a.storage_gbps:,.0f} GB/s "
            f"returns its watts, $/Mtok down {_gain(step)}.",
        )
    if knob == "fabric":
        return pick(
            level,
            f"The network was holding the factory back. It was built with "
            f"less capacity than the racks can use ({b.oversubscription:g} "
            f"to 1), so every training step waited on it and "
            f"{mb.fabric_loss_pct:.0f}% of the work was lost there. At "
            f"{a.oversubscription:g} to 1 the loss is "
            f"{ma.fabric_loss_pct:.0f}% and a million tokens costs "
            f"{_gain(step)} less.",
            f"The fabric was the constraint: at {b.oversubscription:g}:1 "
            f"oversubscription it kept {100 - mb.fabric_loss_pct:.0f}% of "
            f"each step. {a.oversubscription:g}:1 keeps "
            f"{100 - ma.fabric_loss_pct:.0f}% and cut $/Mtok by {_gain(step)}.",
            f"fabric: {b.oversubscription:g}:1 to {a.oversubscription:g}:1, "
            f"loss {mb.fabric_loss_pct:.0f} to {ma.fabric_loss_pct:.0f}%, "
            f"$/Mtok down {_gain(step)}.",
        )
    if knob == "racks" and step.forced:
        return pick(
            level,
            f"The building still could not power this many racks, and no "
            f"other change paid for itself. One rack was removed, from "
            f"{b.racks} to {a.racks}, only so the build fits the "
            f"{mb.mw_budget:g} MW limit. Tokens went from {mb.tokens_b:,.1f} "
            f"to {ma.tokens_b:,.1f} billion.",
            f"Power was the constraint and nothing else was worth taking: "
            f"racks {b.racks} to {a.racks}, forced, to bring the steady draw "
            f"({mb.steady_facility_mw:.2f} MW) under the {mb.mw_budget:g} MW "
            f"budget. Tokens {mb.tokens_b:,.1f} to {ma.tokens_b:,.1f} B.",
            f"power (forced): racks {b.racks} to {a.racks}, steady "
            f"{mb.steady_facility_mw:.2f} to {ma.steady_facility_mw:.2f} MW "
            f"against {mb.mw_budget:g}.",
        )
    if knob == "racks" and c == "power":
        return pick(
            level,
            f"The building's power limit was holding the factory back. "
            f"There were more racks than it can run at full speed, and a "
            f"slowed GPU still costs money. Going from {b.racks} to "
            f"{a.racks} racks lost no tokens ({mb.tokens_b:,.1f} to "
            f"{ma.tokens_b:,.1f} billion) and a million tokens costs "
            f"{_gain(step)} less.",
            f"Power was the constraint: the build could not run every rack "
            f"flat out inside {mb.mw_budget:g} MW. Racks {b.racks} to "
            f"{a.racks} kept the tokens ({mb.tokens_b:,.1f} to "
            f"{ma.tokens_b:,.1f} B) and cut $/Mtok by {_gain(step)}.",
            f"power: racks {b.racks} to {a.racks}, tokens "
            f"{mb.tokens_b:,.1f} to {ma.tokens_b:,.1f} B, $/Mtok down "
            f"{_gain(step)}.",
        )
    if knob == "racks":
        return pick(
            level,
            f"There were more GPUs than there was data to feed them, so "
            f"some of what was bought did nothing. Going from {b.racks} to "
            f"{a.racks} racks lost no tokens and a million tokens costs "
            f"{_gain(step)} less.",
            f"Data was the constraint: more GPUs than the storage can feed. "
            f"Racks {b.racks} to {a.racks} kept the tokens and cut $/Mtok "
            f"by {_gain(step)}.",
            f"data: racks {b.racks} to {a.racks} at no token loss, $/Mtok "
            f"down {_gain(step)}.",
        )
    # checkpoint
    return pick(
        level,
        f"Last, how often the work is saved. A save every "
        f"{b.checkpoint_interval_min} minutes was not the best trade for "
        f"this build; the arithmetic of save time against failures puts it "
        f"at {a.checkpoint_interval_min} minutes. The note under the steps "
        f"says why the charts cannot show this gain.",
        f"Failures were the remaining constraint: the checkpoint interval "
        f"moved from {b.checkpoint_interval_min} to "
        f"{a.checkpoint_interval_min} min, the minimum of the expected-waste "
        f"function for this build.",
        f"failures: I {b.checkpoint_interval_min} to "
        f"{a.checkpoint_interval_min} min (waste minimiser).",
    )


def _headline(r: BalanceResult, level: int) -> str:
    if r.status == "no-training-hours":
        return pick(
            level,
            "This run ends before the factory starts training, so there is "
            "nothing to compare builds by. Make the run longer and try again.",
            "The run ends before the first training hour, so no build can "
            "be scored. Lengthen the run.",
            "No training hours in the run; nothing to score.",
        )
    if r.status == "no-feasible-build":
        return pick(
            level,
            f"No build fits. Even a single rack needs more power than the "
            f"{r.start.mw_budget:g} MW this building can supply, so the "
            f"balancer returns nothing rather than a build that breaks the "
            f"limit.",
            f"No feasible build: one rack's steady draw already exceeds the "
            f"{r.start.mw_budget:g} MW budget. Nothing is returned.",
            f"Infeasible at 1 rack against {r.start.mw_budget:g} MW.",
        )
    f = r.final
    assert f is not None and r.final_knobs is not None
    k = r.final_knobs
    cost = "" if f.usd_per_mtok is None or r.start.usd_per_mtok is None else pick(
        level,
        f" A million tokens costs ${f.usd_per_mtok:,.2f}, against "
        f"${r.start.usd_per_mtok:,.2f} before.",
        f" $/Mtok {r.start.usd_per_mtok:,.2f} to {f.usd_per_mtok:,.2f}.",
        f" $/Mtok {r.start.usd_per_mtok:,.2f} to {f.usd_per_mtok:,.2f}.",
    )
    if r.status == "already-balanced":
        return pick(
            level,
            "This build is already balanced. No single change to storage, "
            "the network, the rack count or the save interval is worth "
            "making." + cost,
            "Already balanced: no single-knob move clears the gain floor." + cost,
            "Already at a local optimum." + cost,
        )
    return pick(
        level,
        f"The best build found has {k.racks} racks, {k.storage_gbps:,.0f} "
        f"GB/s of storage, a {k.oversubscription:g} to 1 network and a save "
        f"every {k.checkpoint_interval_min} minutes. GPUs wait for data "
        f"{f.idle_data_pct:.0f}% of the time, against "
        f"{r.start.idle_data_pct:.0f}% before." + cost,
        f"Best found: {k.racks} racks, {k.storage_gbps:,.0f} GB/s, "
        f"{k.oversubscription:g}:1, checkpoint every "
        f"{k.checkpoint_interval_min} min. Idle for data "
        f"{r.start.idle_data_pct:.1f}% to {f.idle_data_pct:.1f}%." + cost,
        f"Best found: {k.racks} racks, S {k.storage_gbps:,.0f} GB/s, "
        f"{k.oversubscription:g}:1, I {k.checkpoint_interval_min} min; idle "
        f"{r.start.idle_data_pct:.1f} to {f.idle_data_pct:.1f}%." + cost,
    )


def _checkpoint_note(r: BalanceResult, level: int) -> str:
    c = r.checkpoint
    if c is None:
        return ""
    clipped = "" if c.bound is None else pick(
        level,
        f" The best value is outside what this simulator allows (5 to 1,440 "
        f"minutes), so it stops at {c.chosen_min}.",
        f" The model's 5 to 1,440 min range clips the choice at {c.chosen_min}.",
        f" Clipped at {c.chosen_min} by the 5..1440 range.",
    )
    return pick(
        level,
        f"About the save interval. One save takes {c.t_ckpt_s:,.0f} seconds "
        f"on this build, and with this many GPUs one of them fails about "
        f"every {c.mtbf_cluster_h:,.0f} hours. Saving often wastes time "
        f"saving; saving rarely wastes the work redone after a failure. The "
        f"classic rule of thumb (Young/Daly) gives {c.young_daly_min:.0f} "
        f"minutes, and working it out exactly for this build gives "
        f"{c.chosen_min}. The estimated time lost goes from "
        f"{c.waste_start_pct:.2f}% at {c.start_min} minutes to "
        f"{c.waste_chosen_pct:.2f}%. The charts cannot show this: the "
        f"simulator advances an hour at a time, so work lost in less than "
        f"an hour rounds away, and its token count can even look slightly "
        f"worse after this step." + clipped,
        f"Checkpoint interval: write {c.t_ckpt_s:,.0f} s, cluster MTBF "
        f"{c.mtbf_cluster_h:,.0f} h. Young/Daly seed "
        f"{c.young_daly_min:.1f} min, refined to the waste minimiser "
        f"{c.refined_min:.1f} min, chosen {c.chosen_min}. Expected waste "
        f"{c.waste_start_pct:.2f}% at {c.start_min} min, "
        f"{c.waste_chosen_pct:.2f}% now. This knob is scored by arithmetic, "
        f"not by the trace: the engine ticks hourly and sub-hour rollback "
        f"rounds away, so the trace can show a small loss here." + clipped,
        f"t_ckpt {c.t_ckpt_s:,.0f} s, M {c.mtbf_cluster_h:,.0f} h: seed "
        f"{c.young_daly_min:.1f}, refined {c.refined_min:.1f}, chosen "
        f"{c.chosen_min} min; waste {c.waste_start_pct:.2f} to "
        f"{c.waste_chosen_pct:.2f}%. Scored analytically (1 h tick)." + clipped,
    )


def _notes(r: BalanceResult, level: int) -> list[str]:
    notes = [
        pick(
            level,
            "This is the best build the search found, not a proof that no "
            "better one exists. It moves one setting at a time and stops "
            "when no single change keeps the tokens and saves at least "
            f"{r.min_gain_pct:g}% of the cost of a million tokens. The table "
            "of neighbours shows every change it looked at last and why it "
            "said no.",
            "Best found, not proven optimal: a greedy single-knob search "
            f"with a {r.min_gain_pct:g}% gain floor. The neighbour table is "
            "the local check on the result.",
            f"Greedy, single-knob, {r.min_gain_pct:g}% floor; local optimum "
            "only.",
        ),
        pick(
            level,
            "Read the result with the model's limits in mind. Storage and "
            "network capacity cost nothing here except the power they "
            "draw, so the balancer never finds a reason to buy less "
            "network, and real prices would change the answer. A smaller "
            "factory is always slightly cheaper per token here because it "
            "starts training sooner, which is why the balancer refuses any "
            "step that gives up tokens. The prices are illustrative.",
            "Model limits: storage and fabric capacity are priced only by "
            "their watts, so oversubscription never pays here; $/Mtok is "
            "nearly scale-free and favours fewer racks by install time "
            "alone, so steps that lose tokens are refused. Prices are "
            "illustrative.",
            "Storage and fabric are priced by watts only; $/Mtok is "
            "scale-free up to install time, hence the no-token-loss rule. "
            "Illustrative prices.",
        ),
        pick(
            level,
            "The balancer sizes the factory for an ordinary day. It leaves "
            "out any storage failure, warm day or GPU failure you added to "
            "the timeline.",
            "Sized for nominal conditions: timed events are not part of the "
            "search.",
            "Nominal conditions; no timed events.",
        ),
    ]
    if r.cost_target_usd_per_mtok is not None and r.final is not None:
        t = r.cost_target_usd_per_mtok
        got = r.final.usd_per_mtok
        if r.cost_target_met:
            notes.insert(0, pick(
                level,
                f"Your cost target was ${t:,.2f} for a million tokens. This "
                f"build meets it at ${got:,.2f}.",
                f"Cost target ${t:,.2f}/Mtok: met at ${got:,.2f}.",
                f"Target ${t:,.2f}/Mtok met (${got:,.2f}).",
            ))
        else:
            shown = "no tokens" if got is None else f"${got:,.2f}"
            notes.insert(0, pick(
                level,
                f"Your cost target was ${t:,.2f} for a million tokens. The "
                f"best build found reaches {shown}, so the target is out of "
                f"reach by changing these four settings alone.",
                f"Cost target ${t:,.2f}/Mtok: not met; best found is {shown}. "
                f"These four knobs cannot close the gap.",
                f"Target ${t:,.2f}/Mtok not met ({shown}).",
            ))
    return notes


def narrate(result: BalanceResult, level: int) -> BalanceResult:
    steps = [
        s.model_copy(update={"narration": _step_text(s, level)})
        for s in result.steps
    ]
    checkpoint = result.checkpoint
    if checkpoint is not None:
        checkpoint = checkpoint.model_copy(
            update={"note": _checkpoint_note(result, level)})
    return result.model_copy(update={
        "steps": steps,
        "checkpoint": checkpoint,
        "headline": _headline(result, level),
        "notes": _notes(result, level),
    })
