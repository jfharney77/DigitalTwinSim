# SupportAssist OS Recovery with BIOSConnect: repairs a PC from a room on its own drive, and sends for itself when that room is gone too

- **Twin:** [`DellSupportAssistOSRecovery/`](../DellSupportAssistOSRecovery/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPro14Premium` lets somebody else reach a PC that won't start. The spec for `DellSafeDataAbsolute` puts a deleted program back from the firmware. Here the PC helps itself, and the question is where the helper lives.

## The idea

A PC that can't start Windows needs a second, small system from which it can be repaired. Dell puts one on the same drive, in a room of its own. That is quick, and it works whenever only Windows is damaged. But both rooms are in one house. If the drive itself is dying, the helper dies with it, and on a new drive there is nothing at all. So the firmware, which isn't on the drive, knows one more thing: Dell's address. It joins the Wi-Fi, fetches the helper, one to two gigabytes of it, and starts it without asking the drive. Then a PC with an empty drive has help again. What the helper can't fetch are your files. If they were only on the broken drive, a new Windows is all that comes back.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The helper starts by itself after Windows has failed several times in a row, or by hand with F12 | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-us/000177771/using-biosconnect-to-recover-supportassist-os-recovery-partition)) |
| First it tries the copy on the drive. If that fails, it gets a new one from Dell's servers. It may also help after the drive was replaced | read from the same article |
| About 1 to 2 GB. The article says 5 to 10 minutes in one place and 20 to 30 on slow lines in another | read from the same article |
| Wi-Fi by password, or a cable, which is found by itself. Both functions must be switched on in the firmware | read from the same article |
| Most models since 2018. Only with the Windows they were sold with, and not with Linux | read from the same article |
| Resetting deletes everything on the drive. Before that, files can be copied to a stick, and an encrypted drive needs its key for it | read from Dell, summarised ([second article](https://www.dell.com/support/kbdoc/en-us/000177401)) |
| The way through the cloud brings the newest Windows. In version 4.0 it needs a USB drive of at least 24 GB | read from the same article |
| PCs with Qualcomm processors aren't supported | read from the same article |
| Who among a hundred has which fault | illustrative |

**Added up:** of 100 PCs that don't start, 55 have a damaged Windows on a healthy drive. On 25 the drive has bad places, and the helper's room is damaged as well. 12 have a new, empty drive. 8 have another fault, for example a dead board. 55 + 25 + 12 + 8 = 100. Among the 25, 10 can still be repaired and 15 have to be reset.

## The picture

This is a program in the firmware, and its pictures are screens. Dell has a [film of it](https://www.dell.com/support/contents/en-ca/videos/videoplayer/how-to-launch-supportassist-os-recovery-using-dell-biosconnect/6317625820112), which was found and not watched. Use a drawing of the house with its rooms, and say that it is drawn. Do not copy anything.

## The map

A laptop, opened like a doll's house. The largest part of it is the drive, with two rooms: a big one with Windows and the files, and **a small one next to it, in which the helper sits with a toolbox. The same smoke can fill both.** Below, on the board and outside the drive, lies a chip with **a slip of paper that holds one address.** From there a dotted line runs through the wall to a building of Dell's with many toolboxes. Beside the laptop lie a USB stick and a key. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `recover`. **Ledger:** a hundred PCs that don't start: running again with all files, running again without them, not running. The total is 100 on every step.

| Step | What happens | With files / without / not running |
|---|---|---|
| 1 | Only the helper on the drive | 55 / 0 / 45 |
| 2 | The firmware fetches the helper for the 25 where its room is damaged | 65 / 15 / 20 |
| 3 | And for the 12 with an empty drive, to which it brings Windows as well | 65 / 27 / 8 |
| 4 | The same hundred on a building site without internet | 55 / 0 / 45 |
| 5 | With internet again, but for 20 of the 65 nobody has the key to the encrypted drive | 45 / 47 / 8 |

Step 2 makes the claim: a PC whose own helper is gone can still be helped. Step 5 is the cost. The machine comes back almost always, and the files only if someone has looked after them beforehand.

## Components, builds and tour

- **Categories:** firmware, address, network, helper on the drive, helper from Dell, checking the hardware, repairing, copying files, resetting, encryption key, USB drive.
- **Builds:** A salesman in a hotel with good Wi-Fi. An office that keeps its files elsewhere and its keys in a list, where a reset hurts nobody.
- **Signature step:** `the-toolbox-was-in-the-same-house`
- **Question:** The drive in your laptop is new and empty. What can still fetch the helper? A: Windows. B: the drive. C: the firmware. Answer: C.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Without a network no PC gets more help than its own drive can give.
- A reset PC never counts as one with all its files.
- A PC with dead hardware is never repaired by a download.

## Open questions

- How does the firmware check that the download really comes from Dell? The article doesn't say, and the twin should.
- Does it manage a hotel's Wi-Fi with a page to sign in on? Probably not, and that wasn't read.
- Is the USB drive of 24 GB still needed in the newest version?
