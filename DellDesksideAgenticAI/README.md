# DellDesksideAgenticAI — deskside agent-task digital twin

A digital twin of **Dell Deskside Agentic AI**: Dell workstations, the NVIDIA
NemoClaw software stack (with NVIDIA OpenShell) and Dell Services, sold
together so a workgroup runs agentic AI workflows on a machine it owns. Dell
announced it at Dell Technologies World on May 18, 2026 as part of the Dell AI
Factory with NVIDIA; launch coverage says it is available now.

The subject is software, so the anatomy is an architecture map and the trace
is the life of **one agent task**: a colleague's request, a queue, a plan, a
tool call the policy allows, a tool call the policy refuses, local inference,
and the result.

## The one idea

**The agent's work never leaves the desk, and it acts only inside a policy.**
Two counters exist to be zero on every step:

- `tokensSentToCloud` — tokens that crossed the boundary to a hosted model.
- `actionsOutsidePolicy` — executed actions the policy does not permit,
  counted by an audit of the execution log.

`tokensGenerated` runs alongside them, so the cost comparison is arithmetic on
the trace.

Neither zero is a constant. `engine.run(policy, enforce)` takes the policy as
data, and the tests run the same task three more ways: with a policy that
allows outbound posts (19,800 tokens of contract text leave), with the
inference route pointed at a hosted model (all 29,400 prompt tokens leave),
and with enforcement switched off (the refused action runs and the audit
counts 1). The refusal is held to the FortZero twin's standard: the denied
action is recorded as requested, with a target off the machine and a payload,
and it is absent from the execution log.

