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

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="processor",
        name="Processor",
        blurb=(
            "Intel Core Ultra Series 3 (Panther Lake) with vPro. The "
            "processor choice sets performance; it does not change the "
            "management story, because the management engine is not one of "
            "these cores."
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
            "vPro is a brand over several things. The part this twin is "
            "about is Intel Active Management Technology (AMT), the "
            "out-of-band management firmware that runs on the management "
            "engine."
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
            "AMT does nothing until it is provisioned: given credentials, a "
            "server to trust and the networks it may use. The mode chosen "
            "then decides what can be done without the user."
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
                    "Provisioned from inside Windows without the "
                    "certificate chain. User consent for redirection is "
                    "mandatory. An Intel community thread reports "
                    "out-of-band over Wi-Fi as not available in this mode, "
                    "which would break this twin's trace on a laptop with "
                    "no Ethernet; that is a community report, not "
                    "documentation the twin can cite."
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
            "What the management engine can and cannot ride. This is where "
            "the honest limits are."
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
                    "AMT's wireless interface is disabled until enabled, "
                    "and it joins only infrastructure networks whose "
                    "profile it holds (Intel's developer guide). "
                    "Synchronizing profiles from Windows is how a home "
                    "network's name and key reach the firmware. Over Wi-Fi "
                    "the engine uses DHCP and shares the host's IP address."
                ),
            ),
            CatalogOption(
                id="cira-tunnel",
                name="Client Initiated Remote Access (CIRA)",
                summary="The firmware dials out, so a home router needs no changes.",
                details=(
                    "A laptop at home cannot be called from outside. With "
                    "CIRA the management engine opens an outbound TLS "
                    "tunnel to the management server and commands travel "
                    "back down it. Keeping that tunnel up over Wi-Fi with "
                    "the host off is the behaviour community threads most "
                    "often report trouble with."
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
            "What a technician can do through the management engine once "
            "connected, in the order the trace uses them."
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
                    "Keyboard, video and mouse redirection served by the "
                    "management engine from the integrated graphics "
                    "output. It shows firmware setup, boot errors and "
                    "recovery menus, and it survives a restart, none of "
                    "which a remote-desktop program inside Windows can do."
                ),
            ),
            CatalogOption(
                id="ocr-winre",
                name="One-Click Recovery to WinRE",
                summary="Boot the Windows Recovery Environment on the local disk.",
                details=(
                    "A boot override that starts the recovery partition on "
                    "the SSD. It is what the trace uses. It needs the SSD "
                    "to be working, and it repairs an installation; it "
                    "does not replace one."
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
            "Whether someone at the laptop has to agree before the screen "
            "is shared. A privacy control with an availability cost."
        ),
        limits="Mandatory in Client Control Mode; a policy in Admin Control Mode",
        region_ids=["panel", "csme"],
        options=[
            CatalogOption(
                id="consent-kvm",
                name="Consent required for KVM",
                summary="A six-digit code on the local screen, read out by the user.",
                details=(
                    "The management engine draws the code on the laptop's "
                    "own display and opens no session until it is entered. "
                    "The twin's fleet uses this. A repair then needs a "
                    "person at the laptop, which is the trade."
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
            "The software on the left of the map. In-band and out-of-band "
            "tools are usually different products that meet in one console."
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
            "Soldered memory and one NVMe SSD. The SSD matters to this "
            "twin because the recovery environment lives on it."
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
            "The panel the user looks at is also the screen the technician "
            "sees through KVM."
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
                    "Tandem OLED stacks two emitting layers so each runs "
                    "less hard. Dell lists the option; Notebookcheck "
                    "reported on 1 April 2026 that it could not be ordered "
                    "at launch, and no source read for this twin confirms "
                    "it has shipped since. The DellAlienwareOLED39 twin "
                    "covers what self-emitting pixels cost and wear."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=(
            "For this twin, power is a reachability question: is the "
            "management engine awake when the host is not?"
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
            "Dell's name for the security features of its commercial line. "
            "Two of them have sibling twins, and both sit beside the "
            "management engine's story."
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
