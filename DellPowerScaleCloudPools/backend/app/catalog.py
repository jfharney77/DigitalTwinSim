"""What there is to choose around CloudPools, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("target", "Where the files go", "The rented or second place.", "Every slip depends on this account", ["cloud", "account"],
             option("public-cloud", "A public cloud", "Amazon, Microsoft, Google or Alibaba.", "Cheap to keep and charged by the provider when files come down. The contract may sit in another department."),
             option("own-objects", "A second system of one's own", "Dell's object storage, for example.", "Nobody outside can end the account. The machines have to be bought and looked after.")),
    category("rule", "Which files leave", "The archive rule.", "Files under 32 KB should stay", ["rule"],
             option("one-year", "Not opened for a year", "Few waits, and still a lot of room.", "The rule in this twin."),
             option("three-months", "Not opened for three months", "Frees more room.", "More people will wait for a file, and more has to come down again.")),
    category("return", "How files come back", "Borrowed or for good.", "Recall needs the command line and free room at home", ["cache", "recall"],
             option("just-open", "Open the file", "It is fetched and kept for a day.", "Nothing to set up. It stays a file in the cloud."),
             option("recall-it", "Recall it", "The whole file comes home for good.", "For work that starts again.")),
    category("backup", "A copy that holds the content", "The slips are no backup.", "An ordinary copy command can't save an archived file", ["slip"],
             option("slips-only", "Back up the slips alone", "Small and quick.", "Helps if a slip is deleted. Useless if the account is."),
             option("slips-and-content", "Back up slips and content", "The only copy that survives the loss of the account.", "Everything has to be read from the cloud once.")),
    category("contract", "Who looks after the account", "A name on the contract.", "Dell warns against deleting an account that files still use", ["account"],
             option("named-owner", "The storage team owns it", "Whoever ends it knows what hangs on it.", "Costs an entry in a list and a look once a year."),
             option("shared-owner", "It sits with everybody's contracts", "One bill for all.", "This is how it gets tidied away.")),
    category("licences", "Licences", "Needed on every node of the cluster.", "Both of them are required", ["cluster"],
             option("both-licences", "SmartPools and CloudPools", "Needed before the first file leaves.", "Set their price against the room they free."),
             option("no-licence", "Neither", "Buy more disks and keep everything at home.", "The better choice for many small files.")),
]
