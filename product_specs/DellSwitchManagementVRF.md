# PowerSwitch management network: gets an address book of its own, and every program has to be told which book to open

- **Twin:** `DellSwitchManagementVRF` · **Family:** network · **Status:** proposed
- **Nearest twin:** `DellPowerSwitchS3248T` is a separate switch for the management network. `DellIDRACSharedPort` sends management and work through one socket. The spec for `DellOneFSDirectoryOutage` loses a list of people. This one keeps two lists of roads in one switch, and neither knows of the other.

## The idea

A switch has many sockets for servers and one small one at the side, for the people who look after it. Behind the small one is a network of its own, so that one can still get in when the large one is in trouble. For that the switch has to keep the two apart, and it does so with two address books. In the one stand the ways to the servers, in the other the ways to the people. It is a good arrangement and it has a catch. The switch itself also sends things out. It asks for the time, it writes to a log, and it tells its partner again and again that it is still alive. Each of these looks in the ordinary book unless somebody says otherwise. There the partner isn't listed. So the cable is plugged in, the address is right, the partner is awake, and the switch reports that nobody answers. It looked carefully, in the wrong book.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On Dell's switch software OS10 the small management socket can't be reached by way of the ordinary book, in the releases that the article names. Dell calls this working as designed | read from Dell, summarised ([article 000134107](https://www.dell.com/support/kbdoc/en-gb/000134107/dell-emc-networking-os10-oob-management-unreachable-using-default-vrf)) |
| A pair of switches that send their sign of life over that socket may show this link as down. The cure is to put the socket into the management book and to add "vrf management" to the partner's address | read in the same article |
| There are one book for management, one ordinary one and up to 512 more. Only the management socket may belong to the first | read from Dell, summarised ([article 000184302](https://www.dell.com/support/kbdoc/en-us/000184302/dell-emc-networking-os10-how-to-configure-out-of-band-management)) |
| To move the socket, its settings are removed first, the address included | read in the same article |
| The same address may stand in two books and mean two different things | read in Dell's guide, summarised ([guide](https://www.dell.com/en-us/infohub/articles/multitenancy-using-vrf-with-dell-smartfabric-os10-implementation-guide)) |
| On the older software OS9 people could ping the switch after such a move and not sign in, until one line told the sign-in which book to use | read from Dell, summarised ([article 000212627](https://www.dell.com/support/kbdoc/en-bb/000212627/solution-to-ssh-for-vrf-management-in-os9-switch)) |
| Eight destinations, four in each network | illustrative |

**Added up:** four servers and four helpers are 8 destinations. With one book that lists only the servers, 4 are found. With a second book that nobody opens, it is still 4. With each helper's entry pointing to the second book it is 8.

## The picture

No address of a picture was seen. Use a drawing of a porter's desk with two books. Do not copy anything.

## The map

A porter sits at a desk in a doorway between two streets. **On the desk lie two address books, a thick blue one and a thin green one.** In the blue one stand the houses of the large street. In the green one stand four houses in the small lane behind: a clock, a diary, a store of updates and the twin brother who sits in the next doorway. Runners come with letters. **Each has an address in the hand, and the porter reaches for the blue book without asking.** If the name isn't there, the letter goes onto a pile marked "unknown". **On some letters a green stamp is printed, and for these the porter takes the green book.** The door to the lane stands open the whole time, and through it one can see the brother waving. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-porter-opens-the-blue-book`. **Ledger:** the 8 destinations that the switch itself has to reach: answering, no answer, not asked yet. The total is 8 on every step.

| Step | What happens | Answering / no answer / not asked | A person can get in through the small socket |
|---|---|---|---|
| 1 | The switch is set up, and the small socket has a cable and an address | 0 / 0 / 8 | no |
| 2 | It asks for all eight. The four in the large street answer | 4 / 4 / 0 | no |
| 3 | The green book is made, and the small socket is moved into it | 4 / 4 / 0 | yes |
| 4 | Four settings get the green stamp | 8 / 0 / 0 | yes |
| 5 | The large street is blocked by a fault | 4 / 4 / 0 | yes |

Step 3 makes the claim: the second book is there, it is correct, and it has helped none of the four. People can get in, so everything looks finished. What is missing are two small words in four places. Step 5 is what it was all for. The same number as at step 3 stands there, and this time it is the other four. The cost of the arrangement is that each new service has to be thought about twice, and the one that is forgotten fails without saying why.

## Components, builds and tour

- **Categories:** porter, blue book, green book, letter, stamp, pile, street, lane, brother.
- **Builds:** One book. Two books and no stamps. Two books and all stamps. The same address in both books.
- **Signature step:** `the-right-name-in-the-wrong-book`
- **Question:** A switch has a second address book for management, and its clock is listed there. The switch still can't find the clock. Why? A: the cable is broken. B: the time setting doesn't say which book to open. C: the clock is too slow. Answer: B.

## Tests that only this twin has

- The three figures add to 8 on every step.
- Making the second book changes no answer by itself.
- A destination is found exactly when the book that is opened lists it.
- A fault in one street leaves the answers from the other as they were.

## Open questions

- Dell's two articles differ a little. One says that the small socket can't be reached without its own book, and the other shows a way with a separate route. It may depend on the release, and step 2 rests on the first.
- Which services on today's OS10 take the extra word, and does any choose the right book by itself? The guide lists several that work in both, and the list wasn't read in full.
- Does Dell's other switch software, SONiC, behave the same way? There is an article about it that wasn't read for this.
- Does the switch say "unknown" or only "no answer"? A clear message would spare the search, and none was read.
