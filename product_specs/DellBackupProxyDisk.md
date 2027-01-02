# Avamar backup helper: borrows a machine's disk for the night, forgets to give it back, and the machine writes on a slip that grows

- **Twin:** `DellBackupProxyDisk` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellPowerProtectDataManager` copies a machine without making it stand still. `DellAvamar` asks about each piece before it sends it. The spec for `DellChangedBlockTracking` tears up a list after a power cut. This one begins when the backup has gone well, and is about tidying up afterward.

## The idea

To save a virtual machine while it runs, one freezes its disk for a while. The machine doesn't notice. What it writes from now on goes onto a slip of paper that is laid over the disk. The frozen disk is hung on a helper, a small machine of its own, which reads it through. When it is done the disk is taken down, the slip is copied into it and thrown away. So it goes each night, with forty machines. One night something breaks off on the way: a time limit, a restart, a short gap in the network. The backup itself was ready. But the disk still hangs on the helper. As long as it hangs there it is locked, and the slip can't be copied in. So the machine goes on writing on the slip. It grows, day by day, in the same store from which all the other machines get their room. The backup's report is green. And on the day when the store is full, everyone looks at the machine that has grown so fat. Nobody looks at the helper, which is standing in a corner with somebody else's disk under its arm.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| An Avamar helper, called proxy, should have only two disks. Anything more is a leftover and is to be taken off it | read from Dell, summarised ([article 000068694](https://www.dell.com/support/kbdoc/en-us/000068694/avamar-vmware-image-backups-fail-with-code-10056-and-avvcbimage-error-9759-createsnapshot-snapshot-creation-failed)) |
| The same article has snapshot files left in the store that VMware's own screen doesn't show. Later backups of that machine then fail | read in the same article |
| Snapshot disks "quite often get left attached to the Avamar proxy" if the backup runs past its time | quoted from Dell's forum, summarised ([conversation](https://www.dell.com/community/Avamar/Wmware-image-backup-fails-with-avamar-6-1/td-p/6841271)) |
| With another maker's backup program a locked file keeps the slip from being merged. When taking the disk off: "Do not check the box to delete files from datastore!" | quoted from Dell, summarised ([article 000078080](https://www.dell.com/support/kbdoc/en-us/000078080/vxrail-virtual-machine-consolidation-is-needed-needed-status)) |
| There is a command that lists and removes leftover disks. If it is used while backups are running, these fail | read in Dell's forum, summarised ([conversation](https://www.dell.com/community/Avamar/Attached-disks-or-Orphans-Avamar-Proxy-Server/td-p/7054920)) |
| The newer versions clean up more by themselves | read in the same conversation |
| A store of 500 GB, a disk of 300, and 10 GB written a day | illustrative |

**Added up:** 500 less 300 are 200 GB of room. At 10 GB a day the slip fills it in 20 days. On day 19 it has 190, and 10 are left.

## The picture

No address of a picture was seen. Use a drawing of a borrowed book and a slip of paper that grows longer. Do not copy anything.

## The map

A library with one long shelf. On it stands a thick book, and beside it there is room. **Over the open book lies a strip of paper, and a person is writing on it, since the book is closed for the night.** The strip hangs over the edge, has reached the floor and is running along the shelf. **In the corner stands a helper with a lamp on the forehead, who should be holding two books. They are holding three. The third is tied to the book on the shelf by a cord with a padlock.** **On the door is a list with forty green ticks.** In the second picture the strip fills the shelf to the last hand's breadth, and on the other shelves people are pressing together. They are all pointing at the strip. **Nobody is looking into the corner.** On the helper's sleeve hang two buttons side by side: "give back", and "give back and burn". The second is a little larger. Under the shelf lies a broom with a note: not at night. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `still-under-the-arm`. **Ledger:** the store's 500 GB: the machine's disk, the slip, free. The total is 500 on every step.

| Step | What happens | Disk / slip / free | Disks on the helper |
|---|---|---|---|
| 1 | The night begins. The disk is frozen and hung on the helper | 300 / 0 / 200 | 3 |
| 2 | One day later. The backup was good, and the disk still hangs there | 300 / 10 / 190 | 3 |
| 3 | The tenth day. Forty green ticks each morning | 300 / 100 / 100 | 3 |
| 4 | The nineteenth day, and the store sounds the alarm | 300 / 190 / 10 | 3 |
| 5 | The disk is taken off the helper, and the slip is merged | 300 / 0 / 200 | 2 |

Step 4 makes the claim: the machine that is filling the store has done nothing unusual. It wrote its ten gigabytes a day, over and over in the same places, and on its own disk that would have cost no room. The cause stands somewhere else and can be read off in one figure, the last column. Three instead of two. Nobody reads it, because helpers are machines that one forgets. Step 5 holds the trap. Taking a disk off and deleting a disk are two ticks apart, and here it isn't the helper's disk but the machine's. Who ticks both has cleared the store for good. And the cleaning command belongs in the daytime, for it can't tell a forgotten disk from one that is being read just now.

## Components, builds and tour

- **Categories:** shelf, book, strip of paper, helper, cord with a padlock, list with ticks, two buttons, broom.
- **Builds:** A night in which all is given back. One forgotten disk. A machine that writes fifty gigabytes a day. A check of the helpers each morning. The wrong button.
- **Signature step:** `three-where-there-should-be-two`
- **Question:** A virtual machine's slip of changes has been growing for days, and it can't be merged, because the disk is locked. Where should you look? A: in the machine's recycle bin. B: on the backup helper, whether it still holds the disk. C: on the printer. Answer: B.

## Tests that only this twin has

- The three figures add to 500 on every step.
- The slip can't be merged while the helper has more than two disks.
- The backup's report is green on each of the steps 2 to 4.
- With the cleaning command run at night, a running backup fails.

## Open questions

- Will a night after the forgotten one really be green? The next backup of the same machine may fail, as article 000068694 has it. Then the sign comes earlier, and step 3 has to be told differently. This must be settled first.
- What happens when the store is full? From memory the machines on it stop and wait for an answer. It should be read at VMware's.
- How much do the newer versions clean up by themselves? If all of it, the twin is about older ones.
- Two articles with the word "locked" in their title could not be opened. They may describe just this case, and should be read in a browser.
