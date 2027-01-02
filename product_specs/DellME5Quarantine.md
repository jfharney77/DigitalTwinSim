# PowerVault ME5 quarantine: locks a group of disks that isn't all there, and waits for the rest before it believes that they are dead

- **Twin:** `DellME5Quarantine` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPowerVaultMD2424` has whole data that nobody can reach because the one server is gone. `DellPERC13` keeps the last writes through a power cut. `PhysicsME5` rebuilds a group after a disk has died. This one is about the minutes in which nobody knows yet whether a disk has died or is only late.

## The idea

Twelve disks belong together and keep each other's data. Two may die, and nothing is lost. After a power cut five of them don't answer. Now there are two quite different stories. In the one, five disks have died in the same night, and all is over. In the other, they stand in a second box whose plug is still out. From where the storage sits, the two look the same. It would be easy to say: too many are missing, the group is dead. But then the seven that are left might go on by themselves, somebody might write on them, and when the five come back they would no longer fit. So the storage does something that looks like a fault and is a kindness. It locks the seven. Nobody can read, nobody can write, all programs stand still, and nothing is decided. If the five come, the lock falls by itself and everything is as before. The hard part is for the people. They see a red sign and want to do something, and nearly everything that one can do is worse than walking over to the plug.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "Quarantine isolates the disk group from host access", so that the system doesn't declare it offline | quoted from Dell's ME4 administrator's guide, summarised ([removing a disk group from quarantine](https://www.dell.com/support/manuals/en-us/powervault-me4024/me4_series_ag_pub/removing-a-disk-group-from-quarantine?guid=guid-8b404791-518b-4693-a92a-4f7c2abf9b82&lang=en-us)) |
| The disks are locked against writing, and the volumes can't be reached. "A disk group can remain quarantined indefinitely without risk of data loss" | quoted from the same page |
| If the missing disks come back, the group is let out by itself. If it can go on without them, it is let out after 60 seconds | read on the same page |
| First one should look whether disks are seated, cables are in, and all boxes have started after a power failure | read on the same page |
| On the ME5 too a fault-tolerant group is put in quarantine by itself. The command to let it out is only for use with Dell's support | read in Dell's ME5 manual, summarised ([dequarantine](https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_cli/dequarantine?guid=guid-fa89786c-bb93-45a5-973b-4189c488404c&lang=en-us)) |
| A group let out by hand with too few disks becomes offline, and its data may or may not be saved | read in the ME4 guide |
| Twelve disks in RAID 6, seven in the main box and five in a second one | illustrative |

**Added up:** RAID 6 can do without two. Of twelve disks it needs ten. Seven are too few, by three. With one missing there are eleven, and that is enough.

## The picture

No address of a picture was seen. Use a drawing of a mountain hut with a group at the table and five empty chairs. Do not copy anything.

## The map

A hut in the evening after a storm. At a long table with twelve chairs sit seven walkers. **Five chairs are empty, and on the table lies a closed book with a ribbon and a seal round it.** In the book is all that the twelve wrote together, and no one may write in it now. **By the door stands the keeper with a watch, and doesn't cross out any name.** On the wall hangs a list with twelve names, all of them still black. In front of the window, outside, one sees a second hut, and its windows are dark. **Behind it lies a plug beside its socket.** At the side is a cupboard behind glass with a stamp in it, and the word on the stamp is "lost". In a small drawing beside this one only a single chair is empty. There the keeper waits for one minute and then takes the ribbon off. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `seven-at-the-table`. **Ledger:** the 12 disks of the group: at work, here and locked, not here. The total is 12 on every step.

| Step | What happens | At work / locked / not here | Can people get at their files? |
|---|---|---|---|
| 1 | An ordinary day | 12 / 0 / 0 | yes |
| 2 | The power is back after a cut. The main box is awake and the second one isn't | 0 / 7 / 5 | no |
| 3 | Twenty minutes later. Nothing has changed, and nothing has got worse | 0 / 7 / 5 | no |
| 4 | Somebody finds the plug. The five report, and the lock falls | 12 / 0 / 0 | yes |
| 5 | A month later one disk really dies. After 60 seconds the group goes on without it | 11 / 0 / 1 | yes |

Step 3 makes the claim: to do nothing is work here. The storage knows that it doesn't know, and it holds everything still, so that both stories stay possible. Twenty minutes without files are dear, and the lock is the reason for them. But with the lock off there would be no files either, only a chance thrown away. Step 5 shows that it isn't stubborn. Where the rest are enough it waits for a minute and goes on. What decides is simple counting: are there enough to know everything, or not?

## Components, builds and tour

- **Categories:** hut, table, chair, book, ribbon, keeper, watch, list, plug, stamp.
- **Builds:** A second box that is late. One dead disk. Three disks that are really dead. The lock taken off by hand.
- **Signature step:** `locked-and-nothing-lost`
- **Question:** After a power cut a group of disks is in quarantine, and five of twelve are missing. What should one do first? A: let the group out by command. B: look whether the box with the five is switched on. C: put in new disks. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- No byte is written while the group is locked.
- With two missing disks or fewer, the lock falls after 60 seconds.
- The same five missing disks end well or badly, and the picture at step 2 is the same for both.

## Open questions

- The fullest page is about the ME4, the ME5's elder sister. Does the ME5 behave the same in each point, above all with the 60 seconds? Its own guide should be read.
- Does RAID 6 with one missing disk come under the one-minute rule on a running system as in step 5? The page says so for a group that is still fault tolerant but degraded. The wording should be checked.
- How does the message look that people see? If it says what to check first, the twin should show that sentence.
- What happens if the five disks come back an hour later after a hand has let the group out? The manual only says that the data may or may not be saved.
