from pathlib import Path

from ._common import DATA_DIR, api, call, list_local, to_json, unzip_all


def download_competition(competition: str, file_name: str = "", path: str = "", force: bool = False) -> str:
    """Download competition data (all files, or one) and unzip it.

    You must have accepted the competition rules on kaggle.com first.
    path: target folder (default: <download_dir>/competitions/<slug>).
    """
    target = Path(path).expanduser() if path else DATA_DIR / "competitions" / competition
    target.mkdir(parents=True, exist_ok=True)
    if file_name:
        call(api().competition_download_file, competition, file_name, path=str(target), force=force, quiet=True)
    else:
        call(api().competition_download_files, competition, path=str(target), force=force, quiet=True)
    unzip_all(target)
    return to_json({"folder": str(target), "files": list_local(target)})
