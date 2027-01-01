# DellEnterpriseHub

A twin of Dell Enterprise Hub. Its one idea: **A site that gives a model, a server and tested settings, and counts only answers that come in time: the same server is good for 1,024 people with short questions and 128 with long texts.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellEnterpriseHub.md`](../product_specs/DellEnterpriseHub.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellEnterpriseHub        # backend :8307, frontend :5480
```

Trace endpoint: `GET /api/serve` (7 steps, the last 5 of them the act, `serve`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `late-does-not-count` (`#tour/late-does-not-count`); the beat before it, `two-counters`, carries the question.

## The act

What becomes of the crowd, in people. The rows add to the last column on every step.

| Step | Label | Answered in time | Answered too late | Asked to wait | People who ask at the same moment |
|---|---|---|---|---|---|
| 2 | Everybody is let in | 0 | 512 | 0 | 512 |
| 3 | A gate at 256 | 256 | 0 | 256 | 512 |
| 4 | The setting for many people | 512 | 0 | 0 | 512 |
| 5 | Now everybody sends a long contract | 128 | 0 | 384 | 512 |
| 6 | Four servers for the same crowd | 512 | 0 | 0 | 512 |

Under the map the reader sets "Setting" (3 choices) and "Servers" (4 choices) and "Each server lets in" (5 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- In an earlier test Dell tried 1 to 500 people at once. 500 can be done, but the effect on speed was "too dramatic to be useful". [Dell Info Hub, Inference Performance Optimizations Explained](https://www.dell.com/en-us/infohub/articles/dell-enterprise-hub-inference-performance-optimizations-explained), read 2026-12-30.
- In its example a token counts as good if it comes in less than 50 ms. Beyond the good range the time rose quickly to 200 ms. [Dell Info Hub, Inference Performance Optimizations Explained](https://www.dell.com/en-us/infohub/articles/dell-enterprise-hub-inference-performance-optimizations-explained), read 2026-12-30.

**Read elsewhere**

- The site offers open language models with a tested set-up for certain Dell machines. It is built with Hugging Face, and lists nine kinds of accelerator from NVIDIA, AMD and Intel. [Dell Enterprise Hub, start page](https://dell.huggingface.co/), read 2026-12-30.
- Goodput is "the number of served requests per second a deployment can sustain while still meeting the service level objectives". [Hugging Face blog, Dell Enterprise Hub at Dell Tech World 2026](https://huggingface.co/blog/balaatdell/dell-enterprise-hub-at-dell-tech-world-2026), read 2026-12-30.
- On most NVIDIA cards there are three settings to pick from: balanced, high concurrency and long context. Not every model has been tuned for every machine. [Hugging Face blog, Dell Enterprise Hub at Dell Tech World 2026](https://huggingface.co/blog/balaatdell/dell-enterprise-hub-at-dell-tech-world-2026), read 2026-12-30.
- For NVIDIA H100 the site's table gives 256 virtual users for balanced, 1,024 for high concurrency and 128 for long context. For L40s it is 128, 1,024 and 64, for H200 and B300 512, 2,048 and 128. [Dell Enterprise Hub documentation, Goodput Scenarios](https://dell.huggingface.co/docs/optimized-deployments/goodput-scenarios), read 2026-12-30.
- The same table gives the size of the questions on H100: 256 to 8,192 tokens for balanced, 32 to 2,048 for high concurrency, 8,192 to 12,000 for long context. [Dell Enterprise Hub documentation, Goodput Scenarios](https://dell.huggingface.co/docs/optimized-deployments/goodput-scenarios), read 2026-12-30.
- For the small desk machine with GB10 there is one setting, tried with 4 virtual users and questions of 2,048 to 32,768 tokens. On H200 and B300 the setting for long texts goes up to 32,000 tokens. [Dell Enterprise Hub documentation, Goodput Scenarios](https://dell.huggingface.co/docs/optimized-deployments/goodput-scenarios), read 2026-12-30.
- One command shows on which machines a model has been tested, and another gives the line that starts it. [Dell Enterprise Hub documentation, Quick start](https://dell.huggingface.co/docs/dell-ai/quickstart), read 2026-12-30.
- A token is about three quarters of an English word, so 100 tokens are about 75 words. [OpenAI help, What are tokens and how to count them](https://help.openai.com/en/articles/4936856-what-are-tokens-and-how-to-count-them), read 2026-12-31.

**Worked out from those**

- 12,000 tokens are about 9,000 words, or 18 pages of 500 words.
- At 50 ms a word an answer of 200 words takes 10 seconds, and at 200 ms it takes 40.

**Chosen for this example**

- The crowd of 512, that everybody is late once a server has more people than its setting was tried with, and that a second server serves as many as the first.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec invented 120, 200 and 40 people for the three settings, because no figures had been found. The site's documentation has a table, so the twin uses its numbers for NVIDIA H100: 256, 1,024 and 128.
- With these numbers one server with the setting for many people serves the whole crowd, so the second server moved to the last step, where four are needed for long texts. The crowd is 512 and not 500, so that a square can stand for four people.
- The signature step is the first one of the act, where everybody is let in and nobody is served in time. The spec put its claim on the step after it.
- The table gives the number of people and the size of the texts, and no time in milliseconds. The limit of 50 ms comes from an older article of Dell's, about a different test. Read the two together with that in mind.
- The table is for a kind of accelerator and not for one model. What a single model reaches on a single machine has to be measured.
- Whether the people at the gate wait or are turned away wasn't found. The map says that they wait.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for the whole crowd
- the numbers are the ones in the table
- a late answer never raises the second counter
- letting in more than the setting is good for never helps
- a pair that nobody has tried has no number
- long texts take four servers where short questions take one
- the reader can find the notch at which the counter falls

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
