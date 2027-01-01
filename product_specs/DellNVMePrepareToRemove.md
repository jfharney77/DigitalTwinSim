# PowerEdge Prepare to Remove: asks a fast drive to finish before you pull it, and needs a helper inside the operating system to do the asking

- **Twin:** [`DellNVMePrepareToRemove/`](../DellNVMePrepareToRemove/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPERC13` keeps a write through a power cut, with a card in between that remembers it. Here there is no card in between. The spec for `DellHBA465i` is about disks without protection, and this one about the moment when a hand reaches for one of them.

## The idea

Drives at the front of a server have a handle, and a handle invites one to pull. With a disk behind a controller card that was mostly harmless, because the card stood between the disk and the system, and could wait or explain. A fast drive has no such card. It hangs directly on the processor, like a graphics card, and nobody would pull out one of those while the machine is running. It can be done all the same, if one asks first. The request goes from the management chip to a small helper program in the operating system. The helper lets the last writes finish and sends no more, and then the light on the drive blinks and says: now. The whole care hangs on that helper. If it was never installed, or the system has hung, the button on the management page does nothing. And that is exactly the day on which somebody is standing in front of the rack with a new drive in hand.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "To prevent data loss, you must use the Prepare to Remove operation before physically removing a device" | read in Dell's guide to iDRAC8 at a manuals site, summarised ([page 213](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=213)) |
| It stops what is going on with the drive and makes its light blink. Then the system no longer sees the drive, and it may be pulled while the server runs | read in the same guide |
| The iDRAC Service Module has to be installed and running in the operating system | read in the same guide |
| It works at once and not later on a schedule. If other jobs are waiting, it can't be started | read in the same guide |
| Not for drives that are cards in a slot | read in the same guide |
| VMware wants the machines on the drive turned off, its store unmounted and the drive detached first. It accepts pulling without this only as a safeguard against a mistake, and only when nothing is being read or written | read at Broadcom, summarised ([article 78297](https://knowledge.broadcom.com/external/article?legacyId=78297)) |
| On the XE9780 and XE9785 an error is logged even when all was done rightly, and Dell says that it can be ignored | read from Dell, summarised ([article 000375913](https://www.dell.com/support/kbdoc/en-au/000375913/poweredge--xe9780---&), May 2026) |
| 1,000 writes, of which 100 are still on their way | illustrative |

**Added up:** Of 1,000 writes 900 are on the drive and 100 are still in the server's memory. If the drive is pulled now, one in ten is lost. If it is asked first, none is.

## The picture

No address of a picture was seen. Use a drawing of a drive with a handle and one lamp. Do not copy anything.

## The map

On the right is the front of a server with eight drives, and a hand near one of them. **From this drive a line goes straight to the processor, and there is no card in between.** On the line small parcels are travelling. On the left is the management chip with a button. **From the button a dotted line goes to a small figure inside the operating system, and from there to a barrier on the line.** When the figure lowers the barrier, the last parcels arrive, and the lamp begins to blink. **In a second picture the place of the figure is empty, and the dotted line ends in the air.** For comparison, an older disk hangs behind a card that holds a few parcels of its own. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `ask-first`. **Ledger:** 1,000 writes: on the drive, still on their way, lost. The total is 1,000 on every step.

| Step | What happens | On the drive / on their way / lost | Can it be pulled? |
|---|---|---|---|
| 1 | The server is writing | 900 / 100 / 0 | no |
| 2 | Somebody pulls the drive | 900 / 0 / 100 | it was |
| 3 | From the start again, and this time it is asked first | 1000 / 0 / 0 | yes, the lamp blinks |
| 4 | The drive is pulled, and the server runs on | 1000 / 0 / 0 | it was |
| 5 | From the start again, but the helper isn't running | 900 / 100 / 0 | no, the request is not carried out |

Step 3 makes the claim: the same hand pulls the same drive, and nothing is missing. Step 5 is the cost. The button depends on a program that somebody had to install before.

## Components, builds and tour

- **Categories:** drive, straight line to the processor, management chip, helper program, barrier, lamp, waiting jobs, error log.
- **Builds:** A server with the helper installed. One without it. One with VMware, where the steps are done by hand in VMware itself.
- **Signature step:** `blink-means-now`
- **Question:** A fast drive has to be swapped in a running server. What tells you that you may pull it? A: that its lamp is dark. B: that its lamp blinks after the request. C: that the server is quiet. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- After a request that was answered, no write is ever lost.
- Without the helper, a request never changes anything on the drive.
- The lamp never blinks while a write is still on its way.

## Open questions

- The steps come from a guide to an older management chip, the iDRAC8. The guide to the iDRAC10 has a chapter on these drives, but only its title could be read. Check that the helper is still needed.
- How badly does it go on a current Linux system when a drive is simply pulled? Dell has a paper on it that couldn't be opened.
- A write is only lost if the program believed that it was done. Many wait for the answer and get an error instead. The twin should say which kind it shows.
