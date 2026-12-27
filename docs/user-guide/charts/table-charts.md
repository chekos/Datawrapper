# TableChart

A table shows the rows of your data as they are, so readers can search, sort and page through them to find what they care about.

## A simple example

The block below lists a few libraries and how many books each one lends. Setting `sort_by` puts the busiest library first, and `searchable` adds a search box.

```python
import pandas as pd
import datawrapper as dw

chart = dw.TableChart(
    title="Books lent last year",
    data=pd.DataFrame(
        {
            "Library": ["Harbor", "Central", "Hillside"],
            "Loans": [41200, 98700, 23500],
        }
    ),
    sort_by="Loans",
    searchable=True,
)
chart.create()
```

The chart this code makes:

<iframe title="Books lent last year" aria-label="Table" id="datawrapper-chart-Olvvr" src="https://datawrapper.dwcdn.net/Olvvr/1/" scrolling="no" frameborder="0" style="width: 0; min-width: 100% !important; border: none; margin-bottom: 20px" height="400" data-external="1"></iframe><script type="text/javascript">window.addEventListener("message",function(a){if(void 0!==a.data["datawrapper-height"]){var e=document.querySelectorAll("iframe");for(var t in a.data["datawrapper-height"])for(var r,i=0;r=e[i];i++)if(r.contentWindow===a.source){var d=a.data["datawrapper-height"][t]+"px";r.style.height=d}}});</script>

## A detailed example

This table compares five branches of a made-up library system with the citywide average. It draws loans as bars, joins three years of visits into one small line chart, colors the change in visits with a heatmap and keeps the average at the bottom.

```python
import pandas as pd
import datawrapper as dw

data = pd.DataFrame(
    {
        "Branch": [
            "Central",
            "Harbor",
            "Eastgate",
            "Riverside",
            "Hillside",
            "Citywide average",
        ],
        "Area": ["Downtown", "Waterfront", "East", "Waterfront", "North", ""],
        "Loans": [98700, 41200, 35100, 30500, 23500, 45800],
        "2022": [210, 88, 70, 74, 61, 101],
        "2023": [228, 90, 79, 72, 57, 105],
        "2024": [241, 97, 86, 73, 52, 110],
    }
)
data["Change (%)"] = (data["2024"] / data["2022"] - 1) * 100

chart = dw.TableChart(
    title="How the library branches compare",
    intro="Loans in 2024, visits in thousands and the change in visits since 2022",
    source_name="Made-up data for this example",
    data=data,
    sort_by="Loans",
    searchable=True,
    first_column_is_sticky=True,
    header=dw.TableHeader(
        style=dw.TableTextStyle(color="#333333", background="#f2f2f2"),
    ),
    columns=[
        dw.TableColumn(column="Area", background_colors={"Waterfront": "#d9edf7"}),
        dw.TableColumn(
            column="Loans",
            format="0,0",
            bar=dw.TableBar(
                color="#1d81a2",
                color_by="Branch",
                category_colors={"Citywide average": "#999999"},
            ),
        ),
        *[
            dw.TableColumn(
                column=year,
                mini_chart=dw.MiniLine(title="Visits, 2022-2024", height=30),
            )
            for year in ["2022", "2023", "2024"]
        ],
        dw.TableColumn(column="Change (%)", format="+0.0", heatmap=True),
    ],
    rows=[
        dw.TableRow(
            row=5,
            style=dw.TableTextStyle(bold=True),
            border_top="2px",
            move_to="bottom",
        ),
    ],
    heatmap=dw.TableHeatmap(colors=["#f4a582", "#f7f7f7", "#92c5de"], range_center=0),
    legend=dw.TableLegend(title="Change in visits (%)", format="+0"),
)
chart.create()
```

The parts that work together:

