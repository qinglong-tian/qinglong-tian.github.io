#!/usr/bin/env python3
"""Generate the site's HTML from the files in data/.

    python3 build.py           write the pages
    python3 build.py --check   exit 1 if the pages on disk are out of date

Everything a visitor sees is produced here from two files:

    data/site.json           profile, links, research themes
    data/publications.json   every paper, listed once

Edit the data, run this script, commit the result. Python 3.8 or newer,
standard library only. See README.md for the publication fields.
"""

import hashlib
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STATUSES = ("published", "online", "forthcoming", "preprint")
PUBLICATION_FIELDS = {
    "id", "title", "authors", "corresponding", "status", "year", "date", "type",
    "venue", "venue_short", "volume", "issue", "pages", "article", "details",
    "doi", "url", "openreview", "arxiv", "pdf", "supplement", "code",
    "topics", "selected", "note",
}
LINK_FIELDS = ("doi", "url", "openreview", "arxiv", "pdf", "supplement", "code")
MONTHS = ("January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December")
NAV = (("Home", ""), ("Research", "research/"), ("Publications", "publications/"))
LEGEND = '<p class="legend"><span aria-hidden="true">*</span> Corresponding author</p>\n'


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------

def load(name):
    path = ROOT / "data" / name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        sys.exit(f"data/{name}: not valid JSON (line {err.lineno}, column {err.colno}): {err.msg}")


def validate(site, pubs):
    """Stop with a readable message if an entry is malformed."""
    errors = []
    themes = {t["id"] for t in site["research"]["themes"]}
    seen = set()
    for i, p in enumerate(pubs, 1):
        where = f"publication {i} ({p.get('id', 'no id')})"

        def bad(message):
            errors.append(f"{where}: {message}")

        for key in sorted(set(p) - PUBLICATION_FIELDS):
            bad(f'unknown field "{key}"')
        missing = [key for key in ("id", "title", "authors", "status", "year") if not p.get(key)]
        if missing:
            bad("missing " + ", ".join(missing))
            continue
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", p["id"]):
            bad("id must be lowercase letters, digits and hyphens")
        if p["id"] in seen:
            bad("id is used more than once")
        seen.add(p["id"])
        if p["status"] not in STATUSES:
            bad(f'status must be one of {", ".join(STATUSES)}')
        if not isinstance(p["year"], int):
            bad("year must be a number, without quotes")
        if site["name"] not in p["authors"]:
            bad(f'"{site["name"]}" is not in the author list')
        if "date" in p:
            try:
                date.fromisoformat(p["date"])
            except ValueError:
                bad("date must be written YYYY-MM-DD")
        if p["status"] == "preprint":
            if not p.get("arxiv"):
                bad("a preprint needs an arXiv identifier")
        elif not p.get("venue"):
            bad("missing venue")
        if p["status"] == "online" and "date" not in p:
            bad("an online-first paper needs the date it appeared online")
        if "doi" in p and not re.fullmatch(r"10\.\d{4,9}/\S+", p["doi"]):
            bad("doi should be the bare identifier, for example 10.1214/21-STS842")
        if "arxiv" in p and not re.fullmatch(r"\d{4}\.\d{4,5}", p["arxiv"]):
            bad("arxiv should be the bare identifier, for example 2505.20003")
        for key in ("url", "openreview", "supplement", "code"):
            if key in p and not p[key].startswith("https://"):
                bad(f"{key} must be a full https:// address")
        if "pdf" in p and not p["pdf"].startswith("https://") and not (ROOT / p["pdf"]).is_file():
            bad(f'pdf file not found: {p["pdf"]}')
        if not any(key in p for key in LINK_FIELDS):
            bad("no link given (doi, url, openreview, arxiv, pdf, supplement or code)")
        for topic in p.get("topics", []):
            if topic not in themes:
                bad(f'unknown topic "{topic}" (themes are defined in data/site.json)')
    if errors:
        sys.exit("data/publications.json has problems:\n  " + "\n  ".join(errors))


def newest_first(pubs):
    """Order by year, then by date within the year. Ties keep their order in the file."""
    return sorted(pubs, key=lambda p: (p["year"], p.get("date", "")), reverse=True)


