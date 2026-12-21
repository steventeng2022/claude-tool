from ._common import api, call, pick, to_json


def list_submissions(competition: str, page_size: int = 20) -> str:
    """List your submissions to a competition, with status and scores."""
    rows = call(api().competition_submissions, competition, page_size=page_size) or []
    fields = ["ref", "date", "description", "file_name", "status", "public_score", "private_score", "error_description"]
    return to_json([pick(r, fields) for r in rows if r is not None])
