"""A pretend Datawrapper for the offline tests of the live-check scripts."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).parent.parent.parent / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import live_harness  # noqa: E402


class FakeTransport:
    """Records every request and answers like a simple Datawrapper.

    Args:
        picture: A function from the chart's saved visualize settings to the
            picture bytes. Defaults to the settings written out as text.
        credits_left: How many chart creations succeed before a 402.
        delete_fails: Chart ids that stay after a delete.
    """

    def __init__(self, picture=None, credits_left=100, delete_fails=()):
        self.calls: list[tuple[str, str]] = []
        self.charts: dict[str, dict] = {}
        self.titles: dict[str, str] = {}
        self.picture = picture or (lambda vis, axes: repr(sorted(vis.items())).encode())
        self.credits_left = credits_left
        self.delete_fails = set(delete_fails)
        self.next_id = 0

    def request(
        self, method, path, *, params=None, json=None, body=None, content_type=None
    ):
        self.calls.append((method, path))
        parts = path.strip("/").split("/")
        if method == "POST" and path == "/charts":
            if self.credits_left <= 0:
                return live_harness.Reply(
                    402, b'{"message": "Insufficient API credits"}'
                )
            self.credits_left -= 1
            self.next_id += 1
            cid = f"c{self.next_id:04d}"
            self.charts[cid] = {"visualize": {}, "axes": {}}
            self.titles[cid] = json["title"]
            return live_harness.Reply(201, b'{"id": "%s"}' % cid.encode())
        if parts[0] == "charts" and len(parts) == 2:
            cid = parts[1]
            if method == "DELETE":
                if cid not in self.delete_fails:
                    self.charts.pop(cid, None)
                return live_harness.Reply(204)
            if method == "GET":
                return live_harness.Reply(200 if cid in self.charts else 404, b"{}")
            if method == "PATCH":
                for section, settings in json["metadata"].items():
                    self.charts[cid].setdefault(section, {}).update(settings)
                return live_harness.Reply(200, b"{}")
        if parts[-1] == "data" and method == "PUT":
            return live_harness.Reply(204)
        if parts[-2:] == ["export", "png"]:
            chart = self.charts[parts[1]]
            return live_harness.Reply(
                200, self.picture(chart["visualize"], chart["axes"])
            )
        return live_harness.Reply(404, b"{}")

    def count(self, method):
        return sum(1 for m, _ in self.calls if m == method)
