# iDRAC session limit: seats eight visitors, and keeps the chair for everybody who left without saying goodbye

- **Twin:** `DellIDRACSessionLimit` · **Family:** management · **Status:** proposed
- **Nearest twin:** The spec for `DellIDRACIPBlocking` shuts out an address after wrong passwords. The spec for `DellIDRACSharedPort` loses the way in together with the network. The spec for `DellIDRACLockdown` refuses changes. This one turns away somebody with the right password, at the right address, because of people who went home.

## The idea

The chip that looks after a server has a small website. One signs in, looks at the fans, and closes the tab. That was it, one would think. But the chip doesn't see a tab being closed. It sees only that nothing more comes, and that is how it looks as well when somebody is reading. So it keeps the place. It has eight of them, which is plenty, for who ever needs eight? A colleague who looked in this morning, and again at ten, and once more after lunch. A program that asks for the temperature every few minutes, signs in each time and never signs out. Then a server hangs in the evening, and the person on call types the right password and reads that the greatest number of visitors has been reached. There are none. There are eight empty chairs with coats on them. Each coat is taken away after half an hour, and for somebody whose server is down that is a long time.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A full iDRAC answers "RAC0218: The maximum number of user sessions is reached", over the web and over SSH | quoted in a public ticket of the Wikimedia foundation ([T204302](https://phabricator.wikimedia.org/T204302)) |
| The web server's settings show MaxNumberOfSessions=8 and a timeout of 1800, as the default of 30 minutes | read in Dell's forum, summarised ([thread on iDRAC7 and iDRAC9](https://www.dell.com/community/Systems-Management-General/IDRAC7-and-iDRAC9-Web-Interface-Timeout/td-p/7651419/highlight/true/page/2)) |
| Somebody who had forgotten to sign out several times was locked out. Dell's moderators advised closing the sessions, waiting, or restarting the iDRAC | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/rack-servers/r610-idrac6-max-sessions-reached/647fa17cf4ccf8a8de6baf07)) |
| `racadm getssninfo` lists the sessions and `racadm closessn` closes them. That takes an administrator | read in the same thread, and in an older one ([thread](https://www.dell.com/community/en/conversations/systems-management-general/killing-idrac-gui-sessions-from-cli/647f3b0af4ccf8a8de21fd5e)) |
| Restarting the iDRAC doesn't restart the server. The iDRAC is away for a while | read in the older thread |
| That closing a tab leaves the session open | inferred from the two threads |
| The visitors in the trace | illustrative |

**Added up:** 8 places. Every forgotten visit takes one for 30 minutes. A program that signs in every three minutes and never out fills all 8 in 24 minutes, and the first place isn't free again before minute 30.

## The picture

No address of a picture was seen. Use a drawing of a waiting room with eight chairs. Do not copy anything.

## The map

A small waiting room with eight chairs along the wall. **On the chair by the window somebody is sitting and reading.** **On five others there is a coat and nobody in it.** An attendant walks past the chairs with a watch. **Each coat has a tag with a time on it, and when half an hour has gone by, the attendant hangs it in the cupboard.** In the door there is a small figure that looks the same every time. It comes in, puts down a coat, reads the thermometer and goes, and three minutes later it comes again. **Outside stands a person with a pass in their hand and a smoking box behind them, and on the door it says "full".** At the back there is a bell-pull that empties the room in one go. It belongs to those who already have a pass and can get at it from another side. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `eight-chairs`. **Ledger:** the 8 places: somebody is there, kept for somebody who has gone, free. The total is 8 on every step.

| Step | What happens | There / gone but kept / free | The person on call |
|---|---|---|---|
| 1 | One administrator signs in | 1 / 0 / 7 | would get in |
| 2 | Three colleagues look in and close the tab | 1 / 3 / 4 | would get in |
| 3 | A program reads the temperature and never signs out | 0 / 8 / 0 | is turned away |
| 4 | The program is stopped, and half an hour goes by | 0 / 0 / 8 | would get in |
| 5 | They sign in, and the program has learned to sign out | 1 / 0 / 7 | is in |

Step 3 makes the claim: nobody is there and it is full. Waiting helps only if the program stops. Otherwise it takes each chair again as soon as it is free, and a person has to be quicker than a program. The cost of a shorter timeout is known to everybody who has read a long page and then had to sign in again. In the forum somebody asks for the opposite, and for good reasons.

## Components, builds and tour

- **Categories:** chair, visitor, coat, tag, attendant, program, door, bell-pull.
- **Builds:** People who sign out. People who close the tab. A program that never signs out. A timeout of five minutes.
- **Signature step:** `full-and-nobody-there`
- **Question:** An iDRAC reports that the greatest number of sessions has been reached, and nobody is working on it. What is the likeliest reason? A: somebody has broken in. B: earlier visits that were never signed out. C: the password has expired. Answer: B.

## Tests that only this twin has

- The three figures add to 8 on every step.
- Closing a tab never frees a place.
- A place is freed only by signing out, by the timeout, by an administrator or by a restart of the iDRAC.
- The server itself runs on through every step.

## Open questions

- Is it still eight in iDRAC10, and do the web, SSH and programs share the eight places? One output showed the number for the web server only.
- Do newer browsers and iDRACs sign out when the tab is closed? It was not tried, and it would take away step 2.
- Is there a place kept for an administrator? None was found.
- How do Dell's own programs behave when they ask many servers? They should sign out, and nothing was read about it.
