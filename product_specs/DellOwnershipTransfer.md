# Dell Ownership Transfer: hands over the repair contract with the laptop, if somebody remembers whose laptop it was

- **Twin:** [`DellOwnershipTransfer/`](../DellOwnershipTransfer/README.md) · **Family:** lifecycle · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellCircularDesign` follows what a laptop is made of. The spec for [`DellPCaaS`](DellPCaaS.md) rents one out and takes it back. This one follows a thing that can't be seen and that most people lose when they sell.

## The idea

Somebody buys a laptop with three years of repairs at home and sells it after one. Two years of repairs are still in it. They have been paid for, and they hang on the laptop and not on the person. On its underside is a small number, the service tag, and at Dell there is a sheet of paper with this number, the contract, and a name. The name is the old one. If the new owner's screen goes dark, they ring up and are asked for a name they don't know. Nothing is wrong with the contract. It lies there and waits for somebody to change one line on a form. The form costs nothing but asks for what one no longer has two months after the sale, the exact name and address of the one who bought it first. So it is a matter of five minutes on the day of the sale, or perhaps not at all.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A device bought at an auction, from a private person or a third-party dealer needs a transfer of ownership | read from Dell, summarised ([guide to transfers](https://www.dell.com/support/kbdoc/en-us/000125103)) |
| Asked for are the service tag and the first owner's name and address. Either of the two may send the form | read in the same guide |
| Incomplete or wrong details delay it or can lead to a refusal, and Dell may ask for proof of purchase | read in the same guide |
| It takes 7 to 10 business days in the same country and 15 to another | read in the same guide |
| A contract usually holds only in the country of purchase. On request it may move, if the service exists there. Some kinds can't always move | read in the same guide |
| Companies can hand over up to 5,000 devices in one file | read from Dell, summarised ([bulk transfer](https://www.dell.com/support/kbdoc/en-in/000212140/bulk-ownership-transfer?lang=en)), from India |
| The transfer is free | not read in so many words. No price is named |
| Without a transfer the new owner gets no repairs | inferred. How strict Dell is on the telephone isn't said |
| Three years of repairs, sold after one | illustrative |

**Added up:** 36 months less 12 are 24, which the new owner takes over in the laptop. Ten business days are half a month. After that 23.5 are left. If the first owner can't be found, 24 months lie idle that somebody has paid for.

## The picture

No address of a picture was seen. Use a drawing with a laptop, a number and a card index. Do not copy anything.

## The map

A laptop passes from one hand to another, and money goes back. **Under the laptop hangs a tag with a number, and from it a thread runs to a card in a long card index.** **On the card stand the number, a bar for the months that are left, and a name.** The laptop has already arrived on the right. **The name on the card still belongs to the one on the left.** Beside the index lies a small form with four lines, and the third is empty. Below, a bar with 36 squares shows which months are used, which can be used, and which are there and no use to anyone. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `name`. **Ledger:** the 36 months of repairs: used up, at the present owner's service, idle. The total is 36 on every step.

| Step | What happens | Used up / at service / idle | Name on the card |
|---|---|---|---|
| 1 | Bought new | 0 / 36 / 0 | the first owner |
| 2 | Sold after a year | 12 / 0 / 24 | the first owner |
| 3 | The form was sent the same day, and half a month has passed | 12.5 / 23.5 / 0 | the second owner |
| 4 | The second owner moves to another country | 12.5 / 0 / 23.5 | the second owner |
| 5 | A second form, and three weeks later the contract is there too | 13.2 / 22.8 / 0 | the second owner, new country |

Step 3 makes the claim: nothing has been bought, and two years of repairs are there. Step 2 is where most used laptops stay for good. Step 5 works only if this kind of repair exists in the new country.

## Components, builds and tour

- **Categories:** laptop, service tag, card, name, months, form, proof, country, bulk file.
- **Builds:** A private sale with the form filled in at the kitchen table. A find at an auction without a first owner. A company that sells 3,000 laptops at once.
- **Signature step:** `one-line-on-a-form`
- **Question:** You buy a used laptop with two years of Dell repairs left. What do you need most urgently from the seller besides the laptop? A: the original box. B: the name and address under which it was first bought. C: the password for their Dell account. Answer: B.

## Tests that only this twin has

- The three figures add to 36 on every step.
- A transfer never adds a month.
- The first figure grows with time, whether the months can be used or not.
- With an unknown first owner, the idle months stay idle until the end.

## Open questions

- Does Dell repair a used laptop without a transfer, if one is friendly on the telephone? If so, the idle months aren't quite idle.
- Does the cover for accidents move along as well? The guide says that some kinds aren't always transferable, and that is about the country.
- What does Dell do if a laptop was reported stolen? The form would be the place where it is noticed.
