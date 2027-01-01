# iDRAC remote syslog: keeps a second diary in another house, and never notices when nobody there is writing

- **Twin:** `DellIDRACRemoteSyslog` · **Family:** management · **Status:** proposed
- **Nearest twin:** `DellIDRAC` names it as one of several ways to report. The spec for `DellIDRACVideoCapture` keeps the last film before a crash in the server itself. The spec for `DellOpenManageServiceNow` turns a message into a ticket. This one is about what is left when the server itself is gone.

## The idea

A server keeps a diary. A fan failed, a drive was pulled, somebody signed in at three in the morning. If one wants to know what happened, one reads it. Only, the diary is in the server. If the server burns, the diary burns. If somebody has broken in and knows what they are doing, they tear out the page. So the management chip can send each line, as it writes it, to another machine far away, which only collects. That copy can't be reached from the server. It is a very good habit, and it has two gaps. First, it sends only what has been ticked, kind by kind, and a fresh system has the wrong ticks or none. Second, it calls the line across the street and doesn't wait for an answer. If nobody is at the window over there, it doesn't notice. It goes on calling. Everybody believes that there are two diaries, and for the hours that matter there is one.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| iDRAC can send its messages to up to three collecting servers, by default over UDP to port 514 | read at a maker of log software, summarised ([NXLog on Dell iDRAC](https://docs.nxlog.com/integrations/misc/dell-idrac.html)). It tested with iDRAC7 |
| It needs the iDRAC Enterprise licence | read on the same page, and in Dell's forum |
| Only kinds of message for which "Remote System Log" is ticked are sent | read from Dell's moderator in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/poweredge-hardware-general/if-idrac-not-sending-logs-to-syslog-server-on-port-514/68ad11bdd07569061da078ab)) |
| In that thread somebody believed it was on and found that nothing arrived. The advice was to check the port, the ticks, the licence and the firewall | read in the same thread |
| That UDP sends without waiting for an answer, so that a lost line isn't noticed | from memory. It is how the protocol works |
| 500 lines in a day, evenly spread, 20 of them critical, and a collector that is down for six hours | illustrative |

**Added up:** 500 lines in 24 hours. Six hours are a quarter of them, 125. If only what is critical is ticked, 20 go out and 480 stay at home.

## The picture

No address of a picture was seen. Use a drawing of two houses on either side of a street. Do not copy anything.

## The map

Two houses stand on either side of a street. **In the left one somebody sits at a window and writes a diary, line by line.** **After each line they look at a board with ticks, and if there is one for this kind, they call the line across the street.** **In the right house somebody sits at the window opposite and writes it down.** There is no answer, and none is expected. Then the light on the right goes out. **On the left they go on calling, in the same voice, and the words fall on the street.** In the left house somebody climbs in at the back, tears pages out of the book and puts it back tidily. **On the right a book lies on the table in which the pages are still there, apart from a white gap where the light was out.** On the board with the ticks nearly all the boxes are empty. Two more houses stand behind the right one, and they too could listen. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `across-the-street`. **Ledger:** the 500 lines of one day: only in the server, with the collector, nowhere. The total is 500 on every step.

| Step | What happens | Only server / collector / nowhere | Lines left if the server burns now |
|---|---|---|---|
| 1 | Nothing is sent | 500 / 0 / 0 | 0 |
| 2 | It is switched on, and only what is critical is ticked | 480 / 20 / 0 | 20 |
| 3 | Everything is ticked | 0 / 500 / 0 | 500 |
| 4 | The collector is down for six hours | 125 / 375 / 0 | 375 |
| 5 | In the evening after that somebody clears the server's own diary | 0 / 375 / 125 | 375 |

Step 3 makes the claim: nothing in the server can destroy the second copy any more. Step 4 is the gap, and nothing about it can be seen on either side. Step 5 is when it is noticed. What the collector has can be read and used, and whoever broke in will have been busy in just those six hours, if they were clever.

## Components, builds and tour

- **Categories:** diary, window, board with ticks, call, street, second book, white gap, torn page.
- **Builds:** Off. On with few ticks. On with all, and two collectors.
- **Signature step:** `the-second-book-across-the-street`
- **Question:** An iDRAC sends its log by UDP to a collector, and the collector has been down since noon. What does the iDRAC do? A: it raises an alarm. B: it keeps the lines and sends them later. C: it goes on sending and notices nothing. Answer: C.

## Tests that only this twin has

- The three figures add to 500 on every step.
- A line without a tick never crosses the street.
- Clearing the server's diary never changes the collector's.
- With two collectors a gap appears only if both are out at the same time.

## Open questions

- Newer iDRACs are said to be able to send over a secured connection that does wait for an answer. If so, step 4 would be noticed, and the build must say which way it uses. It wasn't read.
- Which ticks does a new server come with? The thread suggests that they are missing. It should be looked up for iDRAC9 and iDRAC10.
- Does the collector notice by itself when a server has gone quiet? Good ones can, and that would be the cheapest cure for step 4.