- `sort_by` puts the branch with the most loans first, and `move_to="bottom"` takes the average out of that order. `row=5` is its position in the data, counting from 0.
- The bar colors follow the `Branch` column, so only the average's bar is gray.
- All three year columns get the same `MiniLine`, so Datawrapper joins them into one chart.
- `range_center=0` gives the middle color to no change, so falls and rises get different colors.

## The data

A table takes any set of columns. Each column of your data is a column of the table, and each row is a row, in the order you give them until the table is sorted. The column names become the header.

A table loaded with `get_chart()` keeps every row, blank ones too, and the text of every cell. A column is read as numbers only when they write back as the same text, so a column holding `Inf` or `20.50` is read as text, and a column of whole numbers with empty cells has pandas' `Int64` type.

`sort_by` must name a column of your data.

Names are checked against the table Datawrapper draws. Computed columns and header cells retyped in Datawrapper count as columns too. When the chart swaps rows and columns (`transpose`), or does not read the first row as column names (the `horizontal-header` data setting is off, so Datawrapper names the columns `X.1`, `X.2`), column names, row numbers and `sort_by` are not checked.

Set `first_row_is_header` when the first row of the data is a second row of column names.

## Key settings

| Setting | What it does |
| --- | --- |
| `pagination` | Splits a long table into pages. On by default. |
| `pagination_position` | Where the page buttons sit: `"top"` (default), `"bottom"` or `"both"`. |
| `per_page` | How many rows each page holds. 20 by default. |
| `searchable` | Adds a search box. |
| `sort_table` | Lets readers sort by clicking a column's name. |
| `sort_by` | The column the table is sorted by when it opens. Setting it turns on `sort_table`. |
| `sort_direction` | `"desc"` (largest first, default) or `"asc"`. |
| `show_rank` | Adds a column that numbers the rows. |
| `striped` | Shades every other row. |
| `compact_mode` | Fits more rows into less space. |
| `mobile_fallback` | Shows each row as a card on phones. |
| `markdown` | Reads the text in cells as Markdown. |
| `merge_empty_cells` | Joins a text cell with the empty cells to its right. |
| `first_column_is_sticky` | Keeps the first column in view when the table scrolls sideways. |
| `first_row_is_header` | Treats the first row of the data as a second header row. |
| `show_header` | Shows the row of column names. On by default. |
| `header` | The text style and borders of the header row, as a `TableHeader`. |

The header's text style is a `TableTextStyle`: `bold`, `italic`, `underline`, `color`, `background` and `font_size` (a multiple of the table's text size, so `1.1` is 110 percent). Settings you leave out keep Datawrapper's defaults for headers: bold, not italic, at 110 percent.

Text colors, background colors and line colors are text, such as `"#c71e1d"`. Datawrapper does not look palette numbers up there, so a number raises an error. Palette numbers work for category colors (`background_colors` and `text_colors`), bar colors and mini chart colors. A number already saved on a chart is kept as it is.

```python
chart = dw.TableChart(
    data=pd.DataFrame({"Library": ["Harbor"], "Loans": [41200]}),
    header=dw.TableHeader(
        style=dw.TableTextStyle(color="#ffffff", background="#333333"),
        border_bottom="1px",
    ),
)
```

## Column settings

Give `columns` a list of `TableColumn` objects, one for each column you want to change. Columns you leave out look as Datawrapper draws them on its own, and so does every setting you leave out of an entry.

```python
chart = dw.TableChart(
    data=pd.DataFrame(
        {
            "Country": [":fr: France", ":jp: Japan"],
            "Region": ["Europe", "Asia"],
            "Change": [1.25, -0.5],
        }
    ),
    columns=[
        dw.TableColumn(column="Country", flag_style="circle", width=0.4),
        dw.TableColumn(column="Region", background_colors={"Asia": "#ffcf90"}),
        dw.TableColumn(
            column="Change",
            format="+0.0",
            style=dw.TableTextStyle(bold=True),
            sortable=False,
        ),
    ],
)
```

