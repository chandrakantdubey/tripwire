import os
from pathlib import Path

DEFAULT_DATA_DIR = "../stl-hackathon-2026-grid-starter"


def data_dir() -> Path:
    path = Path(os.environ.get("STL_DATA_DIR", DEFAULT_DATA_DIR)).expanduser().resolve()
    if not (path / "val" / "series.csv").is_file():
        raise FileNotFoundError(
            f"GRID data not found at {path}. Set STL_DATA_DIR to the data repository."
        )
    return path
