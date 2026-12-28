import logging
import sys

from odysseus.logging_setup import AUDIT_LOGGER_NAME, audit, configure_logging


def test_reconfiguring_closes_the_previous_audit_log_file(tmp_path):
    first, second = tmp_path / "first.log", tmp_path / "second.log"
    configure_logging(audit_log_path=first)
    stream = logging.getLogger(AUDIT_LOGGER_NAME).handlers[0].stream
    audit("before")

    configure_logging(audit_log_path=second)
    audit("after")

    assert stream.closed
    assert "before" in first.read_text(encoding="utf-8")
    assert "after" not in first.read_text(encoding="utf-8")
    assert "after" in second.read_text(encoding="utf-8")


def test_reconfiguring_leaves_stderr_open(tmp_path):
    configure_logging()
    configure_logging(audit_log_path=tmp_path / "audit.log")

    assert not sys.stderr.closed
