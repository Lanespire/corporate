# Corporate site v5 (renewal, D-134)

The root page is a prerendered Svelte page again. It replaces the single-document pipeline described in `corporate-v4.md`.

## Layout of the code

- `src/routes/(corp)/`: the corporate site (`/`). There are no per-case pages: the owner asked (2026-11-30) that personal work-history detail stay off the company site, so cases are compact cards on the top page. Its layout loads only `src/lib/corp/styles.css`.
- `src/routes/(lp)/`: the two LPs with their previous shared layout. URLs are unchanged (`/mvp`, `/launch-lp`).
- `src/lib/corp/content.ts`: every sentence on the page. Text comes from the previous site or the reviewed manuscripts; do not add facts.
- `src/lib/corp/cases.json`: generated from the case manuscript by `python3 scripts/import-cases.py <cases.md>`. Only company-level facts are written (title, industry, technology, one sentence that says what the system is and, on the large cards, one optional second sentence; pass the reviewed site copy as a second argument to take the sentences from it; all verbatim). Team size, role, form of engagement, working hours, the period of the engagement and the narrative sections are never written, so they cannot reach the page or its scripts; the script stops if a guarded word would be written. Which cases are shown, their order, the number of large cards and the lead sentence of the section are data: `src/lib/corp/cases-plan.json` (a case of the manuscript that the plan does not name is not written; an empty `lead` shows the heading alone; the lead must be a whole line of the reviewed site copy). After editing the plan, run the import again. `--check --plan=<file>` tries another plan without writing. To see how the page holds another set of cases without committing or deploying it, run the workflow with `-f case_plan="media-ops,sales-crm,daily-report,sso:2:no-lead"` (`scripts/try-case-plan.py` rewrites the data on the runner only).
- `src/lib/corp/motion.ts`: the scroll helpers (`reveal`, `parallax`, `onFrame`). No animation library is loaded on the page.
- `static/corporate/hero/`, `sections/`, `cases/`, `process/`: the generated glass artwork, the 8 second hero loop and the Remotion process loop. Sources and notes live in `Shared/corporate/lp-renewal/assets/`.
- `static/fonts/`: Inter (latin) and a Noto Sans JP 800 subset that only contains heading glyphs. After changing a heading, add it to `src/lib/corp/display-chars.txt` and run `python3 scripts/fetch-corp-fonts.py`. Both fonts are SIL OFL 1.1.

## Motion rules

- The first screen paints the still picture, the copy and the buttons before any script runs. The hero intro is CSS only.
- The hero loop is requested after `load`, never with `prefers-reduced-motion` or Save-Data, and pauses while the hero is scrolled out of view. There is no on-screen pause control (owner decision, 2026-11-28); the OS reduced-motion setting is the way to stop it.
- Every hidden-before-reveal state is scoped to `html.js`; without JavaScript all content is visible. `app.html` reveals everything after 5 seconds if hydration never happens.
- Case cards stack with `position: sticky` only on wide, tall viewports and only when each card fits.
- Sections below the first screen carry the `cv` class (`content-visibility: auto`), so they are laid out only when they come near the viewport. The first click on an in-page link, or a URL with a hash, adds `html.cv-off` so jump targets are exact. Scroll-linked code must go through `whileVisible` so it never measures a skipped section.
- The process loop plays only while it is on screen (desktop). Its labels follow `currentTime` using the marks listed in `Process.svelte`; if the film is re-rendered with other timings, update them.

## Kept from v4

GA4 (`/analytics.js`, `generate_lead`), the Netlify form `contact` with its confirm step, Organization/WebSite/FAQPage JSON-LD, canonical, the legacy anchors (`#works`, `#products`, `#approach`), `llms.txt`, the sitemap and the Search Console file.

## Checks

`corporate.yml` builds the site and runs `scripts/qa-corporate.py` against `scripts/serve-build.py` (pretty URLs like Netlify). Contact POSTs are intercepted. Because skipped sections have no rendered text, the script reads `textContent` there. A report-only Lighthouse run measures the built page, and any URLs passed as `lighthouse_url` (for example a deploy preview; the Netlify preview toolbar is blocked for that run). The workflow also uploads `qa-results/prettier.patch` and `qa-results/eslint.txt` for people who cannot run the tools locally.
