/**
 * Signing out, also without a connection. Only the server can end a login: no script can delete its cookie.
 * So the page hides everything at once and leaves a note in this browser, and the note stays until the
 * server has done it. It says which login to end, so a late sign-out can't end one that started after it.
 */

export const NOTE = `${import.meta.env.MONJIN_DB_NAME}-sign-out`;

export const signingOut = () => localStorage.getItem(NOTE) !== null;

export const noteSignOut = (login: number) => localStorage.setItem(NOTE, String(login));

/** Does nothing without a note. Throws while the server can't be reached, and then the note stays. */
export async function finishSignOut(): Promise<void> {
	if (!signingOut()) return;
	// One tab at a time: a second one could otherwise remove a newer note.
	await navigator.locks.request(NOTE, async () => {
		const login = localStorage.getItem(NOTE);
		if (login === null) return;
		const res = await fetch('/api/auth/sign-out', {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({ login: Number(login) }),
			// Without a limit, a server that hangs would hold the lock for all tabs.
			signal: AbortSignal.timeout(10_000)
		});
		if (!res.ok) throw new Error(`Error ${res.status}`);
		localStorage.removeItem(NOTE);
	});
}
