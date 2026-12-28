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
- **A lesson explains with pictures: one scene per step, the sentence as coloured blocks, a line or two of text.** The first version explained in paragraphs. They were hard to follow for someone without any grammar.
- **The scenes are our own drawings of animals, put together from reusable parts: you are a fox, your friend a tanuki, the staff a cat.** Animals are neutral, and the same three stay recognisable through the trip. Texts say "you", "your friend" and "staff", never he or she. People were the first idea, figures without faces the second: those show no feeling and differ only by colour. Ready-made illustrations need a licence check each, and generated images don't keep a character the same.
- **Every lesson has a polite part, a plain part, and a mix that opens after both.** Each has its own exercises. This replaces "practises the polite style, plain only as a pair" above.
- **The mark for a finished part is a hanamaru (花丸), the flower circle teachers in Japan draw on good schoolwork.** It grows with the kinds of exercise: short spiral, full spiral, petals. A 済 stamp was one alternative: it says "finished", not "well done", and can't grow. A cherry blossom was the other: it is known for falling, and the marks stay. The hanamaru is red, so the rule that keeps red for the logo, mistakes and warnings needs an exception.
- **Only marks and progress that stay.** No streaks and no daily goals.
- **Every chapter ends in a conversation that earns a station stamp (駅スタンプ), as travellers in Japan collect them, and the stamps fill a book.** The conversation opens once all polite parts of the chapter are done, so nobody has to learn plain to go on.
- **With every hanamaru of the chapter, golden petals open around the stamp.** A second stamp was one alternative: it needs twice the space and can't be read when small. The same stamp in gold was the other: only its colour would tell it apart.
- **When a finished part gets new exercises, its mark stays, but moss and ferns grow over it and it fades until they are done.** Then it looks normal again. The overgrown mark must never look better than the clean one, or leaving exercises open would seem worth it. That ruled out a golden seam after a repair, leaves around the rim, which look like a laurel wreath, and a forest that glows. A crack was hard to read next to the spiral.
- **No milestones such as a number of right answers for now.** They reward the amount, not what someone can say. Every answer is kept, so they can be added later and count what was done before.
- **The path is a trip through Japan, for travelling and talking to people.** Every chapter is a situation and ends in a conversation that uses only what was taught so far. Polite is for strangers on the way, plain for a friend who travels along. A list ordered by grammar alone, as above, was tried first: nothing in it showed what a lesson is good for.
- **Chapters are planned and built one at a time.** Which lessons belong to a chapter is settled when its turn comes, so the order of the points above holds only until then.
- **The first chapter is one scene: thirsty after landing, in the airport shop with a friend.** Its lessons are the next things to say there: これは何ですか, お茶じゃないです, いくらですか, これをください, 駅はどこですか. "This is water" and "That is not water" as lessons of their own were dropped: nobody says them after landing. の and も wait for the chapter about meeting people.
- **The word bank follows general beginner vocabulary, which is more than things.** Prices, time and verbs therefore come early in the path. More nouns alone was the alternative, and would have left the other words unused for a long time.
- **The explanation builds the sentence up in steps, and every step adds one thing:** how a sentence is built and why は is there, か, and only then 何. Showing the finished question first, as a dialog between learner and staff, was tried. It never said how a sentence works.
- **A lesson explains grammar, no vocabulary.** これ, それ and あれ were a step at first, then a box of their own. But all three work the same way in a sentence, so there is no grammar in choosing between them. The blocks and the English sentence say what a word means.
- **The block colours stand for the word type, and a legend names them:** topic, particle, noun, verb. An object gets its own colour with the first を. Colours for "information" and "ending" were tried. The names said little, and か had the colour of です although it is a particle.
- **The texts use the words of a textbook and speak to "you", in short sentences.** Paraphrases such as "stands in its place" were harder to follow than the plain term.
- **The pictures of a lesson hold single sentences, no dialog.** The conversation belongs to the end of the chapter, where it earns the stamp. Each picture is about another thing, because asking for something that was just answered makes no sense.
- **An exercise names the tone, and the learner picks the ending:** neutral without one, firm with だ, new information with だよ. "Use よ" as a hint was tried. It showed whether someone can copy, not whether they understood. よ without だ is correct Japanese too, but the lesson teaches three endings and no more. So it doesn't count as right. Accepting it with a remark was tried, and explained more than it helped. In the mix a tone would give the style away, so every right ending counts there.
- **The plain statement is taught with だよ, not with だ alone.** お茶だよ is what a friend answers. The blocks show だ and よ apart, because one is the verb and the other a particle. だ alone sounds firm.
- **Mix exercises let the learner choose a whole sentence, or type the end of one.** Their sentence has no full stop and no question mark, because either could give the style away.
- **A mark is stored with the exercises it was earned for.** What is missing in that list came later, so the moss can draw back step by step. Working it out from the dates of the answers was the alternative. It would read a learner's whole history for every list of lessons.
- **Whoever finished a lesson before there were marks gets its polite mark in the migration.** Without it, a finished lesson that gets new exercises would look as if it had never been done.
- **A picture keeps its height and is cut at the sides on a narrow screen.** Scaling it down made the text in the speech bubbles unreadable on a phone.
- **Lessons without pictures still show their rule and examples, and have only a polite part.** They get pictures one after the other. Hiding them until then was the alternative.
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
- Where rules of pronunciation are explained: 何 as なん before d, t and n and before counting words, otherwise なに, は as "wa", を as "o", and sound changes in numbers such as 三百. They are neither grammar nor vocabulary, and the same few rules come back in many lessons.
- When the dictionary for word types is added, and how it is updated.
