"""Run tracker: error classification only (no git, no Slack, no files)."""
import run_tracker as rt


def test_classify_known_errors():
    assert rt.classify("401 Unauthorized") == "auth"
    assert rt.classify("429 Too Many Requests: monthly usage limit exceeded") == "quota"
