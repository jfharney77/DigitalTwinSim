"""What the Dell Enterprise Hub twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: "Virtual users" in the site's own tables: how many people at once each setting was tried with, by accelerator.
TRIED = {
    "L40s": {"balanced": 128, "many": 1024, "long": 64},
    "H100": {"balanced": 256, "many": 1024, "long": 128},
    "H200": {"balanced": 512, "many": 2048, "long": 128},
    "B300": {"balanced": 512, "many": 2048, "long": 128},
    "GB10": {"performance": 4},
}
#: The machine of the story and its three settings.
MACHINE = "H100"
#: Milliseconds for each word: the limit in Dell's example, and what came of too many people.
GOOD_MS, SLOW_MS = 50, 200
#: Invented: the crowd, and the length of one answer.
PEOPLE = 512
ANSWER_WORDS = 200

_TABLES = ("Dell Enterprise Hub documentation, Goodput Scenarios", "https://dell.huggingface.co/docs/optimized-deployments/goodput-scenarios")
_START = ("Dell Enterprise Hub, start page", "https://dell.huggingface.co/")
_POST = ("Hugging Face blog, Dell Enterprise Hub at Dell Tech World 2026", "https://huggingface.co/blog/balaatdell/dell-enterprise-hub-at-dell-tech-world-2026")
_TUNING = ("Dell Info Hub, Inference Performance Optimizations Explained", "https://www.dell.com/en-us/infohub/articles/dell-enterprise-hub-inference-performance-optimizations-explained")
_QUICK = ("Dell Enterprise Hub documentation, Quick start", "https://dell.huggingface.co/docs/dell-ai/quickstart")
_TOKENS = ("OpenAI help, What are tokens and how to count them", "https://help.openai.com/en/articles/4936856-what-are-tokens-and-how-to-count-them")
_READ = "2026-12-30"

FACTS = [
    from_other("The site offers open language models with a tested set-up for certain Dell machines. It is built with Hugging Face, and lists nine kinds of accelerator from NVIDIA, AMD and Intel.", *_START, _READ),
    from_other("Goodput is \"the number of served requests per second a deployment can sustain while still meeting the service level objectives\".", *_POST, _READ),
    from_other("On most NVIDIA cards there are three settings to pick from: balanced, high concurrency and long context. Not every model has been tuned for every machine.", *_POST, _READ),
    from_other("For NVIDIA H100 the site's table gives 256 virtual users for balanced, 1,024 for high concurrency and 128 for long context. For L40s it is 128, 1,024 and 64, for H200 and B300 512, 2,048 and 128.", *_TABLES, _READ),
    from_other("The same table gives the size of the questions on H100: 256 to 8,192 tokens for balanced, 32 to 2,048 for high concurrency, 8,192 to 12,000 for long context.", *_TABLES, _READ),
    from_other("For the small desk machine with GB10 there is one setting, tried with 4 virtual users and questions of 2,048 to 32,768 tokens. On H200 and B300 the setting for long texts goes up to 32,000 tokens.", *_TABLES, _READ),
    from_dell("In an earlier test Dell tried 1 to 500 people at once. 500 can be done, but the effect on speed was \"too dramatic to be useful\".", *_TUNING, _READ),
    from_dell(f"In its example a token counts as good if it comes in less than {GOOD_MS} ms. Beyond the good range the time rose quickly to {SLOW_MS} ms.", *_TUNING, _READ),
    from_other("One command shows on which machines a model has been tested, and another gives the line that starts it.", *_QUICK, _READ),
    from_other("A token is about three quarters of an English word, so 100 tokens are about 75 words.", *_TOKENS, "2026-12-31"),
    worked_out("12,000 tokens are about 9,000 words, or 18 pages of 500 words."),
    worked_out(f"At {GOOD_MS} ms a word an answer of {ANSWER_WORDS} words takes {GOOD_MS * ANSWER_WORDS // 1000} seconds, and at {SLOW_MS} ms it takes {SLOW_MS * ANSWER_WORDS // 1000}."),
    illustrative(f"The crowd of {PEOPLE}, that everybody is late once a server has more people than its setting was tried with, and that a second server serves as many as the first."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellEnterpriseHub.md, and why.
CHANGES = [
    "The spec invented 120, 200 and 40 people for the three settings, because no figures had been found. The site's documentation has a table, so the twin uses its numbers for NVIDIA H100: 256, 1,024 and 128.",
    "With these numbers one server with the setting for many people serves the whole crowd, so the second server moved to the last step, where four are needed for long texts. The crowd is 512 and not 500, so that a square can stand for four people.",
    "The signature step is the first one of the act, where everybody is let in and nobody is served in time. The spec put its claim on the step after it.",
    "The table gives the number of people and the size of the texts, and no time in milliseconds. The limit of 50 ms comes from an older article of Dell's, about a different test. Read the two together with that in mind.",
    "The table is for a kind of accelerator and not for one model. What a single model reaches on a single machine has to be measured.",
    "Whether the people at the gate wait or are turned away wasn't found. The map says that they wait.",
]
