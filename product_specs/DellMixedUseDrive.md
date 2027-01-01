# Dell Mixed Use SSD: shows you 640 gigabytes less, and lives two and a half times as long on them

- **Twin:** [`DellMixedUseDrive/`](../DellMixedUseDrive/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsStorage` works out how flash wears in a whole array. `DellPERC13` is about the way of a write. This one is about two drives on one price list that are the same inside.

## The idea

For a server Dell offers drives in pairs. One holds 3.84 terabytes and is called Read Intensive. The other holds 3.2, is called Mixed Use, and as a rule costs more. Less room for more money sounds like a mistake. The missing part isn't missing, though. It is inside and doesn't show itself. Flash can only be erased in large blocks, and for that a drive must always have some empty ones to move things into. The more of them it has, the less it has to push things about, and the slower it wears. The Mixed Use drive simply keeps more for itself. What one buys with it are not bytes but years. For a file store that is written once a week this is money thrown away. For a database it is the difference between a drive that is dead after two and a half years and one that sees the server out.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| KIOXIA's CM7 for Dell: Read Intensive with 3,840 GB may be written with 7,008 TB, Mixed Use with 3,200 GB with 17,520 TB | read from the maker, summarised ([product brief for Dell](https://americas.kioxia.com/en-ca/business/resources/product-brief/dell-oem.html)) |
| That is one full write a day for five years against three | read in the same brief |
| Dell sells both kinds under these names | read from Dell, summarised ([Read Intensive 3.84 TB](https://www.dell.com/en-us/shop/p/APD/345-BFRG/), [Mixed Use 3.2 TB](https://www.dell.com/en-in/shop/dell-32tb-data-center-nvme-mixed-use-ag-drive-e3s-gen5-with-carrier/apd/345-bkfp/storage-drives-media)) |
| Hidden spare room makes writing faster and the drive longer-lived | read from Dell, summarised ([questions on SSDs](https://www.dell.com/support/kbdoc/en-us/000137759/solid-state-drive-ssd-faq)) |
| The generation before, CM6, has the same flash in both kinds. The difference is the spare room | read at a reseller, summarised ([blog](https://enterasource.com/blog/ssd-endurance-dwpd-vs-tbw)) |
| Both hold 4,096 GB of flash | inferred from the sizes. The maker's brief doesn't say |
| If a drive is written too much, its firmware can slow the writes down so that it outlives the warranty | read in Dell's article, which speaks of an older kind of flash |
| Mixed Use costs more as a rule | from memory. What the two cost next to each other today isn't known: for one Read Intensive drive $42,728.36 was read, in a copy from 2026-12-03, and for no Mixed Use drive a price |
| A database that writes 8 TB a day | illustrative |

**Added up:** 4,096 less 3,840 are 256 GB of spare room, and less 3,200 they are 896, three and a half times as much. At 8 TB a day 7,008 TB last 876 days, or 2.4 years, and 17,520 TB last 2,190 days, or 6 years.

## The picture

No address of a picture of a Mixed Use drive was seen. Use a drawing of the two drives cut open. Do not copy anything.

## The map

Two drives of the same size lie next to each other, with their lids off. **In both lie the same sixteen chips.** Over the left one is a sheet of paper that leaves only a narrow strip at the edge covered, and over the right one the strip is wide. **What is under the strip isn't on the label.** In the strip small blocks are moved about like pieces in a sliding puzzle. **On the left there is one empty place, and everything has to be pushed round many times. On the right there are several.** Below each drive hangs a counter that runs backwards. On the left it runs faster. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `spare`. **Ledger:** 4,096 GB of flash: filled with data, free for data, hidden. The total is 4,096 on every step.

| Step | What happens | Filled / free / hidden | Years at 8 TB a day |
|---|---|---|---|
| 1 | Read Intensive, new | 0 / 3,840 / 256 | 2.4 |
| 2 | The database moves in, with 3,000 GB | 3,000 / 840 / 256 | 2.4 |
| 3 | The same database on Mixed Use | 3,000 / 200 / 896 | 6 |
| 4 | It has grown to 3,300 and doesn't fit any more | 3,200 / 0 / 896 | 6 |
| 5 | A photo archive takes over the first drive and writes 0.1 TB a day | 3,300 / 540 / 256 | far longer than the server |

Step 3 makes the claim. The label says less, and the last column says two and a half times as much. Step 4 is the cost, and it is an odd one. There are 896 GB of empty flash in the drive and no way to get at them.

## Components, builds and tour

- **Categories:** flash, controller, hidden room, label, writes a day, warranty, database, archive, price list.
- **Builds:** A database with much writing. A web server that hardly writes. A buyer who takes the larger one and leaves a part of it empty of their own accord.
- **Signature step:** `less-on-the-label`
- **Question:** Two drives have the same chips. One shows 3.84 TB and the other 3.2. What became of the rest? A: it is defective. B: the drive keeps it for itself, to wear more slowly. C: it can be unlocked with a licence. Answer: B.

## Tests that only this twin has

- The three figures add to 4,096 on every step.
- The hidden part never changes with what is stored.
- The years depend on the writes a day and on the kind of drive, and never on how full it is in this model.
- Data that is larger than the label is refused, whatever is hidden.

## Open questions

- Do the two CM7 kinds really hold the same flash? For the generation before it was read, and here it is inferred. It carries the whole ledger.
- Does it come to the same thing to leave 640 GB of the larger drive empty? It should help with wear, but the warranty still counts the smaller number of writes.
- What is the difference in price today? That it costs more is from memory, and the page may not say so before a price has been read.
