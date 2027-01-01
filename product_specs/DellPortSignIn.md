# PowerSwitch 802.1X: asks each device who it is before it may say anything else, and waits 90 seconds for printers that can't answer

- **Twin:** [`DellPortSignIn/`](../DellPortSignIn/README.md) · **Family:** network · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellPortSecurity` looks at a badge that anybody can copy. `DellSafeID` lets a person sign in to a computer. Here a device signs in to the network, and the interesting ones are those that can't.

## The idea

On an ordinary network a socket in the wall is open for everybody. This rule turns it round. When a cable is plugged in, the switch lets nothing through and asks a question. A company laptop has a small program for it, answers with a certificate, and a server in the cellar says yes. All that takes a second or two. Then there is the printer. It doesn't know the question. Nor does the camera, the door lock or the coffee machine. It stays silent, and the switch doesn't know whether it is stupid or slow. So it waits. On one of Dell's office switches it is 90 seconds, and only then does it look at the badge, the address of the device, and ask the server whether this one is on the list. So every morning the printer is dead for a minute and a half, and somebody calls the help desk. One can make the time shorter. But then a laptop that is slow in starting is taken for a printer. And the best question is of no use if the server that knows the answers is down.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A device on such a port can't send or receive until it has proved who it is. The switch passes its answer on to a RADIUS server | read from Dell, summarised ([article how10775](https://www.dell.com/support/article/how10775)) |
| If the first RADIUS server doesn't answer, a second is asked, if one has been set | read in the same article |
| On an N3048P it took about 90 seconds until the switch fell back to the device's address. A timer of 90 seconds was behind it, which the normal list of settings doesn't show | read in [Dell's forum](https://www.dell.com/community/en/conversations/networking-general/n3048p-decrease-mab-failover-timeout-after-dot1x/647f975ef4ccf8a8dea52878), summarised |
| Set to 10 seconds, it worked after 10 | read in the same place |
| On that model there was no working way to let people in while the server was unreachable. A newer software for other models has one | read in [another thread](https://www.dell.com/community/Networking-General/N3048P-Missing-the-radius-fallback-vlan-option/td-p/8194012/highlight/true), summarised |
| Falling back to the address doesn't seem to exist on OS10 | said by one of Dell's helpers [in the forum](https://dell.com/community/en/conversations/networking-general/dell-emc-networking-os10-enterprise-configuring-mac-authentication-dot1x/65818784dac47011b36c68d6) |
| 100 devices: 70 laptops, 25 printers and cameras, 5 strangers. 8 laptops start slowly | illustrative |

**Added up:** After two seconds 70 of 100 are in. After 90 it is 95, and the five strangers are kept apart. With a timer of 10 seconds the 25 wait 80 seconds less, and 8 laptops are taken for something they aren't.

## The picture

No address of a picture was seen. Use a drawing of a doorman with a question mark, in front of a laptop and a printer. Do not copy anything.

## The map

A corridor with sockets runs along the bottom, and on them sit laptops, printers and a camera. **At each socket stands a barrier, and it is down.** Beside it is a speech bubble with a question. **The laptops hold up a card at once. The printer looks straight ahead.** From the switch a line goes down into the cellar to a server with a list. **Above every silent device an hourglass runs for 90 seconds, and when it is empty the doorman bends down and reads the badge.** On the right a slider makes the hourglass smaller. **A laptop that is still yawning then loses its turn.** The server in the cellar has a plug, and the visitor can pull it. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `who-is-there`. **Ledger:** 100 devices: let in, still waiting, kept apart. The total is 100 on every step.

| Step | What happens | Let in / waiting / kept apart | Seconds since they were plugged in |
|---|---|---|---|
| 1 | Everything is plugged in, and the switch asks | 0 / 100 / 0 | 0 |
| 2 | The laptops have answered | 70 / 30 / 0 | 2 |
| 3 | The switch gives up and reads the addresses | 95 / 0 / 5 | 90 |
| 4 | Another morning, with 10 seconds and 8 slow laptops | 87 / 0 / 13 | 10 |
| 5 | Another morning, and the server in the cellar is down | 0 / 0 / 100 | 90 |

Step 3 makes the claim: devices that can't speak get in as well, and strangers don't. Step 5 is the cost. A rule that asks one server about everybody makes that server the most important machine in the house.

## Components, builds and tour

- **Categories:** barrier, question, certificate, RADIUS server, timer, address as a last resort, network for guests, second server.
- **Builds:** An office switch of the N series with 90 seconds. The same with 10. Two RADIUS servers instead of one.
- **Signature step:** `the-printer-says-nothing`
- **Question:** Why does the printer need a minute and a half to reach the network each morning? A: its cable is bad. B: the switch is waiting for an answer that the printer can't give. C: it is warming up. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- Before a device has been let in, none of its traffic passes.
- A silent device never gets in before the timer has run out.
- With a second server that answers, step 5 looks like step 3.

## Open questions

- The 90 seconds are from one user with an N3048P, an older model. What do the N3200 series and SONiC use?
- What happens to devices that are already in when the server goes down? They probably stay until they have to prove themselves again. That wasn't read.
- Does a slow laptop get in later, when its program has started? If so, step 4 is only a delay.
