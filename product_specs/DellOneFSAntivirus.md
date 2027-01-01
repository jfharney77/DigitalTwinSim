# OneFS antivirus: remembers which files are clean, and has to forget it all every time it learns something new

- **Twin:** `DellOneFSAntivirus` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPowerScaleCybersecurity` watches how an account behaves. The spec for `DellPowerStoreFileFilter` reads the last letters of a name. The spec for `DellOneFSJobEngine` shares out the night among jobs. This one has every file read by somebody else, and people wait while it is done.

## The idea

The storage can't look for viruses itself. It sends each file to a few servers beside it that can, and they answer: clean. It is safest to ask before a file is opened. So that nobody waits twice for the same answer, the storage makes a note on each file that it is clean. That works well, and on an ordinary day hardly anyone notices anything, since nearly all files already have their note. But the note says "clean, as far as was known on Tuesday". On Wednesday new descriptions of viruses arrive. That is good and happens every day. And with it all the notes are out of date at one stroke. On the next morning every file that anyone opens has to be read again, by the same few servers, and all at the same time. The more up to date the protection is, the more often everyone starts from nothing.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| OneFS can have files checked after they are closed, before they are opened, or both. After closing is faster and less safe. Dell advises both | read in Dell's paper on antivirus, summarised ([paper](https://www.dell.com/en-us/infohub/articles/powerscale-antivirus-solutions-2)) |
| A file that hasn't changed isn't checked again as long as its mark matches that of the scanner. With new virus descriptions the mark changes | read in the same paper |
| Makers of scanners usually send new descriptions at least once a day | read in the same paper |
| There should be at least one scanning server for each node. For checking before opening, Dell advises two for each | read in the same paper, and from Dell, summarised ([article 000328556](https://www.dell.com/support/kbdoc/000328556/nfs-performance-issues-due-to-icap-server-overload)) |
| If the scanners are overloaded, people's access gets slow and requests time out. As a quick remedy Dell advises switching off the check before opening | read in the same article |
| With the newer way, called CAVA, a check on reading took 34% off the operations and added 52% to the waiting time in Dell's test | read in Dell's paper on CAVA, summarised ([paper](https://www.dell.com/en-us/infohub/articles/dell-powerscale-common-antivirus-agent-solution)) |
| CAVA is for SMB. The older way, ICAP, can be set off by SMB, NFS and SSH | read in both papers |
| 1,000 files opened in the first hour, and scanners that manage 700 | illustrative |

**Added up:** On an ordinary morning 950 of 1,000 files have a valid note and 50 are new. The scanners can do 700 in an hour, so 50 are nothing. After an update all 1,000 need checking, and 300 are left waiting. With twice the scanners it would be 1,400, and none would.

## The picture

No address of a picture was seen. Use a drawing of a cloakroom with stamps and an ink pad. Do not copy anything.

## The map

A storeroom full of folders has a counter, and people stand before it. **Behind the counter is a hatch, and behind that sit a few readers with magnifying glasses.** Whoever asks for a folder gets it at once if it has a stamp. **If not, it goes through the hatch, and the person waits.** When it comes back, it has a stamp with a small sign on it. **On the wall hangs the sign of the day.** Only a stamp with the same sign counts. **In the night a messenger brings a new book for the readers and hangs up a new sign, and in the whole storeroom the stamps turn grey.** In the morning the queue reaches to the door. **Over the hatch hangs a dial: before opening, after closing, both.** In a side aisle somebody walks along the shelves by night and stamps in advance as many as he can manage. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-stamps-turn-grey`. **Ledger:** 1,000 files that people open in the first hour of the morning: opened at once, opened after a check, still waiting. The total is 1,000 on every step.

| Step | What happens | At once / after a check / waiting | Checked with today's knowledge |
|---|---|---|---|
| 1 | No virus check | 1,000 / 0 / 0 | 0 |
| 2 | Check after closing only. The notes are from yesterday | 1,000 / 0 / 0 | 0 |
| 3 | Check before opening too, on a day without an update | 950 / 50 / 0 | 1,000 |
| 4 | The morning after an update | 0 / 700 / 300 | 700 |
| 5 | The same morning with twice as many scanners | 0 / 1,000 / 0 | 1,000 |

Step 4 makes the claim: not one file has changed since yesterday, and all of them have to be read again. Step 2 is quick because it doesn't ask. A file that was clean by yesterday's knowledge is handed out today without a word. Step 5 is the cost of having both. Twice the servers stand there for one hour in the morning, and even then everybody waits a little.

## Components, builds and tour

- **Categories:** folder, stamp, sign of the day, hatch, reader, messenger, dial, night walk.
- **Builds:** Checked after closing only. Checked before opening with one scanner a node. The same with two and a night run.
- **Signature step:** `the-stamps-turn-grey`
- **Question:** Every morning after a virus update the file share is slow for an hour. Nobody has changed any files. Why? A: a virus is at work. B: every file has to be checked again before it is opened. C: the update fills up the disks. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- A file with a valid stamp never goes through the hatch.
- After an update no stamp is valid.
- With the check after closing alone, nobody ever waits.

## Open questions

- What happens to those who wait too long? The article speaks of requests that time out. Whether they get the file unchecked or not at all is a setting, and it wasn't read clearly.
- Can a job in the night stamp everything again before morning? For a million files probably, for a billion hardly. A figure from Dell's paper should be taken for this.
- Does CAVA keep notes in the same way? The idea was read for ICAP, which Dell calls the older way.
