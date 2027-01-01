# Wyse Management Suite: lets six voices speak about every setting, and the last one wins

- **Twin:** [`DellWyseManagementSuite/`](../DellWyseManagementSuite/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellThinClient` shows one device that holds nothing of yours. This one is about a thousand of them, and about the question why number 412 does not do what was ordered for all.

## The idea

A thin client has almost nothing of its own, so everything about it is a setting that comes from somewhere: when the screen locks, which server it calls, whether a USB stick works. This program hands them out. You say something once for the whole company. The call centre needs it otherwise, so its group says something else. The screen at the reception gets an exception, and so does the head of sales, on whatever device they sit. In all there are six layers, and where two of them differ, the one nearest to the person wins. That is practical every day but one. When security makes a new rule at the top, it reaches all those who have never said anything about it. The others are silent about being different.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Six layers, in this order: company, device group, exception for a device, user group, exception for a user, what the person has set | read from Dell, summarised ([guide 5.0, groups](https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/managing-groups-and-configurations?guid=guid-56a49989-0cf4-4a3f-b092-20c12fac174a&lang=en-us)) |
| "The lowest-level policy takes precedence" | read in the same guide |
| A dot beside a setting shows that it overrides one from above | read in the same guide |
| A change can also go out in waves, to some devices of a group first | read from Dell, summarised ([guide 5.0, waves](https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/what-happens-when-devices-receive-wave-configurations-and-group-configurations?guid=guid-e14974b1-eac6-4d1f-a6ed-0fa276649fce&lang=en-us)) |
| Devices ask for their settings by themselves | read in the same guide, in passing. How often was not found |
| 1,000 devices, and all times for the lock | illustrative |

**Added up:** 696 + 300 + 4 = 1,000. In the last step ten people sit at seven devices of the company layer and three of the call centre: 689 + 297 + 14.

## The picture

This is software. Dell's guide has pictures of the screen, and their addresses were not seen. The twin draws its own. Pair nothing with it. If a screen is found, show it live from Dell (skill, step 8). Do not copy it.

## The map

Six sheets of glass lie on top of each other over a field of 1,000 small screens. **Each sheet is clear where it says nothing and coloured where it does.** Seen from below, from the screen, **the nearest coloured sheet is the only one you see**. The top sheet belongs to the company, the lowest to the person. A dot marks each place where a sheet hides another one. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `last-word`. **Ledger:** 1,000 devices by the layer that decides when their screen locks: company, group, exception. The total is 1,000 on every step.

| Step | What happens | Company / group / exception |
|---|---|---|
| 1 | The company says ten minutes | 1,000 / 0 / 0 |
| 2 | The call centre with 300 devices says two | 700 / 300 / 0 |
| 3 | Four screens at receptions are never to lock | 696 / 300 / 4 |
| 4 | Security lowers the company's figure to five. It reaches 696 devices. For 304 nothing changes, and four of them still never lock | 696 / 300 / 4 |
| 5 | Ten managers have an exception of their own that says thirty minutes, and it goes with them to the device they use | 689 / 297 / 14 |

Step 4 makes the claim: the order went to all and arrived at 696. Step 5 is the cost at its worst, because the exceptions now walk about.

## Components, builds and tour

- **Categories:** layers, groups under groups, exceptions, users, waves, firmware, asking for settings, own server or Dell's cloud, what a person may change, a list of what differs.
- **Builds:** A bank with 200 branches and one rule book. A school with one room of thin clients, for which one layer is enough.
- **Signature step:** `nearest-voice-wins`
- **Question:** The company sets the lock to five minutes. A device has an exception with none. What happens? A: it locks after five. B: it never locks. C: the program reports a conflict and waits. Answer: B.

## Tests that only this twin has

- The three figures add to 1,000 on every step.
- A change at the top never changes a device that has a voice nearer to it.
- Taking an exception away lets the layer above speak again, with its value of today.
- For every device the page can name the layer that decided.

## Open questions

- Whether some settings can be nailed down at the top, so that nobody below may differ. The pages read do not say so, and it would change the moral.
- How often a device asks. Until then an order is on its way and has not arrived.
- Whether a report lists all exceptions to one setting. With it step 4 has a remedy.
