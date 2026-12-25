/** Requests to the backend. The dev server passes /api on to it. */

import { finishSignOut } from './sign-out.ts';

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

let account: number | undefined;

/** Every request names the account the page was loaded for. The backend refuses it for any other. */
export function requestsAreFor(id: number | undefined) {
	account = id;
}

/** The page is about to be replaced. Whoever waits for an answer must not go on with it. */
function leave(go: () => void): Promise<never> {
	go();
	return new Promise(() => {});
}

async function request<T>(method: string, path: string, params?: Params, body?: unknown): Promise<T> {
	let res: Response;
	try {
		// Before anything else, or a sign-out that waited for a connection would come after a new sign-in.
		await finishSignOut();
		const headers: Record<string, string> = {};
		if (body !== undefined) headers['Content-Type'] = 'application/json';
		if (account !== undefined) headers['X-Monjin-Account'] = String(account);
		res = await fetch(`/api${path}${query(params)}`, {
			method,
			headers,
			body: body === undefined ? undefined : JSON.stringify(body)
		});
	} catch {
		throw new ApiError(0, OFFLINE);
	}
	if (res.status === 204) return undefined as T;
	if (res.status === 401) {
		if (method === 'GET') return leave(() => location.replace('/sign-in'));
		// What was typed is still on the page. Another tab can sign in, and then it can be saved.
		throw new ApiError(401, 'Your login has ended. Sign in in another tab, then try again here.');
	}
	if (res.status === 412) return leave(() => location.reload());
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
