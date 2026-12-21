from ._common import api, call, human, pick, to_json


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
    rows = call(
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
        r = pick(d, ["ref", "title", "subtitle", "last_updated", "download_count", "vote_count", "usability_rating", "license_name"])
        r["size"] = human(getattr(d, "total_bytes", None))
        out.append(r)
    return to_json(out)
