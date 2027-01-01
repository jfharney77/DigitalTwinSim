# DellLifecycleController

A twin of Lifecycle Controller. Its one idea: **The program on a PowerEdge board that gives a replaced card its predecessor's settings at the next start, and by default its predecessor's firmware too, even when the new card came with a newer version.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellLifecycleController.md`](../product_specs/DellLifecycleController.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellLifecycleController        # backend :8214, frontend :5387
```

Trace endpoint: `GET /api/swap` (7 steps, the last 5 of them the act, `swap`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-new-one-turns-old` (`#tour/the-new-one-turns-old`); the beat before it, `a-new-card`, carries the question.

## The act

Who set the 40 settings last, in . The rows add to the last column on every step.

| Step | Label | As somebody chose them | As they left the factory | Waiting for a person | Settings on the two parts |
|---|---|---|---|---|---|
| 2 | Everything as it was set | 40 | 0 | 0 | 40 |
| 3 | The network card dies, a new one goes in | 16 | 24 | 0 | 40 |
| 4 | One restart, and the new card is the old one | 40 | 0 | 0 | 40 |
| 5 | The RAID controller is replaced | 36 | 0 | 4 | 40 |
| 6 | A person does the last four | 40 | 0 | 0 | 40 |

Under the map the reader sets "Firmware of the old part" (3 choices) and "Settings of the old part" (3 choices) and "What is replaced" (4 choices). The page looks up one of 36 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- After a part is replaced, the next restart gives the new one the firmware or the settings of the old one, or both. It needs a license. [Dell Lifecycle Controller user's guide, Part replacement configuration](https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/part-replacement-configuration?guid=guid-ee3f9926-4a02-4bc3-8f88-8942462ad2ee&lang=en-us), read 2026-12-29.
- Three choices for the firmware: off, only upwards, or the same as the old part. "Match firmware of replaced part is the default setting." [Dell Lifecycle Controller user's guide, Updates to replaced parts](https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/applying-firmware-and-configuration-updates-to-replaced-parts?guid=guid-05311261-e7fd-4792-870d-a7591cfda549&lang=en-us), read 2026-12-29.
- Three choices for the settings: off, always, or only if the firmware matches. "Apply always is the default setting." [Dell Lifecycle Controller user's guide, Updates to replaced parts](https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/applying-firmware-and-configuration-updates-to-replaced-parts?guid=guid-05311261-e7fd-4792-870d-a7591cfda549&lang=en-us), read 2026-12-29.
- It works by itself only if the server takes stock at every start. Otherwise somebody has to press F10 after the swap. Old and new have to be recognized as the same part. [Dell Lifecycle Controller user's guide, Updates to replaced parts](https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/applying-firmware-and-configuration-updates-to-replaced-parts?guid=guid-05311261-e7fd-4792-870d-a7591cfda549&lang=en-us), read 2026-12-29.
- On a RAID controller it leaves out "resetting configuration, recreating VDs, setting controller key, or changing controller mode". A VD is a volume made of several disks. [Dell Lifecycle Controller user's guide, Part replacement configuration](https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/part-replacement-configuration?guid=guid-ee3f9926-4a02-4bc3-8f88-8942462ad2ee&lang=en-us), read 2026-12-29.
- It covers network cards, Fibre Channel cards, RAID controllers of the series 9 and 10, SAS controllers and the mainboard. A power supply only gets its firmware. The guide is for iDRAC9. [Dell Lifecycle Controller user's guide, Supported devices](https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/supported-devices?guid=guid-f3515181-6a02-424e-bba5-0ea946495a32&lang=en-us), read 2026-12-29.
- For servers with iDRAC10 the licensing guide lists Part Replacement in all three licenses: Core, Enterprise and Datacenter. [Dell OpenManage licensing guide](https://www.delltechnologies.com/asset/en-my/products/unified-workspace/briefs-summaries/openmanage-licensing-guide.pdf), read 2026-12-29.
- Dell's list of log messages has a group of its own for part replacement, and a kind of alert for firmware "upgrades and downgrades". The wording of the messages was not read. [Dell event and error message guide, 2024](https://www.dell.com/support/manuals/en-qa/enterprise-solution-resources/eemi_automated_2024/swusoftware-change-event-messages), read 2026-12-29.

**Read elsewhere**

- A replacement part can arrive with newer or older firmware than the one it replaces. NetApp's instructions for swapping a mainboard cover both cases. [NetApp Knowledge Base, firmware after a mainboard replacement](https://kb.netapp.com/on-prem/ontap/OHW/OHW-KBs/Is_the_SP_firmware_auto_update_after_Motherboard_replacement), read 2026-12-30.

**Worked out from those**

- 24 + 16 = 40 settings. The machine restores 24 and 12, which is 36, and leaves 4 to a person.

**Chosen for this example**

- How many settings each part has, the version numbers, and the story. That the firmware is dealt with before the settings are compared is the twin's reading of the options.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec says that the newer firmware is thrown away without a word. Dell's message guide has a group of log messages for part replacement and an alert for firmware upgrades and downgrades. So the twin says that nobody is asked and no lamp shows it, and that it stands in the server's own log.
- Two of the spec's questions are partly settled. For iDRAC10 the licensing guide lists the feature in every license. Which iDRAC9 licenses have it could not be made out from the table.
- Whether RAID controllers of the series 11 to 13 are covered is still open. The list that was read ends at 10.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- forty settings on every step
- the specs numbers
- the newer firmware is lost at the restart
- only upwards never goes down
- matching settings with the firmware option off leaves factory values
- without stock taking nothing happens by itself
- the four things about the disks are never done by the machine
- one pair of options keeps the new version and the settings

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
