<script lang="ts">
	import { page } from '$app/state';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import PasswordInput from '#lib/components/PasswordInput.svelte';
	import StaySignedIn from '#lib/components/StaySignedIn.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { Input } from '#lib/components/ui/input/index.ts';
	import { Label } from '#lib/components/ui/label/index.ts';
	import { NAME_MAX, NAME_MIN } from '#lib/types.ts';

	const secret = $derived(page.url.hash.slice(1));

	let name = $state('');
	let password = $state('');
	let stay = $state(false);
	let busy = $state(false);
	let error = $state('');

	async function join(e: SubmitEvent) {
		e.preventDefault();
		busy = true;
		error = '';
		try {
			await api.post('/auth/join', { secret, name, password, stay });
			location.replace('/');
		} catch (e) {
			error = message(e);
			busy = false;
		}
	}
</script>

<svelte:head><title>Create your account · Monjin</title></svelte:head>

<div class="mx-auto max-w-sm">
	<h1 class="text-2xl font-semibold tracking-tight">Create your account</h1>
	{#if !secret}
		<div class="mt-4"><Notice>This link is incomplete. Copy all of it, also the part after the #.</Notice></div>
	{:else}
		<p class="text-muted-foreground mt-1">You were invited to Monjin.</p>
		<form class="mt-6 space-y-5" onsubmit={join}>
			<div class="space-y-1.5">
				<Label for="name">Name</Label>
				<Input id="name" bind:value={name} autocomplete="username" autocapitalize="off" spellcheck={false} required minlength={NAME_MIN} maxlength={NAME_MAX} aria-describedby="name-rule" class="pointer-coarse:h-11" />
				<p id="name-rule" class="text-muted-foreground text-sm">You sign in with it. Letters a to z, digits, _ and -.</p>
			</div>
			<PasswordInput id="password" label="Password" bind:value={password} isNew />
			<StaySignedIn bind:checked={stay} />
			{#if error}<Notice>{error}</Notice>{/if}
			<Button type="submit" class="w-full pointer-coarse:h-11" disabled={busy}>Create account</Button>
		</form>
	{/if}
</div>
