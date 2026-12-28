<script lang="ts">
	import { onMount } from 'svelte';
	import { api, ApiError, message } from '#lib/api.ts';
	import Japanese from '#lib/components/Japanese.svelte';
	import Notice from '#lib/components/Notice.svelte';
	import Partner from '#lib/components/drawings/Partner.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { hasLatinLetters, isSubmitEnter } from '#lib/text.ts';
	import type { Exercise, Graded, Piece } from '#lib/types.ts';

	/** Shows one exercise. For the next one, create it anew with {#key}. */
	let {
		point,
		mix,
		exercise,
		onnext
	}: { point: string; mix: boolean; exercise: Exercise; onnext: () => void } = $props();

	const TASK = { choose: 'Choose what fits.', order: 'Put the parts in order.', type: 'Type what is missing.' };
	const TONE = { neutral: 'Neutral', firm: 'Firm', new: 'Mark as new information' };
	const GAP = '＿';

	let typed = $state('');
	/** The parts in the order they were tapped, by their place in `options`. */
	let placed = $state<number[]>([]);
	let given = $state('');
	let graded = $state<Graded>();
	let busy = $state(false);
	let error = $state('');
	let hint = $state('');
	let input = $state<HTMLInputElement>();
	let next = $state<HTMLElement | null>(null);

	const plain = (text: Piece[]) => text.map((p) => p.text).join('');
	const gapAt = $derived(exercise.sentence.findIndex((p) => p.text.includes(GAP)));
	/** The sentence on both sides of the gap. */
	const sides = $derived.by(() => {
		if (gapAt < 0) return undefined;
		const [left, right] = exercise.sentence[gapAt].text.split(GAP);
		const piece = (text: string) => (text ? [{ text, reading: null }] : []);
		return {
			before: [...exercise.sentence.slice(0, gapAt), ...piece(left)],
			after: [...piece(right), ...exercise.sentence.slice(gapAt + 1)]
		};
	});

	onMount(() => input?.focus());
	$effect(() => next?.focus());

	async function send(answer: string) {
		if (busy || graded) return;
		busy = true;
		error = '';
		given = answer;
		try {
			graded = await api.post<Graded>(`/grammar/${point}/answers`, {
				exercise: exercise.id,
				word: exercise.word?.id ?? null,
				answer,
				turn: exercise.turn
			});
		} catch (e) {
			// Saved already: in another tab, or the first answer to it was lost on the way.
			if (e instanceof ApiError && e.status === 409) onnext();
			else error = message(e);
		} finally {
			busy = false;
		}
	}

	function place(i: number) {
		// A second tap can arrive before the part has disappeared.
		if (!placed.includes(i)) placed = [...placed, i];
	}

	function sendTyped() {
		const answer = typed.trim();
		if (!answer) hint = 'Type an answer first.';
		else if (hasLatinLetters(answer)) hint = 'This needs Japanese letters. Switch your keyboard to Japanese.';
		else send(answer);
	}
</script>

