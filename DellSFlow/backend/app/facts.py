"""What the sFlow twin rests on, and how each thing is known.

The sample rates are Dell's. That the error depends on the number of samples is from
sFlow.org, and the formula is from a statistics course. The line and its traffic are made up.
"""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The line in the story: its speed, the size of a packet, and the backup's true part of the traffic.
LINE_GBPS = 10
PACKET_BYTES = 1000
BACKUP = 0.70
#: OS10 looks at one packet in this many, and sends this many bytes of it.
RATE = 32_768
HEADER_BYTES = 128
#: The stranger's packets, and fewer samples than this say nothing in the panel.
STRANGER = 20
TOO_FEW = 30

_RATE = ("Dell OS10 User Guide for the S4128F-ON at Manual Owl, page 783", "https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591960?page=783")
_HEADER = ("Dell OS10 User Guide for the S4128F-ON at Manual Owl, page 782", "https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591960?page=782")
_COLLECT = ("Dell OS10 User Guide for the S4128F-ON at Manual Owl, page 781", "https://www.manualowl.com/m/Dell/PowerSwitch-S4128F-ON/Manual/591960?page=781")
_SONIC = ("Dell support, Dell Networking SONiC sFlow configuration", "https://www.dell.com/support/kbdoc/en-us/000218295/dell-networking-sonic-sflow-configuration")
_BASICS = ("sFlow.org, Packet sampling basics", "https://sflow.org/packetSamplingBasics/")
_ERROR = ("Emory University, Confidence intervals for proportions", "https://math.oxford.emory.edu/site/math117/confidenceIntervalsProportions/")

FACTS = [
    from_other("OS10, one of the two systems on Dell's switches, takes one packet in 32,768 if nothing is set. It can be set from 4,096 to 65,535.", *_RATE, "2026-12-30"),
    from_other("128 bytes of the packet are sent on if nothing is set, and from 64 to 256 can be chosen. The switch also sends its counters at a steady interval.", *_HEADER, "2026-12-30"),
    from_other("sFlow is off until it is switched on, for one port or for all. The samples can go to two collecting computers at most.", *_COLLECT, "2026-12-30"),
    from_dell("On Dell's switches with SONiC the usual rate follows the port's speed: 1 in 10,000 at 10G and 1 in 100,000 at 100G. \"It is recommended not to change the sFlow sampling rate.\"", *_SONIC, "2026-12-30"),
    from_other("\"The accuracy of measurements doesn't depend on the total number of frames\". It depends on the number of samples. The packets are picked at random, so that a steady beat in the traffic can't hide.", *_BASICS, "2026-12-30"),
    from_other("The error, 19 times out of 20, is 1.96 times the root of p times 1 minus p, divided by the number of samples, where p is the share.", *_ERROR, "2026-12-31"),
    worked_out("10 Gb/s in packets of 1,000 bytes are 1.25 million packets a second. 1,000 samples at 1 in 32,768 take 32.8 million packets, or 26 seconds. The error is 9.0 points with 100 samples, 2.8 with 1,000 and 0.9 with 10,000."),
    worked_out("38 samples a second of 128 bytes are about 0.04 Mb/s, before the samples are wrapped for the journey. 20 packets are seen with a chance of about 20 in 32,768, once in 1,638 such nights."),
    illustrative("The line: 10 Gb/s and full, packets of 1,000 bytes, 70% of them backup, and the stranger with 20 packets. In the panel, fewer than 30 samples count as no answer."),
]

#: What was built differently from product_specs/DellSFlow.md, and why.
CHANGES = [
    "The question on the tour asks how close the answer is after half a minute, because the signature stop follows directly after it. The spec's question about a single message is answered on the last stop.",
    "The spec asked whether it is every 32,768th packet or one at random. sFlow.org says at random; Dell's OS10 guide speaks only of packets skipped. The twin counts with chance and says so.",
    "The spec gives 20 seconds for the switch's counters. The OS10 page says 30, a display in another OS10 guide says 20, and SONiC uses 20, so no figure is shown.",
    "The shares are kept to one decimal, so that the three rows add to 100.",
]
