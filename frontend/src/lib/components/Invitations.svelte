<script lang="ts">
	import { onMount } from 'svelte';
	import { api, message } from '#lib/api.ts';
	import Notice from '#lib/components/Notice.svelte';
	import OneTimeLink from '#lib/components/OneTimeLink.svelte';
	import PasswordInput from '#lib/components/PasswordInput.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import { moment } from '#lib/text.ts';
	import type { Invitation, Link } from '#lib/types.ts';

	let invitations = $state<Invitation[]>([]);
	let makesAdmin = $state(false);
	let password = $state('');
	let invited = $state<Link>();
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

	async function load() {
		invitations = await api.get<Invitation[]>('/admin/invitations');
	}
	onMount(() => run(load));

	const invite = (e: SubmitEvent) => {
		e.preventDefault();
		return run(async () => {
			invited = undefined;
			invited = await api.post<Link>('/admin/invitations', {
				makes_admin: makesAdmin,
				password: makesAdmin ? password : null
			});
			makesAdmin = false;
			password = '';
			await load();
		});
	};

	const revoke = (invitation: Invitation) =>
		run(async () => {
			await api.del(`/admin/invitations/${invitation.id}`);
			if (invited?.id === invitation.id) invited = undefined;
			await load();
		});
</script>

<section class="mt-12">
	<h2 class="text-lg font-medium">Invite someone</h2>
	<p class="text-muted-foreground mt-1 text-sm">Nobody can create an account without a link from an admin.</p>
	<form class="mt-4 max-w-sm space-y-4" onsubmit={invite}>
		<label class="flex cursor-pointer items-start gap-3 pointer-coarse:py-2">
			<input type="checkbox" bind:checked={makesAdmin} class="accent-primary mt-1 size-4 shrink-0" />
			<span>
				As an admin
				<span class="text-muted-foreground block text-sm">Can invite people and create links for a new password.</span>
			</span>
		</label>
		{#if makesAdmin}<PasswordInput id="invite-password" label="Your password" bind:value={password} focused />{/if}
		<Button type="submit" disabled={busy}>Create link</Button>
	</form>
	{#if error}<div class="mt-4"><Notice>{error}</Notice></div>{/if}
	{#if invited}<div class="mt-4 max-w-xl"><OneTimeLink link={invited} label="Send this link to the person." /></div>{/if}

	{#if invitations.length}
		<h3 class="mt-6 font-medium">Open invitations</h3>
		<ul class="mt-2 divide-y border-y">
			{#each invitations as invitation (invitation.id)}
				<li class="flex items-center justify-between gap-4 py-2">
					<p class="min-w-0 text-sm">
						Created {moment(invitation.created_at)}{invitation.makes_admin ? ', as an admin' : ''}
						<span class="text-muted-foreground block">Works until {moment(invitation.expires_at)}</span>
					</p>
					<Button variant="ghost" size="sm" onclick={() => revoke(invitation)} disabled={busy}>Take back</Button>
				</li>
			{/each}
		</ul>
	{/if}
</section>
