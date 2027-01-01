# OpenManage Enterprise Integration for VMware vCenter: updates a whole cluster and stops no machine, if there is one server's worth of room to spare

- **Twin:** [`DellOpenManageVMware/`](../DellOpenManageVMware/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellOpenManageEnterprise` finds the servers with old firmware and waits for a window in which they may restart. `DellPowerSwitchS5448F` reloads one of two switches while the other carries all. Here there is no window, and the load moves out of the way eight times.

## The idea

New firmware needs a restart, and a restart stops everything on the server. With virtual machines there is a way around it. They can move to a neighbour while they run. This program asks VMware to empty one server, updates it, restarts it, lets the machines come back, and takes the next. At the end all are new, and nobody has noticed. It works by borrowing. While one server is away the others carry its load. With eight servers each takes on a seventh more. If they are 70% full that is fine. If they are 90% full there is nowhere to go, the first server never gets empty, and nothing is updated at all. The room to spare is what you pay for quiet Tuesdays.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It updates the servers of a cluster one at a time, and VMware's DRS moves the machines away before each | read from Dell, summarised ([KB 000176981](https://www.dell.com/support/kbdoc/en-au/000176981/openmanage-integration-for-vmware-vcenter), changed on 15 June 2026) |
| Up to 15 clusters can be done side by side | read from the same page |
| It is for clusters that VMware's own Lifecycle Manager does not look after. For those it can deliver the firmware instead | read from the same page |
| Version 1.10 is the newest named. It needs a licence for each server | read from the same page |
| A customer who allowed several at once saw one go ahead and the others wait. Dell's people call that expected | read in Dell's forum, summarised ([discussion](https://www.dell.com/community/en/conversations/dell-openmanage-enterprise/update-firmware-of-multiple-esxi-hosts-at-once-with-omevv/692f01b3cf96c94fe42b495a)) |
| A server cannot be emptied if the others "lack the necessary unreserved memory" | read from Broadcom, summarised ([KB 434779](https://knowledge.broadcom.com/external/article/434779/esxi-host-maintenance-mode-fails-due-to.html)) |
| Eight servers, 70% full, an hour for each | illustrative |

**Added up:** eight times 70% is 560%, and on seven servers 80% each. At 87.5% the seven are exactly full. At 90% they would need 103%.

## The picture

This is a page inside VMware's own program, and its pictures are screens. No address of one was seen. Pair the list of servers, the column that says which are up to date and the button that starts. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Eight servers side by side as **glasses, each filled to 70%**. One is lifted out. **Its content flows into the other seven, and their level rises.** Above every glass a mark, old or new. A dashed line shows the brim, and a second one, at 87.5%, the level above which none can be lifted. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `rolling`. **Ledger:** the eight servers: up to date, away for the update, still old. The total is 8 on every step. Beside it: how full the working ones are.

| Step | What happens | New / away / old | Fullness |
|---|---|---|---|
| 1 | All are old | 0 / 0 / 8 | 70% |
| 2 | The first is emptied and restarted. No machine stops | 0 / 1 / 7 | 80% |
| 3 | Four hours later | 4 / 1 / 3 | 80% |
| 4 | All are done, after eight hours | 8 / 0 / 0 | 70% |
| 5 | A year later the cluster is 90% full. The first server cannot be emptied, and the job stops | 0 / 0 / 8 | 90% |

Steps 2 to 4 make the claim. Step 5 is the cost that was put off. And there is a small one in step 2: if a second server fails in those hours, six have to carry 93%.

## Components, builds and tour

- **Categories:** the program and where it sits, moving running machines, maintenance mode, firmware lists, order and time, clusters side by side, storage inside the servers, early warning of a failing server.
- **Builds:** A city with four clusters of eight, which updates them in one night. A shop with two servers, where each has to be less than half full for this to work.
- **Signature step:** `one-glass-at-a-time`
- **Question:** Four servers are 80% full. Can they be updated in this way without stopping anything? A: yes. B: no. C: only at night. Answer: B.

## Tests that only this twin has

- Servers add to 8 on every step.
- Never is more than one away from the same cluster.
- The highest fullness that works is (n - 1) / n, worked out and not typed in.
- The number of running machines is the same before, during and after.

## Open questions

- VMware's own Lifecycle Manager does much the same, and for many it is the standard. The page has to say plainly when Dell's way is used.
- How long one server really takes. With much memory the restart alone can last many minutes, and moving the machines takes longer than that.
- Clusters that keep their data inside the servers have more to do, because the data needs a second copy too. The twin leaves that out and says so.
