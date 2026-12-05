"""Map of a Dell Pro Precision 7 R1 deployment, annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 60 coordinate space that the frontend renders as SVG.
Geometry is stylized — a mental model of where things are, not a board
drawing or a network diagram (project scope guardrail).

The drawing is built around one boundary, the network link, drawn as a
narrow vertical strip. Left of it is the desk: a monitor, a keyboard and
mouse, the small client device that decodes the picture, and a dashed
outline under the desk where a tower workstation would stand. Right of it is
the 1U chassis in its rack. Across the top right is what keeps the chassis
running and plays no part in a session: Intel vPro management, the power
supplies and the fans. Below is what a session passes through: the Ethernet
ports, the remote-display host software, the graphics card, the processor,
the memory and the two front storage bays.

The geometry makes the twin's argument in space. Every region that computes,
stores, draws real power or makes noise is right of the link; the graphics
card is the largest thing drawn; and the place under the desk is drawn
empty and is never lit.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import SourceLink, StackAnatomy, StackRegion, Stat

ANATOMY = StackAnatomy(
    id="pro-precision-7-r1",
    name="Dell Pro Precision 7 R1 Rack · one user, one link",
    vendor="Dell Technologies",
    form_factor="1U rack workstation, 434.00 x 606.44 x 42.80 mm, 9.94 to 16.65 kg (Dell)",
    generation="Intel Core Ultra desktop processors (Series 2) with NVIDIA RTX PRO Blackwell graphics",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "A workstation is a powerful computer for heavy work such as "
            "engineering drawings, film editing or training an AI model. It "
            "is usually a large, warm, noisy box under a desk. The Dell Pro "
            "Precision 7 R1 is a workstation built as a flat tray, 4.3 "
            "centimetres tall, that bolts into an equipment rack in a "
            "machine room. The person who uses it sits somewhere else. This "
            "map is drawn around that separation. The tall narrow strip in "
            "the middle is the network. On its left is the desk: a monitor, "
            "a keyboard and mouse, a small device that shows the picture, "
            "and a dashed outline where the big box would have stood. On "
            "its right is the workstation in its rack: the graphics card "
            "(the part that does the heavy drawing and AI arithmetic), the "
            "processor, the memory, the drives that hold the project, the "
            "fans and the power supplies. When the person moves the mouse, "
            "that movement travels right. A picture of the workstation's "
            "screen travels left. Nothing else crosses. So the project's "
            "files, the heat and the fan noise all stay in the machine "
            "room. The price is that the desk depends on the network: every "
            "movement waits for a round trip, and if the strip in the "
            "middle stops working the screen stops too, although the "
            "workstation carries on with whatever it was doing."
        ),
        plain=(
            "The Dell Pro Precision 7 R1 is a workstation in a 1U rack "
            "chassis (1U is one rack unit, about 4.4 cm of height). It runs "
            "in a rack and is used from a desk somewhere else, by one "
            "person at a time; Dell describes this as a remote 1:1 "
            "deployment. The map is built around the network link, the "
            "narrow strip in the middle. Left of it is the desk: monitor, "
            "keyboard and mouse, a small client device that decodes the "
            "picture, and an empty outline where a tower would stand. "
            "Right of it is the chassis. Along the top are the parts that "
            "keep it running: Intel vPro remote management, the power "
            "supplies and the fans. Below are the parts a session uses: "
            "the Ethernet ports, the remote-display software, the graphics "
            "card (GPU), the processor, the memory and two front storage "
            "bays. Input goes up the link and pixels come down, and nothing "
            "else crosses, so the project data, the watts and the fan noise "
            "stay in the rack. The cost is the link: every interaction "
            "pays its delay, and when it drops the picture stops, though "
            "the workstation keeps working."
        ),
        standard=(
            "The Dell Pro Precision 7 R1 is a workstation in a 1U rack "
            "chassis: an Intel Core Ultra desktop processor (Series 2), up "
            "to 128 GB of DDR5 with error correction, NVIDIA RTX PRO "
            "Blackwell graphics up to the 300 W RTX PRO 6000 Blackwell "
            "Max-Q, and two lockable front bays that Dell says hold up to "
            "64 TB between NVMe and hard drives. Dell describes its purpose "
            "as secure, remote 1:1 workstation deployments: one user per "
            "machine, sitting somewhere else. This map is drawn around the "
            "boundary that makes that true, the network link, the narrow "
            "strip in the middle. To its left is the desk: the monitor, the "
            "keyboard and mouse, a client device that decodes the pixel "
            "stream, and a dashed outline where a tower would stand. To its "
            "right is the chassis. Across the top is what keeps it running "
            "and sits outside the session: Intel vPro management, the "
            "800 W supplies, the fans. Below is the session path: the "
            "Ethernet ports, the remote-display host, the GPU, the "
            "processor, memory and the storage bays. During a session, "
            "input goes up the link and encoded pixels come down; nothing "
            "else crosses. The project data, the heat and the fan noise "
            "are all on the right. Dell names no remote-display protocol "
            "for this machine, so the session figures here are "
            "illustrative. The dependency is the link: every interaction "
            "pays a round trip, and when it drops the user is blind while "
            "the workstation carries on."
        ),
        technical=(
            "Desk, link, 1U chassis. Left: display, HID, a decoding client, "
            "and an unlit placeholder where a tower would be. Right, top "
            "(outside the session path): Intel vPro Enterprise out-of-band "
            "management, one or two 800 W supplies, the fans. Right, below "
            "(session path): 10 GbE and 1 GbE RJ45 ports, the remote-display "
            "host, RTX PRO Blackwell GPU up to the 300 W 6000 Max-Q, Core "
            "Ultra Series 2 up to the 125 W 285K, up to 128 GB DDR5 ECC, "
            "two front FlexBays (Dell: up to 64 TB). Session traffic is "
            "input up and encoded frames down; Dell names no protocol, so "
            "rates are illustrative. Data, watts and fans are rack-side "
            "only. A link drop blinds the user and does not stop the "
            "workload."
        ),
        expert=(
            "1U workstation, one user, one link. Input up, frames down. "
            "GPU, data, watts and fans rack-side only. vPro out of band. "
            "Protocol unnamed by Dell; the link is the dependency."
        ),
    ),
    regions=[
        # ---- The desk ---------------------------------------------------
        StackRegion(
            id="monitor", kind="display", label="Monitor", zone="desk",
            x=4, y=4, w=26, h=14,
            description=L(
                standard=(
                    "Where the pixels land. The monitor shows whatever frame "
                    "the desk client last decoded. The model on screen is a "
                    "picture of the model; the model itself is in the rack."
                ),
                novice=(
                    "The screen on the desk, where the picture ends up. It "
                    "shows the most recent image the small device at the "
                    "desk has unpacked from the network. What you see is a "
                    "picture of the 3D model you are working on. The model "
                    "itself, the actual data, is on the workstation in the "
                    "rack and never comes to this screen's side of the "
                    "building."
                ),
                expert=(
                    "The display: it shows the last frame the desk client "
                    "decoded. A picture of the model; the model is in the "
                    "rack."
                ),
            ),
        ),
        StackRegion(
            id="keyboard-mouse", kind="input", label="Keyboard, mouse, tablet", zone="desk",
            x=4, y=20, w=26, h=6,
            description=L(
                standard=(
                    "Where the input starts. Each key press, pointer movement "
                    "and pen stroke is sent up the link to the workstation, "
                    "which is where it takes effect. Input is a few tens of "
                    "kilobits per second, a tiny fraction of what comes back "
                    "down as pixels."
                ),
                novice=(
                    "The keyboard, mouse and pen on the desk, where "
                    "everything the user does begins. Each key press, each "
                    "movement of the pointer and each stroke of the pen is "
                    "sent over the network to the workstation, and it is "
                    "there that it actually does something. This takes "
                    "very little network capacity, a few tens of kilobits "
                    "a second. The picture coming back the other way needs "
                    "enormously more."
                ),
                expert=(
                    "Input origin: keys, pointer and pen go up the link "
                    "and take effect on the workstation. A few tens of "
                    "kbit/s, a tiny fraction of the pixel stream coming "
                    "down."
                ),
            ),
        ),
        StackRegion(
            id="desk-client", kind="client", label="Desk client", zone="desk",
            x=4, y=28, w=26, h=10,
            description=L(
                standard=(
                    "The small device at the desk that receives the session: it "
                    "decodes the incoming pixel stream and forwards input. It "
                    "can be a thin client such as the one in this repo's "
                    "DellThinClient twin, a laptop, or a mini PC. Dell does not "
                    "specify one for the Pro Precision 7 R1. It holds the "
                    "current frame in volatile memory and none of the project. "
                    "Its own draw, a few watts, is not modelled here."
                ),
                novice=(
                    "The small device on the desk that receives the "
                    "session. It does two things. It unpacks the stream of "
                    "pictures arriving from the workstation so the screen "
                    "can show them, and it passes the user's key presses "
                    "and mouse movements back. It can be a thin client, "
                    "which is a small box made only for this job, like the "
                    "one in the DellThinClient twin in this repo. It can "
                    "also be a laptop or a small desktop computer. Dell "
                    "does not say which to use with the Pro Precision 7 "
                    "R1. The device holds the picture currently on screen "
                    "in memory that is wiped when it loses power, and it "
                    "holds none of the project. It uses a few watts of "
                    "electricity, which this twin does not count."
                ),
                expert=(
                    "The desk endpoint: decodes the pixel stream and "
                    "forwards input. A thin client (see the DellThinClient "
                    "twin), laptop or mini PC; Dell specifies none. It "
                    "holds the current frame in volatile memory and none "
                    "of the project. Its few watts are not modelled."
                ),
            ),
        ),
        StackRegion(
            id="tower-space", kind="ghost", label="Where a tower would stand", zone="desk",
            x=4, y=42, w=26, h=14,
            description=L(
                standard=(
                    "The space under the desk where a tower workstation would "
                    "be, drawn dashed because nothing is there. A tower such as "
                    "the one in this repo's DellProMaxTowerT2 twin puts the "
                    "graphics card, the drives, several hundred watts of heat "
                    "and the fan noise here, beside the user's knees. In this "
                    "twin the region is never lit: no step of the session uses "
                    "anything at this spot."
                ),
                novice=(
                    "The empty space under the desk. A normal workstation "
                    "is a tower that would stand here. It is drawn with a "
                    "dashed outline because nothing is there. A tower, "
                    "like the one in the DellProMaxTowerT2 twin in this "
                    "repo, would put the graphics card, the drives, "
                    "several hundred watts of heat and the noise of its "
                    "fans in this spot, next to the user's knees. In this "
                    "twin the area never lights up. No step of the session "
                    "uses anything here."
                ),
                expert=(
                    "Where a tower would be, drawn dashed because it is "
                    "empty. A tower (see DellProMaxTowerT2) puts the GPU, "
                    "drives, several hundred watts and fan noise here. "
                    "Never lit: no step uses it."
                ),
            ),
        ),
        # ---- The link ---------------------------------------------------
        StackRegion(
            id="link", kind="link", label="Network link", zone="network",
            x=36, y=4, w=5, h=52,
            description=L(
                standard=(
                    "The network between the desk and the rack: building "
                    "Ethernet, a campus network, or a WAN. It is the only thing "
                    "joining the two sides of this map, and the design's one "
                    "real dependency. In a session it carries encrypted input "
                    "upward and encoded pixels downward. Its latency is the "
                    "delay between a movement and the changed picture, and a "
                    "workstation picture (high resolution, full colour, "
                    "changing all the time) needs far more of it than an "
                    "office desktop does. When it drops, the workstation keeps "
                    "running and the desk shows nothing new until it returns."
                ),
                novice=(
                    "The network between the desk and the rack. It might "
                    "be the cabling inside one building, a network across "
                    "a group of buildings, or a long-distance connection. "
                    "It is the only thing that joins the two halves of "
                    "this map, and it is the one thing the whole "
                    "arrangement cannot work without. During a session it "
                    "carries the user's input one way, scrambled so nobody "
                    "can read it, and compressed pictures the other way. "
                    "Its delay, called latency, is "
                    + term(
                        "latency (remote session)",
                        "the time between moving the mouse and seeing the "
                        "picture change",
                    )
                    + ". A workstation's picture is sharp, in full colour "
                    "and changing all the time, so it needs much more "
                    "network capacity than an ordinary office desktop. If "
                    "the connection drops, the workstation carries on with "
                    "its work. The desk simply shows nothing new until the "
                    "connection comes back."
                ),
                expert=(
                    "The desk-to-rack network: building Ethernet, campus "
                    "or WAN. The only join on the map and the design's one "
                    "real dependency. Encrypted input up, encoded pixels "
                    "down. Its latency is the motion-to-photon delay, and "
                    "a workstation picture needs far more bandwidth than "
                    "an office desktop. On a drop the workstation keeps "
                    "running and the desk shows nothing new."
                ),
            ),
        ),
        # ---- The chassis: beside the session path -------------------------
        StackRegion(
            id="vpro", kind="management", label="Intel vPro", zone="service",
            x=47, y=4, w=15, h=9,
            description=L(
                standard=(
                    "Intel vPro Enterprise, the default manageability option on "
                    "Dell's configurator for this machine (Intel Standard "
                    "Manageability and vPro disabled are the alternatives). vPro "
                    "Enterprise includes Intel Active Management Technology, "
                    "which lets an administrator reach the machine over the "
                    "network out of band, that is, independently of the "
                    "operating system, including to power it on. This twin uses "
                    "it for exactly that. Dell's product page lists no "
                    "baseboard management controller (BMC) or iDRAC for this "
                    "chassis: it is managed as a workstation, not as a "
                    "PowerEdge server. No session traffic passes through it."
                ),
                novice=(
                    "The feature that lets support staff reach this "
                    "machine when nobody is near it. It is Intel vPro "
                    "Enterprise, and it is the option chosen by default "
                    "when you configure this machine on Dell's site. The "
                    "other choices are a simpler version called Intel "
                    "Standard Manageability, or having it turned off. vPro "
                    "Enterprise includes Intel Active Management "
                    "Technology. That lets an administrator reach the "
                    "machine over the network even when its operating "
                    "system is not running, and even switch it on. This "
                    "twin uses it for exactly that. A Dell server would "
                    "have a separate management chip for this job, called "
                    "a BMC or iDRAC. Dell's product page lists none for "
                    "this machine, so it is managed in the way a desktop "
                    "workstation is, not in the way a PowerEdge server is. "
                    "None of the user's session passes through this part."
                ),
                expert=(
                    "Intel vPro Enterprise, the configurator default "
                    "(alternatives: Intel Standard Manageability, or "
                    "disabled). It includes AMT for out-of-band access "
                    "independent of the OS, including power-on, which is "
                    "its use here. Dell lists no BMC or iDRAC for this "
                    "chassis: it is managed as a workstation. No session "
                    "traffic passes through it."
                ),
            ),
        ),
        StackRegion(
            id="psus", kind="power", label="800 W supplies", zone="service",
            x=64, y=4, w=15, h=9,
            description=L(
                standard=(
                    "One 800 W power supply as standard, with a second as an "
                    "option for redundancy. Dell says that with the pair a "
                    "single supply failure does not take the system offline, "
                    "which holds only if one supply can carry the whole load. "
                    "This twin's illustrative peak draw stays under 800 W, and "
                    "a test checks it. Every watt on this map is drawn here, "
                    "in the rack."
                ),
                novice=(
                    "The power supplies. The machine comes with one, rated "
                    "at 800 watts, and a second can be added as a backup. "
                    "Dell says that with two fitted, one can fail without "
                    "the machine going off. That is only true if a single "
                    "supply can power the whole machine by itself. In this "
                    "twin the most power the machine ever uses, an "
                    "illustrative figure, stays below 800 watts, and one "
                    "of the twin's tests checks this. Every watt of "
                    "electricity on this map is used here, in the rack, "
                    "and none at the desk."
                ),
                expert=(
                    "One 800 W PSU standard, a second optional for "
                    "redundancy. Dell's claim that one failure does not "
                    "take the system offline holds only if one supply "
                    "carries the full load; the illustrative peak here "
                    "stays under 800 W, test-checked. Every watt on the "
                    "map is drawn in the rack."
                ),
            ),
        ),
        StackRegion(
            id="fans", kind="cooling", label="Fans", zone="service",
            x=81, y=4, w=15, h=9,
            description=L(
                standard=(
                    "The chassis fans. A 1U chassis is 42.8 mm tall, so its "
                    "fans are small and must spin fast to move the heat of a "
                    "300 W graphics card and a 125 W processor; small fast "
                    "fans are loud. Dell rates the system for ambient "
                    "temperatures up to 35 °C and offers user-selectable "
                    "thermal tables that favour performance or quieter "
                    "acoustics. Dell's page publishes no noise figure, so this "
                    "twin shows fan speed as a percentage (illustrative) and "
                    "makes no decibel claim. Whatever the figure is, it is "
                    "made in the machine room."
                ),
                novice=(
                    "The fans inside the case. Rack equipment is measured "
                    "in units of height, and this case is one unit, 42.8 "
                    "mm tall. Fans that fit in so little height are small. "
                    "To carry away the heat of a 300 watt graphics card "
                    "and a 125 watt processor they have to spin very fast, "
                    "and small fast fans are loud. Dell rates the machine "
                    "for rooms as warm as 35 °C. It also lets the user "
                    "pick a cooling setting, one that favours performance "
                    "or one that favours quiet. Dell's page gives no noise "
                    "figure. So this twin shows fan speed as a percentage, "
                    "which is illustrative, and makes no claim in "
                    "decibels. Whatever the true figure is, the noise is "
                    "made in the machine room and not at the desk."
                ),
                expert=(
                    "Chassis fans. At 1U (42.8 mm) they are small and "
                    "fast, hence loud, against a 300 W GPU and a 125 W "
                    "CPU. Dell rates 35 °C ambient and offers selectable "
                    "thermal tables for performance or acoustics. No noise "
                    "figure is published, so fan speed is an illustrative "
                    "percentage with no decibel claim. The noise stays in "
                    "the machine room."
                ),
            ),
        ),
        # ---- The chassis: the session path --------------------------------
        StackRegion(
            id="nic", kind="nic", label="Ethernet ports", zone="compute",
            x=47, y=19, w=7, h=37,
            description=L(
                standard=(
                    "The rear network ports: one 10 GbE and one 1 GbE RJ45 "
                    "(Dell), with optional add-in cards up to dual-port 25 GbE. "
                    "The session's pixels leave through them and its input "
                    "arrives through them. They are also how the workstation "
                    "reaches shared storage; that traffic stays in the machine "
                    "room and never goes to the desk."
                ),
                novice=(
                    "The network sockets on the back of the machine. Dell "
                    "fits two, one that runs at 10 gigabits a second and "
                    "one at 1 gigabit, and faster add-in cards with two "
                    "sockets of up to 25 gigabits each are an option. The "
                    "pictures for the user's session leave through these "
                    "sockets and the user's input arrives through them. "
                    "The workstation also uses them to reach storage it "
                    "shares with other machines. That traffic stays inside "
                    "the machine room and never goes to the desk."
                ),
                expert=(
                    "Rear ports: one 10 GbE and one 1 GbE RJ45 (Dell), "
                    "with optional cards up to dual-port 25 GbE. Session "
                    "pixels out, input in, plus shared-storage traffic "
                    "that never leaves the machine room."
                ),
            ),
        ),
        StackRegion(
            id="remote-host", kind="sender", label="Remote-display host", zone="compute",
            x=56, y=19, w=8, h=37,
            description=L(
                standard=(
                    "The software on the workstation that makes it usable from "
                    "elsewhere: it captures the rendered desktop, encodes it as "
                    "video (normally on the graphics card's own encoder), sends "
                    "it to the desk, and injects the input that comes back. "
                    "Dell's materials for the Pro Precision 7 R1 describe "
                    "remote 1:1 access and name no protocol or product, so this "
                    "twin does not name one either; the bit rates and latency "
                    "in the trace are illustrative. It admits one user."
                ),
                novice=(
                    "The program on the workstation that lets someone use "
                    "it from somewhere else. It takes a copy of the "
                    "picture the workstation has drawn and squeezes it "
                    "into video, normally using a part of the graphics "
                    "card made for that. It sends the video to the desk, "
                    "and it feeds the user's key presses and mouse "
                    "movements into the workstation as though they had "
                    "been made there. Dell's material for the Pro "
                    "Precision 7 R1 talks about remote access where one "
                    "person has one machine. It names no particular "
                    "program or method, so this twin does not name one "
                    "either. The network speeds and delay in the twin's "
                    "story are illustrative. Only one user can connect."
                ),
                expert=(
                    "The remote-display host: captures the rendered "
                    "desktop, encodes it (normally on the GPU's encoder), "
                    "sends it, and injects returned input. Dell describes "
                    "remote 1:1 access and names no protocol or product, "
                    "so neither does this twin; bit rates and latency are "
                    "illustrative. One user."
                ),
            ),
        ),
        StackRegion(
            id="gpu", kind="gpu", label="RTX PRO Blackwell GPU", zone="compute",
            x=66, y=19, w=30, h=17,
            description=L(
                standard=(
                    "The workstation graphics card, and the reason for the "
                    "machine, which is why it is the largest thing on the "
                    "map. The top option is the NVIDIA RTX PRO 6000 "
                    "Blackwell Max-Q Workstation Edition: 96 GB of GDDR7 "
                    "memory with error correction, 300 W (Dell). Max-Q is "
                    + term("Max-Q", "NVIDIA's lower-power version of the card")
                    + ", 300 W where the standard Workstation Edition draws "
                    "600 W, built for dense chassis. Dell also lists the "
                    "RTX PRO 2000, 4000, 4500 and 5000 Blackwell and some "
                    "dual-card configurations of smaller cards. It renders "
                    "the picture, runs the long job, and encodes the "
                    "stream the desk sees."
                ),
                novice=(
                    "The graphics card. It is the reason this machine "
                    "exists, which is why it is the biggest thing on the "
                    "map. A graphics card, or GPU, is the part that draws "
                    "3D pictures and does the heavy calculation in jobs "
                    "such as rendering and artificial intelligence. The "
                    "best one Dell offers here is the NVIDIA RTX PRO 6000 "
                    "Blackwell Max-Q Workstation Edition. By Dell's "
                    "figures it has 96 GB of memory of its own, a fast "
                    "type called GDDR7 that can detect and fix errors, and "
                    "it uses 300 watts. Max-Q is the name NVIDIA gives to "
                    "a lower-power version of a card, built for cramped "
                    "cases. The ordinary version of this card uses 600 "
                    "watts. Dell also lists smaller cards from the same "
                    "family, the RTX PRO 2000, 4000, 4500 and 5000 "
                    "Blackwell, and some setups with two of the smaller "
                    "cards. This one part draws the picture, runs the long "
                    "job, and makes the video the desk sees."
                ),
                expert=(
                    "The workstation GPU and the reason for the machine. "
                    "Top option: NVIDIA RTX PRO 6000 Blackwell Max-Q "
                    "Workstation Edition, 96 GB ECC GDDR7, 300 W (Dell); "
                    "Max-Q is the 300 W variant of the 600 W card, for "
                    "dense chassis. Also listed: RTX PRO 2000, 4000, 4500 "
                    "and 5000 Blackwell and some dual-card configurations. "
                    "It renders, runs the long job and encodes the stream."
                ),
            ),
        ),
        StackRegion(
            id="cpu", kind="cpu", label="Core Ultra", zone="compute",
            x=66, y=38, w=9, h=18,
            description=L(
                standard=(
                    "An Intel Core Ultra desktop processor (Series 2), from the "
                    "65 W Core Ultra 5 235 to the 125 W, 24-core Core Ultra 9 "
                    "285K; the 125 W parts need the larger heatsink and fan "
                    "option (Dell). This is a desktop processor in a rack "
                    "chassis, not a Xeon: the machine is a workstation that "
                    "happens to be flat."
                ),
                novice=(
                    "The main processor. It is from Intel's Core Ultra "
                    "family, Series 2, the kind made for desktop "
                    "computers. The choices run from the Core Ultra 5 235, "
                    "which uses 65 watts, up to the Core Ultra 9 285K, "
                    "which has 24 cores and uses 125 watts. Dell says the "
                    "125 watt processors need a larger cooler and fan. "
                    "Rack equipment normally has a server processor, such "
                    "as Intel's Xeon. This does not. It is a desktop "
                    "workstation built in a flat shape."
                ),
                expert=(
                    "Intel Core Ultra desktop (Series 2), from the 65 W "
                    "Core Ultra 5 235 to the 125 W, 24-core Core Ultra 9 "
                    "285K; 125 W parts need the larger heatsink and fan "
                    "option (Dell). Not a Xeon: a workstation that happens "
                    "to be flat."
                ),
            ),
        ),
        StackRegion(
            id="memory", kind="memory", label="DDR5", zone="compute",
            x=76, y=38, w=8, h=18,
            description=L(
                standard=(
                    "Up to 128 GB of DDR5 in four modules, with or without "
                    "error correction (ECC); Dell lists the 4 x 32 GB "
                    "configuration at up to 4400 MT/s. The open project lives "
                    "here and in the graphics card's memory while it is being "
                    "worked on."
                ),
                novice=(
                    "The machine's working memory, where programs keep "
                    "what they are using right now. There are four slots, "
                    "which together take up to 128 GB of a type called "
                    "DDR5. It can be ordered with or without error "
                    "correction, known as ECC, which finds and fixes small "
                    "faults in stored data. Dell lists the setup with four "
                    "modules of 32 GB at a speed of up to 4400 MT/s. While "
                    "a project is being worked on, it is held here and in "
                    "the graphics card's own memory."
                ),
                expert=(
                    "Up to 128 GB DDR5 in four modules, ECC or non-ECC; 4 "
                    "x 32 GB is listed at up to 4400 MT/s. The open "
                    "project lives here and in GPU memory."
                ),
            ),
        ),
        StackRegion(
            id="flexbays", kind="storage", label="Front bays", zone="compute",
            x=85, y=38, w=11, h=18,
            description=L(
                standard=(
                    "Two front-accessible, lockable storage bays that take "
                    "NVMe drives or 3.5-inch hard drives, plus M.2 slots inside. "
                    "Dell states up to 64 TB combined; its configurator lists "
                    "hard drives up to 24 TB each and RAID 0, 1, 5 and 10. "
                    "This is where the project is kept, and it is in a locked "
                    "bay in a locked room. It is the only storage on the map."
                ),
                novice=(
                    "Where the project is stored. There are two bays at "
                    "the front of the machine that can be opened without "
                    "taking the case apart and can be locked. They take "
                    "either fast solid-state drives or large 3.5-inch hard "
                    "drives. There are also slots for small solid-state "
                    "drives inside the case. Dell says the machine holds "
                    "up to 64 TB in total. Its ordering page lists hard "
                    "drives of up to 24 TB each, and several RAID options, "
                    "which are ways of combining drives so that data "
                    "survives if one fails. So the project sits in a "
                    "locked bay, in a locked room. This is the only "
                    "storage anywhere on the map."
                ),
                expert=(
                    "Two front-accessible, lockable bays for NVMe or "
                    "3.5-inch HDDs, plus internal M.2. Up to 64 TB "
                    "combined (Dell); the configurator lists HDDs to 24 TB "
                    "and RAID 0, 1, 5 and 10. The project's home, and the "
                    "only storage on the map."
                ),
            ),
        ),
    ],
    stats=[
        Stat(label="Chassis", value="1U rack, 434.00 x 606.44 x 42.80 mm, 9.94 to 16.65 kg (Dell)"),
        Stat(label="Processors", value="Intel Core Ultra Series 2 desktop, 65 W Ultra 5 235 to 125 W Ultra 9 285K (Dell)"),
        Stat(label="Graphics", value="Up to NVIDIA RTX PRO 6000 Blackwell Max-Q, 96 GB GDDR7, 300 W (Dell)"),
        Stat(label="Memory", value="Up to 128 GB DDR5, ECC optional (Dell)"),
        Stat(label="Storage (Dell's stated maximum)", value="Up to 64 TB across NVMe and hard drives; two lockable front bays"),
        Stat(label="Expansion", value="Three PCIe slots: Gen5 x16, Gen5 x8, Gen4 x4 (Dell)"),
        Stat(label="Network", value="10 GbE and 1 GbE RJ45; optional cards to 25 GbE (Dell)"),
        Stat(label="Power", value="800 W supply; second 800 W optional for redundancy (Dell)"),
        Stat(label="Ambient", value="Up to 35 °C; thermal tables for performance or acoustics (Dell)"),
        Stat(label="Management", value="Intel vPro Enterprise by default; no BMC or iDRAC listed"),
        Stat(label="Deployment (Dell's description)", value="Secure, remote 1:1 workstation deployments"),
        Stat(label="Remote-display protocol", value="Not named by Dell"),
        Stat(label="Noise figure", value="Not published by Dell"),
        Stat(label="Availability", value="Announced May 2026; on sale from July 2026"),
        Stat(label="Session numbers in this twin", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label="Dell blog — Density by Design: Inside Dell Pro Precision 7 R1 (May 18, 2026: 1U, RTX PRO 6000 Blackwell up to 300 W, 128 GB DDR5 ECC, 64 TB, two lockable bays, three PCIe slots, dual redundant 800 W, 35 °C, thermal tables, remote 1:1 deployments, available in July)",
            url="https://www.dell.com/en-us/blog/density-by-design-inside-dell-pro-precision-7-r1/",
        ),
        SourceLink(
            label="Dell Canada — Dell Pro Precision 7 R1 Rack (PW7R1260) product page and configurator (processors, graphics options, memory, storage, slots, ports, dimensions, weight, vPro options, supplies)",
            url="https://www.dell.com/en-ca/shop/workstation/spd/dellproprecision71urackpw7r1260",
        ),
        SourceLink(
            label="Intel — Enterprise Workstation Performance for Space-Limited Deployments: Dell Pro Precision 7 R1 Rack (solution brief, August 2026: 1:1 remote workflows, dimensions, weight, operating systems)",
            url="https://builders.intel.com/docs/networkbuilders/enterprise-workstation-performance-for-space-limited-deployments-1787644024.pdf",
        ),
        SourceLink(
            label="Intel — partner spotlight: Dell Pro Precision 7 R1 Rack (listed for reference; not opened when this twin was written)",
            url="https://builders.intel.com/ecosystem-engagement/solution-hub/edge-ai-catalog/partner-spotlight/dell-pro-precision-7-r1-rack-281",
        ),
        SourceLink(
            label="Techzine — Dell Pro Precision 7 R1: 1U rack workstation now available (July 22, 2026)",
            url="https://www.techzine.eu/news/infrastructure/143076/dell-pro-precision-7-r1-1u-rack-workstation-now-available/",
        ),
        SourceLink(
            label="Impress Cloud Watch — Dell Technologies begins selling the Dell Pro Precision 7 R1 Rack (August 5, 2026, Japanese)",
            url="https://cloud.watch.impress.co.jp/docs/news/2130355.html",
        ),
        SourceLink(
            label="TechFinitive — Dell Pro Precision 7 R1 rack workstation now available to order (UK pricing; not opened by this twin's author, HTTP 403)",
            url="https://www.techfinitive.com/dell-pro-precision-7-r1-rack-workstation-now-available-to-order/",
        ),
        SourceLink(
            label="Notebookcheck — Dell Pro Max no more? Leak reveals Dell Pro Precision 7 16 (the Pro Max to Pro Precision naming)",
            url="https://www.notebookcheck.net/Dell-Pro-Max-no-more-Leak-reveals-Dell-Pro-Precision-7-16-laptop-with-Intel-Panther-Lake-processors.1176556.0.html",
        ),
    ],
)


SESSION_INTRO_TITLE = L(
    novice="One working session on a computer that is in another room",
    plain="A rack-workstation session, from a dark rack to sign-out",
    standard="A session's life: the workstation leaves the desk",
    technical="Remote 1:1 session trace: wake, connect, load, render, drop, resume",
    expert="Remote 1:1 session trace",
)

SESSION_INTRO = L(
    novice=(
        "Follow one person through a working session on a workstation they "
        "never see. The workstation is a flat tray in a rack in a machine "
        "room; the person is at a desk with a screen, a keyboard and a "
        "small box that shows the picture. An administrator switches the "
        "workstation on over the network. The person signs in, opens a "
        "large project, moves it around, and starts a long job on the "
        "graphics card. Then the desk's network connection fails for a "
        "while. Watch three numbers. Project data at the desk and "
        "workstation watts at the desk both read zero at every step, even "
        "though real work is being done, because the work is happening on "
        "the far side of the network. The third number, seconds the person "
        "could not see or steer their work, is not zero. That is the "
        "honest price of putting the computer in another room."
    ),
    plain=(
        "Follow one session on a Dell Pro Precision 7 R1, a workstation in "
        "a rack that one person uses from a desk somewhere else. An "
        "administrator powers it on through Intel vPro without visiting "
        "the rack. The user signs in, loads a project from the front "
        "drive bays, works on it interactively, and starts a long job on "
        "the graphics card (GPU). Then the desk's link drops and returns. "
        "Watch project data at the desk and workstation watts at the desk "
        "stay at zero while the rack's counters climb, and watch the "
        "seconds of interaction lost, which is the cost of depending on "
        "the network. The job itself does not stop."
    ),
    standard=(
        "Follow one session on a Dell Pro Precision 7 R1, a 1U rack "
        "workstation used by one person from a desk somewhere else. An "
        "administrator powers it on out of band through Intel vPro; the "
        "user signs in and becomes its only user; a project is read from "
        "the front bays into memory in the rack; input goes up the link "
        "and encoded pixels come down. Then a long GPU job runs at full "
        "power, the desk's link drops in the middle of it, and the job "
        "carries on unwatched. Watch project data at desk and workstation "
        "watts at desk read zero on every step while the rack's data and "
        "watts climb on the far side, and watch interaction paused, the "
        "counter that is allowed to be non-zero. Dell names no "
        "remote-display protocol for this machine; rates, sizes, watts "
        "and timings are illustrative."
    ),
    technical=(
        "Session trace: out-of-band wake over vPro, boot, 1:1 connect, "
        "project load from the FlexBays, interactive work (input up, "
        "frames down), a long GPU job at 300 W, a desk-side link drop "
        "during it (session disconnected, job continues), reconnect, "
        "output written rack-side. Two ledgers route every byte and every "
        "watt; the desk columns are 0 throughout. Cost counter: seconds of "
        "interaction lost to the link. Numbers illustrative."
    ),
    expert=(
        "vPro wake, boot, connect, load, interact, render, link drop, "
        "resume, finish. Desk data and watts 0 throughout; cost is link "
        "dependence."
    ),
)


# --- Flow paths (future_enhancements/11, adopted under 52) -------------------
# The only two things that cross the link, for the moving markers on the
# session page: encoded pixels down to the desk and input up to the rack.
# The lines cross the link above and below its label (the drawing is
# stylized, and so are these lines). The rates are never stated here: they
# are the trace's ``pixels_down_mbps`` and ``input_up_kbps``.
from twinkit.flow import FlowPath  # noqa: E402

_R = {r.id: r for r in ANATOMY.regions}
_DESK_EDGE = _R["desk-client"].x + _R["desk-client"].w
_NIC_EDGE = _R["nic"].x
_TURN_X = (_DESK_EDGE + _R["link"].x) / 2
_UP_Y = _R["nic"].y + 1.2
_DOWN_Y = (_R["desk-client"].y + _R["desk-client"].h + _R["tower-space"].y) / 2

ANATOMY = ANATOMY.model_copy(update={"flow_paths": [
    FlowPath(
        id="input-up", kind="data", label="Input up the link",
        rate_field="input_up_kbps", unit="kb/s",
        points=[
            (_DESK_EDGE, _R["keyboard-mouse"].y + _R["keyboard-mouse"].h / 2),
            (_TURN_X, _R["keyboard-mouse"].y + _R["keyboard-mouse"].h / 2),
            (_TURN_X, _UP_Y),
            (_NIC_EDGE, _UP_Y),
        ],
    ),
    FlowPath(
        id="pixels-down", kind="data", label="Pixels down the link",
        rate_field="pixels_down_mbps", unit="Mb/s",
        points=[
            (_NIC_EDGE, _DOWN_Y),
            (_TURN_X, _DOWN_Y),
            (_TURN_X, _R["desk-client"].y + _R["desk-client"].h - 2),
            (_DESK_EDGE, _R["desk-client"].y + _R["desk-client"].h - 2),
        ],
    ),
]})
