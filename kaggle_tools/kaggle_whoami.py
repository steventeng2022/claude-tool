from ._common import DATA_DIR, api, to_json


def kaggle_whoami() -> str:
    """Check the Kaggle connection and return the signed-in username."""
    a = api()
    return to_json({"username": a.get_config_value("username"), "download_dir": str(DATA_DIR)})
