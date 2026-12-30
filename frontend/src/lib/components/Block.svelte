<script lang="ts">
	import Japanese from '#lib/components/Japanese.svelte';
	import { Button } from '#lib/components/ui/button/index.ts';
	import type { Piece } from '#lib/types.ts';

	/**
	 * A part of an answer that can be dragged. A tap or Enter does the same without dragging.
	 * Where it lands is up to the exercise: it hears where the pointer is, and when the block is let go.
	 */
	let {
		id,
		text,
		away = false,
		disabled = false,
		ontap,
		onmove,
		ondrop,
		oncancel,
		class: className
	}: {
		id: number;
		text: Piece[];
		/** It is in the sentence now. Its old place stays free, so that the others don't move. */
		away?: boolean;
		disabled?: boolean;
		ontap: (keyboard: boolean) => void;
		onmove: (x: number, y: number) => void;
		ondrop: () => void;
		oncancel: () => void;
		class?: string;
	} = $props();

	/** In pixels. A finger that taps also moves a little. */
	const DRAG_FROM = 6;

	let start: { pointer: number; x: number; y: number } | undefined;
	let dragged = false;
	let offset = $state<{ x: number; y: number }>();

	function down(e: PointerEvent & { currentTarget: HTMLElement }) {
		// With ctrl, a Mac opens a menu.
		if (start || e.button || e.ctrlKey) return;
		start = { pointer: e.pointerId, x: e.pageX, y: e.pageY };
		dragged = false;
		e.currentTarget.setPointerCapture(e.pointerId);
	}

	function move(e: PointerEvent) {
		if (e.pointerId !== start?.pointer) return;
		// It was let go where the page couldn't notice, for example over a menu.
		if (!e.buttons) return end(e, false);
		const [x, y] = [e.pageX - start.x, e.pageY - start.y];
		if (!offset && Math.hypot(x, y) < DRAG_FROM) return;
		dragged = true;
		offset = { x, y };
		onmove(e.clientX, e.clientY);
	}

	function end(e: PointerEvent, dropped: boolean) {
		if (e.pointerId !== start?.pointer) return;
		start = undefined;
		if (!offset) return;
		offset = undefined;
		if (dropped) ondrop();
		else oncancel();
	}

	function click(e: MouseEvent) {
		// Letting go of a dragged block is a click too. The keyboard's has no count.
		const keyboard = e.detail === 0;
		if (keyboard || !dragged) ontap(keyboard);
	}
</script>

<!-- touch-none: or the page would scroll instead of the block moving. -->
<Button
	variant="outline"
	data-block={id}
	disabled={disabled || away}
	class={[
		'bg-card dark:bg-card h-auto min-w-14 cursor-grab touch-none px-4 py-2 text-xl pointer-coarse:py-2.5',
		away && 'invisible',
		offset && 'relative z-20 cursor-grabbing shadow-lg transition-none',
		className
	]}
	style={offset && `transform: translate(${offset.x}px, ${offset.y}px)`}
	onpointerdown={down}
	onpointermove={move}
	onpointerup={(e) => end(e, true)}
	onpointercancel={(e) => end(e, false)}
	onlostpointercapture={(e) => end(e, false)}
	onclick={click}
>
	<Japanese {text} />
</Button>
