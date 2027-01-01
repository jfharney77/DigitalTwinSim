# Dell Data Search Engine: searches in notes thirty times shorter than the originals, and then opens thirty originals to make sure

- **Twin:** [`DellDataSearchEngine/`](../DellDataSearchEngine/README.md) · **Family:** platform · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerScaleMetadataIQ` answers questions about files, such as how old and how large, from an index. `DellDataLakehouse` sends a question to tables. This one looks for what a text means, and the idea is what that costs in memory.

## The idea

To find a text by its meaning, a machine turns each passage into a list of a thousand numbers and looks for the lists that lie closest to the question. For a hundred million passages these lists fill 410 GB, and they have to be in memory or it takes too long. The engine inside this product, Elasticsearch, has a trick. From each number it keeps one bit: large or small. The notes made that way are about thirty times shorter and fit into the memory of a modest server. They are also a little wrong. So the engine takes three times as many candidates as you asked for, fetches the full lists of those few from disk and sorts them properly. You wanted ten answers, and thirty originals were opened, out of a hundred million.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The Data Search Engine is a part of Dell's AI Data Platform, made with Elastic. Announced for the first half of 2026 | read from Dell, summarised ([news](https://www.dell.com/en-us/newsroom/announcements/dell-ai-data-platform-advancements-unlock-the-power-of-enterprise-data-to-accelerate-ai-outcomes)) |
| It works with MetadataIQ over files on PowerScale and ObjectScale, and takes in only what has changed | read from the same news |
| Elasticsearch shortens each number to a bit, with about 14 bytes for corrections for each passage, and takes three times as many candidates by default | read from Elastic, summarised ([BBQ settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/bbq)) |
| In Elastic's tests about 74% of the right answers with the notes alone, and above 90% with three times the candidates, on two different sets of texts | read from Elastic, summarised ([article](https://www.elastic.co/search-labs/de/blog/better-binary-quantization-lucene-elasticsearch)) |
| That Dell's product uses this setting | inferred, because it is Elasticsearch. To check with Dell before building |
| 100 million passages with 1,024 numbers of 4 bytes, and 5,000 passages looked at for each question | illustrative |

**Added up:** 1,024 x 4 = 4,096 bytes for an original, and 1,024 / 8 + 14 = 142 for a note. Times 100 million that is 409.6 GB and 14.2 GB, or 29 to 1. The web of links between the passages comes on top in both cases.

## The picture

- **How the platform fits together:** [Elastic's page on Dell](https://www.elastic.co/partners/dell), [the drawing](https://static-www.elastic.co/v3/assets/bltefdd0b53724fa2ce/blt7d3db88dca6c44b4/6afb952993c20a386931cdd0/diagram-dell-technologies-ai-data-platform.png).

The address comes from Elastic's page and not from Dell's; the drawing was not looked at. Pair the search engine and the storage under it. Show it live from there (skill, step 8). Do not copy it.

## The map

On the left a question. In the middle **a small bright box with the notes, drawn as strips of black and white squares**. Below it a large dark cellar with the originals, drawn as long strips in many shades. **Thirty thin lines go down into the cellar and thirty strips come up.** On the right the ten answers, in order. A scale compares the box and the cellar. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `notes`. **Ledger:** the 100,000,000 passages for one question: looked at as a note only, opened in the original, not looked at. The total is 100,000,000 on every step.

| Step | What happens | Note only / original / untouched | In memory |
|---|---|---|---|
| 1 | Every original is compared. The answer is exact and slow | 0 / 100,000,000 / 0 | 409.6 GB |
| 2 | A web of links leads to the 5,000 most likely ones | 0 / 5,000 / 99,995,000 | 409.6 GB |
| 3 | The same with notes. About seven of the ten answers are right | 5,000 / 0 / 99,995,000 | 14.2 GB |
| 4 | Thirty originals are opened, and the ten best of them are kept. About nine are right | 4,970 / 30 / 99,995,000 | 14.2 GB |
| 5 | A lawyer wants a hundred answers and not ten | 4,700 / 300 / 99,995,000 | 14.2 GB |

Step 4 makes the claim. Step 5 is the cost: what was saved in memory is paid for on the disk, with every answer more.

## Components, builds and tour

- **Categories:** reading files, cutting into passages, turning into numbers, notes and originals, web of links, sorting again, search by word, filter by what is known about a file, who may see what, graphics cards for building the index.
- **Builds:** A hospital with twenty years of letters, where nobody knows the words that were used. A parts store where people type a number, for which search by word is better.
- **Signature step:** `thirty-from-the-cellar`
- **Question:** The notes are wrong now and then. What saves the answer? A: longer notes. B: a second look at a few originals. C: a faster disk. Answer: B.

## Tests that only this twin has

- Passages add to 100,000,000 on every step.
- The number of originals opened is three times the number of answers asked for.
- Memory depends on the number of passages and never on the question.
- A right answer that the notes have missed can not come back in the second look.

## Open questions

- Whether Dell ships it now, and on which servers. The pages read name no hardware.
- The figures for right answers come from two different sets, so steps 3 and 4 must not be read as one measurement.
- Elastic can also keep the notes on disk. Then the third column of the table changes, and so does the idea.
