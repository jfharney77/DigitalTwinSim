# A server SSD's reserve: says "saved" before it has saved, because it carries enough power for the last sentence, until the reserve itself fails

- **Twin:** `DellSSDHoldUpPower` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPERC13` keeps its promise through a power cut with a pack on the controller. `DellPERCS160` has no such pack and says done only when it is done. The spec for `DellSSDShelfStorage` is about a drive without power for a year. This one is about the last thousandth of a second, inside each single drive.

## The idea

A flash drive writes quickly into a small buffer and somewhat later onto the flash. If it waited for the flash each time, it would be slow. So it says "saved" as soon as the data is in the buffer. That is a promise about something that hasn't happened yet, and the buffer forgets everything without power. So that it can keep the promise all the same, a server drive has a few small capacitors. When the power goes, they last for just as long as it takes to empty the buffer. Nobody sees them, and nobody thinks of them. And now suppose that precisely this reserve fails. The drive reads and writes as before. Its health figures are good. Only one light in the log has gone on, with a name that says little. From then on the same word, "saved", means something else. It is true as long as the power stays on.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Dell's server SSDs watch their supply. When the voltage falls, the controller moves what is in the buffer onto the flash, with power from a capacitor on the drive | read in Dell's questions and answers, summarised ([article 000137759](https://www.dell.com/support/kbdoc/en-us/000137759/solid-state-drive-ssd-faq)) |
| The capacitor is made larger than needed, so that it is "enough energy for the life of the drive" | quoted from the same article |
| On some SK Hynix drives in Dell's servers the log can show PDR111: the backup device for the volatile memory no longer works correctly | read from Dell, summarised ([article 000537784](https://www.dell.com/support/kbdoc/en-ba/000537784/poweredge-sk-hynix-ps1010-and-ps1030-nvme-ssds-report-volatile-memory-backup-failed?lang=en)) |
| The other signs of health may stay normal. The drive may become slower and may later fail | read in the same article |
| The cause is in the drive's firmware. A new version prevents it and can't bring back a drive that already has it | read in the same article |
| Without such protection, what is in the buffer can be lost at once in a power cut, and the drive's own directory can be damaged | read at Kingston, summarised ([article](https://kingston.com/unitedkingdom/en/blog/servers-and-data-centers/ssd-power-loss-protection)) |
| 100 writes, of which 10 are in the buffer at any moment | illustrative |

**Added up:** of 100 writes that the server believes saved, 90 are on the flash and 10 in the buffer. With the reserve a power cut makes it 100. Without it 90 are left.

## The picture

No address of a picture was seen. Use a drawing of a clerk at a counter with a candle. Do not copy anything.

## The map

A counter in a post office. Behind it a clerk takes letters, stamps each receipt at once and lays the letter in a tray. **On the receipt it says stored. The letter goes from the tray into the safe a little later.** **On the shelf over the tray stands a candle, and beside it lie matches.** If the electric light goes out, the clerk lights the candle and has just enough time to carry the tray to the safe. That has never been needed in all these years. **In the second drawing the candle is burned down to the holder, and everything else is the same: the clerk, the speed, the stamp.** At the edge of the counter stands a small sign, turned towards the wall. Before the counter people go away with their receipts, and not one of them asks about candles. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `stamped-before-it-is-stored`. **Ledger:** the 100 writes for which the server has a receipt: on the flash, in the buffer with a reserve, in the buffer without one. The total is 100 on every step.

| Step | What happens | On the flash / with reserve / without | After a power cut at this moment |
|---|---|---|---|
| 1 | The server writes, and the drive confirms early | 90 / 10 / 0 | 100 are left |
| 2 | The power fails. The reserve carries the last ten across | 100 / 0 / 0 | 100 are left |
| 3 | Weeks later the reserve has failed. A line in the log, and all runs on | 90 / 0 / 10 | 90 are left |
| 4 | The drive is pushed back into service after a glance at its good figures | 90 / 0 / 10 | 90 are left |
| 5 | It is exchanged for a sound one, and its content is rebuilt from the others | 90 / 10 / 0 | 100 are left |

Step 3 makes the claim: every one of the hundred receipts looks as it did at step 1, and ten of them are now worth less. No data has been lost, and none may ever be. What has gone is the reason why one could trust the word. Step 4 is the likely mistake, for the drive does all it is asked and does it fast. And the exchange at step 5 costs hours of rebuilding for a drive in which nothing seems broken. Whoever waits is betting that the power in the building never fails, and with two supplies and a battery in the cellar that is not a stupid bet. It should only be made by somebody who knows that they are making it.

## Components, builds and tour

- **Categories:** counter, clerk, receipt, tray, safe, candle, matches, turned sign.
- **Builds:** A sound drive. A failed reserve that goes unnoticed. A drive that stops confirming early when its reserve fails. A drive without any reserve.
- **Signature step:** `the-candle-is-burned-down`
- **Question:** A drive reports that its memory backup has failed. Speed and health are good. What has changed? A: nothing that matters. B: what it confirms as saved could be lost in a power cut. C: it can no longer read. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- The server sees 100 confirmed writes on every step.
- A power cut loses exactly the third figure.
- No power cut, no loss, whatever state the reserve is in.

## Open questions

- Does such a drive stop confirming early by itself once its reserve has failed? Dell says that it may become slower, and that would fit. Then step 3 would read 100 / 0 / 0 and be safe and slow. This decides the heart of the twin and has to be found out first.
- How much is in the buffer of a real drive? Ten in a hundred is made up, and it is probably far less.
- In a mirrored set two drives would have to fail in the same power cut. They would, since it is the same power, and a build could show it.
- The article names two drive models. The page shouldn't suggest that other drives have this fault.
