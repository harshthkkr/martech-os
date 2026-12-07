"""Meeting actions: the pure parsers (no Fathom, no Claude)."""
import main as ma

CFG = {
    "agency_name": "Your Agency",
    "default_client": "internal",
    "team": [{"name": "Alex Morgan", "aliases": ["alex"]}],
    "clients": {"acme-analytics": {"domains": ["acme-analytics.example"], "title_keywords": ["acme"]}},
}

SUMMARY = """## Key Takeaways
- Pipeline is healthy.

## Next Steps
- **Alex Morgan:**
  - Draft the Q1 content calendar.
  - Send the ROI model.
- **Jordan:** Share the customer list.
- Book the follow-up call.

## Topics
- Something else.
"""


def test_next_steps_handles_nested_and_inline_owners():
    steps = ma.next_steps({"default_summary": {"markdown_formatted": SUMMARY}})
    assert steps == [
        {"owner": "Alex Morgan", "task": "Draft the Q1 content calendar."},
        {"owner": "Alex Morgan", "task": "Send the ROI model."},
        {"owner": "Jordan", "task": "Share the customer list."},
        {"owner": "Jordan", "task": "Book the follow-up call."},
    ]


def test_next_steps_missing_section():
    assert ma.next_steps({"default_summary": {"markdown_formatted": "## Topics\n- x"}}) == []
    assert ma.next_steps({}) == []


def test_is_ours():
    assert ma.is_ours("Alex Morgan", CFG)
    assert ma.is_ours("alex", CFG)
    assert ma.is_ours("Your Agency", CFG)
    assert not ma.is_ours("Jordan", CFG)


def test_map_client_by_domain_then_title_then_default():
    by_domain = {"calendar_invitees": [{"email_domain": "acme-analytics.example"}], "title": "Weekly sync"}
    by_title = {"calendar_invitees": [{"email_domain": "gmail.com"}], "title": "Acme roadmap review"}
    neither = {"calendar_invitees": [], "title": "Internal planning"}
    assert ma.map_client(by_domain, CFG) == "acme-analytics"
    assert ma.map_client(by_title, CFG) == "acme-analytics"
    assert ma.map_client(neither, CFG) == "internal"


def test_fallback_items_mark_ownership():
    items = ma.fallback_items([{"owner": "Alex Morgan", "task": "x"}, {"owner": "Jordan", "task": "y"}], CFG)
    assert [i["ours"] for i in items] == [True, False]
    assert all(i["source"] == "fathom_next_steps" for i in items)
