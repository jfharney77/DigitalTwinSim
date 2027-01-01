"""What the Dell Pro AI Studio twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The invented fleet, by the maker of the processor. "old" has no fast AI part.
INTEL, AMD, QUALCOMM, OLD = "intel", "amd", "qualcomm", "old"
MAKERS = (INTEL, AMD, QUALCOMM)
FLEET = {INTEL: 500, AMD: 200, QUALCOMM: 200, OLD: 100}
LAPTOPS = sum(FLEET.values())
#: Which maker's chips each model has a file for: Dell's list for version 1.1.
SHELF = {
    "Phi-3.5": {INTEL, AMD, QUALCOMM},
    "Phi-4-mini": {INTEL, AMD},
    "Whisper": {INTEL, QUALCOMM},
    "Nomic": {INTEL, AMD, QUALCOMM},
    "Clip": {INTEL, QUALCOMM},
}

_LIST = ("Dell Pro AI Studio, model catalogue", "https://dell.github.io/dell-pro-ai-studio/model-catalog")
_WHAT = ("Dell support, What is Dell Pro AI Studio", "https://www.dell.com/support/kbdoc/en-us/000286337/what-is-dell-pro-ai-studio")
_PAGE = ("Dell Pro AI Studio", "https://www.dell.com/en-uk/lp/dt/dell-pro-ai-studio")

FACTS = [
    from_other("Dell's catalogue, version 1.1, has Phi-3.5-mini for the AI part of Intel, AMD and Qualcomm chips. All three are fetched with the same command: \"dpais model install --model "
               "phi3.5\".", *_LIST, "2026-12-30"),
    from_other("Whisper-small.en, which writes down speech, is listed for Qualcomm and Intel. There is no AMD file. Clip, which matches pictures with words, has the same gap.", *_LIST, "2026-12-30"),
    from_other("Nomic-embed-text, which helps to search in documents, runs on the ordinary processor. There is one file for Arm, which Qualcomm's chips use, and one for x64, which "
               "Intel's and AMD's use.", *_LIST, "2026-12-30"),
    from_dell("Dell's own list for version 1.1 agrees, and adds Phi-4-mini for AMD and Intel. Programs talk to it on the laptop as they would to OpenAI's service.", *_WHAT, "2026-12-30"),
    from_dell("It is described as \"running on Intel or Qualcomm chipsets with an NPU minimum of 40 TOPS\", on Windows 11 Pro or higher. The list beneath has AMD files too, so the "
              "page doesn't quite agree with itself.", *_WHAT, "2026-12-30"),
    from_dell("\"There are no costs or fees associated with leveraging our models and tools.\" Language models need roughly 1 GB of memory for each billion parameters.", *_PAGE, "2026-12-30"),
    from_other("Phi-3.5-mini has 3.8 billion parameters.",
               "NVIDIA, model card of Phi-3.5-mini", "https://docs.api.nvidia.com/nim/reference/microsoft-phi-3_5-mini", "2026-12-31"),
    worked_out("By Dell's rule of 1 GB for each billion, Phi-3.5-mini takes about 4 GB of memory while it runs."),
    illustrative("The company: 1,000 laptops, 500 with Intel, 200 with AMD and 200 with Qualcomm chips, and 100 older ones without a fast AI part. Also the two customers."),
    worked_out("Phi-3.5 and the search model reach 500 + 200 + 200 = 900 laptops. Whisper reaches 500 + 200 = 700, and so does a program that needs all three."),
]

#: What was built differently from product_specs/DellProAIStudio.md, and why.
CHANGES = [
    "The spec has the search model work on all 1,000 laptops, because it uses the ordinary processor. Dell's article asks for a fast AI part for the product as a whole, so the twin counts "
    "900 and leaves the 100 older ones out, and says that nobody has tried it.",
    "Models are compared by Dell's list for version 1.1. The catalogue page leaves out Phi-4-mini, so that model appears only in the panel and the options.",
    "Open: what a program sees when there is no file for its chip. An article of Dell's on failed installs turned out to be about files lying in the wrong folder, so it "
    "doesn't answer this.",
]