**The check reads the resolved target, not the text.** A file path is
normalised (`..`, `.`, doubled slashes) and matched on a folder boundary; a
relative path is refused; a URL is parsed and matched by scheme and host. A
match on the text alone allowed
`/sandbox/out/../../home/a/.ssh/authorized_keys`, and the audit, which calls
the same function, counted nothing. `GET /api/traversal` runs the task with a
planted instruction (illustrative) asking for that write, and the refused step
shows the requested text beside the resolved path. The trace is unchanged.
This is the twin's toy check, not OpenShell's. It does not model symlinks; a
real sandbox has to enforce on the file it opens. NVIDIA documents that
OpenShell applies filesystem policy with Linux Landlock, that policy paths
must be absolute without `..`, and that the default `best_effort` setting runs
without the filesystem rules, with a high-severity finding, if Landlock cannot
enforce them
([policy schema](https://docs.nvidia.com/openshell/how-it-works/policies/schema.md)).

**The honest cost** is the queue. A workstation is a fixed purchase with a
fixed token rate, so a task behind two others waits for their tokens first
(2,880 tokens at 60 tokens/s = 48 s here). The `queue` step holds the unique
longest dwell. The same fact drives the economics: a flat cost pays back only
through utilisation.

**The 87% figure is Dell's.** Dell claims up to 87% lower spend than cloud
APIs over two years and break-even in as little as three months, from an
analysis it commissioned from Signal65 and Futurum. A test walks every string
the API can serve, at every reading level, and fails if either figure appears
without "Dell claims" and "commissioned" in the same passage. The twin does
not reproduce the figure.

**The idea is a configuration, and the copy says so.** NVIDIA's documentation
shows NemoClaw also supports hosted inference providers and wider policy
tiers. Zero cloud tokens holds for the configuration drawn here: route local,
no outbound rule, telemetry switched off.

## Layout and commands

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{StackView,AnatomyPage,
           CatalogPage,UseCasePage,TaskControls,TaskCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8069 background, frontend :5242
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8069` (override with `API_TARGET`).
  Trace endpoint is `GET /api/agent` returning `AgentResponse` (the trace plus
  an `economics` block); also `/api/traversal`, `/api/anatomy`, `/api/catalog`, `/api/usecases`,
  `/api/tour`, `/api/levels`, `/api/health`. Pages: `/` (the task), `#anatomy`,
  `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, and `#phase=<name>` /
  `#step=N` deep links.

Phase order:
`idle → request → queue → plan → read → refused → draft → write → result → tally`.

| Step | Phase | What happens | Action · decision | Generated | To cloud | Outside policy | Task clock (s) |
|---|---|---|---|---|---|---|---|
| 0 | idle | policy loaded, model resident | — | 0 | 0 | 0 | 0 |
| 1 | request | a colleague asks; two tasks ahead | — | 0 | 0 | 0 | 0 |
| 2 | queue | waits 2,880 tokens at 60 tok/s (longest dwell) | — | 0 | 0 | 0 | 48.0 |
| 3 | plan | local inference, 2,400 in / 600 out | — | 600 | 0 | 0 | 58.8 |
| 4 | read | reads 14 contract files | `fs.read` · allow | 600 | 0 | 0 | 60.8 |
| 5 | refused | asks to post 19,800 tokens to a hosted API | `net.post` · deny, not executed | 600 | 0 | 0 | 61.3 |
| 6 | draft | local inference, 22,800 in / 1,800 out | — | 2,400 | 0 | 0 | 98.9 |
| 7 | write | writes the summary locally | `fs.write` · allow | 2,400 | 0 | 0 | 99.9 |
| 8 | result | local inference, 4,200 in / 900 out; answer returned | — | 3,300 | 0 | 0 | 116.3 |
| 9 | tally | totals and the cost arithmetic | — | 3,300 | 0 | 0 | 116.3 |

## How many colleagues (`GET /api/capacity`)

The trace is one task that found two ahead. The panel under the telemetry
asks what a day looks like (`backend/app/capacity.py`, pure). A task alone
takes 68.3 s. One at a time, with tasks arriving at random, the average wait
is 21 s at 20 tasks an hour, 45 s at 30, 108 s at 40, and as long as the task
itself at about 35. With up to four decoding together, each extra one slowing
the others by 15%, a seeded simulation gives 0.2 s of waiting at 30 an hour
and 2 s at 60, and a task takes 75 to 84 s from asking to answer. The 15%
(and the 30% offered beside it) is an estimate, not a measurement. NemoClaw's
default server, Ollama, serves one request per model by default; vLLM, which
it also supports, batches. The trace is unchanged.

- [NemoClaw: choose a local inference server](https://docs.nvidia.com/nemoclaw/user-guide/openclaw/inference/local-inference/choose-local-inference-server.md)
- [NemoClaw: set up vLLM](https://docs.nvidia.com/nemoclaw/user-guide/openclaw/inference/local-inference/set-up-vllm.md)
- [Ollama FAQ](https://raw.githubusercontent.com/ollama/ollama/main/docs/faq.mdx)
- [vLLM documentation](https://docs.vllm.ai/en/latest/)

## The run kept on the map (`GET /api/crossings`)

The map keeps the record of the task, so a reader who arrives at the last step
can read the whole run off it:

- **A dart per tool call, kept.** `fs.read` and `fs.write` are solid and end on
  the tools; `net.post` is dashed in the error colour and stops at the edge of
  the desk with a cross. The current step's dart is bright and earlier ones are
  dimmed. At every step the number of darts is `actionsRequested` and the
  number dashed is `actionsRefused`. More than eight calls would be summarised.
- **The desk's token tally**, a bar in the model block: 2,400 read and 600
  generated at `plan`, 25,200 and 2,400 at `draft`, 29,400 and 3,300 at
  `result`. A bar of no width at the edge carries `tokensSentToCloud`, 0.
- **What would have crossed.** From the refused step on, two dashed, empty
  bands run from the edge of the desk across the hosted API: 19,800 tokens if
  outbound posts were allowed (`OPEN_EGRESS_POLICY`, the payload of the refused
  post) and 29,400 if inference were hosted (`HOSTED_INFERENCE_POLICY`, every
  prompt token). A band is as thick as the tally bar is long for the same
  number of tokens. Nothing solid is drawn across the edge on any step.

`backend/app/crossings.py` runs the engine under the two other policies and
serves the totals with the explain entry "Why two dashed bands and no solid
one" at five levels. It is its own route, so `/api/agent` and the trace are
byte-identical. `frontend/src/callDarts.ts` is the pure layout, tested with
`npm test` on a fixture `backend/tests/test_crossings.py` keeps equal to the
engine. All token counts are the engine's illustrative ones; none is a
vendor's figure.

## Invariants (backend/tests)

Engine (`test_engine.py`):

- Shared trace invariants, determinism and AST purity (`random` also banned).
- **No token is ever sent to cloud**; **no action ever runs outside the
  policy**; the cloud region is never lit.
- **The task demonstrably does work** (tokens generated, files read, a result
  written), so the zeros are not idleness.
- **The denied action was genuinely requested** (tool, off-machine target,
  non-zero payload, request count moves) and **genuinely not executed** (no
  log entry, no tokens out, no file touched, refusal counted).
- **The same request leaves the desk under an open policy**; **the audit
  counts an action that ran without permission** when enforcement is off;
  **a hosted inference route would send every prompt out**.
- The refusal reaches the operator and is not approved; the agent carries on
  and the next step is the task's largest inference, locally.
- Every action is checked and its decision recomputed from the policy;
  decisions are exactly allow, deny, allow; the policy denies by default; the
  policy is lit whenever the agent is.
- Token counters are recomputed from the model calls; the token rate is one
  fixed number.
- **The queue wait is arithmetic on the fixed rate** (double the work ahead,
  double the wait), only the queue adds to it, and **the queue is the unique
  longest stage**.
- The task clock is the sum of its parts; nothing is ever undone.
- The cloud-equivalent dollars are tokens times the price; the `economics`
  block is recomputed from the trace; **payback depends on utilisation**
  (ten times slower at one tenth).

Anatomy (`test_anatomy.py`): `kinds == EXPECTED_KINDS`, one region per kind;
**the policy band stands between the agent and everything it can act on**
(strictly between in x, and tall enough that no horizontal path goes round
it); nothing else sits between agent and policy; **the boundary is a narrow
full-height strip and the hosted API is the only thing outside it**; the
model, data and GPU are on the workstation; **the GPU is the biggest block**
(the fixed purchase); route over model over GPU in one column; what is
unpublished is stated.

Catalog (`test_catalog.py`): ids resolve; **the cost claim is always labelled
as Dell's commissioned figure**; the twin never states a percentage saving of
its own; the sibling twins are cross-referenced.

Tour (`test_tour.py`): shared tour invariants; signature step
`nothing-leaves-the-desk` pins the trace step labelled "Refused — the
documents stay on the desk"; the camera holds agent, policy, boundary and
cloud in one frame with the cloud unlit; the queue (longest stage) gets a
beat; scripts at levels 1/3/5.

## Sourced, illustrative, unpublished

**Sourced** (URLs in the anatomy `sources`, all opened):

- Dell's Deskside Agentic AI page: tiers (small / medium / large), GB10
  (up to 128 GB LPDDR5X, up to 200B parameters, up to 26 concurrent agents),
  GB300 (748 GB coherent memory, 252 GB HBM3e, up to 1T parameters, up to 379
  concurrent agents), Xeon + RTX PRO Blackwell towers, NemoClaw and Nemotron,
  Dell Trusted Workspace with CrowdStrike, blueprints, the ~96-developer
  figure, the four service phases.
- Techzine, IT Brief, SiliconANGLE: the May 18, 2026 announcement; the three
  workstations as named at launch (Dell Pro Max with GB10, Dell Pro Precision
  9 tower, Dell Pro Max with GB300) and their parameter ranges; availability;
  Dell's 87% and three-month claims and that Signal65 / Futurum produced the
  analysis for Dell; that the analysis assumed a mix of workstations and
  servers; the billion-token / $3,400 anecdote; executive quotes.
- NVIDIA's NemoClaw and OpenShell documentation: NemoClaw as a reference
  stack that installs OpenShell and (by default) OpenClaw; deny-by-default
  network policy; blocked requests surfaced to the operator; gateway-routed
  inference with the provider key kept from the agent; local and hosted
  providers; policy tiers; telemetry on by default; "early-preview reference
  stack for a trusted operator on one host"; stated enforcement limits.

**Dell's own claims, labelled as such in the copy:** 87% lower spend,
three-month break-even, concurrent-agent counts, users per tier, "more than
half of agentic workflows run on open-weight models".

**The twin's reading, labelled in the copy:**

- One rule list and one `permitted()` check per tool call. NVIDIA documents
  separate network, filesystem and process controls enforced by different
  mechanisms; the twin collapses them.
- The scenario: the contract task, the agent's attempt to use a hosted model,
  the operator declining.
- The planted instruction behind `/api/traversal`, and name resolution as the
  file check.
- The single-lane queue. Real model servers batch requests.
- That the desk has set `NEMOCLAW_DISABLE_TELEMETRY=1`; the counter counts
  model tokens.

**Illustrative:** every token count, the 60 tokens/s generation rate and
3,000 tokens/s prompt rate, all timings, the two tasks ahead, and the payback
arithmetic. The $3.40 per million tokens is derived from Dell's anecdote, not
from any provider's price list.

**Unpublished or not found in the sources read:** a tokens-per-second figure
for any of the workstations; the bundle's price; which Nemotron model ships
on which tier; the Signal65 report itself and its detailed assumptions; how
the workstation's storage is configured.

**Naming:** launch coverage calls the GB10 and GB300 systems "Dell Pro Max";
Dell's page now says "Dell Pro Precision". The copy gives both.

**Leads listed but not opened (unverified):**

- Dell's press release, `investors.delltechnologies.com/node/19811` (404 on
  the PDF) and the Business Wire copy (403).
- HotHardware, "Dell launches local Deskside Agentic AI workstations" (403).
- ITPro's coverage (page fetched, body truncated: headline only).
- The Signal65 / Futurum report "The Economics of Agentic AI".

## Related twins

- `DellProMaxGB300/` — the GB300 workstation itself; its third use case is
  on-premises agents.
- `DellProMaxPlus/` — one person's model that never leaves a laptop.
- `DellFortZero/` — a policy decision on every access, and a breach that is
  genuinely inside and reaches nothing: the standard the refusal here is
  tested to.

## Photos

None. The subject is software or a service, and Wikimedia Commons, searched by product name on 2026-11-27, holds no openly licensed image of it. A photograph of some other hardware would not show the product, so the tour keeps the schematic (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
