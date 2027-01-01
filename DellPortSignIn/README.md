# DellPortSignIn

A twin of PowerSwitch 802.1X. Its one idea: **A switch that asks each device who it is before it may say anything else: a printer that can't answer waits about 90 seconds and is then looked up by its address, and if the sign-in server is down nobody gets in.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPortSignIn.md`](../product_specs/DellPortSignIn.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPortSignIn        # backend :8402, frontend :5575
```

Trace endpoint: `GET /api/who-is-there` (7 steps, the last 5 of them the act, `who-is-there`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-printer-says-nothing` (`#tour/the-printer-says-nothing`); the beat before it, `dead-printer`, carries the question.

## The act

The 100 devices, in devices. The rows add to the last column on every step.

| Step | Label | Let in | Still waiting | Kept out | All devices plugged in |
|---|---|---|---|---|---|
| 2 | Everything is plugged in | 0 | 100 | 0 | 100 |
| 3 | The laptops answer | 62 | 38 | 0 | 100 |
| 4 | The switch gives up asking | 95 | 0 | 5 | 100 |
| 5 | A shorter wait, and eight laptops outside | 87 | 0 | 13 | 100 |
| 6 | The server in the cellar is down | 0 | 0 | 100 | 100 |

Under the map the reader sets "The switch waits for an answer" (5 choices) and "You look" (3 choices) and "The sign-in server" (3 choices). The page looks up one of 45 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- A device on such a socket is "disallowed from sending or receiving packets on the network until its identity can be verified." The switch carries the questions and answers between the device and a RADIUS server, the only kind of sign-in server that it works with here. [Dell how10775, 802.1X on Dell Networking switches](https://www.dell.com/support/article/how10775), read 2027-01-01.
- The ways to sign in that the article lists include EAP-TLS and PEAP with MS-CHAPv2. [Dell how10775, 802.1X on Dell Networking switches](https://www.dell.com/support/article/how10775), read 2027-01-01.
- If the first RADIUS server stops answering, the switch turns to a second one, if one has been set up. [Dell how10775, 802.1X on Dell Networking switches](https://www.dell.com/support/article/how10775), read 2027-01-01.
- On an N3048P the switch's log showed "MAB timer (90) seconds expired for client", and only then did the switch go by the device's address. The owner had measured about a minute and three quarters in all. The setting, guest-vlan-period, doesn't show in the ordinary list of settings. [Dell community, N3048P: decrease MAB failover timeout after dot1x](https://www.dell.com/community/en/conversations/networking-general/n3048p-decrease-mab-failover-timeout-after-dot1x/647f975ef4ccf8a8dea52878), read 2027-01-01.
- With the same setting at 10 seconds, devices that can't answer were let in by their address after about 10 seconds. [Dell community, N3048P: decrease MAB failover timeout after dot1x](https://www.dell.com/community/en/conversations/networking-general/n3048p-decrease-mab-failover-timeout-after-dot1x/647f975ef4ccf8a8dea52878), read 2027-01-01.
- On the N3048P, with software 6.5.4.18, there is no command that lets devices in while the server can't be reached. An N2048P had one. Dell's engineers said that it comes with software 6.6, which doesn't exist for the N3048P. [Dell community, N3048P: missing the RADIUS fallback VLAN option](https://www.dell.com/community/Networking-General/N3048P-Missing-the-radius-fallback-vlan-option/td-p/8194012/highlight/true), read 2027-01-01.
- On switches with OS10, going by the address "doesn't look to be listed or supported", a Dell moderator wrote. [Dell community, OS10: configuring MAC authentication and dot1x](https://dell.com/community/en/conversations/networking-general/dell-emc-networking-os10-enterprise-configuring-mac-authentication-dot1x/65818784dac47011b36c68d6), read 2027-01-01.
- Without any sign-in server a switch can also be told to let only known addresses speak on a socket. On SONiC this is called port security. [Dell 000218833, SONiC: How to configure port security](https://www.dell.com/support/kbdoc/en-ca/000218833/dell-networking-sonic-how-to-configure-port-security), read 2026-12-30.

**Read elsewhere**

- EAP-TLS works with certificates on the devices. PEAP with MS-CHAPv2 works with a user's password and is the easiest to set up. [Microsoft, Understanding 802.1X authentication](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2003/cc759077%28v=ws.10%29), read 2027-01-01.

**Worked out from those**

- After 2 seconds 62 of 100 devices are in, and after 40 seconds 70. After 90 seconds it is 95, and the 5 strangers are outside. With a wait of 10 seconds the silent ones get in 80 seconds sooner, and the 8 slow laptops are taken for silent ones: 87 in and 13 outside.

**Chosen for this example**

- The office with 70 laptops, 25 printers and cameras and 5 strangers, all plugged in at the same moment. That a laptop answers after 2 seconds, and that 8 of them need 40. The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The 8 slow laptops are there on every morning of the story and not only on the last but one, so that the same 100 devices are counted throughout. They answer after 40 seconds, an example. So 62 are in after 2 seconds and not 70.
- Whether a slow laptop is let in later, once its program runs, wasn't found on any page. The step with the short wait therefore counts at second 10 and says so.
- What happens to devices that are already in when the server stops wasn't found either. The step with the dead server is a morning on which everything is plugged in anew.
- No page gives the wait for the newer N3200 series or for SONiC. The 90 seconds are said to be from an N3048P.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- all 100 devices are counted on every step
- a silent device never gets in before the wait is over
- a stranger never gets in
- nothing passes a shut socket
- a second server makes the bad monday an ordinary one
- the wait has to be longer than the slowest laptop needs

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
