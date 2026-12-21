import contextlib
from pathlib import Path

from ._common import ToolError

TABULAR = {".csv", ".tsv", ".parquet", ".json", ".jsonl", ".xlsx", ".xls", ".feather"}


def read_data_file(file_path: str, rows: int = 20, describe: bool = True) -> str:
    """Preview a local data file: CSV/TSV/Parquet/JSON/Excel get shape, columns, dtypes, nulls,
    the first `rows` rows and (if describe) summary stats. Other files return their first lines of text."""
    p = Path(file_path).expanduser()
    if not p.is_file():
        raise ToolError(f"No such file: {p}")
    ext = p.suffix.lower()
    if ext not in TABULAR:
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            lines = [next(fh, "") for _ in range(max(rows, 1))]
        return "".join(lines)

    import pandas as pd

    readers = {
        ".csv": lambda: pd.read_csv(p, low_memory=False),
        ".tsv": lambda: pd.read_csv(p, sep="\t", low_memory=False),
        ".parquet": lambda: pd.read_parquet(p),
        ".feather": lambda: pd.read_feather(p),
        ".jsonl": lambda: pd.read_json(p, lines=True),
        ".json": lambda: pd.read_json(p),
    }
    df = readers.get(ext, lambda: pd.read_excel(p))()

    parts = [
        f"File: {p}",
        f"Shape: {df.shape[0]} rows x {df.shape[1]} columns",
        "",
        "Columns (dtype, nulls):",
        *[f"  {c}: {df[c].dtype}, {int(df[c].isna().sum())} null" for c in df.columns],
        "",
        f"First {rows} rows:",
        df.head(rows).to_string(max_colwidth=60),
    ]
    if describe:
        with contextlib.suppress(Exception):
            parts += ["", "Summary:", df.describe(include="all").T.to_string(max_colwidth=40)]
    return "\n".join(parts)
