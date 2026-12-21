"""Shared helpers for the Kaggle tools: auth, error handling and formatting."""

from __future__ import annotations

import contextlib
import json
import os
import sys
import zipfile
from pathlib import Path
from typing import Any, Optional

try:  # mcp SDK 2.x
    from mcp.server.mcpserver.exceptions import ToolError
except ImportError:  # mcp SDK 1.x
    from mcp.server.fastmcp.exceptions import ToolError

DATA_DIR = Path(os.environ.get("KAGGLE_MCP_DATA_DIR", Path.home() / "kaggle-data")).expanduser()

_api = None


@contextlib.contextmanager
def quiet_stdout():
    """The kaggle package prints to stdout, which would corrupt the MCP stdio stream."""
    with contextlib.redirect_stdout(sys.stderr):
        yield


def api():
    """Return an authenticated KaggleApi, created on first use."""
    global _api
    if _api is None:
        with quiet_stdout():
            from kaggle.api.kaggle_api_extended import KaggleApi

            a = KaggleApi()
            try:
                a.authenticate()
            except (SystemExit, Exception):
                raise ToolError(
                    "Kaggle authentication failed. Create a token at https://www.kaggle.com/settings/api "
                    "and save it to ~/.kaggle/access_token, or run `python -m kaggle auth login`."
                )
        _api = a
    return _api


def call(fn, *args, **kwargs):
    """Call a KaggleApi method, keeping stdout clean and passing Kaggle's error reason to Claude."""
    with quiet_stdout():
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            resp = getattr(e, "response", None)
            detail = ""
            if resp is not None:
                detail = f" (HTTP {resp.status_code}: {resp.text[:500]})"
                if resp.status_code in (401, 403):
                    detail += (" - for competitions, join it and accept its rules on kaggle.com first;"
                               " otherwise check your Kaggle token.")
            raise ToolError(f"Kaggle API error in {fn.__name__}: {e}{detail}") from e


def pick(obj: Any, fields: list[str]) -> dict:
    """Copy the given non-empty attributes of a Kaggle SDK object into a dict."""
    out = {}
    for f in fields:
        v = getattr(obj, f, None)
        if v is None or v == "":
            continue
        if hasattr(v, "isoformat"):
            v = v.isoformat()
        elif hasattr(v, "name") and not isinstance(v, (str, int, float)):
            v = v.name  # enums
        out[f] = v
    return out


def to_json(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def human(n: Optional[int]) -> Optional[str]:
    """Format a byte count as a readable size."""
    if n is None:
        return None
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def unzip_all(folder: Path) -> list[str]:
    """Extract every .zip in folder into it and delete the archives."""
    extracted = []
    for z in list(folder.glob("*.zip")):
        try:
            with zipfile.ZipFile(z) as zf:
                zf.extractall(folder)
                extracted += zf.namelist()
            z.unlink()
        except zipfile.BadZipFile:
            pass
    return extracted


def list_local(folder: Path, limit: int = 200) -> list[dict]:
    """List files under folder with their sizes."""
    files = []
    for p in sorted(folder.rglob("*")):
        if p.is_file():
            files.append({"path": str(p), "size": human(p.stat().st_size)})
            if len(files) >= limit:
                break
    return files


def list_files_result(res, key: str, name: str) -> str:
    """Format a Kaggle file-listing response."""
    files = getattr(res, "files", None) or getattr(res, "dataset_files", None) or []
    out = [{**pick(f, ["name", "creation_date"]), "size": human(getattr(f, "total_bytes", None))} for f in files]
    return to_json({key: name, "files": out, "next_page_token": getattr(res, "next_page_token", None)})
