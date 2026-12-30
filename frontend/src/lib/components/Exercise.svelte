<script lang="ts" module>
	/** An exercise that was graded, with what the learner answered. */
	export interface Answered {
		exercise: Exercise;
		given: string;
		graded: Graded;
	}
</script>

<script lang="ts">
	import { onMount, tick } from 'svelte';
	import { api, ApiError, message } from '#lib/api.ts';
	import { indexAt, isNear, put, takeOut } from '#lib/arrange.ts';
	import Block from '#lib/components/Block.svelte';
	import Japanese from '#lib/components/Japanese.svelte';
	import Notice from '#lib/components/Notice.svelte';
	import Partner from '#lib/components/drawings/Partner.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { hasLatinLetters, isSubmitEnter } from '#lib/text.ts';
	import type { Exercise, Graded, Piece } from '#lib/types.ts';

	/**
	 * Shows one exercise. For the next one, create it anew with {#key}.
	 * With `answered`, it only shows what was answered then.
	 */
	let {
		point,
		mix,
		exercise,
		answered,
		onanswer,
		onnext
	}: {
		point: string;
		mix: boolean;
		exercise: Exercise;
		answered?: Answered;
		onanswer?: (answered: Answered) => void;
		onnext?: () => void;
	} = $props();

	const TASK = { choose: 'Put what fits into the gap.', order: 'Put the parts in order.', type: 'Type what is missing.' };
	const TONE = { neutral: 'Neutral', firm: 'Firm', new: 'Mark as new information' };
	const GAP = '＿';
	/**
	 * The look of a block in the gap or the sentence. All blocks also lie under it, invisible, and keep it large
	 * enough: nothing moves when a block is placed, and the gap doesn't show how long the answer is.
	 */
	const PLACED = 'px-3 py-1';

	let typed = $state('');
	/** The blocks in the gap or in the sentence, by their place in `options`. */
	let placed = $state<number[]>([]);
	let dragging = $state<number>();
	/** Where the dragged block would land. Empty while it is somewhere else. */
	let over = $state<number>();
	let own = $state<Answered>();
	let busy = $state(false);
	let error = $state('');
	let hint = $state('');
	let input = $state<HTMLInputElement>();
	let next = $state<HTMLElement | null>(null);
	/** The gap, or the line for the whole sentence. */
	let target = $state<HTMLElement>();
	let tray = $state<HTMLElement>();
	let check = $state<HTMLElement | null>(null);

	const shown = $derived(answered ?? own);
	const graded = $derived(shown?.graded);
	/** One block fills the gap. */
	const single = $derived(exercise.kind === 'choose');
	const complete = $derived(placed.length === (single ? 1 : exercise.options.length));
	/** The blocks that stay where they are while one is dragged. */
	const resting = $derived(placed.filter((i) => i !== dragging));

	const plain = (text: Piece[]) => text.map((p) => p.text).join('');
	const gapAt = $derived(exercise.sentence.findIndex((p) => p.text.includes(GAP)));
	/** The sentence on both sides of the gap. */
	const sides = $derived.by(() => {
		if (gapAt < 0) return undefined;
		const [left, right] = exercise.sentence[gapAt].text.split(GAP);
		const stop = /^[、。？！]*/.exec(right)![0];
		const piece = (text: string) => (text ? [{ text, reading: null }] : []);
		return {
			before: [...exercise.sentence.slice(0, gapAt), ...piece(left)],
			/** Stays on the line of the gap. */
			stop,
			after: [...piece(right.slice(stop.length)), ...exercise.sentence.slice(gapAt + 1)]
		};
	});

	onMount(() => input?.focus());
	$effect(() => next?.focus());

	async function send(answer: string) {
		if (busy || graded) return;
		busy = true;
		error = '';
		try {
			const graded = await api.post<Graded>(`/grammar/${point}/answers`, {
				exercise: exercise.id,
				word: exercise.word?.id ?? null,
				answer,
				turn: exercise.turn
			});
			own = { exercise, given: answer, graded };
			onanswer?.(own);
		} catch (e) {
			// Saved already: in another tab, or the first answer to it was lost on the way.
			if (e instanceof ApiError && e.status === 409) onnext?.();
			else error = message(e);
		} finally {
			busy = false;
		}
	}

	function move(block: number, x: number, y: number) {
		dragging = block;
		if (!target || !isNear(target.getBoundingClientRect(), x, y)) over = undefined;
		else {
			const others = resting.map((i) => target!.querySelector(`[data-block="${i}"]`)!.getBoundingClientRect());
			over = single ? 0 : indexAt(others, x, y);
		}
	}

	function drop(block: number) {
		placed = over === undefined ? takeOut(placed, block) : put(placed, block, over, single);
		letGo();
	}

	function letGo() {
		dragging = over = undefined;
	}

	async function tap(block: number, keyboard: boolean) {
		const out = placed.includes(block);
		placed = out ? takeOut(placed, block) : put(placed, block, placed.length, single);
		if (!keyboard) return;
		// The block under the focus has moved away.
		await tick();
		if (out) tray?.querySelector<HTMLElement>(`[data-block="${block}"]`)?.focus();
		else if (complete) check?.focus();
		else tray?.querySelector<HTMLElement>('button:enabled')?.focus();
	}

	function sendTyped() {
		const answer = typed.trim();
		if (!answer) hint = 'Type an answer first.';
		else if (hasLatinLetters(answer)) hint = 'This needs Japanese letters. Switch your keyboard to Japanese.';
		else send(answer);
	}
