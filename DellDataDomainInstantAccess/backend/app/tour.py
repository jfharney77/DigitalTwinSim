"""Instant Access's tour: up to the machines that run out of the vault, and on to the day the time is up."""

from __future__ import annotations

from twinkit.oneidea import beat, build_tour, question

from .anatomy import ANATOMY
from .engine import simulate
from .leveling import L

SIGNATURE_STEP_ID = "running-from-the-vault"

TOUR_RESPONSE = build_tour(
    L, ANATOMY, simulate(),
    intro=L(novice="A walk through one very bad week, in which a backup becomes a place to live.",
            standard="Seven stops from the death of a storage system to the day the guests have to be out.", expert="Instant Access, from outage to expiry."),
    beats=[
        beat("eighty-at-home", "Eighty machines at home", "Computers made of files", ["storage", "hosts"], dict(
            novice="Each square on the left is a computer that exists only as files. Eighty of them run a whole company. The large servers in the middle do the running, and the storage on the left holds the files.",
            standard="Eighty virtual machines, one square each. The hosts in the middle run them, and their files lie on the storage at the left.", expert="80 VMs on one array."), ms=20_000),
        beat("the-vault", "A copy in the vault", "A copy of each, every night", ["backups", "vault"], dict(
            novice="The large box on the right is a Data Domain. Every night it receives a copy of all eighty. It is good at keeping things. Nobody has ever worked in there.",
            standard="The backup store on the right gets a copy of every machine each night. It is built to keep them small and safe.", expert="Nightly images on DD."), whole=True, ms=20_000),
        beat("all-dark", "The storage dies", "The storage dies", ["storage", "down"], dict(
            novice="The storage is dead, and eighty orange squares are eighty computers that nobody can use. New storage comes tomorrow. The copies are safe in the box on the right.",
            standard="All 80 machines are down. The backups are intact, and replacement storage arrives tomorrow.", expert="80 down. Array ETA: day 2."), whole=True, ms=24_000,
             question=question(L, dict(novice="Before the first 64 machines can run again, what has to be copied back out of the vault?",
                                       standard="What has to be copied back before the first 64 machines can run?", expert="Bytes restored before the first 64 VMs boot?"),
                               [(dict(novice="All of their files", standard="All their data", expert="Full images"), False),
                                (dict(novice="Only what each needs to start up", standard="Their system files", expert="Boot volumes"), False),
                                (dict(novice="Nothing at all", standard="Nothing", expert="None"), True)],
                               dict(novice="The servers can read the files where they lie, in the vault. To a server it is one more disk.",
                                    standard="The hosts use the store as if it were a disk, so the machines start where their backups lie.", expert="The backup is mounted as a datastore."))),
        beat(SIGNATURE_STEP_ID, "Running out of the vault", "64 start straight from the backup", ["places", "hosts", "calendar", "backups"], dict(
            novice="Sixty-four squares light up inside the vault. These computers are running, and their files have never left it. People log in while the dead storage is still being unscrewed. Now look at what "
                   "else has changed. The vault is full, sixteen are waiting, and a calendar with seven squares has begun to count. The copy that was meant for safety is now what the company lives on.",
            standard="64 machines run directly from their backups, and not a byte has been copied back. The limits show at the same moment: 16 have no place, and seven days have begun to count. Safety copy and "
                     "working copy are now the same thing.",
            expert="64 IA sessions, zero restored. Cap reached, retention clock running, backup now primary."), whole=True, ms=36_000),
        beat("moving-out", "Moving out while running", "The first 20 move out", ["storage", "hosts", "places"], dict(
            novice="The new storage stands on the left. Machines move there one by one and don't even pause. Each one that leaves gives its place to one that was waiting. Now all eighty are running.",
            standard="Twenty machines move to the new storage without stopping, and the 16 that were waiting take their places. All 80 run.", expert="svMotion out, backfill in. 80 of 80."), whole=True, ms=24_000),
        beat("five-forgotten", "Five that nobody misses", "Five are left, and nobody owns them", ["places", "calendar"], dict(
            novice="Two days later five yellow squares are left. They work perfectly. That is the trouble, because nothing reminds anyone that they are still guests.",
            standard="Five test machines still run out of the backup. They work, so nobody has a reason to look.", expert="5 orphaned sessions, no symptom."), whole=True, ms=20_000),
        beat("time-is-up", "The room was booked for a week", "The seven days are over", ["calendar", "down", "manager"], dict(
            novice="The calendar has run out, and the five are gone with a week of their work. That ending is our assumption, since Dell gives the seven days and doesn't describe what follows. Don't find out. Move "
                   "the guests or extend their stay, and stop only when the list is empty.",
            standard="The seven days are over and the five machines are down. Dell documents the period and not what happens at its end, so this end is assumed. The rescue is finished only when no machine is left "
                     "in the store. Try your own week under the map on the first page.",
            expert="Expiry modeled as loss; Dell's docs give the default only. Done means zero sessions."), whole=True, ms=30_000),
    ],
)
