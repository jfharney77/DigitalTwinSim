"""What the SN5610 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

CAGES = 64
CAGE_GBPS = 800
MAX_PORTS = 256
#: One buffer for every port, in MB.
BUFFER_MB = 160
#: The twin's setting: a port may hold up to ALPHA times what is still free.
ALPHA = 1.0
#: MB that pile up in a millisecond when two 800 Gb/s senders aim at one 800 Gb/s port.
PILE_MB_PER_MS = CAGE_GBPS / 8

_SHEET = ("Dell PowerSwitch SN5610 spec sheet, at a reseller", "https://cdn.blueally.com/netsolutionworks/datasheets/powerswitch-sn5610-spec-sheet.pdf")
_SN5600 = ("NVIDIA Spectrum SN5600 data sheet, on Dell's site",
           "https://www.delltechnologies.com/asset/en-us/products/networking/technical-support/nvidia-spectrum-sn5600-datasheet.pdf")
_INTRO = ("NVIDIA SN5000 hardware manual, Introduction", "https://networking-docs.nvidia.com/sn5000hw/introduction")
_SPEC = ("NVIDIA SN5000 hardware manual, Specifications", "https://networking-docs.nvidia.com/sn5000hw/specifications")
_ONYX = ("NVIDIA Onyx user manual, Shared Buffers", "https://networking-docs.nvidia.com/onyxum/3103100/shared-buffers")
_ANSIBLE = ("Dell Enterprise SONiC modules for Ansible, QoS buffers",
            "https://docs.ansible.com/projects/ansible/latest/collections/dellemc/enterprise_sonic/sonic_qos_buffer_module.html")
_CUMULUS = ("NVIDIA Cumulus Linux 5.19, Quality of Service",
            "https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-519/Layer-1-and-Switch-Ports/Quality-of-Service/")
_SHOP = ("Dell shop, PowerSwitch SN5610", "https://www.dell.com/en-us/shop/ipovw/powerswitch-sn5610")

FACTS = [
    from_other("64 cages of 800 Gb/s in 2U, two small 25 Gb/s ports, and a \"fully shared 160 megabyte\" packet buffer. This is Dell's sheet, read at a reseller.",
               *_SHEET, "2026-12-29"),
    from_dell("\"A fully shared and monolithic packet buffer across all ports\", 160 MB, said of the SN5600, which has the same chip.", *_SN5600, "2026-12-29"),
    from_other("A queue may grow while it is smaller than a set number, called alpha, times the space still free in the pool. Alpha runs from 1/128 to 64, and that "
               "older system set most ports to 8.", *_ONYX, "2026-12-29"),
    from_other("Dell's own network software has the same kind of setting for a buffer, a \"dynamic threshold\" from -6 to 3. The page does not say what is set at the factory.",
               *_ANSIBLE, "2026-12-29"),
    from_other("NVIDIA's network software gives all of the buffer to one pool by default. It can also mark data early by how much of the shared buffer is in use.", *_CUMULUS, "2026-12-29"),
    from_other("At most 256 ports: a cage splits in two or in four.", *_INTRO, "2026-12-27"),
    from_other("Four power supplies, of which two may fail, five fans, of which one may, and 200 to 240 V only.", *_SHEET, "2026-12-29"),
    from_other("900 W typical with copper cables, 2.08 kW with 64 optical modules. NVIDIA allows a room of up to 35 °C; Dell's sheet says 40 °C.", *_SPEC, "2026-12-29"),
    from_dell("Sold through Dell's sales desk, with no price shown.", *_SHOP, "2026-12-27"),
    worked_out("With n ports jammed and alpha a, each settles at 160 × a / (1 + n × a) MB. With a wall down the middle, 80 takes the place of 160."),
    worked_out("Two senders at 800 Gb/s into one port of 800 Gb/s leave 800 Gb/s over. That is 100 MB in every millisecond."),
    illustrative("Alpha of 1 on every port, the whole 160 MB in one pool with nothing set aside, and which ports jam. The switch with a wall is drawn for comparison. "
                 "It is no product."),
]

#: What was built differently from product_specs/DellPowerSwitchSN5610.md, and why.
CHANGES = [
    "What Dell sets alpha to on this switch, and how much of the 160 MB is set aside before sharing starts, was not found. The twin uses an alpha of 1 and says so. The "
    "older system of the same maker used 8 on most ports, so 8 is one of the choices in the panel.",
    "The spec's data sheet is Dell's but was read on a reseller's site, so its numbers are marked as not read from Dell.",
    "The panel can also put the other jammed ports on the first port's own side of the wall. There the wall is worse than one pool every time.",
]
