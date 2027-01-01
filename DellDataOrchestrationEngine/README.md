# DellDataOrchestrationEngine

A twin of Data Orchestration Engine. Its one idea: **Software that lets a half-trained program sort ten thousand pictures and asks people only where it hesitates: they see far fewer, and never the ones where it is sure and wrong.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDataOrchestrationEngine.md`](../product_specs/DellDataOrchestrationEngine.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDataOrchestrationEngine        # backend :8301, frontend :5474
```

Trace endpoint: `GET /api/teach` (8 steps, the last 6 of them the act, `teach`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `sure-and-wrong-goes-to-nobody` (`#tour/sure-and-wrong-goes-to-nobody`); the beat before it, `quiet-week`, carries the question.

## The act

The 10,000 pictures, in pictures. The rows add to the last column on every step.

| Step | Label | Settled alone, right | Seen by people | Settled alone, wrong | All of them |
|---|---|---|---|---|---|
| 2 | People look at everything | 0 | 10,000 | 0 | 10,000 |
| 3 | A first program settles the easy ones | 5,700 | 4,000 | 300 | 10,000 |
| 4 | The second program needs less help | 8,050 | 1,800 | 150 | 10,000 |
| 5 | A third one loses, and nothing changes | 8,050 | 1,800 | 150 | 10,000 |
| 6 | The factory hangs up a new camera | 6,500 | 1,900 | 1,600 | 10,000 |
| 7 | Two hundred and fifty by lot | 6,299 | 2,150 | 1,551 | 10,000 |

Under the map the reader sets "Which week" (3 choices) and "Drawn by lot" (6 choices) and "One look takes" (3 choices). The page looks up one of 54 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Software that finds, labels and prepares documents, pictures, video and other data for AI, with "active learning and human-in-the-loop workflows". Announced for the first quarter of 2026. [Dell press release on the AI Data Platform, March 2026](https://investors.delltechnologies.com/news-events/press-releases/detail/90/dell-ai-data-platform-with-nvidia-supercharges-enterprise-ai-with-breakthrough-data-orchestration-and-storage-innovations), read 2026-12-30.
- It builds on Dataloop, a firm that Dell bought. [Dell, Powering Ground Truth for Agentic AI, March 2026](https://www.dell.com/en-us/blog/powering-ground-truth-for-agentic-ai-with-the-dell-data-orchestration-engine), read 2026-12-30.
- It connects data pipelines, model workflows and "human feedback loops". [Dell Data Orchestration Engine, solution brief](https://www.delltechnologies.com/asset/en-ph/products/storage/briefs-summaries/data-orchestration-engine-solution-brief.pdf), read 2026-12-30.

**Read elsewhere**

- "Set confidence thresholds for inferencing, sending only items with below-threshold accuracy to be annotated by humans." [Dataloop, Human in the Loop](https://dataloop.ai/platform/data-pipelines/build-custom-plugins/human-in-the-loop/), read 2026-12-30.
- As models improve, people look only at "edge-cases and random validation samples". [Dataloop, Human in the Loop](https://dataloop.ai/platform/data-pipelines/build-custom-plugins/human-in-the-loop/), read 2026-12-30.
- The ready-made loop: a model marks the raw pictures, people correct and review them, and a copy of the model is trained on the result. As delivered it seems to show people every picture. A step of your own code can filter them. [Dataloop's guide, Active Learning Pipeline](https://docs.dataloop.ai/docs/active-learning-pipeline), read 2026-12-30.
- Old and new model are tested on the same 10% of the pictures, which were kept aside for it. The new one takes over only if it wins. [Dataloop's guide, Active Learning Pipeline](https://docs.dataloop.ai/docs/active-learning-pipeline), read 2026-12-30.

**Worked out from those**

- At 10 seconds each, 10,000 pictures are 27.8 hours, 4,000 are 11.1, 1,800 are 5.0 and 1,900 are 5.3. After the new camera the program settles 8,100 alone, and 1,600 of them are wrong: 20%, against 1.8% before.
- Of 250 pictures drawn by lot from those 8,100, about 50 are wrong. Looking at them takes 42 minutes.

**Chosen for this example**

- The weld pictures, the ten seconds, and every share of right and wrong. No page gives figures for how often a sure program is wrong.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether sure answers may pass without a person. Dataloop's own page says that a threshold can be set for exactly that, while the ready-made loop in the guide seems to show people everything. The twin says that the split has to be set up.
- The spec asked whether a check by lot belongs to the product. The same page names random validation samples, so the twin has a sixth step of its own that draws 250 pictures by lot and shows what they find and cost.
- The guide and the page describe Dataloop's own service. No version of the engine as Dell ships it could be read.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every picture is counted once on every step
- the peoples hours come from what they see and nothing else
- a program that loses on the scales changes nothing
- the new camera hides from the queue
- only the lot brings a sure mistake to a person
- the lot finds ten times as many as in a normal week

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
