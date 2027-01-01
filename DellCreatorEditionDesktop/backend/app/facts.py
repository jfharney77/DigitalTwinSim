"""What the Creator Edition Desktop twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: One pool of memory for everything, GB.
MEMORY_GB = 128
#: How much of it one owner of a machine with this chip gave to the graphics part.
BIG_SHARE_GB = 96
#: What NVIDIA advises leaving to Windows and the processor.
LEAVE_GB = 16
#: Windows, a picture editor and mail; and the film project that comes on top. Invented.
PROGRAMS_GB = 24
FILM_GB = 40
#: Models, in billions of parameters, stored at half a byte each.
SMALL_B, LARGE_B, TOO_LARGE_B = 120, 200, 300
BYTES_PER_PARAMETER = 0.5
#: One Pro Max GB10: memory, and what the twin DellProMaxGB10 keeps back for its system.
GB10_GB, GB10_KEPT_GB = 128, 8

PRICE = 7590

_PAGE = ("Dell Creator Edition Desktop, product page", "https://www.dell.com/en-us/shop/desktop-computers/spd/dellcreatoreditiondesktopdm1273")
_NEWS = ("IT Brief, Dell launches compact Creator Edition Desktop for AI", "https://itbrief.com.au/story/dell-launches-compact-creator-edition-desktop-for-ai")
_NBC = ("Notebookcheck, Dell releases compact RTX Spark mini PC", "https://notebookcheck.net/Dell-releases-compact-RTX-Spark-mini-PC-with-128-GB-RAM-and-6-144-CUDA-cores.1463449.0.html")
_UMA = ("NVIDIA RTX Spark Porting Guide, Unified Memory Architecture", "https://docs.nvidia.com/rtx-spark/rtx-spark-porting-guide/0.1.0/uma/index.html")
_NEO = ("NeoTeo, How Windows divides unified memory on RTX Spark", "https://www.neoteo.com/en/nvidia-rtx-spark-review-how-windows-divides-unified-memory")
_FORUM = ("NVIDIA developer forum, an owner of a 128 GB RTX Spark machine",
          "https://forums.developer.nvidia.com/t/rtx-spark-on-windows-cuda-allocations-consume-system-commit-even-with-96-gib-dedicated-gpu-memory/386453")
_VERSUS = ("NVIDIA developer forum, DGX Spark vs RTX Spark", "https://forums.developer.nvidia.com/t/dgx-spark-vs-rtx-spark/372316")
_SPLIT = ("DEV Community, Distributed LLM inference over 10GbE", "https://dev.to/ljkunal/distributed-llm-inference-across-nvidia-blackwell-and-apple-silicon-over-10gbe-2feg")

FACTS = [
    from_dell("NVIDIA RTX Spark N1X chip with 20 cores and 6,144 graphics cores, 128 GB of memory, Windows 11 Pro. $7,590 with a 2 TB drive, and a 4 TB drive as an option. Wi-Fi 7.", *_PAGE, "2026-12-30"),
    from_dell("150 by 150 by 51 mm, 1.22 to 1.34 kg, with a 280 W adapter. One network socket for 10 gigabits, one HDMI, three USB-C and one more for power. No other network socket is listed, and for slots "
              "the page says \"None\".", *_PAGE, "2026-12-30"),
    from_other("Dell says it runs models of up to 200 billion parameters. Older Windows programs run through a translator, because the processor is an Arm chip.", *_NEWS, "2026-12-30"),
    from_other("\"Dell restricts the Creator Edition Desktop to 128 GB of RAM.\" On sale in North America, and $7,160 with a 1 TB drive.", *_NBC, "2026-12-30"),
    from_other("Windows cuts the memory into a part kept for graphics, a part both can use, and a part only the processor can use.", *_UMA, "2026-12-30"),
    from_other("The part kept for graphics is changed in the NVIDIA App. NVIDIA advises leaving at least 16 GB to the processor, Windows and basic programs. The example shown keeps 96 of 128 GB.", *_NEO, "2026-12-30"),
    from_other("One owner of a 128 GB machine with this chip gave 96 GB to the graphics part. Large models also needed a larger page file on the drive before they would load.", *_FORUM, "2026-12-30"),
    from_other("Owners compare the two chips: the Windows one \"drops the ConnectX-7 interface\", which is the pair of fast sockets, and so \"loses the fast connection between nodes\".", *_VERSUS, "2026-12-30"),
    from_other("Free software can spread one model over two machines on an ordinary 10-gigabit cable. A tester with a GB10-class box and a Mac got 6 words a second for a 44 GB model, where the Mac alone gave 11. "
               "No model too large for one machine was tried, and none of these Windows boxes.", *_SPLIT, "2026-12-30"),
    worked_out("300, 200 and 120 billion parameters at half a byte each are 150, 100 and 60 GB. 100 + 24 = 124 of 128. A model of 150 GB is 22 GB more than the whole memory."),
    worked_out("In step 3 the model takes the 96 GB kept for graphics and 4 more from the shared part. Windows and programs take 24 of the 32 left over, and 4 stay free."),
    worked_out("100 GB over a 10-gigabit cable: 100 × 8 / 10 = 80 seconds at best."),
    from_other("The Pro Max GB10 has 128 GB, runs a Linux system of NVIDIA's and has two sockets for 200 gigabits. Two of them joined hold models of up to 400 billion parameters.",
               "Dell Pro Max with GB10, brochure and spec sheet, at Connection", "https://www.connection.com/media/304j10im/dell-pro-max-with-gb10-workstation-brochure-and-spec-sheet-en-dl1m2r9-original.pdf", "2026-12-31"),
    from_other("Windows on an Arm chip translates programs made for other processors. Drivers that work deep in the system are never translated: they \"MUST be built as native Arm64 binaries\".",
               "Microsoft Learn, Windows on Arm, frequently asked questions", "https://learn.microsoft.com/en-us/windows/arm/faq", "2026-12-31"),
    illustrative("Each GB10 keeps 8 GB for its own system, as in the twin DellProMaxGB10 of this collection."),
    illustrative("Windows with a picture editor and mail takes 24 GB, and a film project 40 more. The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellCreatorEditionDesktop.md, and why.
CHANGES = [
    "The spec asked how much of the 128 GB Windows lets the graphics part use. It is a setting: owners report 96 GB, and NVIDIA's guide lets a program go on into the shared part beyond that. So the 100 GB model still fits, with "
    "4 GB outside the reserved part, and the map now shows the setting. What Dell sets at the factory was not found.",
    "The spec called the missing socket final. Free software can spread a model over an ordinary network, so the page says that the fast joining is gone and names the slow way as an experiment nobody has shown on this box.",
    "The question's right answer speaks of what makes the box hold the model, and a sixth step shows the way out: close the film and take the model of 200 billion.",
    "The signature step is step 5, the refusal, since its name speaks of the missing socket.",
]
