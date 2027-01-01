# DellWyseManagementSuite

A twin of Wyse Management Suite. Its one idea: **Settings for a thousand thin clients spoken in six layers, from the whole company to one person: where two layers differ the nearest one wins, and an old exception wins over a new rule.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellWyseManagementSuite.md`](../product_specs/DellWyseManagementSuite.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellWyseManagementSuite        # backend :8282, frontend :5455
```

Trace endpoint: `GET /api/last-word` (7 steps, the last 5 of them the act, `last-word`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `nearest-voice-wins` (`#tour/nearest-voice-wins`); the beat before it, `the-exceptions`, carries the question.

## The act

Who decides when a screen locks, in devices. The rows add to the last column on every step.

| Step | Label | The company | A device's group | An exception | All devices |
|---|---|---|---|---|---|
| 2 | The company says ten minutes | 1,000 | 0 | 0 | 1,000 |
| 3 | The call center wants two | 700 | 300 | 0 | 1,000 |
| 4 | Four screens that must never lock | 696 | 300 | 4 | 1,000 |
| 5 | The company changes its rule | 696 | 300 | 4 | 1,000 |
| 6 | Exceptions that walk about | 689 | 297 | 14 | 1,000 |

Under the map the reader sets "Devices in a group with its own rule" (4 choices) and "Devices with an exception" (4 choices) and "People with an exception" (3 choices). The page looks up one of 48 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Six layers, in this order: "Global level policy", "Device Group level policy", "Device exceptions", "User Group level policy", "User exceptions", "User personalization". [Wyse Management Suite 5.0 Administrator's Guide, Managing groups and configurations](https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/managing-groups-and-configurations?guid=guid-56a49989-0cf4-4a3f-b092-20c12fac174a&lang=en-us), read 2026-12-30.
- Where layers differ, "the lowest-level policy takes precedence". [Wyse Management Suite 5.0 Administrator's Guide, Managing groups and configurations](https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/managing-groups-and-configurations?guid=guid-56a49989-0cf4-4a3f-b092-20c12fac174a&lang=en-us), read 2026-12-30.
- A dot beside a setting "indicates that the policy is an override to a higher-level policy". An exception is made on the page of one device and holds for that device only. [Wyse Management Suite 5.0 Administrator's Guide, Managing groups and configurations](https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/managing-groups-and-configurations?guid=guid-56a49989-0cf4-4a3f-b092-20c12fac174a&lang=en-us), read 2026-12-30.
- A change can go out in waves, first to some groups and then to more. The devices of a group are notified. Those that already have the change are skipped. [Wyse Management Suite 5.0 Administrator's Guide, wave and group configurations](https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/what-happens-when-devices-receive-wave-configurations-and-group-configurations?guid=guid-e14974b1-eac6-4d1f-a6ed-0fa276649fce&lang=en-us), read 2026-12-30.
- A scheduled job named "Delete All Device Configuration Policies" removes the exceptions of all devices in the chosen groups. It works on ThinOS 9 and 10, among others, and not on older kinds of device. [Wyse Management Suite 5.0 Administrator's Guide, Option to remove devices exceptions in bulk](https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/option-to-remove-devices-exceptions-in-bulk?guid=guid-70c3f5c8-9d2f-46e4-a474-9d52ec219cb9&lang=en-us), read 2026-12-30.
- Reports can be made on jobs, devices, groups, events, alerts and policies. The page names no report on exceptions. [Wyse Management Suite 5.0 Administrator's Guide, Generate reports](https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/generate-reports?guid=guid-40f290f7-9730-458a-a21b-2f85c1166a04&lang=en-us), read 2026-12-30.

**Worked out from those**

- 1,000 devices less 300 in the call center less 4 at the receptions leave 696 that hear the company. Ten managers sit at 7 of these and at 3 of the call center: 689 + 297 + 14 = 1,000.
- A setting that belongs to a person and not to a device goes with that person to whichever device they sign in on.

**Chosen for this example**

- 1,000 thin clients, the sizes of the groups, and all times for the screen lock.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether a setting can be nailed down at the top. The guide's pages on groups and on the company's own policy name no such lock, and the twin says it was not found.
- The spec asked for a remedy for old exceptions. Dell's guide has a job that removes all exceptions of the devices in chosen groups at once, so the twin names it with its price: it takes the good ones too. It is about devices, and nothing was found that does the same for people.
- How often a device asks for its settings was not found. The guide says that devices are notified of a change, so the twin counts a change as arrived.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- a thousand devices on every step
- the lowest layer that speaks decides
- a new rule at the top never changes a device with a nearer voice
- taking an exception away lets the layer above speak again
- every device has one layer that decided

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
