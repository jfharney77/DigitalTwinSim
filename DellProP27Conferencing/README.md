# DellProP27Conferencing

A twin of the Dell Pro P 27 USB-C Hub Conferencing Monitor (P2726DEB): a 27-inch QHD monitor with a webcam, two microphones and two speakers built in, a USB hub, Ethernet and a USB KVM function. The twin follows one video call on a desk a laptop and a desktop share. The camera, microphones and speakers are USB devices behind the monitor's hub, so they belong to whichever computer the hub's upstream side is switched to. Switch the monitor to the desktop mid-call and the laptop's call loses all three at once.

```bash
scripts/dev.sh DellProP27Conferencing        # backend :8118, frontend :5291
```

Trace endpoint: `GET /api/desk` (ten steps, eight phases: `off`, `plug`, `enumerate`, `join`, `shutter`, `kvm`, `return`, `end`). Tour signature step: `call-follows-the-switch`.

## The laptop's network (TI-018)

`GET /api/desk` assumes the laptop also has Wi-Fi, so the switch costs the call its three devices and the call stays up. `GET /api/desk?scenario=wired-only` (listed by `GET /api/scenarios`, `#scenario=wired-only` in the UI) plays the same desk with the monitor's Ethernet port as the laptop's only network: twelve steps, the call drops at the switch ("network left with the hub"), and after switching back it takes an address, a reconnect or rejoin, and a reselection. Each scenario step adds `laptopNetwork`, `networkPath` and `callState`; the answer carries a two-row comparison of both settings. The default answer carries none of these.

Dell's guide (re-read on 2026-12-12 from the same mirror) says the RJ45 port needs a USB cable from a computer to the monitor. That the port follows the selected upstream remains the twin's reading. No reconnect or hold time is quoted for any calling application, the order of adapter, address and rejoin is the usual one, all timings are illustrative, and that the call survives the move to Wi-Fi is an assumption the page states. MAC address pass-through, which the guide describes and ties to BIOS and operating system, is not modelled.

## The room's echo (DCI-255)

The speakers and microphones share one bezel, so the room returns the call's own sound to the microphones. `GET /api/room` (`backend/app/room.py`, pure) sets three rooms against two echo-canceller filter lengths (tails), and the trace page draws the result in "The room's echo". A tour beat, `the-room-is-part-of-the-call`, sits on the `join` step. The `/api/desk` trace is unchanged.

| Room (estimated absorption) | 60 dB fall | Down at 128 ms | Down at 256 ms | Filter for 30 dB | Taps at 16 kHz |
|---|---|---|---|---|---|
| Bare office, 4 x 3 x 2.7 m (0.10) | 0.844 s | 9.10 dB | 18.20 dB | 422 ms | 6,753 |
| Furnished office, same size (0.25) | 0.338 s | 22.75 dB | 45.49 dB | 169 ms | 2,701 |
| Small meeting room, 6 x 4 x 2.7 m (0.20) | 0.511 s | 15.02 dB | 30.03 dB | 256 ms | 4,091 |

- **Invariants** (`test_room.py`): T60 is inverse in absorption; decay is linear in time and reaches 60 dB at T60; taps are tail times rate; below the target, decay plus `residualEchoDb` is 30 dB, and past it the residual is 0.
- **Sourced:** Sabine's formula and its 0.161 constant (https://www.montana.edu/rmaher/eele217_fl19/lectures/lecture_12a.html), and that it overestimates in absorbent rooms (https://hyperphysics.gsu.edu/hbase/Acoustic/revmod.html).
- **Estimates:** room sizes and mean absorption. Real absorption varies with frequency and surface.
- **Illustrative, not Dell's:** the 128 and 256 ms tails, the 30 dB target and the 16 kHz rate. A web search on 2026-12-15 found no published tail or echo-reduction figure for this monitor, and none is claimed.
- **Limits:** the decay at the tail is the best an ideal filter could do. Loudspeaker distortion, noise and the direct speaker-to-microphone path are not modelled. Eyring's formula, returned beside Sabine's as `eyringSeconds`, gives 0.801 s and 0.293 s for the two offices, 5% and 13% shorter; no room changes sides of the 256 ms tail. The meeting room clears the target there by only 0.03 dB.

## Invariants (all in `backend/tests/`)

- Every enumerated device's host equals `usbHost`, on every step. The camera, microphones, speakers and Ethernet port are all present on one computer or on none; `devicesSplit` is 0 throughout (`test_every_device_is_on_the_usb_host_and_none_is_ever_split`).
- The switch moves all five devices from the laptop to the desktop in one step, and the laptop's call goes from 3 monitor devices to 0 (`test_the_switch_moves_every_device_to_the_desktop_in_one_step`).
- The call only ever uses a device that is on its own computer; the engine refuses a step that says otherwise.
- Switching back returns the devices but not the call: 3 present, 0 in use, 3 pending, until they are reselected.
- `cameraImage` is false whenever the shutter is closed, whatever the host. Closing the shutter leaves the camera enumerated and selected by the call.
- `wallWatts == monitorWatts + pdWattsToLaptop + downstreamWatts` exactly, and never above 205 W.
- `pdWattsToLaptop <= 90`, and is 0 when the laptop is unplugged. Power delivery does not change at the switch.
- Downstream draw never exceeds the ports' published ceilings (34 W). The engine refuses any step past a published ceiling.
- On the map, every conferencing device has exactly one neighbour (the hub), the hub's only way to a computer is the switch, and power delivery is wired to the USB-C port and the power supply only.
- In `wired-only`, whenever `usbHost` is not the laptop there is no network and no active call, and a call is never up without a network (`test_network.py`).
- The default trace is pinned by digest (`test_trace_pin.py`).
- Every catalog option names the document its facts were read from.

