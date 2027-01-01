"""What there is to know and choose around a transfer, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("moment", "When the form is sent", "The choice that costs the least and matters the most.", "The months run on, whoever could use them", ["form", "month-strip"],
             option("day-of-sale", "On the day of the sale", "Both people are at the same table.", "The two lines that only the first owner knows take a minute."),
             option("when-it-breaks", "When something breaks", "The first owner has to be found first.", "Then up to ten business days pass before the repair can be asked for."),
             option("never", "Never", "Many used laptops.", "The months are paid for and run out unused.")),
    category("details", "What the seller hands over", "The form can't be finished without it.", "Dell calls the previous owner's details essential", ["form-name", "form-address"],
             option("name-address", "Name and address of the first purchase", "Exactly as they were given to Dell.", "A company's laptop was bought in the company's name, not the user's."),
             option("invoice", "The invoice as well", "Dell may ask for proof of purchase.", "It also shows the exact spelling of the name.")),
    category("contract", "What kind of repairs", "What is left in the laptop.", "Look it up under the service tag before you pay for a used one", ["card", "repair-service"],
             option("onsite", "Repairs where you are", "A technician comes.", "The kind in this story."),
             option("depot", "Return to Depot", "The laptop is sent away.", "Can't always move to another region."),
             option("complete-care", "Complete Care", "Accidents such as spills and drops.", "Can't always move to another region. For a sale at home Dell's guide says nothing about it.")),
    category("place", "Where the laptop goes", "A contract holds in the country of purchase.", "Moving it needs a service of the same kind at the other end", ["card-country"],
             option("same-country", "Stays in the country", "7 to 10 business days.", "Only the name changes."),
             option("other-country", "Goes to another country", "15 business days.", "Ask first whether the service exists there. If it doesn't, the months stay behind.")),
    category("source", "Where it was bought", "Decides whether a first owner can be asked.", "Dell asks for a transfer after an auction, a marketplace or a dealer", ["first-owner", "second-owner"],
             option("private", "From a private person", "They can be asked on the spot.", "The simplest case."),
             option("auction", "At an auction", "The first owner may be unknown.", "Count the months left as worth nothing when you bid."),
             option("reseller", "From a used-computer dealer", "The dealer may have done the transfer.", "Ask before paying. If not, ask for the name and address.")),
    category("number", "How many at once", "One form, or one file.", "Up to 5,000 tags in a file", ["tag", "card-number"],
             option("single", "One laptop", "The web form.", "Four lines."),
             option("bulk", "A list of laptops", "One spreadsheet for all of them.", "It asks for the previous owner's name and country, and needs no street address of theirs.")),
]
