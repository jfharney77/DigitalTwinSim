# DellWakeOnLAN

A twin of Dell Wake-on-LAN. Its one idea: **A call over the network that starts a sleeping PC at two in the morning: the network chip has to stay a little awake to hear it, and the setting that saves the most power puts that to sleep too.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellWakeOnLAN.md`](../product_specs/DellWakeOnLAN.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellWakeOnLAN        # backend :8419, frontend :5592
```

Trace endpoint: `GET /api/two-in-the-morning` (7 steps, the last 5 of them the act, `two-in-the-morning`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `told-to-listen-and-deaf` (`#tour/told-to-listen-and-deaf`); the beat before it, `off-is-not-off`, carries the question.

## The act

The 500 computers, in computers. The rows add to the last column on every step.

| Step | Label | Awake | Called and deaf | Never called | All computers |
|---|---|---|---|---|---|
| 2 | Told to listen, and deaf | 0 | 300 | 200 | 500 |
| 3 | Deep sleep is switched off | 300 | 0 | 200 | 500 |
| 4 | The call goes to both networks | 500 | 0 | 0 | 500 |
| 5 | 100 are replaced, and nobody thinks of it | 400 | 100 | 0 | 500 |
| 6 | Over the weekend, 40 plugs are pulled | 360 | 140 | 0 | 500 |

Under the map the reader sets "Deep sleep is on" (4 choices) and "The call goes to" (2 choices) and "And on 40 computers of the second network" (4 choices). The page looks up one of 32 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- A computer can be woken from sleep, from hibernation or when it has been shut down, depending on the model. "WOL does not work when the computer is running on battery. This is by design." WOL is short for Wake-on-LAN, and the BIOS is the small program that starts a computer before Windows. [Dell article 000129137, what is Wake-on-LAN: troubleshooting guide and best practices](https://www.dell.com/support/kbdoc/en-us/000129137/wake-on-lan-wol-troubleshooting-best-practices), read 2027-01-01.
- "Deep Sleep must be deactivated in the BIOS if the option is present." Windows's fast startup has to be switched off too. The article was last changed on September 15, 2026. [Dell article 000129137, what is Wake-on-LAN: troubleshooting guide and best practices](https://www.dell.com/support/kbdoc/en-us/000129137/wake-on-lan-wol-troubleshooting-best-practices), read 2027-01-01.
- "Confirm that the link light remains on when the computer is powered off." That is the light at the network socket. [Dell article 000129137, what is Wake-on-LAN: troubleshooting guide and best practices](https://www.dell.com/support/kbdoc/en-us/000129137/wake-on-lan-wol-troubleshooting-best-practices), read 2027-01-01.
- The number in the call has to be that of the computer's wired network port. If a call to one address doesn't arrive, Dell advises sending it to the whole network. [Dell article 000129137, what is Wake-on-LAN: troubleshooting guide and best practices](https://www.dell.com/support/kbdoc/en-us/000129137/wake-on-lan-wol-troubleshooting-best-practices), read 2027-01-01.
- On a list of OptiPlex desktops, the 3040, 5050 and 7050 among them, deep sleep is "Enabled by Default", and with it they don't wake from being off. Dell's remedy is to switch it off. [Dell article 000146067, newer Dell systems will not wake on LAN with Deep Sleep Control set](https://www.dell.com/support/article/us/en/04/sln307243/newer-dell-system-models-will-not-wake-on-lan-with-deep-sleep-control-set-to-s5-in-the-windows?lang=en), read 2027-01-01.
- On the Precision 3650 deep sleep is off as delivered, and so is waking by network. [Dell Precision 3650 Tower, service manual](https://dl.dell.com/topicspdf/precision-3650-workstation_Owners-Manual_en-us.pdf), read 2027-01-01.
- The old WD15 dock woke a computer only from sleep until a newer version, A04. The DA200 adapter never could do more. The TB16 can from all three states, and the WD19 with some Dell computers. [Dell article 000144618, Wake-on-LAN with USB Type-C docks](https://www.dell.com/support/kbdoc/en-us/000144618/no-wake-on-lan-with-usb-type-c-dock?lang=en), read 2027-01-01.
- The opposite happens too. Some docks woke a laptop from hibernation although waking was switched off in the BIOS and in Windows. A third setting was to blame. [Dell article 000210472, dock wakes up laptop from hibernate](https://www.dell.com/support/kbdoc/en-us/000210472/dock-wakes-up-laptop-from-hibernate-even-with-bios-wake-on-lan-and-operating-system-wake-up-on-magic-packet-disabled), read 2026-12-30.

**Worked out from those**

- Five things have to be right at once: mains power, the setting for waking, no deep sleep, no fast startup, and a call that gets there. If each is right on 95% of the computers, independently, 77% wake. Of 500 that leaves 113 dark.

**Chosen for this example**

- 500 desktops, 300 in one network and 200 in another, 100 replaced by others on which deep sleep is on, and 40 pulled out of the wall. That a call to everybody passes the door between the two networks once somebody has allowed it is part of the story too, and so are the two customers.
- The map shows the light at the network socket as dark whenever deep sleep is on or the power is gone. Dell's article says to check the light and that deep sleep can switch the network port off. The step from one to the other is the twin's.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked how deep sleep stands as delivered. It differs. Dell lists OptiPlex desktops on which it is on, while the Precision 3650's manual says off. So the 100 replacements in step 4 are computers on which it is on, and the twin doesn't say that new ones in general are.
- No page was found for the Dell Pro desktops of today. The part of the manual that could be read doesn't reach the BIOS settings.
- What deep sleep saves is still not known. One of Dell's energy sheets has figures with and without waking, but its table couldn't be read reliably, so the twin gives none.
- Whether a BIOS warns when both settings are on was not found. The twin says that both can be on and doesn't say what the menu shows.
- The 40 unplugged computers stand in the second network, and the 100 replaced ones in the first, so that the reader can tell them apart on the map.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- all computers are the total on every step
- the figures of the story
- with deep sleep on no call wakes anything
- without mains power nobody hears
- a dark light always means a deaf computer
- the lights the evening before say who could hear
- every computer is counted once
- five things that are nearly always right

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
