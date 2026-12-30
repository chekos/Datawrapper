"""Folders in Datawrapper's archive: find, make, rename, move, copy and delete them."""

from __future__ import annotations

import contextlib
import os
from typing import TYPE_CHECKING, ClassVar, Literal, Self, cast

import requests
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

from datawrapper.__main__ import Datawrapper
from datawrapper.chart_factory import ChartOrderField, find_charts
from datawrapper.charts.models.settings import JsonObject, SettingsReader

if TYPE_CHECKING:
    from datawrapper.charts.models.chart_info import ChartInfo

# How long to wait for an answer about folders, in seconds. A newsroom's archive
# can hold a great many.
_READ_TIMEOUT = 60

_JSON_HEADERS = {"content-type": "application/json"}


def _connect(access_token: str | None) -> Datawrapper:
    """Make a client for the token given, or for the one in the environment.

    Args:
        access_token: A Datawrapper API access token, or ``None`` to use the
            DATAWRAPPER_ACCESS_TOKEN environment variable.

    Returns:
        The client.

    Raises:
        ValueError: If there is no token.

    Examples:
        >>> client = _connect("my-token")
    """
    token = access_token or os.getenv("DATAWRAPPER_ACCESS_TOKEN")
    if token in (None, ""):
        raise ValueError(
            "No Datawrapper access token provided. "
            "Set DATAWRAPPER_ACCESS_TOKEN environment variable or pass access_token parameter."
        )
    return Datawrapper(access_token=token)


def _read_folder(client: Datawrapper, folder_id: int) -> JsonObject:
    """Ask Datawrapper about one folder.

    Args:
        client: The client to ask with.
        folder_id: The folder's ID.

    Returns:
        The folder as Datawrapper describes it, with its charts and subfolders.

    Raises:
        ValueError: If the answer is not a folder.
        FailedRequestError: If the API request fails.

    Examples:
        >>> _read_folder(_connect(None), 123)  # doctest: +SKIP
    """
    response: object = client.get(
        f"{client._FOLDERS_URL}/{folder_id}", timeout=_READ_TIMEOUT
    )
    if not isinstance(response, dict):
        raise ValueError("Datawrapper did not answer with a folder.")
    return cast("JsonObject", response)


