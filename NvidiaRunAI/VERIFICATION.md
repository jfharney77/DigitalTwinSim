# NvidiaRunAI — source verification, November 27, 2026

The first build read every source through a fetch tool that returns a
summary. This pass read each one as raw text: documentation pages as the
markdown the sites serve when `.md` is appended to the URL, blog posts as
HTML converted to text locally, and repositories as clones or raw files.
Nothing below rests on a summary.

No trace number changed. `engine.py` changed in two docstrings only; phase
order, the unique longest stage and the tour's signature step are as they
were.

## Sources

| Source | Outcome | URL read | How read | What it settled or changed |
|---|---|---|---|---|
| Run:ai docs 3.0, How the Scheduler Works | confirmed | `https://docs.nvidia.com/run-ai/self-hosted/v3.0/documentation/platform-management/runai-scheduler/scheduling/how-the-scheduler-works.md` | raw markdown | In-quota before over quota; only preemptible workloads over quota; order consolidation, reclaim, preempt; reclaim rests on fairness and not priority; gang all-or-nothing with retry; the 3-of-6-weights fairshare example; weight follows quota when the weight setting is off. Added to the scheduler region: the documented order of the three actions. |
| Run:ai docs 3.0, Concepts and Principles | confirmed | `.../scheduling/concepts-and-principles.md` (same base) | raw markdown | Deserved quota, over quota, over-quota weight, limit (Unlimited by default); PriorityClass 100 and above non-preemptible; non-preemptible in quota only; bin-pack and spread; time-based fairshare on over-quota only. |
| Run:ai docs 3.0, Workload Priority and Preemption | confirmed, one addition | `.../scheduling/workload-priority-control.md` | raw markdown | low 40, high 125, very-high 150; build and deploy non-preemptible, train preemptible. New in 3.0: semi-preemptible workloads. Catalog blurb "either safe or allowed to borrow, not both" corrected and an option added. |
| Run:ai docs 3.0, Checkpointing Preemptible Training Workloads | corrected (wording) | `.../workloads-in-nvidia-run-ai/using-training/checkpointing-preemptible-workloads.md` | raw markdown | 30 seconds by default, up to 5 minutes; shared network storage; same startup script. The 30 s / 5 min figures belong to the exit hook; the "grace period" for standard and distributed training is described separately with no figure. The catalog had merged the two. |
| Run:ai docs 3.0, GPU Memory Fractions | corrected | `.../resource-optimization/gpu-fractions/memory-fractions.md` | raw markdown | From 3.0 fractions are enforced by CUDA (13.4+, driver r615+, GPU Operator 26.7.1+); the proprietary implementation is replaced. The page no longer says fractions and MIG cannot share a node. Catalog entry and limits line rewritten. |
| Run:ai docs 3.0, GPU Compute Modes | corrected | `.../resource-optimization/gpu-fractions/compute-modes.md` | raw markdown | 3.0 has two compute modes, time-slicing (default) and SM-sharing. The strict and fair time-slicing modes the catalog described are 2.26 behaviour. Catalog entry rewritten. |
| Run:ai docs 3.0, What's New in Version 3.0; Migrate GPU Fractions | confirmed | `.../getting-started/whats-new/whats-new-3-0.md`, `.../installation-and-configuration/upgrade/migrate-gpu-fractions.md` | raw markdown | Semi-preemptible mode; CUDA-based fractions; separate Open Source and Support-Entitled release artifacts. |
| Run:ai docs 2.26, the four scheduling pages (self-hosted and SaaS) | confirmed | `https://run-ai-docs.nvidia.com/self-hosted/platform-management/runai-scheduler/scheduling/{how-the-scheduler-works,concepts-and-principles}.md`, `https://run-ai-docs.nvidia.com/saas/.../workload-priority-control.md`, `https://run-ai-docs.nvidia.com/saas/.../checkpointing-preemptible-workloads.md` | raw markdown | These are the pages the first build summarised. Every scheduling rule in the trace is there verbatim. The site links its API reference as 2.26; the pages carry no version label, which is why the first build did not know it was a version behind. |
| Run:ai docs 2.26, GPU Fractions | confirmed (was a search excerpt) | `https://run-ai-docs.nvidia.com/self-hosted/platform-management/runai-scheduler/resource-optimization/fractions.md` | raw markdown | Memory enforced, compute not; "GPU fractions and MIG mode cannot be used on the same node". Now cited as 2.26. |
| Run:ai docs 2.26, GPU Time-Slicing | confirmed (was a search excerpt) | `.../resource-optimization/time-slicing.md` | raw markdown | Strict and fair modes as the catalog described them, for 2.26. |
| NVIDIA Developer Blog, April 1, 2025 | confirmed | `https://developer.nvidia.com/blog/nvidia-open-sources-runai-scheduler-to-foster-community-collaboration/` | HTML to text | Date, Apache 2.0, queue properties (quota, over-quota weight, limit, queue priority), the cycle and its four actions. |
| NVIDIA Developer Blog, October 13, 2026 | confirmed | `https://developer.nvidia.com/blog/nvidia-runai-is-now-open-source-as-part-of-nvidia-dsx-ai-factory-platform/` | HTML to text | Title, date and terms are as the twin stated: full platform open source, Community Product on NGC with a Helm chart, no subscription or support entitlement, enterprise support not included, NGC download under NVIDIA's licence agreement, supported offerings continuing through Mission Control and AI Enterprise. The post says the source is "governed by its applicable open source licenses" and names Apache 2.0 only for KAI. Added: the four separable components, and that the proprietary fractions implementation is retired in favour of CUDA 13.4. |
| GitHub, `dsx-ai-factory/run-ai` | confirmed, licence and version settled | `https://github.com/dsx-ai-factory/run-ai` (raw `LICENSE`, `README.md`, `CHANGELOG.md`, `SUPPORT.md`; releases through `api.github.com`) | raw files, API JSON | The repository exists, created August 25, 2026. `LICENSE` is Apache License 2.0. Supported branch `release-3.0`; 3.0.0 published September 7, 2026, 3.0.26 on November 16, 2026. README: the platform "extends the cluster with GPU-aware scheduling rather than replacing native scheduling". Changed: "licences other than KAI's not named" and "version unconfirmed". |
| GitHub, `kai-scheduler/KAI-Scheduler` | confirmed, victim order settled | clone at commit 9b8f4b3 (November 27, 2026): `README.md`, `CHANGELOG.md`, `docs/scheduling-deep-dive/README.md`, `docs/fairness/README.md`, `pkg/scheduler/actions/reclaim/reclaim.go`, `pkg/scheduler/framework/session_plugins.go`, `pkg/scheduler/plugins/proportion/queue_order/queue_order.go`, `pkg/scheduler/plugins/priority/priority.go` | source and markdown | Apache 2.0; CNCF Sandbox; reclaim only between queues, only preemptible victims, only from queues above fair share or quota by default; preempt only within a queue and only by strictly higher priority; default non-preemptible threshold 100. Victim order, from `VictimOrderFn` and the reversed queue order: queues over fair share, then over quota, then lower queue priority, then larger allocated-to-fair-share ratio; inside a queue lowest priority first, then most recently created. Latest release 0.19.0, November 11, 2026. |
| CNCF, KAI Scheduler project page | corrected (date now given) | `https://www.cncf.io/projects/kai-scheduler/` | HTML to text | "KAI Scheduler was accepted to CNCF on December 21, 2025 at the Sandbox maturity level." The `cncf/sandbox` application (issue 372) passed its vote and closed February 8, 2026; the onboarding issue (458) closed April 1, 2026. The second date the first build saw, KubeCon Europe 2026, matches the onboarding and not the acceptance. |
| Nebius page on the open source release | not needed | not read | — | Was a search excerpt in the first build; everything it carried is now on NVIDIA's post and the repository. Dropped from the lists. |

