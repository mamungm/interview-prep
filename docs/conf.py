# Configuration for the Sphinx documentation build.
# Edit the values marked CHANGE ME after creating your GitHub repository.

project = "My Docs"                      # CHANGE ME
author = "Your Name"                     # CHANGE ME
copyright = "2026, Your Name"            # CHANGE ME

GITHUB_USER = "your-github-username"     # CHANGE ME
GITHUB_REPO = "my-docs"                  # CHANGE ME

extensions = [
    "myst_nb",            # Markdown + executable notebooks
    "sphinx_copybutton",  # copy button on code blocks
    "sphinx_design",      # tabs, cards, grids
]

exclude_patterns = ["_build", "**.ipynb_checkpoints", "Thumbs.db", ".DS_Store"]

# ---- Markdown / math -------------------------------------------------------
myst_enable_extensions = ["dollarmath", "amsmath", "colon_fence", "deflist"]
myst_heading_anchors = 3

# ---- Code execution --------------------------------------------------------
# Every code cell is run on each build. A failing cell fails the build, so
# broken examples are caught in CI instead of by readers.
nb_execution_mode = "force"
nb_execution_raise_on_error = True
nb_execution_timeout = 120
nb_execution_cache_path = "_build/.jupyter_cache"

# ---- Theme -----------------------------------------------------------------
html_theme = "sphinx_book_theme"
html_title = project
html_theme_options = {
    "repository_url": f"https://github.com/{GITHUB_USER}/{GITHUB_REPO}",
    "repository_branch": "main",
    "path_to_docs": "docs",
    "use_repository_button": True,   # "repository" button in the header
    "use_edit_page_button": True,    # "edit this page" -> GitHub
    "use_issues_button": True,       # "open an issue"
    "use_download_button": True,     # download page as .ipynb / .md / .pdf
}
html_static_path = ["_static"]
