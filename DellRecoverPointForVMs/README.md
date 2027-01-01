# DellRecoverPointForVMs

A twin of RecoverPoint for Virtual Machines. Its one idea: **A copy of a virtual machine that can be wound back to the minute before a mistake: the journal of writes has a fixed size, so one day of heavy writing cuts four days of history to one while it still reads full.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellRecoverPointForVMs.md`](../product_specs/DellRecoverPointForVMs.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellRecoverPointForVMs        # backend :8199, frontend :5372
```

Trace endpoint: `GET /api/rewind` (8 steps, the last 5 of them the act, `rewind`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-minute-before` (`#tour/the-minute-before`); the beat before it, `the-tape`, carries the question.

## The act

What the journal holds, in GB. The rows add to the last column on every step.

| Step | Label | History | Kept for test writes | Still free | The size of the journal |
|---|---|---|---|---|---|
| 3 | Protection starts, with nothing to go back to | 0 | 20 | 80 | 100 |
| 4 | Two ordinary days | 40 | 20 | 40 | 100 |
| 5 | The journal is full, and that is normal | 80 | 20 | 0 | 100 |
| 6 | Back to the minute before the mistake | 80 | 20 | 0 | 100 |
| 7 | One busy day uses up all four | 80 | 20 | 0 | 100 |

Under the map the reader sets "Size of the journal" (5 choices) and "Written on an ordinary day" (4 choices) and "The busiest day writes" (4 choices). The page looks up one of 80 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The journal "receives successive writes that are written to production". Because their order is kept, writes can be applied or undone "so that the copy image can reflect any point in time". [Dell RecoverPoint for VMs 6.0.3 Product Guide, Copies](https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp_p_rp4vms_product_guide_6_0_3/copies?guid=guid-497d7042-fc3b-4735-9308-11b7dee9d31b&lang=en-us), read 2026-12-29.
- In version 6.0.3 a new copy gets a journal of 10 GB and may lag by 25 seconds, unless changed. "The larger the copy journal, the more history can be saved." [Dell RecoverPoint for VMs 6.0.3 Administrator's Guide, Protect a VM in a new group](https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp4vms_vsphere_html5_admin_guide_6_0_3/protect-a-vm-in-a-new-group?guid=guid-1344bd56-a1d4-46e6-8e10-724d29d3c5da&lang=en-us), read 2026-12-29.
- "It uses the entire Journal to keep as many snapshots as possible." The retention setting is a minimum and not a cap. [Dell support article 000208357, retention policy keeps older snapshots](https://www.dell.com/support/kbdoc/en-us/000208357/recoverpoint-for-virtual-machines-retention-policy-keeps-older-snapshots), read 2026-12-29.
- A copy can be opened at a moment you choose, for a test. What the test writes goes to a log, and when the log is full "all writes to the copy fail". [Dell RecoverPoint for VMs Administrator's Guide, Test a copy](https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp_p_rp4vms_vsphere_html5_administrators_guide/test-a-copy?guid=guid-c83b7d8f-5f47-4745-9040-9e72da6b222a&lang=en-us), read 2026-12-29.
- That log is by default 20% of the journal, according to one answer on Dell's forum from March 2015. [Dell Community, RecoverPoint for VM image access log](https://www.dell.com/community/en/conversations/recoverpoint/recoverpoint-for-vm-image-access-log/647f51cef4ccf8a8deae3c38), read 2026-12-29.
- Older history can be merged, for example into one point a day, so that a longer history fits. [Dell RecoverPoint for VMs 6.0.3 Product Guide, Snapshots](https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp_p_rp4vms_product_guide_6_0_3/snapshots?guid=guid-0ec4c1a8-f799-4a39-9de6-66b4402e5747&lang=en-us), read 2026-12-29.
- Merging is an option that has to be selected, and it leaves the last two days alone unless changed. A required window can be set, and "you will be notified if the current window is less than the required window". Read in the guide for version 5.2. [RecoverPoint for VMs 5.2 Administrator's Guide](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/docu89973.pdf), read 2026-12-29.
- It protects virtual machines that run on VMware. [Dell, RecoverPoint for Virtual Machines](https://www.dell.com/en-us/lp/dt/data-protection-suite-recoverpoint-for-virtual-machines), read 2026-12-27.

**Read elsewhere**

- A piece of software in the VMware host copies each write. Virtual helper machines, called vRPAs, pass the copies on. One helper can both send and receive. [Futurum Group, Dell RecoverPoint product brief](https://futurumgroup.com/wp-content/uploads/documents/EGL1_Dell_RecoverPoint-2.pdf), read 2026-12-30.

**Worked out from those**

- A journal of 100 GB with a fifth kept for tests holds 80 GB of writes. At 20 GB a day that is four days, and at 80 GB a day it is one.

**Chosen for this example**

- The journal of 100 GB, days of 20 and 80 GB, the week of the story, and the two customers on the use-case page. Real journals can also compress what they hold, which the twin leaves out.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether merging old history is on by default. Dell's guide for 5.2 has it as an option to select, so step 5 loses whole days, as drawn.
- The 10 GB and the 25 seconds were read again in the guide for 6.0.3 and still hold.
- Dell's guide has a warning for a history that has become shorter than required. The spec did not know it. It is in the last step, in the options and in the tour.
- The share kept for tests still rests on one forum answer from 2015. No Dell guide read gives it as a number.
- The story runs from Monday to Saturday, so that the deleted table of step 4 is itself out of reach in step 5.
- Dell's drawing of the parts was not found, so this twin has no picture to compare with.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the ledger and the days of the five steps
- the history kept is exactly what fits
- the minute before is there on friday and gone on saturday night
- nothing outside the journal can be picked
- going back uses no history
- four times the writes leave a quarter of the days
- the hospital needs 125 gb for two days with a rebuild

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
