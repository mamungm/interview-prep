.PHONY: html clean live

html:
	python -m sphinx -b html docs docs/_build/html -W --keep-going

# Rebuild and serve on http://localhost:8000 when files change (needs: pip install sphinx-autobuild)
live:
	sphinx-autobuild docs docs/_build/html --port 8000

clean:
	rm -rf docs/_build