## What changed in the copy

- CNCF Sandbox: no date → accepted December 21, 2025 (catalog, scheduler
  region, stats, README).
- Platform licence: "not named in the announcement" → the announcement names
  none for the platform, and the repository's `LICENSE` is Apache 2.0.
- Platform version: "3.0, unconfirmed, not used" → 3.0.x, first release
  September 7, 2026, latest 3.0.26.
- Documentation version: unlabelled (in fact 2.26) → 3.0 read and cited,
  2.26 kept for the two things only it says.
- "Replaces the default Kubernetes scheduler for GPU workloads" → runs
  beside it and takes the workloads assigned to it.
- GPU fractions: Run:ai's own enforcement → CUDA-based from 3.0, with the
  prerequisites.
- GPU time-slicing, strict and fair → compute modes, time-slicing and
  SM-sharing, with strict and fair attributed to 2.26.
- "Fractions and MIG cannot be used on the same node" → attributed to 2.26;
  the 3.0 page does not repeat it.
- "Either safe from eviction or allowed to borrow, not both" → qualified;
  semi-preemptible option added.
- Grace period: 30 s / 5 min moved from "grace period" to the exit hook.
- Reclaim victim order: "not specified in the pages read; the twin's own
  reading" → KAI Scheduler's order stated, the twin's rule labelled a
  simplification that picks the same victim. Engine behaviour unchanged.
