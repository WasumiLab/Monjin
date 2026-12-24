/** Requests to the backend. The dev server passes /api on to it. */

const OFFLINE = "Can't reach Monjin's backend. Is scripts/dev.sh still running?";

export class ApiError extends Error {
	constructor(
		readonly status: number,
		message: string
	) {
		super(message);
		this.name = 'ApiError';
	}
}

type Params = Record<string, string | number | string[] | null | undefined>;

export function query(params: Params = {}): string {
	const out = new URLSearchParams();
	for (const [key, value] of Object.entries(params)) {
		if (value === null || value === undefined || value === '') continue;
		for (const item of Array.isArray(value) ? value : [value]) out.append(key, String(item));
	}
	const text = out.toString();
	return text && `?${text}`;
}

async function request<T>(method: string, path: string, params?: Params, body?: unknown): Promise<T> {
	let res: Response;
	try {
		res = await fetch(`/api${path}${query(params)}`, {
			method,
			headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
			body: body === undefined ? undefined : JSON.stringify(body)
		});
	} catch {
		throw new ApiError(0, OFFLINE);
	}
	if (res.status === 204) return undefined as T;
	const data = await res.json().catch(() => undefined);
	if (res.ok) return data as T;
	// 502 is the dev server's own answer when it finds no backend.
	if (res.status === 502 && data === undefined) throw new ApiError(502, OFFLINE);
	const detail = data?.detail;
	throw new ApiError(res.status, typeof detail === 'string' ? detail : (detail?.[0]?.msg ?? `Error ${res.status}`));
}

export const api = {
	get: <T>(path: string, params?: Params) => request<T>('GET', path, params),
	post: <T>(path: string, body?: unknown) => request<T>('POST', path, undefined, body),
	put: <T>(path: string, body: unknown) => request<T>('PUT', path, undefined, body),
	del: (path: string) => request<void>('DELETE', path)
};

export function message(error: unknown): string {
	return error instanceof Error ? error.message : String(error);
}
