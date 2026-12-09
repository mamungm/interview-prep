.PHONY: html clean live

# -E -a: always rebuild every page. The sidebar menu is rendered into every page,
# so an incremental build leaves unchanged pages with a stale, inconsistent menu.
html:
	python -m sphinx -b html docs docs/_build/html -E -a -W --keep-going

# Rebuild and serve on http://localhost:8000 when files change (needs: pip install sphinx-autobuild)
live:
	sphinx-autobuild docs docs/_build/html --port 8000

clean:
	rm -rf docs/_build
