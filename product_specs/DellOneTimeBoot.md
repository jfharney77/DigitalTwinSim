# PowerEdge one-time boot: is a wish the server forgets after one start, so that it is installed once and not every time

- **Twin:** `DellOneTimeBoot` · **Family:** server · **Status:** proposed
- **Nearest twin:** The spec for `DellIDRACVirtualMedia` puts a distant disc into a server. The spec for `DellOS10ZeroTouch` has a switch fetch its own software. The spec for `DellF1Prompt` is about a server that waits at the start. This one is about the order in which a server looks for something to start from, and about how long an order holds.

## The idea

A server that starts goes down a list. Is there a system on the disk? If so, that one. A new server has nothing there, so it is told to look on the network first, where a machine stands that installs a system on whoever asks. That works. The next morning somebody restarts the server, it goes down its list, the network comes first, and the machine there does what it always does. It installs. The disk is wiped, and with it what the server had learned since yesterday. Nobody made a mistake that day. The mistake was an order without an end. So Dell's servers know a second kind of order: from the network, but only the next time. The server does it once and forgets it. After that the old list holds again. The price is that a wish which can be used only once can also be wasted, and that a server that has forgotten looks just like one that was never asked.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| In iDRAC the first device to start from can be set for the next start alone or for all later ones. The first is called Boot Once | read in Dell's iDRAC8 guide, summarised ([page 86](https://www.manualowl.com/m/Dell/PowerEdge-R830/Manual/592954?page=86)) |
| The choice in iDRAC goes before the list in the BIOS. After a single start the server goes by the BIOS list again | read in the same guide |
| A choice for all later starts stays at the head of the BIOS list until somebody changes it | read in the same guide |
| Somebody wanted one start from the network on many servers and got it for good. The flag was at 0 and should have been at 1 | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/dell-openmanage-enterprise/set-one-time-boot-via-ome/647f91baf4ccf8a8de34e589)) |
| On 16th-generation servers whose only start device is a network card with its entry turned off, a single start through iDRAC found nothing at all. BIOS 2.7.5 for Intel and 1.13.1 for AMD put it right, and choosing by hand with F11 always worked | read from Dell, summarised ([article 000322795](https://www.dell.com/support/kbdoc/en-ie/000322795/poweredge&)) |
| Dell's module for Ansible knows the same three values: off, once, and until further notice | read in the module's page, summarised ([idrac_boot](https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_boot_module.html)) |
| Eight restarts in the server's first year, and an install machine that says yes to everybody | illustrative |

**Added up:** Eight restarts. With the wish that holds once, one is an installation and seven come from the disk. With the order that holds for good, all eight are installations, and seven of them wipe something that was in use.

## The picture

No address of a picture was seen. Use a drawing of a server's front and a notice board. Do not copy anything.

## The map

A server stands in the middle, and in front of it hangs a board with a list: network, disk, disc. **Each time it starts, it reads the board from the top.** On the right stands a disk with a shelf of papers that fills up from day to day. **On the left stands a machine with a big brush that paints everything white and then puts a fresh system on it.** It asks nobody anything. **Over the board a small yellow slip can be stuck: "network, this time only".** **As the server reads it, the slip falls into a basket.** If somebody writes the same thing on the board itself with a thick pen, no slip falls, and the brush comes each time. **Beside the disk a counter shows how often the shelf has been painted over.** On a third wall is a door that leads nowhere, for a server that finds nothing on its list. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `read-the-list`. **Ledger:** eight restarts in a year: from the server's own disk, from the install machine, from nowhere. The total is 8 on every step.

| Step | What happens | Disk / install machine / nowhere | Times a system in use was wiped |
|---|---|---|---|
| 1 | The slip says once. The first start installs, the other seven come from the disk | 7 / 1 / 0 | 0 |
| 2 | The network is written at the top of the board for good | 0 / 8 / 0 | 7 |
| 3 | The slip says once, and somebody restarts the server by mistake before the install machine is ready. The old system starts | 8 / 0 / 0 | 0 |
| 4 | A new 16th-generation server with the older BIOS and the entry turned off. The first start finds nothing, and the second is done by hand with F11 | 6 / 1 / 1 | 0 |
| 5 | The same with BIOS 2.7.5 | 7 / 1 / 0 | 0 |

Step 1 makes the claim: the order is gone when it has been carried out, and that is its use. Step 2 is what it protects from, and it takes one wrong digit. Step 3 is the cost. The wish has been used, nothing has been installed, and the list looks as if nobody had ever asked.

## Components, builds and tour

- **Categories:** board, yellow slip, basket, thick pen, brush, shelf, counter, door to nowhere.
- **Builds:** Once. For good. A server with nothing on its disk.
- **Signature step:** `the-slip-falls-into-the-basket`
- **Question:** A server is told to start from the network, for all later starts, and the install machine serves everybody. What does the second restart do? A: starts the new system. B: installs again. C: asks somebody. Answer: B.

## Tests that only this twin has

- The three figures add to 8 on every step.
- With the slip the install machine is reached once at most.
- The list in the BIOS is the same before and after a single start.
- The counter never rises on a start that comes from the disk.

## Open questions

- Is the wish used up if the start from the network fails? The Ansible page says that the value goes back after the start has succeeded, which would weaken step 3. It has to be read or tried on a real server before building.
- The rules were read in the guide for iDRAC8. iDRAC9 and iDRAC10 use the same words as far as is remembered, and their guides should be read.
- Many install machines keep their own list and serve each server once. Then step 2 does no harm. The build should say that its machine doesn't.