</script>

{#snippet block(i: number, away: boolean, look: string)}
	<Block
		id={i}
		text={exercise.options[i]}
		{away}
		disabled={busy}
		ontap={(keyboard) => tap(i, keyboard)}
		onmove={(x, y) => move(i, x, y)}
		ondrop={() => drop(i)}
		oncancel={letGo}
		class={look}
	/>
{/snippet}

{#snippet marker()}
	<!-- Takes back the space it adds, so that the blocks stay where they are. Above the dragged block, which would hide it. -->
	<span class="bg-primary relative z-30 -mx-1 w-0.5 self-stretch rounded-full"></span>
{/snippet}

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
		<Japanese text={sides.before} /><span class="whitespace-nowrap">{#if exercise.kind === 'type'}<input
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
			/>{:else}<span class="mx-1 inline-grid align-middle">
				{#each exercise.options.keys() as i (i)}
					<span class="flex justify-center [grid-area:1/1]">{@render block(i, true, PLACED)}</span>
				{/each}
				<span
					bind:this={target}
					role="group"
					aria-label="Your answer"
					class={[
						'flex min-h-12 items-center justify-center rounded-t-md border-b-2 transition-colors [grid-area:1/1]',
						over === undefined ? 'border-input bg-muted/60' : 'border-primary bg-accent'
					]}
				>
					{#each placed as i (i)}{@render block(i, false, PLACED)}{/each}
				</span>
			</span>{/if}<Japanese text={[{ text: sides.stop, reading: null }]} /></span><Japanese
			text={sides.after}
		/>
	{:else}
		<div class="grid">
			<div class="flex flex-wrap gap-1.5 border-b-2 border-transparent p-1.5 [grid-area:1/1]">
				{#each exercise.options.keys() as i (i)}{@render block(i, true, PLACED)}{/each}
			</div>
			<div
				bind:this={target}
				class={[
					'flex min-h-14 flex-wrap content-start gap-1.5 rounded-t-md border-b-2 p-1.5 transition-colors [grid-area:1/1]',
					over === undefined ? 'border-input bg-muted/60' : 'border-primary bg-accent'
				]}
				role="group"
				aria-label="Your sentence"
			>
				{#each placed as i (i)}
					{#if over !== undefined && resting[over] === i}{@render marker()}{/if}
					{@render block(i, false, PLACED)}
				{/each}
				{#if over === resting.length}{@render marker()}{/if}
			</div>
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
		<div bind:this={tray} class="mt-6 flex flex-wrap gap-2" role="group" aria-label={single ? 'Answers' : 'Parts'}>
			{#each exercise.options.keys() as i (i)}{@render block(i, placed.includes(i), '')}{/each}
		</div>
		<Button
			bind:ref={check}
			class="mt-6"
			disabled={!complete || busy}
			onclick={() => send(placed.map((i) => plain(exercise.options[i])).join(''))}
		>
			Check
		</Button>
	{:else}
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
				<p class="mt-1 text-sm">You answered <span lang="ja" class="font-ja text-base">{shown?.given}</span></p>
			{/if}
			<p class="mt-1 leading-7"><Japanese text={graded.why} mixed /></p>
		</div>
		{#if !answered}<Button bind:ref={next} class="mt-6" onclick={onnext}>Continue</Button>{/if}
	{/if}
</div>
{#if error}<div class="mt-4"><Notice>{error}</Notice></div>{/if}