| Setting | What it does |
| --- | --- |
| `column` | The name of the column in the data. Required. |
| `style` | A `TableTextStyle` for the column's text. |
| `alignment` | `"auto"`, `"left"`, `"center"` or `"right"`. |
| `alignment_vertical` | `"top"`, `"middle"` or `"bottom"`. |
| `format` | A [number or date format](https://www.datawrapper.de/docs/custom-number-formats-that-you-can-display-in-datawrapper). |
| `width`, `fixed_width` | The column's share of the table's width, above 0 and at most 1. Setting `width` to `None` returns the column to an automatic width. |
| `min_width` | The narrowest the column can be, in pixels. Counts only with a fixed width. |
| `border_left`, `border_left_color` | A line left of the column: `"none"`, `"1px"`, `"2px"` or `"3px"`. The color alone draws nothing. |
| `show_on_mobile`, `show_on_desktop` | Hide the column on phones or wide screens. |
| `sortable` | Whether readers can sort by this column. |
| `replace_flags`, `flag_style` | Draw country codes such as `:fr:` as flags: `"1x1"`, `"4x3"` or `"circle"`. Text columns only. |
| `use_category_colors`, `color_by`, `background_colors`, `text_colors` | Color cells by category. |
| `heatmap` | Colors the column's numbers with the table's heatmap. See [Heatmaps and legends](#heatmaps-and-legends). |
| `bar` | A `TableBar`, to draw the column's numbers as bars. See [Bars in cells](#bars-in-cells). |
| `mini_chart` | A `MiniLine` or `MiniColumn`, to draw several columns of numbers as one small chart. See [Mini charts](#mini-charts). |

Some settings only work when a switch is on, so giving them turns the switch on: `width` turns on `fixed_width`, `flag_style` turns on `replace_flags`, and `color_by`, `background_colors` and `text_colors` turn on `use_category_colors`. A switch you give yourself is left as you gave it. Colors with no `color_by` follow the column's own values. Adding the first color to an empty color map in place also turns the switch on, unless you set the switch. `min_width` turns nothing on.

A `format` changes number and date columns, not text. With no format, numbers are drawn with no decimal places. A format with `%` reads the number as already a percentage, so `12` is drawn as `12%`.

Datawrapper trims the spaces around the names in your data's header, so give names without them: `"Loans"` for a column named `" Loans"`. A column name that is not in your data, or listed twice, raises an error, when you set it or when you save. A table read from Datawrapper loads even when it holds settings for a column that is no longer there, and `sort_by` may name it.

## Bars in cells

Give a number column a `TableBar` to draw its numbers as bars. `TableBar()` with nothing set draws Datawrapper's default bars.

```python
chart = dw.TableChart(
    data=pd.DataFrame(
        {
            "Library": ["Harbor", "Central", "Hillside"],
            "Loans": [41200, 98700, 23500],
            "Change": [1200, -3400, 800],
        }
    ),
    columns=[
        dw.TableColumn(
            column="Loans",
            bar=dw.TableBar(
                style="slim",
                category_colors={"Central": "#c71e1d"},
                color_by="Library",
            ),
        ),
        dw.TableColumn(column="Change", bar=dw.TableBar(negative_color="#c71e1d")),
    ],
)
```

| Setting | What it does |
| --- | --- |
| `color` | The color of the bars. |
| `negative_color` | The color of the bars for numbers below zero. |
| `style` | `"normal"` puts the number on the bar; `"slim"` puts it above a thin bar. |
| `range_min`, `range_max` | Widen the scale of the bars. A bar always starts at zero, so a number inside the column's own values changes nothing. With a number divisor format, give them in the units shown. |
| `show_background` | Shades the space behind normal bars. It has no effect on slim ones. On by default. |
| `use_category_colors`, `color_by`, `category_colors` | Color bars by category. A category color wins over `negative_color`. |

Bar colors are text, such as `"#c71e1d"`, or a number from the theme's palette. `color_by` and `category_colors` turn on `use_category_colors`, and colors with no `color_by` follow the column's own values.

The column's text style (bold, italic, underline, color and size) has no visible effect on normal bars, only on slim ones. The color behind the cell (`background`) works with both.

Bars are for number columns. A text column ignores them, and so does a column that shows a mini chart. Set `bar` to `None` to remove the bars and their settings.

## Mini charts

A mini chart draws the numbers of several neighboring columns as one small line or column chart in each row. Give every one of those columns the same `MiniLine` or `MiniColumn`.

```python
years = ["2021", "2022", "2023", "2024"]

chart = dw.TableChart(
    data=pd.DataFrame(
        {
            "Library": ["Harbor", "Central"],
            "2021": [31, 72],
            "2022": [35, 68],
            "2023": [38, 81],
            "2024": [41, 98],
        }
    ),
    columns=[
        dw.TableColumn(
            column=year,
            mini_chart=dw.MiniLine(title="Loans, 2021-2024", height=30),
        )
        for year in years
    ],
)
```

Datawrapper joins mini chart columns that are next to each other, lines and columns alike, and draws the joined chart with the settings of its **first** column, `title` included. The first column's `show_on_mobile` setting controls the whole joined chart. A column hidden on both phones and wide screens does not separate them. To draw two charts, put a column that is shown between them.

`create()` and `update()` give a warning when a column's mini chart settings differ from those of the first column of its chart. Differences already saved on a chart you loaded are not reported.

| Setting | Kind | What it does |
| --- | --- | --- |
| `title` | Both | The heading of the chart's column. Without one it reads `first — last`, from the column names. |
| `height` | Both | The height of the chart in pixels. |
| `color` | Both | The color of the line or columns. |
| `range_min`, `range_max` | Both | How far the scale reaches, in the data's own units. A column chart's scale always includes zero, so they can only widen it. For line charts, see below. |
| `negative_color` | `MiniColumn` | The color of the columns for numbers below zero. |
| `line_width` | `MiniLine` | The thickness of the line in pixels. |
| `area` | `MiniLine` | Shades the area under the line. |
| `first_dot`, `last_dot` | `MiniLine` | Mark and label the first and last values. Both on by default. |
| `label_difference` | `MiniLine` | The last label shows the change from the first value. Needs `first_dot=False`. |
| `format` | `MiniLine` | The number format of the labels, such as `"0.0"`. |

Without a range, an area chart's scale includes zero, and so does the top of a line chart whose values are all negative. Giving `range_min` or `range_max` replaces that zero, so an area may no longer start at zero.

Mini charts ignore a column's number divisor, for both `MiniLine` and `MiniColumn`, so give ranges in the data's own units. Text added before or after the number still shows on the labels, so a divisor with 'k' gives wrong labels; use a format such as `0a` instead.

Mini charts are for number columns. Set `mini_chart` to `None` to remove a column from its chart.

## Heatmaps and legends

A heatmap colors each cell by its number. Turn it on with `heatmap=True` on every column it should color. A table has one color scale, set with `heatmap` on the chart, and it runs over the numbers of all those columns together. Add a `legend` to explain the colors.

```python
chart = dw.TableChart(
    data=pd.DataFrame(
        {
            "Library": ["Harbor", "Central", "Hillside"],
            "2023": [38, 81, 17],
            "2024": [41, 98, 23],
        }
    ),
    columns=[dw.TableColumn(column=year, heatmap=True) for year in ["2023", "2024"]],
    heatmap=dw.TableHeatmap(colors=["#feebe2", "#7a0177"]),
    legend=dw.TableLegend(title="Loans, thousands"),
)
```

For steps in place of a smooth scale, give the boundaries between them. Four boundaries make five steps.

```python
heatmap = dw.TableHeatmap(custom_stops=[10, 25, 50, 75])
legend = dw.TableLegend(custom_labels=["Very low", "Low", "Middle", "High", "Top"])
```

| `TableHeatmap` setting | What it does |
| --- | --- |
| `colors` | Colors such as `"#c71e1d"`, spread evenly from low to high, or `TableColorStop(color=..., position=...)` objects that place each one from 0 to 1. Palette numbers draw as black, so they raise an error. |
| `mode` | `"continuous"` (smooth, the default) or `"discrete"` (steps). |
| `interpolation` | How a smooth scale spreads its colors: `"equidistant"`, `"quantiles-5"`, `"quantiles-6"`, `"quantiles-11"` or `"natural-9"`. |
| `stops`, `stop_count` | How a stepped scale picks its boundaries (`"equidistant"`, `"quantiles"`, `"pretty"`, `"natural"` or `"custom"`) and how many steps it has. With `"pretty"`, `stop_count` is only a target: Datawrapper picks round boundaries from the data. |
| `custom_stops` | Your own boundaries, from low to high. |
| `range_min`, `range_max` | The numbers at the two ends of the scale. They do nothing with `custom_stops`. |
| `range_center` | The number that gets the middle color of a smooth scale. |
| `hide_values` | Shows only the colors. |
| `value_tooltips` | Shows a hidden number when a reader points at its cell. |

With a number divisor format, give `custom_stops`, `range_min`, `range_max` and `range_center` in the units shown.

To change colors, assign the whole list, as in `chart.heatmap.colors = ["#ffffff", "#000000"]`. A plain color added or replaced inside the list raises an error when saving.

| `TableLegend` setting | What it does |
| --- | --- |
| `position` | `"above"` (default) or `"below"` the table. |
| `size` | The width in pixels. 170 by default. |
| `title`, `show_title` | The heading of the legend. |
| `labels` | `"ranges"` (numbers, the default), `"ruler"` (numbers between the steps of a stepped scale) or `"custom"`. |
| `label_min`, `label_center`, `label_max` | Custom labels of a smooth scale. `label_center` shows only when the heatmap has a `range_center`. One you leave out reads `low`, `medium` or `high`. |
| `custom_labels` | Custom labels of a stepped scale, one for each step. |
| `hide_items` | Steps to leave out of the legend, counting from 0. Only with custom labels on a stepped scale. |
| `reverse` | Lists the colors from high to low. |
| `format` | The number format of the labels. |

Some settings only work with another, so giving them fills it in unless you give it yourself: `custom_stops` sets `mode`, `stops` and `stop_count`; `stops` and `stop_count` set `mode` to `"discrete"`; `interpolation` sets it to `"continuous"`; `value_tooltips` turns on `hide_values`; a legend `title` turns on `show_title`; and a custom label sets `labels` to `"custom"`.

Datawrapper draws nothing for a heatmap column without complete heatmap settings, or for a legend with settings missing, so the library writes both in full. A heatmap you give no colors gets the Datawrapper editor's green to blue ones.

Only number columns are colored. A category color covers the heatmap color of a cell. The legend shows only when a column uses the heatmap. Set `legend` to `None` to remove it, and a column's `heatmap` to `False` or `None` to stop coloring it.

### Custom labels

A stepped legend needs one label for each step that is not in `hide_items`. With too few, Datawrapper draws no table rows at all, so saving raises an error. `stops="quantiles"` can add a step for each of `range_min` and `range_max`, so give that many more labels. `stops="natural"` can draw fewer steps than `stop_count` when the data has few different numbers; still give `stop_count` labels. `stops="pretty"` picks the number of steps from the data, so it cannot be used with custom labels.

Saving also raises an error when labels would be ignored or would hide the legend: `custom_labels` on a smooth scale, a stepped legend with custom labels but no `custom_labels` (only `label_min` or `label_max`, for example), and as many `hide_items` as `custom_labels`. On a stepped scale with `custom_labels`, `label_min`, `label_center` and `label_max` are ignored. These checks apply when you change the heatmap or legend; a chart saves as you loaded it. Setting `custom_labels` to `None` returns the legend to number labels, unless you have set another custom label.

### Saving a heatmap to another chart

When you give a new object a `chart_id` but no `heatmap`, `update()` keeps that chart's saved heatmap, and only the values you set on `chart.heatmap` change it. A `heatmap` or `legend` you give replaces the saved one, even an empty one such as `TableHeatmap()`, and a legend with `custom_labels` is checked against the chart's saved heatmap before anything is sent. A loaded table whose `chart_id` you change sends its own heatmap and legend, with Datawrapper's defaults for anything it did not have. If it has no legend, set `legend = None` to turn off the other chart's legend.

## Row settings

Give `rows` a list of `TableRow` objects, one for each row you want to change. `row` is the row's position in your data, counting from 0, so the first row of your DataFrame is row 0 however the table is sorted. With `first_row_is_header`, row 0 is that header row.

```python
chart = dw.TableChart(
    data=pd.DataFrame(
        {
            "Library": ["All libraries", "Harbor", "Central"],
            "Loans": [139900, 41200, 98700],
        }
    ),
    sort_by="Loans",
    rows=[
        dw.TableRow(
            row=0,
            style=dw.TableTextStyle(bold=True),
            border_bottom="2px",
            sticky=True,
            move_to="bottom",
        ),
    ],
)
```

| Setting | What it does |
| --- | --- |
| `row` | The row's position in the data, from 0. Required. |
| `style` | A `TableTextStyle` for the row's text. |
| `border_top`, `border_top_color` | A line above the row: `"none"`, `"1px"`, `"2px"` or `"3px"`. |
| `border_bottom`, `border_bottom_color` | A line below the row. |
| `format`, `override_format` | A number format used for the row in place of each column's own. |
| `sticky` | Shows the row on every page. |
| `move_row`, `move_to` | Takes the row out of its sorted place and puts it at the `"top"` or `"bottom"`. |

As with columns, some settings need a partner, so giving them fills it in unless you give it yourself: `format` turns on `override_format`, `move_to` turns on `move_row` (setting either back to `None` clears its switch too), and a border gets the color `#333333`, because a border with no color is not drawn.

Line colors and text colors are text, such as `"#c71e1d"`; a palette number raises an error. A row listed twice or past the end of your data raises an error, when you set it or when you save. A table read from Datawrapper loads even when it holds settings for such a row. Settings follow the position, not the contents: if you reorder or filter your data, change the row numbers to match.

### Saving changes

To remove a column's or row's settings, take its entry out of `columns` or `rows`; to remove one setting, set it to `None`. Settings this library has no field for stay with an entry as long as its column name or row number is listed. The editor also saves an entry named `row--1`, which belongs to no row of your data; it is kept as it is.

Renaming an entry, by changing a column's `column` or a row's `row`, drops the settings saved under the old name or number that this library has no field for.

Datawrapper keeps whatever a save leaves out. So when something saved is no longer there, `update()` makes two requests: the first clears the column or row settings and the second sends them all. If the second one fails, the settings saved before are sent back once, and a warning says whether that worked. Call `update()` again to save your changes. The data is uploaded after the settings.

A new `TableChart` object given a `chart_id` leaves the saved column and row settings alone unless you give it `columns` or `rows`; if you do, they replace the saved ones. `update()` first reads the saved settings, so it can send them back if the save fails. Changing the `chart_id` of a loaded table works the same way.

A table loaded with `get_chart()` keeps the heatmap and legend settings this library has no field for when you save it again.

A table sizes its own height from its rows, so export it with `height="auto"`. See [Exporting](../exporting.md).

## Reference

```{eval-rst}
.. parameter-table:: datawrapper.charts.TableChart
```
