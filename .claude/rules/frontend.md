---
description: Frontend conventions. Loaded for frontend files.
paths: "frontend/**"
---
# Frontend

- Svelte 5 runes, SvelteKit without server rendering, Tailwind 4, shadcn-svelte. Don't name a variable `state`: it breaks `$state`.
- **Monjin never edits Anki.** `ALLOWED` in `lib/anki.ts` lists every action it may send. Besides reading, there are two: `requestPermission` asks the learner in Anki, and `sync` starts Anki's own sync with AnkiWeb, only for a learner who switched it on. Never add one that changes something in Anki.
- Requests to the backend go through `lib/api.ts`, which also finishes a pending sign-out and names the account of the page.
- **Nothing personal goes into localStorage**, and signing in or out loads the page anew.
- **Don't loosen the Content Security Policy** (`vite.config.ts`) for a library.
- Imports of our own files name the extension (`#lib/api.ts`).
- **Colours are the tokens in `app.css`**, each with a light and a dark value. No literal Tailwind colours. Vermilion (`seal`) is for the logo, mistakes, what needs attention, and the hanamaru: teachers draw it in red.
- **Drawings are our own SVG components** in `lib/components/drawings/`, and carry their own colours. Animals and things look the same in light and dark, only the room behind them changes.
- **Japanese text** gets `lang="ja"`, and `font-ja` where it is the subject. Without `lang`, some systems draw Chinese forms of a character.
- **Enter in a text field goes through `isSubmitEnter`** (`lib/text.ts`).
- **Every page works at 375 px and with touch.** Touch targets grow through `pointer-coarse:`. Check both widths before calling a page done.
- Text on a page: plain words, sentence case, a button says what it does. An error says what happened and what to do.
