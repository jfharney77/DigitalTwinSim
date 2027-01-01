# Dell BIOS update: opens as usual or stops at a 48-digit number, depending on who delivered it

- **Twin:** [`DellBIOSUpdateBitLocker/`](../DellBIOSUpdateBitLocker/README.md) · **Family:** client · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPro14Premium` brings back a laptop that won't start, from a distance. The spec for `DellTPMModule` is about a server that has got a new board. The spec for `DellTrustedUpdateExperience` is about the day on which an update comes. This one is about two postmen with the same parcel.

## The idea

The disk in a laptop is locked, and the key lies in a small chip. The chip hands it over each morning without a word, if everything in the machine is as it was the day before. That is the whole trick, and nobody notices it. But a new BIOS is exactly that, something that isn't as it was the day before. So a careful postman tells the lock first: I am coming tonight with something new, look away once. Then he delivers, the machine starts, the chip looks at the new state and learns it. Another postman brings the same parcel and says nothing. In the morning the screen is blue and asks for 48 digits. Nothing is broken. The update is good, the disk is whole, and the lock does what it was bought for. Only somebody has to have the number, and for many people that is the first time that they hear there is one.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| BIOS 1.2.0 for the Dell 14 Plus (DB14255), its 2-in-1 (DB04255) and the 16 Plus (DB16255) could end at the recovery screen when it came through Windows Update | read from Dell, summarised ([article 000358493](https://www.dell.com/support/kbdoc/en-in/000358493/)) |
| Through Dell SupportAssist or from Dell's own page it didn't | read in the same article |
| Dell's reason: the update changes security settings, and Windows Update doesn't suspend BitLocker for it | read in the same article |
| The key has 48 digits. It may be in a Microsoft account, with the company's IT, on paper or on a USB stick. The first eight digits of its ID show which one belongs | read in the same article |
| If the lock isn't suspended before a BIOS update, the laptop can ask at every start from then on | read from Dell, summarised ([article 000134415](https://www.dell.com/support/kbdoc/000134415)) |
| Without the key, the data can be lost or Windows must be installed anew | read in the same article |
| In 2021 an owner of an XPS 13 9360 had no key anywhere after such an update. Resetting the BIOS and the repair tools didn't help | read in Dell's forum, summarised ([thread](https://www.dell.com/community/XPS/XPS-13-9360-Asks-for-BitLocker-after-Update/td-p/8017862/page/10)) |
| Dell's own tool suspends the lock for one start | inferred, from the fact that it doesn't end at the screen |
| 200 laptops of one kind, and for 15 of them nobody has the key | illustrative |

**Added up:** 200 laptops and 48 digits each are 9,600 digits, read out over the telephone or typed in. At ten minutes a call, 185 calls are almost 31 hours. The other way they are none.

## The picture

No address of a picture was seen. Use a drawing of two postmen at the same door. Do not copy anything.

## The map

In the middle is a laptop with a safe in it, and beside the safe sits a watchman with a photograph of the room. **Each morning he holds the photograph against the room, and if nothing differs, he opens.** From the left comes one postman and from the right the other, and both carry the same parcel. **The left one taps the watchman on the shoulder, and he turns to the wall for one night. In the morning he takes a new photograph.** The right one puts the parcel down and goes. **In the morning the photograph and the room differ in one place, and the watchman crosses his arms.** On the screen are eight boxes with six digits each. **Behind the laptop is a row of drawers, and in one of them is a slip of paper, or isn't.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `two-postmen`. **Ledger:** 200 laptops: working as before, asking for the number, starting again but emptied. The total is 200 on every step.

| Step | What happens | Working / asking / emptied | Calls to IT |
|---|---|---|---|
| 1 | The evening before | 200 / 0 / 0 | 0 |
| 2 | The new BIOS comes by Dell's own tool | 200 / 0 / 0 | 0 |
| 3 | The same BIOS comes by the postman who says nothing | 0 / 200 / 0 | 200 |
| 4 | The number is found for 185 | 185 / 15 / 0 | 15 |
| 5 | The other 15 are installed anew | 185 / 0 / 15 | 0 |

Steps 2 and 3 are two ways to begin the same day, and each starts from step 1. Step 3 makes the claim: the same file, the same laptops, and all of them stand still. Step 5 is the cost, and it was settled long before, on the day when nobody asked where the 15 numbers were.

## Components, builds and tour

- **Categories:** postman, parcel, watchman, photograph, safe, number, drawer, telephone.
- **Builds:** With the tap on the shoulder. Without it, and with every number kept. Without either.
- **Signature step:** `nobody-told-the-lock`
- **Question:** After an update the laptop asks for 48 digits. What is broken? A: the disk. B: the update. C: nothing, the lock saw a change and nobody had told it. Answer: C.

## Tests that only this twin has

- The three figures add to 200 on every step.
- The parcel is the same in step 2 and step 3, byte for byte.
- A laptop never goes from "asking" to "working" without a number.
- With the lock switched off altogether, both postmen are equal, and the safe stands open.

## Open questions

- Is the update still held back at Windows Update? Dell's article was changed in May 2026 and names November 2025 as the expected date, so it may be out of date.
- "All 200" is the worst case. How many of these laptops really stopped, Dell doesn't say.
- Does Dell's tool suspend the lock itself, or does it ask? The twin shows a tap on the shoulder, and that must be looked up first.
