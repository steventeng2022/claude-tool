"""One file per Kaggle tool. To add a tool: create a module with a function of the
same name, then add it to TOOLS below."""

from .competition_leaderboard import competition_leaderboard
from .download_competition import download_competition
from .download_dataset import download_dataset
from .kaggle_whoami import kaggle_whoami
from .list_competition_files import list_competition_files
from .list_dataset_files import list_dataset_files
from .list_downloaded import list_downloaded
from .list_submissions import list_submissions
from .read_data_file import read_data_file
from .search_competitions import search_competitions
from .search_datasets import search_datasets
from .submit_to_competition import submit_to_competition

TOOLS = [
    kaggle_whoami,
    search_datasets,
    list_dataset_files,
    download_dataset,
    search_competitions,
    list_competition_files,
    download_competition,
    competition_leaderboard,
    list_submissions,
    submit_to_competition,
    list_downloaded,
    read_data_file,
]
