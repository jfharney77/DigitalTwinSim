"""Every model constant in one place, each with units and a source — the
suite's honesty rule (BUILD_PLAN: constants discipline). Values marked
``estimated=False`` trace to Dell's published spec pages, the EPREL energy
label, or Dell's Product Carbon Footprint datasheets; everything else says
``estimate`` and the UI badges readouts that derive from estimates.

The two panel personalities are deliberately concrete classes rather than
exact SKUs: "edge-27" is a U2723QE-class 27-inch 4K edge-lit IPS Black
panel; "miniled-32" is a UP3221Q-class 32-inch 4K panel with 2,000
mini-LED local-dimming zones. Where a class value is derived from one
model's datasheet, the source says which.
"""

from __future__ import annotations

from .models import Constant

CONSTANTS: dict[str, Constant] = {
    # --- Shared electronics ------------------------------------------------
    "psu_efficiency": Constant(
        value=0.88, unit="fraction",
        source="estimate — small internal AC/DC boards run 85–90%",
        estimated=True,
        blurb="Internal power-supply efficiency: AC in = DC loads ÷ this.",
    ),
    "standby_w": Constant(
        value=0.3, unit="W",
        source="Dell U2723QE product page tech specs — standby 0.3 W "
        "(off mode 0.2 W); the UP3221Q user's guide lists 0.2 W standby, "
        "shared here as one class value",
        estimated=False,
        blurb="Standby draw with the panel asleep and USB wake armed.",
    ),
    "hub_efficiency": Constant(
        value=0.90, unit="fraction",
        source="estimate — USB-C PD conversion stage", estimated=True,
        blurb="Delivered laptop watts ÷ watts the hub stage consumes; the "
              "rest is heat inside the monitor.",
    ),
    "hub_max_w": Constant(
        value=90, unit="W",
        source="Dell U2723QE product page — USB-C upstream power delivery "
        "up to 90 W; the UP3221Q's Thunderbolt 3 upstream is also 90 W",
        estimated=False,
        blurb="Maximum USB-C power delivery to a docked laptop.",
    ),
    "zone_floor_fraction": Constant(
        value=0.04, unit="fraction", source="estimate", estimated=True,
        blurb="Mini-LED zones never fully extinguish while the panel is on "
              "(halo control, zone electronics): the dimming floor.",
    ),
    "hdr_boost": Constant(
        value=2.5, unit="× SDR backlight max", source="estimate — the "
        "UP3221Q's 1000 cd/m² DisplayHDR 1000 peak (Dell product page) over "
        "an assumed ~400 cd/m² SDR working ceiling, as a "
        "luminance-proportional LED power ratio; the 400 is the model's "
        "assumption. Dell's user's guide lists 350 cd/m² as the SDR typical "
        "luminance (read 2026-12-12), which would put the ratio nearer 2.9",
        estimated=True,
        blurb="How far the lit zones overdrive during an HDR highlight.",
    ),
    # --- The backlight ceiling and the HDR window (TI-032) ---------------------
    "mini_backlight_ceiling_w": Constant(
        value=82.5, unit="W",
        source="estimate — 60% of the 137.5 W a full white field at HDR peak "
        "would ask for (55 W × 2.5). 60% is VESA's DisplayHDR 1000 "
        "long-duration full-screen minimum (600 cd/m²) over its 1000 cd/m² "
        "peak (CTS 1.2 summary, https://displayhdr.org/performance-criteria/, "
        "read 2026-12-12). That is a certification floor, not this monitor's "
        "limit: Dell states no sustained full-screen figure in its user's "
        "guide, and its product page quotes a PetaPixel review saying 1000 "
        "nits sustained",
        estimated=True,
        blurb="Most the mini-LED backlight is modelled to draw, however much "
              "is asked of it.",
    ),
    "edge_backlight_ceiling_w": Constant(
        value=33.35, unit="W",
        source="estimate — set at the class's HDR request (29 W × 1.15), so "
        "no edge-lit state is limited; Dell publishes no sustained figure",
        estimated=True,
        blurb="Backlight ceiling, edge-lit 27-inch class.",
    ),
    "u40_backlight_ceiling_w": Constant(
        value=40.5232, unit="W",
        source="estimate — set at the class's HDR request (30.4 W × 1.333), "
        "so no state is limited; Dell publishes no sustained figure",
        estimated=True,
        blurb="Backlight ceiling, 40-inch 5K2K class.",
    ),
    "als_backlight_ceiling_w": Constant(
        value=39.99, unit="W",
        source="estimate — set at the class's HDR request (30 W × 1.333), so "
        "no state is limited; Dell publishes no sustained figure",
        estimated=True,
        blurb="Backlight ceiling, 27-inch sensor class.",
    ),
    "mini_hdr_peak_nits": Constant(
        value=1000, unit="cd/m²",
        source="Dell UP3221Q user's guide — luminance output, HDR: 1000 cd/m² "
        "typical (read 2026-12-12 in the copy at "
        "https://inquirecontent2.ingrammicro.com/User-Manual/1066181795.pdf)",
        estimated=False,
        blurb="HDR peak luminance, mini-LED class.",
    ),
    "edge_hdr_peak_nits": Constant(
        value=400, unit="cd/m²",
        source="estimate — the DisplayHDR 400 tier this class is modelled as",
        estimated=True,
        blurb="HDR peak luminance, edge-lit 27-inch class.",
    ),
    "ipsblack_hdr_peak_nits": Constant(
        value=600, unit="cd/m²",
        source="Dell U4025QW and U2725QE product pages — 600 nit peak (read "
        "2026-12-10)",
        estimated=False,
        blurb="HDR peak luminance, IPS Black classes.",
    ),
    "hdr_boost_edge": Constant(
        value=1.15, unit="× SDR backlight max",
        source="estimate — DisplayHDR 400 class headroom on the edge-lit panel",
        estimated=True,
        blurb="Edge-lit HDR headroom: the whole strip brightens a little; "
              "there are no zones to overdrive selectively.",
    ),
    # --- edge-27 (U2723QE-class) --------------------------------------------
    "edge_electronics_w": Constant(
        value=9.0, unit="W", source="estimate — scaler, USB hub idle, logic",
        estimated=True,
        blurb="Panel-independent electronics power, edge-lit 27-inch class.",
    ),
    "edge_backlight_max_w": Constant(
        value=29.0, unit="W",
        source="estimate — sized so electronics + backlight reach ~38 W "
        "at 100% brightness. Dell publishes 25.9 W on-mode for the U2723QE, "
        "measured at the test luminance rather than full brightness; the "
        "~38 W full-brightness figure is the model's, not Dell's",
        estimated=True,
        blurb="Edge-lit LED strip power at 100% brightness.",
    ),
    "edge_max_ac_w": Constant(
        value=220, unit="W",
        source="Dell U2723QE spec — 220 W maximum (panel + full 90 W hub load)",
        estimated=False,
        blurb="Nameplate maximum wall draw with every port loaded.",
    ),
    # --- miniled-32 (UP3221Q-class) -------------------------------------------
    "mini_electronics_w": Constant(
        value=15.0, unit="W",
        source="estimate — larger scaler, zone drivers, colorimeter logic",
        estimated=True,
        blurb="Panel-independent electronics power, mini-LED 32-inch class.",
    ),
    "mini_backlight_max_w": Constant(
        value=55.0, unit="W",
        source="estimate — derived so electronics + full-field backlight ≈ "
        "the UP3221Q's 68.3 W on-mode figure (Dell UP3221Q user's guide; "
        "its nameplate maximum is 380 W with every port loaded)",
        estimated=True,
        blurb="Full-array mini-LED power with every zone at 100%.",
    ),
    "mini_zones": Constant(
        value=2000, unit="zones",
        source="Dell UP3221Q product page — 2,000 mini-LED local-dimming "
        "zones, VESA DisplayHDR 1000",
        estimated=False,
        blurb="Independently dimmable backlight zones.",
    ),
    # --- ipsblack-40 (U4025QW, DCI-062) ---------------------------------------
    # Read 2026-12-10 from Dell's US product page "Dell UltraSharp 40 Curved
    # Thunderbolt Hub Monitor - U4025QW", Tech Specs section, page text:
    # https://www.dell.com/en-us/shop/dell-ultrasharp-40-curved-thunderbolt-hub-monitor-u4025qw/apd/210-bmdp/monitors-monitor-accessories
    # "Backlight Technology LED Edgelight System" — so this class runs the
    # edge-lit logic (lit fraction pinned at 1.0), not the zone logic.
    "u40_operating_w": Constant(
        value=39.5, unit="W",
        source="Dell U4025QW product page (US, read 2026-12-10) — Operating "
        "Power Consumption 39.50 W",
        estimated=False,
        blurb="Dell's operating (on-mode) figure; the class's electronics and "
              "backlight are sized so the default scenario reproduces it at "
              "the wall.",
    ),
    "u40_electronics_w": Constant(
        value=12.0, unit="W",
        source="estimate — scaler for a 5120 × 2160 panel, Thunderbolt 4 hub "
        "and 2.5 GbE idle, KVM logic; Dell publishes no split of the 39.5 W",
        estimated=True,
        blurb="Panel-independent electronics power, 40-inch 5K2K class.",
    ),
    "u40_backlight_max_w": Constant(
        value=30.4, unit="W",
        source="estimate — sized so electronics + backlight at the default "
        "75% brightness, divided by the PSU efficiency, reproduce Dell's "
        "39.5 W operating figure: (12.0 + 30.4 × 0.75) ÷ 0.88 = 39.55 W",
        estimated=True,
        blurb="Edge-lit LED strip power at 100% brightness, 40-inch class.",
    ),
    "u40_max_ac_w": Constant(
        value=380, unit="W",
        source="Dell U4025QW product page (US, read 2026-12-10) — Maximum "
        "Power Consumption 380 W",
        estimated=False,
        blurb="Nameplate maximum wall draw with every port loaded.",
    ),
    "u40_standby_w": Constant(
        value=0.4, unit="W",
        source="Dell U4025QW product page (US, read 2026-12-10) — Standby "
        "Power Consumption 400 mW (off mode 300 mW)",
        estimated=False,
        blurb="Standby draw with the panel asleep, 40-inch class.",
    ),
    "u40_hub_max_w": Constant(
        value=140, unit="W",
        source="Dell U4025QW product page (US, read 2026-12-10) — "
        "Thunderbolt 4 upstream, USB Power Delivery up to 140W EPR",
        estimated=False,
        blurb="Maximum power delivery to a docked laptop over Thunderbolt 4.",
    ),
    "u40_downstream_tb_w": Constant(
        value=15, unit="W",
        source="Dell U4025QW product page (US, read 2026-12-10) — 1 x "
        "Thunderbolt 4 downstream port (15 W) for daisy chaining",
        estimated=False,
        blurb="Power budget of the Thunderbolt 4 downstream port.",
    ),
    "u40_downstream_usbc_w": Constant(
        value=15, unit="W",
        source="Dell U4025QW product page (US, read 2026-12-10) — 2 x USB "
        "Type-C downstream port (10 Gbps) with power charging (15W)",
        estimated=False,
        blurb="Power budget of each USB-C downstream port.",
    ),
    # --- ipsblack-27als (U2725QE, DCI-132) -------------------------------------
    # Read 2026-12-10 from Dell's US product page (part 210-BQTL), Tech Specs
    # section, page text, and the UK page the same day (same figures):
    # https://www.dell.com/en-us/shop/dell-ultrasharp-27-4k-thunderbolt-hub-monitor-u2725qe/apd/210-bqtl/monitors-monitor-accessories
    # "Backlight Technology: LED Edgelight System"; "Ambient Light Sensor".
    "als_operating_w": Constant(
        value=25.4, unit="W",
        source="Dell U2725QE product page (US and UK, read 2026-12-10) — "
        "Operating Power Consumption 25.40 W",
        estimated=False,
        blurb="Dell's operating figure, measured at a test luminance, not at "
              "full brightness.",
    ),
    "als_electronics_w": Constant(
        value=9.0, unit="W",
        source="estimate — scaler, Thunderbolt 4 hub idle, logic; the "
        "U2723QE class's figure carried to its successor",
        estimated=True,
        blurb="Panel-independent electronics power, 27-inch sensor class.",
    ),
    "als_backlight_max_w": Constant(
        value=30.0, unit="W",
        source="estimate — sized so full brightness reaches about 39 W of "
        "electronics + backlight; Dell's 25.4 W operating figure is at the "
        "test luminance, not full brightness",
        estimated=True,
        blurb="Edge-lit LED strip power at 100% brightness, 27-inch sensor "
              "class.",
    ),
    "als_max_ac_w": Constant(
        value=325, unit="W",
        source="Dell U2725QE product page (US, read 2026-12-10) — Maximum "
        "Power Consumption 325 W",
        estimated=False,
        blurb="Nameplate maximum wall draw with every port loaded.",
    ),
    "als_standby_w": Constant(
        value=0.5, unit="W",
        source="Dell U2725QE product page (US, read 2026-12-10) — Standby "
        "Power Consumption 500 mW (off mode 300 mW)",
        estimated=False,
        blurb="Standby draw with the panel asleep, 27-inch sensor class.",
    ),
    "als_hub_max_w": Constant(
        value=140, unit="W",
        source="Dell U2725QE product page (US, read 2026-12-10) — USB "
        "Type-C (Power Delivery) Extended Power Range (EPR): 140 W",
        estimated=False,
        blurb="Maximum power delivery to a docked laptop over Thunderbolt 4.",
    ),
    "als_downstream_tb_w": Constant(
        value=15, unit="W",
        source="Dell U2725QE product page (US, read 2026-12-10) — 1 "
        "Thunderbolt 4 downstream port (Downstream, Daisy Chain, 15 W)",
        estimated=False,
        blurb="Power budget of the Thunderbolt 4 downstream port. The page "
              "gives no wattage for the two USB-C downstream ports, so the "
              "twin does not load them.",
    ),
    "ipsblack_hdr_boost": Constant(
        value=1.333, unit="× SDR backlight max",
        source="estimate — 600 nit peak over 450 nit typical (both on the "
        "U4025QW and U2725QE product pages, read 2026-12-10), taken as a "
        "luminance-proportional LED power ratio; the proportionality is the "
        "model's assumption",
        estimated=True,
        blurb="DisplayHDR 600 headroom on the edge-lit IPS Black classes: the "
              "whole strip brightens.",
    ),
    # --- ipsblack-27qhd (U2724D, DCI-397) --------------------------------------
    # Read 2026-12-17 from Dell's US product page "Dell UltraSharp 27 Monitor -
    # U2724D" (manufacturer part 6WJY0), Tech Specs section, page text:
    # https://www.dell.com/en-us/shop/monitors/apd/dell-ultrasharp-27-monitor-u2724d/u2724d_monitor/-
    # "Backlight Technology: LED Edgelight System" (so the edge-lit logic);
    # "High Dynamic Range (HDR) Ready: No"; "Ambient Light Sensor" under
    # Features. The page states no test luminance for its operating figure,
    # no reflectance and no haze. Dell's support pages (the User's Guide)
    # answered HTTP 403 the same day and were not read.
    "qhd_operating_w": Constant(
        value=23.9, unit="W",
        source="Dell U2724D product page (US, read 2026-12-17) — Operating "
        "Power Consumption 23.90 W; the page states no brightness or test "
        "condition for it",
        estimated=False,
        blurb="Dell's operating (on-mode) figure; the class's electronics and "
              "backlight are sized so its default preset reproduces it at the "
              "wall.",
    ),
    "qhd_electronics_w": Constant(
        value=7.0, unit="W",
        source="estimate — scaler for a 2560 × 1440 panel and an idle USB hub "
        "with no laptop charging stage; Dell publishes no split of the 23.9 W",
        estimated=True,
        blurb="Panel-independent electronics power, 27-inch QHD class.",
    ),
    "qhd_backlight_max_w": Constant(
        value=18.71, unit="W",
        source="estimate — sized so electronics + backlight at the default 75% "
        "brightness, divided by the PSU efficiency, reproduce Dell's 23.9 W "
        "operating figure: (7.0 + 18.71 × 0.75) ÷ 0.88 = 23.90 W. That Dell "
        "measured at 75% is the model's assumption",
        estimated=True,
        blurb="Edge-lit LED strip power at 100% brightness, 27-inch QHD class.",
    ),
    "qhd_backlight_ceiling_w": Constant(
        value=18.71, unit="W",
        source="estimate — set at the strip's full-brightness figure, so no "
        "state is limited; Dell lists this monitor as not HDR ready",
        estimated=True,
        blurb="Backlight ceiling, 27-inch QHD class.",
    ),
    "qhd_hdr_boost": Constant(
        value=1.0, unit="× SDR backlight max",
        source="Dell U2724D product page (US, read 2026-12-17) — High Dynamic "
        "Range (HDR) Ready: No. With no HDR mode there is no overdrive",
        estimated=False,
        blurb="No HDR headroom: HDR content is shown at the brightness "
              "setting, like any other picture.",
    ),
    "qhd_max_ac_w": Constant(
        value=85, unit="W",
        source="Dell U2724D product page (US, read 2026-12-17) — Maximum "
        "Power Consumption 85 W",
        estimated=False,
        blurb="Nameplate maximum wall draw with every port loaded.",
    ),
    "qhd_standby_w": Constant(
        value=0.5, unit="W",
        source="Dell U2724D product page (US, read 2026-12-17) — Standby "
        "Power Consumption 500 mW (off mode 300 mW)",
        estimated=False,
        blurb="Standby draw with the panel asleep, 27-inch QHD class.",
    ),
    "qhd_hub_max_w": Constant(
        value=0, unit="W",
        source="Dell U2724D product page (US, read 2026-12-17) — 1 x USB-Type "
        "C upstream port (data only)",
        estimated=False,
        blurb="Power delivery to a laptop: none. The upstream USB-C port "
              "carries data only.",
    ),
    "qhd_downstream_usbc_w": Constant(
        value=15, unit="W",
        source="Dell U2724D product page (US, read 2026-12-17) — 1 x USB "
        "Type-C downstream port (SuperSpeed USB 10 Gbps) with power charging "
        "(15W)",
        estimated=False,
        blurb="Power budget of the one USB-C downstream port.",
    ),
    "qhd_white_nits": Constant(
        value=350, unit="cd/m²",
        source="Dell U2724D product page (US, read 2026-12-17) — Brightness "
        "350 Nit",
        estimated=False,
        blurb="White luminance at full brightness. The twin scales it with "
              "the brightness setting in proportion, which is its own "
              "assumption: Dell publishes no curve.",
    ),
    "qhd_native_contrast": Constant(
        value=2000, unit="×",
        source="Dell U2724D product page (US, read 2026-12-17) — Native "
        "Contrast Ratio 2,000:1 (IPS Black)",
        estimated=False,
        blurb="Native contrast: white luminance over the panel's own black, "
              "with no light in the room.",
    ),
    # --- va-34c (S3425DW, DCI-312) ---------------------------------------------
    # Read 2026-12-19 from Dell's US product page "Dell S 34 USB-C Monitor -
    # S3425DW" (Tech Specs and Features, page text). The page's package
    # contents call the same product "34 Plus USB-C Monitor - S3425DW".
    # "Panel Technology: Vertical Alignment (VA)"; "Backlight Technology: LED
    # Edgelight System" (so the edge-lit logic); "Curvature 1800R". The page
    # lists no ambient light sensor and no reflectance. Dell's support pages
    # (the User's Guide) answered HTTP 403 the same day and were not read.
    "va_operating_w": Constant(
        value=31, unit="W",
        source="Dell S3425DW product page (US, read 2026-12-19) — Operating "
        "Power Consumption 31 W. "
        "https://www.dell.com/en-us/shop/monitors/apd/dell-s-34-usb-c-monitor-s3425dw/s3425dw_monitor/-",
        estimated=False,
        blurb="Dell's operating (on-mode) figure; the class's electronics and "
              "backlight are sized so its default preset reproduces it at the "
              "wall.",
    ),
    "va_hdr_operating_w": Constant(
        value=40, unit="W",
        source="Dell S3425DW product page (US, read 2026-12-19) — 'ON Mode "
        "Energy Consumption per 1000Hour (HDR)': printed as '40 kW' (and "
        "'31 kW' for SDR). A kilowatt is not an energy; read here as 40 kWh "
        "per 1,000 hours, which is 40 W. That reading is this twin's, not "
        "Dell's wording",
        estimated=False,
        blurb="Dell's HDR on-mode figure, as an average power. The class's "
              "HDR headroom is sized to reproduce it.",
    ),
    "va_electronics_w": Constant(
        value=9.0, unit="W",
        source="estimate — scaler for a 3440 × 1440 panel at 120 Hz and an "
        "idle 5 Gbps USB hub; Dell publishes no split of the 31 W",
        estimated=True,
        blurb="Panel-independent electronics power, curved 34-inch VA class.",
    ),
    "va_backlight_max_w": Constant(
        value=24.37, unit="W",
        source="estimate — sized so electronics + backlight at the default 75% "
        "brightness, divided by the PSU efficiency, reproduce Dell's 31 W "
        "operating figure: (9.0 + 24.37 × 0.75) ÷ 0.88 = 31.00 W. That Dell "
        "measured at 75% is the model's assumption",
        estimated=True,
        blurb="Edge-lit LED strip power at 100% brightness, curved 34-inch VA "
              "class.",
    ),
    "va_hdr_boost": Constant(
        value=1.075, unit="× SDR backlight max",
        source="estimate — sized so HDR content reproduces Dell's 40 W HDR "
        "on-mode figure at the wall: (9.0 + 24.37 × 1.075) ÷ 0.88 = 40.00 W. "
        "Dell lists HDR10 and one brightness figure (300 nit), no HDR peak",
        estimated=True,
        blurb="HDR headroom on the curved VA class: the whole strip brightens "
              "a little.",
    ),
    "va_backlight_ceiling_w": Constant(
        value=26.19775, unit="W",
        source="estimate — set at the class's HDR request (24.37 W × 1.075), "
        "so no state is limited; Dell publishes no sustained figure",
        estimated=True,
        blurb="Backlight ceiling, curved 34-inch VA class.",
    ),
    "va_max_ac_w": Constant(
        value=175, unit="W",
        source="Dell S3425DW product page (US, read 2026-12-19) — Maximum "
        "Power Consumption 175 W",
        estimated=False,
        blurb="Nameplate maximum wall draw with every port loaded.",
    ),
    "va_standby_w": Constant(
        value=0.3, unit="W",
        source="Dell S3425DW product page (US, read 2026-12-19) — Standby "
        "Power Consumption 300 mW (off mode 300 mW)",
        estimated=False,
        blurb="Standby draw with the panel asleep, curved 34-inch VA class.",
    ),
    "va_hub_max_w": Constant(
        value=65, unit="W",
        source="Dell S3425DW product page (US, read 2026-12-19) — 1 USB-C "
        "5Gbps upstream port (DisplayPort 1.4 Alternate Mode, Power Delivery "
        "up to 65 W)",
        estimated=False,
        blurb="Maximum USB-C power delivery to a docked laptop.",
    ),
    "va_downstream_usbc_w": Constant(
        value=15, unit="W",
        source="Dell S3425DW product page (US, read 2026-12-19) — 1 USB-C "
        "5Gbps downstream port (Power Delivery up to 15 W)",
        estimated=False,
        blurb="Power budget of the one USB-C downstream port.",
    ),
    "va_usba_bc_w": Constant(
        value=7.5, unit="W",
        source="estimate — Dell lists '1 USB 5Gbps Type-A downstream port with "
        "Battery Charging 1.2' and no wattage (page read 2026-12-19). 7.5 W is "
        "1.5 A at 5 V, the Battery Charging 1.2 charging-port current as "
        "commonly quoted; the USB-IF document was not read",
        estimated=True,
        blurb="Power budget of the USB-A port with Battery Charging 1.2.",
    ),
    "va_usba_w": Constant(
        value=4.5, unit="W",
        source="estimate — Dell lists '1 USB 5Gbps Type-A downstream port' and "
        "no wattage (page read 2026-12-19). 4.5 W is 900 mA at 5 V, the USB "
        "3.x port current as commonly quoted; the USB-IF document was not read",
        estimated=True,
        blurb="Power budget of the plain USB-A port.",
    ),
    "va_speakers_w": Constant(
        value=10, unit="W",
        source="Dell S3425DW product page (US, read 2026-12-19) — Speaker "
        "Output Power 2 x 5 W. Used only in the nameplate check, as the "
        "speakers' rated output; the trace carries no audio load",
        estimated=False,
        blurb="Rated output of the two built-in speakers together.",
    ),
    "va_white_nits": Constant(
        value=300, unit="cd/m²",
        source="Dell S3425DW product page (US, read 2026-12-19) — Brightness "
        "300 Nit",
        estimated=False,
        blurb="White luminance at full brightness. The twin scales it with "
              "the brightness setting in proportion, which is its own "
              "assumption: Dell publishes no curve.",
    ),
    "va_native_contrast": Constant(
        value=3000, unit="×",
        source="Dell S3425DW product page (US, read 2026-12-19) — Native "
        "Contrast Ratio 3,000:1 (Vertical Alignment panel)",
        estimated=False,
        blurb="Native contrast: white over the panel's own black, with no "
              "light in the room and the viewer square on.",
    ),
    "va_panel_width_mm": Constant(
        value=797.22, unit="mm",
        source="Dell S3425DW product page (US, read 2026-12-19) — Pixel Pitch "
        "0.23175 mm x 0.23175 mm and Maximum Resolution 3440 x 1440: "
        "3440 × 0.23175 = 797.22 mm along the surface. The nominal 34-inch "
        "diagonal gives 796.62 mm",
        estimated=False,
        blurb="Width of the lit area, measured along the curve.",
    ),
    "va_panel_height_mm": Constant(
        value=333.72, unit="mm",
        source="Dell S3425DW product page (US, read 2026-12-19) — Pixel Pitch "
        "0.23175 mm and 1440 lines: 1440 × 0.23175 = 333.72 mm",
        estimated=False,
        blurb="Height of the lit area.",
    ),
    "va_curve_radius_mm": Constant(
        value=1800, unit="mm",
        source="Dell S3425DW product page (US, read 2026-12-19) — Curvature "
        "1800R. Reading 'R' as the radius in millimetres is the industry "
        "convention, not a sentence on Dell's page",
        estimated=False,
        blurb="Radius the screen is bent to. Sit this far away and every "
              "point of it faces you square on.",
    ),
    # --- Contrast against viewing angle (DCI-312) --------------------------------
    "va_phi_half_deg": Constant(
        value=25, unit="°",
        source="estimate — no published angular contrast measurement of a VA "
        "desktop panel was found to set it (searched 2026-12-19). Dell lists "
        "178° viewing angles, by convention the angle where contrast is "
        "still 10:1 or 5:1 (https://en.wikipedia.org/wiki/Viewing_angle, read "
        "2026-12-19); this law leaves about 219:1 at 89°, so it does not "
        "contradict that",
        estimated=True,
        blurb="Angle off the normal at which a VA panel is modelled to keep "
              "half its native contrast.",
    ),
    "ips_phi_half_deg": Constant(
        value=50, unit="°",
        source="estimate — no published angular contrast measurement of an "
        "IPS desktop panel was found to set it (searched 2026-12-19); twice "
        "the VA figure, for the comparison line only",
        estimated=True,
        blurb="The same half-contrast angle for the ordinary IPS panel the "
              "VA class is compared with.",
    ),
    "viewing_threshold_contrast": Constant(
        value=1500, unit="×",
        source="estimate — a line chosen for the readout: half the S3425DW's "
        "native 3,000:1",
        estimated=True,
        blurb="The contrast the 'share of the width' readout counts down to.",
    ),
    # --- Contrast in a lit room (DCI-397) ----------------------------------------
    "screen_reflectance": Constant(
        value=0.01, unit="fraction",
        source="estimate — diffuse reflectance of a matte anti-glare LCD. Dell "
        "lists 'Anti-glare' and 3H hardness for the U2724D and no reflectance "
        "or haze figure (product page, read 2026-12-17)",
        estimated=True,
        blurb="Share of the room's light the screen scatters back at the "
              "viewer. Above about 50 lux this number decides the contrast.",
    ),
    "screen_reflectance_low": Constant(
        value=0.005, unit="fraction",
        source="estimate — lower end of the band shown for the screen's "
        "diffuse reflectance",
        estimated=True,
        blurb="Low end of the reflectance band (a better coating).",
    ),
    "screen_reflectance_high": Constant(
        value=0.02, unit="fraction",
        source="estimate — upper end of the band shown for the screen's "
        "diffuse reflectance",
        estimated=True,
        blurb="High end of the reflectance band (a worse coating).",
    ),
    "ordinary_ips_contrast": Constant(
        value=1000, unit="×",
        source="estimate — a typical native contrast for an IPS panel without "
        "IPS Black, used only for the comparison line; not read from a Dell "
        "page",
        estimated=True,
        blurb="Native contrast of the ordinary IPS panel the IPS Black class "
              "is compared with.",
    ),
    # --- Ambient light sensor (DCI-132) ----------------------------------------
    "als_tau_s": Constant(
        value=2.0, unit="s",
        source="estimate — Dell publishes no sensor response time; 2 s keeps "
        "a passing cloud from stepping the backlight",
        estimated=True,
        blurb="Time constant of the auto-brightness response (first-order lag).",
    ),
    "als_range_shift_pct": Constant(
        value=15.0, unit="%",
        source="estimate — Dell names three Auto Brightness range levels but "
        "publishes no curve; Low and High sit this many points below and "
        "above Mid",
        estimated=True,
        blurb="How far the Low and High range levels shift the Mid curve.",
    ),
    # --- Content lit fractions (what share of the field is actually bright) --
    "lit_dark": Constant(
        value=0.12, unit="fraction", source="estimate — dark-UI/terminal mix",
        estimated=True, blurb="Average backlight demand of dark content.",
    ),
    "lit_mixed": Constant(
        value=0.50, unit="fraction", source="estimate — documents + web mix",
        estimated=True, blurb="Average backlight demand of mixed content.",
    ),
    "lit_bright": Constant(
        value=0.90, unit="fraction", source="estimate — white documents, CAD",
        estimated=True, blurb="Average backlight demand of bright content.",
    ),
    "lit_hdr": Constant(
        value=0.45, unit="fraction",
        source="estimate — HDR mastering: extreme highlights over mid-bright "
        "fields",
        estimated=True,
        blurb="Average lit share of HDR mastering content (the highlights "
              "are extreme but not the whole field).",
    ),
    # --- Lifetime carbon ------------------------------------------------------
    "embodied_edge_kg": Constant(
        value=422, unit="kgCO2e",
        source="Dell S2722QC PCF datasheet (Sept 2022) — mean 638 kgCO2e "
        "± 167, use phase 33.8%; the non-use remainder (manufacturing 57.8% "
        "+ transport 7.5% + EoL 0.9%) as a 27-inch 4K class proxy. "
        "https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/technical-support/dell-s2722qc-monitor-pcf-datasheet.pdf",
        estimated=False,
        blurb="Embodied carbon (manufacturing + transport + end-of-life), "
              "27-inch class.",
    ),
    "embodied_mini_kg": Constant(
        value=516, unit="kgCO2e",
        source="Dell P3424WE PCF datasheet (Nov 2022) — mean 777 kgCO2e "
        "± 198, use phase 33.6%, 6-year life; non-use remainder as the "
        "large-premium-panel proxy. The P3424WE is a 34-inch curved "
        "ultrawide, not a mini-LED panel — Dell publishes no PCF for the "
        "UP3221Q, so this is the nearest class, not the SKU. "
        "https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/technical-support/dell-p3424we-monitor-pcf-datasheet.pdf",
        estimated=False,
        blurb="Embodied carbon (manufacturing + transport + end-of-life), "
              "32-inch mini-LED class.",
    ),
    "laptop_total_kg": Constant(
        value=241, unit="kgCO2e",
        source="Dell Latitude 7490 carbon footprint datasheet — 241 kgCO2e "
        "± 53, 4-year life. "
        "https://i.dell.com/sites/csdocuments/CorpComm_Docs/en/carbon-footprint-latitude-7490.pdf",
        estimated=False,
        blurb="A business laptop's lifetime footprint, for the contrast.",
    ),
    "laptop_use_pct": Constant(
        value=12, unit="%",
        source="Dell Latitude E7440 carbon footprint whitepaper — use 12%, "
        "manufacturing 78%, transport 10% of 276 kgCO2e. "
        "https://i.dell.com/sites/doccontent/corporate/corp-comm/en/Documents/PCF-WP-E7440.pdf",
        estimated=False,
        blurb="Share of a business laptop's footprint that is use-phase.",
    ),
    "grid_default_kgco2_per_kwh": Constant(
        value=0.4, unit="kgCO2e/kWh",
        source="estimate — order of a world-average grid; slide it for "
        "your region",
        estimated=True,
        blurb="Grid carbon intensity used unless the scenario overrides it.",
    ),
}


def value(name: str) -> float:
    """Shorthand the engine uses; keeps call sites terse."""
    return CONSTANTS[name].value
