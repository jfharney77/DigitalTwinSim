"""What the switch MTU twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The largest packet that OS10 lets through when nobody has set anything, before and since release 10.5.4.4.
OLD_DEFAULT = 1_532
NEW_DEFAULT = 9_216
#: Packet sizes a server can be set to.
LARGE = 9_000
SMALL = 1_500
#: The two heads in every packet of a file, in bytes, and the two in a ping.
FILE_HEADS = 40
PING_HEADS = 28
#: The file in the story, and the two equal ways it takes. Illustrative.
FILE_MB = 1_000
WAYS = 2

_OS10 = ("Dell article 000228459, OS10: introduction to MTU configuration", "https://www.dell.com/support/kbdoc/en-au/000228459/os10-mtu")
_POWERSTORE = ("Dell article 000124926, PowerStore alerts on network MTU", "https://dell.com/support/kbdoc/000124926")
_ME5 = ("Dell Community, PowerVault, ping testing jumbo frames",
        "https://www.dell.com/community/en/conversations/powervault/ping-testing-jumbo-frames-not-behaving-as-expected/6b045e43328d50c45ea91b4c")
_COUNTER = ("Dell Community, networking, packets dropped above MTU", "https://www.dell.com/community/en/conversations/networking-general/packets-dropped-mtu/647f46b1f4ccf8a8deed560f")
_HOLE = ("RFC 2923, TCP problems with path MTU discovery", "https://datatracker.ietf.org/doc/rfc2923/")
_FORTY = ("RFC 879, the TCP maximum segment size", "https://www.rfc-editor.org/rfc/rfc879")

FACTS = [
    from_dell("\"The default MTU value is 9216 bytes starting from Release 10.5.4.4. Previously, it was 1532 bytes.\" MTU, short for maximum transmission unit, is the largest packet that a port lets through.", *_OS10, "2027-01-01"),
    from_dell("After an update to that release, ports that nobody ever set take the new figure. The article was last changed on November 7, 2025.", *_OS10, "2027-01-01"),
    from_dell("\"If the MTU is set too low, larger packets are dropped\". Cutting them into pieces \"is not supported on most Dell Power Switches\". The S4200-ON and the S5148-ON are named as exceptions.", *_OS10, "2027-01-01"),
    from_dell("A VLAN, which is a network inside the network, takes the smallest figure set on it or on any of its ports.", *_OS10, "2027-01-01"),
    from_dell("PowerStore, one of Dell's storage boxes, tests its own networks with two pings. When the small one comes back and the one of full size doesn't, it raises an alert. Dell says that usually a switch port on the way is set too "
              "low.", *_POWERSTORE, "2027-01-01"),
    from_dell("On a PowerVault ME5 a ping of 8,972 bytes that must not be cut comes back, and one of 8,973 doesn't. A customer measured it.", *_ME5, "2027-01-01"),
    from_dell("Some older switches of another Dell family have a counter for it, \"Received packets dropped > MTU\". It was seen on an N4032F and an N2048. On OS10, Dell's sample of an interface's counters has a line called giants, and the "
              "article doesn't say what it counts.", *_COUNTER, "2027-01-01"),
    from_other("The same trouble is known from networks at large. Small packets get through, so \"pings and some interactive TCP connections to the destination host work\", and the first large packet makes the connection hang.", *_HOLE,
               "2027-01-01"),
    from_other("A packet of a file carries its own size minus 40 bytes, for two heads of 20 bytes each.", *_FORTY, "2027-01-01"),
    worked_out("1,000 MB are 111,608 packets of 9,000 bytes, with 8,960 bytes of the file in each, or 684,932 packets of 1,500 with 1,460 in each. That is 6.1 times as many. A ping has 28 bytes of heads, so 9,000 less 28 are 8,972."),
    illustrative("A file of 1,000 MB, half of it over each of two switches, both on a release before 10.5.4.4 where the largest packet is 1,532 unless somebody sets it. A small ping of 60 bytes. Only the first attempt is shown. In life the server sends the lost "
                 "packets again, and they are lost again. That finding the box, signing in and listing a disk are small packets is taken from that, and no page says it for storage in "
                 "particular. The two customers are made up too."),
]

#: What was built differently from product_specs/DellSwitchMTU.md, and why.
CHANGES = [
    "A step with the large ping was added after the signature step, because it is the answer to the question and the only test in the story that finds the fault.",
    "The spec asked whether a switch counts what it drops. A forum thread shows such a counter on two older switches of the N family. For OS10 Dell's article only shows a line called giants in a sample and doesn't explain it, so the twin "
    "says no more than that.",
    "That a switch sends no message back when it drops a packet isn't said in so many words on Dell's pages. They say that larger packets are dropped and that most of these switches can't cut them. PowerStore has to compare two pings "
    "to find out, which fits. The twin says that the server isn't told.",
    "The sizes of the heads, which the spec had from memory, are now read in RFC 879 or worked out from the measured 8,972.",
]
