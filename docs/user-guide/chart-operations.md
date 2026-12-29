# Working with charts

Every chart class (`BarChart`, `LineChart` and the rest) can create, fetch, update,
publish, unpublish and delete its own chart. The [quickstart](quickstart.md) shows the first
steps. This page covers the rest.

## Getting a chart

Find the chart's ID in its URL, then fetch it. `get_chart()` returns the right chart
class for the chart's type:

```python
import datawrapper as dw

chart = dw.get_chart("abc12")
print(chart.title, chart.chart_id)
```

If the library has no class for a chart's type yet, you get a `BaseChart` and a
warning. It can still be updated and published, but it has no type-specific settings.
`dw.BaseChart(chart_type="...")` creates one the same way.

## Finding charts

`find_charts()` searches your charts and gives back a list of
[`ChartInfo`](api/models.rst), newest first. Open any of them as its chart class with
`get_chart()`:

```python
import datawrapper as dw

results = dw.find_charts("election", published=True)
for info in results:
    print(info.chart_id, info.title, info.public_url)

if results:
    chart = results[0].get_chart()
```

The first argument is the text to look for in a chart's title, description, notes,
byline, source and custom fields. Leave it out to list charts without searching.
These narrow the list, and can be combined:

| Argument | Charts listed |
| --- | --- |
| `folder_id=123` | In that [folder](advanced/account-and-organization.md#folders) |
| `team_id="my-team"` | Belonging to that team |
| `no_team=True` | Your private charts, outside any team |
| `workspace="my-desk"` | In that workspace (its short name) |
| `author_id=42` or `author_id="me"` | Made by that user, or by you |
| `published=True` or `published=False` | Only published, or only unpublished |
| `deleted=True` | In the trash, instead of the others |

- You get up to 100 charts. Set `limit` for more or fewer, or `limit=None` for every
  match. The library fetches as many pages as that takes.
- Without filters you also get charts other people made, if you can open them. Use
  `author_id="me"` for only your own.
- `published=False` can be slow when you have many charts. Datawrapper cannot list only
  the unpublished ones, so the library goes through all of them.
- A chart you have just made or changed can take a few seconds to show up in a search.
- `order_by="lastModifiedAt"` sorts by another field, and `order="ASC"` turns the order
  around. A custom field is written `custom_` followed by its name.
- A search result holds no settings or data. `get_chart()` asks Datawrapper for them. It
  reads the token from `DATAWRAPPER_ACCESS_TOKEN` unless you pass it `access_token`,
  even if you passed one to `find_charts()`.
- To bring back a chart you found with `deleted=True`, use
  [`restore_chart(info.chart_id)`](#deleting-and-restoring).

## Where a chart lives

Besides its settings, Datawrapper keeps facts about each chart: its folder, team and
workspace, who made it and when, and whether it is published. They are in
`chart.info`, which you can read but not change:

```python
chart = dw.get_chart("abc12")

info = chart.info
print(info.folder_id, info.team_id, info.workspace)
print(info.created_at, info.last_modified_at)
if info.is_published:
    print(info.public_url, info.published_at)
```

- `info` is `None` until the chart object has read or created the chart.
- Anything Datawrapper did not send is `None`. A `folder_id` of `None` means the top level.
- It is as of the last request. It does not notice changes made in the editor afterwards.
- `is_published` goes by `published_at`.

See [`ChartInfo`](api/models.rst) for every field.

## Choosing where a chart goes

`create()` can put a new chart in a folder, a team or a workspace:

```python
chart.create(folder_id=123)
chart.create(team_id="my-team")  # the team's ID
chart.create(workspace="my-desk")  # the workspace's short name
```

`move()` puts an existing chart somewhere else. `None` means the top level of your own
archive or of the team's:

```python
chart.move(456)
chart.move(None)
chart.move(789, team_id="other-team")
```

To find, make and tidy folders, see [Folders](advanced/account-and-organization.md#folders).
For team and workspace IDs, see
[Account, folders and themes](advanced/account-and-organization.md).

## Updating a chart

Change what you want and call `update()`:

```python
chart.title = "Programming language popularity, updated"
chart.data = new_data  # a pandas DataFrame
chart.update()
```

### Removing a setting

Take it out of the chart object and call `update()`:

```python
del chart.color_category["Java"]  # one color
chart.custom_range_y = None  # back to the automatic range
chart.update()
```

This works for a chart you fetched with `get_chart()` or saved with `create()` or
`update()`. A chart object that only has a `chart_id` typed in does not know what is
saved, so it removes nothing.

### Footer and logo

Your team and theme decide whether a new chart shows the logo, the "Get the data"
link, the download buttons and the embed button. Charts made from code get the same
defaults as charts made in the editor. Set `logo`, `get_the_data`, `download_image`,
`download_pdf`, `download_svg` or `embed` to override one:

```python
chart = dw.BarChart(title="...", data=data, logo=False, get_the_data=False)
```

## Publishing

```python
chart.publish()

# create() and update() return the chart, so you can chain
chart.create().publish()
```

### Publishing options

```python
# Finish only when the images are published (needs a plan that publishes images)
chart.publish(wait_for_images=True)

# Do not tell your webhooks and integrations about this publish
chart.publish(call_webhooks=False)
```

Left out, both are decided by Datawrapper and your team's settings.

To see how far publishing has got, ask for its status. It returns the steps Datawrapper
reports as done:

```python
chart.publish()
print(chart.get_publish_status())  # the version just published
print(chart.get_publish_status(version=1))  # an earlier one
```

### Taking a chart offline

`unpublish()` takes a published chart offline. The chart stays in your account, and you
can publish it again.

```python
chart.unpublish()
```

## Live data

A chart can read a data file from the web and keep itself up to date after it is
published. Give it the file's address in `live_data_url`:

```python
chart = dw.LineChart(
    title="Visitors",
    data=data,  # optional: a starting copy
    live_data_url="https://example.com/visitors.csv",
)
chart.create().publish()
```

The library sends everything Datawrapper needs, which is described in its
[guide to external data](https://www.datawrapper.de/developer/connecting-to-external-data-sources).

- By default readers get the data through Datawrapper's servers, which can handle many
  more readers than most websites. After you publish, Datawrapper reads your file every
  minute for the first day, then every hour. **It stops after 30 days.** Publish again to
  start over.
- To have the chart read your address directly, add
  `transformations={"use_datawrapper_cdn": False}`. The address must start with `https`,
  and its server must let other websites read the file (called CORS). Datawrapper's
  [guide to live updates](https://www.datawrapper.de/docs/live-updating-options)
  explains both choices.
- Publishing also reads the file, so you do not need `refresh_data()` first.
- When Datawrapper's servers are used, `create()` sends a second small request, because
  the address of the served file contains the new chart's ID. If that request fails, the
  chart already exists and `chart.chart_id` is set. Call `chart.update()` to send it again.
- `update()` does **not** upload `chart.data` for a live chart. The copy in your program
  could be older than what Datawrapper has read since, and would overwrite it.
- To have Datawrapper read the file now, and to get the result in `chart.data`, call
  `chart.refresh_data()`.
- A [locator map](charts/locator-maps.md) has markers instead of a table, so it cannot
  use live data. Saving one with `live_data_url` raises a `ValueError`.

To stop reading the file, empty the address and save. From then on `update()` uploads
`chart.data` again, so fetch the latest copy first if you want to keep it:

```python
chart.refresh_data()
chart.live_data_url = ""
chart.update()
```

You can also set live data through `transformations`, with
`upload_method="external-data"` and `external_data="https://..."`. If both are given, a
change to `live_data_url` wins.

## Duplicating and forking

`duplicate()` and `fork()` each return a new chart object with its own ID.

```python
copy = chart.duplicate()
copy.title = "Copy of the chart"
copy.update()

forked = chart.fork()
```

## Deleting and restoring

`delete()` moves the chart to Datawrapper's trash, where it stays for 30 days. Until
then, `restore_chart()` brings it back:

```python
chart_id = chart.chart_id
chart.delete()

chart = dw.restore_chart(chart_id)
```

Keep the ID before you delete, because `delete()` clears `chart.chart_id`. To skip the
trash and remove the chart at once, so that it cannot be restored:

```python
chart.delete(permanent=True)
```

## Links and embed code

```python
chart.get_editor_url()  # continue editing in Datawrapper
chart.get_public_url()  # works once the chart is published
chart.get_display_urls()  # the links Datawrapper offers, such as the one for sharing
chart.get_iframe_code(responsive=True)  # HTML embed code
```

To save an image of a chart, see [Exporting charts](exporting.md).

## Chart data

A chart's data is a pandas DataFrame in `chart.data`. When you fetch a chart, the cells
keep the text Datawrapper has, because `update()` uploads the same data again. A code
such as `05001` stays `05001`, and `NA` stays `NA`. Only empty cells count as missing.

A column is numeric only if every cell is a clean number. When a column holds `NA`,
padded values or codes with leading zeros, it is text, and arithmetic on it raises an
error. Convert it when you need numbers. This leaves `chart.data` untouched:

```python
population = pd.to_numeric(chart.data["population"], errors="coerce")
```

Other things to know:

- Data can be separated by commas, semicolons, tabs or pipes. The library works out
  which and reads them all the same way.
- A column with no header is called `X.1`, `X.2` and so on, the names Datawrapper uses
  in a chart's settings.
- A chart with no data yet comes back with an empty DataFrame.
- A [locator map](charts/locator-maps.md) has markers instead of a table.

`ChartDataReader`, the class that does the reading, is in the
[API reference](api/chart-data.rst).

### Computed columns

Datawrapper can add a column to your data by working out a formula. Other settings can
then use the new column by its name:

```python
chart = dw.LineChart(
    title="Bikes sold in Germany",
    data=pd.DataFrame(
        {
            "Year": [2024, 2025],
            "Bike sales": [1_800_000, 1_850_000],
            "E-bike sales": [2_050_000, 1_990_000],
        }
    ),
    computed_columns=[
        dw.ComputedColumn(name="All bikes", formula="bike_sales + e_bike_sales"),
    ],
    color_category={"All bikes": "#fa8c00"},
)
```

- In a formula, write column names in lower case, with underscores for spaces and hyphens
  and without other symbols: `% Change` is `change`. A name that starts with a number gets
  an underscore in front, such as `_2020`.
- `bike_sales__sum` is the sum of the whole column. `__min`, `__max`, `__mean` and
  `__median` work the same way.
- The new column is not in `chart.data`, because Datawrapper does the sums when it draws
  the chart. A mistake in a formula leaves the column empty without a message, so look at
  the chart before you publish it.
- Two computed columns whose names look the same in a formula, such as `Total` and
  `total!`, raise an error when you save. Datawrapper would draw only the last one.

Datawrapper's guide to
[calculations in added columns](https://www.datawrapper.de/docs/calculations-in-added-columns-and-tooltips)
lists the functions you can use, such as `IF`, `CONCAT` and `ROUND`.

## Older client methods

The `Datawrapper` client's chart methods are deprecated for every type that has a chart
class, and warn with a `DeprecationWarning` that names the replacement. They remain for
Datawrapper types the library does not model yet. See the
[API reference](api/main-client.rst).

| Older client method | Use instead |
| --- | --- |
| `create_chart()` | `chart.create()` |
| `update_chart()` | `chart.update()` |
| `publish_chart()` | `chart.publish()` |
| `delete_chart()` | `chart.delete()` |
| `copy_chart()` | `chart.duplicate()` |
| `fork_chart()` | `chart.fork()` |
| `add_data()` | Pass `data=` to the chart, or set `chart.data` |
| `get_chart()` | `datawrapper.get_chart()`, which returns the right chart class |
| `get_charts()` (does not warn) | `datawrapper.find_charts()`, which returns typed results from every page |
