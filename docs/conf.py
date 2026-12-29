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
    "reference_settings",
    "gallery_pages",
    "llms_text",
]

templates_path = ["_templates"]
source_suffix = [".rst", ".md"]
master_doc = "index"

project = "Datawrapper"
copyright = "2023, Sergio Sánchez Zavala and Ben Welsh"
author = "Sergio Sánchez Zavala"

version = datawrapper.__version__
release = datawrapper.__version__

language = "en"
exclude_patterns = ["agents", "_build", "Thumbs.db", ".DS_Store"]

pygments_style = "sphinx"

html_static_path = ["static"]
html_theme = "sphinx_rtd_theme"
html_title = "datawrapper"

autodoc_member_order = "groupwise"
# The chart classes are pydantic models, so every one inherits dozens of pydantic
# methods (model_dump, copy, json, ...). Leave them out so the library's own methods
# and settings are easy to find. model_json_schema is also not valid reStructuredText.
_PYDANTIC_NAMES = [
    "construct",
    "copy",
    "dict",
    "from_orm",
    "json",
    "model_computed_fields",
    "model_config",
    "model_construct",
    "model_copy",
    "model_dump",
    "model_dump_json",
    "model_extra",
    "model_fields",
    "model_fields_set",
    "model_json_schema",
    "model_parametrized_name",
    "model_post_init",
    "model_rebuild",
    "model_validate",
    "model_validate_json",
    "model_validate_strings",
    "parse_file",
    "parse_obj",
    "parse_raw",
    "schema",
    "schema_json",
    "update_forward_refs",
    "validate",
]
autodoc_default_options = {"exclude-members": ", ".join(_PYDANTIC_NAMES)}
autosummary_generate = True

# Every chart page has a "Reference" heading, so section labels need the page name.
autosectionlabel_prefix_document = True

# Let Markdown pages link to headings with [text](page.md#heading-name).
myst_heading_anchors = 3
# The changelog repeats headings such as "Added" under every release.
suppress_warnings = ["autosectionlabel.changelog"]

# colorbrewer2.org is a single-page app, so the link checker cannot find its anchors.
linkcheck_anchors_ignore_for_url = [r"https://colorbrewer2\.org/"]

# Datawrapper's account pages need a sign-in, so the link checker cannot open them.
linkcheck_ignore = [r"https://app\.datawrapper\.de/account/"]
