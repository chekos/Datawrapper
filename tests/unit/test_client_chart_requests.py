"""Tests for the requests the legacy client builds for charts, data and exports."""

from __future__ import annotations

import pandas as pd
import pytest
from IPython.display import IFrame

from datawrapper.exceptions import FailedRequestError, InvalidRequestError

from .conftest import API, TOKEN, sent_json, sent_query

CHARTS = f"{API}/v3/charts"


class TestGetCharts:
    """get_charts builds its query from the filters given."""

    def test_defaults(self, dw_api, dw_client):
        """Defaults ask for published charts, newest first, 25 at a time."""
        dw_api.get(CHARTS, json={"list": []})
        assert dw_client.get_charts() == {"list": []}
        request = dw_api.calls[0].request
        assert sent_query(request) == {
            "published": "true",
            "order": "DESC",
            "orderBy": "createdAt",
            "limit": "25",
        }

    def test_all_filters(self, dw_api, dw_client):
        """Every filter is mapped to its API parameter name."""
        dw_api.get(CHARTS, json={})
        dw_client.get_charts(
            user_id="7",
            published=False,
            search="votes",
            order="ASC",
            order_by="name",
            limit=5,
            folder_id=9,
            team_id="team-x",
        )
        assert sent_query(dw_api.calls[0].request) == {
            "userId": "7",
            "search": "votes",
            "order": "ASC",
            "orderBy": "name",
            "limit": "5",
            "folderId": "9",
            "teamId": "team-x",
        }

    def test_server_error(self, dw_api, dw_client):
        """A 500 surfaces as FailedRequestError."""
        dw_api.get(CHARTS, status=500, body="boom")
        with pytest.raises(FailedRequestError):
            dw_client.get_charts()


class TestGetChart:
    """Reading single charts."""

    def test_get_chart(self, dw_api, dw_client):
        """get_chart fetches /v3/charts/{id}."""
        dw_api.get(f"{CHARTS}/abc12", json={"id": "abc12"})
        with pytest.warns(DeprecationWarning, match="get_chart"):
            assert dw_client.get_chart("abc12") == {"id": "abc12"}
        assert dw_api.calls[0].request.headers["Authorization"] == f"Bearer {TOKEN}"

    def test_chart_properties_alias(self, dw_api, dw_client):
        """The old alias hits the same URL."""
        dw_api.get(f"{CHARTS}/abc12", json={"id": "abc12"})
        assert dw_client.chart_properties("abc12") == {"id": "abc12"}

    def test_get_chart_not_found(self, dw_api, dw_client):
        """A 404 becomes FailedRequestError."""
        dw_api.get(f"{CHARTS}/nope1", status=404, body="missing")
        with pytest.raises(FailedRequestError, match="404"):
            dw_client.get_chart("nope1")

    def test_display_urls(self, dw_api, dw_client):
        """Display URLs come from the display-urls sub-resource."""
        urls = [{"type": "public", "url": "https://datawrapper.dwcdn.net/abc12/"}]
        dw_api.get(f"{CHARTS}/abc12/display-urls", json=urls)
        assert dw_client.get_chart_display_urls("abc12") == urls

    def test_display_chart(self, dw_api, dw_client):
        """display_chart builds an IFrame from the chart's publish metadata."""
        dw_api.get(
            f"{CHARTS}/abc12",
            json={
                "publicUrl": "https://datawrapper.dwcdn.net/abc12/",
                "metadata": {"publish": {"embed-width": 600, "embed-height": 400}},
            },
        )
        frame = dw_client.display_chart("abc12")
        assert isinstance(frame, IFrame)
        assert frame.src == "https://datawrapper.dwcdn.net/abc12/"
        assert (frame.width, frame.height) == (600, 400)

    @pytest.mark.parametrize(
        ("responsive", "expected"),
        [(False, "<iframe/>"), (True, "<div>responsive</div>")],
    )
    def test_get_iframe_code(self, dw_api, dw_client, responsive, expected):
        """The right embed snippet is picked from the metadata."""
        dw_api.get(
            f"{CHARTS}/abc12",
            json={
                "metadata": {
                    "publish": {
                        "embed-codes": {
                            "embed-method-iframe": "<iframe/>",
                            "embed-method-responsive": "<div>responsive</div>",
                        }
                    }
                }
            },
        )
        assert dw_client.get_iframe_code("abc12", responsive=responsive) == expected