def by_year(pubs):
    """Group consecutive papers under a label: 'Forthcoming' or the year."""
    groups = []
    for p in pubs:
        label = "Forthcoming" if p["status"] == "forthcoming" else str(p["year"])
        if groups and groups[-1][0] == label:
            groups[-1][1].append(p)
        else:
            groups.append((label, [p]))
    return groups


# --------------------------------------------------------------------------
# Small HTML helpers
# --------------------------------------------------------------------------

def esc(text):
    return html.escape(str(text), quote=True)


def unbroken(text):
    """Escape text and keep it on one line: no break at spaces or after a dash."""
    return esc(text).replace(" ", "&nbsp;").replace("–", "–&#8288;")


def long_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def asset(root, path):
    """Path to a file in assets/, with a content hash so browsers pick up changes."""
    digest = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:8]
    return f"{root}{path}?v={digest}"


def link_list(links, class_name):
    # One item per line: the line break between items is where a long row may wrap.
    items = "\n".join(f'<li><a href="{esc(url)}">{esc(label)}</a></li>' for label, url in links)
    return f'<ul class="{class_name}">\n{items}\n</ul>'


# --------------------------------------------------------------------------
# Publications
# --------------------------------------------------------------------------

def authors_html(p, site):
    names = []
    for name in p["authors"]:
        if name == site["name"]:
            mark = ""
            if p.get("corresponding"):
                mark = ('<span class="corresponding" aria-hidden="true">*</span>'
                        '<span class="visually-hidden"> (corresponding author)</span>')
            names.append(f"<strong>{unbroken(name)}</strong>{mark}")
        else:
            names.append(unbroken(name))
    return ", ".join(names) + "."


def venue_html(p):
    if p["status"] == "preprint":
        return f'arXiv preprint arXiv:{esc(p["arxiv"])}, {p["year"]}.'
    line = f'<em>{esc(p["venue"])}</em>'
    if p.get("volume"):
        line += f' {unbroken(p["volume"])}'
        if p.get("issue"):
            line += f'({unbroken(p["issue"])})'
    rest = [unbroken(p[key]) for key in ("pages", "article", "details") if p.get(key)]
    if p["status"] == "published":
        rest.append(str(p["year"]))
    elif p["status"] == "online":
        rest.append(f'published online {unbroken(long_date(p["date"]))}')
    else:
        rest.append("forthcoming")
    return f'{line}, {", ".join(rest)}.'


def publication_links(p, root):
    official = "Proceedings" if p.get("type") == "conference" else "Journal"
    links = []
    if p.get("doi"):
        links.append((official, f'https://doi.org/{p["doi"]}'))
    if p.get("url"):
        links.append((official, p["url"]))
    if p.get("openreview"):
        links.append(("OpenReview", p["openreview"]))
    if p.get("arxiv"):
        links.append(("arXiv", f'https://arxiv.org/abs/{p["arxiv"]}'))
    if p.get("pdf"):
        pdf = p["pdf"]
        links.append(("PDF", pdf if pdf.startswith("https://") else root + pdf))
    if p.get("supplement"):
        links.append(("Supplement", p["supplement"]))
    if p.get("code"):
        links.append(("Code", p["code"]))
    return links


def publication_html(p, site, root, anchor=True):
    anchor_attr = f' id="{esc(p["id"])}"' if anchor else ""
    return (
        f'<li class="pub"{anchor_attr}>\n'
        f'  <p class="pub-title">{esc(p["title"])}</p>\n'
        f'  <p class="pub-authors">{authors_html(p, site)}</p>\n'
        f'  <p class="pub-venue">{venue_html(p)}</p>\n'
        f'  {link_list(publication_links(p, root), "pub-links")}\n'
        f'</li>'
    )


def publication_groups_html(pubs, site, root, prefix):
    rows = []
    for label, group in by_year(pubs):
        heading_id = f"{prefix}-{label.lower()}"
        entries = "\n".join(publication_html(p, site, root) for p in group)
        figures = "" if label == "Forthcoming" else " figures"
        rows.append(
            f'<section class="row year-group" aria-labelledby="{heading_id}">\n'
            f'<h3 class="row-label{figures}" id="{heading_id}">{label}</h3>\n'
            f'<ul class="row-body pub-list">\n{entries}\n</ul>\n'
            f'</section>'
        )
    return "\n".join(rows)