## What was read, and how

Two documents, both on 2026-12-05. They are listed with their supported claims in `sources.json`.

1. **Dell's US store page** for the P2726DEB: https://www.dell.com/en-us/shop/dell-pro-p-27-usb-c-hub-conferencing-monitor-p2726deb/apd/210-bvtq/monitors-monitor-accessories. It was read through a summarising fetch, so its wording here is not a quotation.
2. **Dell's User's Guide** for the P2426HEB / P2726DEB / P3426WEB, rev A00, March 2026. Dell's own support site returned no document to an automated fetch, so the guide was read from a mirror: the Polish translation a retailer hosts at https://www.mediaexpert.pl/products/files/97/9727496/Instrukcja-obslugi-DELL-Pro-P-P3426WEB.pdf. Its text was extracted and read in full. Every English rendering of the guide in this twin is the twin's translation, not Dell's English wording, and nothing from it is presented as a quotation.

Someone with access to the English guide should check the translated passages, above all the shutter, the audio paths and the USB menu.

## Sourced, illustrative, unpublished

**Sourced (Dell's figures).** Name and model. Panel: 27-inch IPS, 2560 x 1440 at 100 Hz, 350 nits, 1500:1, 99% sRGB. Camera: 4 megapixel (store table), video modes up to 2560 x 1440 at 30 fps, 81 degree field of view, AI auto framing, 0 to 20 degree tilt, manual shutter that replaces the image with a black pattern, USB 2.0 interface, in-use LED, separate infrared camera, Windows Hello. Two digital microphones with beamforming; two 5 W speakers; a USB speakerphone audio path and a playback-only display audio path. USB-C upstream at 5 Gb/s with DisplayPort 1.4 Alt Mode and power delivery up to 90 W; USB-B upstream; two rear USB-A at 0.9 A, a BC 1.2 USB-A at 10 W, a USB-C at 15 W; HDMI, DisplayPort in, DisplayPort out with MST; RJ45 at 1 GbE needing a USB upstream; USB KVM with a menu item that assigns an upstream port to the video inputs. Power: 0.3 W off, 0.5 W standby, 20.9 W on mode, 205 W maximum at full brightness with every USB port loaded. Teams and Zoom certification. US$599.99 on the day it was read.

**The twin's arithmetic on Dell's figures.** 4.5 W per rear USB-A port (5 V x 0.9 A); 34 W downstream ceiling; 124 W of port ceilings in total; 81 W left of the 205 W for the monitor itself.

**The twin's reading, not a Dell statement.** That the camera, microphones, speakers and Ethernet port follow the selected USB upstream. The guide never says so in one sentence. It implies it three ways: its troubleshooting entry for a microphone or webcam that does not work says to switch the USB source in the menu when both USB-C and USB-B are connected; the webcam's interface is USB; and the microphone signal is said to reach the computer over USB. The whole trace rests on this reading, and the UI labels it on each device, in the catalog and in the anatomy's stats. That the hub's upstream limit is two computers is also an inference from the two upstream ports; the guide says "several".

**Illustrative.** Every watt drawn in the trace other than 0.5 W and 20.9 W: 65, 80 and 45 W to the laptop, 1 and 13 W downstream, 26 W for the monitor in a call and 23 W with the speakerphone idle. All timings. The monitor's own draw is folded into one number that includes its supply's losses; the model has no separate loss term. The behaviour of the call application on return (devices present, not in use, reselected by hand) is one plausible case; real behaviour depends on the operating system and the application, and the copy says so.

**Unpublished or unsettled, and so not claimed.**

- The factory default of the USB-C Prioritization menu item, and whether 2560 x 1440 at 100 Hz forces USB to 480 Mb/s on the USB-C cable. The catalog says the setting exists and claims no speed for the trace.
- A "5MP" camera. The spec this twin was built from reported it in the store description; on re-reading it was not found. The store table says 4 megapixel and the twin uses that.
- Autofocus: the guide contradicts itself (a table says no, the feature list says yes). Not mentioned in the twin.
- Whether the shutter cuts the image optically, electrically or both. The guide says only that the camera replaces the image with a black pattern.
- The monitor's own power in a call, and the efficiency of its supply.
- Launch date.

## What the model does not capture

- Display audio over HDMI or DisplayPort follows the video input, not the USB switch. The twin's `speakers` device is the USB speakerphone path only.
- The DisplayPort input, the DisplayPort output and MST are in the catalog and not on the map or in the trace.
- The presence sensor (walk-away lock, wake on approach), background blur and the Teams buttons are not modelled.
- The desktop is treated as always cabled and powered; it is lit on the map only while selected.
- Enumeration is one step for all five devices; real hubs enumerate devices one after another over a second or two.

## Photographs

None. No openly licensed photograph of this monitor was found, and Dell's product images are not openly licensed. `backend/tests/test_anatomy.py::test_no_photos_ship_and_both_documents_are_cited` holds the twin to that.

## Not done here (outside this directory)

- `frontend/public/thumb.svg` is still the scaffold's generated thumbnail; `scripts/gen_thumbnails.py` owns it.
- The region kinds `host`, `capture`, `driver`, `nic`, `ports` and `pd` are all already in the shared palette, so `scripts/gen_palette.py --check` should stay clean.
