"""Built-in sample data so the harness runs end to end with no API keys.

Generates a realistic HeyReach + Instantly snapshot relative to `today`, shaped
exactly like the live adapters' output. Deterministic (no randomness), so tests
and screenshots are stable. It deliberately contains problems for the rules to
catch: a campaign running out of leads, a low-acceptance list, an opener that
gets no replies, banned punctuation in copy, an empty custom variable, dedup
flags switched off, and a bouncing email campaign.
"""

from datetime import date, timedelta


def _days(today: date, n: int = 30):
    for i in range(n, -1, -1):
        yield today - timedelta(days=i)


def heyreach(today: date) -> dict:
    by_day = {}
    for i, d in enumerate(_days(today)):
        weekday = d.weekday() < 5 and d != today
        by_day[f"{d.isoformat()}T00:00:00Z"] = {
            "connectionsSent": 11 + i % 3 if weekday else 0,
            "connectionsAccepted": 4 + i % 2 if weekday else 1,
            "messagesSent": 6 if weekday else 0,
            "totalMessageStarted": 4 if weekday else 0,
            "totalMessageReplies": 1 if i % 2 == 0 else 0,
            "autoTaggedInterested": 1 if i % 4 == 0 else 0,
        }
    y = (today - timedelta(days=1)).isoformat() + "T00:00:00Z"
    by_day[y]["totalMessageReplies"] = 2

    def camp(id_, name, pending, in_progress, finished, inv, acc, started, rep, interested,
             messages, dedup=True, missing_fallback=False, gaps=None):
        return {
            "id": id_, "name": name, "status": "IN_PROGRESS", "list_id": id_ * 10,
            "started_at": (today - timedelta(days=28)).isoformat() + "T00:00:00Z",
            "progressStats": {"totalUsers": pending + in_progress + finished,
                              "totalUsersPending": pending, "totalUsersInProgress": in_progress,
                              "totalUsersFinished": finished},
            "stats_lifetime": {"connectionsSent": inv, "connectionsAccepted": acc, "messagesSent": started,
                               "totalMessageStarted": started, "totalMessageReplies": rep,
                               "autoTaggedInterested": interested},
            "messages": messages,
            "messages_missing_fallback": missing_fallback,
            "custom_var_gaps": gaps,
            "dedup_flags": {k: dedup for k in ("excludeInOtherCampaigns", "excludeHasOtherAccConversations",
                                               "excludeFromLeadBlacklist", "excludeFromCompanyBlacklist")},
        }

    campaigns = [
        camp(101, "Founders - Series A SaaS", 42, 18, 60, 160, 62, 58, 15, 5,
             ["Hi {FIRST_NAME}, saw {COMPANY_NAME} just opened a second sales pod. How are you "
              "keeping reporting consistent across both?"]),
        camp(102, "Heads of Product - Fintech", 4, 22, 70, 120, 26, 24, 5, 1,
             ["Hi {FIRST_NAME}, quick one on how your team tracks feature adoption after launch."]),
        camp(103, "VP Data - Mid-market", 30, 25, 20, 90, 38, 35, 3, 0,
             ["Hi {FIRST_NAME}, loved your post on {RECENT_POST} — curious how you handle "
              "event naming across teams?"],
             dedup=False,
             gaps={"RECENT_POST": {"leads_total": 40, "missing": 3,
                                   "missing_names": ["Dana Reyes", "Omar Haddad", "Lena Fischer"]}}),
        {"id": 104, "name": "Backup - Agencies", "status": "DRAFT", "list_id": None, "started_at": None,
         "progressStats": {"totalUsers": 0, "totalUsersPending": 0, "totalUsersInProgress": 0,
                           "totalUsersFinished": 0},
         "stats_lifetime": None, "messages": [], "messages_missing_fallback": False,
         "custom_var_gaps": None, "dedup_flags": {}},
    ]
    return {"ok": True, "error": None, "senders": ["Alex Morgan"], "campaigns": campaigns, "by_day": by_day}


def instantly(today: date) -> dict:
    daily = {}
    for i, d in enumerate(_days(today)):
        weekday = d.weekday() < 5 and d != today
        daily[d.isoformat()] = {
            "sent": 58 + (i % 5) * 3 if weekday else 0,
            "replies": 1 if weekday and i % 3 == 0 else 0,
            "opened": 0, "clicks": 0,
        }
    daily[(today - timedelta(days=1)).isoformat()]["replies"] = 1

    def camp(id_, name, status, leads, contacted, sent, replies, bounced, steps):
        return {"id": id_, "name": name, "status": status,
                "analytics": {"leads_count": leads, "contacted_count": contacted, "emails_sent_count": sent,
                              "reply_count": replies, "bounced_count": bounced, "unsubscribed_count": 2,
                              "completed_count": 0, "open_count": 0},
                "steps": steps}

    campaigns = [
        camp("c-ops", "Ops leaders - ROI calculator", 1, 400, 310, 820, 9, 6, [
            {"subject": "{{companyName}} reporting", "body": "Hi {{firstName}}, built a quick ROI model for "
             "teams your size. Want me to send it over?"}]),
        camp("c-revops", "RevOps - Teardown offer", 1, 250, 240, 610, 1, 22, [
            {"subject": "quick teardown", "body": "Hi {{firstName}} — we tore down your signup flow "
             "and found 3 leaks. Worth a look?"}]),
        camp("c-webinar", "Webinar follow-up (finished)", 3, 120, 120, 300, 4, 2, []),
    ]
    return {"ok": True, "error": None, "campaigns": campaigns, "daily": daily}
