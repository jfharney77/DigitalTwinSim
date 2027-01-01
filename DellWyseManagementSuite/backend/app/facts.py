"""What the Wyse Management Suite twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's six layers, from the farthest from the person to the nearest.
LAYERS = ("company", "device-group", "device-exception", "user-group", "user-exception", "personal")

#: Illustrative: a firm with a thousand thin clients, and what each voice says about the screen lock (minutes, None for never).
DEVICES = 1000
CALL_CENTRE = 300
RECEPTIONS = 4
MANAGERS = 10
COMPANY_MIN, COMPANY_NEW_MIN, CALL_CENTRE_MIN, MANAGER_MIN = 10, 5, 2, 30

_GROUPS = ("Wyse Management Suite 5.0 Administrator's Guide, Managing groups and configurations",
           "https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/managing-groups-and-configurations?guid=guid-56a49989-0cf4-4a3f-b092-20c12fac174a&lang=en-us")
_WAVES = ("Wyse Management Suite 5.0 Administrator's Guide, wave and group configurations",
          "https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/what-happens-when-devices-receive-wave-configurations-and-group-configurations?guid=guid-e14974b1-eac6-4d1f-a6ed-0fa276649fce&lang=en-us")
_BULK = ("Wyse Management Suite 5.0 Administrator's Guide, Option to remove devices exceptions in bulk",
         "https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/option-to-remove-devices-exceptions-in-bulk?guid=guid-70c3f5c8-9d2f-46e4-a474-9d52ec219cb9&lang=en-us")
_REPORTS = ("Wyse Management Suite 5.0 Administrator's Guide, Generate reports",
            "https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/generate-reports?guid=guid-40f290f7-9730-458a-a21b-2f85c1166a04&lang=en-us")

FACTS = [
    from_dell("Six layers, in this order: \"Global level policy\", \"Device Group level policy\", \"Device exceptions\", \"User Group level policy\", \"User exceptions\", \"User "
              "personalization\".", *_GROUPS, "2026-12-30"),
    from_dell("Where layers differ, \"the lowest-level policy takes precedence\".", *_GROUPS, "2026-12-30"),
    from_dell("A dot beside a setting \"indicates that the policy is an override to a higher-level policy\". An exception is made on the page of one device and holds for that device only.",
              *_GROUPS, "2026-12-30"),
    from_dell("A change can go out in waves, first to some groups and then to more. The devices of a group are notified. Those that already have the change are skipped.", *_WAVES, "2026-12-30"),
    from_dell("A scheduled job named \"Delete All Device Configuration Policies\" removes the exceptions of all devices in the chosen groups. It works on ThinOS 9 and 10, among others, and "
              "not on older kinds of device.", *_BULK, "2026-12-30"),
    from_dell("Reports can be made on jobs, devices, groups, events, alerts and policies. The page names no report on exceptions.", *_REPORTS, "2026-12-30"),
    worked_out("1,000 devices less 300 in the call center less 4 at the receptions leave 696 that hear the company. Ten managers sit at 7 of these and at 3 of the call center: "
               "689 + 297 + 14 = 1,000."),
    worked_out("A setting that belongs to a person and not to a device goes with that person to whichever device they sign in on."),
    illustrative("1,000 thin clients, the sizes of the groups, and all times for the screen lock."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellWyseManagementSuite.md, and why.
CHANGES = [
    "The spec asked whether a setting can be nailed down at the top. The guide's pages on groups and on the company's own policy name no such lock, and the twin says it was not found.",
    "The spec asked for a remedy for old exceptions. Dell's guide has a job that removes all exceptions of the devices in chosen groups at once, so the twin names it with its price: it "
    "takes the good ones too. It is about devices, and nothing was found that does the same for people.",
    "How often a device asks for its settings was not found. The guide says that devices are notified of a change, so the twin counts a change as arrived.",
]
