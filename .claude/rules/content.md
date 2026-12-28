---
description: Rules for the Japanese teaching material. Loaded when content/ is touched.
paths: "content/**"
---
# Japanese content

- **The learner can't judge the Japanese.** Nothing is committed before `japanese-content-reviewer` marked every item `ok`. `wrong` is fixed and reviewed again, `unsure` is settled or removed.
- Every grammar point names two published references of different origin it was checked against.
- Explanations and sentences are our own wording. Never copy from a textbook, website or Anki deck.
- A point uses only grammar taught before it.
- An exercise accepts every correct answer, in kanji and in kana. Kana are accepted by themselves, other wordings are listed in `also`.
- **A word in `words.yaml` fits every sentence that asks for one of its groups.** Before adding a word or a group, read all sentences with it: `cd backend && uv run python -m app.content`. The reviewer gets that output too.
- **The id of a point or an exercise stays.** The learners' progress is stored under it.
- **The word bank comes from general beginner vocabulary**, never from someone's deck.
