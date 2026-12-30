"""What the PowerPath twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Invented for the story: what the server asks for, and how the bad cable behaves.
REQUESTS = 36_000
PATHS = 4
WORN_CABLE = 100      #: requests for each failure on the worn cable
DUSTY_PLUG = 3_000    #: requests for each failure on the second, milder fault
SCREEN_READS = 100    #: answers one screen of the booking program needs

#: PowerPath's settings as Dell shows them on a sample screen.
LIMIT = 1_000
AGEING_DAYS = 1

_FLAKY = ("PowerPath for Linux Product Guide, Flaky path reporting",
          "https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/flaky-path-reporting?guid=guid-b0076f84-1ee3-4331-b1a0-2bf33352e5e6&lang=en-us")
_FAILOVER = ("PowerPath for Linux Product Guide, Automatic path failover",
             "https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/automatic-path-failover?guid=guid-677cbfad-b93e-45ad-b791-9e5fd0a2afc5&lang=en-us")
_BALANCE = ("PowerPath for Linux Product Guide, Dynamic multipath load balancing",
            "https://www.dell.com/support/manuals/en-us/powerpath-for-linux/pp_product_guide_8x/dynamic-multipath-load-balancing?guid=guid-8dafa7ec-8727-4822-9297-0472711508bd&lang=en-us")
_PAPER = ("Dell Info Hub, Fabric Notifications with Dell PowerMax", "https://www.dell.com/en-us/infohub/articles/fabric-notifications-with-dell-powermax")
_KB_ASB = ("Dell support article 000047102, What asb:iopf stands for",
           "https://www.dell.com/support/kbdoc/en-us/000047102/powerpath-what-does-asb-iopf-stand-for-in-powermt-display-dev-all")
_KB_AGE = ("Dell support article 000171056, A dead path is placed in autostandby",
           "https://www.dell.com/support/kbdoc/en-us/000171056/powerpath-for-linux-6-2-a-dead-path-is-placed-in-autostandby")
_SHOP = ("Dell, PowerPath product page", "https://www.dell.com/en-us/shop/software/lp/storage-powerpath-intelligent-multipathing-software")
_LINUX = ("Linux multipath developers' list, Intermittent IO error accounting", "https://listman.redhat.com/archives/dm-devel/2017-September/032320.html")

FACTS = [
    from_dell("PowerPath finds paths with intermittent failures and marks them by itself. Paths marked that way \"are not used for IOs\". It also tells a PowerMax array, so that "
              "a port which several servers complain about stands out.", *_FLAKY, "2026-12-29"),
    from_dell("A benched path \"will not be used unless all other active paths are dead\". (Read in a stored copy from October.)", *_KB_ASB, "2026-12-29"),
    from_dell("A sample screen shows the check switched on, a limit of 1,000 requests per failure and an ageing period of one day. The paper calls one day the default. It doesn't say "
              "that 1,000 is. It also says it would be \"preferable for these components to just completely fail\". (Read in a stored copy from 7 December.)", *_PAPER, "2026-12-29"),
    from_dell("A path \"stays in the autostandby until the aging period expires\", or until someone resets it by hand.", *_KB_AGE, "2026-12-29"),
    from_dell("Five kinds of part can break a path: the card, the cable, the switch, the storage interface and its port. When a path fails outright its traffic moves to the others, and the path is "
              "tested until it works.", *_FAILOVER, "2026-12-29"),
    from_dell("PowerPath shares requests out over all available paths and picks the least burdened one each time.", *_BALANCE, "2026-12-29"),
    from_dell("Offered for PowerMax, VMAX, PowerStore and Unity XT, on Linux, Solaris, Windows, ESXi and Hyper-V. Price by quote, with a trial to download. (Read in a stored copy "
              "from 13 December.)", *_SHOP, "2026-12-29"),
    from_other("Linux's own multipath software has a check for paths that fail now and then. PowerPath is not alone in this.", *_LINUX, "2026-12-29"),
    worked_out("36,000 requests over four paths are 9,000 each. One failure in 100 of 9,000 is 90 a second. Over three paths it is 12,000 each, and one in 3,000 of those is 4."),
    worked_out("90 in 36,000 is one request in 400. A screen that needs 100 answers misses all of those failures 78 times in 100, so about 22 screens in 100 have to wait for one."),
    illustrative("The booking program, its 36,000 requests a second, and how often the two faulty cables fail. The second try of a failed request is extra work and is not counted in the 36,000."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerPath.md, and why.
CHANGES = [
    "The map has four storage ports and not two, because Dell's drawing has four and each path then has one cable of its own to go bad.",
    "The spec had to guess what happens when the ageing period ends. A Dell support article says that the path stays on the bench until then, and Dell's paper calls it a periodic reset, "
    "so the last step rests on Dell and not on a guess.",
    "Whether 1,000 is the limit PowerPath ships with is still open. The command reference has a page for it, and its text could not be read. The twin says that 1,000 comes from a sample screen.",
    "How many requests PowerPath counts before it judges a path was not found, so the twin gives no time between the second step and the third.",
    "The spec's 90 failures a second are also shown as screens that have to wait, because that is what a person at the desk would notice.",
]
