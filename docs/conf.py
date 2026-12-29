# Configuration for the Sphinx documentation build.
# Edit the values marked CHANGE ME after creating your GitHub repository.

import os

project = "My Docs"                      # CHANGE ME
author = "Your Name"                     # CHANGE ME
copyright = "2026, Your Name"            # CHANGE ME

GITHUB_USER = "your-github-username"     # CHANGE ME
GITHUB_REPO = "my-docs"                  # CHANGE ME

extensions = [
    "myst_nb",            # Markdown + executable notebooks
    "sphinx_copybutton",  # copy button on code blocks
    "sphinx_design",      # tabs, cards, grids
    "sphinxcontrib.mermaid",
    "sphinxcontrib.rsvgconverter",
]

myst_fence_as_directive = ["mermaid"]
mermaid_fullscreen = False

# CI only: browser options for the Mermaid CLI, which draws diagrams for the PDF.
if os.environ.get("MERMAID_PUPPETEER_CONFIG"):
    mermaid_params = ["-p", os.environ["MERMAID_PUPPETEER_CONFIG"]]

# Draw diagrams at their natural size instead of stretching them to the page.
mermaid_init_config = {
    "startOnLoad": False,
    **{kind: {"useMaxWidth": False}
       for kind in ("flowchart", "sequence", "class", "state", "er", "gantt",
                    "journey", "pie", "mindmap", "timeline", "block", "xyChart")},
}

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
    "pygments_light_style": "friendly",  # code colours used by d2l-en
    "repository_url": f"https://github.com/{GITHUB_USER}/{GITHUB_REPO}",
    "repository_branch": "main",
    "path_to_docs": "docs",
    "use_repository_button": True,   # "repository" button in the header
    "use_edit_page_button": True,    # "edit this page" -> GitHub
    "use_issues_button": True,       # "open an issue"
    "use_download_button": True,     # download page as .ipynb / .md / .pdf
}
html_static_path = ["_static"]
html_css_files = [
    "https://fonts.googleapis.com/css2?family=Roboto:ital,wght@0,400;0,500;0,700;1,400&display=swap",
    "custom.css",     # wider main text column
    "d2l-look.css",   # d2l-en look and feel
]


# ---- Home page download button ---------------------------------------------
# The theme's ".pdf" button prints the current page. On the home page, make it
# download the PDF of the whole site instead (built by `make pdf`).
def _link_site_pdf(app, pagename, templatename, context, doctree):
    if pagename != app.config.root_doc:
        return
    for group in context.get("header_buttons", []):
        for button in group.get("buttons", []):
            if button.get("label") == "download-pdf-button":
                button["javascript"] = (
                    "var a=document.createElement('a');"
                    "a.href='mydocs.pdf';a.download='mydocs.pdf';a.click()"
                )
                button["tooltip"] = "Download the whole site as PDF"


def setup(app):
    # Priority above 500, so the theme has already added its buttons.
    app.connect("html-page-context", _link_site_pdf, priority=900)


# ---- PDF (LaTeX) -----------------------------------------------------------
# Needs XeLaTeX and the fonts installed on this machine:
#   brew install --cask font-roboto font-jetbrains-mono
latex_engine = "xelatex"
latex_elements = {
    # Blue headings, matching docs/_static/d2l-look.css
    "sphinxsetup": "TitleColor={HTML}{1976D2}",
    "fontpkg": r"""
% XeLaTeX finds no bold face in this Roboto install, so thicken the regular one.
\setmainfont[AutoFakeBold=3]{Roboto}
\setsansfont[AutoFakeBold=3]{Roboto}
\setmonofont[Scale=0.85, Ligatures=NoCommon]{JetBrains Mono}
""",
    "preamble": r"""
% Blue chapter titles (sphinxsetup's TitleColor only reaches the sections).
\makeatletter
\ChNameVar{\raggedleft\normalsize\py@HeaderFamily\color{TitleColor}}
\ChNumVar{\raggedleft\Large\py@HeaderFamily\color{TitleColor}}
\ChTitleVar{\raggedleft\Large\py@HeaderFamily\color{TitleColor}}
\makeatother
\definecolor{inlinecodebg}{HTML}{EEF0F3}
\definecolor{inlinecodefg}{HTML}{B4234A}
\newsavebox{\inlinecodebox}
% Shade short inline code with a background; long snippets stay unshaded
% (colored text only) so they can still wrap instead of overflowing the line.
\protected\def\sphinxcode#1{%
  \savebox{\inlinecodebox}{\texttt{\color{inlinecodefg}#1}}%
  \ifdim\wd\inlinecodebox>0.4\linewidth
    \texttt{\color{inlinecodefg}#1}%
  \else
    {\setlength{\fboxsep}{1.2pt}\colorbox{inlinecodebg}{\usebox{\inlinecodebox}}}%
  \fi}
""",
}
