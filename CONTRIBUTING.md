# Contributing

## Local setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make html          # output in docs/_build/html
open docs/_build/html/index.html
```

## Adding a section

1. Copy `docs/chapter_intro/getting-started.md` to a new file in the right chapter folder.
2. Add the filename (without `.md`) to that chapter's `index.md` toctree.
3. Run `make html`. The build fails if any code cell errors or Sphinx warns.
4. Open a pull request. CI rebuilds the site and runs every code cell.

## Rules

- Follow `docs/chapter_guide/style.md`.
- Keep cells deterministic and fast (under about 2 minutes per page).
- Pin new dependencies in `requirements.txt`.
- Never commit `docs/_build/`.
