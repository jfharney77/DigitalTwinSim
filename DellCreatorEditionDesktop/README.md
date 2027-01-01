# DellCreatorEditionDesktop

A twin of Creator Edition Desktop. Its one idea: **A small Windows desktop whose 128 GB are shared by a language model and every other program: its Linux sister has fast sockets for joining a second box, and this one has none, so a model larger than its memory is refused.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellCreatorEditionDesktop.md`](../product_specs/DellCreatorEditionDesktop.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellCreatorEditionDesktop        # backend :8344, frontend :5517
```

Trace endpoint: `GET /api/fill` (9 steps, the last 6 of them the act, `fill`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `no-socket-for-the-second` (`#tour/no-socket-for-the-second`); the beat before it, `the-film`, carries the question.

## The act

Where the box's memory is, in GB. The rows add to the last column on every step.

| Step | Label | The model | Windows and programs | Free | Memory in the box |
|---|---|---|---|---|---|
| 3 | Windows and the usual programs | 0 | 24 | 104 | 128 |
| 4 | A model moves in beside them | 60 | 24 | 44 | 128 |
| 5 | The largest that Dell names | 100 | 24 | 4 | 128 |
| 6 | A film project needs room | 60 | 64 | 4 | 128 |
| 7 | A model larger than the box | 0 | 64 | 64 | 128 |
| 8 | The way that is left | 100 | 24 | 4 | 128 |

Under the map the reader sets "Model, in billions of parameters" (9 choices) and "Windows and open programs" (4 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- NVIDIA RTX Spark N1X chip with 20 cores and 6,144 graphics cores, 128 GB of memory, Windows 11 Pro. $7,590 with a 2 TB drive, and a 4 TB drive as an option. Wi-Fi 7. [Dell Creator Edition Desktop, product page](https://www.dell.com/en-us/shop/desktop-computers/spd/dellcreatoreditiondesktopdm1273), read 2026-12-30.
- 150 by 150 by 51 mm, 1.22 to 1.34 kg, with a 280 W adapter. One network socket for 10 gigabits, one HDMI, three USB-C and one more for power. No other network socket is listed, and for slots the page says "None". [Dell Creator Edition Desktop, product page](https://www.dell.com/en-us/shop/desktop-computers/spd/dellcreatoreditiondesktopdm1273), read 2026-12-30.

**Read elsewhere**

- Dell says it runs models of up to 200 billion parameters. Older Windows programs run through a translator, because the processor is an Arm chip. [IT Brief, Dell launches compact Creator Edition Desktop for AI](https://itbrief.com.au/story/dell-launches-compact-creator-edition-desktop-for-ai), read 2026-12-30.
- "Dell restricts the Creator Edition Desktop to 128 GB of RAM." On sale in North America, and $7,160 with a 1 TB drive. [Notebookcheck, Dell releases compact RTX Spark mini PC](https://notebookcheck.net/Dell-releases-compact-RTX-Spark-mini-PC-with-128-GB-RAM-and-6-144-CUDA-cores.1463449.0.html), read 2026-12-30.
- Windows cuts the memory into a part kept for graphics, a part both can use, and a part only the processor can use. [NVIDIA RTX Spark Porting Guide, Unified Memory Architecture](https://docs.nvidia.com/rtx-spark/rtx-spark-porting-guide/0.1.0/uma/index.html), read 2026-12-30.
- The part kept for graphics is changed in the NVIDIA App. NVIDIA advises leaving at least 16 GB to the processor, Windows and basic programs. The example shown keeps 96 of 128 GB. [NeoTeo, How Windows divides unified memory on RTX Spark](https://www.neoteo.com/en/nvidia-rtx-spark-review-how-windows-divides-unified-memory), read 2026-12-30.
- One owner of a 128 GB machine with this chip gave 96 GB to the graphics part. Large models also needed a larger page file on the drive before they would load. [NVIDIA developer forum, an owner of a 128 GB RTX Spark machine](https://forums.developer.nvidia.com/t/rtx-spark-on-windows-cuda-allocations-consume-system-commit-even-with-96-gib-dedicated-gpu-memory/386453), read 2026-12-30.
- Owners compare the two chips: the Windows one "drops the ConnectX-7 interface", which is the pair of fast sockets, and so "loses the fast connection between nodes". [NVIDIA developer forum, DGX Spark vs RTX Spark](https://forums.developer.nvidia.com/t/dgx-spark-vs-rtx-spark/372316), read 2026-12-30.
- Free software can spread one model over two machines on an ordinary 10-gigabit cable. A tester with a GB10-class box and a Mac got 6 words a second for a 44 GB model, where the Mac alone gave 11. No model too large for one machine was tried, and none of these Windows boxes. [DEV Community, Distributed LLM inference over 10GbE](https://dev.to/ljkunal/distributed-llm-inference-across-nvidia-blackwell-and-apple-silicon-over-10gbe-2feg), read 2026-12-30.
- The Pro Max GB10 has 128 GB, runs a Linux system of NVIDIA's and has two sockets for 200 gigabits. Two of them joined hold models of up to 400 billion parameters. [Dell Pro Max with GB10, brochure and spec sheet, at Connection](https://www.connection.com/media/304j10im/dell-pro-max-with-gb10-workstation-brochure-and-spec-sheet-en-dl1m2r9-original.pdf), read 2026-12-31.
- Windows on an Arm chip translates programs made for other processors. Drivers that work deep in the system are never translated: they "MUST be built as native Arm64 binaries". [Microsoft Learn, Windows on Arm, frequently asked questions](https://learn.microsoft.com/en-us/windows/arm/faq), read 2026-12-31.

**Worked out from those**

- 300, 200 and 120 billion parameters at half a byte each are 150, 100 and 60 GB. 100 + 24 = 124 of 128. A model of 150 GB is 22 GB more than the whole memory.
- In step 3 the model takes the 96 GB kept for graphics and 4 more from the shared part. Windows and programs take 24 of the 32 left over, and 4 stay free.
- 100 GB over a 10-gigabit cable: 100 × 8 / 10 = 80 seconds at best.

**Chosen for this example**

- Each GB10 keeps 8 GB for its own system, as in the twin DellProMaxGB10 of this collection.
- Windows with a picture editor and mail takes 24 GB, and a film project 40 more. The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked how much of the 128 GB Windows lets the graphics part use. It is a setting: owners report 96 GB, and NVIDIA's guide lets a program go on into the shared part beyond that. So the 100 GB model still fits, with 4 GB outside the reserved part, and the map now shows the setting. What Dell sets at the factory was not found.
- The spec called the missing socket final. Free software can spread a model over an ordinary network, so the page says that the fast joining is gone and names the slow way as an experiment nobody has shown on this box.
- The question's right answer speaks of what makes the box hold the model, and a sixth step shows the way out: close the film and take the model of 200 billion.
- The signature step is step 5, the refusal, since its name speaks of the missing socket.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- one box is the total on every step
- the story in numbers
- when programs grow the model has to shrink
- a model above the memory is refused at every setting
- the largest model reaches past the share kept for graphics and still fits
- two sisters hold what one box refuses
- the panel says refused exactly when it is

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
