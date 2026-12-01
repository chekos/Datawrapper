import os
import sys

import datawrapper

sys.path.insert(0, os.path.abspath(".."))
sys.path.insert(0, os.path.abspath("_ext"))

extensions = [
    "sphinx.ext.autosectionlabel",
    "sphinx.ext.autodoc",
    "sphinx.ext.intersphinx",
    "sphinx.ext.viewcode",
    "sphinx.ext.napoleon",
    "sphinx.ext.autosummary",
    "myst_parser",
    "parameter_table",
    "enum_table",
]

templates_path = ["_templates"]
source_suffix = [".rst", ".md"]
master_doc = "index"

project = "Datawrapper"
copyright = "2023, Sergio Sánchez Zavala"
author = "Sergio Sánchez Zavala"

version = datawrapper.__version__
release = datawrapper.__version__

language = "en"
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

pygments_style = "sphinx"

html_static_path = ["static"]
html_theme = "sphinx_rtd_theme"
html_title = "datawrapper"

autodoc_member_order = "groupwise"
# pydantic's own model_json_schema docstring is not valid reStructuredText, and it
# is repeated on every chart class that inherits it.
autodoc_default_options = {"exclude-members": "model_json_schema"}
autosummary_generate = True

# Every chart page has a "Reference" heading, so section labels need the page name.
autosectionlabel_prefix_document = True

# Let Markdown pages link to headings with [text](page.md#heading-name).
myst_heading_anchors = 3
# The changelog repeats headings such as "Added" under every release.
suppress_warnings = ["autosectionlabel.changelog"]

# colorbrewer2.org is a single-page app, so the link checker cannot find its anchors.
linkcheck_anchors_ignore_for_url = [r"https://colorbrewer2\.org/"]
