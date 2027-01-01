# DellClientDeviceManager

A twin of Dell Client Device Manager. Its one idea: **A program that shows most PCs only updates older than fourteen days, while a small group takes each at once: a bad one breaks six PCs and not a hundred, and an urgent repair waits just as long.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellClientDeviceManager.md`](../product_specs/DellClientDeviceManager.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellClientDeviceManager        # backend :8338, frontend :5511
```

Trace endpoint: `GET /api/rings` (7 steps, the last 5 of them the act, `rings`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `six-and-not-a-hundred-and-twenty` (`#tour/six-and-not-a-hundred-and-twenty`); the beat before it, `the-old-way`, carries the question.

## The act

Where the 1,000 PCs stand, in PCs. The rows add to the last column on every step.

| Step | Label | With the update, and well | Broken by the update | Without the update | All PCs of the company |
|---|---|---|---|---|---|
| 2 | Everybody at once, and it is faulty | 880 | 120 | 0 | 1,000 |
| 3 | Fifty go first | 44 | 6 | 950 | 1,000 |
| 4 | IT blocks it for everybody | 44 | 0 | 956 | 1,000 |
| 5 | A corrected one gets through | 1,000 | 0 | 0 | 1,000 |
| 6 | An urgent repair waits as well | 50 | 0 | 950 | 1,000 |

Under the map the reader sets "PCs that go first" (5 choices) and "Days the others wait" (5 choices) and "What comes out" (3 choices). The page looks up one of 75 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- One program takes over the work of Dell Command Update and Dell Trusted Device. It is downloaded from Dell's support page and runs on Dell's business PCs with Intel or AMD chips, not yet with Qualcomm chips. [Dell, What is Dell Client Device Manager](https://www.dell.com/support/kbdoc/en-in/000256137/dell-client-device-manager), read 2026-12-30.
- A rule for the PCs reads "Show Updates Older Than [X] Days" and takes 0 to 45. Another switches rings on. Security, critical, recommended and optional updates can each be included or left out. The list doesn't say that the days can differ by kind. [Dell, Reference for Dell Client Device Manager Group Policy Objects](https://www.dell.com/support/kbdoc/en-bd/000302110/reference-for-dell-client-device-managers-group-policy-objects-and-admx-configurations), read 2026-12-30.
- A blocked update is skipped when a PC looks for updates and when it installs them, and that is written to a log. [Dell Client Device Manager User's Guide, Locally blocking specific software updates](https://www.dell.com/support/manuals/en-us/dell-client-device-manager/dell_client-device-manager-v1_0_ug/locally-blocking-specific-software-updates-in-dcdm?guid=guid-16644c1e-8c25-4ffb-9009-2297594374c8&lang=en-us), read 2026-12-30.
- The guide's driver restore puts drivers on a newly installed Windows. It is not described as a way back to an older driver. [Dell Client Device Manager User's Guide, Advanced Driver Restore](https://www.dell.com/support/manuals/en-us/dell-client-device-manager/dell_client-device-manager-v1_0_ug/advanced-driver-restore-for-windows-reinstallation?guid=guid-3a42a0ac-56db-4480-a1f3-4ba9c1724547&lang=en-us), read 2026-12-30.
- "Fast/Slow ring settings", and updates pause while a Teams, Zoom or Avaya call is running. [Dell Client Device Manager brochure](https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/educational-training/dell-client-device-manager-brochure.pdf), read 2026-12-30.

**Read elsewhere**

- Microsoft's own example for Windows updates has three rings that wait 0, 5 and 10 days. [Microsoft Learn, Use Group Policy to configure Windows Update for Business](https://learn.microsoft.com/en-us/windows/deployment/update/waas-wufb-group-policy), read 2026-12-31.

**Worked out from those**

- 12% of 1,000 PCs are 120, and 12% of 50 are 6. Waiting costs 950 PCs times 14 days, which is 13,300 days on which a PC lacks an update that exists.

**Chosen for this example**

- The two rings here wait 0 and 14 days. Dell's pages name a fast and a slow ring and don't say how many days either has.
- The company of 1,000 PCs, the first group of 50, the 14 days, the fault that hits 12%, and the call on the second day.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- After IT blocks the update the spec counted all 1,000 PCs as without it. Dell's guide says a blocked update is skipped, not removed, so the 44 healthy PCs of the first group keep it and only the six are repaired by hand.
- The spec thought of the guide's driver restore for bringing the six back. That function is for a newly installed Windows, so the twin says IT does it by hand.
- Whether a security repair can skip the waiting days is still open. Dell's list has one number of days and doesn't mention an exception, and the twin says so.
- The large group is drawn with five PCs to a square, because 950 squares would be too small to see.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- every pc is counted on every step
- the same fault breaks 120 or 6
- nobody in the large group gets an update that is too young
- a blocked update never arrives even when its days are over
- no waiting is the old way
- blocking takes the update off no pc
- the urgent repair waits and the price is 13300 days

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
