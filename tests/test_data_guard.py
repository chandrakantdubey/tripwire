import subprocess
import sys
from pathlib import Path

from scripts.data_guard import find_violations

ROOT = Path(__file__).resolve().parent.parent


def test_flags_data_extensions_and_data_repo_paths():
    paths = [
        "val/events_1_grid.jsonl.zst",
        "dump.parquet",
        "cache/tripwire.duckdb",
        "stl-hackathon-2026-grid-starter/meta/games.csv",
    ]
    assert find_violations(paths) == paths


def test_allows_source_files():
    assert find_violations(["tripwire/config.py", "README.md", "docs/data-notes.md"]) == []


def test_staged_zst_is_rejected(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    (tmp_path / "feed.jsonl.zst").write_bytes(b"x")
    git("add", "-f", "feed.jsonl.zst")
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "data_guard.py")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "feed.jsonl.zst" in result.stderr
