<script lang="ts">
	import type { Snippet } from 'svelte';

	let { tone = 'error', children }: { tone?: 'error' | 'good'; children: Snippet } = $props();
</script>

<div
	role={tone === 'error' ? 'alert' : 'status'}
	class={['border-l-2 py-1 pl-3 text-sm', tone === 'error' ? 'border-seal' : 'border-good']}
>
	{@render children()}
</div>
