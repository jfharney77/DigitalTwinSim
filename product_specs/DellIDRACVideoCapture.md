# iDRAC video capture: films the last three starts and the last crash, and keeps the starts only in its own short memory

- **Twin:** [`DellIDRACVideoCapture/`](../DellIDRACVideoCapture/README.md) · **Family:** management · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellIDRAC` follows the management chip while it starts and writes its log. The spec for `DellIDRACHeatAllowance` is about a book that is kept for seven years. This one is about something the chip sees and soon forgets.

## The idea

A server fails at two in the morning. On its screen stands a line that would explain everything, but no screen is connected, and nobody is in the room. The server starts again, the line is gone, and in the morning there is only a log that says it was off for some minutes. The management chip has seen it, though. The picture that the server would show on a screen goes through this chip anyway, so that one can look at it from far away. So it takes a photograph about every second and strings them together. It keeps the film of the last crash, and the films of the last three starts. That is just enough. For a server that can't get up tries again, and again, and each try is a new film. After three the first is taped over. And they lie in the chip's working memory. Whoever restarts the chip in the morning, because it is a bit slow and that is what one always does first, has thrown away the films before looking.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The last three starts can be seen, the newest first, and the last crash | read from Dell, summarised ([article 000195058](https://www.dell.com/support/kbdoc/en-in/000195058/idrac-9-crash-screen-capture)) |
| A start is recorded with 50 pictures a minute and played with one a second | read in the same article. An [older guide](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=282) says 50 pictures for a start |
| The films of the starts are in working memory and are gone if the iDRAC is reset | read in both |
| One can choose: no film, until the memory is full, or until the end of the self-test | read in both. One of Dell's helpers advises [the last](https://www.dell.com/community/en/conversations/poweredge-hardware-general/video-capture/66fa6d8d1dbf6b33a5298766) |
| It needs the Enterprise licence, and the right to see the screen from afar | read in the article |
| The times shown are those of the chip and may differ from the server's | read in the article |
| A server that crashes at 2 o'clock and tries to start eight times. A person who comes at 8 | illustrative |

**Added up:** Eight starts and room for three. Five are taped over, and the first of them was perhaps the one that mattered. A start of four minutes gives 200 pictures, and playing them takes three minutes and 20 seconds.

## The picture

No address of a picture was seen. Use a drawing of a strip of film with three frames and a small camera. Do not copy anything.

## The map

In the middle is a server without a screen. **From its picture output a line goes through the management chip, and there a small camera sits and clicks.** Beside it is a shelf with three places for films and one more, set apart, with a red edge. **When a fourth film comes, the oldest falls off the shelf into a basket without a bottom.** The one with the red edge stays where it is until the next crash. **The shelf stands on a table that belongs to the chip's working memory, and the table has a button on it that says "reset".** On the right the log is written, line after line, on paper that stays. **It says when, and the film says what.** A clock shows the hours from two to eight. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `night-film`. **Ledger:** the eight starts of the night: on film, taped over or gone, still to come. The total is 8 on every step.

| Step | What happens | On film / gone / still to come | The crash film |
|---|---|---|---|
| 1 | The server crashes at 2 o'clock and starts for the first time | 1 / 0 / 7 | yes |
| 2 | Two more tries | 3 / 0 / 5 | yes |
| 3 | Five more. It stays up at last | 3 / 5 / 0 | yes |
| 4 | At 8 somebody looks at the films | 3 / 5 / 0 | yes, and the line can be read |
| 5 | Instead, the management chip is restarted first | 0 / 8 / 0 | not known |

Step 4 makes the claim: six hours later one can read what stood on a screen that wasn't there. Step 5 is the cost. One well-meant click, and no start of that night was ever filmed.

## Components, builds and tour

- **Categories:** picture output, camera, three starts, last crash, working memory, setting, licence, log beside it.
- **Builds:** With the film until the end of the self-test. With the film until the memory is full, where a long start loses its end. Without the licence, where only the log is left.
- **Signature step:** `the-line-nobody-saw`
- **Question:** A server crashed in the night, and its management chip is slow this morning. What do you do first? A: restart the chip. B: look at the films. C: restart the server. Answer: B.

## Tests that only this twin has

- The three figures add to 8 on every step.
- There are never more than three starts on film.
- A new start never touches the film of the crash.
- After a restart of the chip no film of a start is left.

## Open questions

- Does the film of the crash survive a restart of the chip? The article says it only of the starts.
- How long before the crash does its film begin? No length was read, and it decides whether the cause is on it.
- Is it still there on the iDRAC10? The article is about the iDRAC9.
