# PowerEdge slot bifurcation: splits one wide slot into four narrow ones, and if nobody says so, three of four drives aren't there

- **Twin:** `DellSlotBifurcation` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellPowerEdgeR7515` counts lanes and feeds 24 drives with them. `DellPowerEdgeR670` shows to which processor each slot belongs. The spec for `DellNICPartitioning` makes four cards of one by software. This one is about a slot with lanes enough for everything on the card, and about a question that has to be answered before the start.

## The idea

A card with four fast drives is put into a wide slot. The slot has sixteen lanes, each drive needs four, and four times four is sixteen. It fits exactly. Then the server starts and finds one drive. The other three are plugged in, they have current, and their lanes are laid. But the processor thinks that the slot is one wide road with one house at its end. It rings at the first house, somebody opens, and it is content. Nobody told it that the road divides into four. That is a setting in the BIOS, and it is called bifurcation. A simple card can't do the dividing itself, since it is only wires. On the servers that Dell builds itself, the right setting is made in the factory. But if someone later presses "load defaults" because something else is wrong, it is gone. And after the next start so are three drives, with everything that was on them.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A network card with two controllers needs the slot split into two halves. With "Platform Default Bifurcation" only one of its ports is seen | read from Dell, summarised ([article 000221187](https://www.dell.com/support/kbdoc/en-us/000221187/dell-intel-100g-2p-e810-2c-adapter-only-has-one-port-enumerated)) |
| Servers from Dell's factory are set to "Auto Discovery of Bifurcation". "Load BIOS Default" can undo it | read in the same article |
| It is found in the BIOS under Integrated Devices, Slot Bifurcation, and also in the iDRAC | read in the same article |
| A customer put a Dell card with four M.2 drives into a T430 and saw one. Dell's answer was that this server can't split a slot, and that the T440 is the first of its line that can | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/poweredge-hardware-general/dell-ultra-speed-drive-quad-nvme-m2-pcie-x16-card-on-poweredge-t430-recognize-only-1-drive/647f8c03f4ccf8a8dec39522)) |
| Dell calls its own interposer card passive. The slot has to bring enough lanes, and in one that has only four, one drive is seen | read from Dell, summarised ([article 000149155](https://www.dell.com/support/kbdoc/en-id/000149155/pcie-ssd-m-2-interposer-card-faq)) |
| A card with a switch chip of its own does without the setting. A customer found such cards for four drives about six times as dear as simple ones | read in Dell's forum, summarised, a customer's figure ([thread](https://www.dell.com/community/en/conversations/poweredge-hardware-general/poweredge-r450-bifurcation-and-boot-pci-timing-errors/647fa070f4ccf8a8de5737c0)) |
| That the first drive is seen and not another | inferred from Dell's article on the interposer card, which names slot 1 |

**Added up:** 16 lanes are four times 4. If the slot counts as one road, 4 are used, and 12 lead to houses at which nobody rings.

## The picture

No address of a picture was seen. Use a drawing of a wide road with four houses. Do not copy anything.

## The map

From a processor comes a road with sixteen tracks. **It runs to a square with four houses, and each house has four tracks to its door.** In each house a light is on. **At the beginning of the road stands a signpost, and on it is either one arrow or four.** A postman stands beside it. **If there is one arrow, he goes to the first house, rings, writes down "one house" and goes back.** The other three have their doors open and wait. **If there are four arrows, four postmen set out.** Beside the signpost is a red button with the words "as it was at the beginning". **When it is pressed, the four arrows become one again.** On a side road stands another square, with a junction of its own in the middle, and there it doesn't matter what the signpost says. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `one-arrow-or-four`. **Ledger:** the 16 lanes of one slot: in use, leading to a drive that isn't seen, leading to nothing. The total is 16 on every step.

| Step | What happens | In use / unseen / to nothing | Drives that the server finds |
|---|---|---|---|
| 1 | The slot is empty | 0 / 0 / 16 | 0 |
| 2 | The card with four drives, and the setting is "platform default" | 4 / 12 / 0 | 1 |
| 3 | The setting is "auto discovery" | 16 / 0 / 0 | 4 |
| 4 | A year later somebody loads the BIOS defaults for another reason | 4 / 12 / 0 | 1 |
| 5 | A dearer card with a switch chip, and still "platform default" | 16 / 0 / 0 | 4 |

Step 2 makes the claim: every drive is well, every lane is there, and three quarters are missing. Step 4 is the cost of a setting that one makes once and forgets. If the four drives were one large volume, it is broken now, although no drive is. Step 5 is what it costs not to depend on it.

## Components, builds and tour

- **Categories:** road, track, house, signpost, postman, red button, junction, square.
- **Builds:** The four-drive card. The network card with two halves. An older server without the setting.
- **Signature step:** `three-lit-houses-nobody-rings`
- **Question:** A card with four drives shows only one after a BIOS reset. What is broken? A: three drives. B: the card. C: nothing. Answer: C.

## Tests that only this twin has

- The three figures add to 16 on every step.
- Changing the setting never changes how many drives are plugged in.
- With one arrow, a simple card never shows more than one drive.
- With a switch chip on the card, the setting has no effect.

## Open questions

- Which slots of today's servers can be split into four? Dell's manuals have a table for each, and it has to be read for the server that is shown.
- Does auto discovery also recognise cards that Dell doesn't sell? The customer with the R450 had no luck with it.
- What does a RAID over the four drives do when three come back later? This depends on the software and wasn't read.
