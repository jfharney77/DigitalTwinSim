"""Catalog for the thin-client twin — backend data.

Ten categories: what you choose when you put a desk on the far side of a
network link. Each maps to regions of the map via ``region_ids``; use cases
in ``usecases.py`` reference these ids (enforced in tests/test_catalog.py).
Product facts are from the sources in ``anatomy.py``; anything described as
a claim is Dell's, and network figures are illustrative planning numbers.
"""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="endpoint",
        name="Endpoint hardware",
        blurb=(
            "The box on the desk. In this design it decodes video and "
            "forwards input, so it needs little processor, little memory "
            "and almost no storage."
        ),
        limits="ThinOS 10 runs on Dell's listed devices; Dell also offers it for eligible Dell Pro, Dell Pro Max and third-party x86 hardware",
        region_ids=["soc", "flash"],
        options=[
            CatalogOption(
                id="pro-micro-thin-client",
                name="Dell Pro Micro Thin Client (Q9M1260)",
                summary="Passively cooled micro desktop on Intel N150, N250 or Core 3 N350.",
                details=(
                    "Intel Twin Lake processors of up to 7 W, 8 or 16 GB of "
                    "DDR5-5600 in a single channel, one M.2 2230 slot for a "
                    "UFS 2.1 or PCIe module (Dell lists 128 GB UFS), a "
                    "second M.2 slot for Wi-Fi 6E or Wi-Fi 7, optional port "
                    "modules up to 1 GbE optical fibre, and power from a "
                    "65 W USB Type-C port; 182 x 178 x 36 mm with no fan "
                    "(Notebookcheck). Sold with ThinOS 10.x, Windows 11 IoT "
                    "Enterprise LTSC 2024, or no operating system (Dell). "
                    "This twin's trace is drawn on the N150, 8 GB, ThinOS "
                    "configuration."
                ),
            ),
            CatalogOption(
                id="optiplex-3000-thin-client",
                name="OptiPlex 3000 Thin Client",
                summary="The previous-generation fixed thin client, still on Dell's ThinOS hardware list.",
                details=(
                    "Dell lists it beside the Pro Micro Thin Client as "
                    "supported hardware for ThinOS. An estate that already "
                    "has them can move them to ThinOS 10 through Wyse "
                    "Management Suite rather than replace them; the upgrade "
                    "from ThinOS 9 is pushed by policy group."
                ),
            ),
            CatalogOption(
                id="thinos-on-dell-pro",
                name="ThinOS on an all-in-one or laptop",
                summary="Dell also lists the Dell Pro 24 All-in-One 35W and Dell Pro 14 and 16 Plus laptops.",
                details=(
                    "The same operating system on a different shape of "
                    "device: an all-in-one for a reception desk or a ward, "
                    "a laptop for a user who moves. The session behaves the "
                    "same way. A laptop adds the question this twin's link "
                    "strip raises most sharply, because its network is "
                    "whatever Wi-Fi it happens to be on."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="endpoint-os",
        name="Endpoint operating system",
        blurb=(
            "The decision that makes the hero counter true or not. A closed "
            "OS with nowhere to save a file, or a general-purpose one that "
            "has to be locked down."
        ),
        limits="One operating system per device, chosen at order time or installed afterwards",
        region_ids=["thinos"],
        options=[
            CatalogOption(
                id="thinos-10",
                name="Dell ThinOS 10",
                summary="Dell's closed endpoint OS, formerly Wyse ThinOS; first released February 2025.",
                details=(
                    "Dell describes ThinOS as a closed, tamper-resistant "
                    "architecture that begins with zero rights by default, "
                    "exposes no public APIs or command shell, supports only "
                    "Dell-certified applications and drivers, and is "
                    "designed to exclude local files and user data. Its "
                    "default Appliance Mode does not accept customer-built "
                    "application packages. It is still software that gets "
                    "patched: Dell published several security advisories "
                    "for ThinOS 10 in 2025, with fixes delivered as new "
                    "builds. Dell calls it the most secure thin client "
                    "operating system; that is Dell's claim, based on its "
                    "own January 2025 comparison."
                ),
            ),
            CatalogOption(
                id="windows-11-iot",
                name="Windows 11 IoT Enterprise LTSC 2024",
                summary="A full Windows on the same hardware, for peripherals or software ThinOS does not support.",
                details=(
                    "The alternative Dell sells on the same box. It runs "
                    "ordinary Windows software and drivers, which is the "
                    "reason to choose it and also the reason this twin's "
                    "claim does not transfer automatically: a general "
                    "operating system has a writable disk and a local user "
                    "profile, so keeping user data off the device becomes "
                    "something the administrator configures and audits, "
                    "not something the design rules out."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="boot-trust",
        name="Boot integrity",
        blurb=(
            "Why the rest of the stack can believe the device: the image "
            "is checked before it runs and updates are checked before they "
            "are applied."
        ),
        limits="Properties of the firmware and of how Dell distributes ThinOS; not configurable line items",
        region_ids=["secure-boot", "thinos", "flash"],
        options=[
            CatalogOption(
                id="secure-boot",
                name="UEFI Secure Boot",
                summary="The firmware verifies the OS image's signature and refuses one that fails.",
                details=(
                    "Dell cites Secure Boot and AES encryption among "
                    "ThinOS's defences against tampering. In the trace it "
                    "is the first thing that happens after power on, and "
                    "nothing touches the network until it has passed."
                ),
            ),
            CatalogOption(
                id="validated-images",
                name="Dell-validated images and packages",
                summary="Only Dell-approved images are applied, checked by checksum and digital signature.",
                details=(
                    "Dell says firmware images are validated using "
                    "checksums, digital signatures and encryption keys, and "
                    "that updated broker components are validated by Dell "
                    "before release. An administrator publishes an image "
                    "to the Wyse Management Suite repository; the device "
                    "checks it before installing. Outside Appliance Mode, "
                    "customer-built packages are signed with certificates "
                    "the administrator manages."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Wyse Management Suite",
        blurb=(
            "The console that makes a thousand identical devices one "
            "administrative object: groups, policy, packages and firmware."
        ),
        limits="Standard is on premises; Pro runs on premises or in Dell's public cloud",
        region_ids=["wms"],
        options=[
            CatalogOption(
                id="wms-standard",
                name="WMS Standard",
                summary="The no-cost on-premises edition, licensed by registration.",
                details=(
                    "Enough to register devices, place them in groups and "
                    "push policy and firmware. Dell's comparison sheet "
                    "lists what it leaves to Pro."
                ),
            ),
            CatalogOption(
                id="wms-pro-private",
                name="WMS Pro, on premises",
                summary="The licensed edition run in the organisation's own datacentre.",
                details=(
                    "For estates that need the fuller feature set and "
                    "cannot, or will not, have endpoints managed from a "
                    "public cloud. Dell positions the on-premises option "
                    "for air-gapped and datacentre-controlled environments."
                ),
            ),
            CatalogOption(
                id="wms-pro-cloud",
                name="WMS Pro, public cloud",
                summary="The same console hosted by Dell, reachable from any network.",
                details=(
                    "Devices in branch offices and homes check in over the "
                    "internet with no VPN to the management server. Dell "
                    "claims a ThinOS device can be deployed in about one "
                    "minute and auto-configured in about ten with WMS; "
                    "those are Dell's figures."
                ),
            ),
            CatalogOption(
                id="auto-discovery",
                name="Automatic discovery and registration",
                summary="Devices find WMS from DHCP option tags or DNS records.",
                details=(
                    "The ThinOS 10 administrator's guide documents "
                    "registration by secure and legacy DHCP option tags, by "
                    "DNS records, and by manual entry. With discovery in "
                    "place a new device needs power and a network cable; "
                    "it finds the server, joins its group and takes that "
                    "group's policy. Compare the DellNativeEdge twin, where "
                    "the same idea is applied to edge servers."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="broker",
        name="Connection broker",
        blurb=(
            "The service that decides which desktop a signed-in user gets. "
            "ThinOS carries a client for each of the main ones."
        ),
        limits="Set by the desktop platform the organisation already runs; the endpoint follows it",
        region_ids=["broker", "gateway"],
        options=[
            CatalogOption(
                id="citrix",
                name="Citrix",
                summary="Citrix Virtual Apps and Desktops or Citrix DaaS, over the HDX protocol.",
                details=(
                    "The administrator's guide has a full section on "
                    "configuring Citrix, including Citrix Cloud services "
                    "and Citrix ADC as the gateway."
                ),
            ),
            CatalogOption(
                id="omnissa-horizon",
                name="Omnissa Horizon",
                summary="Formerly VMware Horizon, over the Blast protocol.",
                details=(
                    "Omnissa is the company that took over VMware's "
                    "end-user computing products in 2024. ThinOS 10 "
                    "documents its configuration under that name."
                ),
            ),
            CatalogOption(
                id="microsoft-avd-w365",
                name="Azure Virtual Desktop and Windows 365",
                summary="Microsoft's cloud desktops, over RDP.",
                details=(
                    "Azure Virtual Desktop is a desktop service an "
                    "organisation builds in its own Azure subscription; "
                    "Windows 365 is a fixed-price Cloud PC per user. In "
                    "both, Microsoft operates the broker and the gateway, "
                    "so the right-hand side of this twin's map is a cloud "
                    "region. ThinOS 10 documents both, and Microsoft "
                    "Remote Desktop Services for on-premises hosts."
                ),
            ),
            CatalogOption(
                id="other-brokers",
                name="Amazon WorkSpaces and others",
                summary="Dell's ThinOS page lists Amazon WorkSpaces; the guide adds Leostream, Parallels RAS and Systancia.",
                details=(
                    "Listed for completeness. The trace in this twin does "
                    "not depend on which broker is used: every one of them "
                    "authenticates, names a desktop, and remembers a "
                    "disconnected session."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="identity",
        name="Sign-in and certificates",
        blurb="Who the user is and which device is asking, both verified on the far side of the link.",
        limits="Follows the organisation's identity provider",
        region_ids=["identity"],
        options=[
            CatalogOption(
                id="mfa",
                name="Multi-factor sign-in",
                summary="Dell lists FIDO2 security keys and SAML among supported methods.",
                details=(
                    "The credential is checked by the identity provider, "
                    "not by the device, and is not kept on the device "
                    "afterwards. This is the step the DellFortZero twin "
                    "treats as one pillar of seven: identity alone does "
                    "not authorise, but nothing is authorised without it."
                ),
            ),
            CatalogOption(
                id="scep",
                name="Device certificates by SCEP",
                summary="ThinOS can enrol for certificates automatically (Dell).",
                details=(
                    "SCEP, the Simple Certificate Enrolment Protocol, lets "
                    "a device request its own certificate for network "
                    "access such as 802.1X. Certificates are part of the "
                    "configuration the device holds on flash: they "
                    "identify the device, not the user."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="link",
        name="Network link",
        blurb=(
            "The dependency. Every keystroke crosses it and comes back as "
            "pixels, so its latency is felt and its outages stop work."
        ),
        limits="Planning figures here are illustrative; each protocol vendor publishes its own",
        region_ids=["link"],
        options=[
            CatalogOption(
                id="display-protocol",
                name="Display protocol",
                summary="HDX, Blast or RDP: encrypted input up, encoded pixels down.",
                details=(
                    "The protocol sends only what changed on screen and "
                    "adapts its quality to the bandwidth it finds. In this "
                    "twin's trace, typing costs about 1.2 Mbit/s down and "
                    "12 kbit/s up, and a full repaint about 5 to 6 Mbit/s "
                    "for a moment. Those are illustrative; video and 4K "
                    "screens cost far more."
                ),
            ),
            CatalogOption(
                id="wired-office",
                name="Wired office network",
                summary="Gigabit Ethernet to a datacentre on the same campus: latency of a few milliseconds.",
                details=(
                    "The easy case. The Pro Micro Thin Client takes "
                    "optional port modules, including 1 GbE optical fibre "
                    "for sites that run fibre to the desk (Notebookcheck)."
                ),
            ),
            CatalogOption(
                id="wan-or-wifi",
                name="WAN, Wi-Fi or home broadband",
                summary="Where the link stops being free: tens of milliseconds, and it sometimes drops.",
                details=(
                    "The trace's 28 ms round trip and its 40-second "
                    "outage both stand for this kind of link. Latency is "
                    "paid on every keystroke; an outage pauses work "
                    "entirely, because the device has no local "
                    "applications to fall back on. The session and its "
                    "unsaved work survive either."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="desktop-platform",
        name="Where the desktops run",
        blurb=(
            "The actual computers. A thin client moves the cost of a desk "
            "into a server room or a cloud bill; it does not remove it."
        ),
        limits="Sized per user: processor, memory and storage that used to be under the desk",
        region_ids=["desktop", "hosts"],
        options=[
            CatalogOption(
                id="hci-vdi",
                name="Hyperconverged VDI cluster",
                summary="Desktops on a cluster such as VxRail, grown a node at a time.",
                details=(
                    "VDI, virtual desktop infrastructure, is the practice "
                    "of running users' desktops as virtual machines on "
                    "servers. This repo's DellVxRail twin carries a VDI "
                    "use case sized for exactly this workload."
                ),
            ),
            CatalogOption(
                id="private-cloud",
                name="Disaggregated private cloud",
                summary="Compute and storage pooled separately, as in the DellPrivateCloud twin.",
                details=(
                    "Useful when user data grows faster than the number "
                    "of users: profile and file storage can be scaled "
                    "without buying more desktop hosts."
                ),
            ),
            CatalogOption(
                id="cloud-daas",
                name="Cloud desktops (DaaS)",
                summary="Desktop as a service: Windows 365, Azure Virtual Desktop, Citrix DaaS, Amazon WorkSpaces.",
                details=(
                    "The organisation owns no desktop hosts at all. The "
                    "link strip on the map becomes the internet, and its "
                    "quality becomes the organisation's main lever over "
                    "the user's experience."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="user-data",
        name="Profile and file storage",
        blurb="Where the work is kept, and so where it is backed up, searched and protected.",
        limits="Entirely on the far side of the link",
        region_ids=["profile-store"],
        options=[
            CatalogOption(
                id="profile-and-files",
                name="Profile containers and file shares",
                summary="The user's settings and documents on datacentre or cloud storage.",
                details=(
                    "Typically a scale-out file system such as the one in "
                    "the DellPowerScale twin, or the cloud provider's "
                    "storage. Because all user data is here, this is the "
                    "one place that has to be backed up; the endpoints "
                    "have nothing to back up."
                ),
            ),
            CatalogOption(
                id="session-retention",
                name="Disconnected-session retention",
                summary="How long the broker keeps a session nobody is attached to.",
                details=(
                    "A broker policy, not an endpoint one. It decides "
                    "whether the 900 unsaved keystrokes in this twin's "
                    "trace are still there after a lunch break, a night, "
                    "or a weekend. Keeping sessions costs host memory; "
                    "ending them early ends unsaved work."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="peripherals",
        name="Monitors and peripherals",
        blurb="What is physically on the desk, and what is allowed to plug into it.",
        limits="Governed by WMS policy; ThinOS starts with zero rights by default (Dell)",
        region_ids=["monitor", "keyboard-mouse"],
        options=[
            CatalogOption(
                id="monitors",
                name="Monitors",
                summary="One or more displays; resolution sets the pixel stream's cost.",
                details=(
                    "The frame held in the device's memory, and the "
                    "bandwidth a repaint needs, both scale with pixel "
                    "count. The trace assumes a single 1920 x 1080 screen."
                ),
            ),
            CatalogOption(
                id="usb-policy",
                name="USB redirection policy",
                summary="Whether a USB device plugged into the desk is passed through to the desktop.",
                details=(
                    "A headset or a smart-card reader usually is; a USB "
                    "storage stick is the administrator's decision. If it "
                    "is allowed, it is redirected into the session in the "
                    "datacentre, so the organisation's controls on the "
                    "desktop apply to it. This is the main way data can "
                    "physically leave through a thin client, which is why "
                    "it is a policy an administrator has to grant."
                ),
            ),
        ],
    ),
]
