# marktension.nl

My site at https://marktension.nl, built by a small Python script (`build.py`).
No framework: the HTML templates, the CSS and the few lines of JS are all here.

## Writing a post

Add a markdown file to `content/posts/` and push to `main`. GitHub Actions builds and deploys it.

```
+++
title = "Title on the home page and in search results"
slug = "the-url-of-the-post"        # https://marktension.nl/blog/the-url-of-the-post/
date = "2026-12"                    # or "2026-12-15"
tags = ["artificial-life", "webgpu"]
img = "some_image.webp"             # optional: share image and hover preview, from static/images/
video = "some_video.webm"           # optional: hover preview on the home page
description = "..."                 # optional: for search results; defaults to the first sentences
+++

# Title shown on the page

Your text...
```

Or let the script create it for you: `uv run build.py new "Title"`

- `draft = true` hides a post. `uv run build.py serve --drafts` shows them locally.
- Posts are ordered by date, and within a month by the number the file name starts with.
- Never change a `slug` after publishing: it is the address Google and other sites link to.

## Previewing locally

```
uv run build.py serve            # http://localhost:8000, rebuilds when you save
uv run build.py serve --drafts   # also show drafts
```

The dependencies are declared at the top of `build.py`; uv installs them automatically.

## Where things are

| What                                      | Where                    |
|-------------------------------------------|--------------------------|
| Titles, tagline, links, albums, analytics | `site.toml`              |
| All styling                               | `style.css`              |
| Topic filter, hover previews (home page)  | `site.js`                |
| `<head>`: SEO tags, analytics             | `templates/base.html`    |
| Home page                                 | `templates/home.html`    |
| A single post                             | `templates/post.html`    |
| About page (text in `content/about.md`)   | `templates/page.html`    |
| Images, fonts, favicon, CNAME             | `static/` (copied as-is) |

Templates are plain HTML with [Jinja](https://jinja.palletsprojects.com/templates/) tags:
`{{ page.title }}`, `{% for post in posts %}...{% endfor %}`, `{% if ... %}`.

## Deploying

`.github/workflows/deploy.yaml` builds the site and publishes it to GitHub Pages on every
push to `main`. In the repository settings, Pages > Source must be set to "GitHub Actions".

## TODO

- add stuff to music bandcamp
- GA and react GA. Why is it not uploading?
- add more posts
  - Markdown blog in react
  - NCA music?
  - blogpost about boids behaving as physarum!
- Add my email at more places to let people reach out
- display recent article titles on the landing
- maybe the spheres project i worked with at hypothetic
