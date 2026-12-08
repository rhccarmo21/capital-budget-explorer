import pytest

from capital_budget_explorer.api import (
    json_bytes,
    metadata,
    parse_selection,
)


@pytest.fixture
def payload():
    return {
        "year": 2024,
        "views": {
            "all|total": {},
            "Norte|10": {},
        },
    }


def test_default_selection(payload):
    assert parse_selection("", payload) == "all|total"


def test_explicit_selection(payload):
    assert parse_selection("region=Norte&function=10", payload) == "Norte|10"


@pytest.mark.parametrize(
    "query",
    [
        "region=invalid",
        "function=invalid",
        "region=all&region=all",
        "unknown=1",
        "region=",
        "broken",
    ],
)
def test_invalid_selection(payload, query):
    with pytest.raises(ValueError):
        parse_selection(query, payload)


def test_metadata_excludes_views(payload):
    assert metadata(payload) == {"year": 2024}


def test_json_preserves_unicode():
    assert json_bytes({"name": "São Paulo"}).decode("utf-8") == '{"name":"São Paulo"}'
