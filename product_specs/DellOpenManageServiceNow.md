# OpenManage Integration with ServiceNow: keeps one fault from living in three lists that don't agree

- **Twin:** [`DellOpenManageServiceNow/`](../DellOpenManageServiceNow/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec for `DellAIOpsIncidentManagement` folds many messages into few. `DellCloudIQ` finds out that something is wrong, and `DellSecureConnectGateway` tells Dell. Here the fault is known and counted once. The question is whether everybody who writes it down says the same about it.

## The idea

A disk in a server is failing. The console of the server people knows it and shows a red line. The help desk of the firm works from tickets, and if nobody has typed one in, there is no failing disk there. Dell has a case, because somebody rang, and a new disk is on its way. These are three lists about one disk, and each is kept by other people. After a week they no longer agree. The disk has been changed, the red line is gone, the ticket still says urgent and somebody goes looking for it. Or the ticket was closed, and the disk is still in there. This program ties the lists together. An alert writes its ticket itself, is marked as seen, and brings Dell's case along. It doesn't repair anything. It saves people from repairing the wrong thing.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| It creates tickets by itself for critical and warning alerts from OpenManage Enterprise and ties them to the right server in the firm's list | read from Dell, summarised ([user's guide 2.3.0](https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/Overview-of-Dell-OpenManage-Integration-with-ServiceNow?guid=guid-b69943a0-ba9c-4ef1-903b-4c8e0c823c97&lang=en-us), June 2026) |
| Since version 1.2 an alert is marked as seen once its ticket exists, and the ticket gets a note about it | read from Dell, summarised ([list of versions](https://www.dell.com/support/kbdoc/000177827)) |
| Open cases at Dell are fetched too, by way of Dell's gateway, and each is followed as a ticket until it is solved | read from the same list |
| The alerts are fetched at intervals or when somebody asks for them | read from the same guide |
| A critical alert gets the urgency "1-High" and a warning "2-Medium", unless somebody sets it otherwise | read from Dell, summarised ([page on tickets](https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/incident-creation?guid=guid-2d312b27-5ed5-439c-a784-ede00f29955e&lang=en-us)) |
| A rule can tie secondary alerts to a main one | read from Dell, summarised ([page on the rule](https://www.dell.com/support/manuals/en-bd/openmanage-integration-servicenow/snow_ug_2.3.0/enable-or-disable-alert-correlation-rule?guid=guid-6303103b-af44-49c0-b3d5-187a5e790b14&lang=en-us)) |
| Whether a ticket that a person closes also changes something in the console | not found. The twin assumes that it doesn't |
| 40 faults, 12 of them with a case at Dell | illustrative |

**Added up:** of 40 faults 22 were typed in by hand, and 18 were not. Of the 22 there are 10 that still say the same as the console, and 12 that don't. 10 + 12 + 18 = 40. With the connection all 40 have a ticket. The 12 with a case at Dell agree only when the cases are fetched as well.

## The picture

The product is a program inside another firm's website, and its pictures are lists. No picture address was seen. Use a drawing of three lists side by side, and say that it is drawn. Do not copy anything.

## The map

In the middle a server with one failing disk. **Around it three boards on three walls: the console, the help desk, Dell. On each hangs a card for the same disk, and each card has a word on it.** Without the program a person walks from board to board with a pencil. **With it there are threads from card to card, and when one word changes, the others follow at the next beat of a clock.** One thread is missing, from the help desk back to the console, and it is dotted. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `agree`. **Ledger:** the 40 faults of a month: all lists agree, they disagree, the help desk has none. The total is 40 on every step.

| Step | What happens | Agree / disagree / no ticket |
|---|---|---|
| 1 | No connection. Tickets are typed in when somebody thinks of it | 10 / 12 / 18 |
| 2 | The console is connected, and Dell's cases aren't | 28 / 12 / 0 |
| 3 | The cases are fetched as well | 40 / 0 / 0 |
| 4 | Somebody closes 4 tickets because nobody has complained lately. The parts are still broken | 36 / 4 / 0 |
| 5 | The password for the connection has run out, and 9 of the 40 come up after that | 31 / 0 / 9 |

Step 3 makes the claim. Step 4 shows its edge, since a person can still untie what the program has tied. Step 5 is the cost. By then everybody trusts the list, nobody types in anything by hand any more, and an empty list looks like a good week.

## Components, builds and tour

- **Categories:** console, alert, connection, ticket, urgency, the firm's list of servers, case at Dell, gateway, rule, password.
- **Builds:** A bank with 2,000 servers and a help desk that never sees them. A firm with six servers and one administrator, who has all three lists in their head.
- **Signature step:** `three-boards-one-word`
- **Question:** The help desk's list has been empty for a week. What is the first thing to check? A: whether the servers are new. B: whether the connection still works. C: nothing, it is good news. Answer: B.

## Tests that only this twin has

- The three figures add to 40 on every step.
- With a working connection no critical alert or warning is without a ticket.
- A repaired part never makes a ticket appear.
- When the connection fails, no new fault counts as agreed.

## Open questions

- Is a ticket closed by itself when the fault is over, and does closing it reach the console? The pages read don't say. The twin hangs on this.
- How often are alerts fetched? The interval wasn't found.
- Does anything warn when the connection has failed?
