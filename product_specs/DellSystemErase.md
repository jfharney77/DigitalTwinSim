# PowerEdge System Erase: empties ninety terabytes in seconds by forgetting a key, and nobody can change their mind

- **Twin:** [`DellSystemErase/`](../DellSystemErase/README.md) · **Family:** lifecycle · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellSecureEnterpriseKeyManager` keeps keys in another building so that a thief can't read the disks, and the one for `DellKeepYourHardDrive` is about a disk that can no longer be wiped. Here the disk is healthy, and the key is thrown away on purpose.

## The idea

A server is to be sold or sent back, and its disks are full of customers. In the past somebody wrote zeros over everything, and that took a night for each disk. These disks work differently. Each has always scrambled whatever was written to it, with a key that lives inside and that nobody has ever seen. As long as the key is there, one doesn't notice. When the order comes, the disk throws the key away and invents another. All that was written before is still lying there, and it is noise. It takes seconds, whether the disk is small or huge. But what is quick for a good reason is just as quick by mistake. With zeros one could still pull the plug after five minutes and save nearly everything. Here there is no after five minutes.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The disk always encrypts, with a key that can't be got at from outside. To erase, it drops the key and makes a new one | read from Dell, summarised ([article on Instant Scramble Erase](https://www.dell.com/en-us/infohub/articles/instant-scramble-erase)), in a copy from 2026-12-16 |
| Seconds, whatever the size. A disk without this can take hours | read in the same article |
| Such disks are the usual ones in PowerEdge servers, as SATA, SAS and NVMe | read in the same article |
| It is done from the server's own menu, under "Repurpose or Retire", with several warnings on the way that it can't be undone | read from Dell, summarised ([instructions](https://www.dell.com/support/kbdoc/en-us/000201526/secure-cryptographic-erase-drives-in-the-lifecycle-controller)) |
| Or with one command, for disks and also for the settings, the logs and the stored drivers. Afterwards the server stays switched off | read from Dell, summarised ([command for iDRAC](https://www.dell.com/support/kbdoc/en-aw/000460243/power-edge?lang=en)) |
| Disks without a key are overwritten by the same tool | read in both |
| If the keys come from a key server, this has to be switched off first, or the disks may stay locked for good | read in the same command article |
| Nine disks with a key and an old one without, 10 TB each and full | illustrative |
| An old disk writes 200 MB a second | from memory, as an average |

**Added up:** Ten disks of 10 TB are 100 TB, of which 90 can be made unreadable by nine new keys. The tenth needs 10 TB divided by 200 MB a second, which is 50,000 seconds or 13.9 hours. If all ten were like that and were done at the same time, it would still be 13.9 hours. One after the other it would be almost six days.

## The picture

No address of a picture was seen. Draw the menu in simple lines, in the twin's own words, and say that it is a drawing. Do not copy anything.

## The map

An open server from above with ten disks at the front. **Each disk is a glass box full of letters, and at its edge hangs a small key. Between the letters and the outside world is a pane, and the letters can be read only through the key.** The tenth box is older, without a key and without a pane. **Over the ten is a single lever under a cover with three locks.** **Beside the lever stands a clock with two hands, one for the nine and one for the tenth.** At the side is an empty crate with the word "sold". The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `forget`. **Ledger:** 100 TB: readable, made unreadable by a new key, overwritten. The total is 100 on every step.

| Step | What happens | Readable / key gone / overwritten | Time since the order |
|---|---|---|---|
| 1 | The server works. Nobody has noticed that everything is encrypted | 100 / 0 / 0 | none |
| 2 | Someone chooses "retire" and says yes three times. The server restarts | 100 / 0 / 0 | some minutes |
| 3 | Nine disks drop their keys | 10 / 90 / 0 | a few seconds more |
| 4 | The old disk is written over, block by block | 0 / 90 / 10 | 13.9 hours more |
| 5 | A colleague asks for a file from last week | 0 / 90 / 10 | the next morning |

Step 3 makes the claim: ninety terabytes in less time than it takes to read this line. Step 5 is the cost. Not even a laboratory can help, for the data is there and the key is not. The old disk of all things would have given somebody 13 hours to shout.

## Components, builds and tour

- **Categories:** disks with a key, disks without, key, menu, command, settings, logs, key server, backup, record of the erasure.
- **Builds:** A server with new disks only. A mixed one, as in the trace. One whose keys come from a key server, where the first step is a different one.
- **Signature step:** `the-letters-stay-and-the-key-goes`
- **Question:** After the quick erasure, what is on the disk? A: only zeros. B: the old data, unreadable for ever. C: nothing at all. Answer: B. Some disks then show zeros all the same, until something new is written.

## Tests that only this twin has

- The three figures add to 100 on every step.
- The time for a disk with a key doesn't depend on its size, and the time for one without always does.
- Nothing ever goes back to "readable".
- With a key server still switched on, the twin refuses the order and says why.

## Open questions

- Which proof does the owner get? The steps are written to the server's log, but the log can be erased by the same tool.
- Does it reach the small boot disks on their own card? Dell has separate instructions for them, which were not read.
- Do some offices still have a rule that demands zeros or the hammer? Then the quick way is right and not allowed.
