"""Kaggle MCP server: lets Claude search, read, download and submit on Kaggle.

Auth uses the official `kaggle` package, so credentials come from
~/.kaggle/access_token, the KAGGLE_API_TOKEN env var, `python -m kaggle auth login`,
or a legacy ~/.kaggle/kaggle.json.

Downloads go to KAGGLE_MCP_DATA_DIR (default: ~/kaggle-data).
"""

from __future__ import annotations

import contextlib
import json
import os
import sys
import zipfile
from pathlib import Path
from typing import Any, Optional

try:  # mcp SDK 2.x
    from mcp.server.mcpserver import MCPServer as _Server
    from mcp.server.mcpserver.exceptions import ToolError
except ImportError:  # mcp SDK 1.x
    from mcp.server.fastmcp import FastMCP as _Server
    from mcp.server.fastmcp.exceptions import ToolError

DATA_DIR = Path(os.environ.get("KAGGLE_MCP_DATA_DIR", Path.home() / "kaggle-data")).expanduser()

mcp = _Server("kaggle")
_api = None


@contextlib.contextmanager
def _quiet_stdout():
    """The kaggle package prints to stdout, which would corrupt the MCP stdio stream."""
    with contextlib.redirect_stdout(sys.stderr):
        yield


def api():
    global _api
    if _api is None:
        with _quiet_stdout():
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


def _pick(obj: Any, fields: list[str]) -> dict:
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


