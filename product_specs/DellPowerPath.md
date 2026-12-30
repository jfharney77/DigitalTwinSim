# PowerPath: benches a path that fails one time in a hundred, because a path that is nearly fine hurts more than a dead one

- **Twin:** [`DellPowerPath/`](../DellPowerPath/README.md) · **Family:** storage · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellConnectrixDS7710B` builds two fabrics so that a host keeps a path when a switch stops. That is a clean failure. This twin is about the path that does not stop.

## The idea

A server usually reaches its storage by four roads: two cards, two switches, two ports on the array. When one is cut, everyone notices and the other three carry on. A worn cable or a tired optic is worse. It works 99 times in 100, so nothing calls it broken, and the server keeps sending a quarter of its reads and writes down it. The hundredth one has to fail, wait and go again by another road, and an application that needs all its answers waits for the slowest. PowerPath counts how many requests a path manages between failures. Below a limit it stops using that path and leaves the other three to it. The price is a quarter of the roads, and a cable that somebody still has to replace.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| PowerPath finds paths with intermittent failures and marks them "autostandby io-per-failure" by itself. Paths marked that way "are not used for IOs" until the issue is fixed | read from Dell, summarised ([flaky path reporting](https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/flaky-path-reporting?guid=guid-b0076f84-1ee3-4331-b1a0-2bf33352e5e6&lang=en-us)) |
| It also tells a PowerMax about them, so that an array port which several hosts complain about stands out | read from the same page |
| It spreads a host's requests over every available path and picks the least burdened one | read from Dell, summarised ([load balancing](https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/dynamic-multipath-load-balancing?guid=guid-8dafa7ec-8727-4822-9297-0472711508bd&lang=en-us)) |
| When a path fails outright, its traffic moves to the others and the path is tested until it passes. Applications see at most "a short delay" | read from Dell, summarised ([failover](https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/automatic-path-failover?guid=guid-677cbfad-b93e-45ad-b791-9e5fd0a2afc5&lang=en-us)) |
| Dell writes of ageing parts that it would be "preferable for these components to just completely fail" | read from Dell, summarised ([paper on fabric notifications](https://www.dell.com/en-us/infohub/articles/fabric-notifications-with-dell-powermax)) |
| A sample screen in that paper shows the check switched on, a limit of 1,000 requests per failure and an ageing period of one day. The paper calls one day the default. It does not call 1,000 the default | read from the same paper |
| It is offered with PowerMax, VMAX, PowerStore and Unity XT, by quote, with a trial to download | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/software/lp/storage-powerpath-intelligent-multipathing-software)) |
| What exactly happens when the ageing period ends | inferred: the path is tried again. To check with Dell before building |
| 36,000 requests a second over four paths, one failure in 100 on the bad one | illustrative |

**Added up:** 36,000 over four paths is 9,000 each. One in 100 of 9,000 is 90 failed requests a second. Over three paths it is 12,000 each.

## The picture

- **The parts between server and array that can fail:** [Dell's page](https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/automatic-path-failover?guid=guid-677cbfad-b93e-45ad-b791-9e5fd0a2afc5&lang=en-us), [the drawing](https://dl.dell.com/content/guides/public/Html/pp_product_guide_8x/images/GUID-E0E72D97-2113-426B-B5B5-6770F4AF8477-low.jpg). Dell lists five: the card, the cable and patch panel, the switch, the interface and its port.

The address comes from Dell's page; the drawing was not looked at. It is a drawing of a layout and not a photograph, so pair those five parts and nothing else. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Left to right: the application, **PowerPath inside the server with a counter for each path**, two cards, two switches, two array ports, the volume. The four paths are lines whose width is their share. **The bad cable** is one short stretch on the third line. **The bench** is a small tray beside the paths where a marked one is drawn, still connected and carrying nothing. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `flaky`. **Ledger:** requests in one second: sent down good paths, sent down a bad path and answered, sent down a bad path and tried again. The total is 36,000 on every step.

| Step | What happens | Good path / bad path, answered / tried again |
|---|---|---|
| 1 | Four healthy paths, 9,000 each | 36,000 / 0 / 0 |
| 2 | One cable starts to fail, one time in 100. No path is down and nothing is reported broken | 27,000 / 8,910 / 90 |
| 3 | That path manages about 100 requests per failure. The limit is 1,000, so it goes to the bench. Three paths take 12,000 each | 36,000 / 0 / 0 |
| 4 | A second path fails one time in 3,000. That is above the limit, so it stays in use | 24,000 / 11,996 / 4 |
| 5 | The second path is repaired. A day has passed, the first is tried again, and nobody has replaced its cable | 27,000 / 8,910 / 90 |

Step 3 makes the claim. Steps 4 and 5 are the cost: there is a line, some faults sit on the right side of it, and a bench is not a repair.

## Components, builds and tour

- **Categories:** paths and how many, sharing the load, clean failure and recovery, the flaky-path limit, the ageing period, far and near arrays, reports to the array, Linux, Windows and VMware, doing without it on the operating system's own multipathing.
- **Builds:** A hospital database on a PowerMax with thirty hosts, where one bad array port shows up as thirty hosts benching the same one. A small PowerStore with two servers, where the operating system's own multipathing may be enough and nobody has priced the difference.
- **Signature step:** `nearly-fine-is-worse`
- **Question:** One of four paths fails one request in 100. Nobody has unplugged anything. What should the server do with the path? A: keep it, it works 99 times in 100. B: stop using it. C: send it less. Answer: B.

## Tests that only this twin has

- The three counts add to 36,000 on every step.
- A path is benched exactly when its requests per failure are under the limit. Nobody marks it by hand in the trace.
- A benched path carries zero requests and is still drawn as connected.
- Step 1 and step 3 show the same ledger, and the load on each path differs: 9,000 against 12,000.

## Open questions

- Whether 1,000 is the default limit, and over how many requests it is counted. The command reference would say, and its text could not be read from here.
- What the operating systems' own multipathing does with the same cable. Some have a check of this kind, so the page must not say that only PowerPath has one.
- How long a failed request waits. That is what the application feels, and no figure was found, so the twin counts requests and not seconds.
