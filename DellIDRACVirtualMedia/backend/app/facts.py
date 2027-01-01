"""What the iDRAC Virtual Media twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The disc, and the two roads it can take, in megabits a second.
DISC_GB = 6
HOME_MBPS = 20
HALL_MBPS = 800
#: The lid is shut after this many minutes.
LID_SHUT_AT = 20
#: A single square of the drawn drive.
GB_PER_SQUARE = 0.1
#: How long "Boot to Network ISO" holds a disc unless told otherwise.
NETWORK_ISO_HOURS = 18
#: The row of new servers on the use-case page.
ROW = 10

_HOW = ("Dell support, How to use the Virtual Media function on iDRAC6, iDRAC7, iDRAC8 and iDRAC9",
        "https://www.dell.com/support/kbdoc/en-us/000124001/using-the-virtual-media-function-on-idrac-6-7-8-and-9")
_TROUBLE = ("Dell support, Virtual Media troubleshooting on iDRAC9", "https://www.dell.com/support/kbdoc/en-ee/000185550/idrac-virtual-media-troubleshooting")
_FILM = ("Dell support film, How to create, mount and troubleshoot virtual media in iDRAC",
         "https://www.dell.com/support/contents/en-in/videos/videoplayer/how-to-create-mount-and-troubleshoot-virtual-media-in-idrac/6329413976112")
_TEN = ("Dell support, Support for Integrated Dell Remote Access Controller 10 (iDRAC10)", "https://www.dell.com/support/kbdoc/en-us/000348267")
_FORUM = ("Dell Community, Virtual console iDRAC mount ISO with slow connection",
          "https://www.dell.com/community/en/conversations/rack-servers/virtual-console-idrac-mount-iso-with-slow-connection/647f9c8ef4ccf8a8de0b1c2f")
_LOST = ("Dell support, ISO files mounted using Remote File Share may get unmounted",
         "https://www.dell.com/support/kbdoc/en-us/000226733/14g-iso-file-mounted-using-remote-file-share-may-get-unmounted")

FACTS = [
    from_dell("A drive or an image file on your own computer is passed through to the server as a CD or a USB stick, and the server can start from it.", *_HOW, "2026-12-30"),
    from_dell("Virtual media \"disconnects when the Virtual Console disconnects\". The virtual console is the window with the server's screen.", *_TROUBLE, "2026-12-30"),
    from_dell("\"As soon as you disconnect from the virtual console, the media will also be disconnected.\"", *_FILM, "2026-12-30"),
    from_dell("A remote file share, which is a file on another computer in the network, \"stays connected until disconnected on purpose\".", *_TROUBLE, "2026-12-30"),
    from_dell("A third way, Boot to Network ISO, lets go after a set time. \"Default is 18 hours\".", *_TROUBLE, "2026-12-30"),
    from_dell("\"Once you have finished the installation, Dell Technologies recommends disconnecting the virtual media.\"", *_HOW, "2026-12-30"),
    from_dell("Virtual media need an Enterprise or Datacenter licence, on the newest servers with iDRAC10 as well.", *_TEN, "2026-12-30"),
    from_dell("In 2022 the owner of an old R420 saw at most about 10 megabits a second. A Dell moderator answered that servers up to the 13th generation have a socket of 100 megabits for the iDRAC, and "
              "another advised keeping the file on a share near the server.", *_FORUM, "2026-12-30"),
    from_dell("A share isn't free of trouble either. With an iDRAC9 on a shared network port and a file on an Apache web server, the disc may drop out now and then.", *_LOST, "2026-12-30"),
    worked_out("6 GB are 48,000 megabits. At 20 a second that is 2,400 seconds, or 40 minutes. At 800 a second it is one minute. Ten servers from the laptop, one after the other, take 6 hours and 40 "
               "minutes. By way of the share it is 40 minutes once and then ten."),
    illustrative("The disc of 6 GB, the home line of 20 megabits a second, the 800 in the data centre, the twenty minutes, and the two customers. The twin also takes it that the server reads the whole "
                 "disc once. An installer may read only a part, and then every time here is shorter."),
]

#: What was built differently from product_specs/DellIDRACVirtualMedia.md, and why.
CHANGES = [
    "A sixth step was added, the next morning, because the price of the share is a disc that is still in the drive.",
    "The spec left open whether a short break in the line ends the session. Dell's pages speak only of closing the window, so the twin does too, and says that the rest isn't written there.",
    "Whether an installer reads the whole disc, and how fast the newest iDRAC is with virtual media, wasn't found. Both are marked as assumptions.",
    "Dell's page on iDRAC10 adds that the newest servers have the function, with the same licences.",
    "The first article, the forum thread and the page on lost shares came from stored copies, of 27 October 2026, 1 October 2026 and an unknown day.",
]
