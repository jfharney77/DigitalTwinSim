"""What the port mirroring twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The line in the story, and the port where the copies leave, in Gb/s. Illustrative.
LINE_GBPS = 10
LANES = 2
SAME_PORT, FAST_PORT = 10, 25
#: What runs in each direction in the quiet morning, at half load and in the busy hour. Illustrative.
QUIET, HALF, BUSY = 3, 5, 8

_READ = "2027-01-01"
_OS10 = ("Dell OS10 User Guide 10.5.1 for the MX9116n, page 555 (copy at manualowl.com)", "https://www.manualowl.com/m/Dell/MX9116n/Manual/591707?page=555")
_OS9 = ("Dell article 000118038, port monitoring on OS9", "https://www.dell.com/support/kbdoc/en-in/000118038/dell-networking-powerswitch-os9-poortbewaking-configureren?lang=en")
_CUMULUS = ("NVIDIA Cumulus Linux 4.3 guide, SPAN and ERSPAN",
            "https://docs.nvidia.com/networking-ethernet-software/cumulus-linux-43/Monitoring-and-Troubleshooting/Network-Troubleshooting/SPAN-and-ERSPAN")
_EXTREME = ("Extreme Networks SLX-OS guide, Port Mirroring", "https://documentation.extremenetworks.com/slxos/SW/20xx/monitoring/GUID-0E72472D-A648-4470-BB57-AC67DC058B81.shtml")
_CISCO = ("Cisco community, port span monitor and full duplex, 2002", "https://community.cisco.com/t5/other-security-subjects/port-span-monitor-and-full-duplex-issue/td-p/105537")
_S4100 = ("Dell article 000228204, S4100 with VLT and port mirroring, changed 3 February 2026", "https://www.dell.com/support/kbdoc/en-uk/000228204/&")
_THREAD = ("Dell community, port mirroring of a port channel on an S4148T",
           "https://www.dell.com/community/en/conversations/networking-general/port-mirroring-of-port-channel-s4148t/6800baf4d6362f7d56aaa421")

FACTS = [
    from_other("On OS10, \"The switch forwards a copy of incoming and outgoing traffic from one port to another port for further analysis.\" The direction is set with \"both | rx | tx\": both, incoming or outgoing.",
               *_OS10, _READ),
    from_other("The port for the copies has to be on the same switch, and nothing else may be set on it.", *_OS10, _READ),
    from_dell("The older OS9 has the same three directions. \"There may only be one destination port in a monitoring session\", and several sources.", *_OS9, _READ),
    from_other("\"Mirrored traffic is not guaranteed. If the MTP is congested, mirrored packets might be discarded.\" The MTP is the port where the copies leave. \"The original packet is still switched.\" Written about Cumulus Linux, "
               "another system for switches.", *_CUMULUS, _READ),
    from_other("When a 40G port is copied to a 10G one, \"the 10G port drops traffic that exceeds the 10G rate\". Another maker's switches.", *_EXTREME, _READ),
    from_other("A line of 100 Mb/s with both directions in use brings 200 to the port that listens, which then drops at least half. Short bursts can be lost even below that.", *_CISCO, _READ),
    from_dell("On the S4112, S4128 and S4148 models, mirroring on a switch that belongs to a VLT pair can bring the link between the two down, and then traffic is lost. A restart helps for a time, and there is no lasting repair. Dell "
              "says to switch mirroring off or to use an S5200.", *_S4100, _READ),
    from_dell("On OS10 a bundle of two cables can be copied as one source. In a pair of switches each needs its own session and its own listener, unless the remote kind is used.", *_THREAD, "2026-12-30"),
    worked_out("Both directions of a 10 Gb/s line make 20 Gb/s. At half load they are 10, and they just fit. With 8 in each direction they are 16, and 6 of the 16 are missing: 37.5% of the copy. A port of 25 Gb/s takes all 20. Four such lines make 80."),
    illustrative("A line of 10 Gb/s, equally busy in both directions, and an even flow without bursts. With bursts, packets go missing a little before the port is full."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPortMirroring.md, and why.
CHANGES = [
    "The spec had from memory that OS10 knows the same three directions as OS9. It is now read, in a copy of the OS10 guide.",
    "What happens to the copies that don't fit is now read in two makers' guides, and that the original is still sent in one. Dell's own pages don't say it, and the facts name whose words they are.",
    "Whether a PowerSwitch counts the copies it couldn't send was not found, so the twin doesn't say where to look it up.",
    "The steps for one direction and for the faster port are drawn with the same busy hour, so that only the setting or the port differs.",
    "The warning about the S4100 models stands in the facts and the options, and isn't a step.",
]
