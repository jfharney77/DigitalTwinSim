"""Catalog for the thin-client twin — backend data.

Ten categories: what you choose when you put a desk on the far side of a
network link. Each maps to regions of the map via ``region_ids``; use cases
in ``usecases.py`` reference these ids (enforced in tests/test_catalog.py).
Product facts are from the sources in ``anatomy.py``; anything described as
a claim is Dell's, and network figures are illustrative planning numbers.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="endpoint",
        name="Endpoint hardware",
        blurb=L(
            standard=(
                "The box on the desk. In this design it decodes video and "
                "forwards input, so it needs little processor, little memory "
                "and almost no storage."
            ),
            novice=(
                "The small box on the desk. In this design it does two jobs: "
                "it turns an incoming stream of video into the picture on the "
                "screen, and it sends what you type and click to a computer "
                "somewhere else. For that it needs only a modest processor, a "
                "little memory and almost no storage."
            ),
            expert=(
                "The desk device. It decodes video and forwards input, so it "
                "needs little CPU, little memory and almost no storage."
            ),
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
                details=L(
                    standard=(
                        "Dell lists it beside the Pro Micro Thin Client as "
                        "supported hardware for ThinOS. An estate that already "
                        "has them can move them to ThinOS 10 through Wyse "
                        "Management Suite rather than replace them; the upgrade "
                        "from ThinOS 9 is pushed by policy group."
                    ),
                    novice=(
                        "An older thin client that Dell still lists as able to "
                        "run ThinOS. An organisation that already owns them "
                        "does not have to replace them. They can be moved up "
                        "to ThinOS 10 from the central management console, "
                        "Wyse Management Suite, which sends the upgrade to one "
                        "group of devices at a time."
                    ),
                    expert=(
                        "Still on Dell's ThinOS hardware list. Existing units "
                        "move from ThinOS 9 to 10 through WMS, pushed by "
                        "policy group."
                    ),
                ),
            ),
            CatalogOption(
                id="thinos-on-dell-pro",
                name="ThinOS on an all-in-one or laptop",
                summary="Dell also lists the Dell Pro 24 All-in-One 35W and Dell Pro 14 and 16 Plus laptops.",
                details=L(
                    standard=(
                        "The same operating system on a different shape of "
                        "device: an all-in-one for a reception desk or a ward, "
                        "a laptop for a user who moves. The session behaves the "
                        "same way. A laptop adds the question this twin's link "
                        "strip raises most sharply, because its network is "
                        "whatever Wi-Fi it happens to be on."
                    ),
                    novice=(
                        "The same thin-client operating system on a different "
                        "kind of device. An all-in-one, with the computer "
                        "built into the screen, suits a reception desk or a "
                        "hospital ward. A laptop suits someone who moves "
                        "around. The session works the same way on each. A "
                        "laptop makes the network question on this twin's map "
                        "sharper, because its network is whatever Wi-Fi it "
                        "happens to be on at the time."
                    ),
                    expert=(
                        "ThinOS on an all-in-one or laptop: same session "
                        "behaviour. A laptop sharpens the link question, since "
                        "its network is whatever Wi-Fi it is on."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="endpoint-os",
        name="Endpoint operating system",
        blurb=L(
            standard=(
                "The decision that makes the hero counter true or not. A closed "
                "OS with nowhere to save a file, or a general-purpose one that "
                "has to be locked down."
            ),
            novice=(
                "This is the choice that decides whether the twin's main "
                "claim, that nothing of yours is kept on the device, holds. "
                "One operating system is closed and gives a file nowhere to be "
                "saved. The other is a general-purpose system that an "
                "administrator has to lock down."
            ),
            expert=(
                "The decision behind the hero counter: a closed OS with "
                "nowhere to save a file, or a general-purpose one that must be "
                "locked down."
            ),
        ),
        limits="One operating system per device, chosen at order time or installed afterwards",
        region_ids=["thinos"],
        options=[
            CatalogOption(
                id="thinos-10",
                name="Dell ThinOS 10",
                summary="Dell's closed endpoint OS, formerly Wyse ThinOS; first released February 2025.",
                details=L(
                    standard=(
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
                    novice=(
                        "ThinOS is Dell's operating system made only for thin "
                        "clients. Dell describes it as closed and hard to "
                        "tamper with. Nothing on it is allowed to do anything "
                        "unless permission has been given. It offers no way to "
                        "type commands into it, and no way for outside "
                        "programs to drive it. It runs only applications and "
                        "drivers that Dell has approved. It is designed so "
                        "that no files and no user data are kept on the "
                        "device. It is still software, and software needs "
                        "fixing. Dell published several security notices for "
                        "ThinOS 10 during 2025 and delivered the fixes as new "
                        "versions. Dell calls it the most secure thin client "
                        "operating system. That is Dell's own claim, from its "
                        "own comparison."
                    ),
                    expert=(
                        "Closed, tamper-resistant, zero rights by default, no "
                        "public APIs or shell, Dell-certified applications and "
                        "drivers only, designed to exclude local files and "
                        "user data (Dell). Default Appliance Mode refuses "
                        "customer-built packages. Still patched: several 2025 "
                        "advisories, fixed in new builds. \"Most secure\" is "
                        "Dell's claim from its own January 2025 comparison."
                    ),
                ),
            ),
            CatalogOption(
                id="windows-11-iot",
                name="Windows 11 IoT Enterprise LTSC 2024",
                summary="A full Windows on the same hardware, for peripherals or software ThinOS does not support.",
                details=L(
                    standard=(
                        "The alternative Dell sells on the same box. It runs "
                        "ordinary Windows software and drivers, which is the "
                        "reason to choose it and also the reason this twin's "
                        "claim does not transfer automatically: a general "
                        "operating system has a writable disk and a local user "
                        "profile, so keeping user data off the device becomes "
                        "something the administrator configures and audits, "
                        "not something the design rules out."
                    ),
                    novice=(
                        "The other operating system Dell sells on the same box "
                        "is a full version of Windows. It runs ordinary "
                        "Windows programs and drivers, which is the reason to "
                        "choose it. It is also why this twin's main claim does "
                        "not carry over by itself. A general operating system "
                        "has a drive that can be written to and a place where "
                        "each user's files are kept. Keeping user data off the "
                        "device then becomes something an administrator has to "
                        "set up and keep checking. The design no longer rules "
                        "it out."
                    ),
                    expert=(
                        "Ordinary Windows software and drivers on the same "
                        "hardware. A writable disk and a local profile mean "
                        "keeping user data off the device is configured and "
                        "audited, not designed out."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="boot-trust",
        name="Boot integrity",
        blurb=L(
            standard=(
                "Why the rest of the stack can believe the device: the image "
                "is checked before it runs and updates are checked before they "
                "are applied."
            ),
            novice=(
                "Why everything else can believe what the device says about "
                "itself. Its software is checked before it is allowed to run, "
                "and every update is checked before it is installed."
            ),
            expert=(
                "Why the stack can trust the device: image verified before it "
                "runs, updates verified before they apply."
            ),
        ),
        limits="Properties of the firmware and of how Dell distributes ThinOS; not configurable line items",
        region_ids=["secure-boot", "thinos", "flash"],
        options=[
            CatalogOption(
                id="secure-boot",
                name="UEFI Secure Boot",
                summary="The firmware verifies the OS image's signature and refuses one that fails.",
                details=L(
                    standard=(
                        "Dell cites Secure Boot and AES encryption among "
                        "ThinOS's defences against tampering. In the trace it "
                        "is the first thing that happens after power on, and "
                        "nothing touches the network until it has passed."
                    ),
                    novice=(
                        "When the device is switched on, the first software to "
                        "run checks that the operating system carries a valid "
                        "digital signature, a mark proving it has not been "
                        "altered. If the check fails, the operating system "
                        "does not start. In the trace this is the first thing "
                        "that happens after power on, and the device does not "
                        "use the network at all until the check has passed."
                    ),
                    expert=(
                        "Cited by Dell with AES encryption among ThinOS's "
                        "tamper defences. First step after power on in the "
                        "trace; nothing touches the network before it passes."
                    ),
                ),
            ),
            CatalogOption(
                id="validated-images",
                name="Dell-validated images and packages",
                summary="Only Dell-approved images are applied, checked by checksum and digital signature.",
                details=L(
                    standard=(
                        "Dell says firmware images are validated using "
                        "checksums, digital signatures and encryption keys, and "
                        "that updated broker components are validated by Dell "
                        "before release. An administrator publishes an image "
                        "to the Wyse Management Suite repository; the device "
                        "checks it before installing. Outside Appliance Mode, "
                        "customer-built packages are signed with certificates "
                        "the administrator manages."
                    ),
                    novice=(
                        "Dell says its software for the device is checked in "
                        "several ways before it is accepted, so that a damaged "
                        "or altered copy is rejected. An administrator puts a "
                        "new version in the management console's store, and "
                        "each device checks it before installing it. Where an "
                        "organisation is allowed to add its own software, that "
                        "software has to be signed with certificates the "
                        "administrator controls."
                    ),
                    expert=(
                        "Images validated by checksum, digital signature and "
                        "encryption keys; broker components validated by Dell "
                        "before release. Published to the WMS repository and "
                        "checked by the device before install. Outside "
                        "Appliance Mode, customer packages are signed with "
                        "administrator-managed certificates."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Wyse Management Suite",
        blurb=L(
            standard=(
                "The console that makes a thousand identical devices one "
                "administrative object: groups, policy, packages and firmware."
            ),
            novice=(
                "Wyse Management Suite is the central console for all the thin "
                "clients. It lets an administrator treat a thousand identical "
                "devices as one thing: sort them into groups, give each group "
                "its settings, and send out software and updates."
            ),
            expert=(
                "The console that makes a thousand identical devices one "
                "administrative object: groups, policy, packages, firmware."
            ),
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
                details=L(
                    standard=(
                        "Devices in branch offices and homes check in over the "
                        "internet with no VPN to the management server. Dell "
                        "claims a ThinOS device can be deployed in about one "
                        "minute and auto-configured in about ten with WMS; "
                        "those are Dell's figures."
                    ),
                    novice=(
                        "Here Dell runs the management console on the internet "
                        "for you. Devices in branch offices and in people's "
                        "homes report to it over the internet, with no private "
                        "tunnel back to head office. Dell says a thin client "
                        "can be put in place in about one minute and can set "
                        "itself up in about ten with this console. Those "
                        "figures are Dell's."
                    ),
                    expert=(
                        "Dell-hosted console: branch and home devices check in "
                        "over the internet with no VPN. Dell's figures: "
                        "deployed in about one minute, auto-configured in "
                        "about ten."
                    ),
                ),
            ),
            CatalogOption(
                id="auto-discovery",
                name="Automatic discovery and registration",
                summary="Devices find WMS from DHCP option tags or DNS records.",
                details=L(
                    standard=(
                        "The ThinOS 10 administrator's guide documents "
                        "registration by secure and legacy DHCP option tags, by "
                        "DNS records, and by manual entry. With discovery in "
                        "place a new device needs power and a network cable; "
                        "it finds the server, joins its group and takes that "
                        "group's policy. Compare the DellNativeEdge twin, where "
                        "the same idea is applied to edge servers."
                    ),
                    novice=(
                        "A new device can find the management console without "
                        "anyone typing in an address. The office network can "
                        "tell it where to look when it hands the device its "
                        "network settings, or the device can look the console "
                        "up by name. Once that is arranged, a new device needs "
                        "only power and a network cable. It finds the console, "
                        "joins its group and takes the group's settings. The "
                        "NativeEdge twin applies the same idea to servers at "
                        "remote sites."
                    ),
                    expert=(
                        "Registration by secure or legacy DHCP option tags, "
                        "DNS records, or manual entry (ThinOS 10 "
                        "administrator's guide). A new device needs power and "
                        "a cable. Compare the DellNativeEdge twin."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="broker",
        name="Connection broker",
        blurb=L(
            standard=(
                "The service that decides which desktop a signed-in user gets. "
                "ThinOS carries a client for each of the main ones."
            ),
            novice=(
                "A connection broker is the service that decides which desktop "
                "a person gets after signing in. Several companies make one. "
                "ThinOS includes the software needed to talk to each of the "
                "main ones."
            ),
            expert=(
                "Decides which desktop a signed-in user gets. ThinOS carries a "
                "client for each main broker."
            ),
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
                details=L(
                    standard=(
                        "Azure Virtual Desktop is a desktop service an "
                        "organisation builds in its own Azure subscription; "
                        "Windows 365 is a fixed-price Cloud PC per user. In "
                        "both, Microsoft operates the broker and the gateway, "
                        "so the right-hand side of this twin's map is a cloud "
                        "region. ThinOS 10 documents both, and Microsoft "
                        "Remote Desktop Services for on-premises hosts."
                    ),
                    novice=(
                        "Two ways of renting desktops from Microsoft's cloud. "
                        "With Azure Virtual Desktop an organisation builds its "
                        "own desktop service inside its Microsoft cloud "
                        "account. With Windows 365 it pays a fixed price for a "
                        "ready-made cloud PC for each person. In both cases "
                        "Microsoft runs the broker and the gateway, the door "
                        "that sessions pass through. So the right-hand side of "
                        "this twin's map is one of Microsoft's cloud regions "
                        "and not the organisation's own server room."
                    ),
                    expert=(
                        "AVD is built in the organisation's own Azure "
                        "subscription; Windows 365 is a fixed-price Cloud PC "
                        "per user. Microsoft operates broker and gateway, so "
                        "the map's right-hand side is a cloud region. ThinOS "
                        "10 documents both, and RDS for on-premises hosts."
                    ),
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
        blurb=L(
            standard=(
                "Who the user is and which device is asking, both verified on the far side of the link."
            ),
            novice=(
                "Two questions are answered here: who the user is, and which "
                "device is asking. Both are checked at the far end of the "
                "network, not on the device."
            ),
            expert=(
                "Who the user is and which device is asking, both verified "
                "across the link."
            ),
        ),
        limits="Follows the organisation's identity provider",
        region_ids=["identity"],
        options=[
            CatalogOption(
                id="mfa",
                name="Multi-factor sign-in",
                summary="Dell lists FIDO2 security keys and SAML among supported methods.",
                details=L(
                    standard=(
                        "The credential is checked by the identity provider, "
                        "not by the device, and is not kept on the device "
                        "afterwards. This is the step the DellFortZero twin "
                        "treats as one pillar of seven: identity alone does "
                        "not authorise, but nothing is authorised without it."
                    ),
                    novice=(
                        "Signing in with more than a password, for example "
                        "with a small security key that plugs into the device. "
                        "The check is made by the organisation's sign-in "
                        "service and not by the thin client, and the thin "
                        "client does not keep the password or key afterwards. "
                        "The FortZero twin in this project treats this step as "
                        "one of seven pillars. Knowing who someone is does not "
                        "by itself give them permission. But nothing is "
                        "permitted without it."
                    ),
                    expert=(
                        "Verified by the identity provider, never retained on "
                        "the device. FIDO2 and SAML are among the supported "
                        "methods (Dell). One pillar of seven in the "
                        "DellFortZero twin: necessary, not sufficient."
                    ),
                ),
            ),
            CatalogOption(
                id="scep",
                name="Device certificates by SCEP",
                summary="ThinOS can enrol for certificates automatically (Dell).",
                details=L(
                    standard=(
                        "SCEP, the Simple Certificate Enrolment Protocol, lets "
                        "a device request its own certificate for network "
                        "access such as 802.1X. Certificates are part of the "
                        "configuration the device holds on flash: they "
                        "identify the device, not the user."
                    ),
                    novice=(
                        "A certificate is a digital identity card. A network "
                        "can demand one before it lets a device connect. SCEP "
                        "is a standard way for a device to request its own "
                        "certificate without a person installing it. The "
                        "certificates are part of the settings kept on the "
                        "device's flash storage. They say which device this "
                        "is. They say nothing about who is using it."
                    ),
                    expert=(
                        "Automatic certificate enrolment for network access "
                        "such as 802.1X. Held on flash as configuration: "
                        "device identity, not user identity."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="link",
        name="Network link",
        blurb=L(
            standard=(
                "The dependency. Every keystroke crosses it and comes back as "
                "pixels, so its latency is felt and its outages stop work."
            ),
            novice=(
                "The network connection, which is the one thing a thin client "
                "cannot do without. Everything you type travels across it, and "
                "the result comes back across it as a picture. So you feel any "
                "delay on it, and when it fails, work stops."
            ),
            expert=(
                "The dependency. Every keystroke crosses it and returns as "
                "pixels: latency is felt, outages stop work."
            ),
        ),
        limits="Planning figures here are illustrative; each protocol vendor publishes its own",
        region_ids=["link"],
        options=[
            CatalogOption(
                id="display-protocol",
                name="Display protocol",
                summary="HDX, Blast or RDP: encrypted input up, encoded pixels down.",
                details=L(
                    standard=(
                        "The protocol sends only what changed on screen and "
                        "adapts its quality to the bandwidth it finds. In this "
                        "twin's trace, typing costs about 1.2 Mbit/s down and "
                        "12 kbit/s up, and a full repaint about 5 to 6 Mbit/s "
                        "for a moment. Those are illustrative; video and 4K "
                        "screens cost far more."
                    ),
                    novice=(
                        "The display protocol is the set of rules for carrying "
                        "a desktop across a network. Your typing and clicking "
                        "go one way, encrypted. The picture comes back the "
                        "other way, compressed. It sends only the parts of the "
                        "screen that changed, and it lowers the picture "
                        "quality when the connection is slow. In this twin's "
                        "trace, typing uses very little, and redrawing the "
                        "whole screen uses several times more for a moment. "
                        "Those numbers are illustrative. Video and very "
                        "high-resolution screens need far more."
                    ),
                    expert=(
                        "HDX, Blast or RDP: deltas only, quality adapted to "
                        "bandwidth. In the trace: about 1.2 Mbit/s down and 12 "
                        "kbit/s up while typing, 5 to 6 Mbit/s for a full "
                        "repaint. Illustrative; video and 4K cost far more."
                    ),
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
                details=L(
                    standard=(
                        "The trace's 28 ms round trip and its 40-second "
                        "outage both stand for this kind of link. Latency is "
                        "paid on every keystroke; an outage pauses work "
                        "entirely, because the device has no local "
                        "applications to fall back on. The session and its "
                        "unsaved work survive either."
                    ),
                    novice=(
                        "A long-distance line, Wi-Fi or a home internet "
                        "connection. Here the network stops being something "
                        "you can ignore. In the trace, the delay of 28 "
                        "thousandths of a second there and back, and the 40 "
                        "seconds with no connection, both stand for a link "
                        "like this. You pay the delay on every key you press. "
                        "A break in the connection stops work completely, "
                        "because the device has no programs of its own to "
                        "carry on with. Your session and your unsaved work "
                        "survive both."
                    ),
                    expert=(
                        "The trace's 28 ms round trip and 40-second outage "
                        "stand for this link. Latency is paid per keystroke; "
                        "an outage pauses work, with no local applications to "
                        "fall back on. Session and unsaved work survive."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="desktop-platform",
        name="Where the desktops run",
        blurb=L(
            standard=(
                "The actual computers. A thin client moves the cost of a desk "
                "into a server room or a cloud bill; it does not remove it."
            ),
            novice=(
                "The real computers. A thin client does not get rid of the "
                "cost of a desktop computer. It moves that cost from under the "
                "desk into a server room or onto a cloud provider's bill."
            ),
            expert=(
                "The actual computers. The cost of a desk moves to a server "
                "room or a cloud bill; it is not removed."
            ),
        ),
        limits="Sized per user: processor, memory and storage that used to be under the desk",
        region_ids=["desktop", "hosts"],
        options=[
            CatalogOption(
                id="hci-vdi",
                name="Hyperconverged VDI cluster",
                summary="Desktops on a cluster such as VxRail, grown a node at a time.",
                details=(
                    "VDI, virtual desktop infrastructure, is "
                    + term("VDI", "the practice of running users' desktops as virtual machines on servers")
                    + ". This repo's DellVxRail twin carries a VDI use case "
                      "sized for exactly this workload."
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
                details=L(
                    standard=(
                        "The organisation owns no desktop hosts at all. The "
                        "link strip on the map becomes the internet, and its "
                        "quality becomes the organisation's main lever over "
                        "the user's experience."
                    ),
                    novice=(
                        "Desktop as a service means renting desktops from a "
                        "cloud provider. The organisation owns none of the "
                        "servers they run on. The network strip in the middle "
                        "of this twin's map becomes the public internet. The "
                        "quality of that internet connection becomes the main "
                        "thing the organisation can change to make the "
                        "experience better or worse for its users."
                    ),
                    expert=(
                        "No desktop hosts owned. The link strip becomes the "
                        "internet, and link quality becomes the organisation's "
                        "main lever over user experience."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="user-data",
        name="Profile and file storage",
        blurb=L(
            standard=(
                "Where the work is kept, and so where it is backed up, searched and protected."
            ),
            novice=(
                "Where people's work is really kept. Because it is kept here, "
                "this is also where it is backed up, searched and protected."
            ),
            expert=(
                "Where the work is kept, and so backed up, searched and "
                "protected."
            ),
        ),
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
                details=L(
                    standard=(
                        "A broker policy, not an endpoint one. It decides "
                        "whether the 900 unsaved keystrokes in this twin's "
                        "trace are still there after a lunch break, a night, "
                        "or a weekend. Keeping sessions costs host memory; "
                        "ending them early ends unsaved work."
                    ),
                    novice=(
                        "When a person walks away, or the connection breaks, "
                        "the desktop keeps running with nobody attached to it. "
                        "This setting says how long the broker lets it run "
                        "before closing it. It is a setting on the broker and "
                        "not on the thin client. It decides whether the 900 "
                        "keystrokes of unsaved work in this twin's trace are "
                        "still there after lunch, after a night or after a "
                        "weekend. Keeping sessions alive uses memory on the "
                        "servers. Closing them early throws away unsaved work."
                    ),
                    expert=(
                        "A broker policy, not an endpoint one. Decides whether "
                        "the trace's 900 unsaved keystrokes outlast a lunch "
                        "break, a night or a weekend. Retention costs host "
                        "memory; early logoff costs unsaved work."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="peripherals",
        name="Monitors and peripherals",
        blurb=L(
            standard=(
                "What is physically on the desk, and what is allowed to plug into it."
            ),
            novice=(
                "The things that are physically on the desk, and the rules "
                "about what may be plugged in."
            ),
            expert=(
                "What is on the desk and what may plug into it."
            ),
        ),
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
                details=L(
                    standard=(
                        "A headset or a smart-card reader usually is; a USB "
                        "storage stick is the administrator's decision. If it "
                        "is allowed, it is redirected into the session in the "
                        "datacentre, so the organisation's controls on the "
                        "desktop apply to it. This is the main way data can "
                        "physically leave through a thin client, which is why "
                        "it is a policy an administrator has to grant."
                    ),
                    novice=(
                        "A rule about what happens when something is plugged "
                        "into the thin client's USB sockets. A headset or a "
                        "card reader is usually passed through to the desktop. "
                        "A USB memory stick is for the administrator to "
                        "decide. If it is allowed, it is connected to the "
                        "desktop in the data centre and not to the thin "
                        "client, so all the organisation's controls on that "
                        "desktop apply to it. This is the main way data could "
                        "physically leave through a thin client. That is why "
                        "an administrator has to grant it deliberately."
                    ),
                    expert=(
                        "Headsets and smart-card readers are usually "
                        "redirected; storage is the administrator's call. "
                        "Redirected devices attach to the session in the "
                        "datacentre, under its controls. The main physical "
                        "exfiltration path, hence an explicit grant."
                    ),
                ),
            ),
        ],
    ),
]
