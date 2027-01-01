# Dell Pro AI Studio: asks for a model by name and gets a different file on every kind of laptop

- **Twin:** [`DellProAIStudio/`](../DellProAIStudio/README.md) · **Family:** platform · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `NvidiaNIM` starts one model's container on a server and picks a profile for the graphics cards it finds. `DellProMaxPlus` mentions this product in a line of its catalogue. Here a whole company's laptops are the subject, with processors from three makers that can't run each other's files.

## The idea

A small language model can run on a laptop without the internet, on a part of the processor made for it. Intel, AMD and Qualcomm each build that part their own way, and a model prepared for one is useless on another. Somebody who writes a program for the whole company would have to prepare the model three times and find out on every machine which one fits. Here the program asks for "phi3.5" and nothing else, and each laptop fetches the version made for its chip. The name is the same everywhere, but the shelf behind it is not. One chip has the model for writing and lacks the one for dictation, and a program that needs both works only where both exist.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Phi-3.5-mini comes in versions for the AI part of Qualcomm, AMD and Intel chips, all fetched with the same command | read from Dell, summarised ([model catalogue](https://dell.github.io/dell-pro-ai-studio/model-catalog)) |
| Whisper-small.en, which writes down speech, comes for Qualcomm and Intel. No AMD version is listed | read from the same page, and the same in the list for version 1.1 in [Dell's article](https://www.dell.com/support/kbdoc/en-us/000286337/what-is-dell-pro-ai-studio) |
| Nomic-embed-text, which helps to search in documents, runs on the ordinary processor, on Arm and on x64 | read from the catalogue |
| Programs talk to it on the laptop itself, in the same way as they would talk to OpenAI's service | read from Dell's article |
| Models made for the AI part need one with 40 TOPS or more. Language models need about 1 GB of memory for each billion parameters | read from Dell, summarised ([product page](https://www.dell.com/en-uk/lp/dt/dell-pro-ai-studio)) |
| No licence fee for the prepared models. Windows 11 Pro or higher | read from the same page |
| The lists don't agree in all points. The article has Phi-4-mini for AMD and Intel, the catalogue read here does not | read from both |
| Laptops without a fast AI part can still use the search model | inferred from "CPU" in the catalogue. To check with Dell before building |
| 1,000 laptops: 500 Intel, 200 AMD, 200 Qualcomm, 100 older ones without a fast AI part | illustrative |

**Added up:** 500 + 200 + 200 + 100 = 1,000. Phi-3.5 runs on 900 of them, Whisper on 700, the search model on all 1,000. A program that needs all three runs on 700. Phi-3.5 has 3.8 billion parameters, so by Dell's rule it takes about 4 GB of memory.

## The picture

Software has no front to photograph, and Dell's page shows only people at work. Use a drawn shelf, and say that it is drawn. Take the names of the models from the catalogue. Show them live from Dell (skill, step 8). Do not copy anything.

## The map

At the left a program with **one word in a speech bubble, the name of a model**. In the middle a shelf with a board for each model and three compartments on every board, for Intel, AMD and Qualcomm. **Behind the same name stand three boxes of different shape, and one compartment is empty.** At the right the thousand laptops in four groups, each with a slot that only one shape fits. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `fetch`. **Ledger:** 1,000 laptops: it works, nothing on the shelf for this chip, no suitable part in the laptop. The total is 1,000 on every step.

| Step | What happens | Works / none for this chip / no suitable part |
|---|---|---|
| 1 | Without the product. A developer prepares the writing model on an Intel laptop and sends that file to everybody | 500 / 400 / 100 |
| 2 | With it. Everybody runs the same command, and three different files arrive | 900 / 0 / 100 |
| 3 | The same for dictation. The AMD compartment is empty | 700 / 200 / 100 |
| 4 | The search model, which runs on the ordinary processor | 1,000 / 0 / 0 |
| 5 | A program that writes, listens and searches. It reaches as far as its narrowest part | 700 / 200 / 100 |

Step 2 makes the claim. Step 3 is the cost: the developer no longer has to know the chip, and so may not notice that two hundred colleagues get an error.

## Components, builds and tour

- **Categories:** program, local service, catalogue, model versions, AI part, ordinary processor, memory, distribution by IT.
- **Builds:** An authority with laptops from four purchases, all three makers among them. A small office with ten equal laptops, where one file would do.
- **Signature step:** `one-name-three-files`
- **Question:** The same command runs on an Intel laptop and on a Qualcomm laptop. What is installed? A: the same file. B: a different file with the same name. C: a link to a server. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- A program never reaches more laptops than its rarest model does.
- No version for one maker ever counts as working on another's chip.
- A model that runs on the ordinary processor is never refused for want of a fast AI part.

## Open questions

- What does a program see when the shelf has nothing for its chip: an error, or a slower version on the ordinary processor?
- The catalogue changes. The matrix has to be read again on the day of building, with its version number written down.
- Can it be installed at all on a laptop whose AI part has fewer than 40 TOPS?