class TestCreateChart:
    """create_chart posts the chart definition, then optionally the data."""

    def test_minimal(self, dw_api, dw_client):
        """Only title and type are sent when nothing else is given."""
        dw_api.post(CHARTS, json={"id": "new01"})
        with pytest.warns(DeprecationWarning, match="create_chart"):
            result = dw_client.create_chart("Title", "d3-bars")
        request = dw_api.calls[0].request
        assert result == {"id": "new01"}
        assert request.method == "POST"
        assert request.headers["content-type"] == "application/json"
        assert sent_json(request) == {"title": "Title", "type": "d3-bars"}
        assert request.req_kwargs["timeout"] == 30

    def test_all_options_and_data(self, dw_api, dw_client):
        """Options map to API names and data is uploaded as CSV afterwards."""
        dw_api.post(CHARTS, json={"id": "new01"})
        dw_api.put(f"{CHARTS}/new01/data", body="")
        dw_client.create_chart(
            "Title",
            "d3-bars",
            theme="tr",
            data=pd.DataFrame({"a": [1], "b": [2]}),
            external_data_url="https://example.com/x.csv",
            folder_id=3,
            organization_id="org",
            forkable=True,
            language="en-US",
            metadata={"describe": {"intro": "hi"}},
        )
        assert sent_json(dw_api.calls[0].request) == {
            "title": "Title",
            "type": "d3-bars",
            "theme": "tr",
            "folderId": 3,
            "organizationId": "org",
            "forkable": "true",
            "language": "en-US",
            "externalData": "https://example.com/x.csv",
            "metadata": {"describe": {"intro": "hi"}},
        }
        upload = dw_api.calls[1].request
        assert upload.method == "PUT"
        assert upload.url == f"{CHARTS}/new01/data"
        assert upload.body == b"a,b\n1,2\n"
        assert upload.headers["content-type"] == "text/csv"

    def test_forkable_false_is_sent(self, dw_api, dw_client):
        """forkable=False is sent as "false", not dropped."""
        dw_api.post(CHARTS, json={"id": "new01"})
        dw_client.create_chart("Title", "d3-bars", forkable=False)
        assert sent_json(dw_api.calls[0].request)["forkable"] == "false"


