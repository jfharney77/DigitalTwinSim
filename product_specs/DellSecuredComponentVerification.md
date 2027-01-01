# Secured Component Verification: proves the server that arrived is the one that left the factory, and cannot tell a thief from your own technician

- **Twin:** [`DellSecuredComponentVerification/`](../DellSecuredComponentVerification/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSafeBIOS` checks a PC's firmware against a copy Dell holds. This checks a server's parts against a list that travels with it. `DellIDRAC` names this feature as one of the things its secure start makes possible, and does not follow it.

## The idea

A server spends days in lorries and warehouses, and a memory module or a drive can be changed on the way without a mark. Dell writes down every part's identity while the server is built, signs the list and stores it inside. The buyer runs a small program on arrival. It reads what is really there and compares the two. That settles the journey. It does not settle what comes after. When a drive fails a year later and is replaced, the same check shows the same mismatch, because the list was closed at the factory. Somebody has to keep a record of the changes that were meant.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "A cryptographic certificate is generated in the factory, capturing component data at the point of origin". It is signed by Dell and kept in the iDRAC | read from Dell, summarised ([InfoHub](https://www.dell.com/en-us/infohub/articles/dell-technologies-supply-chain-security-secured-component-verification-for-poweredge)) |
| The result is "either a perfect match, or a list of components not in compliance with those used at time of build" | read from the same page |
| Parts covered: mainboard, processors, memory, supplies, drives, network cards, iDRAC, TPM, PCIe cards | read from Dell's reference guide, summarised, on a price site ([guide](https://objects.icecat.biz/objects/mmo_107485315_1740582590_2972_54.pdf)) |
| "Any change" to a listed part is a mismatch. It "supports direct ship customers and does not include VAR or Part Replacement scenarios" | read from an earlier edition of the same guide ([guide](https://gfx3.senetic.com/akeneo-catalog/1/3/e/3/13e3b501aa5fce0f4cfa215947c503683d73274d_1711204_9VV4D_icecat_multimedia_other_digital_assets_4_en_GB.pdf)) |
| Needs a licence bought with the server, and a TPM 2.0 that is switched on | read from the guide and InfoHub |
| Parts that only trade places are reported only when the check is told to mind the order | read from the guide |
| Dell still describes it as a service for PowerEdge; no price shown | read from Dell, summarised ([page](https://www.dell.com/en-us/lp/dt/open-manage-secure-component-authentication)) |
| A server with 33 listed parts, and which ones change | illustrative |

## The picture

There is no figure of a machine to pair with. Dell's InfoHub page has [one drawing](https://i.dell.com/assetlink/img/global/-dl12v96g-original.jpeg), which was not looked at. The map can borrow the inside of a server that already has a twin, such as `DellPowerEdgeR770`, and mark the listed parts on it. Show Dell's picture live or not at all (skill, step 8). Do not copy it.

## The map

Three places from left to right: factory, road, your rack. In the rack, an open server with its 33 parts outlined. Beside it, **the signed list, one line to a part**, and **a second list, read from the machine today**. A line between the two is whole or broken. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `compare`. **Ledger:** the 33 parts on the list: matching, not matching, not yet compared. The total is 33 on every step: 2 processors, 16 memory modules, 8 drives, 2 supplies, 2 cards, and the iDRAC, TPM and mainboard.

| Step | What happens | Match / mismatch / not compared |
|---|---|---|
| 1 | Built, listed and signed at the factory | 33 / 0 / 0 |
| 2 | In the loading bay. It may be the same server, and nobody knows | 0 / 0 / 33 |
| 3 | The check is run | 33 / 0 / 0 |
| 4 | The same day in another story: one memory module was changed on the road | 32 / 1 / 0 |
| 5 | A year on, two drives and a memory module have been replaced under warranty. The check is run again | 30 / 3 / 0 |

Step 3 makes the claim. Steps 4 and 5 are the price: the first is an attack, the second is good maintenance, and the report looks the same.

## Components, builds and tour

- **Categories:** the signed list, the program and where it runs, the licence, parts covered, chassis checks for the MX7000, cards that prove themselves, tamper switches and seals, keeping a record of repairs.
- **Builds:** A bank that opens crates at its own dock and runs the check once, which gets all it paid for. A firm that buys through a reseller who adds memory first, which gets a mismatch on the first day.
- **Signature step:** `the-list-was-closed-at-the-factory`
- **Question:** A year after delivery a failed drive is replaced by Dell. What does the check report? A: a match, because Dell did it. B: a mismatch. C: nothing, the drive is new. Answer: B.

## Tests that only this twin has

- The three columns add to 33 on every step.
- The list never changes after step 1.
- A replaced part is a mismatch whoever replaced it.
- Two modules that trade places are a match in one mode and a mismatch in the other.

## Open questions

- Whether Dell can now issue a new list after a repair. The guide read here is for versions up to 1.93 and says part replacement is not covered. If a later one covers it, step 5 becomes the history of the product and the idea is weaker.
- What a part that was added, and not swapped, looks like in the report.
- What the check says about firmware. Only parts are listed above.
- Whether servers of the newest generation use the same program and name.