- Sources: six entries → thirteen, all with `howRead: opened`.

## Sentences no source supports

No invented quotation was found. These sentences had no source or went
beyond theirs; each is corrected in the copy.

1. "It replaces the default Kubernetes scheduler for GPU workloads."
   (scheduler region and first stat). NVIDIA's repository says the opposite:
   it extends native scheduling "rather than replacing" it, and the
   fractions page says the scheduler "can work alongside other schedulers".
2. "The scheduling behaviour this twin models is described identically in
   both" the SaaS and self-hosted editions (catalog, supported offering).
   The first build read two pages in one edition and two in the other and
   compared neither pair. Replaced with what was compared in this pass: 2.26
   against 3.0.
3. "NVIDIA's documentation describes a grace period for standard and
   distributed training: by default a workload has 30 seconds ... up to 5
   minutes." The figures are for the exit-signal hook. The grace period
   paragraph gives none.
4. "Every workload is either safe from eviction or allowed to borrow. Not
   both." True through 2.26. Version 3.0's semi-preemptible mode splits one
   workload across the two.
5. The time-slicing entry presented strict and fair modes as the product's
   present behaviour. They are in the 2.26 page and not in 3.0.
6. "KAI Scheduler alone ... there is no user interface." Still unsourced. It
   is the twin's inference from the repository holding no UI component, and
   is left in place.

## Still unverified

- The fair-share values KAI would compute for this pool. The catalog's
  ratio argument uses quota as a stand-in and says so.
- That a reclaim evicts the minimum number of workloads. KAI's solver adds
  victims in order until a simulated placement succeeds; no document states
  minimality.
- Whether fractions and MIG may share a node in 3.0.
- The Community Product's NGC listing itself was not opened; its terms are
  taken from NVIDIA's post. The repository README gives the registry paths
  (`nvcr.io/nvidia/runai-oss`, `helm.ngc.nvidia.com/nvidia/runai-oss`).
- The SaaS edition's current version. Only its 2.26-era pages were read.
- (Added 2026-12-10, DCI-104.) Nothing behind the checkpointing day was read
  from a source. The 2-minute checkpoint write is an estimate chosen for the
  twin. The 250 minutes between reclaims is the trace's own single reclaim.
  The 50,000 hours between GPU failures is PhysicsAIFactory's illustrative
  default, copied by value. Young's and Daly's intervals are stated from
  their derivations and checked numerically against a renewal model
  (`backend/tests/test_checkpointing.py`); neither paper was opened. The
  page, the step descriptions and the tour label all three inputs as
  estimates.
