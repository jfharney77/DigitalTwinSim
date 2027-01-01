# DellSafeSupplyChain

A twin of Dell SafeSupply Chain. Its one idea: **Tape on the box and a seal on the pallet that remember being opened: they lock nothing, and they tell you nothing if nobody at the door looks.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSafeSupplyChain.md`](../product_specs/DellSafeSupplyChain.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSafeSupplyChain        # backend :8314, frontend :5487
```

Trace endpoint: `GET /api/arrive` (7 steps, the last 5 of them the act, `arrive`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-seal-inside-the-other` (`#tour/one-seal-inside-the-other`); the beat before it, `a-cut-strip`, carries the question.

## The act

What is known about the pallets, in pallets. The rows add to the last column on every step.

| Step | Label | Looked at, and in order | Looked at, and an open question | Nobody can say | Pallets at the door |
|---|---|---|---|---|---|
| 2 | Ordered without seals | 0 | 0 | 10 | 10 |
| 3 | With seals, and somebody looks | 10 | 0 | 0 | 10 |
| 4 | One pallet was opened on the way | 9 | 1 | 0 | 10 |
| 5 | The seal inside the seal | 10 | 0 | 0 | 10 |
| 6 | Friday afternoon | 3 | 0 | 7 | 10 |

Under the map the reader sets "Seals ordered" (4 choices) and "Pallets opened on the road" (4 choices) and "Pallets somebody looks at" (4 choices). The page looks up one of 64 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Dell tamper-evident tape added to seal the system box." "Dell tamper-evident pallet seals added before shipping to final destination." [Dell SafeSupply Chain data sheet](https://www.delltechnologies.com/asset/en-nz/solutions/business-solutions/technical-support/dell-safesupply-chain-datasheet.pdf), read 2026-12-30.
- The seals and the wiped drives are paid extras, ordered together with business PCs, and are offered in North America only. [Dell SafeSupply Chain data sheet](https://www.delltechnologies.com/asset/en-nz/solutions/business-solutions/technical-support/dell-safesupply-chain-datasheet.pdf), read 2026-12-30.
- The sheet says nothing about numbers on these seals, and nothing about what to do when one is broken. [Dell SafeSupply Chain data sheet](https://www.delltechnologies.com/asset/en-nz/solutions/business-solutions/technical-support/dell-safesupply-chain-datasheet.pdf), read 2026-12-30.
- Drives can be wiped before delivery by the American standard NIST SP 800-88. A drive that can't be wiped is destroyed. [Dell SafeSupply Chain data sheet](https://www.delltechnologies.com/asset/en-nz/solutions/business-solutions/technical-support/dell-safesupply-chain-datasheet.pdf), read 2026-12-30.
- Beside the seals Dell offers a comparison of the parts in a PC with a list from the factory. Its cloud form is offered worldwide. [Dell SafeSupply Chain data sheet](https://www.delltechnologies.com/asset/en-nz/solutions/business-solutions/technical-support/dell-safesupply-chain-datasheet.pdf), read 2026-12-30.
- On trucks loaded for one customer Dell describes a further seal: a numbered bolt on the doors, "verified by the customer upon arrival". [Dell, Supply Chain Security](https://www.delltechnologies.com/asset/en-ie/solutions/business-solutions/legal-pricing/dell-supply-chain-security.pdf), read 2026-12-30.

**Worked out from those**

- 10 pallets of 50 boxes are 500 PCs. With both seals a look takes 10 pallet seals, and 50 box tapes for each pallet that was opened. With box tape alone it takes all 500.

**Chosen for this example**

- The delivery of 10 pallets, the one that was opened, the seven unpacked unseen, and the way over a port and customs.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- In step 4 the spec says that customs had looked under the wrapping. A seal can't tell who it was, so the twin says that it may have been customs and that nobody will know.
- The pallet's own seal stays broken on the map after the boxes are found whole. Only the row in the ledger changes, from an open question to settled.
- The panel has a choice the spec did not have, box tape without pallet seals, because it shows what the outer seal is good for: 60 looks and not 500.
- Open: whether the pallet and box seals carry numbers. Dell's sheet doesn't say. Dell does describe numbered bolts on truck doors, which is a different seal.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- ten pallets on every step
- a broken seal never becomes whole again
- without somebody who looks no pallet is ever in order
- two seals need sixty looks where one needs five hundred
- a pallet seal alone leaves the question open
- nothing ever reaches the phone
- an unseen pallet is worth no more than one without seals

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
