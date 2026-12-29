.PHONY: html pdf clean live

# -E -a: always rebuild every page. The sidebar menu is rendered into every page,
# so an incremental build leaves unchanged pages with a stale, inconsistent menu.
html:
	python -m sphinx -b html docs docs/_build/html -E -a -W --keep-going

# PDF of the whole site -> docs/_build/latex/*.pdf (needs XeLaTeX + Roboto + JetBrains Mono)
pdf:
	python -m sphinx -b latex docs docs/_build/latex -E -a $(SPHINXOPTS)
	$(MAKE) -C docs/_build/latex
	# Publish it next to the HTML, where the home page's download button looks.
	mkdir -p docs/_build/html
	cp docs/_build/latex/mydocs.pdf docs/_build/html/

# Rebuild and serve on http://localhost:8000 when files change (needs: pip install sphinx-autobuild)
live:
	sphinx-autobuild docs docs/_build/html --port 8000

clean:
	rm -rf docs/_build
