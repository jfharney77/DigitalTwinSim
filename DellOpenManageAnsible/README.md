# DellOpenManageAnsible

A twin of OpenManage Ansible Modules. Its one idea: **Modules that are told how 200 servers should be and not what to do: running the same file twice changes nothing the second time, and a mistake in the file reaches all 200 just as surely.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOpenManageAnsible.md`](../product_specs/DellOpenManageAnsible.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOpenManageAnsible        # backend :8254, frontend :5427
```

Trace endpoint: `GET /api/desired` (8 steps, the last 6 of them the act, `desired`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `twice-is-the-same-as-once` (`#tour/twice-is-the-same-as-once`); the beat before it, `eleven-in-the-morning`, carries the question.

## The act

Where the 200 servers stand, in servers. The rows add to the last column on every step.

| Step | Label | As the file asks | Different | Not reached | Every server on the list |
|---|---|---|---|---|---|
| 2 | A trial run touches nothing | 160 | 35 | 5 | 200 |
| 3 | The real run, in the middle of the day | 195 | 0 | 5 | 200 |
| 4 | The same run again changes nothing | 195 | 0 | 5 | 200 |
| 5 | Five come back, and the file is run once more | 200 | 0 | 0 | 200 |
| 6 | One wrong word reaches everybody | 200 | 0 | 0 | 200 |
| 7 | Try it first, and say when | 0 | 200 | 0 | 200 |

Under the map the reader sets "What you run" (3 choices) and "When a change takes hold" (2 choices) and "Servers that differ" (5 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Free modules under the GPL v3 licence that set up and update PowerEdge servers through iDRAC and OpenManage Enterprise, with nothing installed on the server. [Dell KB 000177308, OpenManage Ansible Modules](https://www.dell.com/support/kbdoc/en-au/000177308/dell-emc-openmanage-ansible-modules), read 2026-12-30.

**Read elsewhere**

- "Most Ansible modules check whether the desired final state has already been achieved and exit without performing any actions if that state has been achieved." The same page warns: "not all playbooks and not all modules behave this way." [Ansible documentation, Ansible playbooks](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_intro.html), read 2026-12-30.
- The BIOS module can be run as a trial. Unless the file says otherwise it applies changes at once, which restarts the server. The other choices are the next restart or a time window. [Ansible documentation, dellemc.openmanage.idrac_bios](https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_bios_module.html), read 2026-12-30.
- The BIOS module waits up to 1,200 seconds, or 20 minutes, for a change to finish. [Ansible documentation, dellemc.openmanage.idrac_bios](https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_bios_module.html), read 2026-12-30.
- Resetting the whole BIOS "will always report as changes found". Running that twice does it twice. [Ansible documentation, dellemc.openmanage.idrac_bios](https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_bios_module.html), read 2026-12-30.
- Ansible works on 5 servers at a time unless it is told another number. [Ansible documentation, Controlling playbook execution](https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_strategies.html), read 2026-12-30.
- Covered: iDRAC9 from firmware 7.10.90.00 and iDRAC10 from 1.20.50.50, and OpenManage Enterprise 4.2, 4.4 and 4.5. Dell's own article still names iDRAC 7, 8 and 9. [Dell's project page for the modules on GitHub](https://github.com/dell/dellemc-openmanage-ansible-modules), read 2026-12-30.
- Version 11.0.1 came out on 14 December. It repairs a trial run that was not safe in one function for disks, and a wait that was ignored when a change was applied at once. [Release notes of the modules on GitHub](https://github.com/dell/dellemc-openmanage-ansible-modules/releases), read 2026-12-30.
- Separate modules set the BIOS, the users, the network and the firmware, and one add-on takes the list of servers from OpenManage Enterprise. [Ansible documentation, the dellemc.openmanage collection](https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/index.html), read 2026-12-30.
- Time servers and other settings of iDRAC, the small computer that looks after the server, have a module of their own. Its page names no restart of the server. [Ansible documentation, dellemc.openmanage.idrac_attributes](https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_attributes_module.html), read 2026-12-31.
- The module for accounts works on iDRAC too, and its page names no restart either. [Ansible documentation, dellemc.openmanage.idrac_user](https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_user_module.html), read 2026-12-31.

**Worked out from those**

- 35 servers at 5 a time are 7 rounds. 200 servers are 40 rounds, and at up to 20 minutes each that is 13 hours at the longest.

**Chosen for this example**

- The 200 servers, the 35 that differ, the 5 that cannot be reached, the five lines of the file, and that every difference is one that takes a restart.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step was added: the file is put right, tried out first, and told to wait for the next restart. The spec names these as the remedy and shows neither.
- The spec asked how many servers Ansible works on at once. It is five unless told otherwise, and the twin now says so beside steps 2 and 5: a mistake reaches everyone, but in rounds, and can be stopped.
- The spec asked which servers are covered. Dell's project page lists iDRAC9 and iDRAC10 with a lowest firmware for each; Dell's own article is older and stops at iDRAC9.
- The rule that a second run changes nothing is now read from Ansible's own pages. They say most modules keep it, and give no list. One Dell module says it never does: a full reset of the BIOS.
- What the BIOS module does when it is run again while a change is still waiting for a restart was not found. The panel only says that the server still differs, which holds either way.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every server is counted on every step
- a second run restarts nobody from any starting state
- a trial changes no server
- waiting for the next restart restarts nobody and leaves them different
- the story has the numbers of the spec
- the wrong word ends with perfect counters
- those who missed a run are picked up by the next
- five at a time makes seven rounds and forty
- in the panel twice ends where once did

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
