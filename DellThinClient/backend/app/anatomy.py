"""Map of a Dell thin-client deployment, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 60 coordinate space that the frontend renders as SVG.
Geometry is stylized — a mental model of where things are kept, not a
network diagram (project scope guardrail).

The drawing is built around one boundary, the network link, drawn as a
narrow vertical strip. Everything left of it is on the desk: the monitor,
the keyboard and mouse, Dell ThinOS 10, the Intel N150 and its memory, the
small flash device and the Secure Boot firmware. Everything right of it is
somewhere else. Across the top right is the control plane: Wyse Management
Suite, the identity provider and the connection broker. Below it is where
the desktop actually runs: the protocol gateway, the virtual desktop, the
host servers, and the storage that holds the user's profile and files.

The geometry makes the twin's argument in space. The only region of kind
``userdata`` is on the right; the virtual desktop is the largest thing
drawn; and the desk's own storage is one of the smallest. The Dell Pro Micro
Thin Client is the same drawing whichever broker is used; the right-hand
side stands for a Citrix, Omnissa Horizon or Microsoft estate alike.
"""

from __future__ import annotations

from .leveling import L
from .models import SourceLink, StackAnatomy, StackRegion, Stat, Photo

#: A licensed photograph, locked in ``photos.lock.json`` (docs/IMAGE_PIPELINE.md).
PHOTO_WYSE_5070 = Photo(
    url="/photos/wyse-5070-1600.webp",
    caption="A Dell Wyse 5070, an earlier Dell thin client from the same family, not the Pro Micro Thin Client this twin models. The box on the desk is this small because the desktop runs somewhere else.",
    credit="-stk · CC BY-SA 4.0 · Wikimedia Commons",
)

