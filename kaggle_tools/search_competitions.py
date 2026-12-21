from ._common import api, call, pick, to_json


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
    res = call(
        api().competitions_list,
        search=search or None,
        category=category or None,
        sort_by=sort_by or None,
        group=group or None,
        page_size=page_size,
    )
    comps = getattr(res, "competitions", None) or []
    fields = ["ref", "title", "category", "deadline", "reward", "team_count", "evaluation_metric",
              "user_has_entered", "max_daily_submissions"]
    out = []
    for c in comps:
        r = pick(c, fields)
        # `ref` is a full URL in some versions; give Claude the bare slug too.
        r["slug"] = str(getattr(c, "ref", "")).rstrip("/").split("/")[-1]
        out.append(r)
    return to_json(out)
