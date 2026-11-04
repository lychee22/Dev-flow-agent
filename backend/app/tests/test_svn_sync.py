import asyncio

import pytest

from app.api.routes.repos import _svn_repo_identity
from app.services.svn.client import SvnClient, parse_svn_datetime


def test_parse_svn_datetime_handles_z_suffix() -> None:
    parsed = parse_svn_datetime("2024-01-05T12:34:56.789012Z")

    assert parsed is not None
    assert parsed.year == 2024
    assert parsed.month == 1
    assert parsed.day == 5
    assert parsed.microsecond == 789012


def test_parse_svn_datetime_returns_none_for_invalid_input() -> None:
    assert parse_svn_datetime(None) is None
    assert parse_svn_datetime("") is None
    assert parse_svn_datetime("not-a-date") is None


@pytest.mark.parametrize(
    ("url", "owner", "name"),
    [
        ("https://svn.example.com/repos/myproject/trunk", "svn.example.com/repos/myproject", "myproject"),
        ("svn://host/repo/trunk", "host/repo", "repo"),
        ("https://svn.example.com/solo", "svn.example.com", "solo"),
        ("https://svn.example.com/repos/app/branches/feature", "svn.example.com/repos/app/branches", "feature"),
    ],
)
def test_svn_repo_identity(url: str, owner: str, name: str) -> None:
    assert _svn_repo_identity(url) == (owner, name)


def test_svn_log_parses_revision_and_changed_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<log>
  <logentry revision="7">
    <author>alice</author>
    <date>2024-01-05T12:34:56.789012Z</date>
    <paths>
      <path text-mods="true" prop-mods="false" kind="file" action="M">/trunk/foo.py</path>
      <path kind="dir" action="A" copyfrom-path="/trunk/lib" copyfrom-rev="3">/trunk/lib2</path>
    </paths>
    <msg>commit message</msg>
  </logentry>
</log>"""

    async def fake_run(self: SvnClient, args: list[str], *, timeout: int = 60) -> str:
        return xml

    monkeypatch.setattr(SvnClient, "_run", fake_run)
    client = SvnClient("https://svn.example.com/repos/myproject/trunk")
    revisions = asyncio.run(client.log(limit=10))

    assert len(revisions) == 1
    item = revisions[0]
    assert item["revision"] == 7
    assert item["author"] == "alice"
    assert item["message"] == "commit message"
    assert item["changed_paths"][0]["action"] == "M"
    assert item["changed_paths"][0]["path"] == "/trunk/foo.py"
    assert item["changed_paths"][1]["action"] == "A"
    assert item["changed_paths"][1]["copyfrom_path"] == "/trunk/lib"
    assert item["changed_paths"][1]["copyfrom_rev"] == 3