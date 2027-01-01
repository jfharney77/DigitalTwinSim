# Open Server Manager: can be swapped for iDRAC and back again, but only on a server that left the factory with the part for it

- **Twin:** `DellOpenServerManager` · **Family:** management · **Status:** proposed
- **Nearest twin:** `DellIDRAC` starts Dell's own management firmware on that chip. This twin replaces it with another one. `DellPowerEdgeHS5610` is the server, and is about reaching it from the cold side.

## The idea

Every server has a second small computer that turns it on, reads its sensors and answers when the big one is dead. On a Dell it normally runs iDRAC. Companies with tens of thousands of servers from several makers would like one open program on all of them, and OpenBMC is that program. Dell sells a version it signs and supports, on two of its servers. It runs on the same chip as iDRAC, so changing from one to the other is a firmware update and about two minutes. It is not a free choice, though. The way to OpenBMC needs a small module and a licence that Dell puts in at the factory. A server ordered without them runs iDRAC for good.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| "A Dell implementation of OpenBMC for PowerEdge servers" | read from Dell, summarised ([user's guide 2.0](https://www.dell.com/support/manuals/en-us/open-server-manager/open_server_manager_2.0/about-dell-open-server-manager-osm-built-on-openbmc%E2%84%A2)) |
| "You must have Open Server Manager enabled at the factory". It runs on the HS5610 and HS5620 | read from Dell, summarised ([prerequisites, 2.1](https://www.dell.com/support/manuals/en-us/open-server-manager/open_server_manager_2.1/prerequisites?guid=guid-1285faa6-e57e-4926-84c9-56dd26a7a457&lang=en-us)) |
| To change over from iDRAC, check that the Identity Module and the licence are there, load the image, then reboot. It takes "about two minutes" before the new address answers | read from Dell, summarised ([steps, 2.2](https://www.dell.com/support/manuals/en-us/open-server-manager/open_server_manager_2.2/install-open-server-manager-using-idrac-web-ui?guid=guid-87fd8877-926f-4e47-96cb-2c6902007560&lang=en-us)) |
| "A warm reboot operation does not initiate the firmware update process", and the network settings of the two are separate and may differ | read from the same page |
| It can be changed to iDRAC as well. If the server is running, it is powered off at once or the update waits until somebody does it | read from Dell, summarised ([upgrade and conversion](https://www.dell.com/support/manuals/en-us/open-server-manager/open_server_manager_2.1/upgrade-and-conversion-scenarios?guid=guid-80c789b0-6770-4a61-a6d4-7740f3f474fd&lang=en-us)) |
| It covers health, sensors, inventory, power limits, a remote screen, signed updates, roles and logs. Some things can be done only by program and not on its web page | read from Dell, summarised ([key features, 2.1](https://www.dell.com/support/manuals/en-us/open-server-manager/open_server_manager_2.1/key-features?guid=guid-6dbae1c1-64a8-456e-b9ec-8d45ae088446&lang=en-us)) |
| Going back to it is possible only if Dell set the server up with it. Only Dell's signed version is accepted | read in a paper that carries Dell's name, summarised ([Principled Technologies](https://www.principledtechnologies.com/Dell/Open-Server-Manager-built-on-OpenBMC-1123.pdf), 2023) |
| 400 servers, 300 ordered with the module | illustrative |

**Added up:** 300 servers at two minutes each, one after another, are 10 hours. All at once they are two minutes and 300 servers switched off.

## The picture

- **Where iDRAC shows whether the module is fitted:** [Dell's page](https://www.dell.com/support/manuals/en-us/open-server-manager/open_server_manager_2.2/install-open-server-manager-using-idrac-web-ui?guid=guid-87fd8877-926f-4e47-96cb-2c6902007560&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/open_server_manager_2.2/images/GUID-7A3E8668-145B-4B58-A345-31BBCE3D4192-low.png).
- **The new web page after the change:** the same page, [the picture](https://dl.dell.com/content/guides/public/Html/open_server_manager_2.2/images/GUID-77416692-7471-4D2F-83AC-050C8BE32DE0-low.png).

The addresses come from Dell's pages; the pictures were not looked at. Both are screens and not hardware. No picture of the module was found, so it is drawn as a box and listed as not visible. Show the screens live from Dell (skill, step 8). Do not copy them.

## The map

The management corner of a server board: **the management chip**, its flash memory with **one image in it**, **the identity module**, the licence, the small network port, the sensors, the power button's wire, the big processors. To the right, small, **the fleet of 400 as dots in three colours**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `swap`. **Ledger:** servers: running Open Server Manager, running iDRAC and able to change, running iDRAC and not able to. The total is 400 on every step.

| Step | What happens | Open / iDRAC, can change / iDRAC, cannot |
|---|---|---|
| 1 | 400 servers arrive. 300 were ordered with the module, 100 without | 300 / 0 / 100 |
| 2 | A new owner wants iDRAC everywhere. 300 servers are powered off, updated and started again | 0 / 300 / 100 |
| 3 | The plan changes back. The image, the module and the licence are there, and two minutes later the new page answers | 300 / 0 / 100 |
| 4 | Somebody tries the same with the other 100. The check for the module fails and nothing is installed | 300 / 0 / 100 |
| 5 | The same order again, with the module in all 400 | 400 / 0 / 0 |

Step 4 makes the claim: the choice was made on the order form. The cost is in steps 2 and 3. The server is off for the change, a warm reboot is not enough, and the network settings do not come along, so someone has to know the new address.

## Components, builds and tour

- **Categories:** iDRAC and OpenBMC, module and licence, signed images, what each one covers, web page or program, network settings, users and roles, support calls, the two servers.
- **Builds:** A hosting company with four makers' servers and its own tools, which wants one program to talk to. A firm with forty Dell servers and OpenManage, which loses more than it gains by leaving iDRAC.
- **Signature step:** `chosen-on-the-order-form`
- **Question:** A server came with iDRAC and without the identity module. Can you install Open Server Manager from Dell's site? A: yes, it is the same chip. B: no. C: yes, with the power off. Answer: B.

## Tests that only this twin has

- The three groups add to 400 on every step.
- No server moves from the third group to another. That move does not exist in the engine.
- Any change of image passes through a step with the server off.
- After a change the old network settings are not carried over, and a run that looks for the old address fails.

## Open questions

- Whether Dell sells the module and licence later as a kit. The guide says factory and the paper says the same. If a kit exists, the title is wrong.
- What iDRAC does that this version does not. Dell's list shows what it has and not what is missing. Ask before the build for forty servers claims a loss.
- Whether the change can be made on a running server with the applications moved away first, which is how a fleet would do it.
- Whether newer servers than the HS5610 and HS5620 have it. The guide for 2.2 was read in part and names none.
