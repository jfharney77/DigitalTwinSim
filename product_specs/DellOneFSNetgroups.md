# PowerScale netgroups: goes on letting in guests from a list that was switched off, until the next restart turns them all away

- **Twin:** `DellOneFSNetgroups` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellOneFSDirectoryOutage` loses the directory of people and with it their access. `DellPowerScaleAccessZones` keeps two firms' lists apart. `DellRuggedControlCenter` switches off what is on a list. Here the list is gone on purpose, nothing at all happens, and that is the trouble.

## The idea

A storage cluster has to know which computers may have its files. One can write down each address. Or one writes only a name, "the computing farm", and who belongs to it stands in a directory elsewhere in the company. That is tidy, because then there is one list for all. Some day the old directory is to be given up. A careful person switches it off in the cluster first and looks whether anything breaks. Nothing breaks. The forty computers go on working, mount their folders, come and go. After a week the old directory is thrown away. What nobody saw is that the cluster had read the list long ago and still has it in its head. The switch said "don't ask there any more", and it didn't ask. Three weeks later the cluster gets an update and restarts one node after the other. Each wakes up, wants to look who belongs to the farm, and finds nobody to ask. By Monday morning all forty are shut out, and everyone is sure that it was the update.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "NFS netgroup clients can still connect to PowerScale NFS exports even after LDAP provider is disabled" | quoted from Dell, summarised ([article 000426862](https://www.dell.com/support/kbdoc/en-us/000426862/powerscale-onefs-nfs-netgroups-can-still-connect-to-exports-after-ldap-provider-is-disabled)) |
| Dell saw it on OneFS 9.10. It lasts until the node restarts | read in the same article |
| After the restart the clients are refused. Dell names updates of the system or the firmware as occasions | read in the same article |
| If one asks the cluster about the group in the meantime, it says that it can't find it | read in the same article |
| The ways out: write the clients' addresses into the export, or switch the directory on again | read in the same article |
| That the cluster goes on with a remembered list | inferred from the restart. The article doesn't use the word |
| 40 computers on a cluster of 4 nodes, 10 on each | illustrative |

**Added up:** Four nodes with 10 computers each are 40. After the first node's restart 10 are out and 30 in, and after the fourth all 40 are out.

## The picture

No address of a picture was seen. Use a drawing of a porter who has learned the guest list by heart. Do not copy anything.

## The map

A large house with four doors, and at each stands a porter. On a shelf in the hall there used to be a thick address book. **Now there is a clean rectangle in the dust, and a slip: "closed on the first".** **Above the head of each porter floats a cloud, and in it stand forty small names.** People go in and out at all doors, and nobody notices a thing. On a table is a paper with a tick: "switched off, nothing broke". **At one door the porter has just been woken from a nap. The cloud above is empty, and the porter holds up a hand.** In front of this door ten people are waiting. At the other three it goes on as always. **Beside the door stands a toolbox with the word "update" on it, and all ten are looking at the toolbox.** In a drawer that stands open lies a sheet with lines for forty addresses. It is blank. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `known-by-heart`. **Ledger:** the 40 computers of the farm: let in by the list, let in from memory, turned away. The total is 40 on every step.

| Step | What happens | By the list / from memory / turned away | Does the list exist? |
|---|---|---|---|
| 1 | The directory is there, and the cluster asks it | 40 / 0 / 0 | yes |
| 2 | The directory is switched off in the cluster. People look, and nothing has broken | 0 / 40 / 0 | yes, and not asked |
| 3 | A week later the directory is thrown away | 0 / 40 / 0 | no |
| 4 | An update begins. The first node restarts | 0 / 30 / 10 | no |
| 5 | The fourth node has restarted too | 0 / 0 / 40 | no |

Step 2 makes the claim: the test was done properly and gave a wrong answer. Forty computers got in, so it seemed that nobody needed the list any more. What it really showed was that nobody had asked. Step 4 is the last good moment. Ten are out and thirty are in, and whoever stops the update now has time to think. It doesn't look that way, since all eyes are on the update. The cure is the blank sheet in the drawer, and it takes an hour. The habit that saves the day is even smaller: after such a switch restart one node on purpose, and only then believe it.

## Components, builds and tour

- **Categories:** house, door, porter, cloud of names, address book, slip, toolbox, blank sheet.
- **Builds:** Switched off and never restarted. Switched off and restarted at once as a test. Addresses written in beforehand. The directory switched on again.
- **Signature step:** `nothing-broke-because-nobody-asked`
- **Question:** A directory was switched off three weeks ago, and nothing happened. Today a storage cluster is updated, and forty computers lose their folders. What is the reason? A: the update is faulty. B: the restart emptied the memory of a list that no longer exists. C: the computers are too old. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- Between the switch and the first restart nobody is turned away.
- Each restart turns away just those who hang on that node.
- With the addresses written in beforehand, the third figure stays at zero.

## Open questions

- Does the memory also run out by itself after some hours or days? Dell's article gives no time. If it did, steps 2 and 3 would have to be shorter.
- Can a new computer that was never there before get in from memory? If the cluster keeps the whole list, yes. If it keeps only those it has seen, no.
- Do clients whose folder is already mounted keep it when the node restarts? The article shows that a new mount is refused. The ten in step 4 are therefore meant as those who have to mount anew.
- Has a later version of OneFS changed this? Only 9.10 is named.
