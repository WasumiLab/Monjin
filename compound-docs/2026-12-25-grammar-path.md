---
date: 2026-12-25
topic: The grammar path from zero, its order, lessons and exercises
status: in progress
---
# Grammar path

## Summary
Lessons that start without any grammar and prefer words the learner already knows from Anki.

## Decisions
- **The learner practises the polite style, and every example shows its plain form as a pair.** Plain first was the alternative: dictionary forms work as they stand in many decks, and children in Japan hear mostly plain speech at home. But a beginner first talks to strangers, and polite is safe with all of them. Practising both equally was the other alternative. It would double the exercises and the endings per lesson. Building plain negatives and past forms gets its own points at the end of the path. No study was found that compares the two orders directly.
- **Two published course outlines are the yardstick for the order:** Genki I (3rd edition) and the Japan Foundation's Irodori Starter. Both begin with です and teach ます before the plain style as a topic of its own.
- **The order of the points:** です and か, じゃないです, の and も, どこ, をください, い-adjectives, な-adjectives, 高くないです, 好き, ます with を, ません, に, で, あります and います, ました, the past of descriptions, たいです, て to join two actions, てください, てもいいですか, ています, plain negatives, plain past forms. Adjectives come before verbs, because they say more with です before any verb has to change. たいです comes earlier than in Genki: it is easy to build from ます and useful early.
- **Numbers, prices and time are a topic of their own, later.** They are more vocabulary than grammar. The counter that fits each word (1個, 1本, 1杯) is stored with the word bank then, not before: many words have several, and each pair has to be checked. Until then, the one exercise where a number would also be right asks for an answer without one.
- **A lesson is one screen with the rule, then exercises one at a time.** Letting the learner find the rule in examples first was the alternative. It needs an extra question for every point and works badly for points with many forms. One long page was the other: mistakes would only show at the end, and the rule in view invites copying.
- **The rule stays one tap away during the exercises, and a missed sentence comes back in the same lesson.**
- **Three kinds of exercise, from recognising to writing:** choose the right part, put the parts in order, type the missing part. A point uses only the kinds that suit it. Typing whole sentences was left out: too many correct answers would be marked wrong. Choosing the meaning fits better with reading texts, because it practises little grammar.
- **The words the learner knows in Anki are the core of every exercise.** They come first. Common words fill up only when a point needs more than the learner knows, and are shown with reading and meaning, because the exercise tests grammar.
- **A checked word bank for sentences, a dictionary for forms.** Anki says what a word means, not whether it is a verb or a food. In the word bank, common beginner words carry their type, and a sentence asks for a type. JMdict knows the word type of nearly every word, so any known verb or adjective can be practised in its forms, without a sentence. Filling sentences with any word of a deck was the alternative. It produces nonsense that nobody can check beforehand. Sentences written by Claude would use every known word, but nobody checks them against references. The Tatoeba collection still has many errors, as its editors say themselves, and its grammar isn't sorted by level.
- **The word bank comes from general beginner vocabulary, never from someone's deck.** The repository is public.
- **Exercises come back the way cards do in Anki,** with FSRS, the newer of Anki's two schedulers, from the `fsrs` package (MIT licence). A fixed list of breaks was the alternative. It would be a second, worse version of the same idea. Marking a point as done without repetition was the other: the points build on each other, so a forgotten one makes later ones hard.
- **A right answer counts as Good, a wrong one as Again.** Monjin checks the answer, so nobody has to rate themself. Anki's documentation says FSRS works well with these two alone.
- **One exercise is one card, and its words change.** A mistake brings back the same sentence. On later days the same exercise uses other words the learner knows by then. A card per grammar point was the alternative. It couldn't tell a weak particle from a weak verb form.
- **Every exercise says whether it asks for polite or plain.** The other style counts as a mistake, and the answer explains that only the style was wrong.
- **All points are open, and Monjin suggests the next one.**
- **An exercise stays in the lesson until it was right twice,** as a new card does with Anki's default steps. The progress bar counts right answers, not finished exercises: those would stay at zero for half of the lesson.
- **At least four words take turns in a sentence.** With fewer, it could be learned by heart. That is why common words can appear although the learner knows one or two that fit. Each exercise looks at its own last words first. Looking at all exercises together gave every one the same word each time when there were as many words as exercises.
- **A lesson has no state of its own.** What comes next follows from the cards, so a closed page loses nothing. The page sends back how often an exercise was answered, and the backend refuses a number that is no longer true. Otherwise a second click or a second tab would count an answer twice.
- **Every answer is kept, not only the card.** The cards can be computed anew when FSRS changes, or when a correct answer was missing in the material.
- **The teaching material is one YAML file per point, and one for the word bank.** Tables in the database were the alternative. Files can be reviewed and corrected like code. TOML would need no extra package, but nested lists of sentences are hard to read in it.
- **Tae Kim's Japanese Grammar Guide (2012 edition) is one of the references to check a point against.** It is licensed CC BY-NC-SA, so an adapted text would have to carry that licence too. Explanations and sentences stay our own. It teaches plain before polite, so its order isn't followed.

## Gotchas
- A wrong option can be right in another meaning: 水で飲みます is correct for taking a pill with water. Word order has the same trap: 店で魚を食べます and 魚を店で食べます are both correct.
- です is not simply the polite form of だ. A plain question can't end in だか, and among friends だ is often left out. A pair that only swaps the two teaches a wrong rule.
- じゃないです and じゃありません are both correct for "is not". An exercise has to accept both.
- The て-form needs its own point before てください. Its sound changes (飲んで) are the same as in the plain past (飲んだ).
- か in a plain question sounds blunt, and だ does work after a question word: どこだ is rough, but correct.
- In YAML's short form `{ … }`, a sentence ending in `?` breaks the file. Examples are written over several lines.
- Kana on a card can mean several words. ぼうし is a hat or "prevention", so only the kanji count there.
- JMdict is licensed CC BY-SA 4.0. Its licence statement also asks for a credit with links, and for a way to update the data regularly.


## Open
- When the dictionary for word types is added, and how it is updated.
