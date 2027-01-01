"""What the Data Orchestration Engine twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The example: pictures, and seconds a person needs for one. Invented.
PICTURES = 10_000
SECONDS = 10
#: (settled alone and right, seen by people, settled alone and wrong). Invented.
NOBODY = (0, 10_000, 0)
FIRST = (5_700, 4_000, 300)
SECOND = (8_050, 1_800, 150)
NEW_CAMERA = (6_500, 1_900, 1_600)
#: Pictures drawn by lot from the ones the program settled alone.
LOT = 250

_BLOG = ("Dell, Powering Ground Truth for Agentic AI, March 2026", "https://www.dell.com/en-us/blog/powering-ground-truth-for-agentic-ai-with-the-dell-data-orchestration-engine")
_NEWS = ("Dell press release on the AI Data Platform, March 2026",
         "https://investors.delltechnologies.com/news-events/press-releases/detail/90/dell-ai-data-platform-with-nvidia-supercharges-enterprise-ai-with-breakthrough-data-orchestration-and-storage-innovations")
_BRIEF = ("Dell Data Orchestration Engine, solution brief", "https://www.delltechnologies.com/asset/en-ph/products/storage/briefs-summaries/data-orchestration-engine-solution-brief.pdf")
_GUIDE = ("Dataloop's guide, Active Learning Pipeline", "https://docs.dataloop.ai/docs/active-learning-pipeline")
_HUMAN = ("Dataloop, Human in the Loop", "https://dataloop.ai/platform/data-pipelines/build-custom-plugins/human-in-the-loop/")

FACTS = [
    from_dell("Software that finds, labels and prepares documents, pictures, video and other data for AI, with \"active learning and human-in-the-loop workflows\". Announced for the first quarter of 2026.", *_NEWS, "2026-12-30"),
    from_dell("It builds on Dataloop, a firm that Dell bought.", *_BLOG, "2026-12-30"),
    from_dell("It connects data pipelines, model workflows and \"human feedback loops\".", *_BRIEF, "2026-12-30"),
    from_other("\"Set confidence thresholds for inferencing, sending only items with below-threshold accuracy to be annotated by humans.\"", *_HUMAN, "2026-12-30"),
    from_other("As models improve, people look only at \"edge-cases and random validation samples\".", *_HUMAN, "2026-12-30"),
    from_other("The ready-made loop: a model marks the raw pictures, people correct and review them, and a copy of the model is trained on the result. As delivered it seems to show people every picture. A step of your own code can filter them.", *_GUIDE, "2026-12-30"),
    from_other("Old and new model are tested on the same 10% of the pictures, which were kept aside for it. The new one takes over only if it wins.", *_GUIDE, "2026-12-30"),
    worked_out("At 10 seconds each, 10,000 pictures are 27.8 hours, 4,000 are 11.1, 1,800 are 5.0 and 1,900 are 5.3. After the new camera the program settles 8,100 alone, and 1,600 of them are wrong: 20%, against 1.8% before."),
    worked_out("Of 250 pictures drawn by lot from those 8,100, about 50 are wrong. Looking at them takes 42 minutes."),
    illustrative("The weld pictures, the ten seconds, and every share of right and wrong. No page gives figures for how often a sure program is wrong."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellDataOrchestrationEngine.md, and why.
CHANGES = [
    "The spec asked whether sure answers may pass without a person. Dataloop's own page says that a threshold can be set for exactly that, while the ready-made loop in the guide seems to show people everything. The twin says that the split has to be set up.",
    "The spec asked whether a check by lot belongs to the product. The same page names random validation samples, so the twin has a sixth step of its own that draws 250 pictures by lot and shows what they find and cost.",
    "The guide and the page describe Dataloop's own service. No version of the engine as Dell ships it could be read.",
]
