import pytest

from tripwire.config import data_dir
from tripwire.etl.series_index import read_series, team_series

HEADER = "series_id,event,stage,scheduled_start,teams,file,ability_supplement\n"


@pytest.fixture
def root(tmp_path):
    (tmp_path / "val").mkdir()
    (tmp_path / "val" / "series.csv").write_text(
        HEADER
        + "1,Event A,Playoffs,2025-01-01T00:00:00Z,Cloud9 vs LOUD,val/events_1_grid.jsonl.zst,"
        "val-ability-supplements/1.jsonl.zst\n"
        + "2,Event B,Swiss,2025-01-02T00:00:00Z,Cloud9 GC vs MIBR,val/events_2_grid.jsonl.zst,\n"
        + "3,Event A,Swiss,2025-01-03T00:00:00Z,LOUD vs MIBR,val/events_3_grid.jsonl.zst,\n"
    )
    return tmp_path


def test_reads_all_rows(root):
    series = list(read_series(root))
    assert [s.series_id for s in series] == ["1", "2", "3"]
    assert series[0].teams == ("Cloud9", "LOUD")
    assert series[0].supplement == root / "val-ability-supplements/1.jsonl.zst"
    assert series[1].supplement is None


def test_team_filter_matches_exact_team_name(root):
    assert [s.series_id for s in team_series("Cloud9", root)] == ["1"]
    assert [s.series_id for s in team_series("Cloud9 GC", root)] == ["2"]


def test_missing_data_dir_raises(monkeypatch, tmp_path):
    monkeypatch.setenv("STL_DATA_DIR", str(tmp_path))
    with pytest.raises(FileNotFoundError):
        data_dir()


@pytest.mark.data
def test_real_data_lists_cloud9_series():
    assert len(team_series("Cloud9")) == 19
    assert len(team_series("Cloud9 GC")) == 9
