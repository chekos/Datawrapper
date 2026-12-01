# Upgrading

This page lists the changes in the next release that can affect code you already
have. The [changelog](../changelog.md) has the complete list.

## Changes that can break your code

### Columns without a header are called `X.1`, `X.2`

When the data of a fetched chart has a column with no header, it used to be called
`Unnamed: 0` (pandas' name for it). It is now `X.1`, then `X.2` and so on, the names
Datawrapper itself uses in a chart's settings.

**What to do:** if you pick such a column by name, as in `chart.data["Unnamed: 0"]`,
use `chart.data["X.1"]`. A column that really is called `Unnamed: 3` keeps its name.

More in [Working with chart data](chart-data.md#columns-without-a-header).

### A fetched chart keeps the text of its data

`get_chart()` and `get()` on the chart classes no longer let pandas guess the types of
your data. Cells keep the text Datawrapper has, so a code such as `05001` stays
`05001`, and only empty cells count as missing. `update()` uploads that data again, so
saving a chart no longer changes it.

**What to look for:** a column that holds `NA`, `-`, values padded with spaces or
codes with leading zeros now arrives as text, so arithmetic on it raises an error. A
column of clean numbers is still numeric, but a number can come back written another
way (`20.50` as `20.5`); the chart is drawn the same.

**What to do:** convert the column when you need numbers:

```python
values = pd.to_numeric(chart.data["population"], errors="coerce")
```

`Datawrapper.get()` on a data URL is not affected. More in
[Working with chart data](chart-data.md#the-data-keeps-its-text).

### A new chart gets your team's and theme's footer and logo

A chart created from code used to turn off the logo, "Get the data", the download
buttons and the embed button unless you set them. That overrode the defaults your team
and theme apply to charts made in the editor. Now a setting you do not set is left out,
so the team's and theme's defaults apply.

**What to look for:** a chart made from code may now show a logo, a "Get the data"
link or download buttons that it did not before.

**What to do:** to keep one off, set it to `False`:

```python
chart = dw.BarChart(title="...", data=data, logo=False, get_the_data=False)
```

Charts you fetch with `get_chart()` keep the settings they have. The settings are
`logo` (with `logo_id`), `get_the_data`, `download_image`, `download_pdf`,
`download_svg` and `embed`.

## Other changes you may notice

- **Multiple-column charts load as `MultipleColumnChart`.** `get_chart()` used to fall
  back to the generic `BaseChart` for them.
- **Settings the library does not model are kept** when you save a fetched chart.
  Before, saving could reset the number formatting under "Describe", switch
  `sharing.auto` off, and drop publish settings such as `edit-in-datawrapper`.
- **Color and grouping flags stay as they were.** `color-by-column` and
  `group-by-column` were switched on whenever a chart had a color map or a grouping
  column, which changed how some charts were drawn. They are now read and written back
  as stored. The bar, column, scatter, arrow, stacked bar and multiple column charts
  have a `color_by_column` setting, and the bar, arrow and stacked bar charts a
  `group_by_column` setting. Charts built in code behave as before.
- **A multiple-column chart keeps its y grid** when you save a fetched chart.
- **Annotations stored with text or decimal numbers** (an opacity of `"10"`, an offset of
  `-29.5`) no longer stop a fetched chart from being saved.
- **Column number formats are sent** when you create or update a chart.
- **A chart with no data can be fetched.** It comes back with an empty table.
- **Data separated by semicolons, tabs or pipes** can be read, not only commas.

## New

- **Exports:** `theme` renders an export with another theme, `height="auto"` lets
  Datawrapper size the height, `unit` and `mode` are available, `sizes_own_height`
  tells you which charts size themselves, and `export_variants` makes several sizes in
  one call. See [Exporting charts](exporting.md).
- **Data:** `ChartDataReader` reads chart data, and `Datawrapper` takes an optional
  `data_reader`. See [Working with chart data](chart-data.md).

## New requirements

The package now depends on `clevercsv` to guess the delimiter of chart data, and on
`chardet` below version 6 and `regex`, which it needs. The `rich` and
`exceptiongroup` packages are no longer required.
