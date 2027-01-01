# DellProAIStudio

A twin of Dell Pro AI Studio. Its one idea: **One name for a language model on laptops with three makers' chips: each fetches the file made for its own chip, and where the shelf has none for that chip the same name brings nothing.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProAIStudio.md`](../product_specs/DellProAIStudio.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProAIStudio        # backend :8287, frontend :5460
```

Trace endpoint: `GET /api/fetch` (7 steps, the last 5 of them the act, `fetch`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-name-three-files` (`#tour/one-name-three-files`); the beat before it, `one-file`, carries the question.

## The act

The company's laptops, in laptops. The rows add to the last column on every step.

| Step | Label | It works | No file for this chip | Laptop too old | All laptops |
|---|---|---|---|---|---|
| 2 | One file for everybody | 500 | 400 | 100 | 1,000 |
| 3 | One name, three files | 900 | 0 | 100 | 1,000 |
| 4 | Dictation, and an empty place | 700 | 200 | 100 | 1,000 |
| 5 | Search needs only the ordinary chip | 900 | 0 | 100 | 1,000 |
| 6 | A program that needs all three | 700 | 200 | 100 | 1,000 |

Under the map the reader sets "The program needs" (6 choices) and "The laptops" (4 choices) and "How the file arrives" (2 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Dell's own list for version 1.1 agrees, and adds Phi-4-mini for AMD and Intel. Programs talk to it on the laptop as they would to OpenAI's service. [Dell support, What is Dell Pro AI Studio](https://www.dell.com/support/kbdoc/en-us/000286337/what-is-dell-pro-ai-studio), read 2026-12-30.
- It is described as "running on Intel or Qualcomm chipsets with an NPU minimum of 40 TOPS", on Windows 11 Pro or higher. The list beneath has AMD files too, so the page doesn't quite agree with itself. [Dell support, What is Dell Pro AI Studio](https://www.dell.com/support/kbdoc/en-us/000286337/what-is-dell-pro-ai-studio), read 2026-12-30.
- "There are no costs or fees associated with leveraging our models and tools." Language models need roughly 1 GB of memory for each billion parameters. [Dell Pro AI Studio](https://www.dell.com/en-uk/lp/dt/dell-pro-ai-studio), read 2026-12-30.

**Read elsewhere**

- Dell's catalogue, version 1.1, has Phi-3.5-mini for the AI part of Intel, AMD and Qualcomm chips. All three are fetched with the same command: "dpais model install --model phi3.5". [Dell Pro AI Studio, model catalogue](https://dell.github.io/dell-pro-ai-studio/model-catalog), read 2026-12-30.
- Whisper-small.en, which writes down speech, is listed for Qualcomm and Intel. There is no AMD file. Clip, which matches pictures with words, has the same gap. [Dell Pro AI Studio, model catalogue](https://dell.github.io/dell-pro-ai-studio/model-catalog), read 2026-12-30.
- Nomic-embed-text, which helps to search in documents, runs on the ordinary processor. There is one file for Arm, which Qualcomm's chips use, and one for x64, which Intel's and AMD's use. [Dell Pro AI Studio, model catalogue](https://dell.github.io/dell-pro-ai-studio/model-catalog), read 2026-12-30.
- Phi-3.5-mini has 3.8 billion parameters. [NVIDIA, model card of Phi-3.5-mini](https://docs.api.nvidia.com/nim/reference/microsoft-phi-3_5-mini), read 2026-12-31.

**Worked out from those**

- By Dell's rule of 1 GB for each billion, Phi-3.5-mini takes about 4 GB of memory while it runs.
- Phi-3.5 and the search model reach 500 + 200 + 200 = 900 laptops. Whisper reaches 500 + 200 = 700, and so does a program that needs all three.

**Chosen for this example**

- The company: 1,000 laptops, 500 with Intel, 200 with AMD and 200 with Qualcomm chips, and 100 older ones without a fast AI part. Also the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec has the search model work on all 1,000 laptops, because it uses the ordinary processor. Dell's article asks for a fast AI part for the product as a whole, so the twin counts 900 and leaves the 100 older ones out, and says that nobody has tried it.
- Models are compared by Dell's list for version 1.1. The catalogue page leaves out Phi-4-mini, so that model appears only in the panel and the options.
- Open: what a program sees when there is no file for its chip. An article of Dell's on failed installs turned out to be about files lying in the wrong folder, so it doesn't answer this.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the three figures add to 1000 on every step
- a program never reaches more laptops than its rarest model
- a file for one maker never counts on anothers chip
- the shelf is dells list for version 1 1
- the empty place is drawn empty whenever the shelf is shown
- with equal laptops one file reaches as many as the name

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
