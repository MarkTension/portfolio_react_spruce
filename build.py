#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown-it-py==3.0.0", "linkify-it-py==2.0.3", "jinja2==3.1.6", "pygments==2.19.2"]
# ///
"""
Tiny static site generator for marktension.nl.

    uv run build.py                 build the site into public/
    uv run build.py serve           build, serve on http://localhost:8000, rebuild on changes
    uv run build.py new "Title"     create a new draft post in content/posts/

How it works (top to bottom, that's all there is):
  1. read site.toml
  2. read every markdown file in content/ (front matter between +++ lines, TOML)
  3. render pages with the Jinja templates in templates/
  4. copy static/, style.css and site.js into public/
"""

import argparse
import hashlib
import html
import re
import shutil
import sys
import time
import tomllib
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markdown_it import MarkdownIt
from pygments import highlight as pygmentize
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
TEMPLATES = ROOT / "templates"
STATIC = ROOT / "static"
OUT = ROOT / "public"


# ---------------------------------------------------------------- markdown


def highlight_code(code, lang, _attrs):
    """Syntax-highlight fenced code at build time, so the browser needs no JS for it."""
    try:
        lexer = get_lexer_by_name(lang.lower()) if lang else None
    except ClassNotFound:
        lexer = None
    body = pygmentize(code, lexer, HtmlFormatter(nowrap=True)) if lexer else html.escape(code)
    return f"<pre><code>{body}</code></pre>\n"


MD = MarkdownIt("commonmark", {"html": True, "linkify": True, "highlight": highlight_code})
MD.enable(["table", "strikethrough", "linkify"])
MD.linkify.set({"fuzzy_link": False, "fuzzy_email": False})  # only link what starts with http(s)://


def forgive(body: str) -> str:
    """Accept markdown a little looser than the CommonMark spec, outside of code fences."""
    parts = re.split(r"(^```.*?^```[^\n]*$)", body, flags=re.S | re.M)
    for i in range(0, len(parts), 2):
        text = parts[i]
        # "** bold **" with spaces inside the stars is still bold
        text = re.sub(r"\*\*[ \t]*([^\s*][^*\n]*?)[ \t]*\*\*", r"**\1**", text)
        # text right under a line of only HTML (<img ...>, </p>) is a paragraph, not part of that HTML
        text = re.sub(r"^([ \t]*<[^\n]*>[ \t]*\n)(?=[ \t]*[^<\s])", r"\1\n", text, flags=re.M)
        parts[i] = text
    return "".join(parts)


def heading_id(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", html.unescape(text))
    return re.sub(r"[^a-z0-9- ]", "", text.lower()).strip().replace(" ", "-")


def render_markdown(body: str) -> str:
    out = MD.render(forgive(body))

    # ids on headings, so sections can be linked to
    out = re.sub(
        r"<(h[1-6])>(.*?)</\1>",
        lambda m: f'<{m.group(1)} id="{heading_id(m.group(2))}">{m.group(2)}</{m.group(1)}>',
        out,
        flags=re.S,
    )
    # internal links get their trailing slash, which saves a redirect on every click
    out = re.sub(r'href="(/(?:blog|about)(?:/[\w-]+)?)"', r'href="\1/"', out)

    # images written on consecutive lines sit side by side, without a space that could wrap them
    out = re.sub(r"(<img\b[^>]*>)\s+(?=<img\b)", r"\1", out)

    # everything but the first image loads lazily
    seen = 0

    def lazy(m):
        nonlocal seen
        seen += 1
        if seen == 1 or "loading=" in m.group(0):
            return m.group(0)
        return m.group(0).replace("<img", '<img loading="lazy" decoding="async"', 1)

    out = re.sub(r"<img\b[^>]*>", lazy, out)
    out = re.sub(r"<iframe\b(?![^>]*loading=)", '<iframe loading="lazy"', out)
    return out


def strip_markup(text: str) -> str:
    text = re.sub(r"<[^>]*>?", "", text)  # html tags
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # images
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)  # links, keep the text


def summarize(body: str, words=20) -> str:
    """The teaser on the home page: the first words of the post, headings included."""
    body = re.sub(r"^# .*\n", "", body, count=1)
    return " ".join(strip_markup(body).replace("#", "").split()[:words])


