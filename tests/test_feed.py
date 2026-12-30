import orjson
import pytest
import zstandard

from tripwire.etl.feed import iter_events, read_envelopes


def _write(path, envelopes):
    payload = b"\n".join(orjson.dumps(e) for e in envelopes) + b"\n"
    path.write_bytes(zstandard.ZstdCompressor().compress(payload))


@pytest.fixture
def feed(tmp_path):
    path = tmp_path / "feed.jsonl.zst"
    _write(
        path,
        [
            {"occurredAt": "t1", "events": [{"type": "a"}, {"type": "b"}]},
            {"occurredAt": "t2", "events": [{"type": "c"}]},
        ],
    )
    return path


def test_reads_every_envelope(feed):
    assert [e["occurredAt"] for e in read_envelopes(feed)] == ["t1", "t2"]


def test_flattens_events_with_their_envelope(feed):
    assert [(env["occurredAt"], ev["type"]) for env, ev in iter_events(feed)] == [
        ("t1", "a"),
        ("t1", "b"),
        ("t2", "c"),
    ]


def test_lines_spanning_chunk_boundaries(tmp_path):
    path = tmp_path / "big.jsonl.zst"
    envelopes = [{"i": i, "events": [], "pad": "x" * 5000} for i in range(600)]
    _write(path, envelopes)
    assert [e["i"] for e in read_envelopes(path)] == list(range(600))
