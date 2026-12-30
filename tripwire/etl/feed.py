import io
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import orjson
import zstandard


def read_lines(path: Path) -> Iterator[bytes]:
    with open(path, "rb") as raw, zstandard.ZstdDecompressor().stream_reader(raw) as reader:
        for line in io.BufferedReader(reader, buffer_size=1 << 20):
            if line.strip():
                yield line


def read_envelopes(path: Path) -> Iterator[dict[str, Any]]:
    for line in read_lines(path):
        yield orjson.loads(line)


def iter_events(path: Path) -> Iterator[tuple[dict[str, Any], dict[str, Any]]]:
    for envelope in read_envelopes(path):
        for event in envelope["events"]:
            yield envelope, event
