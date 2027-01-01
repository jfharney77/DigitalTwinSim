# DellManagementPortal

A twin of Dell Management Portal. Its one idea: **Every PC gets a BIOS password of its own that nobody has to know: one leaked password opens one PC and not a hundred, and the passwords stay in the PCs even when the list that knows them is gone.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellManagementPortal.md`](../product_specs/DellManagementPortal.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellManagementPortal        # backend :8332, frontend :5505
```

Trace endpoint: `GET /api/list` (8 steps, the last 6 of them the act, `list`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-leak-one-pc` (`#tour/one-leak-one-pc`); the beat before it, `all-in-the-list`, carries the question.

## The act

Where each PC's password is known, in PCs. The rows add to the last column on every step.

| Step | Label | Own password, in the list | The old password that all share | Own password, not in the list | No password | All the PCs, sold ones included |
|---|---|---|---|---|---|---|
| 2 | The old way: one password, shared | 0 | 100 | 0 | 900 | 1,000 |
| 3 | The rule goes out | 900 | 100 | 0 | 0 | 1,000 |
| 4 | The old password is taken away | 1,000 | 0 | 0 | 0 | 1,000 |
| 5 | One password gets out | 1,000 | 0 | 0 | 0 | 1,000 |
| 6 | Fifty PCs are sold | 950 | 0 | 50 | 0 | 1,000 |
| 7 | The subscription ends | 0 | 0 | 1,000 | 0 | 1,000 |

Under the map the reader sets "PCs with the old common password" (4 choices) and "The old password" (2 choices) and "The subscription" (4 choices). The page looks up one of 32 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The portal lists every managed Dell PC with its user, service tag and model. It shows the "current and previous" BIOS password of each, hidden until someone asks. It also puts Dell's programs into Intune at one click. [Dell Management Portal brochure](https://delltechnologies.com/asset/en-ie/solutions/business-solutions/educational-training/dell-management-portal-brochure.pdf), read 2026-12-30.
- Whoever uses the portal needs Intune administrator rights. [Dell Management Portal technical paper, August 2024](https://www.delltechnologies.com/asset/da-dk/solutions/business-solutions/technical-support/dell-management-portal-technical-paper.pdf), read 2026-12-30.
- Each PC gets "a strong and unique per-device BIOS password that is automatically rotated every time it's used". [Dell Command | Endpoint Configure for Microsoft Intune, white paper](https://www.delltechnologies.com/asset/da-dk/solutions/business-solutions/industry-market/dell-command-endpoint-configure-for-microsoft-intune-white-paper.pdf), read 2026-12-30.
- A small Dell program must be on each PC first, and an administrator has to install it. [Dell Command | Endpoint Configure for Microsoft Intune, support article](https://www.dell.com/support/kbdoc/en-us/000214308/dell-command-endpoint-configure-for-microsoft-intune), read 2026-12-30.
- For a lost BIOS password Dell asks for proof of ownership, PC by PC. "If recovery isn't possible, motherboard replacement may be needed." [Dell BIOS Password Help: What to Do If You're Locked Out](https://www.dell.com/support/kbdoc/en-us/000140298), read 2026-12-30.
- Dell's program Command | Configure can clear a BIOS password, so nobody has to sit at the keyboard of each PC while it starts. "It is not possible to clear the password without knowing the existing password." [Dell Command | Configure 4.2, User's Guide](https://dl.dell.com/topicspdf/command-configure-v42_users-guide_en-us.pdf), read 2026-12-31.

**Read elsewhere**

- "Intune generates a unique device password for each device", and stores it. A PC that already has a BIOS password from elsewhere can't be managed this way. [Microsoft Learn, BIOS configuration in Intune](https://learn.microsoft.com/nb-no/mem/intune/configuration/bios-configuration), read 2026-12-30.
- "Unenrolling the device from Intune doesn't remove the BIOS password." An administrator can still read it through a programming interface from Microsoft. [Microsoft Learn, BIOS configuration in Intune](https://learn.microsoft.com/nb-no/mem/intune/configuration/bios-configuration), read 2026-12-30.
- "If the Intune subscription for your tenant ends, then there's no way to read or retrieve BIOS passwords. In this situation, your only option is to contact your OEM." Microsoft advises keeping a copy outside Intune. [Microsoft Learn, BIOS configuration in Intune](https://learn.microsoft.com/nb-no/mem/intune/configuration/bios-configuration), read 2026-12-30.
- One right lets a person read a single PC's password, called Read Bios Password. Reading all of them at once takes a full Intune administrator. [Microsoft Learn, BIOS configuration in Intune](https://learn.microsoft.com/nb-no/mem/intune/configuration/bios-configuration), read 2026-12-30.
- An answer in Microsoft's forum names Dell's module for PowerShell scripts, which has a command for clearing a known password. [Microsoft Q&A, How to clear known BIOS password (Dell)](https://learn.microsoft.com/en-us/answers/questions/1374199/how-to-clear-known-bios-password-%28dell%29), read 2026-12-31.

**Worked out from those**

- 900 PCs without a password and 100 with the old one are 1,000. One leaked password opened 100 PCs before and opens one afterwards, a thousandth of the fleet.

**Chosen for this example**

- The company with 1,000 PCs, the 100 with a common password, the 50 that are sold, the dates, and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step was added, in which one password gets out, because that is what the idea promises. It is the signature step.
- The question on the tour is about that leak. The spec's question, what becomes of the passwords when the subscription ends, is answered in the last step and in the tour's last stop.
- Dell's article on lost BIOS passwords answers the spec's open question: Dell asks for proof of ownership, and may have to replace the main board.
- Whether sold PCs stay visible in the portal was not found. The twin says that Microsoft's interface can still read them and leaves the portal open.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- a thousand pcs on every step
- the steps say what the spec says
- one leak opens a hundred and then one
- the rule never changes a pc that has a password
- removing a pc never removes its password and clearing first does
- the end of the list changes no pc
- nobody is locked out with a copy or after clearing

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