def describe(body: str, length=158) -> str:
    """The meta description: the first sentences of the post, headings and code left out."""
    body = re.sub(r"```.*?```", "", body, flags=re.S)
    body = re.sub(r"^#.*$", "", body, flags=re.M)
    text = " ".join(re.sub(r"[*_`]", "", strip_markup(body)).split())
    if len(text) <= length:
        return text
    return text[:length].rsplit(" ", 1)[0].rstrip(",;:-") + "…"


# ---------------------------------------------------------------- content


def parse_front_matter(path: Path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^\+\+\+\s*\n(.*?)\n\+\+\+\s*\n?(.*)$", raw, re.S)
    if not m:
        sys.exit(f"{path}: expected TOML front matter between +++ lines")
    return tomllib.loads(m.group(1)), m.group(2)


class Page:
    """content/<name>.md -> /<name>/"""

    def __init__(self, path: Path):
        self.meta, self.body = parse_front_matter(path)
        self.key = path.stem
        self.title = str(self.meta.get("title", "")).strip()
        self.draft = bool(self.meta.get("draft", False))
        self.content = render_markdown(self.body)
        self.description = str(self.meta.get("description", "")).strip() or describe(self.body)
        self.url = f"/{self.key}/"
        self.image = image_url(self.meta.get("img")) or first_image(self.content)


class Post(Page):
    """content/posts/<nn>_<name>.md -> /blog/<slug>/"""

    def __init__(self, path: Path):
        super().__init__(path)
        self.slug = self.meta.get("slug") or re.sub(r"^\d+_", "", self.key)
        self.url = f"/blog/{self.slug}/"
        self.tags = list(self.meta.get("tags", []))
        self.summary = summarize(self.body)
        self.video = image_url(self.meta.get("video"))
        self.thumb = image_url(self.meta.get("img"))

        # date is "YYYY-MM" or "YYYY-MM-DD" (a single-digit month is fine too)
        date = str(self.meta.get("date", "")).strip()
        if not date and not self.draft:
            sys.exit(f"{path}: a published post needs a date")
        self.year = date[:4]
        y, m, d = ([int(n) for n in date.split("-")] + [1, 1])[:3] if date else (1970, 1, 1)
        self.date = datetime(y, m, d, tzinfo=timezone.utc)


def image_url(name):
    if not name:
        return None
    return name if name.startswith(("/", "http")) else f"/images/{name}"


def first_image(content: str):
    m = re.search(r'<img[^>]+src="(/[^"]+\.(?:webp|png|jpe?g|gif))"', content)
    return m.group(1) if m else None


def slugify(s: str) -> str:
    return re.sub(r"[\W_]+", "-", s.strip().lower()).strip("-")


def load_content(include_drafts=False):
    posts = [Post(p) for p in sorted((CONTENT / "posts").glob("*.md"))]
    pages = [Page(p) for p in sorted(CONTENT.glob("*.md"))]
    if not include_drafts:
        posts = [p for p in posts if not p.draft]
        pages = [p for p in pages if not p.draft]

    # newest first; within a month the higher file number wins
    posts.sort(key=lambda p: (p.date, p.key), reverse=True)

    slugs = [p.slug for p in posts]
    if dupes := {s for s in slugs if slugs.count(s) > 1}:
        sys.exit(f"duplicate post slugs: {', '.join(sorted(dupes))}")

    # related posts: the newest other posts sharing one of this post's first three tags
    for post in posts:
        mine = post.tags[:3]
        post.related = [p for p in posts if p is not post and any(t in mine for t in p.tags)][:3]
        post.related_label = ", ".join(f"[{t}]" for t in mine)
    return posts, pages


# ---------------------------------------------------------------- build


def build(include_drafts=False, dev=False):
    t0 = time.time()
    config = tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))
    base_url = config["base_url"].rstrip("/")
    posts, pages = load_content(include_drafts)

    if OUT.exists():
        shutil.rmtree(OUT, ignore_errors=True)  # tolerate a parallel build (e.g. `serve` running)
    shutil.copytree(STATIC, OUT, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".DS_Store"))

    versions = {}
    for name in ("style.css", "site.js"):
        data = (ROOT / name).read_bytes()
        (OUT / name).write_bytes(data)
        versions[name] = hashlib.md5(data).hexdigest()[:8]

    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=select_autoescape(["html", "xml"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["rfc822"] = lambda d: format_datetime(d) if d else ""
    env.filters["abs"] = lambda url: url if url.startswith("http") else base_url + url
    env.tests["external"] = lambda url: url.startswith("http")
    env.globals.update(site=config, dev=dev, versions=versions, year=datetime.now().year)

    def write(url, template, **ctx):
        is_file = url.endswith((".html", ".xml", ".txt"))
        path = OUT / url.lstrip("/") if is_file else OUT / url.strip("/") / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(env.get_template(template).render(url=url, **ctx), encoding="utf-8")

    # home and /blog/ show the same listing
    tags = list(dict.fromkeys(t for p in posts for t in p.tags))
    years = {}
    for post in posts:
        years.setdefault(post.year, []).append(post)
    listing = dict(posts=posts, years=years, tags=tags)
    write("/", "home.html", title=config["home_title"], description=config["home_description"], **listing)
    write("/blog/", "home.html", title=config["blog_title"], description=config["blog_description"], **listing)

    for post in posts:
        write(post.url, "post.html", page=post)
    for page in pages:
        write(page.url, "page.html", page=page)

    write("/404.html", "404.html", title=f"Page not found - {config['author']}")
    write("/feed.xml", "rss.xml", posts=posts)
    newest = posts[0].date if posts else None
    sitemap = [("/", newest), ("/blog/", newest)]
    sitemap += [(p.url, None) for p in pages]
    sitemap += [(p.url, p.date) for p in posts]
    write("/sitemap.xml", "sitemap.xml", urls=sitemap)
    write("/robots.txt", "robots.txt")

    print(f"built {len(posts)} posts, {len(pages)} pages in {time.time() - t0:.2f}s")


# ---------------------------------------------------------------- serve


def snapshot():
    files = [ROOT / "site.toml", ROOT / "style.css", ROOT / "site.js"]
    for d in (CONTENT, TEMPLATES, STATIC):
        files += [f for f in d.rglob("*") if f.is_file()]
    return {f: f.stat().st_mtime for f in files}


def serve(port, include_drafts):
    import functools
    import http.server
    import threading

    build(include_drafts, dev=True)

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = functools.partial(Quiet, directory=str(OUT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"serving on http://localhost:{port}  (Ctrl+C to stop; rebuilds on save)", flush=True)

    state = snapshot()
    try:
        while True:
            time.sleep(0.5)
            new = snapshot()
            if new != state:
                state = new
                try:
                    build(include_drafts, dev=True)
                except Exception as e:  # keep serving if a template has a typo
                    print(f"build failed: {e}")
    except KeyboardInterrupt:
        server.shutdown()


# ---------------------------------------------------------------- new post


def new_post(title):
    numbers = [int(m.group(1)) for p in (CONTENT / "posts").glob("*.md") if (m := re.match(r"(\d+)_", p.name))]
    slug = slugify(title)
    path = CONTENT / "posts" / f"{max(numbers, default=-1) + 1:02d}_{slug}.md"
    safe_title = title.replace("\\", "\\\\").replace('"', '\\"')
    path.write_text(
        f"""+++
title = "{safe_title}"
slug = "{slug}"
date = "{datetime.now():%Y-%m}"
tags = []
draft = true
+++

# {title}

""",
        encoding="utf-8",
    )
    print(f"created {path.relative_to(ROOT)} (draft = true; remove that line to publish)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build marktension.nl.")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("serve", help="build, serve locally and rebuild on changes")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--drafts", action="store_true", help="include drafts")
    n = sub.add_parser("new", help="create a new post")
    n.add_argument("title")
    ap.add_argument("--drafts", action="store_true", help="include drafts")
    args = ap.parse_args()

    if args.cmd == "serve":
        serve(args.port, args.drafts)
    elif args.cmd == "new":
        new_post(args.title)
    else:
        build(args.drafts)