class Folder(BaseModel):
    """A folder in your own archive or in a team's.

    Get one with :meth:`get`, :meth:`create` or :meth:`list_all`. Its fields are
    what Datawrapper said about it, and you cannot set them. :meth:`rename` and
    :meth:`move` change the folder in Datawrapper and update the fields to match.
    Changes made elsewhere, such as in the web app, are not noticed.

    The access token used to get a folder is used again by its methods. It is
    not one of the fields, so it is not printed or serialized with them.

    Args:
        folder_id: The folder's ID.
        name: The folder's name. An empty string if Datawrapper sent none.
        parent_id: The folder this one is in. ``None`` for the top level.
        team_id: The team that owns the folder. ``None`` for a private folder.
        user_id: The user that owns a private folder, when Datawrapper says.
        workspace: The short name of the workspace the folder is in.

    Returns:
        A ``Folder``.

    Raises:
        ValueError: If a value is not the kind its field takes.

    Examples:
        >>> Folder(folder_id=12, name="Elections").parent_id is None
        True
    """

    model_config = ConfigDict(frozen=True)

    # A folder's fields change when it is renamed or moved, so it cannot be a
    # set member or a dictionary key.
    __hash__: ClassVar[None] = None

    #: The folder's ID
    folder_id: int = Field(description="The folder's ID")
    #: The folder's name. An empty string if Datawrapper sent none
    name: str = Field(
        default="",
        description="The folder's name. An empty string if Datawrapper sent none",
    )
    #: The folder this one is in. None for the top level
    parent_id: int | None = Field(
        default=None, description="The folder this one is in. None for the top level"
    )
    #: The team that owns the folder. None for a private folder
    team_id: str | None = Field(
        default=None,
        description="The team that owns the folder. None for a private folder",
    )
    #: The user that owns a private folder, when Datawrapper says
    user_id: int | None = Field(
        default=None,
        description="The user that owns a private folder, when Datawrapper says",
    )
    #: The short name of the workspace the folder is in
    workspace: str | None = Field(
        default=None, description="The short name of the workspace the folder is in"
    )

    _client: Datawrapper | None = PrivateAttr(default=None)
    _deleted: bool = PrivateAttr(default=False)

    def __eq__(self, other: object) -> bool:
        """Compare two folders by their fields, not by the token they use.

        Args:
            other: What to compare with.

        Returns:
            ``True`` when ``other`` is a folder with the same fields.

        Examples:
            >>> Folder(folder_id=1) == Folder(folder_id=1)
            True
        """
        if not isinstance(other, Folder):
            return NotImplemented
        return self.model_dump() == other.model_dump()

    @classmethod
    def from_api(cls, response: JsonObject) -> Self:
        """Read a folder as the Datawrapper API describes it.

        Keys that are missing, ``null`` or of an unexpected kind are left out,
        and keys this class does not use are ignored.

        Args:
            response: One folder from the API, with an ``id``.

        Returns:
            The folder. It has no access token of its own.

        Raises:
            ValueError: If there is no ``id``.

        Examples:
            >>> folder = Folder.from_api({"id": 12, "name": "Elections"})
            >>> folder.folder_id, folder.name, folder.team_id
            (12, 'Elections', None)
        """
        folder = SettingsReader(response)
        folder_id = folder.get_int("id")
        if folder_id is None:
            raise ValueError("A folder from Datawrapper needs an id.")
        return cls(
            folder_id=folder_id,
            name=folder.get_str("name") or "",
            parent_id=folder.get_int("parentId"),
            team_id=folder.get_str("teamId"),
            user_id=folder.get_int("userId"),
            workspace=folder.get_str("workspace"),
        )

    @classmethod
    def get(cls, folder_id: int, access_token: str | None = None) -> Self:
        """Fetch a folder.

        Args:
            folder_id: The folder's ID.
            access_token: Optional Datawrapper API access token. If not provided,
                will attempt to use the DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            The folder.

        Raises:
            ValueError: If there is no access token, or the answer is not a folder.
            FailedRequestError: If the API request fails.

        Examples:
            >>> folder = Folder.get(123)  # doctest: +SKIP
        """
        client = _connect(access_token)
        folder = cls.from_api(_read_folder(client, folder_id))
        folder._client = client
        return folder

    @classmethod
    def create(
        cls,
        name: str,
        *,
        parent_id: int | None = None,
        team_id: str | None = None,
        workspace: str | None = None,
        access_token: str | None = None,
    ) -> Self:
        """Make a new folder.

        Args:
            name: The new folder's name, up to 128 characters.
            parent_id: The folder to put it in. ``None`` for the top level.
            team_id: The team that should own it. Without one the folder is
                private to you, so give it when the parent is a team's folder.
            workspace: The short name of the workspace to make it in.
            access_token: Optional Datawrapper API access token. If not provided,
                will attempt to use the DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            The new folder.

        Raises:
            ValueError: If there is no access token, or Datawrapper does not say
                which folder it made. In the second case the folder may exist.
            FailedRequestError: If the API request fails.

        Examples:
            >>> folder = Folder.create("Elections")  # doctest: +SKIP
            >>> Folder.create("2028", parent_id=123, team_id="news")  # doctest: +SKIP
        """
        client = _connect(access_token)
        data: JsonObject = {"name": name}
        if parent_id is not None:
            data["parentId"] = parent_id
        if team_id is not None:
            data["teamId"] = team_id
        if workspace is not None:
            data["workspace"] = workspace
        response: object = client.post(
            client._FOLDERS_URL, data=data, extra_headers=_JSON_HEADERS
        )
        if not isinstance(response, dict) or "id" not in response:
            raise ValueError(
                "Datawrapper did not say which folder it made. It may have been "
                "created: check with Folder.list_all() before trying again."
            )
        folder = cls.from_api({**data, **response})
        folder._client = client
        return folder

    @classmethod
    def list_all(
        cls, *, workspace: str | None = None, access_token: str | None = None
    ) -> list[Self]:
        """List every folder you can see, your own and your teams'.

        Folders inside other folders are included. Use ``parent_id`` and
        ``team_id`` to tell where each one is.

        Args:
            workspace: Only folders in the workspace with this short name.
            access_token: Optional Datawrapper API access token. If not provided,
                will attempt to use the DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            The folders, in the order Datawrapper gave them.

        Raises:
            ValueError: If there is no access token, or the answer is not a list
                of folders.
            FailedRequestError: If the API request fails.

        Examples:
            >>> for folder in Folder.list_all():  # doctest: +SKIP
            ...     print(folder.folder_id, folder.name)
        """
        client = _connect(access_token)
        # "compact" asks for the number of charts in each folder, not the charts.
        params = {"compact": "true"}
        if workspace is not None:
            params["workspace"] = workspace
        response: object = client.get(
            client._FOLDERS_URL, params=params, timeout=_READ_TIMEOUT
        )
        owners = response.get("list") if isinstance(response, dict) else None
        if not isinstance(owners, list):
            raise ValueError("Datawrapper did not answer with a list of folders.")

        found: dict[int, Self] = {}

        def read(entries: object, inherited: JsonObject) -> None:
            """Collect folders and the folders nested in them.

            Args:
                entries: A list of folders from the answer. Anything else is ignored.
                inherited: What a folder's place in the answer says about it,
                    used for the keys the folder does not have itself.

            Returns:
                None

            Examples:
                >>> read([{"id": 1}], {})  # doctest: +SKIP
            """
            if not isinstance(entries, list):
                return
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                if not isinstance(entry.get("id"), int):
                    continue
                folder = cls.from_api({**inherited, **entry})
                folder._client = client
                # A folder may also appear as a bare ID. Keep the fuller entry.
                if folder.folder_id not in found or folder.name:
                    found[folder.folder_id] = folder
                nested: JsonObject = {
                    "parentId": folder.folder_id,
                    "teamId": folder.team_id,
                    "workspace": folder.workspace,
                }
                read(entry.get("folders"), nested)
                read(entry.get("children"), nested)

        for owner in owners:
            if not isinstance(owner, dict):
                continue
            inherited: JsonObject = {"workspace": workspace}
            if owner.get("type") == "team":
                inherited["teamId"] = owner.get("id")
            read(owner.get("folders"), inherited)

        return list(found.values())

    def _get_client(self, access_token: str | None = None) -> Datawrapper:
        """Get or create a Datawrapper client for a request about this folder.

        The client is kept between calls, unless a call passes another token.

        Args:
            access_token: Optional Datawrapper API access token. If not provided,
                the folder's own token is used, or else the
                DATAWRAPPER_ACCESS_TOKEN environment variable.

        Returns:
            The client.

        Raises:
            ValueError: If the folder was deleted, or there is no access token.

        Examples:
            >>> client = Folder(folder_id=1)._get_client("my-token")
        """
        if self._deleted:
            raise ValueError(f"Folder {self.folder_id} has been deleted.")
        if self._client is None or (
            access_token is not None and access_token != self._client._access_token
        ):
            self._client = _connect(access_token)
        return self._client

    def _note(self, response: object) -> None:
        """Take over what an answer from Datawrapper says about this folder.

        Args:
            response: The answer. It is ignored unless it describes this folder,
                and only the keys it has are used.

        Returns:
            None

        Examples:
            >>> folder = Folder(folder_id=1, name="Old")
            >>> folder._note({"id": 1, "name": "New"})
            >>> folder.name
            'New'
        """
        if not isinstance(response, dict) or response.get("id") != self.folder_id:
            return
        read = type(self).from_api(response)
        fields = {
            "name": "name",
            "parentId": "parent_id",
            "teamId": "team_id",
            "userId": "user_id",
            "workspace": "workspace",
        }
        # The fields are read-only to users, so they are written directly.
        self.__dict__.update(
            {
                field: getattr(read, field)
                for key, field in fields.items()
                if key in response and (field != "name" or read.name)
            }
        )

    def rename(self, name: str, access_token: str | None = None) -> Self:
        """Give the folder a new name.

        Args:
            name: The new name.
            access_token: Optional Datawrapper API access token. If not provided,
                the folder's own token is used.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If the folder was deleted or there is no access token.
            FailedRequestError: If the API request fails.

        Examples:
            >>> Folder.get(123).rename("Elections 2028")  # doctest: +SKIP
        """
        client = self._get_client(access_token)
        response: object = None
        # The request may work and still be answered with nothing or not JSON.
        with contextlib.suppress(requests.JSONDecodeError):
            response = client.patch(
                f"{client._FOLDERS_URL}/{self.folder_id}", data={"name": name}
            )
        self.__dict__["name"] = name
        self._note(response)
        return self

    def _destination(
        self,
        client: Datawrapper,
        parent_id: int | None,
        team_id: str | None,
        workspace: str | None,
    ) -> JsonObject:
        """Describe where a move or a copy should go.

        Datawrapper reads an empty team as your private archive. So when no team
        is given, the folder is read first and its present team is named.

        Args:
            client: The client to read the folder with.
            parent_id: The folder to go into, or ``None`` for the top level.
            team_id: The team to go to, or ``None`` to stay with the present one.
            workspace: The workspace to go to. ``None`` keeps the present one
                when the team does not change.

        Returns:
            The ``destination`` part of the request.

        Raises:
            ValueError: If the folder cannot be read.
            FailedRequestError: If the API request fails.

        Examples:
            >>> folder = Folder(folder_id=1)
            >>> folder._destination(_connect("t"), 2, "news", None)
            {'folderId': 2, 'teamId': 'news'}
        """
        if team_id is None:
            self._note(_read_folder(client, self.folder_id))
            team_id = self.team_id
        if workspace is None and team_id == self.team_id:
            workspace = self.workspace
        destination: JsonObject = {"folderId": parent_id, "teamId": team_id}
        if workspace is not None:
            destination["workspace"] = workspace
        return destination

    def move(
        self,
        parent_id: int | None,
        *,
        team_id: str | None = None,
        workspace: str | None = None,
        access_token: str | None = None,
    ) -> Self:
        """Move the folder into another folder, or to another team or workspace.

        Args:
            parent_id: The folder to move into. ``None`` means the top level.
            team_id: The ID of the team that should own the folder. Without one
                it stays where it is now, with its team or private to you. Give
                it when ``parent_id`` belongs to another team. This cannot move
                a team's folder to your private archive.
            workspace: The short name of the workspace to move it to.
            access_token: Optional Datawrapper API access token. If not provided,
                the folder's own token is used.

        Returns:
            Self, to enable method chaining.

        Raises:
            ValueError: If the folder was deleted or there is no access token.
            FailedRequestError: If the API request fails.

        Examples:
            >>> Folder.get(123).move(456)  # doctest: +SKIP
            >>> Folder.get(123).move(None, team_id="graphics")  # doctest: +SKIP
        """
        client = self._get_client(access_token)
        destination = self._destination(client, parent_id, team_id, workspace)
        # The request may work and still be answered with nothing or not JSON.
        with contextlib.suppress(requests.JSONDecodeError):
            client.patch(
                f"{client._FOLDERS_URL}/move",
                data={"destination": destination, "folders": [self.folder_id]},
            )
        place = SettingsReader(destination)
        new_team = place.get_str("teamId")
        changes: dict[str, object] = {"parent_id": parent_id, "team_id": new_team}
        if new_team != self.team_id:
            # Not known until the folder is read again.
            changes["user_id"] = None
            changes["workspace"] = place.get_str("workspace")
        elif "workspace" in destination:
            changes["workspace"] = place.get_str("workspace")
        self.__dict__.update(changes)
        return self

    # Replaces pydantic's deprecated copy(), which model_copy() took over from.
    def copy(  # ty: ignore[incompatible-method-override]
        self,
        parent_id: int | None,
        *,
        team_id: str | None = None,
        workspace: str | None = None,
        access_token: str | None = None,
    ) -> None:
        """Copy the folder, with its charts, into another folder, team or workspace.

        Datawrapper does not say which folder it made, so nothing is returned.
        Find the copy with :meth:`list_all`. This folder is not changed.

        Args:
            parent_id: The folder to copy into. ``None`` means the top level.
            team_id: The ID of the team that should own the copy. Without one it
                goes where this folder is now, to its team or your private
                archive.
            workspace: The short name of the workspace to copy it to.
            access_token: Optional Datawrapper API access token. If not provided,
                the folder's own token is used.

        Returns:
            None

        Raises:
            ValueError: If the folder was deleted or there is no access token.
            FailedRequestError: If the API request fails.

        Examples:
            >>> Folder.get(123).copy(456)  # doctest: +SKIP
        """
        client = self._get_client(access_token)
        destination = self._destination(client, parent_id, team_id, workspace)
        # The request may work and still be answered with nothing or not JSON.
        with contextlib.suppress(requests.JSONDecodeError):
            client.post(
                f"{client._FOLDERS_URL}/copy",
                data={"destination": destination, "folders": [self.folder_id]},
                extra_headers=_JSON_HEADERS,
            )

    def delete(
        self, access_token: str | None = None, *, include_contents: bool = False
    ) -> bool:
        """Delete the folder.

        The folder is read first, and it is deleted only if it holds nothing.
        With ``include_contents=True`` the folders inside are deleted too, and
        the charts are kept but move to the top level. Datawrapper's API
        specification does not promise this. It is what a test on a private
        folder showed in December 2026. A team's folder was not tried.

        Args:
            access_token: Optional Datawrapper API access token. If not provided,
                the folder's own token is used.
            include_contents: Delete the folder even if it has charts or folders
                in it.

        Returns:
            ``True`` if the folder was deleted. Its methods cannot be used after.

        Raises:
            ValueError: If the folder holds charts or folders, or Datawrapper does
                not say whether it does, and ``include_contents`` is not
                ``True``. Also if the folder was already deleted or there is no
                access token.
            FailedRequestError: If the API request fails.

        Examples:
            >>> Folder.get(123).delete()  # doctest: +SKIP
            >>> Folder.get(456).delete(include_contents=True)  # doctest: +SKIP
        """
        client = self._get_client(access_token)
        if include_contents is not True:
            contents = _read_folder(client, self.folder_id)
            charts, folders = contents.get("charts"), contents.get("children")
            if not isinstance(charts, list) or not isinstance(folders, list):
                problem = "Datawrapper did not say whether it is empty"
            elif charts or folders:
                problem = (
                    f"it is not empty (charts: {len(charts)}, folders: {len(folders)})"
                )
            else:
                problem = ""
            if problem:
                raise ValueError(
                    f"Folder {self.folder_id} was not deleted: {problem}. Move "
                    "the contents elsewhere first, or pass include_contents=True to "
                    "delete the folders inside and move the charts to the top level."
                )
        deleted = client.delete(f"{client._FOLDERS_URL}/{self.folder_id}")
        if deleted:
            self._deleted = True
        return deleted

    def charts(
        self,
        search: str | None = None,
        *,
        author_id: int | Literal["me"] | None = None,
        published: bool | None = None,
        order_by: ChartOrderField | str = "createdAt",
        order: Literal["ASC", "DESC"] = "DESC",
        limit: int | None = 100,
        access_token: str | None = None,
    ) -> list[ChartInfo]:
        """Search the charts in this folder, newest first.

        This is :func:`~datawrapper.find_charts` for one folder.

        Args:
            search: Text to look for. See :func:`~datawrapper.find_charts`.
            author_id: Only charts made by this user, or ``"me"`` for your own.
            published: ``True`` for only published charts, ``False`` for only
                unpublished ones, ``None`` for both.
            order_by: The field to sort by.
            order: ``"DESC"`` for descending, ``"ASC"`` for ascending.
            limit: The most charts to return. ``None`` for every match.
            access_token: Optional Datawrapper API access token. If not provided,
                the folder's own token is used.

        Returns:
            The matching charts.

        Raises:
            ValueError: If the folder was deleted, there is no access token, or
                an argument is not one :func:`~datawrapper.find_charts` accepts.
            FailedRequestError: If the API request fails.

        Examples:
            >>> Folder.get(123).charts(published=True, limit=None)  # doctest: +SKIP
        """
        client = self._get_client(access_token)
        return find_charts(
            search,
            folder_id=self.folder_id,
            author_id=author_id,
            published=published,
            order_by=order_by,
            order=order,
            limit=limit,
            access_token=client._access_token,
        )

    def folders(self, access_token: str | None = None) -> list[Folder]:
        """List the folders directly inside this one.

        Args:
            access_token: Optional Datawrapper API access token. If not provided,
                the folder's own token is used.

        Returns:
            The folders whose parent is this folder.

        Raises:
            ValueError: If the folder was deleted, there is no access token, or
                the answer is not a list of folders.
            FailedRequestError: If the API request fails.

        Examples:
            >>> Folder.get(123).folders()  # doctest: +SKIP
        """
        client = self._get_client(access_token)
        # One request for all folders gives names, which a single folder's
        # list of subfolders may not.
        every = type(self).list_all(
            workspace=self.workspace, access_token=client._access_token
        )
        return [folder for folder in every if folder.parent_id == self.folder_id]