class TestUpdateChart:
    """update_chart patches only what changed."""

    def test_patch_fields(self, dw_api, dw_client):
        """Every field is mapped to its API name in a PATCH body."""
        dw_api.patch(f"{CHARTS}/abc12", json={"id": "abc12"})
        dw_client.update_chart(
            "abc12",
            title="T",
            chart_type="d3-lines",
            theme="tr",
            external_data_url="https://example.com/x.csv",
            folder_id=4,
            organization_id="org",
            forkable=True,
            language="fr-FR",
            metadata={"a": 1},
        )
        request = dw_api.calls[0].request
        assert request.method == "PATCH"
        assert sent_json(request) == {
            "title": "T",
            "type": "d3-lines",
            "theme": "tr",
            "externalData": "https://example.com/x.csv",
            "folderId": 4,
            "organizationId": "org",
            "forkable": "true",
            "language": "fr-FR",
            "metadata": {"a": 1},
        }

    def test_forkable_false_is_sent(self, dw_api, dw_client):
        """forkable=False is sent as "false", not dropped."""
        dw_api.patch(f"{CHARTS}/abc12", json={"id": "abc12"})
        dw_client.update_chart("abc12", forkable=False)
        assert sent_json(dw_api.calls[0].request) == {"forkable": "false"}

    def test_data_only_reads_then_uploads(self, dw_api, dw_client):
        """With only data, the chart is fetched (no PATCH) and the data uploaded."""
        dw_api.get(f"{CHARTS}/abc12", json={"id": "abc12"})
        dw_api.put(f"{CHARTS}/abc12/data", body="")
        result = dw_client.update_chart("abc12", data="x,y\n1,2\n")
        assert result == {"id": "abc12"}
        assert [c.request.method for c in dw_api.calls] == ["GET", "PUT"]
        assert dw_api.calls[1].request.body == b"x,y\n1,2\n"

    def test_nothing_to_update(self, dw_api, dw_client):
        """Calling with no changes raises before any request is made."""
        with pytest.raises(InvalidRequestError, match="No updates submitted"):
            dw_client.update_chart("abc12")
        assert len(dw_api.calls) == 0

    def test_update_metadata_alias(self, dw_api, dw_client):
        """The old alias sends the metadata in a PATCH."""
        dw_api.patch(f"{CHARTS}/abc12", json={"id": "abc12"})
        dw_client.update_metadata("abc12", {"k": "v"})
        assert sent_json(dw_api.calls[0].request) == {"metadata": {"k": "v"}}

    def test_update_description(self, dw_api, dw_client):
        """Description fields are nested under metadata.describe with dashed keys."""
        dw_api.patch(f"{CHARTS}/abc12", json={"id": "abc12"})
        dw_client.update_description(
            "abc12",
            source_name="Reuters",
            source_url="https://reuters.com",
            intro="Intro",
            byline="Me",
            aria_description="Alt",
            number_prepend="$",
            number_append="m",
            number_format="0,0",
            number_divisor=1000,
            hide_title=True,
        )
        assert sent_json(dw_api.calls[0].request) == {
            "metadata": {
                "describe": {
                    "hide-title": True,
                    "source-name": "Reuters",
                    "source-url": "https://reuters.com",
                    "intro": "Intro",
                    "byline": "Me",
                    "aria-description": "Alt",
                    "number-prepend": "$",
                    "number-append": "m",
                    "number-format": "0,0",
                    "number-divisor": 1000,
                }
            }
        }

    @pytest.mark.parametrize(
        ("argument", "key", "value"),
        [
            ("source_name", "source-name", ""),
            ("source_url", "source-url", ""),
            ("intro", "intro", ""),
            ("byline", "byline", ""),
            ("aria_description", "aria-description", ""),
            ("number_prepend", "number-prepend", ""),
            ("number_append", "number-append", ""),
            ("number_format", "number-format", ""),
            ("number_divisor", "number-divisor", 0),
        ],
    )
    def test_update_description_sends_empty_values(
        self, dw_api, dw_client, argument, key, value
    ):
        """An empty value is sent, so it clears the field, and nothing else is."""
        dw_api.patch(f"{CHARTS}/abc12", json={"id": "abc12"})
        dw_client.update_description("abc12", **{argument: value})
        assert sent_json(dw_api.calls[0].request) == {
            "metadata": {"describe": {key: value}}
        }

    def test_update_description_leaves_hidden_title_alone(self, dw_api, dw_client):
        """Leaving out hide_title does not send it, so a hidden title stays hidden."""
        dw_api.patch(f"{CHARTS}/abc12", json={"id": "abc12"})
        dw_client.update_description("abc12", byline="Me")
        assert sent_json(dw_api.calls[0].request) == {
            "metadata": {"describe": {"byline": "Me"}}
        }

    def test_update_description_shows_title_when_asked(self, dw_api, dw_client):
        """hide_title=False is sent, so a hidden title can be shown again."""
        dw_api.patch(f"{CHARTS}/abc12", json={"id": "abc12"})
        dw_client.update_description("abc12", hide_title=False)
        assert sent_json(dw_api.calls[0].request) == {
            "metadata": {"describe": {"hide-title": False}}
        }

    def test_update_description_nothing_to_update(self, dw_api, dw_client):
        """Calling with no changes raises before any request is made."""
        with pytest.raises(InvalidRequestError, match="No updates submitted"):
            dw_client.update_description("abc12")
        assert len(dw_api.calls) == 0


