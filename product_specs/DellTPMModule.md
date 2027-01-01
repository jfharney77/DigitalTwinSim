# PowerEdge TPM 2.0 module: binds itself for life to the first board it is plugged into, and when the board dies the server doesn't know itself

- **Twin:** [`DellTPMModule/`](../DellTPMModule/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellSafeID` keeps fingerprints in a chip of its own. The spec [`DellSecureEnterpriseKeyManager`](DellSecureEnterpriseKeyManager.md) keeps the keys in another building. Here the key is inside the server, and the subject is the day on which a repair looks like a burglary.

## The idea

A TPM is a small chip that keeps a secret and gives it out only if everything round it is as it was yesterday. In a PowerEdge it is a little card with a screw that needs a special tool. As soon as it has been plugged in, it and the board belong together. If someone pulls it out, the bond is broken, and the card is no good any more, neither here nor in another server. That is as it should be. A thief can take the card or the disks, and neither will talk to him. But a board can also simply break. Then a technician comes with a new one, does everything right, and to the server it looks exactly as if it had been stolen. The new card doesn't know the old secret. The disks are whole, the data is there, and the machine asks for a number that somebody ought to have written down two years ago.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Once the TPM plug-in module is installed, it is cryptographically bound to that specific system board" | read in a copy of Dell's manual, summarised ([page 162](https://www.manualslib.com/manual/3325648/Dell-0g8dw.html?page=162)), it seems for the R640 |
| If it is taken out, the bond breaks, and it can be used neither there again nor on another board | read in the same manual |
| It is held by a screw for a special driver that comes with it, and by a plastic rivet | read from Dell, summarised ([film on the R750](https://www.dell.com/support/contents/en-vc/videos/videoplayer/how-to-install-tpm-on-poweredge-r750/1700839778818070032)) |
| VMware's ESXi, from 7.0 U2 on, seals its settings with the TPM. After a change of parts the server can stop with a purple screen | read from Dell, summarised ([article 000318876](https://www.dell.com/support/kbdoc/en-au/000318876/poweredge-vsphere-esxi-&)) |
| With a recovery key it starts again. Without it, only a new installation of ESXi is left | read in the same article |
| The key can be read out beforehand with one command | read in the same article |
| The virtual machines on shared storage survive a new installation | inferred, since only the server's own settings are sealed |
| 12 servers, one broken board a year | illustrative |

**Added up:** Reading out the key takes a minute for each server, 12 minutes in all, once. A new installation takes, let us say, half a day. If one board breaks a year, the twelve minutes have paid for themselves on the first occasion.

## The picture

No address of a picture was seen. Use a drawing of the card on its board. Do not copy anything.

## The map

In the middle lies a server's board, and on it sits a card no larger than a thumbnail. **From the card a fine thread runs into the board, and it can be seen that it was tied and not plugged in.** Beside it stand the disks, each with a small lock. **All the locks look towards the card and not towards a person.** To the right lies a second board, new and bare, and next to it a new card. **The old card hovers between the two with its thread torn, and has gone grey.** At the edge of the picture is an envelope with a long number on it. In one of two versions the envelope is empty. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `bound`. **Ledger:** 12 servers: start by themselves, ask for the key, can only be installed anew. The total is 12 on every step.

| Step | What happens | By themselves / ask / anew | Where the key is |
|---|---|---|---|
| 1 | Each has its card, and ESXi has sealed its settings | 12 / 0 / 0 | in the card, and nowhere else |
| 2 | The keys of eight servers are read out and put in the safe. Then the phone rings | 12 / 0 / 0 | for eight also in the safe |
| 3 | The board of one of the eight breaks. A new one goes in, with a new card | 11 / 1 / 0 | in the safe |
| 4 | Somebody types it in, and the new card takes over the seal | 12 / 0 / 0 | in the safe |
| 5 | A year later a board breaks in one of the other four | 11 / 0 / 1 | in the old card, which is grey |

Step 3 makes the claim: nothing has been stolen, all the disks are whole, and the server refuses. Step 5 is the cost. The card has done exactly what it was bought for, and against its owner.

## Components, builds and tour

- **Categories:** card, screw and driver, board, bond, seal, recovery key, hypervisor, Windows with BitLocker, safe.
- **Builds:** A cluster with VMware. A single Windows server with encrypted disks. A server without a TPM, which starts for everybody, thieves included.
- **Signature step:** `a-repair-looks-like-a-theft`
- **Question:** A server's board is broken. The technician puts the old TPM card on the new one. What happens? A: all is as before. B: the card doesn't work there, and the key is needed. C: the card erases the disks. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- A card that has been taken out never works again, on any board.
- After a change of board, a server never starts without the key.
- Whether a server can be saved depends only on whether its key was read out before.

## Open questions

- Which newer servers still have the card, and which have the chip on the board or in the processor? The manual and the film read are for the generations up to 15.
- Does Dell's technician ask for the key before the old board comes out? If it still starts, that would be the last chance.
- What other changes break the seal? The article also names a new processor and an empty clock battery. Then it wouldn't need a broken board at all.
