# BoostFS: makes a backup vault look like a drive in Windows, and when the vault restarts Windows stands still with it

- **Twin:** `DellBoostFSMount` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellDataDomainInstantAccess` runs machines straight from the vault. `DellPowerProtectDD9410` has a second controller for the night when the first dies. `DellStorageDirect` leaves out the server in between. Here everything works and nobody has failed. One waits politely, and a whole computer waits behind it.

## The idea

A backup store has a language of its own, and not every program speaks it. BoostFS is an interpreter. It makes the store look like an ordinary drive, with a letter, like a disk in the machine. A program saves to drive Q and doesn't know that Q is a large box in the next room. That is its charm. But a real disk is there or it isn't. This one can also be away for ten minutes, because somebody is updating the box. Then a program asks Q for something, and Windows does what it does with a disk that is thinking: it waits. It doesn't say no. Soon somebody opens the window that lists all the drives. To draw the list, Windows asks each of them, and Q doesn't answer. So the window freezes, for drives C and D as well. The box is well, the server is well, and for ten minutes it looks as if the server were dying.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| When a Data Domain restarts or is updated, Windows servers with such a drive can stop responding. The file window shows "Working on it", drives may vanish from view, and the task manager can grow slow too | read from Dell, summarised ([article 000524030](https://www.dell.com/support/kbdoc/en-us/000524030/data-domain-boostfs-mounts-become-unresponsive-during-data-domain-reboot?lang=en)) |
| Databases and other programs on the same server may wait along with it | read in the same article |
| "This is a Windows operating system behavior rather than a Data Domain hardware or filesystem failure." | quoted from the same article |
| It lasts until the store can be reached again. Before planned work the drive should be taken off every Windows server | read in the same article |
| If a server stays stuck, one ends the interpreter's program and connects the drive anew | read in the same article |
| The interpreter is an ordinary program. It ends at a restart or when its user signs off, and Dell shows how to start it again by a timed task | read from Dell, summarised ([article 000200366](https://www.dell.com/support/kbdoc/en-us/000200366/boostfs-for-windows-windows-start-up-script-to-make-boostfs-mount-persistent-across-reboots-and-user-logoff)) |
| Twelve requests in an hour, and who asks for what | illustrative |

**Added up:** of 12 requests 3 are answered before the restart. Then 5 get stuck, 2 of them meant for the vault and 3 for something else. 4 come later. 3 and 5 and 4 are 12.

## The picture

No address of a picture was seen. Use a drawing of a counter with one clerk on the telephone. Do not copy anything.

## The map

An office with a counter, and behind it a single clerk. On the wall are three pigeonholes, C, D and Q. **Behind C and D are shelves in the same room, and behind Q is a telephone.** At the other end of the line stands a vault, and a sign on its door says back soon. **The clerk holds the receiver and doesn't put it down.** Nobody has told them that one may. Before the counter a queue forms. **The first wants something from Q, and the three behind want something from C and D, which lie within reach of the clerk's free hand.** A light over the counter says open. Beside the telephone is a fork on which the receiver could be hung, and by it a note: before the vault closes, take this telephone off the wall. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-clerk-holds-the-line`. **Ledger:** the 12 requests of one hour: answered, waiting, not made yet. The total is 12 on every step.

| Step | What happens | Answered / waiting / to come | Waiting, and not for the vault |
|---|---|---|---|
| 1 | The morning goes as usual | 3 / 0 / 9 | 0 |
| 2 | The vault restarts for an update. A backup asks drive Q for a file | 3 / 1 / 8 | 0 |
| 3 | Somebody opens the list of drives, and more requests pile up behind it | 3 / 5 / 4 | 3 |
| 4 | The vault is back. All five get their answer | 8 / 0 / 4 | 0 |
| 5 | The rest of the hour | 12 / 0 / 0 | 0 |

Step 3 makes the claim: three people wait for things that are lying right beside them. Nothing has failed, and no message says what is missing. Waiting is right for a backup, which would rather finish late than not at all. It is wrong for everything else, and the machine doesn't know the difference. Step 4 needs nobody's help, if one only has the patience, and the danger is the person who hasn't any and restarts the server in the middle. The cost of the good way is a note in the plan: on the evening when the vault is updated, somebody has to take a drive off every server, and put it back.

## Components, builds and tour

- **Categories:** counter, clerk, pigeonhole, telephone, vault, queue, light, fork, note.
- **Builds:** The drive left on during an update. The drive taken off first. The interpreter ended by hand. A server that was restarted in the middle.
- **Signature step:** `waiting-for-what-lies-beside-them`
- **Question:** A server's file window freezes, its own disks are well, and the backup vault next door is being updated. What is going on? A: the server's disks are dying. B: Windows is waiting for a drive that is really the vault. C: a virus. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- No request is refused or lost on any step.
- Without the vault's drive, nothing waits on the night of the update.
- The vault's own state never changes what lies on the server's disks.

## Open questions

- Is there a time after which Windows gives up? The article says that it lasts until the vault is back, and it names no limit.
- Dell has articles on similar hangs under Linux. They weren't read, and the twin should speak of Windows alone until they are.
- How many servers use this drive at once, and is there a list? Somebody has to know it on the evening of the update, and no tool for it was read.
- Which Windows window freezes and which don't? The article names the file window and the task manager, and a true drawing needs somebody who has seen it.
