# DellServerConfigurationProfile

A twin of iDRAC Server Configuration Profile. Its one idea: **One server's settings in a file that makes nineteen others like it: written as a clone, the file also resets the disks, so a server that has been working for months comes back set right and empty.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellServerConfigurationProfile.md`](../product_specs/DellServerConfigurationProfile.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellServerConfigurationProfile        # backend :8347, frontend :5520
```

Trace endpoint: `GET /api/apply` (7 steps, the last 5 of them the act, `apply`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-file-does-not-ask` (`#tour/the-file-does-not-ask`); the beat before it, `four-drift`, carries the question.

## The act

The twenty servers, in servers. The rows add to the last column on every step.

| Step | Label | Set like the model | Different from it | Set like the model, and empty | All servers |
|---|---|---|---|---|---|
| 2 | One is set by hand and writes the file | 1 | 19 | 0 | 20 |
| 3 | The file goes to the nineteen | 20 | 0 | 0 | 20 |
| 4 | Half a year later, four are different | 16 | 4 | 0 | 20 |
| 5 | The same file, on the four | 16 | 0 | 4 | 20 |
| 6 | Back from the backup, and a second file | 20 | 0 | 0 | 20 |

Under the map the reader sets "Servers that differ" (4 choices) and "They are" (2 choices) and "The file" (2 choices). The page looks up one of 16 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Setting RAIDresetConfig to True is destructive and will erase all virtual disks on the controller." [Dell, Server Configuration Profiles Reference Guide](https://dl.dell.com/manuals/common/dellemc-server-config-profile-refguide.pdf), read 2026-12-30.
- In a file written as a clone, "Virtual Disk creation action is set to CreateAuto, and ResetConfig is set to True". In an ordinary export the same entries are set so that nothing is erased. [Dell, Server Cloning using Server Configuration Profiles](https://dl.dell.com/manuals/common/dellemc-server-cloning-using-server-config-profile.pdf), read 2026-12-30.
- Clone and replacement files "are potentially 'data destructive' and should be used with awareness of the potential impacts to the target server". [Dell, Server Cloning using Server Configuration Profiles](https://dl.dell.com/manuals/common/dellemc-server-cloning-using-server-config-profile.pdf), read 2026-12-30.
- "Single file that holds configuration value for BIOS, iDRAC, NIC, Alerting, and RAID configuration." "Remove RAID Config unless you want to include it on purpose." [Dell, How to configure, manage and deploy server profiles from the iDRAC console](https://www.dell.com/support/kbdoc/en-us/000188050/how-to-configure-manage-and-deploy-server-profiles-from-the-idrac-console?lang=en), read 2026-12-30.
- Dell's three kinds: basic, "non-destructive"; clone, "golden image to deploy"; replacement, "rarely used", for putting one server in the place of another. Passwords go along only on request, as hashes. [Dell, How to configure, manage and deploy server profiles from the iDRAC console](https://www.dell.com/support/kbdoc/en-us/000188050/how-to-configure-manage-and-deploy-server-profiles-from-the-idrac-console?lang=en), read 2026-12-30.
- A preview checks the file against a server. It "will not cause any reboots or application of the settings". [Dell, Server Cloning using Server Configuration Profiles](https://dl.dell.com/manuals/common/dellemc-server-cloning-using-server-config-profile.pdf), read 2026-12-30.
- A restart is needed only if the file holds settings that require one. Settings of the iDRAC itself do not. For an orderly shutdown the import waits five minutes by default. [Dell, Server Configuration Profiles Reference Guide](https://dl.dell.com/manuals/common/dellemc-server-config-profile-refguide.pdf), read 2026-12-30.
- A clone leaves out the addresses of the network cards, and it keeps the sign-in details. "Duplication of this information may cause a conflict on the network." [Dell, Server Cloning using Server Configuration Profiles](https://dl.dell.com/manuals/common/dellemc-server-cloning-using-server-config-profile.pdf), read 2026-12-30.

**Read elsewhere**

- The same file can be sent to many servers by a script. One can choose which parts are applied. [Ansible, module idrac_server_config_profile](https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_server_config_profile_module.html), read 2026-12-29.

**Worked out from those**

- 20 servers at one hour each are 20 hours by hand. With the file it is one hour and 19 imports. The file in full on the 4 that have drifted: 4 right again, and 4 empty.
- The file says that the disk controller is to be reset. It does not say "if it differs". So the disks are erased even when they were already put together as the file wants them. This follows from Dell's sentence on RAIDresetConfig; no test of it was read.

**Chosen for this example**

- Twenty servers, an hour each by hand, four that drift, a backup from the same night, and the two customers on the use-case page. The new servers get the operating system and their data after step 2.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether a RAID that already matches is left alone. Dell's guide says that the entry for a reset erases all virtual disks on the controller, and a clone file has that entry set. So step 4 needs no extra condition.
- The danger belongs to the clone and replacement files, not to every profile. An ordinary export doesn't erase, and the page and the panel say so.
- The spec asked what the preview shows. Dell says it checks the file against the server and changes nothing. No page read says that it warns of data that would be lost, and the page says that too.
- A second row of twenty squares shows the data on the servers. In step 4 the settings are all green and the data are not, which a single row could not show.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- twenty servers are the total on every step
- the story in numbers
- a file without the disks never empties a server
- the full file empties only servers at work
- after any file nobody differs in the parts that were used
- settings look perfect on the step that does the harm
- only one kind of choice does harm
- one hour in place of twenty

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
