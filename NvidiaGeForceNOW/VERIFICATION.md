# NvidiaGeForceNOW — source verification, 2026-11-27

Every source was fetched with `curl` and read as raw page text (HTML with the
tags stripped locally), not through a summarising tool, unless the row says
otherwise. Web search was used only to find URLs. No trace number changed.

## Sources

| Source | Outcome | URL actually read | How read | Claims settled or changed |
|---|---|---|---|---|
| NVIDIA system requirements | confirmed | https://www.nvidia.com/en-us/geforce-now/system-reqs/ | raw text | 15/25/35/45/55/65 Mbit/s per mode; "We also require less than 80ms of network latency from an NVIDIA data center"; Ethernet or 5 GHz Wi-Fi; per-device modes. Corrected one sentence: 4K at 120 fps is also listed for LG and Samsung smart TVs, so the native computer app is not "the only client" for it. |
| NVIDIA memberships page | confirmed | https://www.nvidia.com/en-us/geforce-now/premium-memberships/ (the cited `/memberships/` URL redirects here) | raw text and raw HTML | "DLSS 5" is on the page verbatim: "Make the action feel even more lifelike with DLSS 5 which introduces 3D-Guided Neural Rendering –now available for Ultimate members streaming on GeForce RTX 5080." Not a fetch-tool error. 50-series servers, 5K 120 and 360 FPS, Day Pass, Install-to-Play, 90 FPS on Steam Deck confirmed. The plan table (prices, session lengths) is rendered by script and was not readable. |
| NVIDIA FAQ | confirmed, one date added | https://www.nvidia.com/en-us/geforce-now/faq/ | raw text | 100 hours, 15-hour rollover, 1440p at 60 fps on Performance, basic rigs on Free, 100 Mbit/s for Cinematic Quality Streaming, storage prices, DLSS 5 only on RTX 5080 servers. New: RTX 5080 rigs are for "most of their games ... based on availability"; grandfathered members keep unlimited play "until the first billing date after January 15, 2026" (press and NVIDIA's earlier statement say January 1); the FAQ asks 48 Mbit/s for 1080p at 360 fps where the system requirements page asks 55. |
| NVIDIA blog, August 2025 | confirmed | https://blogs.nvidia.com/blog/geforce-now-thursday-gamescom-2025/ | raw text | 62 teraflops, 48GB frame buffer, AMD "Zen 5", ConnectX-7, 5K at 120 fps, "streams up to 360 fps at 1080p and network latency under 30 milliseconds", 4:4:4 / AV1 / AI sharpening, Comcast and Deutsche Telekom, NVMesh, 2,200 and 4,500 titles, storage prices, $19.99 and $9.99, September rollout. |
| NVIDIA press release, August 18, 2025 | corrected the twin | https://nvidianews.nvidia.com/news/nvidia-blackwell-architecture-comes-to-geforce-now (the cited investor.nvidia.com copy returns 403) | raw text | "click-to-pixel response times as low as 30 milliseconds" is NVIDIA's own claim, for up to 360 fps at 1080p with Reflex. The twin had attributed it to press coverage and said NVIDIA's statement was network latency only. Also confirmed: "the majority of gamers in GeForce NOW-supported regions will see sub-30-millisecond network latency". L4S is named by NVIDIA only for BT Group's planned trial; Comcast is "through the DOCSIS telecommunications standard". Changed in anatomy (downlink, stats, sources), engine (photon step, standard and technical; downlink step), catalog, use cases, README. |
| NVIDIA membership terms (new) | confirmed, replaces a second-hand claim | https://www.nvidia.com/en-us/geforce-now/membership-terms/ | raw text | "If a rig indicated for the membership plan is not available, members will receive access to the next available rig type." The fallback is now sourced to NVIDIA; that the fallback is RTX 4080-class is labelled as the twin's reading. Session length: the terms point to the plan table. |
| NVIDIA blog, November 2024 (new) | confirmed | https://blogs.nvidia.com/blog/geforce-now-thursday-performance-membership/ | raw text | 100-hour allowance, 15-hour rollover, $2.99 / $5.99 for 15 extra hours. |
| NVIDIA "Ultimate is Everywhere" page | confirmed (not cited in the twin) | https://www.nvidia.com/en-us/geforce-now/server-upgrade/ | raw text | "GeForce RTX 5080 power is now streaming around the world". |
| Tom's Hardware, August 2025 | corrected the twin's label | https://www.tomshardware.com/video-games/cloud-gaming/nvidias-geforce-now-gets-an-rtx-5080-upgrade-ultimate-subscribers-now-get-blackwell-benefits-in-the-cloud | raw text | The article contains no 30 ms click-to-pixel figure. It does say the previous tier was "RTX 4080-class" and that Comcast, Deutsche Telekom and BT Group are L4S partners. Label rewritten. |
| 9to5Google, December 2025 | confirmed | https://9to5google.com/2025/12/23/nvidia-geforce-now-100-hour-limit-2026/ | raw text | January 1, 2026 (quoting NVIDIA: "until their first billing cycle on or after January 1, 2026"); 15-hour blocks; free tier "1-hour blocks". |
| Neowin, November 20, 2025 | corrected the twin | https://web.archive.org/web/20260109173726/https://www.neowin.net/news/nvidia-geforce-now-rtx-5080-server-upgrade-is-complete-offering-up-to-5k-120fps-streaming/ (neowin.net itself returns 403) | raw text of the Internet Archive copy | Rollout reported complete on November 20, 2025, not "early 2026". The article says "not all games in the service support the upgrade just yet" and does not mention an RTX 4080 fallback. |
| PCGamesN, December 2025 (new) | confirmed | https://www.pcgamesn.com/nvidia/geforce-now-100-hour-cap-2026 | raw text | "Performance tier (up to 1440p, 60Hz, six-hour limit per session) ... Ultimate (up to 4K, 240Hz, eight-hour limit per session)". |
| Windows Central, November 2024 | confirmed (not cited in the twin) | https://www.windowscentral.com/gaming/pc-gaming/nvidia-geforce-now-caps-monthly-playtime-to-keep-pricing-the-same-for-the-foreseeable-future-even-ultimate-members-will-be-limited-in-how-much-they-can-play-each-month | raw text | Performance: "6 hours (single session)". |
| Wccftech hands-on (new) | confirmed | https://wccftech.com/geforce-now-rtx-blackwell-upgrade-cloud-experience-closer-ever-local/ | raw text | "Cinematic only allows streaming up to 60 frames per second"; Custom mode allows 5K and 120 fps with some of the features. The catalog now names the source and says NVIDIA's pages do not state the limit. |
| Beebom (new) | confirmed | https://beebom.com/nvidia-geforce-now-powered-by-rtx-5080-supports-low-latency-streaming/ | raw text | "just 30ms of click-to-photon latency in 360Hz mode" (repeats NVIDIA's figure). |
| NVIDIA GeForce news URL | still unavailable | https://www.nvidia.com/en-us/geforce/news/geforce-now-blackwell-rtx-5080-upgrade/ | HTTP 404 | Nothing rests on it. |
| NVIDIA knowledge base | still unavailable | https://nvidia.custhelp.com/app/answers/detail/a_id/5919 and a_id/5632 | HTTP 403 | Would carry per-device Ultimate requirements (for example the 360 Hz display). |
| NVIDIA membership plan table | still unavailable | script-rendered part of the memberships page; an Internet Archive copy of 2026-10-19 was also empty | not read | Session lengths and today's prices. |

