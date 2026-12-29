#!/usr/bin/env python3
"""Give today's alerts their memory: new or still open, days open, cleared,
snoozed, and the follow-up on fixes made in the last days.

Usage:
  python3 alerts_state.py --alerts alerts.json --today YYYY-MM-DD \
      [--state previous_state.json] [--snoozes snoozes.json] [--fixes fixes.json] \
      [--snooze-days 7] [--wait-days 7] [--max-alerts 15] \
      --output alerts.json --state-out state.json

--alerts    today's alerts document (format in references/alert-page.md). Every
            change carries alert: {"topic", "subject", "severity"}; subject is
            the stable reference of the thing the alert is about (a campaign
            reference, a search term + campaign reference, an ASIN).
--state     the saved state from the last run (the page database document
            state/alerts). Leave it out when the page has no database: alerts
            are then not marked new or open, and the page says so. Pass a file
            holding {} on the very first run with a database.
--snoozes   the saved snooze records (the page database collection snoozes).
--fixes     changes made in the last days with before/after numbers; adds the
            "Fixes made recently" section (format in references/alert-page.md).

What it writes into the document:
  changes[].alert      key, status (new/open), first_seen, days_open, tracked
  alerts_meta          counts, cleared alerts, alerts that could not be
                       checked today (their topic is in not_checked_topics;
                       they stay open in the saved state), snoozed alerts
  sections             snoozed alerts leave their changes blocks; the fixes
                       section is added when --fixes is given
and into --state-out the state to save back for tomorrow.

The script never reads or changes anything in Atom11.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}
STATE_VERSION = 1
TOP_PRIORITY = 3   # the alerts listed first on the page and in the Slack message: the same ones, same order


def alert_key(account: dict[str, Any], topic: str, subject: str) -> str:
    raw = "|".join([str(account.get("display_name", "")), str(account.get("marketplace", "")), topic, subject])
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def parse_date(text: Any, what: str) -> dt.date:
    try:
        return dt.date.fromisoformat(str(text)[:10])
    except ValueError:
        raise SystemExit(f"Not done: {what} must be a date like 2026-11-30, got {text!r}")


def body(raw: Any) -> dict[str, Any]:
    """Accept a database document body, or a tool answer that wraps it in data/doc."""
    for key in ("doc", "data"):
        if isinstance(raw, dict) and isinstance(raw.get(key), dict) and "open" not in raw:
            raw = raw[key]
    return raw if isinstance(raw, dict) else {}


def load_snoozes(raw: Any, today: dt.date) -> dict[str, dict[str, Any]]:
    """key -> record, only snoozes still running today. Accepts {key: record}, a
    list of records, or a tool answer with docs/rows of {id, data}."""
    if isinstance(raw, dict):
        for key in ("docs", "rows", "documents"):
            if isinstance(raw.get(key), list):
                raw = raw[key]
                break
        else:
            raw = [{"id": k, **(v if isinstance(v, dict) else {})} for k, v in raw.items()]
    out: dict[str, dict[str, Any]] = {}
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        rec = {**item, **(item["data"] if isinstance(item.get("data"), dict) else {})}
        key = str(rec.get("id") or rec.get("key") or "").rsplit("/", 1)[-1]
        try:
            until = dt.date.fromisoformat(str(rec.get("until"))[:10])
        except ValueError:
            continue
        if key and until >= today:
            out[key] = {"until": until.isoformat(), "entity": rec.get("entity", ""), "topic": rec.get("topic", "")}
    return out


def fix_rows(fixes: dict[str, Any], today: dt.date, wait_days: int, flat_pct: float) -> list[list[str]]:
    rows = []
    for i, fix in enumerate(fixes.get("fixes") or []):
        for need in ("entity", "what", "changed_on"):
            if not fix.get(need):
                raise SystemExit(f"Not done: fixes[{i}] needs {need}")
        changed = parse_date(fix["changed_on"], f"fixes[{i}].changed_on")
        days = (today - changed).days
        ready = changed + dt.timedelta(days=wait_days)
        before, after = fix.get("metric_before"), fix.get("metric_after")
        if days < wait_days:
            verdict = f"Too early to judge: {max(days, 0)} of {wait_days} days. Look again from {ready.isoformat()}."
            result = "—"
        elif not isinstance(before, (int, float)) or not isinstance(after, (int, float)) or isinstance(before, bool):
            verdict, result = "Not checked: no before and after numbers were read.", "—"
        else:
            result = f"{fix.get('metric', 'Result')}: {fix.get('before_text', before)} → {fix.get('after_text', after)}"
            if after == before or (before != 0 and abs(after - before) / abs(before) * 100 < flat_pct):
                verdict = "About the same."
            else:
                better = (after < before) if fix.get("lower_is_better", True) else (after > before)
                verdict = "Improved." if better else "Got worse. Worth another look."
        rows.append([str(fix["entity"]), str(fix["what"]), str(fix.get("by") or "Not known"),
                     changed.isoformat(), result, verdict])
    return rows


def run(doc: dict[str, Any], *, today: dt.date, state: dict[str, Any] | None, snoozes: dict[str, dict[str, Any]],
        fixes: dict[str, Any] | None, snooze_days: int, wait_days: int, max_alerts: int,
        flat_pct: float = 5.0) -> tuple[dict[str, Any], dict[str, Any]]:
    account = doc.get("account") or {}
    if not account.get("display_name") or not account.get("marketplace"):
        raise SystemExit("Not done: account.display_name and account.marketplace are required")
    tracked = state is not None
    prev_open: dict[str, dict[str, Any]] = dict((state or {}).get("open") or {})
    same_account = not state or not state.get("account") or state["account"] == [account["display_name"], account["marketplace"]]
    if not same_account:
        raise SystemExit("Not done: the saved state belongs to another account "
                         f"({state['account'][0]}, {state['account'][1]}); each account needs its own alerts page")

    not_checked = doc.get("not_checked_topics") or []
    if not isinstance(not_checked, list) or not all(isinstance(t, str) for t in not_checked):
        raise SystemExit("Not done: not_checked_topics must be a list of topic ids (the topics whose reads failed today)")
    not_checked = set(not_checked)

    seen: dict[str, dict[str, Any]] = {}
    fix_targets: dict[tuple[Any, ...], str] = {}
    kept, hidden, snoozed_rows = [], set(), []
    at_stake: dict[int, float] = {}
    for i, change in enumerate(doc.get("changes") or []):
        alert = change.get("alert")
        if not isinstance(alert, dict) or not alert.get("topic") or not alert.get("subject"):
            raise SystemExit(f"Not done: changes[{i}] needs alert.topic and alert.subject")
        if alert.get("severity") not in SEVERITY_RANK:
            raise SystemExit(f"Not done: changes[{i}].alert.severity must be high, medium or low")
        amount = alert.get("amount", 0)
        if isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount < 0:
            raise SystemExit(f"Not done: changes[{i}].alert.amount must be the money at stake, a number of 0 or more")
        key = alert_key(account, str(alert["topic"]), str(alert["subject"]))
        if key in seen:
            raise SystemExit(f"Not done: changes[{i}] repeats the alert of another change "
                             f"(same topic and subject); one alert per thing per topic")
        if str(alert["topic"]) in not_checked:
            raise SystemExit(f"Not done: changes[{i}] is in topic {alert['topic']}, which not_checked_topics says "
                             "was not checked today")
        action = change.get("action") if isinstance(change.get("action"), dict) else {}
        for item in [x for x in ((action.get("payload") or {}).get("items") or []) if isinstance(x, dict)]:
            # Same family, same thing, same text (the text tells two negatives in one ad group apart).
            words = tuple(sorted((k, v) for k, v in item.items() if isinstance(v, str) and k != "entity_id"))
            target = (str(action.get("family_id")), str(item.get("entity_id")), words)
            if item.get("entity_id") is not None:
                if target in fix_targets:
                    raise SystemExit(f"Not done: changes[{i}] and {fix_targets[target]} both offer the same fix on the "
                                     "same thing; keep the button on one and point the other to it (manual_kind info)")
                fix_targets[target] = f"change {change.get('id')}"
        before = prev_open.get(key)
        first_seen = parse_date(before["first_seen"], "state first_seen") if before else today
        seen[key] = {"first_seen": first_seen.isoformat(), "entity": str(change.get("entity", ""))[:200],
                     "topic": str(change.get("category", ""))[:80], "topic_id": str(alert["topic"])}
        if key in snoozes:
            hidden.add(str(change.get("id")))
            snoozed_rows.append({"entity": change.get("entity"), "topic": change.get("category"),
                                 "until": snoozes[key]["until"]})
            continue
        # subject is a reference: it stays out of the page. Only the key goes on.
        change["alert"] = {"key": key, "topic": alert["topic"], "severity": alert["severity"],
                           "status": "open" if before else "new", "first_seen": first_seen.isoformat(),
                           "days_open": (today - first_seen).days + 1, "tracked": tracked}
        at_stake[id(change)] = float(amount)
        kept.append(change)

    # Biggest money first inside each severity, so the max_alerts cut drops the smallest alerts.
    kept.sort(key=lambda c: (SEVERITY_RANK[c["alert"]["severity"]], -at_stake[id(c)],
                             0 if c["alert"]["status"] == "new" else 1))
    dropped = kept[max_alerts:] if max_alerts > 0 else []
    kept = kept[:max_alerts] if max_alerts > 0 else kept
    hidden |= {str(c.get("id")) for c in dropped}

    # An alert that is gone because its topic could not be read today is not
    # cleared: it stays open in the saved state and is listed as not checked.
    resolved, unverified = [], []
    for k, v in prev_open.items():
        if k in seen:
            continue
        row = {"entity": v.get("entity"), "topic": v.get("topic"), "first_seen": v.get("first_seen"),
               "days_open": (today - parse_date(v.get("first_seen"), "state first_seen")).days}
        topic_id = v.get("topic_id")
        if not_checked and (topic_id in not_checked or not topic_id):
            unverified.append(row)
            seen[k] = v
        else:
            resolved.append(row)

    for section in doc.get("sections") or []:
        blocks = []
        for block in section.get("blocks") or []:
            if block.get("type") == "changes":
                block["ids"] = [c for c in block.get("ids") or [] if str(c) not in hidden]
                if not block["ids"]:
                    continue
            blocks.append(block)
        section["blocks"] = blocks

    if fixes is not None:
        rows = fix_rows(fixes, today, wait_days, flat_pct)
        if not fixes.get("sources"):
            raise SystemExit("Not done: fixes.sources is required (the datasets and dates the fixes were read from)")
        if rows:
            blocks = [{"type": "table", "columns": ["What was changed", "Change", "By", "Date", "Since then", "Verdict"],
                       "rows": rows, "caption": f"A change needs about {wait_days} days before its result can be judged."}]
        else:
            blocks = [{"type": "paragraph", "text": fixes.get("empty_text") or
                       "No bid, budget or status changes were recorded in the days checked."}]
        doc.setdefault("sections", []).append({"title": "Fixes made recently", "blocks": blocks,
                                               "sources": list(fixes["sources"])})

    doc["changes"] = kept
    doc["prepared"] = today.isoformat()
    doc["alerts_meta"] = {
        "tracked": tracked, "snooze_days": snooze_days, "wait_days": wait_days, "resolved": resolved if tracked else [],
        "unverified": unverified if tracked else [],
        "top_priority": [str(c.get("id")) for c in kept[:TOP_PRIORITY]],
        "snoozed": snoozed_rows, "not_shown": len(dropped),
        "memory_note": "" if tracked else ("This page has no saved history, so alerts are not marked new or still "
                                           "open and Snooze is not remembered."),
    }
    new_state = {"version": STATE_VERSION, "account": [account["display_name"], account["marketplace"]],
                 "last_run": today.isoformat(), "runs": int((state or {}).get("runs") or 0) + 1, "open": seen}
    return doc, new_state


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--alerts", required=True)
    ap.add_argument("--today", required=True, help="the run date in the account timezone, YYYY-MM-DD")
    ap.add_argument("--state")
    ap.add_argument("--snoozes")
    ap.add_argument("--fixes")
    ap.add_argument("--snooze-days", type=int, default=7)
    ap.add_argument("--wait-days", type=int, default=7)
    ap.add_argument("--max-alerts", type=int, default=15, help="most alerts shown; 0 shows all")
    ap.add_argument("--output", required=True)
    ap.add_argument("--state-out", required=True)
    args = ap.parse_args(argv)

    today = parse_date(args.today, "--today")
    try:
        doc = json.loads(Path(args.alerts).read_text())
        state = body(json.loads(Path(args.state).read_text())) if args.state else None
        snoozes = load_snoozes(json.loads(Path(args.snoozes).read_text()), today) if args.snoozes else {}
        fixes = json.loads(Path(args.fixes).read_text()) if args.fixes else None
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Not done: {exc}", file=sys.stderr)
        return 1
    doc, new_state = run(doc, today=today, state=state, snoozes=snoozes, fixes=fixes, snooze_days=args.snooze_days,
                         wait_days=args.wait_days, max_alerts=args.max_alerts)
    Path(args.output).write_text(json.dumps(doc, ensure_ascii=False, indent=1))
    Path(args.state_out).write_text(json.dumps(new_state, ensure_ascii=False))
    meta = doc["alerts_meta"]
    new = sum(1 for c in doc["changes"] if c["alert"]["status"] == "new")
    print(f"{len(doc['changes'])} alerts shown ({new} new, {len(doc['changes']) - new} still open), "
          f"{len(meta['resolved'])} cleared, {len(meta['unverified'])} not checked today (kept open), {len(meta['snoozed'])} snoozed, {meta['not_shown']} over the limit and not shown. "
          + ("History used." if meta["tracked"] else "No history: not marked new or open."))
    if meta["top_priority"]:
        by_id = {str(c.get("id")): c for c in doc["changes"]}
        print("Top priority before the recent-change check (build_alert_page.py prints the final list for Slack):")
        for n, cid in enumerate(meta["top_priority"], 1):
            print(f"{n}. {by_id[cid].get('entity')}: {by_id[cid].get('why')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
