"""Management map of the Dell Pro 14 Premium (PA14260), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 64 coordinate space that the frontend renders as SVG.
Geometry is stylized — a mental model of who can reach what, not a board
layout (project scope guardrail).

The drawing reads left to right, from the IT technician to the laptop. On
the left, outside the laptop: the technician's console, the management
server, and the home router. On the right, the laptop, drawn as two bands
that share almost nothing. The top band is the host: the processor cores,
the memory, the SSD, Windows, and the optional 5G modem that only Windows
can drive. The bottom band is what stays awake on standby power: the
management engine that runs Intel AMT, its firmware flash, the embedded
controller, the AC adapter and the battery.

Exactly two regions span both bands, and they are the twin's argument in
space: the Wi-Fi card on the network side and the screen and keyboard on
the human side. Each is hardware the host normally owns and the management
engine can borrow when the host cannot use it. The 5G modem is drawn in the
host band only, because nothing below Windows can drive it.

``paths`` carries the management routes as data. The out-of-band routes go
radio -> management engine -> (power control | screen) and never include
Windows or the SSD; the engine counts that from this list.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import BoardRegion, LaptopAnatomy, ManagementPath, SourceLink, Stat

ANATOMY = LaptopAnatomy(
    id="pro14-premium-pa14260",
    name="Dell Pro 14 Premium (PA14260) · Intel vPro",
    vendor="Dell Technologies + Intel",
    form_factor="14-inch commercial laptop, from 1.15 kg (Dell)",
    generation="Intel Core Ultra Series 3 (Panther Lake) with Intel vPro",
    year=2026,
    width=100,
    height=64,
    overview=L(
        novice=(
            "This is a company laptop, the Dell Pro 14 Premium, the kind an "
            "employer hands to someone who works from home. (Dell Pro is the "
            "name Dell gave its business laptops in 2025; they used to be "
            "called Latitude.) Inside it there are really two computers. "
            "The big one is the one you use: the processor, the memory, the "
            "disk and Windows. The small one is a tiny separate processor "
            "built into the chipset, called the management engine. It has "
            "its own software, it runs whenever the laptop has power, and "
            "it does not need Windows at all. With a feature called Intel "
            "vPro switched on, a company's IT staff can talk to that small "
            "computer over the network. Through it they can turn the laptop "
            "on, see exactly what is on its screen, and type on its "
            "keyboard, even when Windows is broken and will not start. So "
            "a laptop that will not boot can often be repaired where it "
            "sits, without being posted back to the office. There are real "
            "limits. The laptop needs power, and it needs Wi-Fi it already "
            "knows; the small computer cannot use the optional 5G mobile "
            "connection. This twin follows one such repair."
        ),
        plain=(
            "The Dell Pro 14 Premium (model PA14260) is Dell's top 14-inch "
            "business laptop for 2026, on Intel Core Ultra Series 3 "
            "processors with vPro. Dell Pro is the line that used to be "
            "Latitude. The point of this twin is vPro's out-of-band "
            "management. A laptop is normally managed in-band, meaning "
            "through an agent program running inside Windows, which stops "
            "working the moment Windows does. Out-of-band means through a "
            "second route that does not involve Windows: a small processor "
            "in the chipset, the management engine, runs Intel Active "
            "Management Technology (AMT) on standby power. It can borrow "
            "the Wi-Fi card to reach the company's management server and "
            "borrow the screen and keyboard to give a technician remote "
            "control below the operating system. The drawing shows the "
            "laptop as two bands, the host on top and the always-on parts "
            "below, with the Wi-Fi card and the screen spanning both. The "
            "limits are part of the lesson: the route needs power and a "
            "known Wi-Fi network, and it does not run over the optional 5G "
            "modem."
        ),
        standard=(
            "The Dell Pro 14 Premium (PA14260) is Dell's flagship "
            "commercial 14-inch laptop for 2026: Intel Core Ultra Series 3 "
            "(Panther Lake) processors with vPro, soldered LPDDR5X, Intel "
            "Wi-Fi 7, an optional 5G modem, and no Ethernet port. Dell Pro "
            "is the former Latitude line. This twin is about one property "
            "of it: the laptop can be reached when its operating system "
            "cannot. Ordinary fleet management is in-band, an agent inside "
            "Windows, and it dies with Windows. Intel Active Management "
            "Technology (AMT), the out-of-band half of vPro, runs instead "
            "on the Converged Security and Management Engine (CSME), a "
            "separate microcontroller in the platform controller with its "
            "own firmware, powered whenever the laptop has standby power. "
            "It borrows the Intel Wi-Fi card when the host is not using "
            "it, dials out to a management server, and gives a technician "
            "power control and a hardware KVM (keyboard, video, mouse): "
            "the real screen and keyboard, below the operating system. "
            "The map draws the host band on top, the always-on band "
            "below, and the two shared pieces of hardware, the radio and "
            "the screen, spanning both. The trace follows a boot failure "
            "repaired where the laptop sits. Its limits are stated where "
            "they bite: off and on battery the engine is dark, it joins "
            "only Wi-Fi networks whose profile it holds, and it cannot use "
            "the 5G modem. Timings are illustrative."
        ),
        technical=(
            "Dell Pro 14 Premium PA14260: Panther Lake with vPro (Core "
            "Ultra 5 335 / 7 365, and 336H / 366H), LPDDR5X-8533 up to 64 "
            "GB, Intel BE211 Wi-Fi 7, optional WWAN, 2 x Thunderbolt 4, no "
            "RJ45. AMT runs on the CSME; reachability needs standby power "
            "(Sx on AC only under the mobile power policy), a provisioned "
            "Wi-Fi profile on the Intel CNVi radio, and for a laptop "
            "behind NAT an outbound CIRA tunnel to the management server. "
            "No AMT over WWAN. The trace computes the usable channel per "
            "step from host power, AC, OS state and network kind; "
            "devicesShipped is the count of steps no channel can serve, "
            "and osHopsOnPath counts OS and SSD hops on the active path "
            "from the anatomy's path data: zero on every out-of-band "
            "step. KVM opens only after user consent. Recovery target is "
            "local WinRE, not HTTPS network boot."
        ),
        expert=(
            "PA14260, PTL vPro. AMT on CSME over CNVi Wi-Fi + CIRA; Sx "
            "reachability on AC only; no WWAN path. Boot loop fixed via "
            "KVM into local WinRE. devicesShipped = 0, computed from "
            "channel reachability; osHopsOnPath = 0 out-of-band."
        ),
    ),
    regions=[
        BoardRegion(
            id="it-console", kind="console", label="IT console", zone="outside",
            x=2, y=8, w=15, h=14,
            description=(
                L(
                    standard=(
                        "The technician's console, in an office or at their own "
                        "home. It talks to the management server, not directly to "
                        "the laptop: a laptop on a home network sits behind the "
                        "router's address translation and cannot be called from "
                        "outside. Dell's own tooling for this is Dell Command | "
                        "Intel vPro Out of Band, a plug-in for Microsoft "
                        "Configuration Manager; Intel's is Endpoint Management "
                        "Assistant. The twin does not model a particular product."
                    ),
                    novice=(
                        "This is the screen the IT technician works at, "
                        "in an office or in their own home. It does not "
                        "connect straight to the laptop. It connects to a "
                        "management server, and the server passes things "
                        "on. The reason is that a laptop on a home "
                        "network cannot be called from the outside. A "
                        "home router gives all the devices behind it one "
                        "shared public address, a trick called address "
                        "translation, and it has no way of knowing which "
                        "device an incoming call is meant for. Dell's own "
                        "tool for this work is Dell Command | Intel vPro "
                        "Out of Band, an add-on for Microsoft "
                        "Configuration Manager. Intel's is called "
                        "Endpoint Management Assistant. The twin does not "
                        "model any one product."
                    ),
                    expert=(
                        "The technician's console. It talks to the "
                        "management server, never directly to a laptop "
                        "behind home NAT. Dell's tool is Dell Command | "
                        "Intel vPro Out of Band for Configuration "
                        "Manager; Intel's is EMA. No particular product "
                        "is modelled."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="mgmt-server", kind="server", label="Management server",
            zone="outside", x=2, y=34, w=15, h=14,
            description=(
                L(
                    standard=(
                        (
                            "The server both sides dial into. The "
                            "in-band agent inside Windows checks in "
                            "here, and so does the management engine, "
                            "over its own outbound TLS tunnel, which "
                            "it opens only to a server whose "
                            "certificate it was given. Intel calls "
                            "that tunnel CIRA, Client Initiated Remote "
                            "Access: "
                            + term(
                                "CIRA",
                                "the laptop's firmware makes the call, "
                                "so no port has to be opened on anyone's "
                                "home router",
                            )
                            + ". The technician's commands ride back "
                            "down the tunnel the firmware opened."
                        )
                    ),
                    novice=(
                        "The management server is the meeting point. Both "
                        "sides call it, so neither has to be called. The "
                        "management program inside Windows reports to it. "
                        "So does the management engine, a small separate "
                        "computer inside the laptop, which opens its own "
                        "encrypted connection out to the server. The "
                        "engine will only open that connection to a "
                        "server whose certificate, a kind of digital "
                        "identity card, it was given in advance. Intel "
                        "calls the connection CIRA, short for Client "
                        "Initiated Remote Access. The name says what "
                        "matters: the laptop's firmware makes the call. "
                        "So nothing needs to be changed on anybody's home "
                        "router. The technician's commands travel back to "
                        "the laptop down the connection the firmware "
                        "opened."
                    ),
                    expert=(
                        "The rendezvous both sides dial. The in-band "
                        "agent checks in here, and so does the management "
                        "engine over its own outbound TLS tunnel (CIRA), "
                        "opened only to a server whose certificate it "
                        "holds. No inbound port on the home router; "
                        "commands ride back down the tunnel."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="home-router", kind="network", label="Home router · internet",
            zone="outside", x=21, y=4, w=7, h=56,
            description=(
                L(
                    standard=(
                        "The worker's home Wi-Fi router and the internet behind it. "
                        "Nothing here is managed by the company. The management "
                        "engine can join this network only because Windows joined "
                        "it first and the Wi-Fi profile (network name and key) was "
                        "synchronized into the firmware. A network the engine holds "
                        "no profile for, or one that wants a web sign-in page such "
                        "as a hotel's, is one it cannot join on its own; the "
                        "second half of that sentence is the twin's reading of how "
                        "firmware without a browser behaves, not an Intel statement."
                    ),
                    novice=(
                        "The worker's own Wi-Fi router at home, and the "
                        "internet beyond it. The company controls nothing "
                        "here. The management engine, the small separate "
                        "computer inside the laptop, can join this "
                        "network for one reason only. Windows joined it "
                        "first, and the network's name and password, "
                        "together called a Wi-Fi profile, were then "
                        "copied into the laptop's firmware. If the engine "
                        "has no profile for a network, it cannot join it. "
                        "The same goes for a network that makes you sign "
                        "in on a web page first, such as a hotel's. That "
                        "second point is the twin's own reasoning about "
                        "how firmware with no web browser must behave. It "
                        "is not something Intel has stated."
                    ),
                    expert=(
                        "The home router and the internet behind it, "
                        "unmanaged. The engine can join only because "
                        "Windows joined first and the Wi-Fi profile was "
                        "synchronized into firmware. No profile, or a "
                        "captive portal, means no join; the "
                        "captive-portal half is the twin's reading, not "
                        "an Intel statement."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="wifi", kind="radio", label="Wi-Fi 7 · Intel BE211",
            zone="shared", x=32, y=4, w=9, h=56,
            description=(
                L(
                    standard=(
                        "The Intel Wi-Fi 7 BE211 card (Dell's spec page), drawn "
                        "spanning both bands because both computers use it. While "
                        "Windows runs, Windows owns the radio and passes management "
                        "traffic down to the engine. When Windows is off, asleep or "
                        "broken, the engine's firmware drives the radio directly, "
                        "and hands it back when the Windows driver loads again "
                        "(Intel's AMT developer guide). Over Wi-Fi the engine "
                        "shares the host's IP address and needs DHCP. This sharing "
                        "is built for Intel's own radio; it is the reason the route "
                        "exists on Wi-Fi and not on the 5G modem."
                    ),
                    novice=(
                        "The laptop's Wi-Fi card is an Intel Wi-Fi 7 "
                        "BE211, according to Dell's spec page. It is "
                        "drawn stretching across two bands of the map "
                        "because two computers use it: the main one that "
                        "runs Windows, and the small management engine. "
                        "While Windows is running, Windows is in charge "
                        "of the radio and passes management messages down "
                        "to the engine. When Windows is off, asleep or "
                        "broken, the engine's own firmware takes over the "
                        "radio. It gives the radio back when Windows "
                        "loads its Wi-Fi driver again. This is described "
                        "in Intel's AMT developer guide. Over Wi-Fi the "
                        "engine uses the same network address as Windows, "
                        "and it needs DHCP, the service that hands out "
                        "addresses automatically. This sharing was built "
                        "for Intel's own Wi-Fi radio. That is why the "
                        "engine can be reached over Wi-Fi and cannot be "
                        "reached over the 5G modem."
                    ),
                    expert=(
                        "Intel Wi-Fi 7 BE211 (Dell), shared by both "
                        "computers. Windows owns the radio while it runs "
                        "and passes management traffic down; with Windows "
                        "off, asleep or broken the engine's firmware "
                        "drives it and hands it back when the driver "
                        "loads (Intel's AMT developer guide). Shared host "
                        "IP, DHCP required. Built for Intel's radio, "
                        "which is why the route exists on Wi-Fi and not "
                        "on 5G."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="wwan", kind="wwan", label="5G modem", zone="host",
            x=45, y=4, w=10, h=9,
            description=(
                L(
                    standard=(
                        "The optional mobile-broadband modem; Dell's page lists an "
                        "optional nanoSIM slot, and trade coverage describes 5G. "
                        "The modem model was not on the page read for this twin. It "
                        "is drawn in the host band only, and no management path "
                        "runs through it: Intel AMT works over wired and wireless "
                        "LAN and has no provision for cellular links (an Intel "
                        "community answer and the Open AMT documentation, as "
                        "reported in search results). In-band management through "
                        "Windows works over 5G like any other traffic. So a laptop "
                        "on cellular alone is manageable while Windows runs and "
                        "unreachable when it does not."
                    ),
                    novice=(
                        "This is the optional modem that connects the "
                        "laptop to the mobile phone network. Dell's page "
                        "lists an optional slot for a nanoSIM card, and "
                        "trade press describes the modem as 5G. The page "
                        "read for this twin did not give the modem's "
                        "model. On the map it sits only in the band that "
                        "belongs to Windows, and no management route "
                        "passes through it. The reason is that Intel AMT, "
                        "the management engine's software, works over "
                        "wired and Wi-Fi networks and has no support for "
                        "mobile links. That comes from an answer on "
                        "Intel's community forum and from the Open AMT "
                        "documentation, both as reported in search "
                        "results. Ordinary management through Windows "
                        "does work over 5G, like any other internet "
                        "traffic. Put the two together: a laptop that has "
                        "only a mobile connection can be managed while "
                        "Windows is running, and cannot be reached at all "
                        "when Windows is not."
                    ),
                    expert=(
                        "Optional WWAN: nanoSIM slot per Dell, 5G per "
                        "trade coverage, model not on the page read. Host "
                        "band only. AMT covers wired and wireless LAN "
                        "with no cellular provision (Intel community "
                        "answer and Open AMT documentation, via search "
                        "results). In-band works over 5G; on cellular "
                        "alone the laptop is unreachable once Windows is "
                        "down."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="cores", kind="cpu", label="CPU cores", zone="host",
            x=57, y=4, w=11, h=9,
            description=(
                L(
                    standard=(
                        "The Core Ultra Series 3 (Panther Lake) processor cores. "
                        "Reported options are the Core Ultra 5 335 and Ultra 7 365, "
                        "and the 336H and 366H, all with vPro (Notebookcheck); "
                        "Dell's page describes the 365 as 8 cores, up to 4.8 GHz. "
                        "This is the same silicon family as the DellXPS14 twin, "
                        "which tells its battery story. Here the cores matter for "
                        "what they are not: the management engine is a different, "
                        "much smaller processor, and none of these cores has to "
                        "run for the laptop to be reached."
                    ),
                    novice=(
                        "These are the cores of the laptop's main "
                        "processor, an Intel Core Ultra Series 3, known "
                        "by the code name Panther Lake. Notebookcheck "
                        "reports the choices as the Core Ultra 5 335 and "
                        "Ultra 7 365, and the 336H and 366H, all with "
                        "vPro, Intel's set of business features. Dell's "
                        "page describes the 365 as having 8 cores and "
                        "running at up to 4.8 GHz. The DellXPS14 twin has "
                        "the same family of chip and tells the story of "
                        "its battery life. Here the cores matter for what "
                        "they are not. The management engine is a "
                        "different processor, and a much smaller one. Not "
                        "one of these cores has to be running for IT to "
                        "reach the laptop."
                    ),
                    expert=(
                        "Core Ultra Series 3 (Panther Lake): 335, 365, "
                        "336H, 366H, all vPro (Notebookcheck); the 365 is "
                        "8 cores, up to 4.8 GHz (Dell). Same family as "
                        "the DellXPS14 twin. The point here: the "
                        "management engine is not one of these cores, and "
                        "none need run for the laptop to be reached."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="memory", kind="memory", label="LPDDR5X", zone="host",
            x=70, y=4, w=12, h=9,
            description=(
                L(
                    standard=(
                        "Soldered LPDDR5X at up to 8533 MT/s, 32 GB in the "
                        "configuration Dell's page listed and up to 64 GB reported "
                        "(Notebookcheck). It is not upgradable, which for a fleet "
                        "means the memory is chosen once at purchase. The "
                        "management engine does not use it; it has its own small "
                        "memory inside the platform controller."
                    ),
                    novice=(
                        "The memory is a type called LPDDR5X, running at "
                        "up to 8533 MT/s. Dell's page listed a laptop "
                        "with 32 GB, and Notebookcheck reports up to 64 "
                        "GB. It is soldered to the board, so it cannot be "
                        "added to or replaced later. A company buying "
                        "many laptops gets one chance to choose the "
                        "amount, on the day it orders. The management "
                        "engine does not use this memory. It has a small "
                        "memory of its own, inside the chip it lives in."
                    ),
                    expert=(
                        "Soldered LPDDR5X, up to 8533 MT/s; 32 GB on "
                        "Dell's page, 64 GB reported (Notebookcheck). "
                        "Fixed at purchase. The engine has its own memory "
                        "in the platform controller."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="windows", kind="os", label="Windows + agent", zone="host",
            x=45, y=16, w=22, h=12,
            description=(
                L(
                    standard=(
                        "Windows 11 Pro and, inside it, the in-band management "
                        "agent: the program that reports inventory, applies policy "
                        "and installs updates. In-band management is the normal "
                        "route and the richer one, and it has one weakness, which "
                        "is this block. When Windows does not start, the agent "
                        "does not start, and every tool that depends on it goes "
                        "silent at exactly the moment it is needed."
                    ),
                    novice=(
                        (
                            "This block is Windows 11 Pro. Inside it "
                            "runs the management agent, a program that "
                            "tells IT what is in the laptop, applies "
                            "the company's rules and installs updates. "
                            + term(
                                "in-band management",
                                "Managing a laptop through a program "
                                "inside its operating system",
                            )
                            + " is called in-band management. It is the "
                            "normal way and it can do the most. It has "
                            "one weakness, and the weakness is this "
                            "block. If Windows does not start, the "
                            "agent does not start. Every tool that "
                            "relies on the agent then falls silent, at "
                            "the exact moment it is needed most."
                        )
                    ),
                    expert=(
                        "Windows 11 Pro and the in-band agent (inventory, "
                        "policy, updates). The normal, richer route, with "
                        "one weakness: no Windows, no agent, and every "
                        "dependent tool goes silent when it is needed."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="ssd", kind="storage", label="SSD", zone="host",
            x=69, y=16, w=13, h=12,
            description=(
                L(
                    standard=(
                        (
                            "The NVMe SSD (512 GB in the configuration "
                            "on Dell's page). Windows lives here, and "
                            "so does the Windows Recovery Environment "
                            "(WinRE), "
                            + term(
                                "WinRE",
                                "a small repair system on its own "
                                "partition",
                            )
                            + ". The repair in this twin boots WinRE "
                            "from this disk, so the disk must still "
                            "work; a dead SSD is beyond this trace. "
                            "Booting a repair image from the network "
                            "instead (Intel's One-Click Recovery over "
                            "HTTPS) was documented as wired-only in "
                            "the toolkit documentation read for this "
                            "twin, and this laptop has no Ethernet "
                            "port."
                        )
                    ),
                    novice=(
                        "The SSD is the laptop's storage drive, an NVMe "
                        "solid-state drive of 512 GB in the laptop on "
                        "Dell's page. Windows is stored here. So is the "
                        "Windows Recovery Environment, or WinRE, a small "
                        "repair system kept in a separate section of the "
                        "drive. The repair in this twin starts WinRE from "
                        "this drive. So the drive itself still has to be "
                        "working. A laptop whose drive has died is beyond "
                        "what this trace can fix. There is another kind "
                        "of repair, which starts a repair system fetched "
                        "over the network. Intel calls it One-Click "
                        "Recovery over HTTPS. The toolkit documentation "
                        "read for this twin said that works on a wired "
                        "network only, and this laptop has no Ethernet "
                        "socket."
                    ),
                    expert=(
                        "NVMe SSD (512 GB on Dell's page) holding Windows "
                        "and WinRE on its own partition. The trace boots "
                        "WinRE from it, so the disk must work. One-Click "
                        "Recovery over HTTPS was wired-only in the "
                        "documentation read, and the laptop has no "
                        "Ethernet port."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="panel", kind="panel", label="Screen · keyboard",
            zone="shared", x=86, y=4, w=12, h=56,
            description=(
                L(
                    standard=(
                        "The 14-inch panel and the keyboard, drawn spanning both "
                        "bands because the management engine can borrow them. "
                        "AMT's KVM (keyboard, video, mouse) takes its picture from "
                        "the integrated graphics output and injects keystrokes "
                        "below the operating system, so the technician sees the "
                        "firmware setup screen, a boot error or a recovery menu "
                        "exactly as the person at the laptop does. When consent is "
                        "required, the firmware draws a six-digit code on this "
                        "screen that only someone in front of it can read. Launch "
                        "panels were 1920 x 1200 and 2560 x 1600 IPS at 400 nits; "
                        "the tandem OLED Dell lists was reported as not available "
                        "at launch (Notebookcheck, April 2026)."
                    ),
                    novice=(
                        "The 14-inch screen and the keyboard. They are "
                        "drawn across two bands of the map because the "
                        "management engine can borrow them. The engine "
                        "has a feature called KVM, which stands for "
                        "keyboard, video, mouse. It copies the picture as "
                        "it leaves the laptop's built-in graphics, and it "
                        "types keys into the laptop from underneath the "
                        "operating system. So the technician sees exactly "
                        "what the person sitting at the laptop sees. That "
                        "includes the firmware settings screen, an error "
                        "shown while starting up, and a recovery menu, "
                        "none of which need Windows to be running. When "
                        "the company's rules say the user must agree "
                        "first, the firmware shows a six-digit code on "
                        "this screen. Only a person in front of the "
                        "laptop can read it. At launch the screens on "
                        "offer were IPS panels of 1920 x 1200 and 2560 x "
                        "1600, both 400 nits bright. Dell also lists a "
                        "tandem OLED screen, which Notebookcheck reported "
                        "in April 2026 was not available at launch."
                    ),
                    expert=(
                        "The 14-inch panel and keyboard, shared with the "
                        "engine. AMT KVM taps the integrated graphics "
                        "output and injects keystrokes below the OS, so "
                        "firmware setup, boot errors and recovery menus "
                        "are visible. The consent code is drawn here by "
                        "firmware. Launch panels: 1920 x 1200 and 2560 x "
                        "1600 IPS, 400 nits; the tandem OLED was not "
                        "available at launch (Notebookcheck, April 2026)."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="csme", kind="me", label="Management engine", zone="standby",
            x=45, y=36, w=17, h=13,
            description=(
                L(
                    standard=(
                        (
                            "The Converged Security and Management "
                            "Engine (CSME): "
                            + term(
                                "CSME",
                                "a separate microcontroller inside the "
                                "platform controller with its own "
                                "firmware, running whenever the laptop "
                                "has standby power",
                            )
                            + ". On a vPro machine it runs Intel Active "
                            "Management Technology (AMT). It can ask "
                            "the embedded controller to power the host "
                            "on, off or through a reset, choose what "
                            "the host boots, read hardware inventory, "
                            "and serve the KVM session. It is lit on "
                            "every step of the trace, the host's state "
                            "notwithstanding. It is the laptop "
                            "counterpart of the baseboard management "
                            "controller in the DellIDRAC twin, with "
                            "far less power and far fewer interfaces "
                            "behind it."
                        )
                    ),
                    novice=(
                        "CSME stands for Converged Security and "
                        "Management Engine. It is a separate, very small "
                        "computer, a microcontroller, built into the chip "
                        "that connects the laptop's parts together. It "
                        "has its own software, and it runs whenever the "
                        "laptop has standby power, the small supply that "
                        "is there even when the laptop looks switched "
                        "off. On a vPro laptop it runs Intel Active "
                        "Management Technology, or AMT. Through AMT it "
                        "can ask for the main computer to be switched on, "
                        "switched off or restarted. It can choose what "
                        "the main computer starts up from. It can list "
                        "the laptop's hardware. And it can share the "
                        "screen and keyboard with a technician. It is lit "
                        "at every step of the trace, whatever state the "
                        "main computer is in. Servers have a part that "
                        "does this job, the baseboard management "
                        "controller shown in the DellIDRAC twin. This is "
                        "the laptop version, with far less power and far "
                        "fewer connections behind it."
                    ),
                    expert=(
                        "CSME: a microcontroller in the platform "
                        "controller with its own firmware, alive on "
                        "standby power, running AMT on vPro. It asks the "
                        "EC for power on, off or reset, sets the boot "
                        "target, reads inventory and serves KVM. Lit on "
                        "every step. The laptop counterpart of the "
                        "DellIDRAC twin's BMC, with far less behind it."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="me-flash", kind="flash", label="Firmware flash", zone="standby",
            x=45, y=51, w=17, h=9,
            description=(
                L(
                    standard=(
                        "The firmware flash chip. Beside the system firmware it "
                        "holds the management engine's code and AMT's own small "
                        "store: its provisioning state, certificates, the Wi-Fi "
                        "profiles it may use, the address of the management server "
                        "and an event log. None of it is on the SSD, so re-imaging "
                        "or replacing the SSD does not unprovision the laptop. "
                        "The sibling DellSafeBIOS twin is about verifying what is "
                        "in this chip."
                    ),
                    novice=(
                        "This chip is flash memory that holds firmware, "
                        "the built-in software the laptop needs before "
                        "Windows starts. Alongside the laptop's own "
                        "firmware it holds the management engine's "
                        "software and a small store of AMT's settings. "
                        "Those settings are whether AMT has been set up, "
                        "its certificates, the Wi-Fi networks it is "
                        "allowed to use, the address of the management "
                        "server, and a log of events. None of this is on "
                        "the SSD. So wiping the SSD, or fitting a new "
                        "one, does not undo the laptop's management "
                        "setup. The DellSafeBIOS twin is about checking "
                        "that what is in this chip has not been tampered "
                        "with."
                    ),
                    expert=(
                        "The firmware flash: system firmware, the "
                        "engine's code, and AMT's store (provisioning "
                        "state, certificates, Wi-Fi profiles, server "
                        "address, event log). Nothing on the SSD, so "
                        "re-imaging or replacing it does not unprovision. "
                        "The DellSafeBIOS twin verifies this chip."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="ec", kind="power", label="Embedded controller", zone="standby",
            x=65, y=36, w=17, h=6,
            description=(
                L(
                    standard=(
                        "The embedded controller, the always-on microcontroller "
                        "behind the power button, the charger and the lid switch. "
                        "A remote power-on ends here: the management engine "
                        "requests it and the same rails come up that a finger on "
                        "the button would bring up."
                    ),
                    novice=(
                        "The embedded controller is another small "
                        "computer that never switches off. It looks after "
                        "the power button, the charger and the switch "
                        "that senses the lid closing. When a technician "
                        "switches the laptop on from far away, this is "
                        "where the request ends up. The management engine "
                        "asks, and the embedded controller turns on the "
                        "same power lines that a finger on the button "
                        "would turn on."
                    ),
                    expert=(
                        "The embedded controller: always on, behind the "
                        "power button, charger and lid switch. A remote "
                        "power-on ends here, raising the same rails a "
                        "button press would."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="ac-adapter", kind="supply", label="AC adapter", zone="standby",
            x=65, y=46, w=17, h=6,
            description=(
                L(
                    standard=(
                        "The USB-C power adapter. It is drawn in the always-on band "
                        "because it decides whether that band is on at all when "
                        "the host is off. Intel's power policy for mobile systems "
                        "keeps the management engine awake in the off and "
                        "hibernate states on AC only. Unplugged and switched off, "
                        "the laptop is unreachable until someone plugs it in or "
                        "presses the power button."
                    ),
                    novice=(
                        "The USB-C charger. It is drawn in the always-on "
                        "band of the map because, when the laptop is "
                        "switched off, the charger decides whether that "
                        "band has any power at all. Intel's power rules "
                        "for laptops keep the management engine awake "
                        "only on mains power when the laptop is off or "
                        "hibernating. So a laptop that is both switched "
                        "off and unplugged cannot be reached. It stays "
                        "that way until somebody plugs it in or presses "
                        "the power button."
                    ),
                    expert=(
                        "USB-C adapter. With the host off or hibernating, "
                        "Intel's mobile power policy keeps the engine "
                        "awake on AC only. Off and unplugged means "
                        "unreachable until plugged in or powered on."
                    ),
                )
            ),
        ),
        BoardRegion(
            id="battery", kind="battery", label="Battery", zone="standby",
            x=65, y=54, w=17, h=6,
            description=(
                L(
                    standard=(
                        "The battery: 60 Wh, 3-cell in the configuration on Dell's "
                        "page, with a 40 Wh option reported. It runs the whole "
                        "laptop, management engine included, while the host is on. "
                        "It does not keep the engine reachable with the host off; "
                        "that would drain a pack in a bag. It stays dark in this "
                        "trace because the laptop is on its charger throughout."
                    ),
                    novice=(
                        "The battery is a 60 Wh pack with three cells in "
                        "the laptop on Dell's page, and a 40 Wh one is "
                        "also reported. While the laptop is on, the "
                        "battery runs all of it, the management engine "
                        "included. When the laptop is off, the battery "
                        "does not keep the engine awake. If it did, a "
                        "laptop left in a bag would slowly run itself "
                        "flat. The battery stays dark in this trace "
                        "because the laptop is on its charger the whole "
                        "time."
                    ),
                    expert=(
                        "60 Wh 3-cell (Dell), 40 Wh reported. It runs the "
                        "engine while the host is on, not with the host "
                        "off, which would drain a pack in a bag. Dark in "
                        "the trace: the laptop is on AC throughout."
                    ),
                )
            ),
        ),
    ],
    paths=[
        ManagementPath(
            id="in-band", kind="in-band",
            label="In-band: through the agent inside Windows",
            hops=["it-console", "mgmt-server", "home-router", "wifi", "windows"],
        ),
        ManagementPath(
            id="oob-control", kind="out-of-band",
            label="Out-of-band: power control through the management engine",
            hops=["it-console", "mgmt-server", "home-router", "wifi", "csme", "ec"],
        ),
        ManagementPath(
            id="oob-kvm", kind="out-of-band",
            label="Out-of-band: screen and keyboard through the management engine",
            hops=["it-console", "mgmt-server", "home-router", "wifi", "csme", "panel"],
        ),
    ],
    stats=[
        Stat(label="Model", value="Dell Pro 14 Premium, PA14260 (Dell Pro is the former Latitude line)"),
        Stat(label="Processors (reported)", value="Core Ultra 5 335 / Ultra 7 365 / Ultra 5 336H / Ultra 7 366H, all vPro"),
        Stat(label="Memory", value="LPDDR5X up to 8533 MT/s, soldered; up to 64 GB reported"),
        Stat(label="Wireless", value="Intel Wi-Fi 7 BE211, Bluetooth 5.4; optional nanoSIM slot (WWAN)"),
        Stat(label="Ports", value="2 x Thunderbolt 4, USB-A 5 Gbps, HDMI 2.1, headset; no RJ45"),
        Stat(label="Displays at launch", value="14\" 1920 x 1200 or 2560 x 1600 IPS, 400 nits"),
        Stat(label="Tandem OLED", value="Listed by Dell; reported not available at launch (Notebookcheck)"),
        Stat(label="Battery", value="60 Wh 3-cell (Dell page); 40 Wh option reported"),
        Stat(label="Weight", value="from 1.15 kg, varying with the panel (Dell)"),
        Stat(label="Out-of-band over Wi-Fi", value="Yes, on the Intel radio, with a provisioned profile"),
        Stat(label="Out-of-band over 5G", value="No: AMT has no cellular path"),
        Stat(label="Out-of-band when off", value="On AC power only (Intel mobile power policy)"),
        Stat(label="Availability", value="On sale: US 31 March 2026, other regions from April 2026"),
    ],
    sources=[
        SourceLink(
            label="Dell — Dell Pro 14 Premium (PA14260) product and tech specs page (processor, memory, BE211, ports, battery, weights, panels)",
            url="https://www.dell.com/en-ca/shop/cty/spd/dellpropremium14pa14260",
        ),
        SourceLink(
            label="Notebookcheck — PA14260 released globally; tandem OLED not available at launch; processor options and prices (1 April 2026)",
            url="https://www.notebookcheck.net/Dell-releases-new-14-inch-laptop-globally-with-Intel-Panther-Lake-and-32-GB-RAM.1263979.0.html",
        ),
        SourceLink(
            label="Notebookcheck — Dell launches new 14-inch laptop with tandem OLED display and Intel Panther Lake (announcement)",
            url="https://www.notebookcheck.net/Dell-launches-new-14-inch-laptop-with-Tandem-OLED-display-and-Intel-Panther-Lake.1251715.0.html",
        ),
        SourceLink(
            label="Intel — AMT Developers Guide: Wi-Fi connections (profiles, shared IP, firmware takes the radio when the OS is down)",
            url="https://www.intel.com/content/www/us/en/docs/active-management-technology/developer-guide/2021/wi-fi-connections.html",
        ),
        SourceLink(
            label="Intel — An introduction to AMT wireless connections",
            url="https://intel.com/content/www/us/en/developer/articles/technical/an-introduction-to-active-management-technology-wireless-connections.html",
        ),
        SourceLink(
            label="Intel community — remote power-on and the mobile power policy (ME awake in S4/S5 on AC only)",
            url="https://community.intel.com/t5/Intel-vPro-Platform/Remote-Power-on-via-Manageability-Commander/m-p/532475",
        ),
        SourceLink(
            label="Intel community — vPro/AMT and cellular-connected devices (no provision for cellular)",
            url="https://forums.intel.com/s/question/0D50P0000490BO7/confusion-regarding-vpro-amt-and-3g-enabled-devices",
        ),
        SourceLink(
            label="Open AMT Cloud Toolkit — Wi-Fi configuration (wired and wireless profiles; cellular not supported)",
            url="https://open-amt-cloud-toolkit.github.io/docs/2.6/Tutorials/createWiFiConfig",
        ),
        SourceLink(
            label="Device Management Toolkit — One-Click Recovery tutorial (HTTPS boot, WinRE and local PBA targets; HTTPS boot wired-only in 2.27)",
            url="https://device-management-toolkit.github.io/docs/2.29/Tutorials/ocrTutorial",
        ),
        SourceLink(
            label="Intel community — CIRA not connected on LAN or pre-OS (Wi-Fi out-of-band and Client Control Mode)",
            url="https://community.intel.com/t5/Intel-vPro-Platform/CIRA-Not-Connected-When-on-LAN-or-in-BIOS-Pre-OS/m-p/1671057",
        ),
    ],
)


REPAIR_INTRO_TITLE = L(
    novice="A laptop that will not start, mended without leaving the house",
    plain="Fixing a laptop whose Windows will not boot, from somewhere else",
    standard="Reached below the operating system: a repair with nothing shipped",
    technical="Out-of-band repair trace: boot loop, CIRA, KVM, WinRE",
    expert="OOB repair trace",
)

REPAIR_INTRO = L(
    novice=(
        "Follow one bad morning for someone who works from home. An update "
        "goes wrong and Windows will not start. Normally that means boxing "
        "the laptop up and posting it to the company, and a week without "
        "it. This laptop has a second, tiny computer inside that stays "
        "awake whenever the charger is plugged in and does not need "
        "Windows. Watch the line on the drawing: at first it runs from the "
        "IT technician into Windows, and when Windows breaks that line "
        "disappears. Then a different line appears, running to the small "
        "computer at the bottom instead, and through it the technician "
        "switches the laptop on, sees its screen and fixes it. Keep an eye "
        "on one number, laptops posted back, which stays at zero."
    ),
    plain=(
        "A remote worker's Dell Pro 14 Premium fails to boot after an "
        "update. The usual management route, an agent inside Windows, is "
        "gone with Windows. This trace follows the other route: the "
        "management engine in the chipset, awake on charger power, reached "
        "over the home Wi-Fi. Through it IT powers the laptop on, asks the "
        "user for a consent code, takes over the screen and keyboard, "
        "repairs Windows from its recovery menu and hands the laptop back. "
        "Watch which path is drawn at each step, and the devices-shipped "
        "counter, which stays at zero."
    ),
    standard=(
        "A remote worker's Dell Pro 14 Premium takes an update and comes "
        "back in a boot loop. The in-band agent is gone with Windows. The "
        "trace follows the out-of-band route instead: Intel AMT on the "
        "management engine, awake on AC power, holding an outbound tunnel "
        "to the management server over the home Wi-Fi. IT reads the "
        "firmware's view of the machine, powers it on into the Windows "
        "Recovery Environment, gets the user's consent code, repairs the "
        "boot through a hardware KVM session and hands the laptop back. "
        "Watch the drawn path move from Windows to the management engine, "
        "and two computed counters: operating-system hops on the path, "
        "zero on every out-of-band step, and devices shipped, zero "
        "throughout. The same steps on a laptop without the out-of-band "
        "channel end in a box. Timings are illustrative."
    ),
    technical=(
        "Trace: in-band update, boot loop, host to S5 on AC, CIRA tunnel "
        "over CNVi Wi-Fi, inventory and event log, power-on to WinRE, user "
        "consent, KVM repair, reset, agent check-in. Channel per step is "
        "computed from host power, AC, OS state and network kind; "
        "devicesShipped counts unserved steps. Timings illustrative."
    ),
    expert=(
        "Boot loop; S5 on AC; CIRA over Wi-Fi; power-on to WinRE; consent; "
        "KVM fix; reset. devicesShipped = 0, computed."
    ),
)
