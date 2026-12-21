from ._common import api, call, pick, to_json


def competition_leaderboard(competition: str, top: int = 20) -> str:
    """Show the top of a competition's public leaderboard."""
    rows = call(api().competition_leaderboard_view, competition, page_size=top) or []
    return to_json([pick(r, ["team_name", "score", "submission_date"]) for r in rows if r is not None])
