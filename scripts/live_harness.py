"""A small, careful toolkit for checks that need the real Datawrapper service.

These tools are for maintainers and AI sessions. They answer questions such as
"does this setting change the picture?" by making a throwaway chart, drawing it,
and comparing the pictures. Making a chart uses Datawrapper API credits, so
everything here is built to spend as few as possible and to clean up after itself.
CI never runs any of it, and no test in this repository calls the network.

The rules the toolkit follows:

* The access token is read from the ``DATAWRAPPER_ACCESS_TOKEN`` environment
  variable and nowhere else. It is never printed, logged or put in an error.
* A session has a chart budget (default 3, never more than 20). Asking for one
  more chart than the budget raises an error instead of spending credits.
* Every chart is titled ``"<label> (safe to delete)"``.
* Every chart the session made is deleted when the session ends, even after an
  error or Ctrl-C. The delete is confirmed by asking for the chart again and
  getting a 404. Any chart that could not be deleted is named.
* Nothing is created, changed, published or deleted unless the command line said
  ``--yes``. A token can reach any ``uv run`` here (``UV_ENV_FILE`` loads it), so
  having a token is not permission to spend. A session built without
  ``confirmed=True`` refuses with :class:`NotConfirmedError` before any request.
* The first HTTP 402 ("Insufficient API credits") stops the session with a plain
  message. Nothing is retried, anywhere.

Example::

    with LiveSession(budget=1, confirmed=True) as live:
        chart_id = live.create_chart("column-chart", "Year,A")
        before = live.render_hash(chart_id)
        live.set_visualize(chart_id, {"base-color": 3})
        after = live.render_hash(chart_id)
    print("SAME" if before == after else "CHANGES")

A note on settings: Datawrapper merges what you save into what is already there,
including settings nested inside other settings. Saving ``{"a": 1}`` and then
``{"b": 2}`` leaves both in place. To go back to a starting picture, save every
key you are testing again with its starting value. :meth:`LiveSession.reset_visualize`
does that for you.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
from dataclasses import dataclass
from types import TracebackType
from typing import Any, Protocol

import requests

API = "https://api.datawrapper.de/v3"
TOKEN_VARIABLE = "DATAWRAPPER_ACCESS_TOKEN"  # noqa: S105 - a variable name, not a secret
SUFFIX = "(safe to delete)"
DEFAULT_BUDGET = 3
MAX_BUDGET = 20


class LiveError(Exception):
    """Something went wrong while talking to Datawrapper.

    The message is always safe to print. It never contains the access token.
    """


class OutOfCreditsError(LiveError):
    """Datawrapper answered 402: the account has no API credits left."""


class NotConfirmedError(LiveError):
    """The command line did not say ``--yes``, so nothing may be spent or changed."""


class BudgetExceededError(LiveError):
    """The session was asked to make more charts than its budget allows."""


@dataclass
class Reply:
    """What came back from one web request.

    Attributes:
        status: The HTTP status code.
        content: The raw response body.
    """

    status: int
    content: bytes = b""

    def json(self) -> dict[str, Any]:
        """Read the body as JSON.

        Returns:
            The decoded JSON, or an empty dict if the body is not JSON.

        Example:
            >>> Reply(200, b'{"id": "abc"}').json()
            {'id': 'abc'}
            >>> Reply(500, b"oops").json()
            {}
        """
        import json

        try:
            body = json.loads(self.content or b"{}")
        except ValueError:
            return {}
        return body if isinstance(body, dict) else {}

    @property
    def message(self) -> str:
        """A short plain description of the reply, for error messages.

        Example:
            >>> Reply(402, b'{"message": "Insufficient API credits"}').message
            'Insufficient API credits'
        """
        body = self.json()
        if body.get("message"):
            return str(body["message"])[:200]
        return self.content[:120].decode("utf-8", "replace")


class Transport(Protocol):
    """The one thing a session needs to talk to Datawrapper.

    Tests pass a fake with the same method. Nothing else in this file touches
    the network.
    """

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        body: bytes | None = None,
        content_type: str | None = None,
    ) -> Reply:
        """Send one request and return the reply without retrying.

        Args:
            method: ``"GET"``, ``"POST"``, ``"PUT"``, ``"PATCH"`` or ``"DELETE"``.
            path: The path under the API root, such as ``"/charts"``.
            params: Query string values.
            json: A JSON body.
            body: A raw body, such as CSV text.
            content_type: The type of ``body``.

        Returns:
            The reply, whatever its status.
        """
        ...


class RequestsTransport:
    """The real transport. It sends one request and never retries.

    The token is held privately and hidden from ``repr`` and ``str``.

    Args:
        token: The Datawrapper access token.
        session: Anything with a ``requests.request`` style method (for tests).

    Example:
        >>> repr(RequestsTransport("secret-value"))
        'RequestsTransport(token=<hidden>)'
    """

    def __init__(self, token: str, session: requests.Session | None = None) -> None:
        """Keep the token and the web session.

        Args:
            token: The Datawrapper access token.
            session: An object with a ``request`` method. Defaults to ``requests``.
        """
        self._token = token
        self._session = session or requests

    @classmethod
    def from_environment(cls) -> RequestsTransport:
        """Build a transport from the ``DATAWRAPPER_ACCESS_TOKEN`` variable.

        Returns:
            A ready transport.

        Raises:
            LiveError: If the variable is missing or empty.
        """
        token = os.environ.get(TOKEN_VARIABLE, "").strip()
        if not token:
            raise LiveError(f"Set {TOKEN_VARIABLE} to run live checks.")
        return cls(token)

    def __repr__(self) -> str:
        """Describe the transport without the token.

        Returns:
            A fixed text with the token hidden.
        """
        return "RequestsTransport(token=<hidden>)"

    __str__ = __repr__

    def _scrub(self, text: str) -> str:
        """Remove the token from any text.

        Args:
            text: Text that might mention the token.

        Returns:
            The text with the token replaced.
        """
        return text.replace(self._token, "<hidden>")

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        body: bytes | None = None,
        content_type: str | None = None,
    ) -> Reply:
        """Send one request.

        Args:
            method: The HTTP verb.
            path: The path under the API root.
            params: Query string values.
            json: A JSON body.
            body: A raw body.
            content_type: The type of ``body``.

        Returns:
            The reply, whatever its status.

        Raises:
            LiveError: If the request could not be made at all.
        """
        headers = {"Authorization": f"Bearer {self._token}"}
        if content_type:
            headers["Content-Type"] = content_type
        try:
            response = self._session.request(
                method,
                f"{API}{path}",
                headers=headers,
                params=params,
                json=json,
                data=body,
                timeout=120,
            )
        except Exception as exc:  # noqa: BLE001 - re-raised with the token removed
            raise LiveError(
                self._scrub(f"{method} {path} failed: {type(exc).__name__}")
            ) from None
        return Reply(response.status_code, response.content)


def short_hash(content: bytes) -> str:
    """Shorten a picture to a fingerprint for comparing.

    Args:
        content: The picture bytes.

    Returns:
        The first 12 characters of the SHA-256 hash.

    Example:
        >>> short_hash(b"abc")
        'ba7816bf8f01'
    """
    return hashlib.sha256(content).hexdigest()[:12]


def add_yes_argument(parser: argparse.ArgumentParser) -> None:
    """Add the ``--yes`` option that every spending script needs.

    Args:
        parser: The script's argument parser.

    Example:
        >>> parser = argparse.ArgumentParser()
        >>> add_yes_argument(parser)
        >>> parser.parse_args(["--yes"]).yes
        True
        >>> parser.parse_args([]).yes
        False
    """
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Really do it. Without this the script only says what it would do "
        "and exits with status 2. It spends or changes things on Datawrapper.",
    )


def require_yes(confirmed: bool, plan: str) -> bool:
    """Say what a script would do and stop, unless ``--yes`` was given.

    Call this right after reading the arguments, before any session or request.

    Args:
        confirmed: True if the command line had ``--yes``.
        plan: A plain phrase, such as ``"create and publish 1 chart"``.

    Returns:
        True if the script may go on. False if it printed a refusal; the script
        should then return 2.

    Example:
        >>> require_yes(False, "create 1 chart")
        would create 1 chart; add --yes to run it. Nothing was sent to Datawrapper.
        False
        >>> require_yes(True, "create 1 chart")
        True
    """
    if confirmed:
        return True
    print(f"would {plan}; add --yes to run it. Nothing was sent to Datawrapper.")
    return False


class LiveSession:
    """A budgeted, self-cleaning session with the real Datawrapper service.

    Use it as a context manager. Every chart made through it is deleted on exit.

    Args:
        budget: How many charts this session may create (1 to 20, default 3).
        transport: How to talk to Datawrapper. Defaults to the real one.
        confirmed: True only when the command line said ``--yes``. Without it,
            every action that creates, changes, publishes or deletes raises
            :class:`NotConfirmedError` before a request is made. Reading is allowed.

    Raises:
        LiveError: If the budget is out of range, or no token is set.

    Example:
        >>> LiveSession(budget=3, transport=object()).budget
        3
        >>> LiveSession(transport=object()).confirmed
        False
    """

    def __init__(
        self,
        budget: int = DEFAULT_BUDGET,
        transport: Transport | None = None,
        *,
        confirmed: bool = False,
    ) -> None:
        """Set up the session. No request is made yet.

        Args:
            budget: How many charts this session may create.
            transport: How to talk to Datawrapper. Defaults to the real one.
            confirmed: True only when the command line said ``--yes``.

        Raises:
            LiveError: If the budget is out of range, or no token is set.
        """
        if not 1 <= budget <= MAX_BUDGET:
            raise LiveError(
                f"The chart budget must be between 1 and {MAX_BUDGET}, not {budget}."
            )
        self.budget = budget
        self.confirmed = confirmed
        self.transport: Transport = transport or RequestsTransport.from_environment()
        self.created: list[str] = []
        self.undeleted: list[str] = []
        self.out_of_credits = False

    def __repr__(self) -> str:
        """Describe the session without anything secret.

        Returns:
            The budget and the number of charts made so far.
        """
        return f"LiveSession(budget={self.budget}, created={len(self.created)})"

    __str__ = __repr__

    def __enter__(self) -> LiveSession:
        """Start the session.

        Returns:
            The session itself.
        """
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        _tb: TracebackType | None,
    ) -> None:
        """Delete every chart made, then report any that could not be deleted.

        Args:
            exc_type: The error type, if one is in flight.
            exc: The error, if one is in flight.
            _tb: The traceback, if one is in flight.

        Raises:
            LiveError: If some charts could not be deleted and no other error
                is already on its way out.
        """
        self.delete_all()
        if self.undeleted:
            message = (
                "Could not delete these charts. Remove them by hand or run "
                f"scripts/live_find_strays.py --delete: {', '.join(self.undeleted)}"
            )
            print(message, file=sys.stderr)
            if exc_type is None:
                raise LiveError(message)

    def require_confirmed(self, action: str) -> None:
        """Stop unless the command line said ``--yes``. Makes no request.

        Args:
            action: A plain phrase for what was about to happen, such as
                ``"create a chart"``.

        Raises:
            NotConfirmedError: If the session was not confirmed.

        Example:
            >>> try:
            ...     LiveSession(transport=object()).require_confirmed("create a chart")
            ... except NotConfirmedError as error:
            ...     print(str(error)[:34])
            Refusing to create a chart: this w
        """
        if not self.confirmed:
            raise NotConfirmedError(
                f"Refusing to {action}: this would change or spend something on "
                "Datawrapper. Add --yes to the command to allow it. Nothing was sent."
            )

    def _send(self, method: str, path: str, **kwargs: Any) -> Reply:
        """Send a request, stopping for good on a 402.

        Args:
            method: The HTTP verb.
            path: The path under the API root.
            **kwargs: Passed to the transport.

        Returns:
            The reply.

        Raises:
            OutOfCreditsError: On a 402, now or on any later request.
        """
        if self.out_of_credits:
            raise OutOfCreditsError(
                "Stopped earlier: the account is out of API credits."
            )
        reply = self.transport.request(method, path, **kwargs)
        if reply.status == 402:
            self.out_of_credits = True
            raise OutOfCreditsError(
                f"Datawrapper says: {reply.message or 'Insufficient API credits'} (402). "
                "Stopping. Nothing was retried."
            )
        return reply

    def _expect(
        self, reply: Reply, what: str, ok: tuple[int, ...] = (200, 201, 204)
    ) -> Reply:
        """Check a reply has a good status.

        Args:
            reply: The reply to check.
            what: A short description for the error message.
            ok: The statuses that count as success.

        Returns:
            The same reply.

        Raises:
            LiveError: If the status is not in ``ok``.
        """
        if reply.status not in ok:
            raise LiveError(f"{what} failed with {reply.status}: {reply.message}")
        return reply

    def create_chart(self, chart_type: str, csv: str, label: str = "live check") -> str:
        """Create a throwaway chart with data.

        Args:
            chart_type: A Datawrapper type such as ``"column-chart"``.
            csv: The data as CSV text.
            label: A short name. The title becomes ``"<label> (safe to delete)"``.

        Returns:
            The new chart's id.

        Raises:
            BudgetExceededError: If the budget is used up.
            NotConfirmedError: If the session was not confirmed.
            LiveError: If Datawrapper refuses.
        """
        self.reserve_chart()
        reply = self._expect(
            self._send(
                "POST",
                "/charts",
                json={"title": f"{label} {SUFFIX}", "type": chart_type},
            ),
            "Creating a chart",
        )
        chart_id = str(reply.json()["id"])
        self.created.append(chart_id)
        self._expect(
            self._send(
                "PUT",
                f"/charts/{chart_id}/data",
                body=csv.encode("utf-8"),
                content_type="text/csv",
            ),
            "Uploading data",
        )
        return chart_id

    def reserve_chart(self) -> None:
        """Check the budget allows one more chart, before something else makes it.

        Use this together with :meth:`adopt_chart` when a chart is made by the
        library instead of by :meth:`create_chart`.

        Raises:
            NotConfirmedError: If the session was not confirmed.
            OutOfCreditsError: If an earlier request was answered with 402.
            BudgetExceededError: If the budget is used up.
        """
        self.require_confirmed("create a chart")
        if self.out_of_credits:
            raise OutOfCreditsError(
                "Stopped earlier: the account is out of API credits."
            )
        if len(self.created) >= self.budget:
            raise BudgetExceededError(
                f"Chart budget of {self.budget} is used up. Reuse a chart or raise --budget "
                f"(the hard limit is {MAX_BUDGET})."
            )

    def adopt_chart(self, chart_id: str) -> None:
        """Take charge of a chart made elsewhere, so it is deleted at the end.

        Args:
            chart_id: The id of a throwaway chart the library just created. Its
                title must end ``"(safe to delete)"``.

        Raises:
            NotConfirmedError: If the session was not confirmed.

        Example:
            >>> live = LiveSession(budget=1, transport=object(), confirmed=True)
            >>> live.adopt_chart("abc12")
            >>> live.created
            ['abc12']
        """
        self.require_confirmed("take charge of a chart")
        self.created.append(chart_id)

    def patch_metadata(
        self, chart_id: str, section: str, settings: dict[str, Any]
    ) -> None:
        """Save settings into one section of the chart's metadata.

        The settings are merged into what is already saved, so keys you leave
        out keep their old values.

        Args:
            chart_id: The chart to change.
            section: A metadata section, such as ``"visualize"`` or ``"axes"``.
            settings: The settings to save.

        Raises:
            NotConfirmedError: If the session was not confirmed.
            LiveError: If Datawrapper refuses.
        """
        self.require_confirmed("change a chart's settings")
        self._expect(
            self._send(
                "PATCH", f"/charts/{chart_id}", json={"metadata": {section: settings}}
            ),
            f"Saving {section} settings",
        )

    def set_visualize(self, chart_id: str, settings: dict[str, Any]) -> None:
        """Save settings into the chart's ``visualize`` section (merged).

        Args:
            chart_id: The chart to change.
            settings: The settings to save.
        """
        self.patch_metadata(chart_id, "visualize", settings)

    def reset_visualize(
        self,
        chart_id: str,
        baseline: dict[str, Any],
        keys: list[str] | set[str],
    ) -> None:
        """Put the chart back to its baseline by saving each key under test again.

        Args:
            chart_id: The chart to change.
            baseline: The starting settings. It must include every key in ``keys``.
            keys: Every key any test case changes.

        Raises:
            LiveError: If a key in ``keys`` has no baseline value.

        Example:
            Saving only the keys under test, each with its starting value, is
            enough to undo a previous case.
        """
        missing = sorted(set(keys) - set(baseline))
        if missing:
            raise LiveError(
                "The baseline must give a starting value for every key under test. "
                f"Missing: {', '.join(missing)}"
            )
        self.set_visualize(chart_id, {key: baseline[key] for key in sorted(keys)})

    def render_hash(self, chart_id: str) -> str:
        """Draw the chart as a plain PNG and fingerprint it.

        The picture is 500 pixels wide, zoom 1, plain, with automatic height.

        Args:
            chart_id: The chart to draw.

        Returns:
            A short SHA-256 fingerprint of the picture.

        Raises:
            LiveError: If the export fails.
        """
        reply = self._expect(
            self._send(
                "GET",
                f"/charts/{chart_id}/export/png",
                params={"width": 500, "zoom": 1, "plain": "true", "height": "auto"},
            ),
            "Drawing the chart",
            ok=(200,),
        )
        return short_hash(reply.content)

    def delete_all(self) -> list[str]:
        """Delete every chart this session made and confirm each is gone.

        A chart counts as gone when asking for it again returns 404. This works
        even after a 402 and never raises.

        Returns:
            The ids that could not be deleted (also kept in ``self.undeleted``).

        Raises:
            NotConfirmedError: If there is something to delete but the session
                was not confirmed. (A session that never made a chart has nothing
                to delete and makes no request.)
        """
        if self.created:
            self.require_confirmed("delete charts")
        remaining = []
        for chart_id in self.created:
            try:
                self.transport.request("DELETE", f"/charts/{chart_id}")
                gone = (
                    self.transport.request("GET", f"/charts/{chart_id}").status == 404
                )
            except Exception:  # noqa: BLE001 - cleanup must report, not raise
                gone = False
            if not gone:
                remaining.append(chart_id)
        self.created = []
        self.undeleted.extend(remaining)
        return remaining


def report_error(error: LiveError) -> int:
    """Print a live-check error in plain words and pick an exit code.

    Args:
        error: The error that stopped a script.

    Returns:
        2 when the account is out of credits, otherwise 1.

    Example:
        >>> report_error(LiveError("The token is missing."))
        error: The token is missing.
        1
    """
    print(f"error: {error}")
    return 2 if isinstance(error, OutOfCreditsError) else 1
