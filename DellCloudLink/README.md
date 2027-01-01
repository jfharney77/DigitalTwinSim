# DellCloudLink

A twin of Dell CloudLink. Its one idea: **Keys for encrypted virtual machines that are handed out only to a call from an approved network: a stolen copy stays noise, and your own machines wait too if you change their addresses.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellCloudLink.md`](../product_specs/DellCloudLink.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellCloudLink        # backend :8276, frontend :5449
```

Trace endpoint: `GET /api/ask-for-the-key` (8 steps, the last 6 of them the act, `ask-for-the-key`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `asked-from-the-right-place` (`#tour/asked-from-the-right-place`); the beat before it, `the-thief`, carries the question.

## The act

What became of the starts, in starts. The rows add to the last column on every step.

| Step | Label | Running | Waiting for a person | Impossible | Starts that morning |
|---|---|---|---|---|---|
| 2 | Everyone starts again, from the right place | 100 | 0 | 0 | 100 |
| 3 | A stolen copy in a cellar | 99 | 0 | 1 | 100 |
| 4 | The copy is started inside the fence | 99 | 1 | 0 | 100 |
| 5 | Five of your own have new addresses | 95 | 5 | 0 | 100 |
| 6 | A person says yes | 100 | 0 | 0 | 100 |
| 7 | A power cut, and the key is inside the house | 0 | 0 | 100 | 100 |

Under the map the reader sets "Machines with new addresses" (5 choices) and "Their new network" (2 choices) and "CloudLink stands" (3 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- To get its key by itself a machine must meet a key release policy, call from an address in an approved network, belong to an approved location, and not have been removed before. The rules are set for a group of machines. [CloudLink 8.3 Administration Guide, Key release policies](https://www.dell.com/support/manuals/en-us/powerflex-rack-hw/cl_administrator_guide_8_3_x/cloudlink-key-release-policies?guid=guid-89975f48-ade7-4f88-b154-8ee89e7b4ef7&lang=en-us), read 2026-12-30.
- "CloudLink Center automatically releases keys if the IP address of a machine is on an approved network." From any other address it goes into the pending state. Where a machine runs is checked again from time to time, if the group has approved locations. [CloudLink 8.3 Administration Guide, Key release policies matrix](https://www.dell.com/support/manuals/en-us/powerflex-rack-hw/cl_administrator_guide_8_3_x/cloudlink-center-key-release-policies-matrix?guid=guid-8bbec25d-7e3e-49ac-a0ea-1259c6939a10&lang=en-us), read 2026-12-30.
- A machine whose system disk is encrypted starts by itself only if CloudLink knows it, it "can connect to it", and it meets the rules. Otherwise "you must explicitly accept the machine before startup is allowed to continue". This is in the Enterprise and Azure editions. [CloudLink prestartup authorization](https://www.dell.com/support/kbdoc/en-ng/000271859/cloudlink-prestartup-authorization), read 2026-12-30.
- A copy of a registered machine is made to wait even when it can connect, "because the default key release policy does not enable CloudLink Center to release keys to a clone". That can be changed. [CloudLink 8.3 Administration Guide, Work with cloned machines](https://www.dell.com/support/manuals/en-us/powerflex-rack-hw/cl_administrator_guide_8_3_x/work-with-cloned-machines-in-cloudlink-center?guid=guid-98fafac7-b24a-421e-8fca-f4d0f1528290&lang=en-us), read 2026-12-30.
- At least one key server should stand outside, on disks that are not encrypted. "Clusters will not return to service if KMS is internal on both clusters, and both clusters are lost simultaneously." [Dell CloudLink, a recommended practice when implementing encryption key management](https://www.dell.com/support/kbdoc/el-gr/000013705/deployment-kb-dell-emc-cloudlink-a-recommended-practice-when-implementing-encryption-key-management?lang=en), read 2026-12-30.
- CloudLink can also keep the keys for VMware's own encryption and for the drives of PowerFlex. [Dell CloudLink, a recommended practice when implementing encryption key management](https://www.dell.com/support/kbdoc/el-gr/000013705/deployment-kb-dell-emc-cloudlink-a-recommended-practice-when-implementing-encryption-key-management?lang=en), read 2026-12-28.
- The newest version listed is 8.3, for PowerFlex 5.1. PowerFlex is Dell's storage made from ordinary servers. [PowerFlex: CloudLink 8.x support matrix](https://www.dell.com/support/kbdoc/en-my/000320384/powerflex-cloudlink-8-x-support-matrix), read 2026-12-30.

**Read elsewhere**

- Modern ciphers are made so that nobody can tell the encrypted data from random data. [Wikipedia, Distinguishing attack](https://en.wikipedia.org/wiki/Distinguishing_attack), read 2026-12-31.

**Worked out from those**

- 99 and 1 are 100 starts, 95 and 5 are 100 starts.

**Chosen for this example**

- The 100 starts, the thief, the five machines that moved, and the two firms on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- One step is new. Dell's guide has a chapter on copies, and it settles the spec's open question: a copy started inside the approved network waits for a person as well, unless somebody has changed that rule.
- The tour's main beat stands on the five machines with new addresses, and not on the thief, because that is where its question is answered.
- Whether machines that are already running notice when CloudLink is away was not found, so the twin says nothing about it.
- Whether CloudLink is sold alone was not found either. Dell's pages for version 8.3 list it with PowerFlex.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step has a hundred starts
- the steps
- no key leaves for an unapproved address without a yes
- a copy that cannot call never runs
- a copy inside the fence waits
- a lodge on its own storage is never called safe

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
