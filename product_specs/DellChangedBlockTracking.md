# Changed block tracking: keeps a list of what has changed, tears it up after a power cut, and reads everything again because it can't be sure

- **Twin:** `DellChangedBlockTracking` · **Family:** platform · **Status:** proposed
- **Nearest twin:** `DellPowerProtectDataManager` copies a running machine without making it stand still. `DellPERCS160` forgets its memory in a power cut and says so. `DellAvamar` asks about each piece. The spec for `DellOMEInventoryRefresh` has a book that is behind. Here the book was right to the last line, and is thrown away for that very reason: nobody can prove it.

## The idea

A virtual machine has a disk of a terabyte, and in a day perhaps twenty gigabytes change on it. To save it each night one needn't read the terabyte, if somebody has kept a list. The system that runs the machine does that. For each part of the disk it ticks off whether anything was written there. In the evening the backup asks for the list and takes only what is ticked. So a night's backup of forty machines takes some minutes. But the list of today is in memory, and it is put on the disk only when the machine is shut down in order. Then the power fails. In the morning everything starts, all data are there, nobody misses anything. Only the list has a torn edge. Perhaps nothing is missing from it. Perhaps the last three ticks are. A list that may be wrong is worse than none, because one would believe it. So it is torn up, and that night forty machines are read from the first byte to the last, all at once.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Dell's NetWorker uses VMware's Changed Block Tracking. The first backup of a machine switches it on | read from Dell, summarised ([article 000013970](https://www.dell.com/support/kbdoc/en-au/000013970/nvp-how-often-should-full-backups-be-run-for-vm-backups-with-vproxy)) |
| Dell advises planning only the small backups. The store makes a complete one of them by itself | read in the same article |
| A machine without the list is read in full, with a warning, though the backup counts as successful | read from Dell, summarised ([article 000227100](https://www.dell.com/support/kbdoc/en-us/000227100/nvp-vproxy-vm-backup-completes-successfully-but-with-warning-virtual-machine-does-not-have-change-block-tracking-enabled)) |
| In a sudden power cut the state in memory can't be saved. At the next start it is found inconsistent and begun anew, and the next backup is a full one | read at Broadcom, summarised ([article 432633](https://knowledge.broadcom.com/external/article/432633/virtual-machines-perform-a-full-backup-i.html)) |
| Broadcom calls it "expected behavior" and mentions heavy load on the storage. The machine's log says "Change tracking invalid; reinitializing" | quoted from the same article |
| 40 machines of 1,000 GB, 20 GB of change a day, and 2 GB a second from the storage | illustrative |

**Added up:** 40 times 20 GB are 800 GB, and at 2 GB/s that is 400 seconds, not quite seven minutes. 40 times 1,000 GB are 40,000 GB, and that is 20,000 seconds or five and a half hours.

## The picture

No address of a picture was seen. Use a drawing of a cleaner with a list of used rooms. Do not copy anything.

## The map

A hotel with fifty doors on each floor. At the reception lies a pad, and whenever a guest goes into a room somebody ticks it off. **In the evening the cleaner takes the pad and goes only to the ticked doors.** The other doors stay shut, and behind them everything is as it was. **On the pad the last line stops in the middle, and there is a dark spot where the lamp fell over.** The cleaner holds it up and shrugs. **Into the basket with it. Then the cleaner goes from door to door, opens every one and looks in.** Behind nearly all of them the bed is made. Out on the street stand forty hotels, and in all of them the light went out at the same minute. In all of them somebody is now walking down the corridor with a lamp. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `a-list-nobody-can-vouch-for`. **Ledger:** the 1,000 GB of one machine on backup night: read because it changed, passed over because the list says so, read to be safe. The total is 1,000 on every step.

| Step | What happens | Changed / passed over / to be safe | Read from the storage for all 40 |
|---|---|---|---|
| 1 | The very first backup. There is no list yet | 0 / 0 / 1000 | 40,000 GB |
| 2 | An ordinary night | 20 / 980 / 0 | 800 GB |
| 3 | The night after a power cut. The list has been begun anew | 20 / 0 / 980 | 40,000 GB |
| 4 | The night after that | 20 / 980 / 0 | 800 GB |
| 5 | The machines are shut down in order for some work, and the list is saved with them | 20 / 980 / 0 | 800 GB |

Step 3 makes the claim: 980 of the 1,000 GB were read, compared and found to be what one had thought. All that effort bought one thing, and that is certainty. The vault grows by no more than on other nights, since it knows the pieces. But the storage is busy for five and a half hours in place of seven minutes, and that on the very morning after a power cut, when everybody has to catch up. Step 5 shows what the difference depends on. It isn't whether the machines were off. It is whether somebody had time to put the pad away.

## Components, builds and tour

- **Categories:** hotel, door, pad, tick, cleaner, torn line, basket, lamp.
- **Builds:** An ordinary night. A power cut. An orderly shutdown. Forty machines read at once, or ten a night.
- **Signature step:** `nine-hundred-eighty-to-be-safe`
- **Question:** After a power cut all virtual machines are well, and the next backup takes five hours in place of seven minutes. Why? A: the backup store is broken. B: the list of changes can't be trusted any more, so everything is read. C: the machines have grown. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- What really changed is read on every night, with the list or without it.
- After one full reading the list is good again.
- An orderly shutdown never costs a full reading.

## Open questions

- Does Dell's newer way of copying machines, which watches the writes itself, need this list at all? `DellPowerProtectDataManager` tells of it, and after a power cut it may do better or do the same.
- Are all machines read at once in practice? The backup program works through them in groups, and one can spread them over several nights.
- Is the reading limited to the parts of the disk that are in use? VMware has a way to ask for that, from memory. Then 980 would be smaller for a half-empty disk.
- The source for the power cut is Broadcom and not Dell. An article of Dell's on the same thing would be better.
