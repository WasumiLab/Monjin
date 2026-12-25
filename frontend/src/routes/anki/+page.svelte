<script lang="ts">
	import { onMount } from 'svelte';
	import { mayUseAnki } from '#lib/account.svelte.ts';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import SyncButton from '#lib/components/SyncButton.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { Label } from '#lib/components/ui/label/index.ts';
	import { NativeSelect, NativeSelectOption } from '#lib/components/ui/native-select/index.ts';
	import { count } from '#lib/text.ts';
	import type { AnkiStatus, Mapping, MappingIn, NoteType } from '#lib/types.ts';

	let status = $state<AnkiStatus>();
	let mappings = $state<Mapping[]>([]);
	let decks = $state<string[]>([]);
	let deck = $state('');
	let types = $state<NoteType[]>();
	let typeName = $state('');
	let fields = $state({ word: '', reading: '', meaning: '' });
	let adding = $state(false);
	let busy = $state(false);
	let syncing = $state(false);
	let error = $state('');

	const type = $derived(types?.find((t) => t.name === typeName));
	const port = $derived(status ? new URL(status.url).port : '');

	const slots = [
		{ key: 'word', label: 'Word', hint: 'as written in Japanese' },
		{ key: 'reading', label: 'Reading', hint: 'in kana, if your cards have it' },
		{ key: 'meaning', label: 'Meaning', hint: 'the translation' }
	] as const;

	async function run(work: () => Promise<void>) {
		busy = true;
		error = '';
		try {
			await work();
		} catch (e) {
			error = message(e);
		} finally {
			busy = false;
		}
	}

	const connect = () =>
		run(async () => {
			// Our own list first: it must show even when Anki takes its time.
			mappings = await api.get<Mapping[]>('/anki/mappings');
			adding = !mappings.length;
			if (!mayUseAnki()) return;
			status = await api.get<AnkiStatus>('/anki/status');
			if (status.connected) decks = await api.get<string[]>('/anki/decks');
		});
	onMount(connect);

	const pickDeck = () =>
		run(async () => {
			types = undefined;
			typeName = '';
			if (!deck) return;
			const found = await api.get<NoteType[]>('/anki/note-types', { deck }).catch((e) => {
				// Back to no choice: picking the same deck again would not count as a change.
				deck = '';
				throw e;
			});
			types = found;
			if (found.length) pickType(found[0].name);
		});

	async function change(m: Mapping) {
		adding = true;
		deck = m.deck;
		await pickDeck();
		if (!types?.some((t) => t.name === m.note_type)) return;
		typeName = m.note_type;
		fields = { word: m.word_field, reading: m.reading_field ?? '', meaning: m.meaning_field };
	}

	function pickType(name: string) {
		typeName = name;
		const t = types?.find((x) => x.name === name);
		fields = { word: t?.guess_word ?? '', reading: t?.guess_reading ?? '', meaning: t?.guess_meaning ?? '' };
	}

	const save = () =>
		run(async () => {
			const body: MappingIn = {
				deck,
				note_type: typeName,
				word_field: fields.word,
				reading_field: fields.reading || null,
				meaning_field: fields.meaning
			};
			await api.put('/anki/mappings', body);
			mappings = await api.get<Mapping[]>('/anki/mappings');
			adding = false;
			deck = typeName = '';
			types = undefined;
		});

	const remove = (m: Mapping) =>
		run(async () => {
			if (!confirm(`Remove "${m.deck}" from Monjin? Its words disappear here. Anki is not changed.`)) return;
			await api.del(`/anki/mappings/${m.id}`);
			mappings = mappings.filter((x) => x.id !== m.id);
			adding = !mappings.length;
		});
</script>

<svelte:head><title>Anki · Monjin</title></svelte:head>

<h1 class="text-2xl font-semibold tracking-tight">Anki</h1>

