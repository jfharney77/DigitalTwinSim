# Dell Data Destruction service: gives a list of every drive it shredded, and can't know of the one that nobody brought

- **Twin:** [`DellDataDestruction/`](../DellDataDestruction/README.md) · **Family:** lifecycle · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellKeepYourHardDrive`](DellKeepYourHardDrive.md) is about one broken drive that stays with its owner. [`DellSystemErase`](DellSystemErase.md) empties a server that still runs. This one is about the last day of a whole room full of drives, and about the paper that is left of it.

## The idea

A company closes a server room. On the drives are twenty years of customers. Dell comes with a shredder, and at the end there is a heap of metal and a list: these serial numbers were destroyed on this day. The auditor is pleased with it. But what does the list prove? It proves what became of the drives that lay on the table. It says nothing of a drive that was still in a server someone had lent to another department. The shredder can't miss it, for it has never heard of it. The only one who can is the company, and only if it had a list of its own before the first drive was pulled. So the most important paper of the day is not the one that Dell brings.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Drives are shredded at the customer's place. The devices don't have to work any more | read from Dell, summarised ([service page](https://www.dell.com/en-us/lp/dt/data-sanitzation-and-data-destruction), [data sheet](https://www.dell.com/content/dam/digitalassets/active/en/unauth/data-sheets/services/data-sanitization-datasheet.pdf)) |
| Equipment of other makers is taken as well | read on the same page |
| Dell notes the serial number of each piece where it is visible | read from Dell, summarised ([service brief](https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-emc-data-destruction-for-enterprise-sb-en.pdf)). The edition is older and names Dell EMC |
| Someone from the company has to be there each day, show the devices, and sign for the number | read in the same brief |
| The report comes by e-mail within 35 working days | read in the same brief |
| At least 200 pieces are charged for each visit | read in the same brief |
| Dell is not liable if the customer had the wrong devices shredded | read in the same brief |
| 400 drives, 7 without a readable number, 3 missing, 200 a day | illustrative |
| What a visit costs | not known |

**Added up:** The company's list has 400 drives. 397 lie on the table, and 390 of those have a number that can be read. So Dell's list has 390 numbers and 397 pieces. The company's own comparison finds 10 lines without an answer: 7 that were shredded without a number and 3 that were never there. When two of them turn up later, a visit for 2 pieces is charged like one for 200.

## The picture

No address of a picture of the service was seen. Use a drawing of a table, a shredder and two lists. Do not copy anything.

## The map

In the middle stands a long table with drives in rows, and behind it a shredder with a heap of chips below. **On the left hangs the company's list, with 400 lines. On the right hangs Dell's list, and it grows with every drive that goes into the shredder.** Between the two a person stands and signs. **On the left list some lines have no thread to the right one.** In the background a door stands ajar, and behind it one can see a server under a desk with a small light on. **Nobody at the table looks in that direction.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `shred`. **Ledger:** the 400 drives on the company's own list: shredded with a number, shredded without a number, not shredded. The total is 400 on every step.

| Step | What happens | With number / without / not shredded | Dell's paper says |
|---|---|---|---|
| 1 | The company has written its own list | 0 / 0 / 400 | nothing yet |
| 2 | First day at the shredder | 197 / 3 / 200 | 200 pieces |
| 3 | Second day. The table is empty | 390 / 7 / 3 | 397 pieces, all destroyed |
| 4 | The report arrives, and somebody lays the two lists side by side | 390 / 7 / 3 | 397 pieces, all destroyed |
| 5 | Two of the three turn up in a drawer. Dell comes again | 392 / 7 / 1 | 399 pieces, all destroyed |

Step 4 makes the claim, although nothing in its row has changed since step 3. Only now does anyone know the last figure. Without a list of its own the company would have stopped at "all destroyed", and each word of that would have been true. Step 5 is the cost: a second visit for two drives, and one that is still somewhere.

## Components, builds and tour

- **Categories:** own list, table, shredder, serial numbers, signature, report, second visit, lent devices.
- **Builds:** A room with 400 drives and a good list. The same room without a list, where step 4 can't happen. A company that has the drives wiped and sold in place of shredded, so that they are worth something.
- **Signature step:** `the-three-nobody-brought`
- **Question:** Dell's report says that 397 drives were destroyed. How does the company learn that three are missing? A: it is in the report. B: by comparing the report with a list of its own. C: Dell counts the empty slots in the servers. Answer: B.

## Tests that only this twin has

- The three figures add to 400 on every step, and 400 comes from the company's list, never from Dell's.
- Dell's figure is always the sum of the first two.
- A drive that was not on the table never appears in Dell's paper.
- Without a list of its own the company sees only Dell's figure, on every step.

## Open questions

- Does the newest edition of the brief still say the same about numbers, the smallest quantity and the 35 days? The one read still carries the old company name.
- How are drives without a readable number listed? As a count only, or with a photograph? The brief says that numbers are noted "where visible" and no more.
- Can iDRAC or OpenManage write the company's list by itself, with the serial numbers of all drives? That would be a good link to `DellOpenManageEnterprise`.
