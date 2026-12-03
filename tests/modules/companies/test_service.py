import pytest

from app.modules.companies.service import get_or_create_company, list_companies


def test_get_or_create_creates_company_once(session):
    first = get_or_create_company(session, "Foresea")
    second = get_or_create_company(session, "Foresea")

    assert first.id == second.id
    assert len(list_companies(session)) == 1


def test_get_or_create_is_case_insensitive_and_normalizes_spaces(session):
    original = get_or_create_company(session, "Foresea")

    found = get_or_create_company(session, "  FORESEA  ")

    assert found.id == original.id
    assert found.name == "Foresea"


def test_get_or_create_rejects_blank_name(session):
    with pytest.raises(ValueError):
        get_or_create_company(session, "   ")
