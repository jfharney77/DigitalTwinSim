# DellTelecomAutomationSuite

A twin of Telecom Infrastructure Automation Suite. Its one idea: **A program that keeps ten thousand servers as the plan says and doesn't ask why one is different: a repair made at night is undone in the morning unless the plan is changed too.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellTelecomAutomationSuite.md`](../product_specs/DellTelecomAutomationSuite.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellTelecomAutomationSuite        # backend :8373, frontend :5546
```

Trace endpoint: `GET /api/plan` (8 steps, the last 6 of them the act, `plan`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `mend-the-plan` (`#tour/mend-the-plan`); the beat before it, `put-back-again`, carries the question.

## The act

Where the 10,000 servers stand, in servers. The rows add to the last column on every step.

| Step | Label | As planned, and working | Different from the plan | As planned, and down | Every server in the network |
|---|---|---|---|---|---|
| 2 | Thirty-nine have been changed by hand | 9,961 | 39 | 0 | 10,000 |
| 3 | A mast goes dark in the night | 9,960 | 39 | 1 | 10,000 |
| 4 | Somebody mends it on the spot | 9,960 | 40 | 0 | 10,000 |
| 5 | The round puts all forty back | 9,999 | 0 | 1 | 10,000 |
| 6 | The value is changed in the plan | 10,000 | 0 | 0 | 10,000 |
| 7 | The other way: report and put nothing back | 9,988 | 12 | 0 | 10,000 |

Under the map the reader sets "The repair is made" (2 choices) and "A server that differs is" (2 choices) and "Masts that failed" (4 choices). The page looks up one of 16 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Joined with Argo CD, a free program that watches a stored plan, the suite "can automate the detection and remediation of configuration drift". Drift means that a server no longer is as the plan says. [ACG Research on the Dell Telecom Infrastructure Automation Suite, published by Dell](https://delltechnologies.com/asset/en-au/solutions/service-provider-solutions/industry-market/dtias-acg-research-paper.pdf), read 2026-12-30.
- The suite sets up servers, systems and cloud software from descriptions of what is wanted. They are written in the open format TOSCA. [Dell Telecom Infrastructure Automation Suite, solution brief](https://delltechnologies.com/asset/zh-hk/solutions/service-provider-solutions/briefs-summaries/dtias-solution-brief.pdf), read 2026-12-30.
- It holds a golden configuration, which is a copy of how things should be, and shows what differs from it. [Dell blog, What do automation and martial arts have in common?](https://www.dell.com/en-us/blog/what-do-automation-and-martial-arts-have-in-common), read 2026-12-30.
- The older Bare Metal Orchestrator "automatically detects and re-mediates server configuration drift", for up to 75,000 servers, also from HPE and Supermicro. [Dell Bare Metal Orchestrator, solution brief](https://www.delltechnologies.com/asset/en-ie/solutions/service-provider-solutions/briefs-summaries/bare-metal-orchestrator-solution-brief.pdf), read 2026-12-30.
- The newest edition seen is 2.4, from November 2025. [Dell Telecom Infrastructure Automation Suite 2.4, Software Development Kit Guide](https://www.dell.com/en-us/infohub/articles/dell-telecom-infrastructure-automation-suite-2-4-software-development-kit-guide), read 2026-12-30.

**Read elsewhere**

- Out of the box Argo CD only reports a change made by hand: such changes "will not trigger automated sync". Putting them back is a switch called self-heal. [Argo CD documentation, Automated Sync Policy](https://argo-cd.readthedocs.io/en/latest/user-guide/auto_sync/), read 2026-12-30.
- "Think of this as BMO evolving into the automation suite," a Dell manager said. BMO is the Bare Metal Orchestrator. [SDxCentral, Dell adds telecom automation for CSPs](https://www.sdxcentral.com/articles/interview/dell-adds-telecom-automation-for-csps-bolsters-red-hat-blocks/2024/02/), read 2026-12-30.

**Worked out from those**

- 40 of 10,000 servers are 0.4%. To look at each of the 10,000 by hand, at 5 minutes a server, takes 833 hours.

**Chosen for this example**

- The 10,000 masts, the 39 servers changed by hand, the mast in the valley, its waiting time of 2 and 5 seconds, the round once a month and the two networks on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec wasn't certain that today's suite puts a server back by itself. A paper that Dell publishes says that it can when it is joined with Argo CD. Argo CD's own pages say that this is a switch, and off at first. The twin says both.
- A sixth step was added, in which the program only reports. It shows the price of the other choice: repairs last, and so does everything else that was changed by hand.
- The program goes round once a month in this story. If it looks all the time, a repair by hand lasts moments and not until the morning.
- That the suite grew out of the Bare Metal Orchestrator is no longer inferred. A Dell manager said so.
- Open: whether one server can be left out for a while, which would suit the night shift. No page that was read says so.
- Open: whether the suite is still sold under this name. Dell's pages about it now lead to general pages. No page that was read gives an end of sale.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every server is counted once on every step
- the numbers of the story
- after a round no server differs and no repair is left
- mending again after the round only lasts until the next
- a changed plan reaches all and the next round leaves it alone
- only plan and putting back together leave everything right
- the share and the hours that are quoted

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
