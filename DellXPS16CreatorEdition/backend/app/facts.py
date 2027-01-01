"""What the XPS 16 Creator Edition twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The work: one large language model, and Windows with some programs open. GB.
MODEL_GB = 63
WINDOWS_GB = 14

#: An ordinary fast laptop: the card's own memory and the laptop's. GB, and GB/s.
CARD_GB = 12
CARD_LAPTOP_GB = 32
CARD_GBPS = 672

#: This laptop: what can be bought, and how much of it the graphics part gets as delivered.
#: The 128 GB figure was read on an HP laptop with the same chip.
SIZES = (32, 64, 128)
DELIVERED_SHARE = {32: 12, 64: 32, 128: 64}
POOL_GBPS = 300
#: What NVIDIA advises leaving to Windows, and the share one owner of a 128 GB machine set.
LEAVE_TO_WINDOWS_GB = 16
BIG_SHARE = 96

PRICE_32, PRICE_64, PRICE_128 = 3799.99, 4799.99, 6999.99

_PAGE = ("Dell XPS 16 Creator Edition, product page", "https://dell.com/en-us/shop/laptop-computers/spd/xps16dx16263")
_SR = ("StorageReview, Dell XPS 16 Creator Edition review", "https://www.storagereview.com/review/dell-xps-16-creator-edition-review-rtx-spark-n1x")
_TA = ("Techaeris, Dell XPS 16 Creator Edition review", "https://techaeris.com/2026/11/13/dell-xps-16-creator-edition-review-rtx/")
_LTT = ("LTT Labs, NVIDIA RTX Spark N1X review", "https://www.lttlabs.com/articles/2026/10/16/nvidia-rtx-spark-n1x-review")
_UMA = ("NVIDIA RTX Spark Porting Guide, Unified Memory Architecture", "https://docs.nvidia.com/rtx-spark/rtx-spark-porting-guide/0.1.0/uma/index.html")
_CUDA = ("NVIDIA RTX Spark Porting Guide, Usage with CUDA APIs", "https://docs.nvidia.com/rtx-spark/rtx-spark-porting-guide/0.1.0/uma/umacuda.html")
_NEO = ("NeoTeo, How Windows divides unified memory on RTX Spark", "https://www.neoteo.com/en/nvidia-rtx-spark-review-how-windows-divides-unified-memory")
_FORUM = ("NVIDIA developer forum, an owner of a 128 GB RTX Spark machine",
          "https://forums.developer.nvidia.com/t/rtx-spark-on-windows-cuda-allocations-consume-system-commit-even-with-96-gib-dedicated-gpu-memory/386453")
_PCW = ("PCWorld, Asus ProArt P16 review", "https://www.pcworld.com/article/3271512/asus-proart-p16-review-rtx-spark-vs-ai.html")
_CARDS = ("NVIDIA, Compare gaming laptops", "https://www.nvidia.com/en-gb/geforce/laptops/compare.md")
_GPT = ("OpenAI, Introducing gpt-oss", "https://openai.com/index/introducing-gpt-oss/")
_FAA = ("FAA, Airline passengers and batteries", "https://www.faa.gov/hazmat/packsafe/airline-passengers-and-batteries")
_PET = ("Petronella, gpt-oss-120b", "https://petronellatech.com/ai/llm-benchmarks/models/gpt-oss-120b/")

FACTS = [
    from_dell("NVIDIA RTX Spark N1X chip with 32, 64 or 128 GB of LPDDR5X. $3,799.99 with 32 GB, $4,799.99 with 64 GB, $6,999.99 with 128 GB. The cheapest has the smaller chip "
              "and a 512 GB drive, the dearest a 2 TB drive.", *_PAGE, "2026-12-30"),
    from_dell("A 99 Wh battery, a 16-inch OLED screen, one SDXC card slot, 2.02 kg.", *_PAGE, "2026-12-30"),
    from_other("\"The N1X splits its unified LPDDR5X between CPU and GPU via a firmware setting.\" The reviewer's 64 GB machine came with 32 GB for the graphics part. \"The 32GB "
               "configurations allocate 12GB to the GPU.\"", *_SR, "2026-12-30"),
    from_other("An HP laptop with the same chip and 128 GB had 64 GB set aside for the graphics part.", *_SR, "2026-12-30"),
    from_other("Two fans in the rear corners with a heat pipe over the chip between them, the battery in the front half, and the drive as \"the only component a buyer can replace later\".",
               *_SR, "2026-12-30"),
    from_other("The memory sits in one package with the chip. \"Whatever tier you buy is what you keep for the life of the machine.\"", *_TA, "2026-12-30"),
    from_other("The shared memory moves up to 300 GB/s. In an Alienware 16X Aurora the RTX 5070 Ti card has its own memory at 672 GB/s, and the processor's moves 89.6 GB/s.", *_LTT, "2026-12-30"),
    from_other("The memory is cut into a part kept for graphics, a part both can use, and a part only the processor can use.", *_UMA, "2026-12-30"),
    from_other("A program that fills the part kept for graphics goes on in the shared part, which can be slower.", *_CUDA, "2026-12-30"),
    from_other("The split is changed in the NVIDIA App. NVIDIA advises leaving at least 16 GB to the processor, Windows and basic programs.", *_NEO, "2026-12-30"),
    from_other("One owner of a 128 GB machine with this chip gave 96 GB to the graphics part and left the rest to Windows.", *_FORUM, "2026-12-30"),
    from_other("On an Asus laptop with the same chip the graphics part can be given up to about 96 GB.", *_PCW, "2026-12-28"),
    from_other("The language model gpt-oss-120b takes about 63 GB.", *_PET, "2026-12-30"),
    worked_out("63 + 14 = 77 GB of work. 128 - 77 = 51 GB left over. $6,999.99 - $3,799.99 = $3,200."),
    worked_out("A language model of the plain kind reads itself once for each word it writes. So a model of 8 GB can give at most 672 / 8 = 84 words a second from the card's own memory and "
               "300 / 8 = 37 from the shared one. These are ceilings and nobody's measurement."),
    from_other("The largest of NVIDIA's GeForce graphics cards for laptops, the RTX 5090, has 24 GB of its own.", *_CARDS, "2026-12-31"),
    from_other("Programs made for Intel chips are translated by a part of Windows named Prism. In one test, packing files, the translated program was 17% slower than the one made for Arm.", *_SR, "2026-12-31"),
    from_other("gpt-oss-120b has 117 billion parameters and \"activates 5.1B parameters per token\". So it reads only a part of itself for each word.", *_GPT, "2026-12-31"),
    from_other("The American air authority limits the lithium batteries that passengers bring to 100 Wh each. This laptop has 99.", *_FAA, "2026-12-31"),
    illustrative("Windows and open programs take 14 GB. The ordinary laptop has 32 GB beside a card with 12 GB. How the two customers on the use-case page work."),
]

#: What was built differently from product_specs/DellXPS16CreatorEdition.md, and why.
CHANGES = [
    "The spec let the graphics part reach all of the memory from the start. StorageReview found that a firmware setting splits it: 12 GB for graphics on a 32 GB machine and 32 GB on a 64 GB "
    "one. The ledger now has a row for the part of the model that lies outside the graphics share, and the spec's rule that this figure is always zero is gone.",
    "Because of that split the 32 GB machine gives graphics 12 GB, no more than the ordinary card has. The spec said 32.",
    "Step 4 needs a setting first: 96 of the 128 GB for graphics, as one owner of such a machine set it. What Dell sets on its own 128 GB model was not found.",
    "Step 5 moves the split on the 32 GB machine as far as NVIDIA advises. It shows that a setting makes no memory.",
    "The spec's question about a 9 GB model became the last stop of the tour and a part of the panel for your own numbers, because the question has to lead to the step that makes the claim.",
]
