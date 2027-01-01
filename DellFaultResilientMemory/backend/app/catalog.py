"""What there is to choose around Fault Resilient Memory, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("mode", "Memory setting", "What is kept twice.", "Changing it means starting the server again", ["setting", "footing", "copy"],
             option("optimizer", "Nothing twice", "How a server is delivered.", "All the memory can be used. One bad spot in the wrong place stops everything."),
             option("frm-eighth", "An eighth as a copy", "12.5% of the memory.", "448 of 512 GB can be used. Protects the hypervisor."),
             option("frm-quarter", "A quarter as a copy", "25% of the memory.", "384 of 512 GB can be used. Leaves room to let a few machines in."),
             option("frm-numa", "A part at each processor", "The second mode on newer servers.", "The hypervisor finds protected memory close to every processor.")),
    category("dimms", "Number of memory modules", "It decides whether the setting is offered.", "Eight or sixteen a processor on the R960", ["memory"],
             option("eight", "Eight a processor", "One for each channel.", "The setting works."),
             option("twelve", "Twelve a processor", "Some channels with one, some with two.", "The setting isn't offered."),
             option("sixteen", "Sixteen a processor", "Two for each channel.", "The setting works, and there is twice the memory.")),
    category("software", "The program underneath", "It has to know where the protected part is.", "Dell names VMware vSphere 5.5 or later", ["hypervisor"],
             option("esxi-enterprise", "VMware, one of the larger licenses", "vSphere Enterprise or Enterprise Plus.", "It moves into the protected part by itself."),
             option("esxi-smaller", "VMware, a smaller license", "Costs less.", "It doesn't use the protected part, so the copy would be paid for in vain.")),
    category("guests", "Machines in the protected part", "They can be let in one by one.", "Only as many as there is room for", ["machines", "footing"],
             option("none-inside", "None", "The usual case.", "Every guest carries its own risk."),
             option("one-inside", "One that matters", "It is marked in its own settings.", "It must be switched off for the change. Shown by Lenovo with the same technique.")),
    category("second-server", "A second server", "What helps the guests.", "It starts a lost machine again. It doesn't keep it running", ["machines"],
             option("restart-elsewhere", "Start lost machines elsewhere", "A cluster does that by itself.", "A few minutes of standing still, for one machine or for forty."),
             option("alone", "One server alone", "Cheapest.", "Somebody has to start lost machines by hand.")),
]
