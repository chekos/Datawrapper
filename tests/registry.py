"""The test suite's list of chart classes, with the files each one should have.

The classes themselves come from ``datawrapper.charts.registry``, the same list
``get_chart`` reads. Everything else here is worked out from the class name, so
adding a class to the package list is enough to put it under every cross-chart
test and every check in ``tests/unit/test_chart_class_contract.py``.

The naming rules are:

* sample folder: the class name in lower snake case, without ``Chart``,
  ``Plot`` or ``Map`` (``StackedBarChart`` is ``stacked_bar``, ``ScatterPlot``
  is ``scatter``, ``ChoroplethMap`` is ``choropleth``);
* docs page: the same name with dashes and a plural ending
  (``stacked-bar-charts.md``, ``scatter-plots.md``, ``choropleth-maps.md``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from datawrapper.charts.base import BaseChart
from datawrapper.charts.registry import CHART_CLASSES

REPO_ROOT = Path(__file__).parent.parent
SAMPLES_DIR = REPO_ROOT / "tests" / "samples"
CHART_DOCS_DIR = REPO_ROOT / "docs" / "user-guide" / "charts"


@dataclass(frozen=True)
class ChartEntry:
    """One chart class and the files the project expects it to have.

    Attributes:
        chart_type: The Datawrapper type string, such as ``"d3-bars"``.
        chart_class: The class that handles that type.
    """

    chart_type: str
    chart_class: type[BaseChart]

    @property
    def name(self) -> str:
        """The class name, such as ``"BarChart"``."""
        return self.chart_class.__name__

    @property
    def stem(self) -> str:
        """The class name in lower snake case without ``Chart``, ``Plot`` or ``Map``.

        Example:
            >>> from datawrapper.charts import StackedBarChart
            >>> ChartEntry("d3-bars-stacked", StackedBarChart).stem
            'stacked_bar'
        """
        base = re.sub(r"(Chart|Plot|Map)$", "", self.name)
        return re.sub(r"(?<!^)(?=[A-Z])", "_", base).lower()

    @property
    def sample_dir(self) -> Path:
        """The folder under ``tests/samples`` that holds this class's samples."""
        return SAMPLES_DIR / self.stem

    @property
    def sample_folder(self) -> str:
        """The sample folder name, such as ``"multiple_column"``."""
        return self.stem

    @property
    def docs_page(self) -> Path:
        """The expected page under ``docs/user-guide/charts``.

        Example:
            >>> from datawrapper.charts import ScatterPlot
            >>> ChartEntry("d3-scatter-plot", ScatterPlot).docs_page.name
            'scatter-plots.md'
        """
        endings = {"Plot": "plots", "Map": "maps"}
        suffix = next(
            (s for end, s in endings.items() if self.name.endswith(end)), "charts"
        )
        return CHART_DOCS_DIR / f"{self.stem.replace('_', '-')}-{suffix}.md"


ENTRIES: list[ChartEntry] = [ChartEntry(t, c) for t, c in CHART_CLASSES.items()]
"""Every registered chart class, in registry order."""

CLASSES: list[type[BaseChart]] = [e.chart_class for e in ENTRIES]
"""Just the classes, for tests that loop over every chart."""

SAMPLE_CLASSES: dict[str, type[BaseChart]] = {
    e.sample_folder: e.chart_class for e in ENTRIES
}
"""Sample folder name to class, for tests that read ``tests/samples``."""

CLASS_NAMES: list[str] = [e.name for e in ENTRIES]
"""Just the class names, for tests that write them into generated code."""
