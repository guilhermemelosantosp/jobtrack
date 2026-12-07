from datetime import UTC, datetime

from app.core.clock import to_local


def test_to_local_converts_utc_to_sao_paulo():
    stored = datetime(2026, 12, 7, 21, 41, tzinfo=UTC)

    local = to_local(stored)

    assert (local.hour, local.minute) == (18, 41)


def test_to_local_treats_naive_values_as_utc():
    naive = datetime(2026, 12, 8, 1, 30)

    local = to_local(naive)

    assert local.date().isoformat() == "2026-12-07"
    assert local.hour == 22
