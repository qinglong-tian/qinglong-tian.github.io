# CLAUDE.md

Guidance for Claude Code and other coding agents working in this repository.

## What this is

The academic website of Qinglong Tian, served by GitHub Pages from the `main`
branch at qinglong-tian.github.io. Pushing to `main` publishes the site.

It is a static site with a small generator. `build.py` (Python 3.8+, standard
library only) reads `data/site.json` and `data/publications.json` and writes
the HTML pages, which are committed. A `.nojekyll` file tells GitHub Pages to
serve the files as they are.

## Commands

```bash
python3 build.py              # regenerate the pages after editing data/ or build.py
python3 build.py --check      # fail if committed pages are stale or an internal link is broken
python3 -m http.server 8000   # preview at http://localhost:8000
```

Run `python3 build.py --check` before committing. There are no other build,
lint or test commands, and no dependencies to install.

## Rules

- Never edit `index.html`, `research/index.html`, `publications/index.html`,
  `404.html`, `sitemap.xml` or `robots.txt` by hand. Change the data or
  `build.py` and rebuild.
- A paper appears once, in `data/publications.json`. A preprint that is later
  published stays one entry: update its `status` and add the journal fields.
  The field reference is in README.md.
- Do not invent or guess DOIs, arXiv identifiers, volumes, pages or author
  lists. Check them against the publisher, Crossref, arXiv or OpenReview. Put
  anything unconfirmed in the entry's `note` field and tell the user.
- Do not add teaching, service, student or biographical content the user has
  not supplied.
- No frameworks, CDNs, analytics or third-party requests. JavaScript is limited
  to the theme switch in `assets/js/main.js`.

## Structure

```
build.py                  generator and link check
data/site.json            profile, links, research themes
data/publications.json    all papers
assets/css/style.css      styles; tokens at the top, sections numbered in the header comment
assets/js/main.js         light/dark switch (stored in localStorage under "theme")
assets/fonts/             Cardo and a Source Sans 3 subset ("Site Sans"), WOFF2, with licences
assets/papers/            hosted PDFs
demos/column-space/       standalone STAT 332 demo; not linked from the navigation, keep its URL
```

Pages: `/` (introduction, research interests, selected publications),
`/research/` (themes, each with its related papers), `/publications/` (papers
by year, then preprints). The footer carries the contact details on every
page. `#research`, `#publications` and `#contact` on the home page are kept so
links to the earlier single-page site still land somewhere sensible.

## Design

The brief is restraint: warm off-white paper, charcoal text, one muted green
accent, no cards, shadows, gradients, icons or animation.

- Layout: `.row` is a two-column grid, a label column (`.row-label`) and a
  reading column (`.row-body`). Navigation, headings, entries and footer all
  start on the reading column's left edge. Below 40rem the label stacks above
  its content.
- Type: Cardo for the name, headings and paper titles; Site Sans for
  everything else. Body text is 17px with a 36rem measure.
- Colour and spacing live in custom properties under `:root`; `.dark` on
  `<html>` overrides the colours. Light is the default.
- Publication entries are a title, an author line, a venue line and a row of
  text links. Status is stated in words on the venue line, never as a badge.
