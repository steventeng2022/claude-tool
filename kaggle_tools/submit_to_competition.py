from pathlib import Path

from ._common import ToolError, api, call, to_json


def submit_to_competition(competition: str, file_path: str, message: str) -> str:
    """Submit a prediction file to a Kaggle competition. This uses one of your daily submissions.

    competition: slug (e.g. 'titanic'). file_path: local CSV/ZIP to upload. message: submission description.
    Check the file with read_data_file and confirm with the user before calling this.
    """
    p = Path(file_path).expanduser()
    if not p.is_file():
        raise ToolError(f"No such file: {p}")
    res = call(api().competition_submit, str(p), message, competition, quiet=True)
    msg = getattr(res, "message", None) or str(res)
    return to_json({
        "submitted": str(p),
        "competition": competition,
        "result": msg,
        "next": "Call list_submissions to see the score once Kaggle finishes scoring.",
    })
