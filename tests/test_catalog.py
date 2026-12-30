from pathlib import Path

import pytest

from tripwire.catalog import UNCLASSIFIED, Catalog


def test_repository_catalog_is_valid():
    catalog = Catalog.load()
    assert len(catalog.agents()) >= 27
    assert catalog.category("cypher", "trapwire") == "placeable"
    assert catalog.category("sova", "recon-bolt") == "recon"


def test_unknown_ability_is_unclassified():
    assert Catalog.load().category("cypher", "no-such-ability") == UNCLASSIFIED
    assert Catalog.load().category("no-agent", "trapwire") == UNCLASSIFIED


def test_rejects_invalid_category(tmp_path):
    path = tmp_path / "a.yaml"
    path.write_text("jett:\n  tailwind:\n    category: teleport\n    source: x\n")
    with pytest.raises(ValueError):
        Catalog.load(path)


def test_rejects_missing_source(tmp_path):
    path = tmp_path / "a.yaml"
    path.write_text("jett:\n  tailwind:\n    category: mobility\n")
    with pytest.raises(ValueError):
        Catalog.load(path)


def test_every_entry_has_a_source():
    text = Path("catalog/abilities.yaml").read_text()
    assert text.count("category:") == text.count("source:") == 110
