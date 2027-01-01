# Dell laptop eSIM: has no card to lose, so the phone plan can't be moved to the spare laptop either

- **Twin:** `DellLaptopESIM` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellPro14Premium` has a 5G modem and is about a repair from afar. The spec for `DellMigrate` moves files and settings from an old PC to a new one. The spec for `DellKeepYourHardDrive` is about a part that stays with the owner. This one is about something that stays in the broken machine.

## The idea

A laptop with a modem needs a contract with a phone company, and for thirty years that contract has been a small piece of plastic. It can be lost, bent or put in the wrong way round, and nobody will miss that. In its place there is now a chip inside the laptop that doesn't come out, and the contract is loaded into it over the Internet. It arrives in a minute, and several fit side by side. But the plastic could do one thing that nobody thought of as a feature. When a laptop broke in the field, one pulled the card out, put it into another, and drove on. What is loaded into a chip can't be pulled out. The contract sits in the broken laptop, and for the spare one it has to be written again. That takes the phone company, and to fetch it the spare laptop needs the Internet, which is what it was going to get from it.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Some Dell laptops take a card and have an eSIM as well. Only one of the two can be active at a time | read from Dell, summarised ([guide for the Latitude 5430](https://www.dell.com/support/manuals/en-us/latitude-5430-laptop/sim_esim_guide)) |
| To load an eSIM the laptop needs Wi-Fi or a card that is already working | read from Dell, summarised ([activation guide](https://delltechnologies.com/asset/fr-be/products/laptops-and-2-in-1s/technical-support/connected-pc-sim-activation-guide.pdf)) |
| The eSIM can't leave the PC. It isn't in a backup or in a copy of the disk | read in the same guide |
| If it is deleted, one "might need to contact your mobile Carrier to add it again" | quoted from the same guide. Microsoft says the same ([page on eSIM](https://support.microsoft.com/en-us/windows/0e255714-f8be-b9ef-9e84-f75b05ed98a3)) |
| When Windows is reset it asks whether to delete the eSIM. With "no" it stays | read in Dell's guide |
| For many laptops at once, the phone company works from two numbers of each device, which are printed on the box | read in Dell's guide |
| How a contract is moved from a broken laptop to another one | not known. Dell's guide doesn't describe it |
| That the phone company has to write it again for the new device | inferred from the rows above |
| Eight laptops with contracts, half with a card and half with an eSIM, and two that break | illustrative |

**Added up:** 8 contracts. Two laptops break, one of each kind. One contract moves by hand in a minute. The other one needs a call, two numbers and a place with Wi-Fi.

## The picture

No address of a picture was seen. Use a drawing of two laptops side by side, one with a tray. Do not copy anything.

## The map

Two laptops lie open on the bonnet of a van, and both have a crack across the screen. Two whole ones lie beside them. **In the side of the first a small tray stands open, and between two fingers there is a card on its way from the broken one to the whole one.** **The second has no tray. In its middle there is a chip with a contract written on it, and it is riveted to the board.** **A hand reaches for it and finds nothing to hold.** Above the whole laptop beside it there is a cloud with a phone company in it, where somebody is writing the contract again, letter by letter. **From there a line goes down to the laptop, and it runs through the aerial of a café.** In a drawer lies an old laptop that has been sold, and a contract still shines in it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `nothing-to-pull-out`. **Ledger:** eight contracts: in a laptop that works, stuck in a broken one, being written again by the phone company. The total is 8 on every step.

| Step | What happens | Working / stuck / being written | Calls to the phone company |
|---|---|---|---|
| 1 | Eight laptops are on the road, four with a card and four with an eSIM | 8 / 0 / 0 | 0 |
| 2 | Two break, one of each kind | 6 / 2 / 0 | 0 |
| 3 | The card is pulled out and put into a spare laptop | 7 / 1 / 0 | 0 |
| 4 | For the other one somebody calls and reads out the numbers of the spare laptop | 7 / 0 / 1 | 1 |
| 5 | In a place with Wi-Fi the spare laptop fetches its contract | 8 / 0 / 0 | 1 |

Step 3 makes the claim: two spare laptops lie on the table, both are whole, and only one can go back to work. The cost of the card is known. It gets lost, it gets stolen, and somebody has to send it by post. The eSIM saves that for eight laptops on the first day and asks for it back from one on the worst day. A company that takes one card along for emergencies has both, because the card and the eSIM don't exclude each other in the machine, only in use.

## Components, builds and tour

- **Categories:** card, tray, chip, contract, spare laptop, phone company, Wi-Fi, drawer.
- **Builds:** All with a card. All with an eSIM. All with an eSIM, and one card in the glove box.
- **Signature step:** `the-plan-stays-in-the-broken-one`
- **Question:** A laptop with an eSIM breaks in the field, and a spare one of the same model lies in the van. What gets the spare one online over the phone network? A: a copy of the old disk. B: a new profile from the phone company, loaded over Wi-Fi. C: pulling the eSIM out. Answer: B.

## Tests that only this twin has

- The three figures add to 8 on every step.
- Copying the disk never changes the ledger.
- No contract is in two working laptops at once.
- Step 5 can't happen without another way to the Internet.

## Open questions

- Some phone companies let a contract be moved with a code from their website and no call. That would shorten step 4, and it depends on the company.
- Is the chip on the modem card or on the main board? If it is on the modem, a repairer could move the card, and the claim would have an exception. It wasn't found.
- Which of the laptops sold today have both a tray and an eSIM? Dell says "some".
- A laptop that is sold or sent back with its eSIM still in it is a story of its own. Dell's guide says that a reset asks about it, and the drawer in the map hints at it.
