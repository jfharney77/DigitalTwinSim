"""Two buyers on either side of what is lent. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("clinic-desk", "A clinic desk with a nurse who visits", "The receptionist works there in the morning, and a nurse brings a laptop in the afternoon.",
         ["The desk's own computer needs the screen for five hours and the nurse for four. That fits in ten, one after the other. If both were there at once, one of them would have to wait, since the "
          "screen shows one picture at a time.",
          "The nurse reads records and types on the laptop. A second keyboard plugged into the laptop makes the afternoon comfortable. The clinic buys no monitor and finds no room for one.",
          "The clinic leaves the machine switched on for the nurse, since no page of Dell's says that the input works while it is off."],
         [item("visitor-cable", "hdmi-cable", 1, "Left at the desk."), item("visitor-keys", "spare-keyboard", 1, "Four hours of typing."), item("glass", "plain-screen", 1, "Forms and records."),
          item("processor-choice", "ultra-5", 1, "Reception work."), item("power-choice", "supply-160", 1, "No graphics card."), item("alternative", "all-in-one", 1, "There is room for one thing on this desk.")],
         [("Hours the screen is used", "9 of 10"), ("What the nurse borrows", "the picture alone")]),
    case("designer", "A designer who wants a sharp second screen", "The laptop is the real computer, and the screen has to be good.",
         ["The input stops at 1,920 x 1,080, and so does the panel. A designer would see fewer dots on the large screen than on many laptops.",
          "The designer would also pay for a computer that is never used, and the laptop would get neither power nor keyboard over the cable. A monitor with USB-C gives all three on one cable for a "
          "fraction of the price. This buyer should not buy this machine."],
         [item("alternative", "monitor-usb-c", 1, "Picture, power and keyboard on one cable."), item("visitor-keys", "spare-keyboard", 1, "Plugged into the monitor."),
          item("visitor-cable", "usb-c-adapter", 1, "Only if the laptop has no USB-C picture.")],
         [("This machine's input", "1,920 x 1,080 at most"), ("Better choice", "a monitor with USB-C")]),
]
