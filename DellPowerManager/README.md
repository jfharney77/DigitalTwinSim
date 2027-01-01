# DellPowerManager

A twin of OpenManage Enterprise Power Manager. Its one idea: **Power limits that put twenty servers behind a 12 kW fuse planned for thirteen: each is promised less, nothing is created, and at month end ten of them ask for 900 W and get 600.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerManager.md`](../product_specs/DellPowerManager.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerManager        # backend :8212, frontend :5385
```

Trace endpoint: `GET /api/promise` (8 steps, the last 5 of them the act, `promise`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `promise-less-fit-more` (`#tour/promise-less-fit-more`); the beat before it, `careful-plan`, carries the question.

## The act

What the fuse can carry, in W. The rows add to the last column on every step.

| Step | Label | Drawn now | Promised, not drawn | Promised to nobody | Behind the fuse |
|---|---|---|---|---|---|
| 3 | Planned by the label | 6,500 | 5,200 | 300 | 12,000 |
| 4 | Held to 600 W, and seven more fit | 10,000 | 2,000 | 0 | 12,000 |
| 5 | The last day of the month | 11,000 | 1,000 | 0 | 12,000 |
| 6 | A kinder rule that changes nothing | 10,500 | 0 | 1,500 | 12,000 |
| 7 | The old rule goes | 12,000 | 0 | 0 | 12,000 |

Under the map the reader sets "Servers in the rack" (6 choices) and "First rule" (4 choices) and "Second rule" (4 choices). The page looks up one of 96 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Power Manager sets limits "for an individual server or groups of servers", acts when it gets too hot, and has an emergency brake that slows servers or shuts them down. It comes with the OpenManage Enterprise Advanced license. [Support for Dell OpenManage Enterprise Power Manager, KB 000176254](https://www.dell.com/en-us/dt/solutions/openmanage/power-management.htm), read 2026-12-29.
- The limit for a group is "the sum of all the power cap values of the devices in the group". With several rules on one server, "the most restrictive power cap among the policies is applied". [OpenManage Enterprise Power Manager 1.0 User's Guide, Managing power policies](https://www.dell.com/support/manuals/en-hr/openmanage-enterprise-power-manager/pmp_1.0_ug/managing-power-policies?guid=guid-fa9ac0ae-dbcb-4b16-89c0-7b88c7ae107b&lang=en-us), read 2026-12-29.
- The guide for version 2.0 still says that the most restrictive limit is the one applied. It also says that the program can only be switched off once no rule is active. [OpenManage Enterprise Power Manager 2.0 User's Guide, October 2021](https://dl.dell.com/topicspdf/openmanage-enterprise-power-manager_users-guide4_en-us.pdf), read 2026-12-29.
- The server keeps the limit itself: it "automatically adjusts its performance to remain below the power cap", but "can temporarily exceed this cap under moments of high demand". It needs an iDRAC Enterprise or Datacenter license. [PowerEdge: Power Settings, KB 000202926](https://www.dell.com/support/kbdoc/en-us/000202926/poweredge-power-settings), read 2026-12-29.
- A rule can be kept for certain hours and days. The brake "throttles down the power to an extremely low level, impacting performance". A rack group is given its capacity by hand, as "the maximum defined power consumption of the physical group". [OpenManage Enterprise Power Manager 2.0 User's Guide, October 2021](https://dl.dell.com/topicspdf/openmanage-enterprise-power-manager_users-guide4_en-us.pdf), read 2026-12-29.
- The page lists what is new in version 3.3. The program also finds idle servers and reads selected battery units and power strips. [Support for Dell OpenManage Enterprise Power Manager, KB 000176254](https://www.dell.com/en-us/dt/solutions/openmanage/power-management.htm), read 2026-12-29.

**Read elsewhere**

- Setting a limit on eight servers took 49 seconds with Power Manager 3.0 and 288 seconds by hand. [Principled Technologies, OpenManage Power Manager, 2022 (paid for by Dell)](https://www.principledtechnologies.com/Dell/OpenManage-Power-Manager-1122.pdf), read 2026-12-29.
- Under the American electrical code, a load that runs three hours or more may usually take only 80% of a fuse's or breaker's rating. [IAEI Magazine, choosing overcurrent protection](https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/), read 2026-12-30.

**Worked out from those**

- 12,000 / 900 is 13 servers with 300 W left over. 12,000 / 600 is 20 servers with nothing left over. Ten servers that want 900 W and get 600 W go short by 3,000 W.

**Chosen for this example**

- The rack: 12,000 W behind its fuse, twenty places, servers that can draw 900 W and draw 500 W on most days, and ten of them that want all 900 W at the end of the month.
- The 12,000 W are what is left to use after that rule.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec's tour question, 750 W or 600 W, belongs to the step with two rules, which comes after the signature step. The question now asks how many servers fit once each is held to 600 W, and the two rules have a beat of their own.
- The spec asked what a server does before its limit takes hold. Dell's page on power settings says that a server can go over its limit for a moment, and gives no number for it, so the twin warns about it where every watt is promised.
- The spec doubted that the rule from version 1.0 still holds. The guide for 2.0, read today, says the same. Dell's page for the 3.5 guide loads without the chapter on rules.
- Whether the limits stay in the servers while the management server is down was not found on any page. The twin does not say either way.
- In the last two steps the ten quiet servers want 500 W and are held to 450 W, so they go a little short as well. The spec's table does not mention it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the fuse is the total on every step
- thirteen by the label and twenty by the limit
- no server draws more than it was promised and no rack promises more than the fuse
- adding a rule never gives a server more
- the kinder rule gives the busy ten nothing until the old one goes
- the last day of the month goes short by 3000 watts
- the reader is warned whenever more is promised than the fuse carries

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