{#if !mayUseAnki()}
	<p class="text-muted-foreground mt-2 max-w-2xl text-sm">
		For now only an admin can connect Anki, because Monjin reads the one on the computer where it runs.
	</p>
{:else if !status && busy}
	<p class="text-muted-foreground mt-2 text-sm">Looking for Anki…</p>
{:else if status}
	<p class="mt-2 flex items-center gap-2 text-sm">
		<span class={['size-2.5 rounded-full', status.connected ? 'bg-good' : 'bg-seal']}></span>
		{status.connected ? 'Connected. Monjin only reads from Anki.' : 'Not connected.'}
	</p>
{/if}
{#if status?.error}<p class="text-muted-foreground mt-1 max-w-2xl text-sm">{status.error}</p>{/if}
{#if error}
	<div class="mt-4 flex flex-col items-start gap-3">
		<Notice>{error}</Notice>
		{#if !adding || !decks.length}<Button variant="outline" onclick={connect} disabled={busy}>Try again</Button>{/if}
	</div>
{/if}

{#if status && !status.connected}
	<section class="mt-8 max-w-2xl">
		<h2 class="text-lg font-medium">Connect Anki on this computer</h2>
		<ol class="marker:text-muted-foreground mt-3 list-decimal space-y-2 pl-5">
			<li>Install <a class="text-primary underline underline-offset-4" href="https://apps.ankiweb.net" target="_blank" rel="noreferrer">Anki</a>, open it and press Sync to load your cards from AnkiWeb.</li>
			<li>In Anki, open Tools → Add-ons → Get Add-ons and enter <code class="bg-muted rounded px-1.5 py-0.5 select-all">2055492159</code>. This installs AnkiConnect.</li>
			<li>Select AnkiConnect in the add-on list, press Config and set <code class="bg-muted rounded px-1.5 py-0.5">"webBindPort": {port}</code>.</li>
			<li>Restart Anki and leave it open.</li>
		</ol>
		<Button class="mt-5" onclick={connect} disabled={busy}>Check again</Button>
	</section>
{/if}

{#if mappings.length}
	<section class="mt-8">
		<h2 class="text-lg font-medium">Your decks</h2>
		<ul class="mt-3 divide-y border-y">
			{#each mappings as m (m.id)}
				<li class="flex items-center justify-between gap-4 py-3">
					<div class="min-w-0">
						<p class="font-medium">{m.deck}</p>
						<p class="text-muted-foreground text-sm">
							{m.note_type}: {[m.word_field, m.reading_field, m.meaning_field].filter(Boolean).join(', ')}
						</p>
					</div>
					<div class="flex shrink-0 flex-wrap justify-end gap-1">
						{#if status?.connected}
							<Button variant="ghost" size="sm" onclick={() => change(m)} disabled={busy || syncing}>Change fields</Button>
						{/if}
						<Button variant="ghost" size="sm" onclick={() => remove(m)} disabled={busy || syncing}>Remove</Button>
					</div>
				</li>
			{/each}
		</ul>
		<div class="mt-5 flex flex-wrap items-start gap-3">
			{#if mayUseAnki()}<SyncButton bind:busy={syncing} />{/if}
			{#if status?.connected && !adding}
				<Button variant="outline" onclick={() => (adding = true)}>Add another deck</Button>
			{/if}
		</div>
	</section>
{/if}

{#if status?.connected && adding}
	<section class="mt-10 max-w-2xl">
		<h2 class="text-lg font-medium">{mappings.some((m) => m.deck === deck) ? 'Change a deck' : mappings.length ? 'Add a deck' : 'Choose your vocabulary deck'}</h2>
		<div class="mt-4 space-y-5">
			<div class="space-y-1.5">
				<Label for="deck">Deck</Label>
				<NativeSelect id="deck" class="w-full sm:w-96" bind:value={deck} onchange={pickDeck} disabled={busy}>
					<NativeSelectOption value="">Choose a deck</NativeSelectOption>
					{#each decks as d (d)}<NativeSelectOption value={d}>{d}</NativeSelectOption>{/each}
				</NativeSelect>
			</div>

			{#if types && !types.length}
				<p class="text-muted-foreground text-sm">This deck has no cards. Choose another one.</p>
			{:else if types && type}
				{#if types.length > 1}
					<div class="space-y-1.5">
						<Label for="type">Card type</Label>
						<NativeSelect id="type" class="w-full sm:w-96" value={typeName} onchange={(e) => pickType(e.currentTarget.value)}>
							{#each types as t (t.name)}
								<NativeSelectOption value={t.name}>{t.name} ({count(t.cards, 'card')})</NativeSelectOption>
							{/each}
						</NativeSelect>
						<p class="text-muted-foreground text-sm">This deck mixes several types. Set up one now and add the others after.</p>
					</div>
				{/if}

				<fieldset>
					<legend class="font-medium">Which field holds what?</legend>
					<p class="text-muted-foreground text-sm">Compare with the example from your deck.</p>
					<div class="mt-3 divide-y border-y">
						{#each slots as slot (slot.key)}
							<div class="grid items-center gap-x-4 gap-y-2 py-3 sm:grid-cols-[9rem_13rem_1fr]">
								<Label for={slot.key} class="block">
									{slot.label}
									<span class="text-muted-foreground block text-xs font-normal">{slot.hint}</span>
								</Label>
								<NativeSelect id={slot.key} class="w-full" bind:value={fields[slot.key]}>
									<NativeSelectOption value="">{slot.key === 'reading' ? 'None' : 'Choose a field'}</NativeSelectOption>
									{#each type.fields as f (f)}<NativeSelectOption value={f}>{f}</NativeSelectOption>{/each}
								</NativeSelect>
								<p class="font-ja min-w-0 text-lg" lang={slot.key === 'meaning' ? undefined : 'ja'}>{type.sample[fields[slot.key]] ?? ''}</p>
							</div>
						{/each}
					</div>
				</fieldset>
				<Button onclick={save} disabled={busy || syncing || !fields.word || !fields.meaning}>Save deck</Button>
			{/if}
		</div>
	</section>
{/if}
