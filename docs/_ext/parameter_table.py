"""Custom Sphinx extension for generating parameter tables from Pydantic models."""

import importlib
from typing import Any

from docutils import nodes
from docutils.statemachine import StringList
from pydantic import BaseModel
from sphinx.application import Sphinx
from sphinx.util.docutils import SphinxDirective

from parameter_format import split_fields, table_lines


class ParameterTableDirective(SphinxDirective):
    """Directive to generate a parameter table from a Pydantic model class.

    A chart class gets two tables: its own settings, then a collapsed list of the
    settings every chart has. Other models get one table.
    """

    required_arguments = 1  # The fully qualified class path
    optional_arguments = 0
    has_content = False

    def run(self) -> list[nodes.Node]:
        """Generate the parameter table.

        Returns:
            The nodes of the table or tables, or one error message.

        Example:
            ``.. parameter-table:: datawrapper.charts.BarChart``
        """
        class_path = self.arguments[0]
        try:
            module_path, class_name = class_path.rsplit(".", 1)
            cls = getattr(importlib.import_module(module_path), class_name)
        except (ValueError, ImportError, AttributeError) as e:
            return [self._error(f"Failed to import class '{class_path}': {e}")]
        if not issubclass(cls, BaseModel):
            return [self._error(f"Class '{class_path}' is not a Pydantic BaseModel")]

        own, shared = split_fields(cls)
        result = self._parse_table(table_lines(own)) if own else []
        if shared:
            summary = f"Settings every chart has ({len(shared)})"
            result.append(
                nodes.raw(
                    "",
                    f'<details class="parameter-details"><summary>{summary}</summary>',
                    format="html",
                )
            )
            result.extend(self._parse_table(table_lines(shared)))
            result.append(nodes.raw("", "</details>", format="html"))
        return result

    def _error(self, message: str) -> nodes.Node:
        """Report a problem with the directive.

        Args:
            message: What went wrong.

        Returns:
            The error message node.

        Example:
            ``self._error("No such class")``
        """
        return self.state_machine.reporter.error(
            message, nodes.literal_block("", ""), line=self.lineno
        )

    def _parse_table(self, lines: list[str]) -> list[nodes.Node]:
        """Turn reStructuredText lines into docs nodes.

        Args:
            lines: The lines of a table.

        Returns:
            The parsed nodes.

        Example:
            ``self._parse_table(table_lines(fields))``
        """
        rst_lines = StringList()
        for i, line in enumerate(lines):
            rst_lines.append(line, "<parameter-table>", i)
        node = nodes.section()
        node.document = self.state.document
        self.state.nested_parse(rst_lines, self.content_offset, node)
        return node.children


def setup(app: Sphinx) -> dict[str, Any]:
    """Setup the Sphinx extension.

    Args:
        app: The Sphinx application.

    Returns:
        Facts about the extension that Sphinx reads.

    Example:
        Listing ``"parameter_table"`` in ``extensions`` in ``conf.py`` calls this.
    """
    app.add_directive("parameter-table", ParameterTableDirective)

    return {
        "version": "0.1",
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
