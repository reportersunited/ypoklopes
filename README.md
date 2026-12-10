# ypoklopes.gr: Παρατηρητήριο υποκλοπών

Static site built with [Astro](https://astro.build). No database, no admin login on the server.

## Run locally
```
npm install
npm run dev        # http://localhost:4321
npm run build      # builds the final site into dist/ (with search)
```
`dist/` is what gets published on GitHub Pages.

## Where things live
| What | File |
|---|---|
| Hearing summaries (one per hearing) | `src/content/hearings/NN-slug.md` |
| People of the case | `src/data/people.json` |
| Document archive (DocumentCloud links) | `src/data/documents.json` |
| SLAPP lawsuits | `src/data/slapps.json` |
| Next hearing, verdict text, support links | `src/data/site.json` |
| Pages | `src/pages/` |
| 3D hero, timeline | `src/components/` |

## Adding a hearing
Copy `src/content/hearings/_template.md` (blank) or look at `_sample.md` (every field and text feature, filled in) and copy the template to a new file in the same folder, e.g.
`201-efeteio-1-short-title.md` (the leading number only sorts files; the rest becomes the address
`/paratiritirio/efeteio-1-short-title/`). Fill in the fields; the instructions are inside the template.
Key points keep the 1️⃣ 2️⃣ … emoji; the site styles them.

People already on the People page are linked automatically when their surname appears in the text
(see `match` in `people.json`). People who appear for the first time go in the hearing's `newPeople`
list; the build adds them to the People page and links them, using the surname stem
(Παπαδόπουλος → Παπαδόπουλ, so Παπαδόπουλου and Παπαδόπουλο match too). Add `match: ["..."]`
to a new person to override the stem.

## Preview build
`npm run build:artifact` makes a copy with relative links in `preview/` (used only for the Claude preview).

## Publishing (GitHub Actions → GitHub Pages)
Every push to `main` runs `.github/workflows/publish.yml`: it builds the site and publishes it on GitHub Pages
(Settings → Pages → Source: GitHub Actions). No secrets are needed.

- Before the domain switch the site is at `https://<organisation>.github.io/<repo>/`, built with relative links
  and hidden from search engines.
- To go live: add the repository variable `CUSTOM_DOMAIN` = `ypoklopes.gr`, set the custom domain in
  Settings → Pages, and point the DNS at papaki.gr to GitHub Pages.

## Adding a hearing from Word
`python3 scripts/docx_to_hearing.py hearing.docx out/` turns a filled-in "Πρότυπο δικασίμου.docx" into
`out/<file>.md` and `out/images/`, and prints anything to check. Upload both into `src/content/hearings/`.

## Re-importing WordPress
`python3 -I scripts/import_wordpress.py export.xml out/ report.json` (needs `pip install markdownify`).

## Credits
Social media icons: [Font Awesome Free](https://fontawesome.com/license/free) (icons CC BY 4.0), inlined at build time.
