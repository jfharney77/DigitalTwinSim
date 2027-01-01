"""What the OpenManage Ansible twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story's fleet.
SERVERS = 200
DIFFERENT = 35
AWAY = 5
#: Published defaults.
AT_ONCE = 5
WAIT_MINUTES = 1200 // 60

_KB = ("Dell KB 000177308, OpenManage Ansible Modules", "https://www.dell.com/support/kbdoc/en-au/000177308/dell-emc-openmanage-ansible-modules")
_BIOS = ("Ansible documentation, dellemc.openmanage.idrac_bios",
         "https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_bios_module.html")
_INTRO = ("Ansible documentation, Ansible playbooks", "https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_intro.html")
_ORDER = ("Ansible documentation, Controlling playbook execution",
          "https://docs.ansible.com/projects/ansible/latest/playbook_guide/playbooks_strategies.html")
_CODE = ("Dell's project page for the modules on GitHub", "https://github.com/dell/dellemc-openmanage-ansible-modules")
_NEWS = ("Release notes of the modules on GitHub", "https://github.com/dell/dellemc-openmanage-ansible-modules/releases")
_LIST = ("Ansible documentation, the dellemc.openmanage collection",
         "https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/index.html")
_ATTRIBUTES = ("Ansible documentation, dellemc.openmanage.idrac_attributes",
               "https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_attributes_module.html")
_USER = ("Ansible documentation, dellemc.openmanage.idrac_user",
         "https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_user_module.html")

FACTS = [
    from_dell("Free modules under the GPL v3 licence that set up and update PowerEdge servers through iDRAC and OpenManage Enterprise, with nothing installed on the server.", *_KB, "2026-12-30"),
    from_other("\"Most Ansible modules check whether the desired final state has already been achieved and exit without performing any actions if that state has been achieved.\" The same page warns: "
               "\"not all playbooks and not all modules behave this way.\"", *_INTRO, "2026-12-30"),
    from_other("The BIOS module can be run as a trial. Unless the file says otherwise it applies changes at once, which restarts the server. The other choices are the next restart or a "
               "time window.", *_BIOS, "2026-12-30"),
    from_other(f"The BIOS module waits up to 1,200 seconds, or {WAIT_MINUTES} minutes, for a change to finish.", *_BIOS, "2026-12-30"),
    from_other("Resetting the whole BIOS \"will always report as changes found\". Running that twice does it twice.", *_BIOS, "2026-12-30"),
    from_other(f"Ansible works on {AT_ONCE} servers at a time unless it is told another number.", *_ORDER, "2026-12-30"),
    from_other("Covered: iDRAC9 from firmware 7.10.90.00 and iDRAC10 from 1.20.50.50, and OpenManage Enterprise 4.2, 4.4 and 4.5. Dell's own article still names iDRAC 7, 8 and 9.", *_CODE, "2026-12-30"),
    from_other("Version 11.0.1 came out on 14 December. It repairs a trial run that was not safe in one function for disks, and a wait that was ignored when a change was applied at once.", *_NEWS, "2026-12-30"),
    from_other("Separate modules set the BIOS, the users, the network and the firmware, and one add-on takes the list of servers from OpenManage Enterprise.", *_LIST, "2026-12-30"),
    worked_out(f"{DIFFERENT} servers at {AT_ONCE} a time are {DIFFERENT // AT_ONCE} rounds. {SERVERS} servers are {SERVERS // AT_ONCE} rounds, and at up to {WAIT_MINUTES} minutes each that is "
               f"{SERVERS // AT_ONCE * WAIT_MINUTES // 60} hours at the longest."),
    from_other("Time servers and other settings of iDRAC, the small computer that looks after the server, have a module of their own. Its page names no restart of the server.", *_ATTRIBUTES, "2026-12-31"),
    from_other("The module for accounts works on iDRAC too, and its page names no restart either.", *_USER, "2026-12-31"),
    illustrative(f"The {SERVERS} servers, the {DIFFERENT} that differ, the {AWAY} that cannot be reached, the five lines of the file, and that every difference is one that takes a restart."),
]

#: What was built differently from product_specs/DellOpenManageAnsible.md, and why.
CHANGES = [
    "A sixth step was added: the file is put right, tried out first, and told to wait for the next restart. The spec names these as the remedy and shows neither.",
    "The spec asked how many servers Ansible works on at once. It is five unless told otherwise, and the twin now says so beside steps 2 and 5: a mistake reaches everyone, but in rounds, and can be stopped.",
    "The spec asked which servers are covered. Dell's project page lists iDRAC9 and iDRAC10 with a lowest firmware for each; Dell's own article is older and stops at iDRAC9.",
    "The rule that a second run changes nothing is now read from Ansible's own pages. They say most modules keep it, and give no list. One Dell module says it never does: a full reset of the BIOS.",
    "What the BIOS module does when it is run again while a change is still waiting for a restart was not found. The panel only says that the server still differs, which holds either way.",
]