class TestChartActions:
    """Delete, copy, fork, move, publish and refresh."""

    def test_delete(self, dw_api, dw_client):
        """delete_chart sends DELETE to the chart URL."""
        dw_api.delete(f"{CHARTS}/abc12", body="")
        with pytest.warns(DeprecationWarning, match="delete_chart"):
            assert dw_client.delete_chart("abc12") is True
        assert dw_api.calls[0].request.method == "DELETE"

    def test_copy_and_fork(self, dw_api, dw_client):
        """Copy and fork POST to their own sub-resources."""
        dw_api.post(f"{CHARTS}/abc12/copy", json={"id": "cop01"})
        dw_api.post(f"{CHARTS}/abc12/fork", json={"id": "frk01"})
        assert dw_client.copy_chart("abc12") == {"id": "cop01"}
        assert dw_client.fork_chart("abc12") == {"id": "frk01"}

    def test_move_chart(self, dw_api, dw_client):
        """Moving a chart patches its folderId."""
        dw_api.patch(f"{CHARTS}/abc12", json={"id": "abc12", "folderId": 5})
        assert dw_client.move_chart("abc12", 5)["folderId"] == 5
        assert sent_json(dw_api.calls[0].request) == {"folderId": 5}

    def test_publish_returns_dict(self, dw_api, dw_client):
        """publish_chart POSTs to /publish and returns the reply."""
        dw_api.post(f"{CHARTS}/abc12/publish", json={"data": {"id": "abc12"}})
        with pytest.warns(DeprecationWarning, match="publish_chart"):
            assert dw_client.publish_chart("abc12") == {"data": {"id": "abc12"}}

    def test_publish_display_returns_iframe(self, dw_api, dw_client):
        """With display on, the reply is turned into an IFrame."""
        dw_api.post(
            f"{CHARTS}/abc12/publish",
            json={
                "data": {
                    "publicUrl": "https://datawrapper.dwcdn.net/abc12/",
                    "metadata": {"publish": {"embed-width": 300, "embed-height": 200}},
                }
            },
        )
        frame = dw_client.publish_chart("abc12", display=True)
        assert isinstance(frame, IFrame)
        assert frame.src == "https://datawrapper.dwcdn.net/abc12/"
        assert (frame.width, frame.height) == (300, 200)

    def test_refresh_data(self, dw_api, dw_client):
        """refresh_data POSTs to data/refresh."""
        dw_api.post(f"{CHARTS}/abc12/data/refresh", json={"id": "abc12"})
        assert dw_client.refresh_data("abc12") == {"id": "abc12"}
        assert dw_api.calls[0].request.method == "POST"


class TestChartData:
    """Reading and writing chart data."""

    def test_get_data_csv(self, dw_api, dw_client):
        """CSV data comes back as a DataFrame."""
        dw_api.get(f"{CHARTS}/abc12/data", body="a,b\n1,2\n", content_type="text/csv")
        pd.testing.assert_frame_equal(
            dw_client.get_data("abc12"), pd.DataFrame({"a": [1], "b": [2]})
        )

    def test_chart_data_alias(self, dw_api, dw_client):
        """The old alias reads from the same URL."""
        dw_api.get(f"{CHARTS}/abc12/data", body="a\n1\n", content_type="text/csv")
        assert dw_client.chart_data("abc12")["a"].tolist() == [1]

    def test_add_data_string(self, dw_api, dw_client):
        """A string is uploaded as UTF-8 CSV bytes."""
        dw_api.put(f"{CHARTS}/abc12/data", body="")
        assert dw_client.add_data("abc12", "é,b\n1,2\n") is True
        request = dw_api.calls[0].request
        assert request.body == "é,b\n1,2\n".encode()
        assert request.headers["content-type"] == "text/csv"

    def test_add_data_dataframe_has_no_index(self, dw_api, dw_client, monkeypatch):
        """A DataFrame is converted to CSV without its index."""
        monkeypatch.setattr("os.linesep", "\r\n")
        dw_api.put(f"{CHARTS}/abc12/data", body="")
        dw_client.add_data("abc12", pd.DataFrame({"a": [1, 2]}, index=[10, 11]))
        assert dw_api.calls[0].request.body == b"a\n1\n2\n"

    def test_add_json(self, dw_api, dw_client):
        """add_json flips the JSON metadata flag, then uploads the dumped data."""
        dw_api.patch(f"{CHARTS}/abc12", json={"id": "abc12"})
        dw_api.put(f"{CHARTS}/abc12/data", body="")
        assert dw_client.add_json("abc12", {"markers": [1, 2]}) is True
        assert sent_json(dw_api.calls[0].request) == {
            "metadata": {"data": {"json": True}}
        }
        assert dw_api.calls[1].request.body == b'{"markers": [1, 2]}'


