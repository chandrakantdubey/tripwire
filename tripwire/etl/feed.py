from collections.abc import Iterator
from pathlib import Path
from typing import Any

import orjson
import zstandard


def read_envelopes(path: Path) -> Iterator[dict[str, Any]]:
    with open(path, "rb") as raw, zstandard.ZstdDecompressor().stream_reader(raw) as reader:
        buffer = b""
        while chunk := reader.read(1 << 20):
            buffer += chunk
            *lines, buffer = buffer.split(b"\n")
            for line in lines:
                if line:
                    yield orjson.loads(line)
        if buffer.strip():
            yield orjson.loads(buffer)


def iter_events(path: Path) -> Iterator[tuple[dict[str, Any], dict[str, Any]]]:
    for envelope in read_envelopes(path):
        for event in envelope["events"]:
            yield envelope, event
