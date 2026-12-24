/** The questionnaire. */

import type { ProfileIn } from './types.ts';

type Key = keyof ProfileIn;

interface QuestionFor<K extends Key> {
	key: K;
	title: string;
	hint?: string;
	/** The name of the answer on the profile page. */
	label: string;
	options: { value: `${ProfileIn[K]}`; label: string; detail?: string }[];
}

/** One type per question, so a value that does not belong to its question fails the type check. */
export type Question = { [K in Key]: QuestionFor<K> }[Key];

const kana: QuestionFor<'hiragana'>['options'] & QuestionFor<'katakana'>['options'] = [
	{ value: 'none', label: 'None yet' },
	{ value: 'some', label: 'Some characters' },
	{ value: 'most', label: 'Most, with a few gaps' },
	{ value: 'all', label: 'All of them' }
];

export const QUESTIONS: Question[] = [
	{
		key: 'hiragana',
		label: 'Hiragana',
		title: 'How much hiragana can you read?',
		hint: 'The rounded script: あ, き, の',
		options: kana
	},
	{
		key: 'katakana',
		label: 'Katakana',
		title: 'How much katakana can you read?',
		hint: 'The angular script, mostly for foreign words: ア, キ, ノ',
		options: kana
	},
	{
		key: 'kanji',
		label: 'Kanji',
		title: 'How many kanji do you recognise?',
		hint: 'Knowing one inside a word you learned counts.',
		options: [
			{ value: 'none', label: 'None or almost none' },
			{ value: 'some', label: 'Up to about 100' },
			{ value: 'hundreds', label: 'A few hundred' },
			{ value: 'many', label: '1,000 or more' }
		]
	},
	{
		key: 'grammar',
		label: 'Grammar',
		title: 'How much grammar do you know?',
		options: [
			{ value: 'none', label: 'None', detail: 'You start at the first lesson.' },
			{ value: 'basics', label: 'A few basics', detail: 'は, です, simple questions' },
			{ value: 'n5', label: 'Beginner level', detail: 'Verb forms, particles, adjectives (JLPT N5)' },
			{ value: 'n4', label: 'Beyond that', detail: 'Longer sentences, plain forms (JLPT N4 and up)' }
		]
	},
	{
		key: 'goal',
		label: 'Goal',
		title: 'What do you want to do with Japanese first?',
		options: [
			{ value: 'talk', label: 'Chat and talk with people' },
			{ value: 'travel', label: 'Travel in Japan' },
			{ value: 'read', label: 'Read' },
			{ value: 'media', label: 'Follow anime, series or games' },
			{ value: 'exam', label: 'Pass an exam' }
		]
	},
	{
		key: 'minutes_per_day',
		label: 'Time per day',
		title: 'How much time do you have per day, next to Anki?',
		options: [
			{ value: '10', label: '10 minutes' },
			{ value: '20', label: '20 minutes' },
			{ value: '30', label: '30 minutes' },
			{ value: '60', label: 'An hour' }
		]
	},
	{
		key: 'furigana',
		label: 'Furigana',
		title: 'When should kanji show their reading?',
		hint: 'Furigana are the small kana above a kanji. You can change this at any time.',
		options: [
			{ value: 'all', label: 'Always' },
			{ value: 'unknown', label: 'Only on words I don’t know yet' },
			{ value: 'off', label: 'Never' }
		]
	}
];

export function answerLabel(question: Question, value: string | number): string {
	return question.options.find((o) => o.value === String(value))?.label ?? String(value);
}
