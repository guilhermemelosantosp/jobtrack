import json
import logging

from app.core.logging import JsonFormatter


def test_json_formatter_outputs_one_valid_json_line():
    record = logging.LogRecord(
        name="app.test",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg="hello %s",
        args=("world",),
        exc_info=None,
    )

    line = JsonFormatter().format(record)
    data = json.loads(line)

    assert "\n" not in line
    assert data["level"] == "WARNING"
    assert data["logger"] == "app.test"
    assert data["message"] == "hello world"
    assert data["ts"].endswith("+00:00")
