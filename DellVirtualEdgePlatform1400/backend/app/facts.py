"""What the Virtual Edge Platform 1400 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The largest model's cores, and the smaller sizes.
CORES = 16
SIZES = (4, 8, 16)

#: Cores each program wants on a quiet day, and the firewall's wish in an attack. Example figures.
WAY, FIREWALL, FASTER = 4, 6, 4
QUIET = (WAY, FIREWALL, FASTER)
ATTACK = 10

_SHEET = ("Dell Virtual Edge Platform 1400 spec sheet, March 2024",
          "https://delltechnologies.com/asset/en-us/products/networking/technical-support/dell-virtual-edge-platform-1400-specsheet.pdf")
_OVERVIEW = ("Dell EMC VEP solution overview",
             "https://www.delltechnologies.com/asset/da-dk/products/networking/briefs-summaries/dell-emc-vep-solution-overview.pdf")
_SHOP = ("Dell shop, Virtual Edge Platform 1400", "https://www.dell.com/en-us/shop/povw/virtual-edge-platform-1400")
_VMWARE = ("VMware vSphere 7.0, resource management",
           "https://docs.vmware.com/en/VMware-vSphere/7.0/com.vmware.vsphere.resmgmt.doc/GUID-14102AB7-2CF9-42E3-9642-3EB6629EF530.html")

FACTS = [
    from_dell("Four sizes with 4, 4, 8 and 16 cores and 8, 8, 16 and 32 GB of memory. All use Intel Atom C3000 processors.", *_SHEET, "2026-12-30"),
    from_dell("Six sockets of 1 Gb/s and two of 10 Gb/s. The smallest, the VEP1420N, has four of 1 Gb/s and no fan.", *_SHEET, "2026-12-30"),
    from_dell("The largest draws 40 W typically and 50 W at most. The box is 20.8 x 20.0 x 5.2 cm and works in rooms of 0 to 40 °C.", *_SHEET, "2026-12-30"),
    from_dell("Versa's FlexVNF is put on in the factory, and its licence comes from Versa. Adtran's Ensemble Connector and VMware vSphere are tested on it too. "
              "KVM and ESXi are supported.", *_SHEET, "2026-12-30"),
    from_dell("Such boxes take on \"SD-WAN and Virtual Network Functions such as WAN optimization, load-balancers and firewalls to replace legacy routers\", with \"access to "
              "dozens of third-party VNFs\".", *_OVERVIEW, "2026-12-30"),
    from_dell("\"A high-value open compact uCPE optimized to host VNFs.\" The page gives no price and says to contact sales. It has no notice of an end of sale.", *_SHOP, "2026-12-30"),
    from_other("A program can be given a reserved part of the machine, an upper limit, or a larger share than its neighbours. So both ways of sharing on this page can be set up.",
               *_VMWARE, "2026-12-30"),
    worked_out("4, 6 and 4 cores are 14 of 16. If the firewall wants 10, the three want 18, which is 2 more than there are. It takes its 10, the other two share 6 and get 3 "
               "each, three quarters of what they need."),
    illustrative("How many cores each program wants, and that the firewall goes first when they are shared by need. The core or so that the sharing program needs for "
                 "itself is left out."),
    illustrative("That the box replaces three devices. Dell speaks of replacing old routers and gives no number."),
    from_other("A firewall sold as a program handles more with more cores: 3 Gb/s with 2, 5 with 4, 10 with 8 and 17 with 16. These are Palo Alto Networks' figures for its VM-Series in Amazon's cloud, not on this box.",
               "Palo Alto Networks, VM-Series on AWS, performance and capacity", "https://docs.paloaltonetworks.com/vm-series/11-0/vm-series-performance-capacity/vm-series-performance-capacity/vm-series-on-aws-performance-and-capacity", "2026-12-31"),
    illustrative("That each of the three programs here does as much less as it has fewer cores."),
    illustrative("The shop, the attack, and the two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellVirtualEdgePlatform1400.md, and why.
CHANGES = [
    "A sixth step repeats the attack with fixed shares. The spec left open how the cores are shared, and VMware's page says that both ways can be set.",
    "The first program is started from the box's own disk and not sent, because Dell's sheet says that Versa's is loaded in the factory.",
    "The spec's question was about the attack, which comes after the signature step. The question here asks what must travel to the shop for a firewall.",
    "The comparison of 75 with 40 watts was left out, because the 25 watts of an old device were a guess.",
    "What the box costs with three licences stays open. Dell gives no price for it.",
]
