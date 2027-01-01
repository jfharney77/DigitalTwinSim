"""What the Dell Image Assist twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The invented company.
MODELS = 20
PCS_PER_MODEL = 50
PCS = MODELS * PCS_PER_MODEL
CHANGES_A_YEAR = 12
#: The order on which nobody ticked the option: two models of 50.
MISSED_ORDER = 100

_PAGE = ("Dell Image Assist", "https://www.dell.com/imageassist")
_NOTES = ("Dell ImageAssist 11.2.0 Release Notes, February 2026", "https://dl.dell.com/topicspdf/dell-imageassist_Release-Notes_en-us.pdf")
_FORUM = ("Dell Community, Dynamic v Static using Dell Image Assist",
          "https://www.dell.com/community/en/conversations/image-assist/dynamic-v-static-using-dell-image-assist/647f9762f4ccf8a8dea5694f")
_SHEET = ("Dell ImageAssist data sheet, July 2021", "https://www.dell.com/content/dam/digitalassets/active/en/unauth/data-sheets/services/ImageAssist_Datasheet.pdf")
_PACKS = ("Dell Family Driver Packs", "https://www.dell.com/support/kbdoc/en-us/000180534/dell-command-deploy-driver-packs")
_FACTORY = ("Dell, Factory Dynamic Driver Injection", "https://www.dell.com/support/kbdoc/en-bb/000147394/factory-dynamic-driver-injection")
_MISSING = ("Dell Community, Drivers are being ignored during Image Assist deployment",
            "https://www.dell.com/community/ImageAssist/Drivers-Are-Being-Ignored-During-Image-Assist-Deployment/m-p/7731420")

FACTS = [
    from_dell("\"A static image captures one configuration.\" A dynamic one \"is hardware agnostic and can be updated with the latest drivers at the factory\". "
              "Dell offers it to companies that don't set up their PCs from the cloud, and still advises testing on the PCs that will be used.", *_PAGE, "2026-12-30"),
    from_dell("Version 11.2.0 is from February 2026 and handles 64-bit Windows 10 and 11.", *_NOTES, "2026-12-30"),
    from_dell("Dell's moderator, October 2021: an image made in a virtual machine without drivers can work on different hardware. A static one holds the drivers of one model "
              "\"and works only on that model\".", *_FORUM, "2026-12-30"),
    from_dell("The factory installs the newest drivers as they come out. \"Customers must opt in for these updates.\"", *_SHEET, "2026-12-30"),
    from_dell("Image Assist is one of the ways of installing that can have drivers added at the factory.", *_FACTORY, "2026-12-30"),
    from_dell("Driver packs hold the drivers for a whole generation of models and work with Image Assist. There are packs for the newest Windows 11.", *_PACKS, "2026-12-30"),
    from_dell("A customer whose PCs were set up without their drivers wrote that the image itself went on without trouble, that drivers were missing afterward, and that "
              "Windows Update brought some of them later.", *_MISSING, "2026-12-30"),
    worked_out("20 models times 50 are 1,000 PCs. With one change a month, 20 images mean 240 rebuilds a year and one image means 12."),
    illustrative("The company with 20 models and 50 PCs of each, the monthly change, the model that is replaced, and the order for 100 PCs without the option."),
]

#: What was built differently from product_specs/DellImageAssist.md, and why.
CHANGES = [
    "The spec asked what a PC looks like when nobody added the drivers. A customer's report on Dell's forum says that Windows brings some of them later, so the step says "
    "that these PCs start and that parts of them don't work, and not that they are dead.",
    "The spec asked whether the service is still sold. Dell's page still offers the download and version 11.2.0 is from February 2026, so the twin was built.",
    "That the customer has to ask for the drivers is read only in the data sheet of July 2021. The newer pages don't mention it either way.",
]
