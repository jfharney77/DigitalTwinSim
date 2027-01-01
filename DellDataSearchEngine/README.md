# DellDataSearchEngine

A twin of Data Search Engine. Its one idea: **A search by meaning over a hundred million passages that keeps notes 29 times shorter than the originals in memory, and opens thirty originals from disk to put ten answers in order; very large collections need more.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDataSearchEngine.md`](../product_specs/DellDataSearchEngine.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDataSearchEngine        # backend :8271, frontend :5444
```

Trace endpoint: `GET /api/notes` (7 steps, the last 5 of them the act, `notes`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `thirty-from-the-cellar` (`#tour/thirty-from-the-cellar`); the beat before it, `seven-of-ten`, carries the question.

## The act

Passages for one question, in passages. The rows add to the last column on every step.

| Step | Label | Looked at as a note only | Opened in the original | Not looked at | All passages |
|---|---|---|---|---|---|
| 2 | Compare with everything | 0 | 100,000,000 | 0 | 100,000,000 |
| 3 | Follow the links | 0 | 5,000 | 99,995,000 | 100,000,000 |
| 4 | Look at the notes only | 5,000 | 0 | 99,995,000 | 100,000,000 |
| 5 | Open thirty originals | 4,970 | 30 | 99,995,000 | 100,000,000 |
| 6 | A hundred answers, please | 4,700 | 300 | 99,995,000 | 100,000,000 |

Under the map the reader sets "Passages" (3 choices) and "Answers wanted" (4 choices) and "Originals opened for each answer" (4 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The Data Search Engine was made with Elastic and announced for the first half of 2026. It finds files on PowerScale and ObjectScale with MetadataIQ and takes in "only updated files". [Dell, AI Data Platform advancements](https://www.dell.com/en-us/newsroom/announcements/dell-ai-data-platform-advancements-unlock-the-power-of-enterprise-data-to-accelerate-ai-outcomes), read 2026-12-30.
- It "supports full-text and vector search". Dell's data engines run on a PowerEdge-based computer called DDAE660, with PowerScale or ObjectScale recommended for the files. [Dell Data Engines solution brief](https://www.delltechnologies.com/asset/en-us/products/storage/briefs-summaries/dell-data-engines-solution-brief.pdf), read 2026-12-30.

**Read elsewhere**

- "The Dell Data Search Engine, powered by Elasticsearch", with Elastic's highest price level. Elastic's article of March 2026 calls the joint offer available, and names up to 12 times the speed for building the index with graphics cards. [Elastic, Elastic and the Dell AI Data Platform](https://www.elastic.co/blog/elastic-dell-ai-data-platform), read 2026-12-30.
- A note turns each number into one bit, "plus an additional 14 bytes of corrective data". "If you request k:10, Elasticsearch retrieves 30 candidates for re-ranking." A newer setting keeps the notes on disk as well. [Elastic documentation, Better Binary Quantization](https://www.elastic.co/docs/reference/elasticsearch/index-settings/bbq), read 2026-12-30.
- Elastic's own tests: 74% of the right answers from notes alone on one set of texts, and above 90% with three times the candidates on another set of a million. On 138 million passages, 50 opened originals gave 70% and 200 gave 90%. Memory there fell from about 535 GB to about 19 GB. [Elastic Search Labs, Better Binary Quantization in Lucene and Elasticsearch](https://www.elastic.co/search-labs/de/blog/better-binary-quantization-lucene-elasticsearch), read 2026-12-30.
- "Each vector links to a few of its nearest neighbors, so a search can reach any vector in a few hops", and a question isn't compared with every one. The method is called HNSW. [Elastic, What is HNSW](https://www.elastic.co/what-is/hnsw), read 2026-12-31.
- The links have to be in memory too. Elastic reckons 4 bytes for each link, with 16 links for each passage unless something else is set. [Elastic documentation, Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search), read 2026-12-31.

**Worked out from those**

- 100 million x 16 x 4 bytes are 6.4 GB for the links. They come on top of the originals or the notes, and the figures on the map leave them out.
- An original is 1,024 x 4 = 4,096 bytes and a note 1,024 / 8 + 14 = 142, which is 29 to 1. For 100 million passages that is 409.6 GB and 14.2 GB.
- That Dell's product uses these notes, and keeps them in memory, follows from its being Elasticsearch. No Dell page read here says so. Ask before sizing a server.

**Chosen for this example**

- 100 million passages, 5,000 looked at for a question, a server with 256 GB, the thirty candidates and their order, and the customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's open question about notes on disk is settled for Elasticsearch: that setting exists and is the default at its highest price level. The act keeps the older layout with the notes in memory, which is the one Elastic measured, and the page says so.
- Elastic's test on 138 million passages needed 200 opened originals, and not 30, to get nine of ten answers right. The step after the signature step and the tour say this.
- The spec found no hardware. Dell's brief names the DDAE660, so the facts do too.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the rows are the story
- a note is 29 times shorter
- memory follows the passages and never the question
- three originals are opened for each answer
- what the notes missed does not come back

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
