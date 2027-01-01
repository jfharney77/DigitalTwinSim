"""What there is to choose when a company makes its own Windows with Image Assist, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("kind", "Kind of image", "The choice this twin is about.", "A static image works on one model only", ["fixed-images", "one-image"],
             option("static", "Static", "One for each model, drivers inside.", "Complete as it is. The work grows with every model."),
             option("dynamic", "Dynamic", "One for all, no drivers inside.", "Somebody has to add the drivers at the end.")),
    category("drivers", "Who adds the drivers", "The last hand on every PC.", "The factory acts only if it is asked", ["driver-station", "order-option", "driver-packs"],
             option("by-factory", "Dell's factory", "The newest drivers for each model.", "Has to be on the order, each time."),
             option("by-it", "The company's IT, with packs", "Packs for whole generations of models.", "Large files, and somebody's working time."),
             option("by-windows", "Windows by itself", "Fetches what it finds.", "Needs a network, which may be the very thing that lacks a driver.")),
    category("build", "Where the image is built", "The PC on which Windows is set up once.", "Dell's staff advise against a physical PC for a dynamic image", ["virtual-pc"],
             option("virtual", "On a virtual PC", "No real parts, no stray drivers.", "The normal way for a dynamic image."),
             option("real", "On a real PC", "For a static image.", "Its drivers come along, which is the purpose there.")),
    category("contents", "What goes into it", "Windows, programs, settings.", "64-bit Windows 10 or 11", ["one-image"],
             option("full", "All programs", "The PC is complete on arrival.", "Every new version of a program means a rebuild."),
             option("thin", "Windows and settings only", "Changes seldom.", "Programs are then installed over the network on the first day.")),
    category("checks", "Checks before it goes out", "To find what would tie the image to one model.", "Dell still advises testing on the PCs you will use", ["checker"],
             option("tool-only", "The checking tool", "A few minutes.", "Finds known troubles."),
             option("tool-and-pcs", "The tool and one PC of each model", "What Dell advises.", "Twenty models are twenty tests, but only one image to correct.")),
    category("other-way", "Another way altogether", "Dell names Image Assist for companies that don't set up PCs from the cloud.", "Needs a cloud service that manages the PCs", ["pcs"],
             option("own-image", "An own image", "The PC is finished when it is unpacked.", "Somebody has to look after the image."),
             option("from-cloud", "Set up from the cloud", "Dell's own Windows, drivers included.", "Programs arrive over the internet on the first morning. No image at all.")),
]