ANATOMY = StackAnatomy(
    id="thin-client-thinos10",
    name="Dell Pro Micro Thin Client · ThinOS 10 · Wyse Management Suite",
    vendor="Dell Technologies",
    form_factor="Passively cooled micro desktop, 182 x 178 x 36 mm (Notebookcheck)",
    generation="Dell ThinOS 10.x on Intel Twin Lake (N150 / N250 / Core 3 N350)",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "A thin client is a small, simple computer whose only job is to "
            "show you a desktop that is running on a bigger computer "
            "somewhere else. This map is drawn around the one line that "
            "matters: the tall narrow strip in the middle is the network. "
            "Everything to its left is on your desk: a monitor, a keyboard "
            "and mouse, and a small box (Dell's Pro Micro Thin Client) "
            "running a deliberately limited operating system called ThinOS. "
            "Everything to its right is in a datacentre or a cloud: the "
            "management console that tells the box how to behave (Wyse "
            "Management Suite, or WMS), the service that checks who you are, "
            "the broker that knows which desktop is yours, and the desktop "
            "itself with your files beside it. When you type, your key "
            "presses travel right. A picture of the screen travels left. "
            "Nothing else crosses. So when you sign out, or someone pulls "
            "the plug, the box on the desk has nothing of yours in it: no "
            "documents, no downloads, no saved passwords. Dell says ThinOS "
            "is designed without anywhere to keep local files or user data. "
            "The price is that the desk depends on the network. If the "
            "strip in the middle stops working, so do you, until it comes "
            "back."
        ),
        plain=(
            "A thin client is an endpoint whose job is to display a desktop "
            "that runs elsewhere. The map is built around the network link, "
            "the narrow strip in the middle. Left of it is the desk: "
            "monitor, keyboard and mouse, and a Dell Pro Micro Thin Client "
            "running ThinOS 10, Dell's locked-down endpoint operating "
            "system. Right of it is the datacentre or cloud: Wyse "
            "Management Suite (WMS), the console that sends the device its "
            "policy; the identity provider; the connection broker, which "
            "knows which desktop belongs to whom; and the virtual desktop "
            "with the storage that holds the user's profile and files. "
            "Keystrokes go up the link and pixels come down, and nothing "
            "else crosses. After sign-out or a power cut the device holds "
            "an operating system and a policy, and none of the user's data; "
            "Dell says the firmware is designed to exclude local files and "
            "user data. The cost is the link: no network, no desktop, until "
            "the network returns."
        ),
        standard=(
            "A thin client is an endpoint that displays a desktop running "
            "somewhere else, and this map is drawn around the boundary that "
            "makes that true: the network link, the narrow strip in the "
            "middle. To its left is the desk: the monitor, the keyboard and "
            "mouse, and a Dell Pro Micro Thin Client (an Intel N150-class "
            "micro desktop) running Dell ThinOS 10, the closed endpoint "
            "operating system Dell formerly sold as Wyse ThinOS. To its "
            "right, across the top, is the control plane: Wyse Management "
            "Suite (WMS), which pushes policy, packages and firmware; the "
            "identity provider; and the connection broker (Citrix, Omnissa "
            "Horizon, or Microsoft Azure Virtual Desktop and Windows 365), "
            "which decides which desktop a user gets. Below that is where "
            "the work happens: a display-protocol gateway, the virtual "
            "desktop, its host servers, and the storage holding the profile "
            "and files. During a session, input goes up the link and "
            "encoded pixels come down; nothing else crosses. Dell states "
            "that ThinOS is designed to exclude local files and user data, "
            "so the only storage of the user's work on this map is on the "
            "right. The dependency is the link itself: when it drops, the "
            "session waits in the datacentre and the user waits at the desk."
        ),
        technical=(
            "Endpoint, link, control plane, desktop estate. Left: display, "
            "HID, a Dell Pro Micro Thin Client (Twin Lake N150-class, DDR5, "
            "UFS or M.2 flash) on ThinOS 10 with UEFI Secure Boot. Right, "
            "top: WMS (policy, packages, firmware), IdP, connection broker "
            "(Citrix, Omnissa Horizon, AVD / Windows 365). Right, below: "
            "protocol gateway, VDI desktop, hosts, profile and file "
            "storage. Session traffic is input up and encoded frames down "
            "over HDX, Blast or RDP. Dell states ThinOS excludes local "
            "files and user data; the only userdata region is "
            "datacentre-side. Availability depends on the link: a drop "
            "leaves the session disconnected but alive."
        ),
        expert=(
            "ThinOS 10 endpoint, one link, WMS + IdP + broker, gateway, VDI "
            "desktop, profile store. Input up, frames down. User data "
            "persists datacentre-side only (Dell's design claim). The link "
            "is the dependency."
        ),
    ),
    regions=[
        # ---- The desk ---------------------------------------------------
        StackRegion(
            id="monitor", kind="display", label="Monitor", zone="endpoint",
            x=4, y=4, w=26, h=14,
            description=(
                "Where the pixels land. The monitor shows whatever frame the "
                "thin client last decoded; it stores nothing. The picture "
                "of your document exists here only while it is being shown."
            ),
        ),
        StackRegion(
            id="keyboard-mouse", kind="input", label="Keyboard and mouse", zone="endpoint",
            x=4, y=20, w=26, h=6,
            description=(
                "Where the keystrokes start. Each key press and pointer "
                "movement is sent up the link to the desktop, which is "
                "where it takes effect. Input is a few kilobits per second, "
                "a tiny fraction of what comes back down as pixels."
            ),
        ),
        StackRegion(
            id="thinos", photo=PHOTO_WYSE_5070, kind="os", label="ThinOS 10", zone="endpoint",
            x=4, y=28, w=26, h=8,
            description=(
                "Dell ThinOS 10, the endpoint operating system Dell "
                "formerly sold as Wyse ThinOS; its first release was in "
                "February 2025. Dell describes it as a closed, "
                "tamper-resistant architecture that starts with zero rights "
                "by default, has no public APIs or command shell, runs only "
                "Dell-certified applications and drivers, and is designed "
                "to exclude local files and user data. It carries the "
                "broker clients (Citrix, Omnissa Horizon, Azure Virtual "
                "Desktop, Windows 365, Microsoft RDS, Amazon WorkSpaces and "
                "others) and the display-protocol clients that decode the "
                "pixel stream. Dell applies only images it has validated by "
                "checksum and digital signature. Dell has also published "
                "security advisories and fixes for ThinOS 10, so closed "
                "does not mean it never needs patching; the patches arrive "
                "through Wyse Management Suite. How the image is laid out "
                "on the flash device is not published."
            ),
        ),
        StackRegion(
            id="soc", kind="soc", label="N150 + 8 GB", zone="endpoint",
            x=4, y=38, w=12, h=9,
            description=(
                "The Intel Processor N150 (Twin Lake, four efficient cores, "
                "up to 7 W) and 8 GB of DDR5-5600 memory in the base Dell "
                "Pro Micro Thin Client; N250 and Core 3 N350 processors and "
                "16 GB are options (Notebookcheck). It is passively cooled. "
                "Its job in a session is to decode the incoming pixel "
                "stream and hold the current frame in memory. That memory "
                "is volatile: the frame is gone the moment power is."
            ),
        ),
        StackRegion(
            id="flash", kind="flash", label="128 GB flash", zone="endpoint",
            x=18, y=38, w=12, h=9,
            description=(
                "The device's only storage: one M.2 2230 slot taking a UFS "
                "2.1 or PCIe module (Notebookcheck); Dell lists a 128 GB "
                "UFS option. It holds the ThinOS image and the policy and "
                "certificates Wyse Management Suite delivered. That is "
                "configuration: which broker to contact, which settings to "
                "apply. It is not the user's data. In this twin its "
                "contents are the same at the last step as at the first."
            ),
        ),
        StackRegion(
            id="secure-boot", kind="trust", label="Secure Boot", zone="endpoint",
            x=4, y=49, w=26, h=7,
            description=(
                "UEFI Secure Boot: firmware that checks the operating "
                "system image's signature before running it, so a modified "
                "image does not start. Dell cites Secure Boot and AES "
                "encryption among ThinOS's protections against tampering. "
                "It is the reason the rest of the stack can trust what the "
                "device says about itself."
            ),
        ),
        # ---- The link ---------------------------------------------------
        StackRegion(
            id="link", kind="link", label="Network link", zone="network",
            x=36, y=4, w=6, h=52,
            description=(
                "The network between the desk and everything else: office "
                "Ethernet or Wi-Fi, a WAN, the internet. It is the only "
                "thing joining the two sides of this map, and the product's "
                "one real dependency. In a session it carries encrypted "
                "input upward and encoded pixels downward. Its latency is "
                "the delay between a key press and the changed picture; "
                "when it drops, the session keeps running on the far side "
                "and the desk shows nothing new until it returns."
            ),
        ),
        # ---- The control plane -------------------------------------------
        StackRegion(
            id="wms", kind="wms", label="WMS", zone="control",
            x=48, y=4, w=14, h=9,
            description=(
                "Wyse Management Suite (WMS), Dell's console for thin "
                "clients. It keeps devices in groups and gives each group a "
                "policy; it also holds the repository of ThinOS firmware "
                "and application packages and schedules their rollout. A "
                "device finds it through DHCP option tags, DNS records or "
                "manual entry and checks in after booting. It comes as a "
                "Standard edition and as Pro, on premises or in Dell's "
                "public cloud. WMS configures the device and then stands "
                "aside: no pixel and no keystroke of a session passes "
                "through it."
            ),
        ),
        StackRegion(
            id="identity", kind="identity", label="Identity", zone="control",
            x=64, y=4, w=14, h=9,
            description=(
                "The identity provider: the directory that checks the "
                "user's password and second factor. ThinOS supports "
                "multi-factor sign-in including FIDO2 keys and SAML (Dell). "
                "The credential is verified here, on the far side of the "
                "link, and is not kept on the device."
            ),
        ),
        StackRegion(
            id="broker", kind="broker", label="Broker", zone="control",
            x=80, y=4, w=16, h=9,
            description=(
                "The connection broker: the service that knows which "
                "desktops exist and which one a signed-in user is entitled "
                "to. Citrix, Omnissa Horizon (formerly VMware Horizon), "
                "Microsoft Azure Virtual Desktop and Windows 365 each "
                "provide one, and ThinOS carries a client for each. The "
                "broker also remembers a disconnected session, which is "
                "how a user gets the same desktop back after a link drop."
            ),
        ),
        # ---- Where the desktop runs --------------------------------------
        StackRegion(
            id="gateway", kind="gateway", label="Protocol gateway", zone="datacentre",
            x=48, y=19, w=10, h=37,
            description=(
                "The front door for the display protocol (Citrix HDX, "
                "Omnissa Blast, or Microsoft RDP): it accepts the "
                "encrypted connection from the device and relays it to the "
                "user's desktop. In a cloud service such as Azure Virtual "
                "Desktop or Windows 365 the provider runs it. Pixels leave "
                "through it and input arrives through it."
            ),
        ),
        StackRegion(
            id="desktop", kind="desktop", label="Your desktop", zone="datacentre",
            x=61, y=19, w=35, h=16,
            description=(
                "The virtual desktop: a Windows session running on a "
                "server, with the user's applications and the open "
                "document in its memory. This is the computer the user is "
                "actually using, which is why it is the largest thing on "
                "the map. It keeps running when the link drops and when "
                "the thin client loses power; the broker marks the session "
                "disconnected and waits."
            ),
        ),
        StackRegion(
            id="hosts", kind="host", label="Host servers", zone="datacentre",
            x=61, y=37, w=16, h=19,
            description=(
                "The servers the desktops run on: a hyperconverged cluster "
                "such as the one in this repo's DellVxRail twin, a "
                "disaggregated private cloud as in DellPrivateCloud, or a "
                "public cloud region. The processor and memory the user's "
                "applications consume are here, shared among many desktops."
            ),
        ),
        StackRegion(
            id="profile-store", kind="userdata", label="Profile and files", zone="datacentre",
            x=79, y=37, w=17, h=19,
            description=(
                "Where the work is kept: the user's profile, documents and "
                "application data, on storage in the datacentre or cloud. "
                "It is the only region of its kind on the map, and it is "
                "on this side of the link. A saved file lands here, which "
                "is also where it is backed up and where access to it is "
                "controlled."
            ),
        ),
    ],
    stats=[
        Stat(label="Endpoint", value="Dell Pro Micro Thin Client (Q9M1260)"),
        Stat(label="Processors", value="Intel N150 (base) · N250 · Core 3 N350, up to 7 W (Notebookcheck)"),
        Stat(label="Memory", value="8 GB DDR5-5600, 16 GB option, single channel (Notebookcheck)"),
        Stat(label="Storage", value="One M.2 2230 slot, UFS 2.1 or PCIe; 128 GB UFS listed by Dell"),
        Stat(label="Cooling · power", value="Passive · 65 W USB Type-C (Notebookcheck)"),
        Stat(label="Operating system", value="Dell ThinOS 10.x, or Windows 11 IoT Enterprise LTSC 2024"),
        Stat(label="ThinOS 10 first release", value="February 2025 (Dell)"),
        Stat(label="Brokers ThinOS documents", value="Citrix · Omnissa Horizon · Azure Virtual Desktop · Windows 365 · Microsoft RDS · Amazon WorkSpaces"),
        Stat(label="Management", value="Wyse Management Suite: Standard, or Pro on premises / public cloud"),
        Stat(label="User data on the device (Dell's design claim)", value="None: firmware excludes local files and user data"),
        Stat(label="Session numbers in this twin", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label="Dell — Dell Pro Micro Thin Client (Q9M1260) product page (processors, ThinOS 10.x / Windows 11 IoT Enterprise LTSC 2024)",
            url="https://www.dell.com/en-uk/shop/cty/pdp/spd/dell-pro-q9m1260-thin-client-micro",
        ),
        SourceLink(
            label="Dell Canada — Dell Pro Micro Thin Client listing (8 GB DDR5, 128 GB UFS)",
            url="https://www.dell.com/en-ca/shop/wyse-endpoints-and-software/dell-pro-q9m1260-thin-client-micro/spd/dell-pro-q9m1260-thin-client-micro",
        ),
        SourceLink(
            label="Notebookcheck — Dell releases new mini PC globally (Q9M1260: Twin Lake, DDR5-5600, M.2 2230 UFS/PCIe, passive cooling, 65 W USB-C, dimensions)",
            url="https://www.notebookcheck.net/Dell-releases-new-mini-PC-globally-with-1-GbE-Optical-Fiber.1271510.0.html",
        ),
        SourceLink(
            label="Dell — ThinOS overview page (closed architecture, brokers incl. Amazon WorkSpaces, deploy and auto-configure claims, supported hardware)",
            url="https://www.dell.com/en-sg/lp/dell-thinos",
        ),
        SourceLink(
            label="Dell blog — Strengthen endpoint security for VDI, DaaS and SaaS with Dell ThinOS (no local files or user data, zero rights by default, Secure Boot, signed images, no command shell)",
            url="https://www.dell.com/en-us/blog/strengthen-endpoint-security-vdi-daas-saas-dell-thinos/",
        ),
        SourceLink(
            label="Dell — ThinOS 10.x Administrator's Guide (configuring Citrix, Omnissa, Azure Virtual Desktop, Windows 365, RDS; registering devices to WMS by DHCP and DNS)",
            url="https://www.dell.com/support/manuals/en-us/wyse-5070-thin-client/thinos_10.x_ag/configure-memory-based-controls-using-wms",
        ),
        SourceLink(
            label="Dell Community — ThinOS 10 released (February 2025)",
            url="https://www.dell.com/community/en/conversations/wyse-thinos/thinos-10-released/67a0cabad70d260e8abb640c",
        ),
        SourceLink(
            label="Dell — Wyse thin clients OS lifecycle matrix (ThinOS 10 release and support dates)",
            url="https://www.delltechnologies.com/asset/en-us/products/thin-clients/technical-support/wyse-thin-clients-os-lifecycle-matrix.pdf.external",
        ),
        SourceLink(
            label="Dell — DSA-2025-454: security update for Dell ThinOS 10 (a closed OS still receives patches)",
            url="https://www.dell.com/support/kbdoc/en-ec/000400387/dsa-2025-454-security-update-for-dell-thinos-10-for-multiple-vulnerabilities",
        ),
        SourceLink(
            label="Dell — Wyse Management Suite edition comparison (Standard, Pro private cloud, Pro public cloud)",
            url="https://www.delltechnologies.com/asset/en-id/products/thin-clients/briefs-summaries/wyse-management-suite-compare-version.pdf.external",
        ),
        SourceLink(
            label="Dell — Wyse Management Suite 5.0 Administrator's Guide (policy groups, ThinOS 10.x firmware repository)",
            url="https://www.dell.com/support/manuals/fr-so/wyse-wms/wms_5.0_ag/create-windows-embedded-standard-and-thinlinux-image-policies",
        ),
        SourceLink(
            label="Dell KB 000297483 — How to upgrade a device from ThinOS 9 to ThinOS 10 (through WMS policy groups)",
            url="https://www.dell.com/support/kbdoc/en-us/000297483/how-to-upgrade-a-device-from-thinos-9-to-thinos-10?lang=en",
        ),
    ],
)


