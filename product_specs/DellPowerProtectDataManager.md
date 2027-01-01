# PowerProtect Data Manager: copies a virtual machine without making it stand still, until an upgrade underneath takes that away

- **Twin:** [`DellPowerProtectDataManager/`](../DellPowerProtectDataManager/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtectDM5500` sells this software in a box and is about how much fits. The spec for `DellRecoverPointForVMs` is about going back to any minute. This one is about what a backup does to the machine that is being copied.

## The idea

To copy a running machine it has to hold still for a moment. VMware's usual way takes a snapshot, and for that the machine is stopped, its memory is written out and it goes on. In most cases nobody sees it. On a busy database the moment can be long, and Dell's own support pages show one of 59 seconds, in which the machine fell off the network. Dell's other way, Transparent Snapshots, puts a small piece of software under the machine, in the host. It notes which blocks change and copies them from there, and the machine never stops. It depends on VMware letting that piece in. When a new version did not, the program went back to the old way by itself.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Transparent Snapshots note changes in the host and read only what changed. The aim is to avoid the pause, which Dell calls the stun | read from Dell, summarised ([paper](https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-vmware-virtual-machine-protection-using-transparent-snapshots)) |
| "Reduce VM latency by up to five times", from Dell's own test in August 2021 | read from the same paper |
| A machine "was stunned for 59022933 us" at the start of a backup. Dell says that a stop is by design, usually too short to matter, and advises Transparent Snapshots | read from Dell, summarised ([KB 000215441](https://www.dell.com/support/kbdoc/en-au/000215441/ppdm-snapshot-seem-to-disrupt-connection-to-the-machine)) |
| It is the default for simple backups of machines. Backups that also prepare a program such as a database use VMware's way by default. So do machines with certain disks or with VMware's fault tolerance | read from Dell, summarised ([user guide 20.1](https://www.dell.com/support/manuals/en-al/powerprotect-software/pp-dm_20.1_vmware_vm_ug/data-mover-protection-mechanisms?guid=guid-62ac3cf7-9945-41e8-b712-faaf0dd6f2b5&lang=en-us)) |
| On vSphere 9.0 it does not work. The program "automatically falls back", even where the policy says otherwise, and the first backup after that is a full one. With vSphere 9.1 it works again from version 20.1 | read from Dell, summarised ([KB 000357327](https://www.dell.com/support/kbdoc/en-us/000357327/ppdm-support-for)) |
| One hour in the life of a machine, 600 or 900 slow seconds around a backup, 1 second of stop on a quiet one | illustrative |

**Added up:** an hour is 3,600 seconds. In the busy case 59 of them are the stop from Dell's article and 900 are slow. A fifth of 900 is 180, which takes Dell's "up to five times" at its word.

## The picture

- **How the parts fit together:** [Dell's page](https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-vmware-virtual-machine-protection-using-transparent-snapshots), [the drawing](https://i.dell.com/assetlink/img/global/-dl12ubdm-original.png), titled as the architecture.
- **Making a snapshot:** the same page, [the drawing](https://i.dell.com/assetlink/img/global/-dl12ubd8-original.png).

The addresses come from Dell's page; the drawings were not looked at. They show software and not a machine. Pair the virtual machine, the piece in the host and the store. Show them live from Dell (skill, step 8). Do not copy them.

## The map

One host with a virtual machine in it, drawn as **a heart that beats once a second**. Under the machine **the thin layer that notes changes**, with a grid of blocks in which the changed ones are lit. Beside it the old way: the snapshot file that grows and has to be folded back. On the right the store. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `still`. **Ledger:** seconds in one hour of the machine: at full speed, slowed, standing still. The total is 3,600 on every step.

| Step | What happens | Full speed / slowed / still |
|---|---|---|
| 1 | No backup | 3,600 / 0 / 0 |
| 2 | VMware's way on a quiet machine. Nobody notices | 2,999 / 600 / 1 |
| 3 | VMware's way on a busy database, with the stop from Dell's article | 2,641 / 900 / 59 |
| 4 | Transparent Snapshots on the same database | 3,420 / 180 / 0 |
| 5 | The hosts are upgraded to vSphere 9.0. The policy still says Transparent Snapshots, and the program uses the other way | 2,641 / 900 / 59 |

Step 4 makes the claim. Step 5 is the cost of living under somebody else's floor. Nothing was changed in the backup program, the backups are green, and the database stops at night again.

## Components, builds and tour

- **Categories:** the two ways, the piece in the host, what counts as a change, quiet machines and busy ones, which machines are excluded, versions of vSphere, the helper machines that the old way needs, restores, the store.
- **Builds:** A shop whose order database runs all night, on vSphere 8. A company that has moved to vSphere 9.0, which should plan for the old way until it reaches 9.1, and for helper machines that it may have removed.
- **Signature step:** `copied-without-a-pause`
- **Question:** Your policy says Transparent Snapshots. After an upgrade of the hosts the backups are still green and the database pauses at night. What happened? A: the database is broken. B: the program went back to the old way by itself. C: the backups are empty. Answer: B.

## Tests that only this twin has

- The three figures add to 3,600 on every step.
- In step 4 no second is still.
- Steps 3 and 5 are equal, and the engine reaches step 5 from the version of the host and not from a setting in the policy.
- A change of way is always followed by one full backup.

## Open questions

- Backups that prepare a database use VMware's way by default. So the machine that needs this most may not get it. Read the rules for that before the busy database is used as the example.
- "Never stops" is Dell's aim. An engineer who writes about the product says "practically eliminate". The page should not say zero without that word.
- How often a stop is long. One support case is not a rule, and the page must call it a case.
