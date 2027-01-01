# DellOpenManageVMware

A twin of OpenManage Integration for vCenter. Its one idea: **A cluster of eight servers updated one at a time while the virtual machines move out of the way: nobody notices, as long as the other seven have room for the eighth one's work.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellOpenManageVMware.md`](../product_specs/DellOpenManageVMware.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellOpenManageVMware        # backend :8259, frontend :5432
```

Trace endpoint: `GET /api/rolling` (8 steps, the last 5 of them the act, `rolling`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-glass-at-a-time` (`#tour/one-glass-at-a-time`); the beat before it, `before-it-starts`, carries the question.

## The act

The eight servers, in servers. The rows add to the last column on every step.

| Step | Label | Up to date | Away for the update | Still old | In the cluster |
|---|---|---|---|---|---|
| 3 | All eight are old | 0 | 0 | 8 | 8 |
| 4 | The first server is emptied | 0 | 1 | 7 | 8 |
| 5 | Four hours later | 4 | 1 | 3 | 8 |
| 6 | All eight are new | 8 | 0 | 0 | 8 |
| 7 | A year later there is no room | 0 | 0 | 8 | 8 |

Under the map the reader sets "Servers in the cluster" (7 choices) and "How full each server is" (9 choices). The page looks up one of 63 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The program "can update every server in an entire VM Ware cluster sequentially". VMware's DRS keeps the virtual machines running meanwhile. Up to 15 clusters can be done side by side. [Dell KB 000176981, OpenManage Integration for VMware vCenter](https://www.dell.com/support/kbdoc/en-au/000176981/openmanage-integration-for-vmware-vcenter), read 2026-12-30.
- It is for clusters that VMware's own Lifecycle Manager does not look after. For those that it does, the program hands Dell's firmware to VMware instead. [Dell KB 000176981, OpenManage Integration for VMware vCenter](https://www.dell.com/support/kbdoc/en-au/000176981/openmanage-integration-for-vmware-vcenter), read 2026-12-28.
- Version 1.10 is the newest named. It takes PowerEdge servers from the 14th generation on, vSphere 8.0 or later, and an Advanced+ licence for each server. [Dell KB 000176981, OpenManage Integration for VMware vCenter](https://www.dell.com/support/kbdoc/en-au/000176981/openmanage-integration-for-vmware-vcenter), read 2026-12-30.
- A customer who started several servers at once saw one go ahead and the others wait. Dell's answer: "this is expected behavior". [Dell Community, updating several ESXi hosts at once with OMEVV](https://www.dell.com/community/en/conversations/dell-openmanage-enterprise/update-firmware-of-multiple-esxi-hosts-at-once-with-omevv/692f01b3cf96c94fe42b495a), read 2026-12-30.

**Read elsewhere**

- A server cannot be emptied when the others have too little unreserved memory for its virtual machines. One way out that VMware names is to add a server first. [Broadcom KB 434779, a host cannot enter maintenance mode](https://knowledge.broadcom.com/external/article/434779/esxi-host-maintenance-mode-fails-due-to.html), read 2026-12-30.

**Worked out from those**

- With n equal servers the work of one fits on the others while each is at most (n - 1) / n full. For eight that is 87.5%, for four 75% and for two 50%. If a second of eight fails during an update, the other six carry 93%.

**Chosen for this example**

- Eight servers, 14 equal virtual machines on each where 20 would fill it, one hour for each server, and the two buyers. Real virtual machines differ in size, and a restart with much memory can take longer.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec draws glasses filled to 70%. The twin draws each server as 20 places for equal virtual machines, filled from the bottom, so that 70% is 14 machines and those that find no place can be counted.
- The tour's question is about the eight servers on the map: how full the other seven get. The spec's question, four servers at 80%, can be answered in the panel under the map, which shows four machines with nowhere to go.
- Clusters that keep their data on disks inside the servers need more steps, because the data needs a second copy as well. The twin leaves that out and says so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the servers add to eight and one is away at most
- no machine is ever lost
- no server holds more than it has places for
- the limit is worked out from the number of servers
- the panel agrees with the limit
- a second failure leaves six at 93 percent

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
