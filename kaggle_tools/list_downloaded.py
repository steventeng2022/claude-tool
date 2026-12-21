from ._common import DATA_DIR, list_local, to_json


def list_downloaded(subfolder: str = "") -> str:
    """List files already downloaded under the Kaggle download folder."""
    folder = DATA_DIR / subfolder if subfolder else DATA_DIR
    if not folder.exists():
        return to_json({"folder": str(folder), "files": []})
    return to_json({"folder": str(folder), "files": list_local(folder, limit=500)})