def short_reference(p):
    if p["status"] == "preprint":
        return f'Preprint, {p["year"]}'
    venue = p.get("venue_short") or p["venue"]
    if p["status"] == "forthcoming":
        return f"{venue}, forthcoming"
    return f'{venue}, {p["year"]}'


# --------------------------------------------------------------------------
# Page shell
# --------------------------------------------------------------------------

def page(site, *, path, title, description, main, root, current=None, noindex=False):
    home = root or "./"
    nav_items = []
    for label, target in NAV:
        href = (root + target) or "./"
        here = ' aria-current="page"' if target == current else ""
        nav_items.append(f'<li><a href="{href}"{here}>{label}</a></li>')
    canonical = f'{site["url"]}/{path}'.replace("index.html", "")
    robots = '<meta name="robots" content="noindex">\n' if noindex else (
        f'<link rel="canonical" href="{esc(canonical)}">\n'
        f'<meta property="og:title" content="{esc(title)}">\n'
        f'<meta property="og:description" content="{esc(description)}">\n'
        f'<meta property="og:type" content="website">\n'
        f'<meta property="og:url" content="{esc(canonical)}">\n'
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
{robots}<meta name="theme-color" content="#fbfaf7">
<link rel="icon" href="{root}assets/img/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{root}assets/fonts/cardo-regular.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}assets/fonts/site-sans-regular.woff2" as="font" type="font/woff2" crossorigin>
<script>try{{if(localStorage.getItem("theme")==="dark")document.documentElement.classList.add("dark")}}catch(e){{}}</script>
<link rel="stylesheet" href="{asset(root, "assets/css/style.css")}">
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
<div class="wrap row">
<a class="row-label site-name" href="{home}">{esc(site["name"])}</a>
<nav class="row-body site-nav" aria-label="Primary">
<ul>
{chr(10).join(nav_items)}
</ul>
</nav>
</div>
</header>
<main id="main" class="wrap">
{main}
</main>
<footer class="site-footer" id="contact">
<div class="wrap row">
<h2 class="row-label">Contact</h2>
<div class="row-body">
<address>
<a href="mailto:{esc(site["email"])}">{esc(site["email"])}</a><br>
Office {esc(site["office"])}<br>
{esc(site["department"]["name"])}<br>
{esc(site["institution"]["name"])}, {esc(site["location"])}
</address>
<p class="footer-meta"><span>&copy; {esc(site["name"])}</span>
<button type="button" class="theme-toggle" data-theme-toggle hidden>Dark theme</button></p>
</div>
</div>
</footer>
<script src="{asset(root, "assets/js/main.js")}" defer></script>
</body>
</html>
"""


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------

def home_page(site, pubs):
    root = ""
    native = site.get("name_native")
    native_html = (f' <span class="name-native" lang="{esc(native["lang"])}">{esc(native["text"])}</span>'
                   if native else "")
    portrait = site.get("portrait")
    portrait_html = ""
    if portrait and (ROOT / portrait["src"]).is_file():
        portrait_html = (
            f'<div class="row-label portrait">'
            f'<img src="{esc(portrait["src"])}" alt="{esc(portrait["alt"])}" width="176" height="220">'
            f'</div>\n'
        )
    dept, inst = site["department"], site["institution"]
    bio = "\n".join(f"<p>{esc(paragraph)}</p>" for paragraph in site["bio"])
    profiles = [("Email", f'mailto:{site["email"]}')] + [(p["label"], p["url"]) for p in site["profiles"]]
    themes = "".join(
        f'<li><a href="research/#{esc(t["id"])}">{esc(t["title"])}</a></li>'
        for t in site["research"]["themes"]
    )
    selected = "\n".join(
        publication_html(p, site, root, anchor=False)
        for p in newest_first(pubs) if p.get("selected")
    )
    legend = LEGEND if any(p.get("selected") and p.get("corresponding") for p in pubs) else ""
    person = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": site["name"],
        "jobTitle": site["role"],
        "email": f'mailto:{site["email"]}',
        "url": site["url"] + "/",
        "affiliation": {"@type": "CollegeOrUniversity", "name": inst["name"], "url": inst["url"]},
        "sameAs": [p["url"] for p in site["profiles"]],
    }
    if native:
        person["alternateName"] = native["text"]
    main = f"""<section class="row intro">
{portrait_html}<div class="row-body">
<h1>{esc(site["name"])}{native_html}</h1>
<p class="role">{esc(site["role"])}<br>
<a href="{esc(dept["url"])}">{esc(dept["name"])}</a><br>
<a href="{esc(inst["url"])}">{esc(inst["name"])}</a></p>
{bio}
{link_list(profiles, "inline-links")}
</div>
</section>

<section class="row" id="research" aria-labelledby="research-title">
<h2 class="row-label" id="research-title">Research interests</h2>
<div class="row-body">
<ul class="theme-list">{themes}</ul>
<p class="more"><a href="research/">Research overview</a></p>
</div>
</section>

<section class="row" id="publications" aria-labelledby="publications-title">
<h2 class="row-label" id="publications-title">Selected publications</h2>
<div class="row-body">
<ul class="pub-list">
{selected}
</ul>
{legend}<p class="more"><a href="publications/">All publications</a></p>
</div>
</section>
<script type="application/ld+json">{json.dumps(person, ensure_ascii=False).replace("</", "<" + chr(92) + "/")}</script>"""
    return page(
        site, path="index.html", root=root, current="", main=main,
        title=f'{site["name"]} – {dept["name"].replace("Department of ", "")}, {inst["name"]}',
        description=site["description"],
    )


def research_page(site, pubs):
    root = "../"
    research = site["research"]
    scholar = next((p for p in site["profiles"] if p["label"] == "Google Scholar"), None)
    scholar_html = (f'<p class="more"><a href="{esc(scholar["url"])}">Google Scholar profile</a></p>'
                    if scholar else "")
    # Papers and preprints together, newest first; forthcoming papers lead.
    ordered = sorted(pubs, key=lambda p: p.get("date") or f'{p["year"]}-12-31', reverse=True)
    themes = list(research["themes"])
    if any(not p.get("topics") for p in pubs):
        themes.append({"id": "other", "title": "Other papers", "description": ""})
    rows = []
    for theme in themes:
        if theme["id"] == "other":
            related = [p for p in ordered if not p.get("topics")]
        else:
            related = [p for p in ordered if theme["id"] in p.get("topics", [])]
        refs = "\n".join(
            f'<li><a href="{root}publications/#{esc(p["id"])}">{esc(p["title"])}</a> '
            f'<span class="ref-venue">{unbroken(short_reference(p))}</span></li>'
            for p in related
        )
        refs_html = f'<ul class="ref-list">\n{refs}\n</ul>\n' if related else ""
        description = f'<p>{esc(theme["description"])}</p>\n' if theme["description"] else ""
        rows.append(
            f'<section class="row theme" id="{esc(theme["id"])}" aria-labelledby="{esc(theme["id"])}-title">\n'
            f'<h2 class="row-label" id="{esc(theme["id"])}-title">{esc(theme["title"])}</h2>\n'
            f'<div class="row-body">\n'
            f'{description}'
            f'{refs_html}'
            f'</div>\n'
            f'</section>'
        )
    main = f"""<div class="row page-head">
<div class="row-body">
<h1>Research</h1>
<p class="standfirst">{esc(research["tagline"])}</p>
<p>{esc(research["summary"])}</p>
{scholar_html}
</div>
</div>

{chr(10).join(rows)}"""
    return page(
        site, path="research/index.html", root=root, current="research/", main=main,
        title=f'Research – {site["name"]}',
        description=f'Research areas of {site["name"]}: '
                    + ", ".join(t["title"].lower() for t in research["themes"]) + ".",
    )


def publications_page(site, pubs):
    root = "../"
    ordered = newest_first(pubs)
    papers = [p for p in ordered if p["status"] != "preprint"]
    papers = ([p for p in papers if p["status"] == "forthcoming"]
              + [p for p in papers if p["status"] != "forthcoming"])
    preprints = [p for p in ordered if p["status"] == "preprint"]
    sections = [
        ("papers", "Published and forthcoming papers", papers),
        ("preprints", "Preprints and working papers", preprints),
    ]
    sections = [s for s in sections if s[2]]
    jump = link_list([(heading, f"#{key}") for key, heading, _ in sections], "inline-links")
    body = "\n\n".join(
        f'<div class="row section-head">\n'
        f'<h2 class="row-body" id="{key}">{heading}</h2>\n'
        f'</div>\n'
        f'{publication_groups_html(group, site, root, key)}'
        for key, heading, group in sections
    )
    legend = LEGEND if any(p.get("corresponding") for p in pubs) else ""
    main = f"""<div class="row page-head">
<div class="row-body">
<h1>Publications</h1>
<p>Journal and conference papers, followed by preprints, each in reverse chronological order.</p>
{legend}{jump if len(sections) > 1 else ""}
</div>
</div>

{body}"""
    return page(
        site, path="publications/index.html", root=root, current="publications/", main=main,
        title=f'Publications – {site["name"]}',
        description=f'Published papers, forthcoming papers and preprints by {site["name"]}, '
                    f'with links to journal versions and arXiv.',
    )


def not_found_page(site):
    main = """<div class="row page-head">
<div class="row-body">
<h1>Page not found</h1>
<p>There is nothing at this address. The <a href="/">home page</a> and the
<a href="/publications/">publication list</a> are good places to start.</p>
</div>
</div>"""
    return page(site, path="404.html", root="/", main=main, noindex=True,
                title=f'Page not found – {site["name"]}',
                description="The requested page does not exist.")


def sitemap(site):
    urls = "".join(f'  <url><loc>{site["url"]}/{target}</loc></url>\n' for _, target in NAV)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f'{urls}</urlset>\n')


# --------------------------------------------------------------------------
# Checks on the generated pages
# --------------------------------------------------------------------------

def check_links(outputs):
    """Every relative link must point at a file, and every #fragment at an id."""
    problems = []
    ids = {path: set(re.findall(r'\sid="([^"]+)"', text)) for path, text in outputs.items()}
    for path, text in outputs.items():
        if not path.endswith(".html"):
            continue
        base = (ROOT / path).parent
        for target in re.findall(r'(?:href|src)="([^"]+)"', text):
            target = html.unescape(target)
            if re.match(r"(https?:|mailto:)", target):
                continue
            target, _, fragment = target.partition("#")
            target = target.split("?")[0]
            if target.startswith("/"):
                resolved = ROOT / target.lstrip("/")
            else:
                resolved = (base / target).resolve()
            if resolved.is_dir() or target.endswith("/") or target == "":
                resolved = resolved / "index.html" if target else ROOT / path
            relative = resolved.relative_to(ROOT).as_posix()
            if relative not in outputs and not resolved.is_file():
                problems.append(f"{path}: broken link to {target or '#' + fragment}")
            elif fragment and relative in ids and fragment not in ids[relative]:
                problems.append(f"{path}: no element with id \"{fragment}\" in {relative}")
    return problems


def main():
    site = load("site.json")
    pubs = load("publications.json")["publications"]
    validate(site, pubs)
    outputs = {
        "index.html": home_page(site, pubs),
        "research/index.html": research_page(site, pubs),
        "publications/index.html": publications_page(site, pubs),
        "404.html": not_found_page(site),
        "sitemap.xml": sitemap(site),
        "robots.txt": f'User-agent: *\nAllow: /\n\nSitemap: {site["url"]}/sitemap.xml\n',
    }
    problems = check_links(outputs)
    if problems:
        sys.exit("Link check failed:\n  " + "\n  ".join(problems))

    if "--check" in sys.argv[1:]:
        stale = [path for path, text in outputs.items()
                 if not (ROOT / path).is_file() or (ROOT / path).read_text(encoding="utf-8") != text]
        if stale:
            sys.exit("Out of date (run python3 build.py): " + ", ".join(stale))
        print(f"Up to date: {len(outputs)} files, {len(pubs)} publications, links OK.")
        return

    for path, text in outputs.items():
        target = ROOT / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or target.read_text(encoding="utf-8") != text:
            target.write_text(text, encoding="utf-8")
            print(f"wrote {path}")
    preprints = sum(p["status"] == "preprint" for p in pubs)
    print(f"Done: {len(pubs) - preprints} papers and {preprints} preprints.")


if __name__ == "__main__":
    main()
