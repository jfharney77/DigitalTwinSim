# iDRAC Server Configuration Profile: makes twenty servers alike with one file, and the same file empties a server that is already at work

- **Twin:** [`DellServerConfigurationProfile/`](../DellServerConfigurationProfile/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellIDRAC` shows how the small computer in each server wakes up. The spec [`DellOpenManageAnsible`](DellOpenManageAnsible.md) is about commands that may be run twice without harm. This one is about a file with which that is not so.

## The idea

A server has hundreds of settings: in the BIOS, in the network cards, in the RAID controller, in the iDRAC itself. Whoever sets twenty of them by hand gets twenty similar servers. With a configuration profile one sets a single one with care and has it write down all its settings in a file. The file goes to the other nineteen, they restart, and are like the first. If one breaks, the file sets up the new one in a few minutes. It works so well that one reaches for the same file later, when two or three have gone their own way. And there lies the trap. In the file it also says how the disks are to be put together. For a new server that is a gift. In one that has been working for months, disks that are put together anew are empty disks. The file can't tell the two apart. It says what a server should be, and doesn't ask what is on it.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The file holds settings for BIOS, iDRAC, network cards, alerts and RAID | read from Dell, summarised ([support article](https://www.dell.com/support/kbdoc/en-us/000188050/how-to-configure-manage-and-deploy-server-profiles-from-the-idrac-console?lang=en)), in a copy from 2026-10-14 |
| There are three kinds: a plain one that harms nothing, "clone" and "replacement". Dell calls the last two destructive | read in the same article |
| "Clone" is meant for many servers with the same parts. The network identity is left out | read in the same article and in the Ansible documentation, summarised ([module page](https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_server_config_profile_module.html)), in a copy from 2026-12-27 |
| "Clone" can reset the RAID | read on the module page |
| One can choose which parts are applied: iDRAC, BIOS, network cards or RAID | read in the article |
| Passwords are included only on request, and then as hashes. One of them, for the directory, has to be typed in | read in the article |
| Most changes need a restart, those to the iDRAC don't | read in the article, which names only the exceptions |
| A reset RAID means that the data is lost | inferred. That is so for the server, since its disks are put together anew. To be checked for each controller |
| 20 servers, an hour each by hand, four that drift | illustrative |

**Added up:** 20 servers at one hour are 20 hours. With the file it is one hour and 19 restarts. If the file is applied in full to the four that have drifted, four settings are right again and four servers are empty.

## The picture

No address of a picture was seen. Use a drawing of the file as a stencil. Do not copy anything.

## The map

On the left stands one server with its lid off, and in it hundreds of small switches. **A stencil lies over it, with a hole for every switch.** To the right stand nineteen more in a row. **The stencil goes from one to the next, and behind it all the switches stand the same.** At its lower edge the stencil has a flap with the word "disks". **On the new servers there is nothing beneath the flap. On those at work a drawer full of paper is beneath it, and the flap pushes it out.** Beside it hangs a second stencil from which the flap has been cut off. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `apply`. **Ledger:** 20 servers: as the model, different, as the model but emptied. The total is 20 on every step.

| Step | What happens | As the model / different / emptied | Part of the file that is used |
|---|---|---|---|
| 1 | One server is set by hand, and the file is written from it | 1 / 19 / 0 | none yet |
| 2 | The file goes to the 19 new ones, and they restart | 20 / 0 / 0 | all of it |
| 3 | Half a year later four have been changed by hand in the night | 16 / 4 / 0 | none |
| 4 | The same file, in full, on the four | 16 / 0 / 4 | all of it |
| 5 | The data comes back from the backup. For next time there is a file without the disks | 20 / 0 / 0 | all but the RAID |

Step 2 makes the claim, and step 4 is its cost, with the same file and the same command. In both, all 20 servers are set like the model afterwards. In one of the two, four have lost their work.

## Components, builds and tour

- **Categories:** BIOS, network cards, RAID, iDRAC, alerts, passwords, restart, preview, kinds of file.
- **Builds:** Twenty new servers in one delivery. One broken server that is replaced by a new one. A fleet at work that is only to be brought back into line.
- **Signature step:** `the-file-does-not-ask`
- **Question:** The file that set up twenty new servers is applied to one that has been at work for half a year. What happens to its data? A: nothing, they are only settings. B: it may be gone, because the disks are put together anew. C: it is copied first. Answer: B.

## Tests that only this twin has

- The three figures add to 20 on every step.
- A file without the RAID part never empties a server.
- A full file on a new server never empties anything, since nothing is there.
- After any file has been applied, no server that got it is different from the model in the parts that were used.

## Open questions

- Does the iDRAC stop before a RAID that already matches the file, and leave it alone? Then step 4 only happens if the disks differ too, and the trace needs that as a condition. This has to be read before a build.
- What does the preview say in step 4? The module knows such a command, but its page does not explain what it shows.
- What becomes of the server's own name and address, if they stand in the file of the model?
