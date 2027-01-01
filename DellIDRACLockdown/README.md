# DellIDRACLockdown

A twin of iDRAC System Lockdown Mode. Its one idea: **A lock on a server's settings and firmware that stops even its administrator until it is taken off: it stops the mistake at two in the morning, and the urgent update just as well.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellIDRACLockdown.md`](../product_specs/DellIDRACLockdown.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellIDRACLockdown        # backend :8351, frontend :5524
```

Trace endpoint: `GET /api/lock` (8 steps, the last 6 of them the act, `lock`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-lock-does-not-ask-why` (`#tour/the-lock-does-not-ask-why`); the beat before it, `two-in-the-morning`, carries the question.

## The act

The fifty servers, in servers. The rows add to the last column on every step.

| Step | Label | Locked and up to date | Locked and out of date | Not locked | Servers in the hall |
|---|---|---|---|---|---|
| 2 | Set up, and still open | 0 | 0 | 50 | 50 |
| 3 | The lock goes on | 50 | 0 | 0 | 50 |
| 4 | The wrong command, at two in the morning | 50 | 0 | 0 | 50 |
| 5 | The right command gets the same answer | 0 | 50 | 0 | 50 |
| 6 | An evening of unlocking | 32 | 16 | 2 | 50 |
| 7 | The script comes back | 32 | 16 | 2 | 50 |

Under the map the reader sets "Command" (8 choices) and "Servers left open" (4 choices) and "The locks" (2 choices). The page looks up one of 64 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The lock "is applicable to both configuration and firmware updates". When it is on, "any attempt to change the system configuration is blocked", and critical ones give an error message. [Dell, iDRAC10 Security Configuration Guide, System Lockdown Mode](https://www.dell.com/support/manuals/en-us/idrac10-lifecycle-controller-v1-xx-series/idrac10_1.xx_scg/system-lockdown-mode?guid=guid-831c49a1-6c95-41ef-9eb9-644ca7cd3929&lang=en-us), read 2026-12-30.
- "Actions such as updating firmware are no longer possible" while it is on. [Dell, OpenManage Integration for VMware vCenter: How to configure System Lockdown Mode](https://www.dell.com/support/kbdoc/en-in/000191983/openmanage-integration-for-vmware-vcenter-konfigurieren-des-systemsperrmodus?lang=en), read 2026-12-30.
- "Even those with full admin privileges are limited to read-only access", unless the lock is taken off first. Users can't be added or removed, and older firmware can't be put back. [Dell, iDRAC9 System Lockdown: Preventing Unintended Server Changes](https://www.dell.com/en-us/infohub/articles/idrac9-system-lockdown-preventing-unintended-server-changes), read 2026-12-30.
- Still allowed: switching on, off and restarting, the power limit, making a server blink, diagnosis, and the exchange of a broken part. [Dell, iDRAC9: How to enable and disable lockdown mode](https://www.dell.com/support/kbdoc/en-us/000135182/idrac9-how-to-enable-and-disable-lockdown-mode), read 2026-12-30.
- Not stopped either: "all Vendor tools that have direct access to the device", such as those for RAID cards and NVMe drives that run inside the server's own operating system. [Dell, iDRAC10 Security Configuration Guide, System Lockdown Mode](https://www.dell.com/support/manuals/en-us/idrac10-lifecycle-controller-v1-xx-series/idrac10_1.xx_scg/system-lockdown-mode?guid=guid-831c49a1-6c95-41ef-9eb9-644ca7cd3929&lang=en-us), read 2026-12-30.
- Some network cards keep the lock themselves, so that a program in the operating system can't change their firmware. [Dell, iDRAC9 System Lockdown: Preventing Unintended Server Changes](https://www.dell.com/en-us/infohub/articles/idrac9-system-lockdown-preventing-unintended-server-changes), read 2026-12-30.
- It goes on and off without a restart. Dell suggests taking it off when maintenance starts and putting it on when it ends. Changes outside that time can raise an alert in the log. [Dell, iDRAC9 System Lockdown: Preventing Unintended Server Changes](https://www.dell.com/en-us/infohub/articles/idrac9-system-lockdown-preventing-unintended-server-changes), read 2026-12-30.
- It needs an iDRAC Enterprise or Datacenter licence, and an account with the rights to control and configure the system. [Dell, iDRAC10 Security Configuration Guide, System Lockdown Mode](https://www.dell.com/support/manuals/en-us/idrac10-lifecycle-controller-v1-xx-series/idrac10_1.xx_scg/system-lockdown-mode?guid=guid-831c49a1-6c95-41ef-9eb9-644ca7cd3929&lang=en-us), read 2026-12-30.
- The lock is described in the guide for iDRAC10 as well as in the articles on iDRAC9. [Dell, iDRAC10 Security Configuration Guide, System Lockdown Mode](https://www.dell.com/support/manuals/en-us/idrac10-lifecycle-controller-v1-xx-series/idrac10_1.xx_scg/system-lockdown-mode?guid=guid-831c49a1-6c95-41ef-9eb9-644ca7cd3929&lang=en-us), read 2026-12-30.

**Worked out from those**

- 50 servers with 4 updates a year are 200 times off and 200 times on again. If one in a hundred is forgotten, that makes 2 a year.

**Chosen for this example**

- The 50 servers, the script at night, the update, and the evening on which 32 are done, 16 have to wait and 2 are left open. The two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec put the claim on the night with the wrong script. The signature step is now the one after it, on which the right update gets the same error, because only the two together show that the lock doesn't ask why.
- The lock doesn't stop everything. Dell's guide for iDRAC10 says that tools of the part makers that run in the operating system still work. So the map has a block for what gets past it, and the test only speaks of commands that go through iDRAC.
- A step was added at the end: the same script comes back and finds the two servers that were left open.
- The question about iDRAC10 is settled: the mode is there too.
- Open: whether Dell's own update programs take the lock off and put it on again by themselves. The pages read don't say so, and the page counts it as work for people.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- fifty servers on every step
- a locked server refuses every change through idrac whether older or newer
- the wrong and the right command get the same answer
- a restart always works
- the evening and the night after
- taking the lock off is always a step of its own

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
