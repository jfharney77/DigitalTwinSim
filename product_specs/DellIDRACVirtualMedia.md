# iDRAC Virtual Media: puts a disc into a server a thousand miles away, and then the server hangs on your laptop

- **Twin:** [`DellIDRACVirtualMedia/`](../DellIDRACVirtualMedia/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellIDRAC` mentions it as one of many abilities. The spec [`DellOS10ZeroTouch`](DellOS10ZeroTouch.md) is about switches that fetch their own software. This one is about the road that every byte takes.

## The idea

A new server stands in a data centre in another city and has no operating system. Nobody has to go there. In the browser one opens the server's screen, picks a file on one's own laptop and says: that is the disc. The server sees a DVD drive that doesn't exist, starts from it and installs. It feels like magic, and it is easy to forget where the disc really is. It lies on the kitchen table. Every file the server reads comes over the home line, in the slow direction. If the lid is closed or the train goes into a tunnel, somebody has pulled out the disc in the middle of the work. There is a second way that looks nearly the same on the screen: the file lies on a share next to the server. Then the laptop may go to sleep. But that disc stays in the drive until somebody takes it out.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A file or a drive on one's own computer appears to the server as a CD or a USB stick, and the server can start from it | read from Dell, summarised ([how to use virtual media](https://www.dell.com/support/kbdoc/en-us/000124001/using-the-virtual-media-function-on-idrac-6-7-8-and-9)), in a copy from 2026-10-27 |
| It needs an Enterprise licence or higher | read in the same article |
| Virtual media end when the window with the server's screen is closed | read from Dell, summarised ([troubleshooting](https://www.dell.com/support/kbdoc/en-ee/000185550/idrac-virtual-media-troubleshooting)) |
| A remote file share stays connected until somebody disconnects it by hand | read in the same article |
| A third way, "Boot to Network ISO", lets go by itself after 18 hours | read in the same article |
| Dell recommends disconnecting the disc after the installation | read in the first article |
| Someone measured about 10 megabits a second on an older server with a fast network. Up to the 13th generation the iDRAC's own socket has 100 megabits | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/rack-servers/virtual-console-idrac-mount-iso-with-slow-connection/647f9c8ef4ccf8a8de0b1c2f)), in a copy from 2026-10-01 |
| 6 GB for the disc, 20 megabits a second from home, 800 in the data centre | illustrative |

**Added up:** 6 GB are 48,000 megabits. At 20 a second that is 2,400 seconds, or 40 minutes. At 800 it is one minute. For ten servers it is six hours and forty minutes from the kitchen table. From the share it is 40 minutes once, to get the file there, and then ten.

## The picture

No address of a picture was seen. Use a drawing of the two roads. Do not copy anything.

## The map

On the left is a kitchen table with a laptop, and on the right a rack far away. **Between them runs a long thin road, and along it, one after the other, travel the pieces of a disc.** In the server a drive is drawn in dashed lines. **From it a thread runs back along the whole road and is tied to the lid of the laptop.** If the lid closes, the thread pulls the disc out. Below, in the same hall as the rack, stands a shelf. **From it a short broad road leads to the same dashed drive, and no thread goes to the table.** At the drive hangs a tag with the words "still in". The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `disc`. **Ledger:** the 6 GB of the disc: arrived by way of the laptop, arrived from the share, still missing. The total is 6 on every step.

| Step | What happens | Laptop / share / missing | Minutes since the start |
|---|---|---|---|
| 1 | The file on the laptop is named as the disc, and the server starts from it | 0 / 0 / 6 | 0 |
| 2 | Half of it has come across | 3 / 0 / 3 | 20 |
| 3 | The laptop is shut. The disc is gone, and the installation has to begin again | 0 / 0 / 6 | 20 |
| 4 | The file is copied to a share in the data centre instead, and the laptop can go | 0 / 0 / 6 | 60 |
| 5 | The server reads it from there | 0 / 6 / 0 | 61 |

Step 1 makes the claim: a server without anything on it starts from a disc that nobody has brought. Step 3 is the cost of the thread. The other way has one too, and it comes later. The disc from the share is still in the drive tomorrow, and a server that is told to try the drive first would begin to install itself anew.

## Components, builds and tour

- **Categories:** browser window, laptop, home line, iDRAC, dashed drive, share, order of starting, licence, disconnecting.
- **Builds:** One server and a good line in the same building. One server from a train. Ten servers, for which only the share makes sense.
- **Signature step:** `the-disc-is-on-the-kitchen-table`
- **Question:** An installation runs from a file on your laptop. You close the lid. What happens to the server? A: nothing, it has the file. B: its disc is gone. C: it goes on more slowly. Answer: B.

## Tests that only this twin has

- The three figures add to 6 on every step.
- Closing the laptop sets the first figure to zero and never touches the second.
- The time by way of the laptop depends on the home line and not on the data centre's.
- A disc from the share is connected at the end of every run, unless a step disconnects it.

## Open questions

- Does the server really need the whole disc? An installer reads only the parts it uses, and then all the times are shorter. A measured share would be good.
- Does a short break in the line end the session, or does it pick up again? The article speaks only of closing the window.
- How fast is the iDRAC of the newest servers with virtual media? The figure read is from an old one.