{#if mix}<div class="mb-4"><Partner style={exercise.style} /></div>{/if}
<p class="text-muted-foreground flex flex-wrap items-center gap-2 text-sm">
	{#if !mix}
		<span class="border-input text-foreground rounded-sm border px-1.5 py-0.5 text-xs font-medium">
			{exercise.style === 'polite' ? 'Polite' : 'Plain'}{exercise.tone ? ` · ${TONE[exercise.tone]}` : ''}
		</span>
	{/if}
	{TASK[exercise.kind]}
	{#if exercise.using}<span>Use <span class="text-foreground"><Japanese text={exercise.using} /></span>{exercise.note ? `, ${exercise.note}` : ''}.</span>{/if}
</p>

<h1 class="mt-4 text-xl font-medium">{exercise.english}</h1>

<div class="mt-4 min-h-14 text-2xl leading-14">
	{#if graded}
		<Japanese text={graded.solution} />
	{:else if sides}
		<Japanese text={sides.before} />{#if exercise.kind === 'type'}<input
				bind:this={input}
				bind:value={typed}
				oninput={() => (hint = '')}
				onkeydown={(e) => {
					if (!isSubmitEnter(e)) return;
					e.preventDefault();
					sendTyped();
				}}
				lang="ja"
				aria-label="What is missing"
				aria-describedby="hint"
				maxlength="100"
				autocomplete="off"
				autocapitalize="off"
				spellcheck="false"
				class="font-ja border-input focus-visible:border-ring mx-1 w-40 border-b-2 bg-transparent px-1 leading-10 outline-none"
			/>{:else}<span
				class={['border-input mx-1 inline-block h-8 border-b-2 align-baseline', plain(exercise.sentence) === GAP ? 'w-56' : 'w-16']}
			></span>{/if}<Japanese
			text={sides.after}
		/>
	{:else}
		<div class="border-input flex min-h-14 flex-wrap items-end gap-1.5 border-b-2 pb-1.5" role="group" aria-label="Your sentence">
			{#each placed as i (i)}
				<Button variant="ghost" class="h-auto px-2 py-1 text-xl" onclick={() => (placed = placed.filter((p) => p !== i))}>
					<Japanese text={exercise.options[i]} />
				</Button>
			{/each}
		</div>
	{/if}
</div>

{#if exercise.word && !exercise.word.known}
	<p class="text-muted-foreground mt-2 text-sm">
		New word: <span lang="ja" class="text-foreground">{exercise.word.id}</span>
		{#if exercise.word.reading !== exercise.word.id}<span lang="ja">{exercise.word.reading}</span>{/if}
		“{exercise.word.meaning}”
	</p>
{/if}

{#if !graded}
	{#if exercise.options.length}
		<div class="mt-6 flex flex-wrap gap-2" role="group" aria-label={exercise.kind === 'order' ? 'Parts' : 'Answers'}>
			{#each exercise.options as option, i (i)}
				<Button
					variant="outline"
					class={['h-auto min-w-14 px-4 py-2 text-xl pointer-coarse:py-2.5', placed.includes(i) && 'invisible']}
					onclick={() => (exercise.kind === 'order' ? place(i) : send(plain(option)))}
				>
					<Japanese text={option} />
				</Button>
			{/each}
		</div>
	{/if}
	{#if exercise.kind === 'order'}
		<Button
			class="mt-6"
			disabled={placed.length < exercise.options.length || busy}
			onclick={() => send(placed.map((i) => plain(exercise.options[i])).join(''))}
		>
			Check
		</Button>
	{:else if exercise.kind === 'type'}
		<Button class="mt-6" disabled={busy} onclick={sendTyped}>Check</Button>
	{/if}
	<p id="hint" class="text-seal mt-2 min-h-5 text-sm" aria-live="polite">{hint}</p>
{/if}

<div aria-live="polite">
	{#if graded}
		<div class={['mt-6 border-l-2 py-1 pl-3', graded.result === 'right' ? 'border-good' : 'border-seal']}>
			<p class={['font-medium', graded.result === 'right' ? 'text-good' : 'text-seal']}>
				{#if graded.result === 'right'}Right{:else if graded.result === 'wrong'}Not quite{:else if exercise.style === 'polite'}Right
					meaning, but plain. {mix ? 'With the staff, be polite.' : 'This asks for polite.'}{:else}Right meaning, but
					polite. {mix ? 'With a friend, plain sounds better.' : 'This asks for plain.'}{/if}
			</p>
			{#if graded.result !== 'right'}
				<p class="mt-1 text-sm">You answered <span lang="ja" class="font-ja text-base">{given}</span></p>
			{/if}
			<p class="mt-1 leading-7"><Japanese text={graded.why} mixed /></p>
		</div>
		<Button bind:ref={next} class="mt-6" onclick={onnext}>Continue</Button>
	{/if}
</div>
{#if error}<div class="mt-4"><Notice>{error}</Notice></div>{/if}
