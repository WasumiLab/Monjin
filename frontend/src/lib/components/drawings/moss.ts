/** Moss, ferns and mushrooms that grow over a mark, as shapes for Hanamaru.svelte. */

type Tuft = { x: number; y: number; r: number; fill: string };

/** The same picture every time. */
function seeded(seed: number): () => number {
	return () => {
		seed = (seed * 16807) % 2147483647;
		return seed / 2147483647;
	};
}

const DARK_TO_LIGHT = [
	['#232f27', '#2a382d'],
	['#36493a', '#415643'],
	['#51694f', '#5f7859'],
	['#768c66', '#8a9c74']
];

/** x, y, radius across, radius down, number of tufts */
type Patch = [number, number, number, number, number];

const PATCHES: Record<1 | 2, Patch[]> = {
	1: [
		[-17, 20, 8, 6, 120],
		[-5, 25, 8, 3, 60]
	],
	2: [
		[-20, 8, 7.5, 13, 170],
		[-13, 20, 13, 7, 210],
		[7, 24, 14, 4.5, 150],
		[-24, -3, 3.2, 5, 45],
		[-23, -10, 2.4, 3.6, 26],
		[-19.5, -15, 2.6, 2.2, 20],
		[-14, -18.5, 2.6, 1.5, 14],
		[-8, -21, 1.8, 1.1, 7],
		[-7, 5, 5, 3.5, 40]
	]
};

/** Soft tufts, the dark ones below. `simple` uses few and large ones, for a mark in a list. On their own they
would fall apart into dots, so `Growth.ground` lies below them. */
function tufts(level: 1 | 2, simple: boolean): Tuft[] {
	const random = seeded(77);
	return PATCHES[level].flatMap(([x, y, width, height, count]) => {
		const some = Array.from({ length: simple ? Math.ceil(count / 14) : count }, () => {
			const angle = random() * Math.PI * 2;
			const out = Math.sqrt(random());
			const at = { x: x + Math.cos(angle) * out * width, y: y + Math.sin(angle) * out * height };
			return { ...at, light: (y + height - at.y) / (2 * height) + random() * 0.35 };
		});
		return some
			.sort((a, b) => a.light - b.light)
			.map(({ x, y, light }) => {
				const shades = DARK_TO_LIGHT[light < 0.4 ? 0 : light < 0.75 ? 1 : light < 1.05 ? 2 : 3];
				const r = (simple ? 2.6 : 1) + random() * 1.5;
				return { x: round(x), y: round(y), r: round(r), fill: shades[random() < 0.5 ? 0 : 1] };
			});
	});
}

const round = (n: number) => Math.round(n * 100) / 100;

export interface Growth {
	/** x, y, radius across, radius down */
	ground: number[][];
	tufts: Tuft[];
	/** x, y, angle, size */
	ferns: number[][];
	/** x, y, size, angle */
	mushrooms: number[][];
	/** x, y, sideways, height */
	blades: number[][];
}

const cache = new Map<string, Growth>();

export function moss(level: 1 | 2, simple: boolean): Growth {
	const key = `${level} ${simple}`;
	let found = cache.get(key);
	if (!found) {
		const much = level === 2;
		found = {
			ground: simple ? PATCHES[level].map(([x, y, width, height]) => [x, y, width + 1.5, height + 1.5]) : [],
			tufts: tufts(level, simple),
			ferns: much
				? [
						[-23, 14, -38, 0.95],
						[-26, 6, -62, 0.7],
						[17, 23, 38, 0.75],
						[-24, -4, -48, 0.55]
					]
				: [[-22, 20, -40, 0.7]],
			mushrooms: much
				? [
						[-9, 18, 0.95, -6],
						[-15, 13, 0.68, -14],
						[6, 22, 0.6, 8]
					]
				: [[-12, 18, 0.62, -8]],
			blades: much ? [-22, -14, -9, 2, 9, 15].map((x, i) => [x, 17 + (i % 3), i % 2 ? 2 : -2, 6 + (i % 3) * 1.5]) : []
		};
		if (simple) found = { ...found, ferns: [], blades: [], mushrooms: found.mushrooms.slice(0, 1) };
		cache.set(key, found);
	}
	return found;
}
