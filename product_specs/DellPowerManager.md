# OpenManage Enterprise Power Manager: puts twenty servers behind a fuse made for thirteen, by promising each one less

- **Twin:** [`DellPowerManager/`](../DellPowerManager/README.md) · **Family:** management · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellIDRAC` shows a power limit at work inside one server. `DellOpenManageEnterprise` closes gaps in firmware. This one is about the sum of many limits, and about who gets what is left.

## The idea

Whoever plans a rack takes the most that a server can draw and divides the fuse by it. That is safe, and it leaves half of the power lying idle, because servers seldom draw the most. Power Manager gives every server a limit and has it kept by the server itself. Then you may plan with the limit, and seven more servers fit into the same rack. Nothing has been created. On the day when all are busy at once, each gets less than it wants and works more slowly, and the fuse holds. There is one rule that surprises people. If two limits apply to a server, the lower one wins. So a generous new rule changes nothing until the old one is gone.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Limits for one server or a group, reaction to heat, and an emergency brake that slows or stops servers | read from Dell, summarised ([KB 000176254](https://www.dell.com/en-us/dt/solutions/openmanage/power-management.htm), changed on 5 May 2026) |
| The figure for a group is "the sum of all the power cap values of the devices in the group" | read from Dell, summarised ([user's guide 1.0](https://www.dell.com/support/manuals/en-hr/openmanage-enterprise-power-manager/pmp_1.0_ug/managing-power-policies?guid=guid-fa9ac0ae-dbcb-4b16-89c0-7b88c7ae107b&lang=en-us)). An old version |
| With several rules "the most restrictive power cap among the policies is applied on the device" | read in the same guide |
| Limits need iDRAC Enterprise or Datacenter in the server, and OpenManage Enterprise Advanced | read from Dell, in the KB article |
| A limit on eight servers took 49 seconds, and 288 seconds by hand | read in a test paid for by Dell, summarised ([Principled Technologies](https://www.principledtechnologies.com/Dell/OpenManage-Power-Manager-1122.pdf)) |
| A rack with 12,000 W. Servers that can draw 900 W and mostly draw 500 | illustrative |

**Added up:** 12,000 / 900 = 13 servers, and 300 W are over. 12,000 / 600 = 20 servers.

## The picture

This is software, and its pictures are screens.

- **A rack with its lowest, highest and mean power:** [Dell's article](https://www.dell.com/en-us/infohub/articles/server-power-consumption-reporting-and-management), [figure 5](https://i.dell.com/assetlink/img/global/f01e4cad-b1cc-4304-ac7d-71e0bc0fb5b8-v1-dl12v9oc-original.png).

The address comes from Dell's page; the picture was not looked at. Pair the curve, the limit and the list of servers. Show it live from Dell (skill, step 8). Do not copy it.

## The map

A rack on the left, with its servers as bars. **Every bar has a thin line at the height of its limit, and is filled up to what it draws.** On the right the bars lie on top of each other in **one tall glass with the fuse as its rim**. Above the glass hang the rules as cards, and **the lowest card is the one that touches the bar**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `promise`. **Ledger:** the 12,000 W of the rack: drawn, promised and not drawn, not promised. The total is 12,000 on every step.

| Step | What happens | Drawn / promised / free |
|---|---|---|
| 1 | Thirteen servers, planned with 900 W each | 6,500 / 5,200 / 300 |
| 2 | All get a limit of 600 W, and seven more move in | 10,000 / 2,000 / 0 |
| 3 | End of the month. Ten servers want 900 W and get 600. The fuse does not notice | 11,000 / 1,000 / 0 |
| 4 | A new rule gives those ten 750 W and the other ten 450. The old rule is still there, so the ten stay at 600 | 10,500 / 0 / 1,500 |
| 5 | The old rule is removed | 12,000 / 0 / 0 |

Step 2 makes the claim. Step 3 is the cost: 3,000 W were wanted and not given, and the closing of the books takes longer. Step 4 is the trap.

## Components, builds and tour

- **Categories:** limits for one and for many, rules with a timetable, heat, emergency brake, history of a year, idle servers, uninterruptible supplies and socket strips, licences, servers of other makers.
- **Builds:** A rented cage with a fixed fuse and a waiting list for a larger one. A hall with half its racks empty, where the limits only slow things down.
- **Signature step:** `promise-less-fit-more`
- **Question:** A server falls under a rule with 750 W and one with 600. How much may it draw? A: 600. B: 675. C: 750. Answer: A.

## Tests that only this twin has

- The three figures add to 12,000 on every step.
- No server draws more than its lowest limit.
- The sum of all limits never passes the fuse, unless the reader is warned.
- Adding a rule never raises what a server may draw.

## Open questions

- What a server does in the second before its limit takes hold. The fuse sees that second. The build needs a source for it.
- What happens when the management server is down. The limits probably stay in the servers, and that was not read.
- Whether the rules read in the guide for version 1.0 still hold in 3.3. The newer guides are on a site that refused to answer.
