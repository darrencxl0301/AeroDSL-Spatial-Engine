import pytest

from core.date_utils import normalize_date
from core.generator import generate_availability
from core.parser import parse_availability
from core.resolver import SymbolResolver


@pytest.fixture(scope="module")
def resolver():
    return SymbolResolver()


# ---------- parser ----------

def test_parse_availability_segments_fixed_width_command():
    assert parse_availability("AN12DECKULSIN") == {
        "intent": "availability",
        "date": "12DEC",
        "origin": "KUL",
        "destination": "SIN",
    }


def test_parse_rejects_unsupported_intent():
    assert parse_availability("SS12DECKULSIN") is None
    assert parse_availability("") is None


def test_generate_then_parse_round_trip():
    command = generate_availability("03JAN", "SIN", "KUL")
    assert command == "AN03JANSINKUL"
    parsed = parse_availability(command)
    assert (parsed["date"], parsed["origin"], parsed["destination"]) == ("03JAN", "SIN", "KUL")


# ---------- date normalisation ----------

@pytest.mark.parametrize(
    "raw",
    ["2026-12-12", "12-12-2026", "12/12/2026", "12 Dec 2026", "12 December 2026"],
)
def test_normalize_date_accepts_common_formats(raw):
    assert normalize_date(raw) == "12DEC"


def test_normalize_date_without_year_uses_current_year():
    assert normalize_date("5 Mar") == "05MAR"


def test_normalize_date_rejects_garbage():
    with pytest.raises(ValueError):
        normalize_date("not a date")


# ---------- airport resolver ----------

def test_resolve_iata_is_case_insensitive_and_returns_timezone(resolver):
    airport = resolver.resolve_iata("kul")
    assert airport["iata"] == "KUL"
    assert airport["tz"] == "Asia/Kuala_Lumpur"


def test_resolve_iata_unknown_code_returns_none(resolver):
    assert resolver.resolve_iata("ZZZ") is None


def test_resolve_airport_by_name_matches_city_or_airport_name(resolver):
    assert resolver.resolve_airport_by_name("kuala lumpur")["iata"] == "KUL"
    assert resolver.resolve_airport_by_name("changi")["iata"] == "SIN"
    assert resolver.resolve_airport_by_name("no such place xyz") is None


def test_search_airports_respects_limit_and_fields(resolver):
    results = resolver.search_airports("a", limit=3)
    assert len(results) == 3
    assert set(results[0]) == {"iata", "name", "city", "country"}
