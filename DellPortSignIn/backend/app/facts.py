"""What the 802.1X twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Seconds the switch waits for an answer before it goes by the address: as found on an N3048P, and as set by its owner.
WAIT_SECONDS = 90
SHORT_WAIT = 10
#: The office in the story.
LAPTOPS = 70
SLOW_LAPTOPS = 8
SILENT = 25
STRANGERS = 5
DEVICES = LAPTOPS + SILENT + STRANGERS
#: When a laptop's sign-in program answers, in seconds after the cable goes in.
QUICK_SECONDS = 2
SLOW_SECONDS = 40

_ARTICLE = ("Dell how10775, 802.1X on Dell Networking switches", "https://www.dell.com/support/article/how10775")
_TIMER = ("Dell community, N3048P: decrease MAB failover timeout after dot1x",
          "https://www.dell.com/community/en/conversations/networking-general/n3048p-decrease-mab-failover-timeout-after-dot1x/647f975ef4ccf8a8dea52878")
_DOWN = ("Dell community, N3048P: missing the RADIUS fallback VLAN option",
         "https://www.dell.com/community/Networking-General/N3048P-Missing-the-radius-fallback-vlan-option/td-p/8194012/highlight/true")
_OS10 = ("Dell community, OS10: configuring MAC authentication and dot1x",
         "https://dell.com/community/en/conversations/networking-general/dell-emc-networking-os10-enterprise-configuring-mac-authentication-dot1x/65818784dac47011b36c68d6")
_METHODS = ("Microsoft, Understanding 802.1X authentication",
            "https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-server-2003/cc759077%28v=ws.10%29")
_SECURITY = ("Dell 000218833, SONiC: How to configure port security", "https://www.dell.com/support/kbdoc/en-ca/000218833/dell-networking-sonic-how-to-configure-port-security")

FACTS = [
    from_dell("A device on such a socket is \"disallowed from sending or receiving packets on the network until its identity can be verified.\" The switch carries the questions and answers between the device and a "
              "RADIUS server, the only kind of sign-in server that it works with here.", *_ARTICLE, "2027-01-01"),
    from_dell("The ways to sign in that the article lists include EAP-TLS and PEAP with MS-CHAPv2.", *_ARTICLE, "2027-01-01"),
    from_other("EAP-TLS works with certificates on the devices. PEAP with MS-CHAPv2 works with a user's password and is the easiest to set up.", *_METHODS, "2027-01-01"),
    from_dell("If the first RADIUS server stops answering, the switch turns to a second one, if one has been set up.", *_ARTICLE, "2027-01-01"),
    from_dell("On an N3048P the switch's log showed \"MAB timer (90) seconds expired for client\", and only then did the switch go by the device's address. The owner had measured about a minute and three quarters in all. The "
              "setting, guest-vlan-period, doesn't show in the ordinary list of settings.", *_TIMER, "2027-01-01"),
    from_dell("With the same setting at 10 seconds, devices that can't answer were let in by their address after about 10 seconds.", *_TIMER, "2027-01-01"),
    from_dell("On the N3048P, with software 6.5.4.18, there is no command that lets devices in while the server can't be reached. An N2048P had one. Dell's engineers said that it comes with software 6.6, which doesn't exist for "
              "the N3048P.", *_DOWN, "2027-01-01"),
    from_dell("On switches with OS10, going by the address \"doesn't look to be listed or supported\", a Dell moderator wrote.", *_OS10, "2027-01-01"),
    from_dell("Without any sign-in server a switch can also be told to let only known addresses speak on a socket. On SONiC this is called port security.", *_SECURITY, "2026-12-30"),
    worked_out("After 2 seconds 62 of 100 devices are in, and after 40 seconds 70. After 90 seconds it is 95, and the 5 strangers are outside. With a wait of 10 seconds the silent ones get in 80 seconds sooner, and the 8 slow "
               "laptops are taken for silent ones: 87 in and 13 outside."),
    illustrative("The office with 70 laptops, 25 printers and cameras and 5 strangers, all plugged in at the same moment. That a laptop answers after 2 seconds, and that 8 of them need 40. The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPortSignIn.md, and why.
CHANGES = [
    "The 8 slow laptops are there on every morning of the story and not only on the last but one, so that the same 100 devices are counted throughout. They answer after 40 seconds, an example. So 62 are in after 2 seconds and not 70.",
    "Whether a slow laptop is let in later, once its program runs, wasn't found on any page. The step with the short wait therefore counts at second 10 and says so.",
    "What happens to devices that are already in when the server stops wasn't found either. The step with the dead server is a morning on which everything is plugged in anew.",
    "No page gives the wait for the newer N3200 series or for SONiC. The 90 seconds are said to be from an N3048P.",
]
