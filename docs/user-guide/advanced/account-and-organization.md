# Account, folders and themes

These methods live on the lower-level `Datawrapper` client. You do not need them to
make charts with the chart classes.

```python
import datawrapper as dw

client = dw.Datawrapper()  # reads DATAWRAPPER_ACCESS_TOKEN
client = dw.Datawrapper(access_token="...")  # or pass a token
```

## Account

```python
account = client.get_my_account()
print(account["name"], account["role"])
```

Recently edited and published charts need the slug of one of your workspaces:

```python
workspace = client.get_workspaces()["list"][0]["slug"]

edited = client.get_my_recently_edited_charts(limit=10, workspace=workspace)
published = client.get_my_recently_published_charts(limit=10, workspace=workspace)
for chart in edited["list"]:
    print(chart["id"], chart["title"])
```

`get_recently_edited_charts()` and `get_recently_published_charts()` take a user ID
and the same `workspace` option. Without it Datawrapper answers `400`.

## Folders

`get_folders()` has one entry for your own folders (`type` is `"user"`) and one for
each team you belong to (`"team"`):

```python
for owner in client.get_folders()["list"]:
    for folder in owner["folders"]:
        print(owner["type"], folder["id"], folder["name"])

folder = client.create_folder(name="Q4 2024 Reports")

chart = dw.get_chart("abc12")
chart.move(folder["id"])
print(chart.info.folder_id)
```

`move()` can also change the team or workspace, and `create()` takes the same places for
a new chart. See [Choosing where a chart goes](../chart-operations.md#choosing-where-a-chart-goes).
The older `client.move_chart(chart_id=..., folder_id=...)` still works.

## Themes

```python
for theme in client.get_themes()["list"]:
    print(theme["id"], theme["title"])

chart = dw.BarChart(title="Themed chart", data=df, theme="my-custom-theme")
```

## Workspaces and teams

```python
workspaces = client.get_workspaces()["list"]
slug = workspaces[0]["slug"]

teams = client.get_workspace_teams(slug)["list"]
team = client.get_workspace_team(slug, teams[0]["id"])
```
