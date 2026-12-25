<script lang="ts">
	import { onMount } from 'svelte';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import OneTimeLink from '#lib/components/OneTimeLink.svelte';
	import PasswordInput from '#lib/components/PasswordInput.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { moment } from '#lib/text.ts';
	import type { Link, ListedAccount } from '#lib/types.ts';

	let accounts = $state<ListedAccount[]>([]);
	let chosen = $state<ListedAccount>();
	let password = $state('');
	let link = $state<Link>();
	let busy = $state(false);
	let error = $state('');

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

	onMount(() =>
		run(async () => {
			accounts = await api.get<ListedAccount[]>('/admin/accounts');
		})
	);

	function start(account: ListedAccount) {
		chosen = account;
		password = error = '';
		link = undefined;
	}

	const createLink = (e: SubmitEvent) => {
		e.preventDefault();
		return run(async () => {
			link = await api.post<Link>(`/admin/accounts/${chosen?.id}/reset-link`, { password });
			password = '';
		});
	};
</script>

<section class="mt-12">
	<h2 class="text-lg font-medium">Accounts</h2>
	{#if error && !chosen}<div class="mt-3"><Notice>{error}</Notice></div>{/if}
	<ul class="mt-3 divide-y border-y">
		{#each accounts as account (account.id)}
			<li class="py-3">
				<div class="flex items-center justify-between gap-4">
					<div class="min-w-0">
						<p class="font-medium wrap-anywhere">{account.name}</p>
						<p class="text-muted-foreground text-sm">Since {moment(account.created_at)}</p>
					</div>
					<Button variant="ghost" size="sm" onclick={() => start(account)} disabled={busy}>New password link</Button>
				</div>
				{#if chosen?.id === account.id}
					<div class="mt-3 max-w-xl">
						{#if link}
							<OneTimeLink {link} label="Send this link to {account.name}." />
						{:else}
							<form class="max-w-sm space-y-4" onsubmit={createLink}>
								<PasswordInput id="reset-password" label="Your password" bind:value={password} focused />
								{#if error}<Notice>{error}</Notice>{/if}
								<div class="flex gap-3">
									<Button type="submit" disabled={busy}>Create link</Button>
									<Button variant="ghost" onclick={() => (chosen = undefined)}>Cancel</Button>
								</div>
							</form>
						{/if}
					</div>
				{/if}
			</li>
		{/each}
	</ul>
</section>