def _json(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def _call(fn, *args, **kwargs):
    with _quiet_stdout():
        try:
            return fn(*args, **kwargs)
        except Exception as e:  # surface Kaggle's reason instead of a bare failure
            resp = getattr(e, "response", None)
            detail = ""
            if resp is not None:
                detail = f" (HTTP {resp.status_code}: {resp.text[:500]})"
                if resp.status_code in (401, 403):
                    detail += (" - for competitions, join it and accept its rules on kaggle.com first;"
                               " otherwise check your Kaggle token.")
            raise ToolError(f"Kaggle API error in {fn.__name__}: {e}{detail}") from e


def _human(n: Optional[int]) -> Optional[str]:
    if n is None:
        return None
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def _unzip_all(folder: Path) -> list[str]:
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


def _list_local(folder: Path, limit: int = 200) -> list[dict]:
    files = []
    for p in sorted(folder.rglob("*")):
        if p.is_file():
            files.append({"path": str(p), "size": _human(p.stat().st_size)})
            if len(files) >= limit:
                break
    return files


# ---------------------------------------------------------------- account


@mcp.tool()
def kaggle_whoami() -> str:
    """Check the Kaggle connection and return the signed-in username."""
    a = api()
    return _json({"username": a.get_config_value("username"), "download_dir": str(DATA_DIR)})


# ---------------------------------------------------------------- datasets


@mcp.tool()
def search_datasets(
    search: str = "",
    sort_by: str = "hottest",
    file_type: str = "",
    user: str = "",
    page: int = 1,
) -> str:
    """Search Kaggle datasets.

    sort_by: hottest | votes | updated | active | published.
    file_type: all | csv | sqlite | json | bigQuery | parquet (empty = any).
    user: only datasets owned by this Kaggle user.
    """
    rows = _call(
        api().dataset_list,
        search=search or None,
        sort_by=sort_by or None,
        file_type=file_type or None,
        user=user or None,
        page=page,
    ) or []
    out = []
    for d in rows:
        if d is None:
            continue
        r = _pick(d, ["ref", "title", "subtitle", "last_updated", "download_count", "vote_count", "usability_rating", "license_name"])
        r["size"] = _human(getattr(d, "total_bytes", None))
        out.append(r)
    return _json(out)


@mcp.tool()
def list_dataset_files(dataset: str, page_size: int = 50) -> str:
    """List the files in a dataset. dataset is 'owner/dataset-slug'."""
    res = _call(api().dataset_list_files, dataset, page_size=page_size)
    files = getattr(res, "files", None) or getattr(res, "dataset_files", None) or []
    out = [{**_pick(f, ["name", "creation_date"]), "size": _human(getattr(f, "total_bytes", None))} for f in files]
    return _json({"dataset": dataset, "files": out, "next_page_token": getattr(res, "next_page_token", None)})


@mcp.tool()
def download_dataset(dataset: str, file_name: str = "", path: str = "", force: bool = False) -> str:
    """Download a dataset (or one file of it) and unzip it.

    dataset: 'owner/dataset-slug'. file_name: a single file inside it (empty = all files).
    path: target folder (default: <download_dir>/datasets/<owner>/<slug>).
    Returns the local file paths, which read_data_file can then open.
    """
    target = Path(path).expanduser() if path else DATA_DIR / "datasets" / dataset.replace("/", os.sep)
    target.mkdir(parents=True, exist_ok=True)
    if file_name:
        _call(api().dataset_download_file, dataset, file_name, path=str(target), force=force, quiet=True)
    else:
        _call(api().dataset_download_files, dataset, path=str(target), force=force, quiet=True, unzip=False)
    _unzip_all(target)
    return _json({"folder": str(target), "files": _list_local(target)})


# ---------------------------------------------------------------- competitions


@mcp.tool()
def search_competitions(
    search: str = "",
    category: str = "",
    sort_by: str = "",
    group: str = "",
    page_size: int = 20,
) -> str:
    """Search Kaggle competitions.

    category: featured | research | recruitment | gettingStarted | masters | playground (empty = all).
    sort_by: grouped | prize | earliestDeadline | latestDeadline | numberOfTeams | recentlyCreated.
    group: general | entered | inClass.
    """
    res = _call(
        api().competitions_list,
        search=search or None,
        category=category or None,
        sort_by=sort_by or None,
        group=group or None,
        page_size=page_size,
    )
    comps = getattr(res, "competitions", None) or []
    fields = ["ref", "title", "category", "deadline", "reward", "team_count", "evaluation_metric", "user_has_entered", "max_daily_submissions"]
    out = []
    for c in comps:
        r = _pick(c, fields)
        # `ref` is a full URL in some versions; give Claude the bare slug too.
        r["slug"] = str(getattr(c, "ref", "")).rstrip("/").split("/")[-1]
        out.append(r)
    return _json(out)


@mcp.tool()
def list_competition_files(competition: str, page_size: int = 50) -> str:
    """List data files of a competition (slug, e.g. 'titanic'). You must have joined it on kaggle.com."""
    res = _call(api().competition_list_files, competition, page_size=page_size)
    files = getattr(res, "files", None) or []
    out = [{**_pick(f, ["name", "creation_date"]), "size": _human(getattr(f, "total_bytes", None))} for f in files]
    return _json({"competition": competition, "files": out, "next_page_token": getattr(res, "next_page_token", None)})


@mcp.tool()
def download_competition(competition: str, file_name: str = "", path: str = "", force: bool = False) -> str:
    """Download competition data (all files, or one) and unzip it.

    You must have accepted the competition rules on kaggle.com first.
    path: target folder (default: <download_dir>/competitions/<slug>).
    """
    target = Path(path).expanduser() if path else DATA_DIR / "competitions" / competition
    target.mkdir(parents=True, exist_ok=True)
    if file_name:
        _call(api().competition_download_file, competition, file_name, path=str(target), force=force, quiet=True)
    else:
        _call(api().competition_download_files, competition, path=str(target), force=force, quiet=True)
    _unzip_all(target)
    return _json({"folder": str(target), "files": _list_local(target)})


@mcp.tool()
def competition_leaderboard(competition: str, top: int = 20) -> str:
    """Show the top of a competition's public leaderboard."""
    rows = _call(api().competition_leaderboard_view, competition, page_size=top) or []
    return _json([_pick(r, ["team_name", "score", "submission_date"]) for r in rows if r is not None])


@mcp.tool()
def list_submissions(competition: str, page_size: int = 20) -> str:
    """List your submissions to a competition, with status and scores."""
    rows = _call(api().competition_submissions, competition, page_size=page_size) or []
    fields = ["ref", "date", "description", "file_name", "status", "public_score", "private_score", "error_description"]
    return _json([_pick(r, fields) for r in rows if r is not None])


@mcp.tool()
def submit_to_competition(competition: str, file_path: str, message: str) -> str:
    """Submit a prediction file to a Kaggle competition. This uses one of your daily submissions.

    competition: slug (e.g. 'titanic'). file_path: local CSV/ZIP to upload. message: submission description.
    Check the file with read_data_file and confirm with the user before calling this.
    """
    p = Path(file_path).expanduser()
    if not p.is_file():
        raise ToolError(f"No such file: {p}")
    res = _call(api().competition_submit, str(p), message, competition, quiet=True)
    msg = getattr(res, "message", None) or str(res)
    return _json({
        "submitted": str(p),
        "competition": competition,
        "result": msg,
        "next": "Call list_submissions to see the score once Kaggle finishes scoring.",
    })


# ---------------------------------------------------------------- local data


@mcp.tool()
def list_downloaded(subfolder: str = "") -> str:
    """List files already downloaded under the Kaggle download folder."""
    folder = DATA_DIR / subfolder if subfolder else DATA_DIR
    if not folder.exists():
        return _json({"folder": str(folder), "files": []})
    return _json({"folder": str(folder), "files": _list_local(folder, limit=500)})


@mcp.tool()
def read_data_file(file_path: str, rows: int = 20, describe: bool = True) -> str:
    """Preview a local data file: CSV/TSV/Parquet/JSON/Excel get shape, columns, dtypes, nulls,
    the first `rows` rows and (if describe) summary stats. Other files return their first lines of text."""
    p = Path(file_path).expanduser()
    if not p.is_file():
        raise ToolError(f"No such file: {p}")
    ext = p.suffix.lower()
    tabular = {".csv", ".tsv", ".parquet", ".json", ".jsonl", ".xlsx", ".xls", ".feather"}
    if ext not in tabular:
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            lines = [next(fh, "") for _ in range(max(rows, 1))]
        return "".join(lines)

    import pandas as pd

    if ext == ".csv":
        df = pd.read_csv(p, low_memory=False)
    elif ext == ".tsv":
        df = pd.read_csv(p, sep="\t", low_memory=False)
    elif ext == ".parquet":
        df = pd.read_parquet(p)
    elif ext == ".feather":
        df = pd.read_feather(p)
    elif ext == ".jsonl":
        df = pd.read_json(p, lines=True)
    elif ext == ".json":
        df = pd.read_json(p)
    else:
        df = pd.read_excel(p)

    parts = [
        f"File: {p}",
        f"Shape: {df.shape[0]} rows x {df.shape[1]} columns",
        "",
        "Columns (dtype, nulls):",
        *[f"  {c}: {df[c].dtype}, {int(df[c].isna().sum())} null" for c in df.columns],
        "",
        f"First {rows} rows:",
        df.head(rows).to_string(max_colwidth=60),
    ]
    if describe:
        with contextlib.suppress(Exception):
            parts += ["", "Summary:", df.describe(include="all").T.to_string(max_colwidth=40)]
    return "\n".join(parts)


if __name__ == "__main__":
    mcp.run()
