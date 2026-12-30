"""A pretend Datawrapper for the offline tests of the live-check scripts."""

from __future__ import annotations

import json as json_module
import sys
from pathlib import Path

SCRIPTS = Path(__file__).parent.parent.parent / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import live_check_credits  # noqa: E402
import live_check_defaults  # noqa: E402
import live_check_settings  # noqa: E402
import live_find_strays  # noqa: E402
import live_harness  # noqa: E402
import live_smoke  # noqa: E402
import make_example_chart  # noqa: E402
import publish_gallery  # noqa: E402

__all__ = [
    "FakeRequests",
    "FakeTransport",
    "live_check_credits",
    "live_check_defaults",
    "live_check_settings",
    "live_find_strays",
    "live_harness",
    "live_smoke",
    "make_example_chart",
    "publish_gallery",
]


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
        self.types: dict[str, str] = {}
        self.data: dict[str, bytes] = {}
        self.published: set[str] = set()
        self.versions: dict[str, int] = {}
        self.extra_rows: list[dict] = []
        self.hidden: set[str] = set()

    def request(
        self, method, path, *, params=None, json=None, body=None, content_type=None
    ):
        self.calls.append((method, path))
        parts = path.strip("/").split("/")
        if path == "/charts" and method == "POST":
            return self._create(json)
        if path == "/charts" and method == "GET":
            return self._list()
        if parts[0] == "charts" and len(parts) == 2:
            return self._one_chart(method, parts[1], json)
        if parts[-1] == "data":
            return self._chart_data(method, parts[1], body)
        if parts[-1] == "publish" and method == "POST":
            return self._publish(parts[1])
        if parts[-2:] == ["export", "png"]:
            chart = self.charts[parts[1]]
            return live_harness.Reply(
                200, self.picture(chart["visualize"], chart["axes"])
            )
        return live_harness.Reply(404, b"{}")

    def _create(self, json):
        """Make a chart, unless the credits have run out."""
        if self.credits_left <= 0:
            return live_harness.Reply(402, b'{"message": "Insufficient API credits"}')
        self.credits_left -= 1
        self.next_id += 1
        cid = f"c{self.next_id:04d}"
        self.charts[cid] = {"visualize": {}, "axes": {}}
        self.titles[cid] = json["title"]
        self.types[cid] = json.get("type", "")
        self._save_metadata(cid, json)
        return live_harness.Reply(201, b'{"id": "%s"}' % cid.encode())

    def _list(self):
        """List the charts that have not been deleted."""
        rows = [
            {"id": c, "title": t} for c, t in self.titles.items() if c in self.charts
        ]
        return live_harness.Reply(
            200, json_module.dumps({"list": rows + self.extra_rows}).encode()
        )

    def _one_chart(self, method, cid, json):
        """Delete, read or change one chart."""
        if method == "DELETE":
            if cid not in self.delete_fails:
                self.charts.pop(cid, None)
            return live_harness.Reply(204)
        if method == "GET":
            if cid in self.charts:
                return live_harness.Reply(200, self._chart_json(cid))
            return live_harness.Reply(200 if cid in self.hidden else 404, b"{}")
        if method == "PATCH":
            return self._change(cid, json)
        return live_harness.Reply(404, b"{}")

    def _change(self, cid, json):
        """Save new settings for a chart."""
        # Like the real service, which refuses "forkable" on an existing chart.
        if "forkable" in json:
            return live_harness.Reply(
                400,
                b'{"message": "Invalid request payload input: \\"forkable\\" is not allowed"}',
            )
        if "title" in json:
            self.titles[cid] = json["title"]
        self._save_metadata(cid, json)
        return live_harness.Reply(200, self._chart_json(cid))

    def _save_metadata(self, cid, json):
        """Add the settings in a request to those the chart has."""
        for section, settings in (json.get("metadata") or {}).items():
            self.charts[cid].setdefault(section, {}).update(settings)

    def _chart_data(self, method, cid, body):
        """Save or read a chart's data."""
        if method == "PUT":
            self.data[cid] = body or b""
            return live_harness.Reply(204)
        if method == "GET" and cid in self.data:
            return live_harness.Reply(200, self.data[cid])
        return live_harness.Reply(404, b"{}")

    def _publish(self, cid):
        """Publish a chart as its next version."""
        self.published.add(cid)
        self.versions[cid] = self.versions.get(cid, 0) + 1
        return live_harness.Reply(200, self._chart_json(cid, wrap=True))

    def _chart_json(self, cid, wrap=False):
        """The chart as the service describes it (bytes of JSON)."""
        metadata = self.charts[cid]
        if cid in self.published:
            # Like the real service, give the embed codes of a published chart.
            metadata = {
                **metadata,
                "publish": {
                    "embed-codes": {
                        "embed-method-iframe": f'<iframe id="datawrapper-chart-{cid}" '
                        f'src="https://datawrapper.dwcdn.net/{cid}/1/"></iframe>',
                        "embed-method-responsive": f'<iframe id="datawrapper-chart-{cid}" '
                        f'src="https://datawrapper.dwcdn.net/{cid}/1/"></iframe>'
                        "<script></script>",
                    }
                },
            }
        chart = {
            "id": cid,
            "title": self.titles[cid],
            "type": self.types.get(cid, ""),
            "metadata": metadata,
            "language": "en-US",
            "theme": "datawrapper",
            "forkable": True,
            "publicVersion": self.versions.get(cid, 0),
            "publicUrl": f"https://datawrapper.dwcdn.net/{cid}/1/"
            if cid in self.published
            else None,
        }
        return json_module.dumps({"data": chart} if wrap else chart).encode()

    def count(self, method):
        return sum(1 for m, _ in self.calls if m == method)


class FakeResponse:
    """What ``requests`` gives back, built from a harness reply."""

    def __init__(self, reply):
        self.status_code = reply.status
        self.content = reply.content
        self.ok = reply.status < 400
        is_data = reply.content[:1] not in (b"{", b"[", b"")
        kind = "text/csv" if is_data else "application/json"
        if reply.content.startswith(b"\x89PNG"):
            kind = "image/png"
        self.headers = {"content-type": kind}

    @property
    def text(self):
        return self.content.decode("utf-8")

    def json(self):
        return json_module.loads(self.content or b"{}")


class FakeRequests:
    """Stands in for the ``requests`` module inside ``datawrapper.__main__``.

    The library's own client then talks to a ``FakeTransport``, so a smoke run can
    use the real chart classes without the network.

    Args:
        fake: The pretend Datawrapper to answer.
    """

    API_ROOT = "https://api.datawrapper.de/v3"

    def __init__(self, fake):
        self.fake = fake

    def _send(self, method, url, params=None, **kwargs):
        path = url.removeprefix(self.API_ROOT)
        body = kwargs.get("data")
        payload = None
        if kwargs.get("headers", {}).get("content-type") == "application/json":
            payload = json_module.loads(body) if body else None
            body = None
        if payload is None and kwargs.get("json") is not None:
            payload = kwargs["json"]
        if isinstance(body, str):
            body = body.encode("utf-8")
        reply = self.fake.request(method, path, params=params, json=payload, body=body)
        return FakeResponse(reply)

    def get(self, url, **kwargs):
        return self._send("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self._send("POST", url, **kwargs)

    def patch(self, url, **kwargs):
        return self._send("PATCH", url, **kwargs)

    def put(self, url, **kwargs):
        return self._send("PUT", url, **kwargs)

    def delete(self, url, **kwargs):
        return self._send("DELETE", url, **kwargs)
