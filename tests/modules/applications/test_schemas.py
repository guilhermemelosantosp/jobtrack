import pytest
from pydantic import ValidationError

from app.modules.applications.schemas import ApplicationCreate

BASE = {"job_title": "Analista de TI I", "company_name": "Foresea", "area_id": 1, "platform_id": 1}


def test_blank_optional_fields_become_none():
    data = ApplicationCreate(**BASE, job_url="", location="   ", applied_at="", work_mode="")

    assert data.job_url is None
    assert data.location is None
    assert data.applied_at is None
    assert data.work_mode is None


def test_text_is_stripped():
    data = ApplicationCreate(**{**BASE, "job_title": "  Analista de TI I  "})

    assert data.job_title == "Analista de TI I"


def test_invalid_url_is_rejected():
    with pytest.raises(ValidationError):
        ApplicationCreate(**BASE, job_url="gupy vaga 123")


def test_job_title_is_required():
    with pytest.raises(ValidationError):
        ApplicationCreate(**{**BASE, "job_title": "   "})


def test_date_string_is_parsed():
    data = ApplicationCreate(**BASE, applied_at="2026-12-03")

    assert data.applied_at.isoformat() == "2026-12-03"
