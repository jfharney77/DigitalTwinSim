# PowerVault MD2424: holds 24 drives for one server and no other, so when that server dies the data is whole and nobody can read it

- **Twin:** [`DellPowerVaultMD2424/`](../DellPowerVaultMD2424/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the proposed `DellPowerVaultME5084` and `PhysicsME5` are from the family next door, with two controllers of their own. This shelf has none, and the two should be shown side by side. `DellPERC13` is the card this shelf leans on.

## The idea

The MD2424 is the plainest way to give a server more drives: a 2U box of 24, two cables, and nothing in it that thinks. The RAID card in the server does all of that. So the shelf belongs to that server alone. If the server fails at noon, all 24 drives are healthy and none of them can be reached. Nothing has to be copied or restored: the cables go to a spare server, and its RAID card is told to accept drives it did not set up. The wait is as long as it takes a person to do that. A box with controllers of its own costs more and does not make you wait.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "An enclosure can only be attached to a single server", and its drives cannot be split between two | read from Dell, summarised ([enclosure rules](https://www.dell.com/support/manuals/en-us/storage-md2424/md24xx_sm/storage-enclosure-rules?guid=guid-21e333a5-afb7-40c9-a35c-1e95a5f47775&lang=en-us)) |
| 2U, 24 x 2.5-inch drives, two management modules (EMMs) and two supplies, all in pairs; from $11,399.01 | read from Dell, summarised ([overview](https://www.dell.com/support/manuals/en-us/storage-md2424/md2412_md2424_om/system-overview?guid=guid-cb28f57e-697e-48cb-81a5-7b0451fb03af&lang=en-us), [shop](https://www.dell.com/en-us/shop/ipovw/storage-mdseries), stored copy of 2026-12-26) |
| "Both EMMs must be connected to the server for the enclosure to function properly" | read from Dell, summarised ([cables](https://www.dell.com/support/manuals/en-us/storage-md2424/md2412_md2424_om/connect-sas-cables?guid=guid-62b2dfc4-2213-49fc-9550-3df27b38475e&lang=en-us)) |
| Up to eight shelves on a PERC H965e or an HBA465e, one such card to a server | read from the rules page. The shop page says four on an HBA355e where the rules say eight |
| Drives a card does not know show up as "foreign". Importing them can give the data back | read from Dell, summarised, in an article on cable faults with this shelf ([article](https://www.dell.com/support/kbdoc/en-us/000225870/md24xx-series-foreign-configuration-on-all-drives)) |
| Moving a whole shelf to another server with the same kind of card works the same way | from memory. Dell's page on it would not open. To check before building |
| 180 TB on the shelf, 20 TB in the server, and the times | illustrative |

## The picture

- **Rear, with both modules and supplies:** [Dell's page](https://www.dell.com/support/manuals/en-us/storage-md2424/md2412_md2424_om/md2412-and-md2424-back-view?guid=guid-d74b75fa-40a0-4189-aad3-ccf8f45e388c&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/md2412_md2424_om/images/GUID-223EA8EB-1A74-44E2-9485-141CA1B1FB65-low.png).
- **How the cables run from a RAID card:** on the cables page above, figure 2, [the picture](https://dl.dell.com/content/guides/public/Html/md2412_md2424_om/images/GUID-4AF63A41-577C-473F-8F18-DD657FBB86AA-low.png).

The addresses come from Dell's pages; the pictures were not looked at. No figure of the inside was found, and there is little in it. Show them live from Dell (skill, step 8). Do not copy them.

## The map

Top to bottom: a server with its own drives and **its RAID card**, two cables, the shelf with 24 drives, two modules, two supplies. To the right, a spare server with **a RAID card of the same kind and nothing connected**. The parts in bold carry the idea. Drives have three looks: in reach, whole but out of reach, foreign.

## The trace

After its own start-up, a phase named `orphan`. **Ledger:** TB of data: in reach, whole but out of reach, lost. The total is 200 on every step.

| Step | What happens | In reach / out of reach / lost (TB) |
|---|---|---|
| 1 | A working day | 200 / 0 / 0 |
| 2 | The server's mainboard fails. Every drive is still healthy | 0 / 200 / 0 |
| 3 | The shelf's two cables are moved to the spare. Its card sees 24 drives it does not know | 0 / 200 / 0 |
| 4 | The drives are imported | 180 / 20 / 0 |
| 5 | The first server gets a new mainboard, and the 20 TB inside it come back | 200 / 0 / 0 |

Step 2 makes the claim: nothing is lost and nothing can be read. Step 4 shows what the shelf is good for, because the data outside the server is back while the data inside it still waits for a part. The cost is the time between steps 2 and 4, when somebody has to be there.

## Components, builds and tour

- **Categories:** drives, the modules and their two paths, RAID card or plain card, cables, more shelves on the same card, supplies, the MD2412 and MD2460 beside it.
- **Builds:** A video archive that can wait an hour for a person, which saves the price of controllers. A clinic's records at night with nobody in the building, which should buy two controllers or two copies.
- **Signature step:** `whole-and-out-of-reach`
- **Question:** The server fails. Its MD2424 is undamaged. How much of the shelf's data can the server beside it read? A: all of it. B: half, through the second module. C: none, until the cables are moved. Answer: C.

## Tests that only this twin has

- In reach, out of reach and lost add to 200 on every step, and lost is 0 throughout.
- The shelf is connected to one server at most on every step.
- Moving the cables alone brings back nothing; importing does.
- Losing one of the two modules or supplies changes no column.

## Open questions

- What was in the RAID card's memory when the server died. Dell's cards keep it safe on the card, and the card is in the dead server. The last seconds of writing may need the card to be moved as well. Settle this first: "lost" may not be 0.
- Whether an import works between two kinds of card, such as an H840 and an H965e. One title in Dell's own forum reports that it failed.
- What the shelf does with one module out. The cables page says both must be connected "to function properly", which may rule out the fourth test.
- Which of the two limits for shelves on an HBA355e is right.
