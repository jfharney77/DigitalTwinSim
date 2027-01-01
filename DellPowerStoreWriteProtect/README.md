# DellPowerStoreWriteProtect

A twin of PowerStore Write Protect Mode. Its one idea: **A storage array that refuses every write, from every server, when its last space is gone: everything can still be read, and deleting helps only hours later, once the deleted space has been collected.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerStoreWriteProtect.md`](../product_specs/DellPowerStoreWriteProtect.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerStoreWriteProtect        # backend :8406, frontend :5579
```

Trace endpoint: `GET /api/full` (8 steps, the last 6 of them the act, `full`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-last-write-stops-them-all` (`#tour/the-last-write-stops-them-all`); the beat before it, `eighth-alert`, carries the question.

## The act

What fills the 100 TB, in TB. The rows add to the last column on every step.

| Step | Label | Data | Deleted, not yet collected | Free | The whole appliance |
|---|---|---|---|---|---|
| 2 | As full as Dell advises | 85 | 0 | 15 | 100 |
| 3 | The eighth alert | 99 | 0 | 1 | 100 |
| 4 | The last space is gone | 100 | 0 | 0 | 100 |
| 5 | An old volume is deleted, and nothing opens | 95 | 5 | 0 | 100 |
| 6 | Collected, hours later | 95 | 0 | 5 | 100 |
| 7 | Two more, one at a time | 85 | 0 | 15 | 100 |

Under the map the reader sets "Used at the start" (4 choices) and "One server wants to store" (6 choices) and "Then you delete" (6 choices). The page looks up one of 144 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "When an appliance reaches its full capacity, it enters a condition that is known as Write Protect Mode (WPM)." All volumes become read-only, and any write fails. Snapshots and replication may stop as well. [Dell, PowerStore Alerts: Full System Capacity Alerts](https://www.dell.com/support/kbdoc/en-pr/000193645/powerstore-alerts-full-system-capacity-alerts), read 2027-01-01.
- "To get out of WPM condition, the appliance must reclaim at minimum 16 GB of space." Then the volumes can be written to again, and one should go on until the appliance is at 85%. [Dell, PowerStore Alerts: Full System Capacity Alerts](https://www.dell.com/support/kbdoc/en-pr/000193645/powerstore-alerts-full-system-capacity-alerts), read 2027-01-01.
- The space of a deleted volume shows quickly on the screen, but collecting it runs in the background: "It is recommended to wait several hours". [Dell, PowerStore Alerts: Full System Capacity Alerts](https://www.dell.com/support/kbdoc/en-pr/000193645/powerstore-alerts-full-system-capacity-alerts), read 2027-01-01.
- Adding drives is the way out that Dell recommends. If volumes or snapshots are deleted, then one at a time, with all input and output stopped first. A volume helps only by the data that it shares with no other. [Dell, PowerStore Alerts: Full System Capacity Alerts](https://www.dell.com/support/kbdoc/en-pr/000193645/powerstore-alerts-full-system-capacity-alerts), read 2027-01-01.
- "Reclaiming space by deleting snapshots or volumes initially requires additional space for System Data." If the space for system data has run out too, nothing should be deleted. Add drives, or call Dell. [Dell, PowerStore Alerts: Full System Capacity Alerts](https://www.dell.com/support/kbdoc/en-pr/000193645/powerstore-alerts-full-system-capacity-alerts), read 2027-01-01.
- Alerts come at 70, 80 and 90 percent and then at each percent from 95 to 99. "Maintain less than 85% utilization rate per appliance." [Dell, PowerStore Alerts: Capacity Utilization](https://www.dell.com/support/kbdoc/en-pr/000123351/powerstore-alerts-capacity-utilization), read 2027-01-01.

**Worked out from those**

- 85 TB used of 100 leaves 15 TB free. A volume of 5 TB is more than 300 times the 16 GB that are needed to get out. To be back at 85% from a full 100, three such volumes have to go.

**Chosen for this example**

- An appliance that holds exactly 100 TB, 25 servers with one volume each, one server that stores far more than the rest, and old volumes of 5 TB that share no data with others. The two customers on the use-case page are made up.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step was added: two more old volumes go, and the appliance is back at 85%. The spec worked this out but didn't show it, and Dell asks for it.
- The spec speaks of a hundred servers. The map shows 25, one square each, so that the one that fills the appliance can be seen among them.
- Dell's articles speak of one appliance and don't say what the others in a cluster do. The twin shows a single appliance and leaves the question open.
- How long collecting takes isn't given beyond "several hours". The twin says hours and no number.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the three figures add to the whole appliance
- at no free space no volume takes a write
- reading works at every level
- deleting frees nothing until it is collected
- writing begins again at 16 gigabytes
- the alerts change nothing by themselves
- the panel says still nobody right after deleting

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
