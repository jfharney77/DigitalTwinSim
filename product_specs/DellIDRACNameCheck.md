# iDRAC host name check: turns away whoever calls it by a name it doesn't know, though they stand at the right door with the right password

- **Twin:** `DellIDRACNameCheck` · **Family:** management · **Status:** proposed
- **Nearest twin:** The spec for `DellIDRACIPBlocking` looks at where somebody comes from. The spec for `DellIDRACSessionLimit` counts how many are inside. The spec for `DellIDRACCertificateEnrollment` is about how the iDRAC proves who it is. This one is about what the visitor calls it.

## The idea

A server's small repair computer, the iDRAC, has a web page. For years people have reached it by a name that the company gave it, something like "rack4-db2". One evening it gets new firmware, and in the morning there are two words on the page: bad request. The server runs, the network runs, and the password isn't even asked for. What is new is a question at the door. The browser always says along with its request which name it was asked to go to. The iDRAC now compares this name with the one it has for itself. But nobody ever told it what it is called out there. The name stands in the company's directory, and the iDRAC knows only the one from its own settings. So it takes the visitor for a stranger. The question is meant well. There is a trick in which a page on the internet sends somebody's browser to a device inside the company, under a name that the page's owner has made up. A device that answers only to its own name isn't taken in by this. But it has to have been told its name.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Since iDRAC9 firmware 5.10.00.00 the iDRAC compares the name in the request with its own name and domain, by default. If they don't match, it refuses with error 400, bad request | read from Dell, summarised ([article 000193619](https://www.dell.com/support/kbdoc/en-us/000193619)) |
| A similar change came to iDRAC8 with firmware 2.81.81.81 | read as a title in a search result ([article 000189996](https://www.dell.com/support/kbdoc/en-us/000189996)) |
| The iDRAC's number, its own name and its full name with the domain are accepted | read in the first article |
| `racadm set idrac.webserver.ManualDNSEntry` adds up to four more names or numbers | read in the same article |
| `racadm set idrac.webserver.HostHeaderCheck 0` turns the check off. Dell calls leaving it on the safer setting | read in the same article |
| After an update of ten R640 servers three answered "Bad Request" even by number. A moderator confirmed that entries are needed. It wasn't said whether that helped | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/rack-servers/after-updating-idrac-access-to-idrac-from-web-ui-fails-with-hostheadercheck-enabled/683a2da5fb3f934becf81039)) |
| The trick is called DNS rebinding. Other makers' devices refuse unknown names for the same reason | read from Netgate about its own firewall, summarised ([page](https://docs.netgate.com/pfsense/en/latest/services/dns/rebinding.html)) |
| That this trick is Dell's reason | inferred. Dell's article gives no reason |
| Twelve bookmarks, four of them by number | illustrative |

**Added up:** twelve bookmarks. Four use the number and work as before, eight use the company's name and are refused. One line for each of eight servers puts that right.

## The picture

No address of a picture was seen. Use a drawing of a door with a small window in it. Do not copy anything.

## The map

A door in a long corridor, and behind a small window in it sits a porter. **On the porter's desk there is a card with a single name on it, in small print and with many digits.** Outside, on the door, somebody has screwed on a fine brass plate with a quite different name. **A woman with the right key stands in front of it and reads the name on the plate aloud, and the porter shakes their head.** Beside her a man holds up a slip with only the number of the door, and for him it opens. **Further back stands somebody with a hat and a letter that says "please take this to my friend", and the name in it is made up.** On the porter's desk, beside the card, there are four empty lines. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `what-did-you-call-me`. **Ledger:** the administrators' 12 bookmarks: opens and the name was checked, opens and nobody checked, refused. The total is 12 on every step.

| Step | What happens | Checked / not checked / refused | A page that plays the trick |
|---|---|---|---|
| 1 | The old firmware asks no question | 0 / 12 / 0 | would be answered |
| 2 | The new firmware asks, and knows only its own name | 4 / 0 / 8 | is refused |
| 3 | In a hurry somebody turns the check off | 0 / 12 / 0 | would be answered |
| 4 | It is turned on again, and the company's names are entered | 12 / 0 / 0 | is refused |
| 5 | The network people rename three servers | 9 / 0 / 3 | is refused |

Step 2 makes the claim: eight honest people with the right password are refused, and the password was never asked for. Step 3 is the one that is found first when one searches, and everything works again and the door is as open as before. The cost of step 4 comes in step 5. From now on a name stands in two places, in the company's directory and in the iDRAC itself, and whoever changes one has to think of the other.

## Components, builds and tour

- **Categories:** door, porter, card, brass plate, number, made-up name, four empty lines.
- **Builds:** Old firmware. New firmware with nothing entered. Check turned off. Names entered.
- **Signature step:** `wrong-name-right-door`
- **Question:** After an update an iDRAC answers "bad request" when it is called by name, and opens when it is called by number. What is the likeliest reason? A: the password has been reset. B: it doesn't know the name that was used. C: the network cable is loose. Answer: B.

## Tests that only this twin has

- The three figures add to 12 on every step.
- A request with an unknown name is refused before a password is asked for.
- With the check turned off no bookmark is refused, and the trick would be answered.
- No more than four extra names are entered for one iDRAC.

## Open questions

- Why were three servers in the forum refused even by number? Dell's article says that the number is accepted, and the thread ends without an answer.
- Is the check the same in iDRAC10? Nothing was read about it.
- What is the iDRAC's own name as delivered? From memory it is "idrac" and the service tag. It should be looked up before the card is drawn.
- Do Dell's own programs, which call many servers, use number or name? Dell's article mentions one that stays refused until the check is off.
