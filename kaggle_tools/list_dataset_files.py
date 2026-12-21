from ._common import api, call, list_files_result


def list_dataset_files(dataset: str, page_size: int = 50) -> str:
    """List the files in a dataset. dataset is 'owner/dataset-slug'."""
    res = call(api().dataset_list_files, dataset, page_size=page_size)
    return list_files_result(res, "dataset", dataset)