class TestExportChart:
    """export_chart builds its query and writes the file."""

    def test_default_query_and_file(self, dw_api, dw_client, tmp_path):
        """Defaults go out as an exact query and the bytes land on disk."""
        dw_api.get(
            f"{CHARTS}/abc12/export/png", body=b"PNGDATA", content_type="image/png"
        )
        with pytest.warns(DeprecationWarning, match="export_chart"):
            path = dw_client.export_chart("abc12", filepath=str(tmp_path / "out.png"))
        request = dw_api.calls[0].request
        assert sent_query(request) == {
            "unit": "px",
            "mode": "rgb",
            "width": "400",
            "plain": "false",
            "zoom": "2",
            "scale": "1",
            "borderWidth": "20",
            "transparent": "false",
            "download": "false",
            "fullVector": "false",
            "ligatures": "true",
            "logo": "auto",
            "dark": "false",
        }
        assert path == tmp_path / "out.png"
        assert path.read_bytes() == b"PNGDATA"

    def test_optional_params_and_output_suffix(self, dw_api, dw_client, tmp_path):
        """Optional values are added, and the file suffix follows the format."""
        dw_api.get(
            f"{CHARTS}/abc12/export/svg", body=b"<svg/>", content_type="image/svg+xml"
        )
        path = dw_client.export_chart(
            "abc12",
            unit="mm",
            mode="cmyk",
            width=600,
            height="auto",
            plain=True,
            zoom=3,
            scale=2,
            border_width=0,
            border_color="#ff0000",
            transparent=True,
            download=True,
            full_vector=True,
            ligatures=False,
            logo="on",
            logo_id="logo1",
            dark=True,
            output="svg",
            filepath=str(tmp_path / "out.png"),
        )
        assert sent_query(dw_api.calls[0].request) == {
            "unit": "mm",
            "mode": "cmyk",
            "width": "600",
            "height": "auto",
            "plain": "true",
            "zoom": "3",
            "scale": "2",
            "borderWidth": "0",
            "borderColor": "#ff0000",
            "transparent": "true",
            "download": "true",
            "fullVector": "true",
            "ligatures": "false",
            "logo": "on",
            "logoId": "logo1",
            "dark": "true",
        }
        assert path == tmp_path / "out.svg"
        assert path.read_bytes() == b"<svg/>"

    def test_display_returns_image(self, dw_api, dw_client, tmp_path):
        """With display on, an IPython Image pointing at the file is returned."""
        dw_api.get(
            f"{CHARTS}/abc12/export/png", body=b"PNGDATA", content_type="image/png"
        )
        image = dw_client.export_chart(
            "abc12", filepath=str(tmp_path / "out.png"), display=True
        )
        assert (tmp_path / "out.png").read_bytes() == b"PNGDATA"
        assert type(image).__name__ == "Image"

    def test_export_failure_writes_nothing(self, dw_api, dw_client, tmp_path):
        """A failed export raises and leaves no file."""
        dw_api.get(f"{CHARTS}/abc12/export/png", status=502, body="bad")
        with pytest.raises(FailedRequestError, match="502"):
            dw_client.export_chart("abc12", filepath=str(tmp_path / "out.png"))
        assert not (tmp_path / "out.png").exists()
