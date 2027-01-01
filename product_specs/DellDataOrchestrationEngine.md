# Dell Data Orchestration Engine: asks people only about what it is unsure of, and so never hears where it is surely wrong

- **Twin:** [`DellDataOrchestrationEngine/`](../DellDataOrchestrationEngine/README.md) · **Family:** platform · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellDataLakehouse` sends a question to where the data lies. The specs for `DellDataProcessingEngine` and `DellDataSearchEngine` cut up tables and find documents, in the same platform. This engine has people in the middle of its work, and the twin counts what they get to see.

## The idea

A factory has ten thousand pictures of welds and wants a program that finds the bad ones. Somebody has to teach it, and teaching means that a person looks at pictures and says good or bad. Ten thousand of them is a week that nobody has. So a first program, half trained, looks at everything beforehand. Where it is sure, its answer stands. Where it hesitates, a person decides, and those answers are the next lesson. The second program hesitates less, and people see fewer pictures and only the hard ones. That is the gain, and it is a large one. The gap is easy to miss. A mistake made with full confidence goes to nobody. When something changes, for example a new camera, the program can be sure and wrong a thousand times, and the queue in front of the people looks as short as ever.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The engine brings data in, prepares it and hands it on, for documents, pictures, video, sound and sensors. It is built on Dataloop, a firm that Dell bought | read from Dell, summarised ([blog, March 2026](https://www.dell.com/en-us/blog/powering-ground-truth-for-agentic-ai-with-the-dell-data-orchestration-engine)) |
| It "connects data pipelines, model workflows, and human feedback loops" | read from Dell, summarised ([solution brief](https://www.delltechnologies.com/asset/en-ph/products/storage/briefs-summaries/data-orchestration-engine-solution-brief.pdf)) |
| A ready-made loop: a model marks the raw pictures, people correct and review them, a copy of the model is trained on the result | read in the guide, summarised ([Dataloop's guide](https://docs.dataloop.ai/docs/active-learning-pipeline)) |
| New and old model are tested on the same pictures, 10% of them that were kept aside, and the new one takes over only if it wins | read in the same guide |
| The guide speaks of picking "uncertain or valuable" examples and gives no threshold. A step with code of your own can sort the pictures after the model has looked | read in the same guide |
| Ten seconds for a picture, and all shares of right and wrong | illustrative |

**Added up:** 10,000 pictures at 10 seconds are 27.8 hours. 4,000 are 11.1 hours and 1,800 are 5.0. In step 3 the machine settles 8,200 alone, and 150 of those are wrong, which is 1.8%. In step 5 it settles 8,100, and 1,600 are wrong, which is 20%. People work 5.3 hours there and notice nothing.

## The picture

Dell's [page](https://www.dell.com/dataorchestration) shows a chain of small signs, from taking in to serving. They were not looked at, and none was described as showing people at work. Use a drawing of the loop, and say that it is drawn. Do not copy anything.

## The map

A belt with pictures comes from the left and runs under a lamp, the model. Behind it the belt splits. **A wide lane goes straight on into a store, and nobody stands beside it. A narrow lane bends off to a table where two people sit.** From the table a third lane leads back under the lamp, for the next lesson. At the lamp stand two models on a pair of scales. **Now and then a picture on the wide lane is red, and the red shows only to whoever looks at the twin.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `teach`. **Ledger:** the 10,000 pictures: settled by the machine and right, looked at by people, settled by the machine and wrong. The total is 10,000 on every step.

| Step | What happens | Right alone / seen by people / wrong alone | Hours of people |
|---|---|---|---|
| 1 | No model yet. People look at everything | 0 / 10,000 / 0 | 27.8 |
| 2 | A first model settles what it is sure of | 5,700 / 4,000 / 300 | 11.1 |
| 3 | It has learned from the corrections, and the new one wins on the scales | 8,050 / 1,800 / 150 | 5.0 |
| 4 | Another round. This time the new one loses, and the old one stays | 8,050 / 1,800 / 150 | 5.0 |
| 5 | The factory hangs up a new camera | 6,500 / 1,900 / 1,600 | 5.3 |

Step 3 makes the claim: a fifth of the work and half of the mistakes of the step before. Step 5 is the cost. The people have hardly more to do than before, so nothing warns them. What helps is a handful of pictures drawn by lot from the wide lane, and that costs hours again.

## Components, builds and tour

- **Categories:** raw store, model, sorting, table for people, review, checked store, training, scales, picture drawn by lot.
- **Builds:** Weld pictures from one hall, all alike. Papers from forty offices, where new forms turn up every week and drawing by lot is worth its price.
- **Signature step:** `sure-and-wrong-goes-to-nobody`
- **Question:** The queue in front of the people is as short as last week. What does that tell you about the mistakes? A: they are as few as last week. B: there are none. C: nothing. Answer: C.

## Tests that only this twin has

- The three figures add to 10,000 on every step.
- Hours of people come from the middle figure and ten seconds, and from nothing else.
- A model that loses on the scales never changes the figures.
- A picture that is settled alone and wrong is never shown to a person, unless it is drawn by lot.

## Open questions

- Does the ready-made loop let sure answers pass, or do people see everything the model has marked? The guide reads like the second. Then the split has to be built, and the twin should say so.
- Does the guide describe the version that Dell ships? It uses a short name for Dell's engine, and no version was read.
- Is a check by lot part of the product? None was read.
