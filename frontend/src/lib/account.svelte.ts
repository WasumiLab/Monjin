/** Who this page was loaded for, and signing out in every tab. The layout shows everything by it. */

import { api, message, requestsAreFor } from './api.ts';
import { finishSignOut, NOTE, noteSignOut, signingOut } from './sign-out.ts';
import type { Account } from './types.ts';

/** The newest login of this browser. All tabs share the cookie, so an old tab has to sign out this one. */
const NEWEST = `${import.meta.env.MONJIN_DB_NAME}-login`;

export const session = $state({
	account: undefined as Account | undefined,
	signingOut: false,
	/** The server hasn't answered to the sign-out yet. */
	stuck: false,
	error: ''
});

/** The same limit as `only_admins` in backend/app/routers/anki.py. */
export const mayUseAnki = () => !!session.account?.is_admin;

export async function load() {
	session.error = '';
	if (signingOut()) {
		session.signingOut = true;
		return;
	}
	try {
		const account = await api.get<Account>('/auth/me');
		requestsAreFor(account.id);
		localStorage.setItem(NEWEST, String(account.login));
		session.account = account;
	} catch (e) {
		session.error = message(e);
	}
}

export function signOut() {
	noteSignOut(Number(localStorage.getItem(NEWEST) ?? session.account?.login));
	session.signingOut = true;
}

export async function finish() {
	try {
		await finishSignOut();
		leave();
	} catch {
		session.stuck = true;
	}
}

/** Another tab signs out, or has finished it. */
export function onstorage(e: Pick<StorageEvent, 'key' | 'newValue'>) {
	if (e.key !== NOTE) return;
	if (e.newValue === null) leave();
	else session.signingOut = true;
}

/** To the start page, not to the sign-in page: if a newer login is left, it shows that. */
const leave = () => location.replace('/');
