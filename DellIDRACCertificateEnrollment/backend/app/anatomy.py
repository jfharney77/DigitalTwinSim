"""A field of servers, the office that issues their certificates, and the person who used to do it."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS, SERVERS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("servers", "fleet", "1,000 servers, five to a cell", (2, 2, 54, 38), dict(
        novice="Each cell stands for five servers and shows how their certificates are. Green is good. Yellow should have been renewed by now and is still valid. Orange has run out, and whoever opens it sees a warning.",
        standard="One cell for five servers. Green: a good certificate. Yellow: overdue and still valid. Orange: run out.",
        expert="Fleet certificate state: valid, in the renewal margin, expired."), grid=[25, 8]),
    _r("office", "issuer", "The office that issues them", (72, 2, 26, 10), dict(
        novice="A computer in the company that makes the certificates, like a passport office. Everybody trusts what it signs. It is one computer, and it can stop like any other.",
        standard="The issuing office, called a certificate authority, with the service that takes the servers' requests. It is a server itself and can fail.",
        expert="CA with a SCEP front end such as NDES.")),
    _r("status", "sign", "What the iDRACs show", (72, 16, 26, 10), dict(
        novice="On the page of each iDRAC stands a word: Enrolled if all is well, Error if the office didn't answer. It stands there, and it waits for somebody to read it.",
        standard="The enrollment status on every iDRAC: None, Enrolling, Enrolled or Error. Whether it also sends an alarm was not found on the pages read.",
        expert="Certificate enrollment status per iDRAC.")),
    _r("alarm", "watch", "Somebody looks at it", (72, 30, 26, 9), dict(
        novice="Not a part of the function. Somebody has to set it up: a program or a person that looks at all the signs every morning.",
        standard="Not a part of the function. A daily check of the status on all servers, which the company has to set up for itself.",
        expert="External monitoring of enrollment status and CA health.")),
    _r("person", "people", "The person who did it by hand", (72, 43, 26, 11), dict(
        novice="Somebody who used to go from server to server. Now there is nothing left to do. That was the aim, and it also means that nobody sees the servers' pages any more.",
        standard="The administrator. By hand it was 30 hours for each round. With the function it is none, and nobody looks in any more either.",
        expert="Administrator, previously 1:48 per node and round.")),
    _r("life", "calendar", "A certificate lasts", (2, 44, 25, 10), dict(
        novice="How many days a certificate is good for. The shorter it is, the less harm a stolen one can do, and the more often it has to be renewed.",
        standard="The life of a certificate. Shorter lives limit the harm of a stolen one and multiply the rounds.",
        expert="Validity period.")),
    _r("closed", "calendar", "The office has been closed for", (31, 44, 25, 10), dict(
        novice="A count, not a part. For the first 14 days nothing seems to happen. The bar is full at 47 days, when every certificate has run out.",
        standard="Drawn here, not a part: days since the office last answered. The bar is full at 47, when all certificates have run out.",
        expert="Outage length, full scale 47 days."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="idrac-certificate-enrollment", name="iDRAC Automatic Certificate Enrollment", tagline="Servers that renew their own certificates",
    height=56, left_caption="The servers", right_caption="Who renews, and who looks",
    kind_labels={"fleet": "servers", "issuer": "the issuing office", "sign": "a status on a page", "watch": "a check the company adds", "people": "people", "calendar": "days, not parts"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Every Dell server has a small computer inside for looking after it, the iDRAC. It proves who it is with a certificate, and that runs out on a certain day. Renewing it by hand takes two minutes, which is a week of work for a "
               "thousand servers. With this function each server asks for its own new certificate in good time, and nobody has to think of it. Just that is the danger. If the office that issues them stops one day, nobody thinks of that "
               "either, until the first certificates run out some weeks later.",
        plain="Dell servers can renew their own certificates, which saves a lot of dull work. But if the office that issues them stops answering and nobody looks, the certificates run out one after the other.",
        standard="Automatic Certificate Enrollment is a function of the iDRAC, the management computer in Dell's servers. It watches the end date of its own certificate and asks the company's issuing office for a new one. For 1,000 servers and "
                 "certificates of 47 days that replaces 240 hours of work a year. What it needs is an office that answers, and somebody who looks when it doesn't.",
        technical="The iDRAC acts as a SCEP client, from iDRAC9 4.00.00.00 with the Datacenter license, enrolls with a CA and renews before expiry. A renewal restarts the iDRAC web server. With the CA unreachable the status is Error, and "
                  "certificates start to expire once the outage exceeds the renewal margin.",
        expert="SCEP auto-enrollment for iDRAC TLS. Removes the labor and the observer. Monitor CA reachability within the renewal margin."),
    stats=[Stat(label="By hand", value="1 min 48 s for each server"), Stat(label="Setup", value="15 min once, and 1 min 15 s for each server"), Stat(label="Needs", value="iDRAC9 4.00.00.00, Datacenter license"),
           Stat(label="Asks", value="an office that speaks SCEP"), Stat(label="At each renewal", value="the iDRAC's web server restarts"), Stat(label="In this story", value=f"{SERVERS:,} servers, 47 days")],
)