## What changed in the twin

- Click-to-pixel "about 30 ms, as reported by press" → "as low as 30 ms, NVIDIA's claim" (engine photon step at levels 3 and 4, catalog, use case narrative and stat, new anatomy stat).
- L4S "identified by press" → NVIDIA names it for BT Group's planned trial; partners now Comcast, Deutsche Telekom and BT Group (anatomy, engine downlink step, catalog).
- RTX 4080-class fallback "press coverage reports" → NVIDIA's terms give "the next available rig type"; 4080-class is the twin's reading (anatomy, engine connect step at levels 3 and 4, catalog, use case).
- Rollout "reported complete in early 2026" → "reported complete in November 2025" (catalog).
- "The only clients NVIDIA lists for 4K at 120" → also supported smart TVs (catalog, use case).
- 100-hour start: now gives NVIDIA's quoted January 1, 2026 statement, the FAQ's January 15, 2026 and the $2.99 / $5.99 blocks (catalog).
- Cinematic 60 fps limit: now attributed to the Wccftech hands-on (catalog).
- Free tier one-hour sessions in the connect step now say "as reported".
- Source list: investor URL replaced by the nvidianews URL that was read; Neowin URL replaced by the archive copy; memberships URL follows the redirect; five sources added; labels rewritten.
- `tests/test_anatomy.py::test_vendor_claims_and_gaps_are_labelled` no longer requires a "not opened" source (none is left) and now pins the click-to-pixel stat, the membership-terms wording and the archive label.
- No engine constant, phase, step count, cycle cost or tour step id changed.

## Sentences no source supports

- "NVIDIA notes that the 360 frames-per-second mode needs a 360 Hz display" (anatomy, display region). No page read says this. Rewritten as a plain statement without the attribution.
- "press coverage reports about 30 ms click-to-pixel" attributed to Tom's Hardware in the source label. Tom's Hardware has no such figure; NVIDIA's press release does.
- "RTX 4080 fallback" attributed to Neowin in the source label. Neowin does not say it. No source read names the fallback rig.
- "the worldwide rollout reported complete in early 2026". Neowin reported it on November 20, 2025.
- "The native app is the only client NVIDIA lists for 4K at 120 fps". NVIDIA's own page lists smart TVs too.
- "press identifies the technology as L4S" was not false but understated: NVIDIA's release names L4S itself, for BT Group only.

## Still unverified

- Session lengths of one, six and eight hours: press only (9to5Google, PCGamesN, Windows Central); NVIDIA's plan table was not readable.
- Today's prices: $19.99 and $9.99 are from the August 2025 announcement; the current plan table was not readable. No report of a change was found.
- The Cinematic setting's 60 fps limit: one hands-on article from 2025; NVIDIA does not state it and it may have changed.
- That the fallback rig is RTX 4080-class.
- Why NVIDIA's FAQ says January 15, 2026 where its earlier statement said January 1.

## Addendum, 2026-12-19: the rate controller (DCI-308)

`backend/app/ratecontrol.py`, `GET /api/ratecontrol` and the panel under the map were added. No NVIDIA page was read for them, because none describes GeForce NOW's rate control: the feedback lag, the jitter, the threshold, the back-off, the dwell, the margin and the two-state path are labelled estimates or choices in the code, the answer and the panel, and no sentence attributes a controller setting to NVIDIA. The capacities, bitrates and slack are the trace's existing illustrative figures.

- One source was read on 2026-12-19: the IETF draft `draft-ietf-rmcat-gcc-02` (Google Congestion Control), opened in full. It supports only the comparison "backs off to 0.85 of the measured incoming rate; at most 8% a second on the way up". It says nothing about GeForce NOW.
- No engine constant, phase, step count, cycle cost, trace step or tour step id changed; `/api/stream` is byte-identical and the trace still shows 9 and 38 late frames.
- Open: the same 2 ms of jitter is a Gaussian σ in `ratecontrol.py` and an exponential mean in `jitter.py`. Both readings are shown; neither is sourced.
