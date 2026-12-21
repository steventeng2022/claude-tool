from ._common import api, call, list_files_result


def list_competition_files(competition: str, page_size: int = 50) -> str:
    """List data files of a competition (slug, e.g. 'titanic'). You must have joined it on kaggle.com."""
    res = call(api().competition_list_files, competition, page_size=page_size)
    return list_files_result(res, "competition", competition)
