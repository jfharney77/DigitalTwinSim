"""What there is to choose when laptops are rented, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("own-or-rent", "Buy or rent", "The choice this twin is about.", "Renting needs somebody who sends the machines back", ["your-desk", "workshop", "rent"],
             option("rent", "Rent and return", "A price each month, and a second owner afterwards.", "Nothing belongs to you at the end."),
             option("buy", "Buy and keep", "Paid once.", "Cheaper for whoever uses a computer for a very long time. Getting rid of it is your work.")),
    category("term", "Length of the contract", "One to five years.", "The longer, the less is left for the next owner", ["rented"],
             option("three-years", "Three years", "The usual choice, and the one drawn here.", "Three good years are left for somebody else."),
             option("five-years", "Five years", "The lowest price each month, as a rule.", "Slow laptops at the end, and a second owner is harder to find.")),
    category("numbers", "More or fewer laptops", "People come and go.", "What may go back early is settled at signing", ["your-desk", "workshop"],
             option("share-agreed", "An agreed share may go back early", "Possible after half the time.", "Not offered in every country. Ask for the figure before signing."),
             option("fixed-number", "A fixed number", "Every laptop stays to the end.", "Whoever shrinks goes on paying for empty desks.")),
    category("help", "Help and repair", "Part of the monthly price.", "Which level is up to you", ["your-desk"],
             option("full-support", "Dell looks after them", "Setting up, help by phone, repair on the spot.", "For companies with nobody for laptops."),
             option("basic-support", "Your own people do", "Only the machine and its repair.", "Lower price. Your own help desk stays as it is.")),
    category("return", "Sending back", "At the end, all of them.", "The return has to be announced, and the rent runs until arrival", ["cupboard", "rent"],
             option("with-list", "With a list of who has what", "Kept from the first day.", "The cheapest insurance against forgotten laptops."),
             option("renew-some", "Renew for some", "A few stay longer on purpose.", "Better than paying month by month because nobody decided.")),
    category("wiping", "Deleting the data", "Before the laptop leaves.", "Dell's return terms ask the customer to do it", ["workshop"],
             option("wipe-first", "Delete it yourself first", "Nothing leaves the house.", "Can be done from afar if the laptop still answers."),
             option("wipe-with-proof", "Ordered with a certificate", "The workshop deletes and confirms.", "For companies that must be able to prove it.")),
]
