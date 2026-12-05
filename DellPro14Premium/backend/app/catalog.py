"""Configuration catalog for the Dell Pro 14 Premium (PA14260) twin —
backend data, not frontend code. Categories map onto the management map via
``region_ids`` so the UI can light up where an option lives. Copy is written
for a technically skilled reader new to client management; Intel and Dell
vocabulary (vPro, AMT, CSME, CIRA, KVM, WinRE, Admin and Client Control
Mode) is spelled out on first use. Hardware figures are Dell's or reported
by Notebookcheck where cited; management behaviour is Intel's documentation
where cited, and labelled where it is a community report or this twin's
reading."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            L(
                standard=(
                    "Intel Core Ultra Series 3 (Panther Lake) with vPro. The "
                    "processor choice sets performance; it does not change the "
                    "management story, because the management engine is not one of "
                    "these cores."
                ),
                novice=(
                    "The laptop uses an Intel Core Ultra Series 3 "
                    "processor, code name Panther Lake, with vPro, "
                    "Intel's set of features for business computers. "
                    "Which processor you pick decides how fast the laptop "
                    "is. It makes no difference to how IT can manage the "
                    "laptop from far away. That job belongs to the "
                    "management engine, a separate small computer that is "
                    "not one of the processor's cores."
                ),
                expert=(
                    "Core Ultra Series 3 (Panther Lake) with vPro. Sets "
                    "performance, not manageability: the management "
                    "engine is not one of these cores."
                ),
            )
        ),
        limits="One SoC, soldered; reported options are U-class and H-class parts",
        region_ids=["cores"],
        options=[
            CatalogOption(
                id="cu5-335",
                name="Core Ultra 5 335 vPro",
                summary="The base processor in Europe at launch (Notebookcheck).",
                details=(
                    "The entry option reported for the PA14260. The twin "
                    "does not quote core counts for it, because the page "
                    "read listed only the 365."
                ),
            ),
            CatalogOption(
                id="cu7-365",
                name="Core Ultra 7 365 vPro",
                summary="The North American base: 8 cores, up to 4.8 GHz (Dell).",
                details=(
                    "Dell's page describes it as 8 cores, up to 4.8 GHz, "
                    "with a 49 TOPS neural processing unit. It is the same "
                    "family as the chips in the DellXPS14 twin, which "
                    "follows the processor through a day on battery. This "
                    "twin deliberately does not repeat that lesson."
                ),
            ),
            CatalogOption(
                id="cu7-366h",
                name="Core Ultra 7 366H vPro",
                summary="The top build-to-order option, with twice the cores (Notebookcheck).",
                details=(
                    "An H-class part reported as having twice as many cores "
                    "as the 335 or 365, with a Core Ultra 5 336H below it. "
                    "More cores change compile times, not reachability."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management-tier",
        name="Management tier",
        blurb=(
            L(
                standard=(
                    "vPro is a brand over several things. The part this twin is "
                    "about is Intel Active Management Technology (AMT), the "
                    "out-of-band management firmware that runs on the management "
                    "engine."
                ),
                novice=(
                    "vPro is one name for several different things. This "
                    "twin is about one of them: Intel Active Management "
                    "Technology, or AMT. AMT is software that runs on the "
                    "management engine, the small separate computer "
                    "inside the laptop. It lets IT manage the laptop "
                    "out-of-band, which means without going through "
                    "Windows."
                ),
                expert=(
                    "vPro is a brand; the part that matters here is AMT, "
                    "the out-of-band firmware on the management engine."
                ),
            )
        ),
        limits=(
            "Dell's page says 'vPro enabled' without naming the tier per "
            "processor; the twin assumes the tier with AMT"
        ),
        region_ids=["csme"],
        options=[
            CatalogOption(
                id="vpro-enterprise",
                name="vPro Enterprise (with AMT)",
                summary="Out-of-band power control, hardware KVM and boot redirection.",
                details=(
                    "The tier that carries full AMT: remote power control, "
                    "the hardware KVM used in this trace, boot overrides "
                    "and One-Click Recovery. Everything the trace does "
                    "assumes it. Which tier each PA14260 processor option "
                    "ships with is not stated on the page read."
                ),
            ),
            CatalogOption(
                id="vpro-essentials",
                name="vPro Essentials",
                summary="The smaller tier, without the full out-of-band feature set.",
                details=(
                    "Intel's tier for smaller businesses. An Intel "
                    "community answer describes it as lacking the "
                    "out-of-band remote-control features of the Enterprise "
                    "tier. On such a laptop the trace's out-of-band steps "
                    "have no channel; the twin's counterfactual counter "
                    "shows where that ends."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="provisioning",
        name="Provisioning",
        blurb=(
            L(
                standard=(
                    "AMT does nothing until it is provisioned: given credentials, a "
                    "server to trust and the networks it may use. The mode chosen "
                    "then decides what can be done without the user."
                ),
                novice=(
                    "AMT does nothing when a laptop comes out of its box. "
                    "It has to be set up first, a step called "
                    "provisioning. It is given a password and "
                    "certificates, told which server to trust, and told "
                    "which networks it may use. There is more than one "
                    "way to do the setup. The way that is chosen decides "
                    "what IT can later do without asking the person using "
                    "the laptop."
                ),
                expert=(
                    "AMT is inert until provisioned with credentials, a "
                    "trusted server and networks. The mode decides what "
                    "needs no user."
                ),
            )
        ),
        limits="Provisioning state lives in the firmware flash, not on the SSD",
        region_ids=["csme", "me-flash"],
        options=[
            CatalogOption(
                id="acm",
                name="Admin Control Mode",
                summary="Full control; user consent becomes a policy choice.",
                details=(
                    "Provisioned with a certificate chain the firmware "
                    "trusts. All AMT features are available, and whether "
                    "the user must consent to remote control is the "
                    "organization's decision. The twin's fleet is in this "
                    "mode."
                ),
            ),
            CatalogOption(
                id="ccm",
                name="Client Control Mode",
                summary="Easier to set up; consent is always required.",
                details=(
                    L(
                        standard=(
                            "Provisioned from inside Windows without the "
                            "certificate chain. User consent for redirection is "
                            "mandatory. An Intel community thread reports "
                            "out-of-band over Wi-Fi as not available in this mode, "
                            "which would break this twin's trace on a laptop with "
                            "no Ethernet; that is a community report, not "
                            "documentation the twin can cite."
                        ),
                        novice=(
                            "In Client Control Mode, AMT is set up from "
                            "inside Windows, without the chain of "
                            "certificates the other mode needs. The price "
                            "of that easier setup is that the user must "
                            "always agree before a technician can take "
                            "over the screen or redirect the laptop. "
                            "There is a second possible catch. A thread "
                            "on Intel's community forum reports that in "
                            "this mode the management engine cannot be "
                            "reached over Wi-Fi. If so, the trace in this "
                            "twin would not work, because this laptop has "
                            "no Ethernet socket. That is a report from "
                            "forum users. It is not documentation the "
                            "twin can point to."
                        ),
                        expert=(
                            "Provisioned from inside Windows without the "
                            "certificate chain; consent for redirection "
                            "is mandatory. An Intel community thread "
                            "reports no out-of-band over Wi-Fi in this "
                            "mode, which would break the trace on a "
                            "laptop with no Ethernet. A community report, "
                            "not citable documentation."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="unprovisioned",
                name="Not provisioned",
                summary="The hardware is there and nothing answers.",
                details=(
                    "A vPro laptop that was never provisioned has no "
                    "out-of-band channel at all. It is the counterfactual "
                    "the trace runs alongside: the same steps, one laptop "
                    "shipped."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="connectivity",
        name="Network paths",
        blurb=(
            L(
                standard=(
                    "What the management engine can and cannot ride. This is where "
                    "the honest limits are."
                ),
                novice=(
                    "Which kinds of network connection can the management "
                    "engine use, and which can it not? This is the "
                    "section where the real limits of the whole idea "
                    "show."
                ),
                expert=(
                    "Which links the engine can ride. The honest limits "
                    "live here."
                ),
            )
        ),
        limits=(
            "Out-of-band: Intel Wi-Fi with a held profile (or wired LAN, "
            "which this chassis lacks). Not cellular."
        ),
        region_ids=["wifi", "wwan", "home-router", "mgmt-server"],
        options=[
            CatalogOption(
                id="wifi-profile-sync",
                name="Wi-Fi profile synchronization",
                summary="The firmware learns the networks Windows has joined.",
                details=(
                    L(
                        standard=(
                            "AMT's wireless interface is disabled until enabled, "
                            "and it joins only infrastructure networks whose "
                            "profile it holds (Intel's developer guide). "
                            "Synchronizing profiles from Windows is how a home "
                            "network's name and key reach the firmware. Over Wi-Fi "
                            "the engine uses DHCP and shares the host's IP address."
                        ),
                        novice=(
                            "The management engine's Wi-Fi connection is "
                            "switched off until someone switches it on. "
                            "Even then it will only join networks it "
                            "holds a profile for, a profile being a "
                            "network's name and password. It joins only "
                            "ordinary networks that have a router or "
                            "access point, according to Intel's developer "
                            "guide. Copying profiles across from Windows "
                            "is how the firmware gets to know the name "
                            "and password of a home network. Over Wi-Fi "
                            "the engine uses DHCP, the service that hands "
                            "out network addresses automatically, and it "
                            "shares one address with Windows."
                        ),
                        expert=(
                            "AMT's wireless interface is off until "
                            "enabled and joins only infrastructure "
                            "networks it holds a profile for (Intel's "
                            "developer guide). Profile sync from Windows "
                            "is how a home SSID and key reach firmware. "
                            "DHCP, shared host IP."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cira-tunnel",
                name="Client Initiated Remote Access (CIRA)",
                summary="The firmware dials out, so a home router needs no changes.",
                details=(
                    L(
                        standard=(
                            "A laptop at home cannot be called from outside. With "
                            "CIRA the management engine opens an outbound TLS "
                            "tunnel to the management server and commands travel "
                            "back down it. Keeping that tunnel up over Wi-Fi with "
                            "the host off is the behaviour community threads most "
                            "often report trouble with."
                        ),
                        novice=(
                            "A laptop at home cannot be called from "
                            "outside, because the home router does not "
                            "let incoming calls through. CIRA gets round "
                            "that by having the laptop make the call. The "
                            "management engine opens an encrypted "
                            "connection out to the management server. The "
                            "technician's commands then travel back to "
                            "the laptop along that same connection. "
                            "Keeping the connection up over Wi-Fi while "
                            "the main computer is switched off is the "
                            "thing people on community forums most often "
                            "report having trouble with."
                        ),
                        expert=(
                            "The engine opens an outbound TLS tunnel to "
                            "the management server and commands return "
                            "down it, so home NAT needs no changes. "
                            "Holding it over Wi-Fi with the host off is "
                            "the behaviour community threads most often "
                            "report trouble with."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="wwan-5g",
                name="5G mobile broadband (optional)",
                summary="In-band only. The management engine cannot use it.",
                details=(
                    "Dell's page lists an optional nanoSIM slot and trade "
                    "coverage describes 5G; the modem model was not on the "
                    "page read. Windows drives the modem, so the in-band "
                    "agent works over it. AMT has no cellular path (an "
                    "Intel community answer and the Open AMT "
                    "documentation), so on cellular alone a laptop whose "
                    "Windows is down cannot be reached."
                ),
            ),
            CatalogOption(
                id="dock-ethernet",
                name="Wired LAN through a dock",
                summary="Not modelled: the twin could not confirm it for this laptop.",
                details=(
                    "The PA14260 has no RJ45 port. Whether AMT is "
                    "reachable through the Ethernet port of a particular "
                    "Thunderbolt dock depends on the dock and the "
                    "platform, and no source read for this twin settles "
                    "it for this model. The sibling DellThunderboltDock "
                    "twin covers what a dock's single cable negotiates."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="remote-actions",
        name="Remote actions",
        blurb=(
            L(
                standard=(
                    "What a technician can do through the management engine once "
                    "connected, in the order the trace uses them."
                ),
                novice=(
                    "These are the things a technician can do through the "
                    "management engine once connected to the laptop. They "
                    "are listed in the order the trace uses them."
                ),
                expert=(
                    "The out-of-band actions, in trace order."
                ),
            )
        ),
        limits="Every action here needs the out-of-band channel to be reachable",
        region_ids=["csme", "ec", "panel"],
        options=[
            CatalogOption(
                id="power-control",
                name="Remote power control",
                summary="Power on, power off and reset, with a boot override.",
                details=(
                    "The management engine asks the embedded controller to "
                    "change the host's power state, and can tell firmware "
                    "what to boot next. With the host off this works on AC "
                    "only."
                ),
            ),
            CatalogOption(
                id="kvm",
                name="Hardware KVM",
                summary="The real screen and keyboard, below the operating system.",
                details=(
                    L(
                        standard=(
                            "Keyboard, video and mouse redirection served by the "
                            "management engine from the integrated graphics "
                            "output. It shows firmware setup, boot errors and "
                            "recovery menus, and it survives a restart, none of "
                            "which a remote-desktop program inside Windows can do."
                        ),
                        novice=(
                            "KVM stands for keyboard, video and mouse. "
                            "The management engine sends the technician "
                            "the picture coming out of the laptop's "
                            "built-in graphics, and passes the "
                            "technician's typing and mouse movements back "
                            "in. Because this happens underneath Windows, "
                            "the technician can see screens that appear "
                            "before Windows starts or when it will not "
                            "start: the firmware settings, start-up "
                            "errors and recovery menus. The connection "
                            "also stays up when the laptop restarts. A "
                            "remote-desktop program that runs inside "
                            "Windows can do none of those things."
                        ),
                        expert=(
                            "KVM redirection served by the engine from "
                            "the integrated graphics output: firmware "
                            "setup, boot errors, recovery menus, and it "
                            "survives a restart. No in-OS remote desktop "
                            "can do any of that."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ocr-winre",
                name="One-Click Recovery to WinRE",
                summary="Boot the Windows Recovery Environment on the local disk.",
                details=(
                    L(
                        standard=(
                            "A boot override that starts the recovery partition on "
                            "the SSD. It is what the trace uses. It needs the SSD "
                            "to be working, and it repairs an installation; it "
                            "does not replace one."
                        ),
                        novice=(
                            "This tells the laptop to start up, once, "
                            "from the recovery section of its SSD and not "
                            "from Windows. The Windows Recovery "
                            "Environment stored there is a small repair "
                            "system. This is the action the trace uses. "
                            "It needs the SSD to be working. And it "
                            "repairs the copy of Windows that is already "
                            "on the laptop. It does not put a fresh copy "
                            "in its place."
                        ),
                        expert=(
                            "A boot override into the recovery partition "
                            "on the SSD; the trace's method. Needs a "
                            "working SSD. Repairs an installation, does "
                            "not replace one."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="ocr-https",
                name="One-Click Recovery over HTTPS",
                summary="Boot a recovery image from the network. Wired-only in the docs read.",
                details=(
                    "The option that would re-image a laptop or rescue one "
                    "with a dead disk. The Device Management Toolkit "
                    "documentation read for this twin lists HTTPS boot as "
                    "working over a wired network only, with wireless "
                    "planned. On a laptop with no Ethernet port, the twin "
                    "therefore does not use it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="consent",
        name="User consent",
        blurb=(
            L(
                standard=(
                    "Whether someone at the laptop has to agree before the screen "
                    "is shared. A privacy control with an availability cost."
                ),
                novice=(
                    "Does the person at the laptop have to agree before a "
                    "technician can see their screen? Asking them "
                    "protects their privacy. It also means that no repair "
                    "can be done when nobody is there to agree."
                ),
                expert=(
                    "User consent before screen sharing: a privacy "
                    "control with an availability cost."
                ),
            )
        ),
        limits="Mandatory in Client Control Mode; a policy in Admin Control Mode",
        region_ids=["panel", "csme"],
        options=[
            CatalogOption(
                id="consent-kvm",
                name="Consent required for KVM",
                summary="A six-digit code on the local screen, read out by the user.",
                details=(
                    L(
                        standard=(
                            "The management engine draws the code on the laptop's "
                            "own display and opens no session until it is entered. "
                            "The twin's fleet uses this. A repair then needs a "
                            "person at the laptop, which is the trade."
                        ),
                        novice=(
                            "Before any technician can see the screen, "
                            "the management engine shows a six-digit code "
                            "on the laptop's own display. The technician "
                            "cannot see it. The user has to read it out, "
                            "and no session starts until it is typed in. "
                            "The laptops in this twin work this way. It "
                            "means a repair needs a person sitting at the "
                            "laptop. That is the price of the privacy."
                        ),
                        expert=(
                            "The engine draws a six-digit code on the "
                            "local display and opens no session until it "
                            "is entered. The twin's fleet uses this. "
                            "Cost: a repair needs a person at the laptop."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="consent-none",
                name="No consent required",
                summary="Unattended repair, and a screen that can be watched silently.",
                details=(
                    "Available in Admin Control Mode. It allows a laptop "
                    "to be repaired overnight with nobody present. It also "
                    "removes the one check that a person in the room has "
                    "agreed, which is why many organizations do not choose "
                    "it for employee laptops."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="consoles",
        name="Management consoles",
        blurb=(
            L(
                standard=(
                    "The software on the left of the map. In-band and out-of-band "
                    "tools are usually different products that meet in one console."
                ),
                novice=(
                    "This is the software the technician uses, shown on "
                    "the left of the map. There are usually two separate "
                    "products. One manages the laptop through Windows, "
                    "which is called in-band. The other goes through the "
                    "management engine, which is called out-of-band. The "
                    "technician sees both in one console."
                ),
                expert=(
                    "The software at the left of the map. In-band and "
                    "out-of-band tools are usually separate products "
                    "meeting in one console."
                ),
            )
        ),
        limits="The twin models no particular product",
        region_ids=["it-console", "mgmt-server", "windows"],
        options=[
            CatalogOption(
                id="in-band-agent",
                name="In-band endpoint management",
                summary="An agent inside Windows: inventory, policy, updates.",
                details=(
                    "The ordinary route, and the richer one. It works over "
                    "any network Windows can use, 5G included, and it "
                    "stops when Windows does. The DellOpenManageEnterprise "
                    "twin shows the server-side equivalent of the work "
                    "this agent does, a firmware baseline across a fleet."
                ),
            ),
            CatalogOption(
                id="dell-command-vpro",
                name="Dell Command | Intel vPro Out of Band",
                summary="Dell's plug-in that exposes AMT inside Microsoft Configuration Manager.",
                details=(
                    "Dell's tool for provisioning AMT and running "
                    "out-of-band actions from Configuration Manager. Named "
                    "here so a reader knows what to look for; the twin did "
                    "not verify its feature list against the PA14260."
                ),
            ),
            CatalogOption(
                id="intel-ema",
                name="Intel Endpoint Management Assistant",
                summary="Intel's own console and CIRA server for AMT.",
                details=(
                    "Intel's management server for vPro fleets, including "
                    "laptops outside the corporate network. The Open AMT "
                    "Cloud Toolkit (now the Device Management Toolkit) is "
                    "the open-source equivalent whose documentation this "
                    "twin cites."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory-storage",
        name="Memory and storage",
        blurb=(
            L(
                standard=(
                    "Soldered memory and one NVMe SSD. The SSD matters to this "
                    "twin because the recovery environment lives on it."
                ),
                novice=(
                    "The memory is soldered to the board and cannot be "
                    "changed later. There is one storage drive, an NVMe "
                    "SSD. The drive matters to this twin because the "
                    "repair system that the trace starts up is stored on "
                    "it."
                ),
                expert=(
                    "Soldered memory, one NVMe SSD. The SSD matters "
                    "because WinRE lives on it."
                ),
            )
        ),
        limits="Memory is not upgradable (Dell)",
        region_ids=["memory", "ssd"],
        options=[
            CatalogOption(
                id="mem-32",
                name="32 GB LPDDR5X",
                summary="The configuration on Dell's page, up to 8533 MT/s.",
                details=(
                    "Onboard memory, fixed at purchase. For a fleet that "
                    "keeps laptops four or five years, this is the "
                    "decision that cannot be revisited."
                ),
            ),
            CatalogOption(
                id="mem-64",
                name="64 GB LPDDR5X",
                summary="The reported maximum (Notebookcheck).",
                details="The top memory option reported for the model.",
            ),
            CatalogOption(
                id="ssd-512",
                name="512 GB NVMe SSD",
                summary="Holds Windows and the recovery partition the trace boots.",
                details=(
                    "The configuration on Dell's page. If this drive "
                    "fails, the WinRE repair in the trace has nothing to "
                    "boot, and the laptop is back to needing hands."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="display",
        name="Display",
        blurb=(
            L(
                standard=(
                    "The panel the user looks at is also the screen the technician "
                    "sees through KVM."
                ),
                novice=(
                    "The laptop's screen does two jobs. The user looks at "
                    "it. And through the KVM feature, the technician sees "
                    "the very same picture from far away."
                ),
                expert=(
                    "The user's panel is also what KVM shows the "
                    "technician."
                ),
            )
        ),
        limits="Tandem OLED is listed by Dell and was reported unavailable at launch",
        region_ids=["panel"],
        options=[
            CatalogOption(
                id="ips-1200",
                name="14-inch 1920 x 1200 IPS",
                summary="400 nits, non-touch, anti-glare (Dell).",
                details="The base panel, and one of the two reported at launch.",
            ),
            CatalogOption(
                id="ips-1600",
                name="14-inch 2560 x 1600 IPS",
                summary="The higher-resolution launch panel, 400 nits.",
                details="The second panel reported as available at launch.",
            ),
            CatalogOption(
                id="tandem-oled",
                name="14-inch 2560 x 1600 tandem OLED",
                summary="Listed by Dell; reported as not available at launch.",
                details=(
                    L(
                        standard=(
                            "Tandem OLED stacks two emitting layers so each runs "
                            "less hard. Dell lists the option; Notebookcheck "
                            "reported on 1 April 2026 that it could not be ordered "
                            "at launch, and no source read for this twin confirms "
                            "it has shipped since. The DellAlienwareOLED39 twin "
                            "covers what self-emitting pixels cost and wear."
                        ),
                        novice=(
                            "An OLED screen is made of pixels that each "
                            "give off their own light. A tandem OLED "
                            "stacks two light-giving layers on top of "
                            "each other, so each layer does not have to "
                            "work as hard. Dell lists this screen as a "
                            "choice. Notebookcheck reported on 1 April "
                            "2026 that it could not be ordered when the "
                            "laptop went on sale, and no source read for "
                            "this twin confirms that it has shipped "
                            "since. The DellAlienwareOLED39 twin covers "
                            "what pixels that make their own light cost "
                            "in power and how they wear."
                        ),
                        expert=(
                            "Two stacked emitting layers, each driven "
                            "less hard. Listed by Dell; not orderable at "
                            "launch (Notebookcheck, 1 April 2026) and no "
                            "source read confirms shipment since. See the "
                            "DellAlienwareOLED39 twin for emissive cost "
                            "and wear."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=(
            L(
                standard=(
                    "For this twin, power is a reachability question: is the "
                    "management engine awake when the host is not?"
                ),
                novice=(
                    "In this twin, the question about power is whether "
                    "the laptop can be reached. When the main computer is "
                    "off, is the management engine still awake? That "
                    "depends on whether the laptop is plugged in."
                ),
                expert=(
                    "Power as reachability: is the engine awake when the "
                    "host is not?"
                ),
            )
        ),
        limits="Host off: engine awake on AC only (Intel mobile power policy)",
        region_ids=["ac-adapter", "battery", "ec"],
        options=[
            CatalogOption(
                id="on-ac",
                name="On the AC adapter",
                summary="The engine stays awake with the host off.",
                details=(
                    "The condition the trace depends on. A laptop left on "
                    "its charger or dock overnight can be powered on, "
                    "patched and powered off remotely."
                ),
            ),
            CatalogOption(
                id="battery-60",
                name="60 Wh battery",
                summary="The 3-cell pack on Dell's page.",
                details=(
                    "It powers the management engine whenever the host is "
                    "on. With the host off it does not, by policy, so an "
                    "unplugged laptop in a bag is unreachable. The "
                    "DellProRugged14 twin is about a laptop whose two "
                    "packs keep it from ever turning off; that is a "
                    "different answer to a different problem."
                ),
            ),
            CatalogOption(
                id="battery-40",
                name="40 Wh battery",
                summary="The smaller reported option, for the lightest build.",
                details="Reported alongside the 60 Wh pack; lighter, shorter runtime.",
            ),
        ],
    ),
    CatalogCategory(
        id="trusted-workspace",
        name="Dell Trusted Workspace",
        blurb=(
            L(
                standard=(
                    "Dell's name for the security features of its commercial line. "
                    "Two of them have sibling twins, and both sit beside the "
                    "management engine's story."
                ),
                novice=(
                    "Dell Trusted Workspace is the name Dell gives to the "
                    "security features of its business laptops. Two of "
                    "those features have twins of their own in this repo. "
                    "Both connect to the story of the management engine "
                    "told here."
                ),
                expert=(
                    "Dell's security brand for the commercial line. Two "
                    "features have sibling twins adjacent to this one."
                ),
            )
        ),
        limits="Named for cross-reference; this twin does not model them",
        region_ids=["me-flash", "panel"],
        options=[
            CatalogOption(
                id="safebios",
                name="Dell SafeBIOS",
                summary="Verifying the firmware this whole story depends on.",
                details=(
                    "Out-of-band management trusts the firmware flash "
                    "completely: the management engine's code and AMT's "
                    "settings live there. The DellSafeBIOS twin is about "
                    "checking that firmware has not been tampered with."
                ),
            ),
            CatalogOption(
                id="safeid",
                name="Dell SafeID",
                summary="Keeping user credentials in dedicated hardware.",
                details=(
                    "The DellSafeID twin covers how sign-in credentials "
                    "are kept out of the operating system's reach. It is "
                    "the user-identity counterpart of this twin's "
                    "machine-management story."
                ),
            ),
        ],
    ),
]
