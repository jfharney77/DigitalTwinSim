# DellIDRACVirtualMedia

A twin of iDRAC Virtual Media. Its one idea: **A disc on your laptop that a server in another city takes for its own drive: every file crosses your home line, and closing the lid pulls the disc out.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellIDRACVirtualMedia.md`](../product_specs/DellIDRACVirtualMedia.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellIDRACVirtualMedia        # backend :8358, frontend :5531
```

Trace endpoint: `GET /api/disc` (8 steps, the last 6 of them the act, `disc`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-disc-is-on-the-kitchen-table` (`#tour/the-disc-is-on-the-kitchen-table`); the beat before it, `over-the-home-line`, carries the question.

## The act

Where the 6 GB of the disc are, in GB. The rows add to the last column on every step.

| Step | Label | Read by way of the laptop | Read from the share | Not read yet | The whole disc |
|---|---|---|---|---|---|
| 2 | The server takes a file for a disc | 0 | 0 | 6 | 6 |
| 3 | Half of it has come across | 3 | 0 | 3 | 6 |
| 4 | The lid is shut | 0 | 0 | 6 | 6 |
| 5 | The file goes to a share near the server | 0 | 0 | 6 | 6 |
| 6 | The server reads it from the share | 0 | 6 | 0 | 6 |
| 7 | The disc is still in the drive | 0 | 6 | 0 | 6 |

Under the map the reader sets "Where the disc is" (3 choices) and "The laptop's line sends" (6 choices) and "The lid is shut" (5 choices). The page looks up one of 90 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- A drive or an image file on your own computer is passed through to the server as a CD or a USB stick, and the server can start from it. [Dell support, How to use the Virtual Media function on iDRAC6, iDRAC7, iDRAC8 and iDRAC9](https://www.dell.com/support/kbdoc/en-us/000124001/using-the-virtual-media-function-on-idrac-6-7-8-and-9), read 2026-12-30.
- Virtual media "disconnects when the Virtual Console disconnects". The virtual console is the window with the server's screen. [Dell support, Virtual Media troubleshooting on iDRAC9](https://www.dell.com/support/kbdoc/en-ee/000185550/idrac-virtual-media-troubleshooting), read 2026-12-30.
- "As soon as you disconnect from the virtual console, the media will also be disconnected." [Dell support film, How to create, mount and troubleshoot virtual media in iDRAC](https://www.dell.com/support/contents/en-in/videos/videoplayer/how-to-create-mount-and-troubleshoot-virtual-media-in-idrac/6329413976112), read 2026-12-30.
- A remote file share, which is a file on another computer in the network, "stays connected until disconnected on purpose". [Dell support, Virtual Media troubleshooting on iDRAC9](https://www.dell.com/support/kbdoc/en-ee/000185550/idrac-virtual-media-troubleshooting), read 2026-12-30.
- A third way, Boot to Network ISO, lets go after a set time. "Default is 18 hours". [Dell support, Virtual Media troubleshooting on iDRAC9](https://www.dell.com/support/kbdoc/en-ee/000185550/idrac-virtual-media-troubleshooting), read 2026-12-30.
- "Once you have finished the installation, Dell Technologies recommends disconnecting the virtual media." [Dell support, How to use the Virtual Media function on iDRAC6, iDRAC7, iDRAC8 and iDRAC9](https://www.dell.com/support/kbdoc/en-us/000124001/using-the-virtual-media-function-on-idrac-6-7-8-and-9), read 2026-12-30.
- Virtual media need an Enterprise or Datacenter licence, on the newest servers with iDRAC10 as well. [Dell support, Support for Integrated Dell Remote Access Controller 10 (iDRAC10)](https://www.dell.com/support/kbdoc/en-us/000348267), read 2026-12-30.
- In 2022 the owner of an old R420 saw at most about 10 megabits a second. A Dell moderator answered that servers up to the 13th generation have a socket of 100 megabits for the iDRAC, and another advised keeping the file on a share near the server. [Dell Community, Virtual console iDRAC mount ISO with slow connection](https://www.dell.com/community/en/conversations/rack-servers/virtual-console-idrac-mount-iso-with-slow-connection/647f9c8ef4ccf8a8de0b1c2f), read 2026-12-30.
- A share isn't free of trouble either. With an iDRAC9 on a shared network port and a file on an Apache web server, the disc may drop out now and then. [Dell support, ISO files mounted using Remote File Share may get unmounted](https://www.dell.com/support/kbdoc/en-us/000226733/14g-iso-file-mounted-using-remote-file-share-may-get-unmounted), read 2026-12-30.

**Worked out from those**

- 6 GB are 48,000 megabits. At 20 a second that is 2,400 seconds, or 40 minutes. At 800 a second it is one minute. Ten servers from the laptop, one after the other, take 6 hours and 40 minutes. By way of the share it is 40 minutes once and then ten.

**Chosen for this example**

- The disc of 6 GB, the home line of 20 megabits a second, the 800 in the data centre, the twenty minutes, and the two customers. The twin also takes it that the server reads the whole disc once. An installer may read only a part, and then every time here is shorter.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- A sixth step was added, the next morning, because the price of the share is a disc that is still in the drive.
- The spec left open whether a short break in the line ends the session. Dell's pages speak only of closing the window, so the twin does too, and says that the rest isn't written there.
- Whether an installer reads the whole disc, and how fast the newest iDRAC is with virtual media, wasn't found. Both are marked as assumptions.
- Dell's page on iDRAC10 adds that the newest servers have the function, with the same licences.
- The first article, the forum thread and the page on lost shares came from stored copies, of 27 October 2026, 1 October 2026 and an unknown day.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the disc has six gigabytes on every step
- the steps say what the spec says
- the times come from the lines
- shutting the lid takes everything that came from the laptop
- the lid and the home line never touch a disc that is on the share
- the window is closed whenever the laptop has no part in it
- a disc from the share is still there at the end

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
