# DellSmartFabricServices

A twin of SmartFabric Services. Its one idea: **Switches that find each other and make over 99% of a rack's settings by themselves, by Dell's claim: in return only a short list of commands works, and leaving the mode deletes everything they set.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellSmartFabricServices.md`](../product_specs/DellSmartFabricServices.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellSmartFabricServices        # backend :8312, frontend :5485
```

Trace endpoint: `GET /api/fabric` (8 steps, the last 6 of them the act, `fabric`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nothing-typed-today` (`#tour/nothing-typed-today`); the beat before it, `by-themselves`, carries the question.

## The act

The settings of the rack, in settings. The rows add to the last column on every step.

| Step | Label | Made by the switches | Typed by a person | Wanted, but not possible | Settings the rack needs |
|---|---|---|---|---|---|
| 2 | Set up by hand | 0 | 500 | 0 | 500 |
| 3 | The same rack sets itself up | 495 | 5 | 0 | 500 |
| 4 | A server is replaced, and nobody types | 495 | 5 | 0 | 500 |
| 5 | An old device wants something else | 490 | 5 | 5 | 500 |
| 6 | Back to ordinary mode | 0 | 500 | 0 | 500 |
| 7 | A small switch of its own | 490 | 10 | 0 | 500 |

Under the map the reader sets "Who makes the settings" (3 choices) and "Settings nobody has foreseen" (5 choices) and "Racks" (4 choices). The page looks up one of 60 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The switches need "a single configuration step per switch", and more than 99% of the steps for a rack are done without a person. This is Dell's claim for racks of VxRail servers. [Dell SmartFabric Services for VxRail, solution brief](https://www.delltechnologies.com/asset/en-ye/products/converged-infrastructure/briefs-summaries/dell_emc_solution_brief_smartfabric_for_vxrail.pdf), read 2026-12-30.
- A command on each switch turns the mode on, and the switch restarts. After that "the CLI is restricted to global switch management features and monitoring". The CLI is what one types into. [SmartFabric Services User Guide 10.5.5, Enable SFS using CLI](https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/sfs-solution_ug-10-5-5/enable-sfs-using-cli?guid=guid-65ca3ea4-257f-444e-a2df-ad09998bad00&lang=en-us), read 2026-12-30.
- The commands that still work are on a list: names, clocks, users, logs, storage zones, looking things up and a few more. [SmartFabric Services User Guide 10.5.5, Supported OS10 CLI commands in SmartFabric mode](https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/sfs-solution_ug-10-5-5/supported-os10-cli-commands-in-smartfabric-mode?guid=guid-ca73a685-a755-4df5-a022-1b2c7c6b4b48&lang=en-us), read 2026-12-30.
- "By default, SFS discovers and onboards the VxRail server automatically." Dell's PowerStore storage is recognised too, and other servers are entered by hand, once. [SmartFabric Services User Guide 10.5.5, Dynamic server onboarding](https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/sfs-solution_ug-10-5-5/dynamic-server-onboarding?guid=guid-a9069ec6-84a9-4bf9-98df-aca063900a26&lang=en-us), read 2026-12-30.
- To "delete the existing switch configuration and go back to Full Switch mode", one command is typed on each switch, which then restarts. [SmartFabric Services User Guide, March 2021](https://dl.dell.com/topicspdf/sfs-solutions-ug_en-us.pdf), read 2026-12-30.
- The networks that ports and servers use can be changed at any time on the switches' own web page. Restoring a backup wipes what is there and puts the saved state back. [SmartFabric Services User Guide, March 2021](https://dl.dell.com/topicspdf/sfs-solutions-ug_en-us.pdf), read 2026-12-30.
- It starts with two switches in one rack and can grow. An older form for a single rack can't grow, and it can't be set up any more after version 10.5.0.5. [SmartFabric Services User Guide 10.5.5, Overview](https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/sfs-solution_ug-10-5-5/sfs-overview?guid=guid-8de811c6-eedb-43f6-9965-3bc365152215&lang=en-us), read 2026-12-30.
- One fabric has at most 20 switches and 8 racks. Before a move to VxRail 8, or to 7.0.450 or later, the switches and VxRail have to be uncoupled in some cases. [Dell Info Hub, Networking support and interoperability matrix](https://www.dell.com/en-us/infohub/articles/networking-support-and-interoperability-matrix), read 2026-12-30.

**Worked out from those**

- 99% of 500 settings are 495, and 5 are left for a person. If 5 of the 495 don't suit an old device, 490 + 5 + 5 = 500.

**Chosen for this example**

- 500 settings for a rack, 5 that an old device needs otherwise, and that none of the 5 is on Dell's list or its web page.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec had no page for its claim that going back restarts the switch and deletes its settings. Dell's guide of March 2021 says so. The guide for 10.5.5 has no page on it that could be found.
- There is a sixth step, in which the old device gets a small switch of its own. It is the way out that the spec only names, and the answer to its question.
- The tour's question is about the replaced server, because it has to stand right before the signature step.
- The servers here are VxRail machines, because those are the ones the guide says are recognised without anybody's help.
- The keyboard isn't the only way in. The switches have a web page for what Dell has foreseen, and the twin says so.
- Whether the product is still being developed was not settled. Nothing read gives an end date, and Dell's table of versions lists it with switch software 10.6.1.2.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every step accounts for 500 settings
- the counts of the act
- the switches make 99 of 100
- replacing a server needs no typing
- an unforeseen setting cannot be made while the mode is on
- after the lever nothing the switches made is left
- a small switch costs five and the lever five hundred

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
