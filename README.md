# My Docs

Documentation site built with Sphinx and MyST-NB. Sources are Markdown files
with executable code cells and LaTeX math. CI runs every code cell and deploys
to GitHub Pages.

## Quick start

```bash
pip install -r requirements.txt
make html
```

## Setup after pushing to GitHub

1. Edit `GITHUB_USER`, `GITHUB_REPO`, `project`, and `author` in `docs/conf.py`.
2. In the repo, go to Settings, then Pages, and set Source to **GitHub Actions**.
3. Push to `main`. The site appears at `https://<user>.github.io/<repo>/`.

## Layout

```
docs/
  conf.py              Sphinx config
  index.md             Home page and top-level table of contents
  chapter_*/           One folder per chapter, one .md file per section
.github/workflows/     Build, test code cells, deploy; also runs weekly
Makefile               make html | make live | make clean
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow.
