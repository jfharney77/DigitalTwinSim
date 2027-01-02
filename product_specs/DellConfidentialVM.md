# PowerEdge confidential virtual machine: lives in a house whose owner can't look into its room, and for that it can no longer be carried out asleep

- **Twin:** `DellConfidentialVM` · **Family:** server · **Status:** proposed
- **Nearest twin:** `NvidiaBlueField3` keeps the operator's rules safe from the tenant. The spec for `DellSRIOV` ties a machine to one server by its card. `DellCloudLink` guards the keys of stored disks. `DellSafeID` keeps a secret away from Windows. This one is about memory in use, and it protects the tenant from the landlord.

## The idea

Whoever rents a virtual machine lives in somebody else's server. Files can be encrypted and lines too. But to work with data one must have it open, in memory, and the memory belongs to the landlord. Their software manages it, and whoever runs that software can look in, or whoever has broken into it. One has to trust them. Newer processors can change this. They encrypt the memory of a single virtual machine with a key that never leaves the chip. The landlord's software still gives the machine its time and its room, and sees only noise. Now it is the other way round, and the host doesn't know what its guest is doing. That has a price, and it is paid in comfort. Much of what makes virtual machines so handy consists of copying their memory: moving them while they run, freezing them, taking a picture of them. What nobody can read, nobody can copy and carry on with.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With Intel's TDX a virtual machine is shielded from the host's operating system and from the software that runs the machines. Both stand "outside of the trust boundary" | read from Dell, summarised ([paper](https://www.dell.com/en-us/infohub/articles/securing-ai-workloads-on-dell-poweredge-with-intel-xeon-processors-using-intel-trust-domain-extensions)) |
| Its memory is encrypted by the hardware | read in the same paper |
| In Dell's test with a language model the protection cost less than 3% of the speed | read in the same paper |
| On a PowerEdge it has to be switched on in the start-up settings, in about ten places. Dell's article names the R760xs | read from Dell, summarised ([article](https://www.dell.com/en-us/infohub/articles/enabling-intel-r-tdx-on-dell-poweredge)) |
| With AMD's counterpart, SEV-SNP, under VMware ESXi 9.0 there is no moving while running, no suspending, no snapshots and no adding of hardware in operation | read at Lenovo, summarised ([guide](https://lenovopress.lenovo.com/lp2349-configuring-confidential-computing-with-amd-sev-snp-and-vmware-esxi-90)) |
| A small part of the memory is left open so that the machine can exchange data with the outside | from memory |
| 512 GB in four machines of 128 GB, and 1 GB left open | illustrative |

**Added up:** four times 128 is 512. One machine is sealed, and of its 128 GB 127 are closed and 1 is open for exchange. So the host can read 384 and 1, which is 385 of 512.

## The picture

No address of a picture was seen. Use a drawing of a boarding house with a room that has a lock of its own. Do not copy anything.

## The map

A house with four rooms and a landlord who has a bunch of keys. **Three doors have a pane of glass in them, and behind it one sees people at their tables.** **The fourth door is of steel, without a pane, and its key isn't on the bunch.** Behind it there is light. In the wall beside it is a hatch, and on the sill lies a tray with letters. The landlord can turn off the heating and the light in this room, and can throw out the lodger. What they can't do is see. **Before the house stands a removal van with a ramp. Three rooms are made so that they roll out whole, with the people at the table. The fourth has its door walled in, and its lodger has to get up, pack and go on foot.** In the cellar a stranger sits with a copy of the bunch of keys. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `a-room-the-landlord-cannot-see`. **Ledger:** the 512 GB of memory in the server: open to the host, sealed, left open for exchange. The total is 512 on every step.

| Step | What happens | Open / sealed / exchange | Guests that can move while running |
|---|---|---|---|
| 1 | Four ordinary machines. Whoever runs the server could read everything | 512 / 0 / 0 | 4 of 4 |
| 2 | One is started anew as a confidential machine | 384 / 127 / 1 | 3 of 4 |
| 3 | Somebody breaks into the host and copies the whole memory. 127 GB are noise | 384 / 127 / 1 | 3 of 4 |
| 4 | The server needs a new part. Three guests move away without noticing | 384 / 127 / 1 | 0 of 1 |
| 5 | The fourth is shut down, and started again in another server | 512 / 0 / 0 | nobody left |

Step 3 makes the claim: the intruder has every right that the landlord has, and it isn't enough. That is new. Up to now whoever held the host held everything. Step 4 shows the bill, and both come from the same cause. Moving a machine while it runs means reading its memory here and writing it there. So on the evening of the repair three customers sleep through and one gets a letter with a date. It doesn't help that the landlord is honest. The room can't tell an honest look from any other.

## Components, builds and tour

- **Categories:** house, room, glass pane, steel door, hatch, bunch of keys, removal van, stranger.
- **Builds:** Four ordinary guests. One sealed. All sealed. A repair with one sealed guest.
- **Signature step:** `noise-to-the-landlord`
- **Question:** A confidential virtual machine can't be moved to another server while it runs, under the software described here. Why does that fit with what it is for? A: it is too large. B: moving means that the host copies its memory, and that is just what it can't read. C: the network is too slow. Answer: B.

## Tests that only this twin has

- The three figures add to 512 on every step.
- The host never reads a byte of the second figure on any step.
- The host can always switch the machine off.
- A machine becomes confidential only by being started anew.

## Open questions

- The list of what doesn't work is for AMD's kind under one release of VMware. For Intel's kind and newer software it may be shorter, and some makers are working on moving such machines. The claim of step 4 has to be checked again for the pair that the page names.
- How does the tenant know that the door is really of steel? There is a proof that the chip signs. Dell's paper names it and doesn't explain it, and without it the tenant again trusts the landlord's word.
- Which PowerEdge models can do it today? The article names one, and newer ones surely can. A table of Dell's should be found.
- Does it protect against somebody with a hand in the open server? Partly, since the memory is encrypted. How far wasn't read.