SESSION_INTRO_TITLE = L(
    novice="One working session on a computer that keeps nothing",
    plain="A thin-client session, from power on to power cut",
    standard="A session's life: nothing lives on the endpoint",
    technical="ThinOS session trace: boot, check-in, broker, protocol, drop, power loss",
    expert="ThinOS session trace",
)

SESSION_INTRO = L(
    novice=(
        "Follow one person through a working session on a thin client, a "
        "small box whose only job is to show a desktop that is running on a "
        "bigger computer somewhere else. The box starts up and checks that "
        "its own software has not been tampered with. It asks a management "
        "console how it should behave. The person signs in, and their "
        "desktop appears. They type, and they save a file. Then two things "
        "go wrong on purpose: the network drops for a while, and later "
        "someone pulls the plug. Watch two numbers. The first is how much "
        "of the person's data is stored on the box on the desk. It reads "
        "zero at every step, even though real work is being done, because "
        "the work is being kept on the far side of the network. The second "
        "is how many seconds the person could not work because the network "
        "was down. That one is not zero, and it is the honest price of "
        "building a desk this way."
    ),
    plain=(
        "Follow one session on a Dell thin client running ThinOS 10. The "
        "device boots and verifies its operating system image, checks in to "
        "Wyse Management Suite (WMS) for its policy, and the user signs in "
        "through a connection broker, the service that knows which desktop "
        "is theirs. The desktop runs in the datacentre; keystrokes go up "
        "and pixels come down. The user types and saves a file. Then the "
        "link drops, and later the power is cut. Watch user data on the "
        "device stay at zero while the datacentre's count of saved work "
        "grows, and watch the seconds of work paused, which is the cost of "
        "depending on the network."
    ),
    standard=(
        "Follow one session on a Dell Pro Micro Thin Client running ThinOS "
        "10. The device boots a verified image, checks in to Wyse "
        "Management Suite (WMS) and confirms its policy, and the user "
        "authenticates to a connection broker that names their virtual "
        "desktop. From then on the desktop runs in the datacentre: input "
        "goes up the link, encoded pixels come down, and a saved file "
        "lands on storage beside the desktop. Then the link drops, which "
        "pauses the work without losing it, and finally the plug is pulled "
        "mid-sentence. Watch user data on device read zero on every step "
        "while files saved and session data climb on the far side, and "
        "watch work paused, the counter that is allowed to be non-zero. "
        "Rates, sizes and timings are illustrative."
    ),
    technical=(
        "Session trace: Secure Boot of ThinOS 10, WMS check-in, IdP + "
        "broker, protocol connect, work (input up, frames down, one save), "
        "link drop (session disconnected, state held), reconnect, power "
        "loss. Ledger routes every write; device-side user data is 0 "
        "throughout while datacentre-side data grows. Cost counter: "
        "seconds paused by the link. Numbers illustrative."
    ),
    expert=(
        "Boot, WMS, broker, connect, work, link drop, resume, power loss. "
        "Device user data 0 throughout; cost is link dependence."
    ),
)
