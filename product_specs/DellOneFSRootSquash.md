# PowerScale root squash: turns the all-powerful administrator into a nobody at the door, so that a nightly copy job leaves out just the private files

- **Twin:** `DellOneFSRootSquash` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellNFSSixteenGroups` is about what the other computer says about a person, and what gets lost on the way. `DellPowerScaleSmartLockCompliance` takes the administrator's power away for good, inside the storage. This one is about an administrator from outside whom the storage doesn't believe.

## The idea

On a Linux computer there is one account that may do everything, and it is called root. Now this computer uses files that lie on a PowerScale. The storage gets a request and it says: I am root. It would be foolish to believe that, for everybody who has a laptop of their own is root on it. So the storage has a rule. Whoever comes as root is let in and treated as a user called nobody, who may do what everybody may do and nothing more. That is a good rule. It is noticed when a small job has been copying files at night for years, as root, because root gets everywhere, and the files then move to the new storage. The job goes on running. It copies what everybody can read, and that is most of it. At the private folders it is turned away like a stranger. Payroll, personnel, the management's folders: just what one would want to have copied. And because six hundred of a thousand files did arrive, the folder with the copies doesn't look empty.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "By default, the NFS service applies a root-squashing rule (map the root user to nobody user) for the NFS export." | quoted from Dell ([paper on NFS](https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-nfs-design-considerations-and-best-practices)) |
| The purpose is that nobody gains root's rights on the storage just by being root on their own computer. Dell advises keeping the rule | read in the same paper, summarised |
| An export has a list of computers whose root is believed. Whoever is root and isn't on it becomes nobody | read from Dell, summarised ([article 000019399](https://www.dell.com/support/kbdoc/en-us/000019399/isilon-onefs-8-x)) |
| The user nobody has the fewest rights of all and no folder of its own | read in the same article |
| People run into it when writing too: "Permission denied" as root, in a folder that is theirs | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/isilon/root-cannot-write-to-nfs-export-root-squashed/647f8df9f4ccf8a8deeaeeb1)) |
| Owners that show as nobody can also have another reason, when the two sides don't agree on a name for their domain | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/isilon/how-to-disable-rootsquash-on-powerscale-nfs-export/685dc8422578d828a40fe673)) |
| That a copy job reports refused files in its log and goes on | from memory. It depends on the program |
| 1,000 files, 400 of them private | illustrative |

**Added up:** 1,000 files, and 600 are open to everybody in the company. As nobody the job gets these 600. The 400 private ones are missing. If root is believed from everywhere, the job gets 1,000, and so does every laptop.

## The picture

No address of a picture was seen. Use a drawing of a cloakroom at the entrance of a house. Do not copy anything.

## The map

The entrance of a large house. **A figure with a crown comes up the steps, and at the door somebody takes the crown from them, kindly and without a word, and hangs it on a hook.** Inside, the same figure walks on with empty hands. **In the long hall 600 doors are open, and 400 are shut, and in front of these the figure turns round and goes on to the next.** On its back is a basket that fills up nicely. **Beside the hooks hangs a small list with room for a few names, and it is empty.** Outside on the steps more figures are waiting, and each has made itself a crown of paper. On the last page of a notebook, which nobody opens, stand 400 short lines. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-crown-stays-at-the-door`. **Ledger:** the 1,000 files that the nightly job should copy: copied, refused. The total is 1,000 on every step.

| Step | What happens | Copied / refused | What root on a strange laptop can read |
|---|---|---|---|
| 1 | On the old server, where the job runs on the spot | 1,000 / 0 | 0 |
| 2 | The files move to the PowerScale, and the job runs on as root | 600 / 400 | 600 |
| 3 | In anger somebody has root believed from everywhere | 1,000 / 0 | 1,000 |
| 4 | That is taken back | 600 / 400 | 600 |
| 5 | The one computer with the job goes on the list | 1,000 / 0 | 600 |

Step 2 makes the claim: the job runs, the folder fills, and what is missing is just the part that was locked. Step 3 is the answer that one finds first when one searches for the error, and it makes the job work and opens payroll to everybody with a laptop and a cable. Step 5 costs one line, and it has a price as well. From now on that one computer holds the key to everything, and whoever gets into it is a king without a door in between.

## Components, builds and tour

- **Categories:** crown, door, hook, open doors, shut doors, list, basket, notebook.
- **Builds:** Rule on and nobody listed. Rule off. Rule on and one computer listed. A job that runs under a name of its own in place of root.
- **Signature step:** `six-hundred-look-like-all`
- **Question:** Since the move to a PowerScale a copy job that runs as root is missing all the private folders. Why? A: the storage doesn't take root from outside for root. B: private files can't be copied over NFS. C: the network is too slow. Answer: A.

## Tests that only this twin has

- The two figures add to 1,000 on every step.
- Root from a computer that isn't listed never reads a private file while the rule is on.
- Every refused file is a private one.
- Putting a computer on the list changes nothing for any other computer.

## Open questions

- Can a laptop reach the export at all? An export can name the computers that may use it, and then the last column is smaller. The page should show both locks.
- What do Dell's own backup programs do? They mostly use another way into the storage, NDMP, and then the rule doesn't matter.
- What happens to files that the job writes? They would belong to nobody, and that may be worth a second page.
- Does a modern sign-in with Kerberos change the picture? Nothing was read about it.
