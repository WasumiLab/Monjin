<script lang="ts">
	import { Button } from '#lib/components/ui/button/index.ts';
	import { Input } from '#lib/components/ui/input/index.ts';
	import { moment } from '#lib/text.ts';
	import type { Link } from '#lib/types.ts';

	let { link, label }: { link: Link; label: string } = $props();

	let copied = $state(false);

	async function copy() {
		await navigator.clipboard.writeText(link.url);
		copied = true;
	}
</script>

<div class="border-good space-y-2 border-l-2 pl-3" role="status">
	<p class="text-sm">{label} It works once, until {moment(link.expires_at)}, and is shown only now.</p>
	<div class="flex gap-2">
		<Input readonly value={link.url} aria-label="Link" onfocus={(e) => e.currentTarget.select()} />
		<Button variant="outline" onclick={copy}>{copied ? 'Copied' : 'Copy'}</Button>
	</div>
</div>
