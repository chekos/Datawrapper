# When something goes wrong

There are two kinds of problem. Some stop your code with an error. Others give no error at
all, and the chart comes out wrong. This page covers both.

## Errors when you build a chart

### BarChart has no setting 'sort_bar'

The name is misspelled, or the setting belongs to another chart type. The error suggests
the closest real name. To see every setting of a class:

```python
import datawrapper as dw

for name, field in dw.BarChart.model_fields.items():
    print(name, "-", field.description)
```

### Input should be ...

The name is right but the value is not. The error gives the setting and what it accepts.

Both of these are a `ValidationError` from Pydantic, which is a kind of `ValueError`.

## Errors when you talk to Datawrapper

### No Datawrapper access token provided

Make a token in your Datawrapper account under Settings → API Tokens, and set it as the
environment variable `DATAWRAPPER_ACCESS_TOKEN`. If you just set it, restart your terminal
or notebook so that Python can see it.

### No chart_id set

`update()`, `publish()` and exports need a chart that exists. Call `create()` first, or
open the chart with `dw.get_chart("abc12")`.

### Request failed with status code ...

Datawrapper refused the request. The error is a `dw.FailedRequestError`, and its
`status_code` says what kind of refusal it was.

| Code | Likely reason | What to do |
|---|---|---|
| 401 | The token is wrong or has been deleted, or your plan does not include the feature, such as SVG export. | Make a new token, or check your plan. |
| 402 | Your account is out of API credits. | Check your plan. Trying again will not help. |
| 403 | Your account or your token may not use this chart, folder or feature. | Check your access, and make a token with the permissions you need. |
| 404 | There is no chart with that ID, or your account cannot open it. | Check the ID, and that you are in the right team. |
| 429 | Too many requests in a short time. | Wait, then try again. |

The end of the message is Datawrapper's own explanation, which is often more exact.

A 429 raises `dw.RateLimitError`, which is a kind of `FailedRequestError`. If you catch
both, put it first:

```python
import time


def publish_with_patience(chart, tries=3):
    """Publish a chart, and wait when Datawrapper says to slow down."""
    for attempt in range(tries):
        try:
            return chart.publish()
        except dw.RateLimitError:
            if attempt == tries - 1:
                raise
            time.sleep(30 * (attempt + 1))
        except dw.FailedRequestError as error:
            print(f"Datawrapper answered with {error.status_code}")
            raise
```

Take care when you repeat `create()`. Each call that works makes a new chart. If
`chart.chart_id` is set, the chart exists, so use `update()` from then on.

### Chart type mismatch

You opened a chart with the wrong class, such as `dw.BarChart.get()` for a line chart. Use
`dw.get_chart()`, which picks the class for you.

## The chart saves but looks wrong

Datawrapper accepts many charts that make no sense, so code that runs is not proof that the
chart is right. Ask the library what looks wrong first. `check()` needs no token and
changes nothing:

```python
import datawrapper as dw

chart = dw.LineChart(
    title="Trips by bus and train",
    data=[
        {"Year": "2024", "Bus": 5, "Train": 7},
        {"Year": "2025", "Bus": 6, "Train": 9},
    ],
    color_category={"Bus": "#c71e1d", "train": "999999"},
)
for problem in chart.check():
    print(problem)
# color_category: "train" is not in the data, so its color is not used. Did you mean "Train"?
# color_category: "999999" is not a color, so Datawrapper may draw nothing. Did you mean "#999999"?
```

It finds names that are not in the data, text that is not a color, numbers written as text,
formats from other tools, ranges that run backwards, notes far outside the data and base maps
that do not exist. It gives a list and never raises an error, because some charts do these
things on purpose. It cannot see everything, so look at a picture before you publish too:

<!-- skip-example: needs a chart that exists -->
```python
from pathlib import Path

Path("check.png").write_bytes(chart.export_png(width=600))
```

### The chart is empty

- The numbers may be text. `"$1,200"` is not a number, and `"1,200"` can be drawn as 1.2.
  Check with `chart.check()`, or with `chart.data.dtypes`: a column of numbers says `int64`
  or `float64`.
- The columns may be in the wrong order or shape. See
  [Preparing and formatting data](data-and-formats.md).

### The labels or dates are missing

They are probably in the DataFrame's index, which is not sent. Call `reset_index()` before
you pass the data.

### Colors or other settings are ignored

Names in settings such as `color_category` must match your data exactly, including capital
letters and spaces. A name that does not match gives no error, but `chart.check()` lists it.

### A percentage is 100 times too small

Percent formats add the sign but do not multiply. See
[Percentages](data-and-formats.md#percentages).

### A note is missing

- Its position may be outside the chart. Check `x` and `y` against the axes.
- On most column charts, `x` must be a number, not the label. See
  [Notes and highlights](annotations.md#columns).
- It may be hidden on that screen size by `show_mobile` or `show_desktop`.

### Part of a map is blank

The names or codes in your data have to match the ones on the base map. For a choropleth
map, `check_regions()` lists the rows and regions that do not match. For a symbol map,
`check_points()` lists the rows that will not be drawn.

<!-- skip-example: needs a map of your own -->
```python
print(chart.check_regions())
```

If codes such as `05001` have lost their leading zero, read that column as text.

### Readers still see the old chart

`update()` saves your changes, but readers see them only after the next `publish()`.

```python
chart = dw.get_chart("abc12")
chart.title = "A better title"
chart.update()
chart.publish()
```

## Still stuck

- `chart.serialize_model()` returns the settings that would be sent, without a token or a
  network.
- `chart.get_editor_url()` opens the chart in Datawrapper, where you can see which settings
  arrived.
- Compare your code with a [gallery example](https://datawrapper.readthedocs.io/en/latest/gallery/index.html) of the same chart type.
- Search or open an [issue on GitHub](https://github.com/chekos/Datawrapper/issues).
  Include the error and the code, but never your token.
