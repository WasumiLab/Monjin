---
description: Rules for the Japanese teaching material. Loaded when content/ is touched.
paths: "content/**"
---
# Japanese content

- **The learner can't judge the Japanese.** Nothing is committed before `japanese-content-reviewer` marked every item `ok`. `wrong` is fixed and reviewed again, `unsure` is settled or removed.
- Every grammar point names two published references of different origin it was checked against.
- Explanations and sentences are our own wording. Never copy from a textbook, website or Anki deck.
- A point uses only grammar taught before it.
- **A lesson explains with scenes, and text is a line or two each.** Polite is spoken with staff, plain with the friend. In an exercise of the mix, only the picture tells the learner which style fits, so neither the task nor a full stop or question mark in `sentence` may give it away.
- **The explanation of a lesson covers grammar, never what a word means.** Meanings stand on the blocks only. Use the plain grammar term and short sentences that speak to the learner.
- **Texts say “you”, “your friend” and “staff”**, never he or she.
- An exercise accepts every correct answer, in kanji and in kana. Kana are accepted by themselves, other wordings are listed in `also`, with one exception: a wording the lesson leaves out on purpose. A comment at the exercise names it.
- **A word in `words.yaml` fits every sentence that asks for one of its groups.** Before adding a word or a group, read all sentences with it: `cd backend && uv run python -m app.content`. The reviewer gets that output too.
- **The id of a point or an exercise stays.** The learners' progress is stored under it. A new exercise in a part lets moss grow over the marks that were earned for it, so add several at once.
- **The word bank comes from general beginner vocabulary**, never from someone's deck.
