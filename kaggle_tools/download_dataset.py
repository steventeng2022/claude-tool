import os
from pathlib import Path

from ._common import DATA_DIR, api, call, list_local, to_json, unzip_all


def download_dataset(dataset: str, file_name: str = "", path: str = "", force: bool = False) -> str:
    """Download a dataset (or one file of it) and unzip it.

    dataset: 'owner/dataset-slug'. file_name: a single file inside it (empty = all files).
    path: target folder (default: <download_dir>/datasets/<owner>/<slug>).
    Returns the local file paths, which read_data_file can then open.
    """
    target = Path(path).expanduser() if path else DATA_DIR / "datasets" / dataset.replace("/", os.sep)
    target.mkdir(parents=True, exist_ok=True)
    if file_name:
        call(api().dataset_download_file, dataset, file_name, path=str(target), force=force, quiet=True)
    else:
        call(api().dataset_download_files, dataset, path=str(target), force=force, quiet=True, unzip=False)
    unzip_all(target)
    return to_json({"folder": str(target), "files": list_local(target)})
