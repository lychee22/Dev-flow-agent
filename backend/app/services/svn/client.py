"""Thin async wrapper around the `svn` command-line client for repository sync.

SVN has no REST API comparable to GitHub, so DevFlow talks to the local `svn`
binary with ``--xml`` output and parses it with the standard library. Every
call is non-interactive and honours credentials passed by the caller.
"""

from __future__ import annotations

import asyncio
import logging
import shutil
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 60
DIFF_TIMEOUT = 120
MAX_DIFF_BYTES = 2_000_000


class SvnError(RuntimeError):
    """Raised when the `svn` command fails or returns malformed output."""


def svn_available() -> bool:
    return shutil.which("svn") is not None


def parse_svn_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    text = value.strip()
    if not text:
        return None
    # svn emits ISO-8601 with a literal `Z` suffix and possibly microseconds.
    normalized = text.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        try:
            return datetime.strptime(text, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
        except ValueError:
            return None


class SvnClient:
    def __init__(self, url: str, *, username: str | None = None, password: str | None = None) -> None:
        self.url = url
        self.username = username
        self.password = password

    def _base_args(self) -> list[str]:
        args = ["svn", "--non-interactive", "--no-auth-cache"]
        if self.username:
            args.extend(["--username", self.username])
        if self.password:
            args.extend(["--password", self.password])
        return args

    async def _run(self, args: list[str], *, timeout: int = DEFAULT_TIMEOUT) -> str:
        if not svn_available():
            raise SvnError("未找到 svn 可执行文件，无法访问 SVN 仓库。")
        process = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
        except asyncio.TimeoutError as exc:
            process.kill()
            await process.communicate()
            raise SvnError(f"svn 命令超时（{timeout}s）：{' '.join(args)}") from exc

        if process.returncode != 0:
            detail = stderr.decode("utf-8", errors="replace").strip() or stdout.decode("utf-8", errors="replace").strip()
            raise SvnError(f"svn 命令失败：{detail or ' '.join(args)}")
        return stdout.decode("utf-8", errors="replace")

    async def info(self) -> dict[str, Any]:
        """Query a remote SVN URL and return its repository metadata."""
        raw = await self._run([*self._base_args(), "info", "--xml", self.url])
        root = ET.fromstring(raw)
        entry = root.find("entry")
        if entry is None:
            raise SvnError("svn info 返回了无法识别的结构。")
        repository = entry.find("repository")
        url_node = entry.find("url")
        relative_url = entry.find("relative-url")
        commit = entry.find("commit")

        name = self.url.rstrip("/").split("/")[-1] or "svn-repository"
        parent = ""
        if relative_url is not None and relative_url.text:
            # `^/trunk/foo` -> parent path "trunk/foo"; the trunk name is the repo basename.
            clean = relative_url.text.strip("^/")
            parts = [item for item in clean.split("/") if item]
            if parts:
                name = parts[-1]
                parent = "/".join(parts[:-1])

        return {
            "url": url_node.text if url_node is not None and url_node.text else self.url,
            "root": repository.findtext("root") if repository is not None else None,
            "uuid": repository.findtext("uuid") if repository is not None else None,
            "name": name,
            "parent_path": parent,
            "revision": int(entry.attrib.get("revision", 0)) if entry.attrib.get("revision") else None,
            "author": commit.findtext("author") if commit is not None else None,
            "date": parse_svn_datetime(commit.findtext("date") if commit is not None else None),
        }

    async def log(self, *, limit: int | None = None) -> list[dict[str, Any]]:
        """List revision history, newest first, including changed paths."""
        if limit is not None and limit < 1:
            raise ValueError("limit must be positive or None")
        args = [*self._base_args(), "log", "--xml", "--verbose"]
        if limit is not None:
            args.extend(["--limit", str(limit)])
        args.append(self.url)
        raw = await self._run(args, timeout=DIFF_TIMEOUT)
        root = ET.fromstring(raw)
        revisions: list[dict[str, Any]] = []
        for entry in root.findall("logentry"):
            paths_node = entry.find("paths")
            changed_paths: list[dict[str, Any]] = []
            if paths_node is not None:
                for path in paths_node.findall("path"):
                    item: dict[str, Any] = {
                        "action": path.attrib.get("action"),
                        "kind": path.attrib.get("kind"),
                        "path": path.text,
                        "text_mods": path.attrib.get("text-mods") == "true",
                        "prop_mods": path.attrib.get("prop-mods") == "true",
                    }
                    copyfrom_path = path.attrib.get("copyfrom-path")
                    if copyfrom_path:
                        item["copyfrom_path"] = copyfrom_path
                        copyfrom_rev = path.attrib.get("copyfrom-rev")
                        item["copyfrom_rev"] = int(copyfrom_rev) if copyfrom_rev else None
                    changed_paths.append(item)
            revisions.append(
                {
                    "revision": int(entry.attrib.get("revision", 0)) if entry.attrib.get("revision") else None,
                    "author": _text(entry.find("author")),
                    "date": parse_svn_datetime(_text(entry.find("date"))),
                    "message": _text(entry.find("msg")),
                    "changed_paths": changed_paths,
                }
            )
        return revisions

    async def diff(self, revision: int) -> str:
        """Return the unified diff text for a single revision against its parent."""
        raw = await self._run(
            [*self._base_args(), "diff", "-c", str(revision), self.url],
            timeout=DIFF_TIMEOUT,
        )
        return raw[:MAX_DIFF_BYTES]


def _text(node: ET.Element | None) -> str | None:
    if node is None:
        return None
    return node.text