# Qinglong Tian – academic website

Static site served by GitHub Pages at <https://qinglong-tian.github.io>.

The pages are generated from two data files by `build.py` and committed to the
repository, so GitHub Pages serves them as they are. The generator needs only
Python 3.8 or newer; there is nothing to install.

## Updating the site

1. Edit `data/publications.json` (papers) or `data/site.json` (profile, links, research themes).
2. Run `python3 build.py`.
3. Preview with `python3 -m http.server 8000` and open <http://localhost:8000>.
4. Commit the data file together with the regenerated pages, then push to `main`.

`python3 build.py --check` confirms that the committed pages match the data and
that every internal link resolves. Do not edit `index.html`,
`research/index.html`, `publications/index.html` or `404.html` by hand; the next
build overwrites them.

## Repository layout

```
build.py                    generator: reads data/, writes the pages
data/publications.json      every paper, listed once
data/site.json              name, affiliation, bio, profile links, research themes
index.html                  home page (generated)
research/index.html         research themes with related papers (generated)
publications/index.html     full publication list (generated)
404.html, sitemap.xml, robots.txt   (generated)
assets/css/style.css        all styles; design tokens are at the top
assets/js/main.js           light/dark theme switch, nothing else
assets/fonts/               self-hosted fonts and their licences
assets/papers/              PDFs hosted on the site
demos/                      standalone teaching demos, not linked from the navigation
```

## Publications

Each paper is one entry in `data/publications.json`. The home page, the
research page and the publication list all read from that entry, so a paper is
never typed twice. Order in the file does not matter: entries are sorted by
`year`, then `date`.

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | Short unique name in lowercase with hyphens; becomes the link anchor |
| `title` | yes | Title in sentence case |
| `authors` | yes | Full names in published order; your own name is set in bold automatically |
| `corresponding` | no | `true` adds the asterisk after your name |
| `status` | yes | `published`, `online` (online first, no issue yet), `forthcoming` (accepted) or `preprint` |
| `year` | yes | Year of the issue; for an accepted paper, the expected year |
| `date` | for `online` | `YYYY-MM-DD`: issue date, online date, or arXiv submission date. Orders papers within a year |
| `venue` | unless preprint | Full journal or proceedings name |
| `venue_short` | no | Abbreviation used on the research page |
| `volume`, `issue`, `pages` | no | Shown as `volume(issue), pages` |
| `article` | no | Article number for journals without page ranges |
| `details` | no | Free text after the venue, for example `PMLR 202:34120–34142` |
| `type` | no | `conference` labels the official link "Proceedings" instead of "Journal" |
| `doi` | no | Bare DOI such as `10.1214/21-STS842`; linked as `https://doi.org/…` |
| `url` | no | Official article page when there is no DOI |
| `openreview`, `supplement`, `code` | no | Full `https://` addresses |
| `arxiv` | preprints | Bare identifier such as `2505.20003` |
| `pdf` | no | Full address, or a path such as `assets/papers/file.pdf` |
| `topics` | no | Research theme ids from `data/site.json`; decides where the paper appears on the research page |
| `selected` | no | `true` lists the paper on the home page |
| `note` | no | A reminder to yourself; never shown on the site |

The build stops with a message naming the entry if a field is misspelled, a
required field is missing, or a DOI or arXiv identifier is malformed.

### Adding a preprint

```json
{
  "id": "short-name",
  "title": "Title in sentence case",
  "authors": ["First Author", "Qinglong Tian", "Last Author"],
  "status": "preprint",
  "year": 2027,
  "date": "2027-02-14",
  "arxiv": "2702.01234",
  "topics": ["transfer"]
}
```

### When a preprint is accepted or published

Edit the same entry; do not add a second one. Keep `arxiv` so both versions
stay linked.

- Accepted: set `status` to `forthcoming` and add `venue` (and `doi` once it resolves).
- Online first: set `status` to `online`, set `date` to the online date, add `doi`.
- In an issue: set `status` to `published`, set `year` and `date` to the issue's, add `volume`, `issue` and `pages`.

## Profile, research themes and portrait

`data/site.json` holds the name, position, bio paragraphs, profile links and
the research themes. A theme's `id` is what papers refer to in `topics`. Papers
with no topic are listed under "Other papers" on the research page.

To show a portrait on the home page, save it as `assets/img/portrait.jpg` and
rebuild. A 4:5 crop at least 360 pixels wide works best. Without the file the
page is laid out without it.

## Design

One layout idea runs through every page: labels (section names, years, themes)
sit in a narrow left column and everything meant to be read shares a single
axis beside it. Colours, type sizes and spacing are defined once as custom
properties at the top of `assets/css/style.css`. Headings and paper titles use
Cardo; body text uses a subset of Source Sans 3. Both are served from
`assets/fonts/`, so the site makes no third-party requests.
