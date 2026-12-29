# Account, folders and themes

Folders have their own class, `dw.Folder`. The account, theme and workspace methods
below live on the lower-level `Datawrapper` client. You do not need any of them to make
charts with the chart classes.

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

[`dw.Folder`](../api/models.rst) is one folder, in your own archive or in a team's. Like
the chart classes, it reads `DATAWRAPPER_ACCESS_TOKEN` unless you pass `access_token`,
and keeps using that token for what you do with the folder.

### Finding folders

```python
import datawrapper as dw

for folder in dw.Folder.list_all():
    print(folder.folder_id, folder.name, folder.parent_id, folder.team_id)

folder = dw.Folder.get(123)  # one folder, by its ID
```

`list_all()` gives every folder you can see, including folders inside folders. Pass
`workspace="my-desk"` for one workspace's folders. A `parent_id` of `None` means the top
level, and a `team_id` of `None` means the folder is private to you.

### Looking inside

```python
for chart in folder.charts(published=True):
    print(chart.chart_id, chart.title)

for inner in folder.folders():
    print(inner.folder_id, inner.name)
```

`charts()` takes the search text and options of
[`find_charts()`](../chart-operations.md#finding-charts), and like it gives up to 100
charts unless you set `limit`. `folders()` lists only the folders directly inside.

### Making, renaming, moving and copying

```python
folder = dw.Folder.create("Elections")
inner = dw.Folder.create("2028", parent_id=folder.folder_id)

inner.rename("2028 primaries")
inner.move(None)  # to the top level

inner.copy(folder.folder_id)  # with its charts
```

- Without `team_id`, `create()` makes a folder that is private to you. Give it, with the
  team's ID, for a team's folder.
- `move()` and `copy()` keep the folder with its present team, or private, unless you
  pass `team_id`. Pass it when the destination belongs to another team. They also take
  `workspace`. They cannot move or copy a team's folder to your private archive.
- `copy()` returns nothing, because Datawrapper does not say which folder it made. Find the
  copy with `list_all()`.
- The folder object is updated by `rename()` and `move()`. It does not notice changes made
  in the web app.

To put a chart in a folder, use `chart.move(folder.folder_id)`, or
`chart.create(folder_id=folder.folder_id)` for a new one. See
[Choosing where a chart goes](../chart-operations.md#choosing-where-a-chart-goes).

### Deleting

```python
dw.Folder.get(456).delete()
```

`delete()` first asks what the folder holds, and raises `ValueError` unless it is empty.
To delete it anyway, pass `include_contents=True`. **The folders inside are deleted too.
The charts are kept, but move to the top level**, so you lose track of which folder they
were in.

Datawrapper's API specification does not promise this. It is what we saw with a private
folder in December 2026, and we have not tried it with a team's folder.

The older client methods, such as `get_folders()` and `create_folder()`, still work.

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
