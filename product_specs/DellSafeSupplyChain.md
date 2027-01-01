# Dell SafeSupply Chain: seals the box so that you can see it was opened, and leaves the looking to you

- **Twin:** [`DellSafeSupplyChain/`](../DellSafeSupplyChain/README.md) · **Family:** lifecycle · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSafeBIOS` asks from outside whether the firmware is right. The spec for `DellSecuredComponentVerification` compares the parts in a machine with a list from the factory. Here nothing is measured inside. It is about tape and stickers, and about whether anybody looks at them.

## The idea

Between the factory and a desk a PC spends days on lorries, in halls and at customs. Anybody who wants to put something into it has the best chance there. For a fee Dell puts a tape on the box that can't be taken off without a trace, and another seal on the whole pallet. That doesn't lock anything. A knife opens it as fast as any other tape. All it does is remember. And it remembers one thing only: somebody was here. It doesn't say who, or whether it was a thief or an officer with a stamp. It also doesn't call. If the pallet is unpacked on a busy Friday by somebody who has never heard of the seals, they were paid for and have told nobody anything.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Tape on the box that shows tampering, and seals and labels on pallets, put on before the last leg of the journey | read from Dell, summarised ([data sheet](https://www.delltechnologies.com/asset/en-nz/solutions/business-solutions/technical-support/dell-safesupply-chain-datasheet.pdf), copyright 2025) |
| Drives can also be wiped before delivery, by a known American standard. A drive that can't be wiped is destroyed | read from the same sheet |
| It costs extra and has to be ordered with the PCs | read from the same sheet |
| These parts of the offer exist in North America only | read from the same sheet |
| A comparison of the parts with a list from the factory is offered beside it. One form of it is available worldwide | read from the same sheet |
| What to do when a seal is broken | not in the sheet |
| 500 PCs on 10 pallets | illustrative |

**Added up:** 10 pallets with 50 boxes each are 500 PCs. A look at ten pallet seals takes minutes. If one is broken, 50 box seals have to be looked at, and that is a tenth of the delivery and not all of it.

## The picture

The data sheet was read as text, and no picture address was seen. Use a drawing of a box with tape across the lid, once whole and once with the word that appears when it is pulled off. Say that it is drawn. Do not copy anything.

## The map

A road from left to right, from a factory to an office, with a hall, a ship and a customs house along it. On it stands a pallet with small boxes. **A strip runs round the whole pallet, and a shorter one runs over the lid of each box. Where somebody has lifted one, it has turned red.** At the end stands a door, and beside it **a person with a list who looks at the strips. In some steps the place where the person should be is empty.** Nothing leads from the strips to a telephone. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `arrive`. **Ledger:** the ten pallets at the door: looked at and in order, looked at and broken, not looked at or nothing to look at. The total is 10 on every step.

| Step | What happens | In order / broken / nobody knows |
|---|---|---|
| 1 | Ordered without seals | 0 / 0 / 10 |
| 2 | With seals, and somebody looks at all of them | 10 / 0 / 0 |
| 3 | One pallet was opened on the way | 9 / 1 / 0 |
| 4 | On that one the 50 boxes are checked, and every box seal is whole. Customs had only looked under the wrapping | 10 / 0 / 0 |
| 5 | The next delivery comes on a Friday afternoon. Seven pallets are unpacked before anybody thinks of the list | 3 / 0 / 7 |

Step 4 makes the claim: two seals, one inside the other, turn a broken pallet into a question that can be answered. Step 5 is the cost. The same money was spent, and for seven pallets it is the same as in step 1.

## Components, builds and tour

- **Categories:** box tape, pallet seal, list, person at the door, stations on the way, wiped drive, comparison of the parts, order.
- **Builds:** A public office that has to prove where its PCs have been. A small firm that buys five laptops in a shop, where nobody could look at a seal.
- **Signature step:** `one-seal-inside-the-other`
- **Question:** A pallet seal is broken when it arrives. What do you know for certain? A: something has been put into a PC. B: somebody opened the pallet. C: a thief was there. Answer: B.

## Tests that only this twin has

- The three figures add to 10 on every step.
- A broken seal never becomes whole again.
- Without somebody who looks, no pallet is ever in order.
- The seals never change what is in the boxes.

## Open questions

- Do the seals carry numbers that reach the customer by another way? Without them a clever person could replace a seal. The sheet doesn't say.
- What does Dell do when a customer reports a broken seal?
- What does it cost for each PC? No price was read.
