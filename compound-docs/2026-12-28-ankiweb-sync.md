---
date: 2026-12-28
topic: One click that syncs Anki with AnkiWeb and then reads the words
status: in progress
---
# Syncing Anki with AnkiWeb first

## Summary
Someone who reviews on a phone had to press Sync in Anki and then in Monjin. The Sync button in Monjin can now do both.

## Decisions
- **Monjin starts Anki's own sync, and still never edits a card.** Until now it only read from Anki. The sync does change the collection, but with what the learner did on another device, and with the same sync as the button in Anki.
- **A setting, switched off at first.** Always syncing was the alternative. It needs no setting, but every sync would take longer, and people without AnkiWeb would see a note each time.
- **The setting stays in the browser, like the port.** Which Anki is signed in to AnkiWeb belongs to the computer, not to the account.
- **If the sync with AnkiWeb doesn't finish, the words are read anyway,** and the page says why it didn't. The words on this computer are still worth having. This also covers a failed sync of images, after which the reviews have already arrived.
- **Nothing is read while Anki still syncs or has to know which side counts.** Anki asks when one whole collection has to replace the other. Until that is decided, its cards may be the wrong ones.

## Gotchas
- When one collection has to replace the other, AnkiConnect asks with a short question of its own, behind the browser: Upload, Download or Cancel. Anki's own explanation doesn't appear. The wrong answer loses reviews for good, so the page explains the choice when a sync takes long.
- Older versions of AnkiConnect don't ask. They refuse with "Sync status", or answer at once while Anki still syncs (23.10). In that case Monjin reads the old values.
- After a normal sync, Anki's window still shows the old state. Answering a card there that was already answered on the phone gives an error, but loses no review.
- AnkiConnect has no codes for a failed sync, only texts, and Monjin tells the cases apart by their words. A text it doesn't know is shown as it is.
- AnkiConnect refuses to sync while Anki's Browse or Add window is open, not only while a card is edited.
- After a page has given up waiting, the sync goes on in Anki. A second one is refused until the first has ended.
- AnkiConnect answers only when images and sounds are synced too. That can take minutes the first time.
