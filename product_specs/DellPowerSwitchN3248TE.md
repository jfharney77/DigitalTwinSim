# PowerSwitch N3248TE-ON: joins up to twelve switches into one with a single name, and needs a last cable back to the first so that they stay one

- **Twin:** [`DellPowerSwitchN3248TE/`](../DellPowerSwitchN3248TE/README.md) · **Family:** network · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerSwitchS5448F` makes two switches look like one to a server, while each keeps its own head. `DellPowerSwitchE3200` shows how a switch of this build starts up. Here there is one head for all, and the question is what happens when the body is cut in two.

## The idea

An office with 380 sockets needs eight switches. Looked after one by one, that means eight names, eight passwords and every change eight times. These can be joined at the back by short, fast cables, and from then on they are one switch with 384 ports. One of them is the boss and another stands ready to take over. Seven cables are enough to join eight. An eighth, from the last back to the first, seems to do nothing at all. It is the most important one. If a cable in the middle fails, a chain falls into two pieces. The piece without a boss chooses a new one, and now two bosses use the same name and the same address. With the eighth cable the chain is a ring, and a ring with one cut is still in one piece.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 48 copper ports at 1 Gb/s, 4 at 10 Gb/s, and two ports at 100 Gb/s on the back for joining | read from Dell, summarised ([data sheet of the N3200 series](https://www.delltechnologies.com/asset/de-ch/products/networking/technical-support/dell-networking-n3200-powerswitch-specsheet.pdf), June 2023) |
| Up to 12 switches under one address, joined at 400 Gb/s | read from the same sheet |
| The boss runs everything through one address, and the one that takes over inherits it | read from Dell, summarised ([guide for the older N4000 series](https://i.dell.com/sites/csdocuments/Shared-Content_data-Sheets_Documents/en/Stacking_Dell_Networking_N4000.pdf)) |
| A ring survives the loss of any one switch or cable. A chain can end up with several bosses and a quarrel over the address | read from the same guide |
| When the boss fails, the gap is 50 milliseconds at most | read from the same guide |
| New software goes to the boss, which hands it to all. Then all of them restart together | read from the same guide |
| That the N3248TE-ON behaves like the N4000 in this | inferred, since both use the same kind of software. To check with Dell before building |
| It is still shown on Dell's page for Hong Kong | read from Dell, summarised ([series page](https://www.dell.com/en-hk/shop/ipovw/networking-n3200-series), October 2026) |
| Eight switches in one office | illustrative |

**Added up:** 8 x 48 = 384 sockets. A chain of eight has 7 cables and a ring has 8. After one cut a ring is a chain of eight. After one cut a chain is two pieces, for example 5 and 3, and 5 + 3 = 8.

## The picture

- **From Dell's page for Hong Kong:** [the switch](https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/dell-enterprise-products/networking-products/n3200-series/pdp/networking-powerswitch-n3248te-on-bk-gallery-4.psd?fmt=pjpg&pscan=auto&scl=1&hei=402&wid=1340&qlt=100,1&resMode=sharp2&size=1340,402&chrss=full).

The address comes from Dell's page; the picture was not looked at. If it shows the front, the joining ports aren't on it, since they are on the back. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Eight switches one above the other, seen from behind. **Short cables run from each to the next, and one long one from the lowest back up to the top.** On the boss sits a crown, and on the one that stands ready a grey one. **Beside the pile hangs a single name plate.** When the pile is cut, the plate doubles, and both read the same. At the right the desks with their sockets, coloured by the crown they belong to. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `stack`. **Ledger:** the eight switches: under the first boss, under a second one, not working. The total is 8 on every step.

| Step | What happens | First boss / second boss / not working |
|---|---|---|
| 1 | Seven cables, no eighth. One in the middle fails | 5 / 3 / 0 |
| 2 | It is replaced, and the eighth is put in | 8 / 0 / 0 |
| 3 | The same cable in the middle fails again | 8 / 0 / 0 |
| 4 | The boss itself fails. The one that stood ready takes the crown and the address | 0 / 7 / 1 |
| 5 | The switch is back. New software is put in, and all of them restart together | 0 / 0 / 8 |

Step 3 makes the claim: the same fault as in step 1, and nobody notices. In step 4 there is a second boss as well, but the first is gone, so there is no quarrel. Step 5 is the cost of being one. A pair like the S5448F can restart its halves one after the other, and this pile can't.

## Components, builds and tour

- **Categories:** switches, joining ports, short cables, long cable, boss, stand-in, address, sockets, software, restart.
- **Builds:** An office floor with eight switches and quiet nights. A hospital that never has a quiet night, where one pile for everything is the wrong choice.
- **Signature step:** `the-cable-that-seems-to-do-nothing`
- **Question:** Eight switches are joined by seven cables and work well. What does the eighth bring? A: more speed at the desk. B: more ports. C: nothing until another one fails. Answer: C.

## Tests that only this twin has

- The three figures add to 8 on every step.
- A ring with one cut never has two bosses.
- Two living bosses with one address can only follow a cut in a chain or two cuts in a ring.
- A restart for new software always takes all switches of the pile.

## Open questions

- Does the N3200 series restart all at once too, or can it do it one by one? The guide read is for its forerunner.
- What do the desks under the second boss notice in step 1? Probably that some doors to the outside are gone. That wasn't read.
- The improvement catalog once passed this model over, because its hardware is close to the E3200. A forum user says that the E3200 doesn't join like this, and that is the reason to take it up.
