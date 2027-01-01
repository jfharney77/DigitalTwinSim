"""What the System Lockdown Mode twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The invented hall, and one evening of maintenance in it.
SERVERS = 50
DONE, WAITING, FORGOTTEN = 32, 16, 2
UPDATES_A_YEAR = 4

_KB = ("Dell, iDRAC9: How to enable and disable lockdown mode", "https://www.dell.com/support/kbdoc/en-us/000135182/idrac9-how-to-enable-and-disable-lockdown-mode")
_ARTICLE = ("Dell, iDRAC9 System Lockdown: Preventing Unintended Server Changes", "https://www.dell.com/en-us/infohub/articles/idrac9-system-lockdown-preventing-unintended-server-changes")
_TEN = ("Dell, iDRAC10 Security Configuration Guide, System Lockdown Mode",
        "https://www.dell.com/support/manuals/en-us/idrac10-lifecycle-controller-v1-xx-series/idrac10_1.xx_scg/system-lockdown-mode?guid=guid-831c49a1-6c95-41ef-9eb9-644ca7cd3929&lang=en-us")
_VCENTER = ("Dell, OpenManage Integration for VMware vCenter: How to configure System Lockdown Mode",
            "https://www.dell.com/support/kbdoc/en-in/000191983/openmanage-integration-for-vmware-vcenter-konfigurieren-des-systemsperrmodus?lang=en")
_READ = "2026-12-30"

FACTS = [
    from_dell("The lock \"is applicable to both configuration and firmware updates\". When it is on, \"any attempt to change the system configuration is blocked\", and critical ones give an error message.", *_TEN, _READ),
    from_dell("\"Actions such as updating firmware are no longer possible\" while it is on.", *_VCENTER, _READ),
    from_dell("\"Even those with full admin privileges are limited to read-only access\", unless the lock is taken off first. Users can't be added or removed, and older firmware can't be put back.", *_ARTICLE, _READ),
    from_dell("Still allowed: switching on, off and restarting, the power limit, making a server blink, diagnosis, and the exchange of a broken part.", *_KB, _READ),
    from_dell("Not stopped either: \"all Vendor tools that have direct access to the device\", such as those for RAID cards and NVMe drives that run inside the server's own operating system.", *_TEN, _READ),
    from_dell("Some network cards keep the lock themselves, so that a program in the operating system can't change their firmware.", *_ARTICLE, _READ),
    from_dell("It goes on and off without a restart. Dell suggests taking it off when maintenance starts and putting it on when it ends. Changes outside that time can raise an alert in the log.", *_ARTICLE, _READ),
    from_dell("It needs an iDRAC Enterprise or Datacenter licence, and an account with the rights to control and configure the system.", *_TEN, _READ),
    from_dell("The lock is described in the guide for iDRAC10 as well as in the articles on iDRAC9.", *_TEN, _READ),
    worked_out(f"{SERVERS} servers with {UPDATES_A_YEAR} updates a year are {SERVERS * UPDATES_A_YEAR} times off and {SERVERS * UPDATES_A_YEAR} times on again. If one in a hundred is forgotten, that makes {SERVERS * UPDATES_A_YEAR // 100} a year."),
    illustrative(f"The {SERVERS} servers, the script at night, the update, and the evening on which {DONE} are done, {WAITING} have to wait and {FORGOTTEN} are left open. The two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellIDRACLockdown.md, and why.
CHANGES = [
    "The spec put the claim on the night with the wrong script. The signature step is now the one after it, on which the right update gets the same error, because only the two together show that the lock doesn't ask why.",
    "The lock doesn't stop everything. Dell's guide for iDRAC10 says that tools of the part makers that run in the operating system still work. So the map has a block for what gets past it, and the test only speaks of commands that go through iDRAC.",
    "A step was added at the end: the same script comes back and finds the two servers that were left open.",
    "The question about iDRAC10 is settled: the mode is there too.",
    "Open: whether Dell's own update programs take the lock off and put it on again by themselves. The pages read don't say so, and the page counts it as work for people.",
]
