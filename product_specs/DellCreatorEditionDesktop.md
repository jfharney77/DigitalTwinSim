# Dell Creator Edition Desktop: puts Windows and a 100 GB model in one small box, and gives up the socket for a second box

- **Twin:** [`DellCreatorEditionDesktop/`](../DellCreatorEditionDesktop/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProMaxGB10` is a box of nearly the same size with the same amount of memory, and its subject is two of them joined by a cable. The spec [`DellXPS16CreatorEdition`](DellXPS16CreatorEdition.md) is about the memory that processor and graphics share. This one is about what happens when that memory is used up.

## The idea

Two small black boxes stand side by side in the shop, each 15 centimetres square and with 128 GB of memory. One is the Pro Max GB10. It runs Linux, and on its back are two very fast network sockets, so that a second box can be joined to it and the two hold a model together. The other is the Creator Edition Desktop. It runs Windows, and beside the model there is room for the picture editor, the film cutter and the mail. The fast sockets are gone. That is a good exchange for anyone who works at one desk with one machine. But it is final. A model that needs 150 GB will never run on it, not with a cable and not with a second box, and the memory can't be added to.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 20 cores, 6,144 graphics cores, 128 GB of memory, Windows 11 Pro | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/desktop-computers/spd/dellcreatoreditiondesktopdm1273)), in a copy from 2026-12-29 |
| 150 by 150 mm, about 51 mm high, 1.22 to 1.34 kg, with a 280 W adapter | read on the same page |
| One network socket for 10 gigabits, one HDMI, three USB-C and one more for power. The page lists no other network socket | read on the same page |
| $7,590 with 2 TB | read on the same page |
| Dell says it runs models with up to 200 billion parameters | read in a news article, summarised ([IT Brief](https://itbrief.com.au/story/dell-launches-compact-creator-edition-desktop-for-ai)) |
| On sale in North America. It is Dell's first desktop with this chip | read in a news article, summarised ([Notebookcheck](https://notebookcheck.net/Dell-releases-compact-RTX-Spark-mini-PC-with-128-GB-RAM-and-6-144-CUDA-cores.1463449.0.html)), in a copy from 2026-12-28 |
| Older Windows programs run through a translator, because the processor is an Arm chip | read in the IT Brief article |
| The Pro Max GB10 has 128 GB and two sockets for 200 gigabits | taken from the `DellProMaxGB10` twin |
| Two of the new boxes can't be joined for one model | inferred, from the sockets that are listed. No page was read that says so |
| Windows and programs use 24 GB | illustrative |

**Added up:** 200 billion parameters at half a byte each are 100 GB. With 24 GB for Windows and programs that is 124 of 128. A model of 300 billion parameters needs 150 GB. Two GB10 boxes have 256 GB and hold it, and this box is 22 GB short even with nothing else running.

## The picture

`https://i.dell.com/assetlink/img/global/micro-desktop-dm1273-black-gallery-1-dl12wbaz-large.png`

The address comes from Dell's page; the picture was not looked at. Pair it with a drawing of the memory. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The box is open at the top, and one looks into it from above. **Inside is one single pool with 128 marks on its edge, and Windows and the model both lie in it.** The programs are small coloured floats, and the model is one large grey block. At the back edge are the sockets. **Where the GB10 has two wide ones, there are two outlines, filled in with the colour of the case.** Beside the box, drawn small, stand two GB10 with a cable between them. **Next to the pool lies a second grey block, and it is longer than the whole pool.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `fill`. **Ledger:** 128 GB of memory: model, Windows and programs, free. The total is 128 on every step.

| Step | What happens | Model / Windows and programs / free | Would two GB10 hold it? |
|---|---|---|---|
| 1 | Windows is running, with a picture editor and mail | 0 / 24 / 104 | nothing to hold |
| 2 | A model of 60 GB is loaded, and the work goes on beside it | 60 / 24 / 44 | yes, and one would do |
| 3 | The largest that Dell names, 100 GB | 100 / 24 / 4 | yes, and one would do |
| 4 | A film project grows to 40 GB more. The model has to go down to 60 | 60 / 64 / 4 | yes, and the film would run elsewhere |
| 5 | A model of 150 GB is wanted. It is refused | 0 / 64 / 64 | yes |

Step 3 makes the claim: a very large model and an ordinary Windows afternoon in a box that fits in one hand. Step 4 shows the first cost, for the two of them draw from the same pool. Step 5 shows the second. There is half a pool free, and no step that would lead any further.

## Components, builds and tour

- **Categories:** processor, graphics, memory, storage, sockets, network, adapter, Windows, translator.
- **Builds:** A film cutter with a small model. A developer with the largest model that fits. The same developer with two GB10 beside a laptop.
- **Signature step:** `no-socket-for-the-second`
- **Question:** A model needs 150 GB. What helps on this box? A: a second box and a cable. B: more memory. C: neither, only a smaller model. Answer: C.

## Tests that only this twin has

- The three figures add to 128 on every step.
- No step ever has more than one box's memory in its total.
- If the programs grow and nothing is free, the model shrinks.
- A model above 128 GB is refused at every setting.

## Open questions

- Can two of these boxes be joined over the 10-gigabit socket after all, with free software that splits a model? It would be slow and perhaps still useful. The title says "socket" and not "way" for this reason.
- How much of the 128 GB does Windows let the graphics use? If there is a limit below 104 GB, step 3 is wrong.
- Dell's page was read when the product was a few weeks old. Price and builds will move.
