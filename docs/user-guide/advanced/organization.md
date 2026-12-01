# Organization

Managing organizational structures in Datawrapper, including folders, themes, and team workspaces.

## Folders

### List Folders

Get the folders in your account. The answer has one entry for your own folders
(`type` is `"user"`) and one for each team you belong to (`type` is `"team"`), and
each entry holds its folders:

```python
folders = client.get_folders()
for owner in folders["list"]:
    print(f"{owner['type']} {owner['id']}")
    for folder in owner["folders"]:
        print(f"  {folder['id']}: {folder['name']}")
```

### Create a Folder

Create a new folder:

```python
folder = client.create_folder(name="Q4 2024 Reports")
folder_id = folder["id"]
```

### Move Chart to Folder

Move a chart to a specific folder:

```python
client.move_chart(chart_id="abc123", folder_id=folder_id)
```

## Themes

### List Available Themes

Get all themes available to your account:

```python
themes = client.get_themes()
for theme in themes["list"]:
    print(f"{theme['id']}: {theme['title']}")
```

### Apply Theme to Chart

Apply a theme when creating or updating a chart:

```python
import datawrapper as dw

chart = dw.BarChart(title="Themed Chart", data=df, theme="my-custom-theme")
chart.create()
print(chart.chart_id)
```

## Teams and Workspaces

### List Workspaces

Get the workspaces you belong to. Each has a `slug` that the team methods use:

```python
workspaces = client.get_workspaces()["list"]
for workspace in workspaces:
    print(f"{workspace['slug']}: {workspace['name']}")
```

### List Teams

Get the teams in a workspace:

```python
slug = workspaces[0]["slug"]
teams = client.get_workspace_teams(slug)["list"]
for team in teams:
    print(f"{team['id']}: {team['name']}")
```

### Get a Team

Get one team in a workspace:

```python
team = client.get_workspace_team(slug, teams[0]["id"])
```
