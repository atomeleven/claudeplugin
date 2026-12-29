#!/usr/bin/env python3
"""The alert settings: show the setup card, and check a saved profile.

Usage:
  python3 alerts_profile.py --questions STEP [--suggest suggestions.json] [--topics budget,acos]
      Print the clickable setup questions for one step, as JSON rounds of at
      most 4 questions with 2-4 options each (the shape of AskUserQuestion and
      of claude.ai's multiple-choice question tool). The tool adds its own
      "Other" box for typing an answer. STEP is one of: topics, goal, limits,
      delivery, schedule. topics is one question: Whole account, or any of
      three packs. limits asks only about the chosen topics; --topics takes
      topic ids, pack ids (whole_account, budget_spend, performance,
      stock_delivery) or the clicked labels.

  python3 alerts_profile.py --card [--suggest suggestions.json]
      Fallback when the session has no clickable question tool.
      Print the numbered setup card: every topic (ticked or not by default) and
      every limit with its suggested value. --suggest replaces the general
      suggestions with values worked out for this account
      ({"acos_min_spend": {"value": 40, "why": "1% of last week's ad spend"}}).
      Limits are listed for the ticked topics only; --topics budget,acos,pacing
      prints the card again with other topics ticked.

  python3 alerts_profile.py --profile alert-profile.json [--output checked.json]
      Check a profile before the first run and before every scheduled run. It
      refuses a profile with no goal target, an unknown topic, or a switched-on
      topic with a limit left out. Limits are filled with the suggested value
      only when the profile says "rest_as_suggested": true (the user agreed),
      and the filled ones are listed.

Nothing here is a hidden default: a value is used only when the user gave it
or accepted the suggestion shown on the card.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# topic id -> (name on the card, on by default, [(limit id, question, suggested value, unit)])
TOPICS: dict[str, tuple[str, bool, list[tuple[str, str, Any, str]]]] = {
    "budget": ("Campaigns that ran out of budget", True, [
        ("budget_days_out", "Alert when a campaign ran out of budget on at least this many of the last 7 days", 2, "days"),
        ("budget_before_hour", "Count a day only when the budget ran out before this hour (24-hour clock, account time)", 20, "hour"),
        ("budget_min_spend", "Ignore campaigns that spent less than this in the last 7 days", None, "money"),
        ("budget_raise_pct", "Budget increase to suggest when the campaign is inside its target", 20, "%"),
    ]),
    "spend_sales": ("Sudden jumps or drops in ad spend and ad sales", True, [
        ("move_pct", "Alert when yesterday moved by at least this much against the same weekday average", 30, "%"),
        ("move_min_spend", "Ignore campaigns that spent less than this yesterday", None, "money"),
    ]),
    "acos": ("Campaigns over their target", True, [
        ("acos_over_pct", "Alert when the last 7 days are over target by at least this much", 20, "%"),
        ("acos_min_spend", "Ignore campaigns that spent less than this in the last 7 days", None, "money"),
        ("bid_step_pct", "Bid decrease to suggest on the keywords driving it", 15, "%"),
    ]),
    "not_serving": ("Switched-on campaigns and product ads that are not showing", True, []),
    "wasted_terms": ("Search terms that spend with no orders", True, [
        ("waste_clicks", "Alert when a search term has at least this many clicks and no orders in the last 14 days", 15, "clicks"),
        ("waste_min_spend", "Ignore search terms that spent less than this", None, "money"),
    ]),
    "stock": ("Ads running on products that are out of stock or low on stock", True, [
        ("low_stock_days", "Count a product as low when it has fewer than this many days of stock left", 14, "days"),
    ]),
    "automation": ("What your automation rules did, and rules that failed", True, []),
    "winners": ("Search terms worth adding as keywords", False, [
        ("winner_orders", "A search term needs at least this many orders in the last 14 days", 2, "orders"),
    ]),
    "keyword_cpc": ("Keywords whose cost per click jumped", False, [
        ("cpc_jump_pct", "Alert when the last 7 days cost this much more per click than the 7 days before", 25, "%"),
        ("cpc_min_spend", "Ignore keywords that spent less than this in the last 7 days", None, "money"),
    ]),
    "pacing": ("Month-to-date ad spend against your monthly budget", False, [
        ("monthly_budget", "Your ad budget for the month", None, "money"),
        ("pacing_pct", "Alert when spend is this far ahead of or behind the pace for the month", 10, "%"),
    ]),
    "total_sales": ("Total sales, TACOS and store traffic (ads and organic together)", True, [
        ("total_move_pct", "Alert when total sales, sessions or conversion moved by at least this much against the 7 days before", 25, "%"),
        ("tacos_rise_pct", "Alert when ad spend as a share of total sales (TACOS) rose by at least this much against the 7 days before", 20, "%"),
    ]),
    "buy_box": ("Advertised products losing the Buy Box", True, [
        ("buy_box_min_pct", "Alert when a product's Buy Box share is below this", 90, "%"),
        ("buy_box_min_sessions", "Ignore products with fewer than this many sessions in the last 7 days", 100, "sessions"),
    ]),
    "price_rating": ("Price, rating and deal changes on your tracked products", True, [
        ("price_change_pct", "Alert when a product's price moved by at least this much", 10, "%"),
        ("rating_min", "Alert when a product's star rating falls below this", 4.0, "stars"),
    ]),
    "placement": ("Placements over target (top of search, product pages, rest of search)", False, [
        ("placement_over_pct", "Alert when one placement of a campaign is over target by at least this much", 30, "%"),
        ("placement_min_spend", "Ignore placements that spent less than this in the last 7 days", None, "money"),
    ]),
    "organic_rank": ("Tracked keywords where your organic rank fell", False, [
        ("rank_drop_positions", "Alert when the rank fell by at least this many positions against its 7-day average", 5, "positions"),
    ]),
    "recommendations": ("New recommendations from Atom11 and Amazon", False, []),
}
# Limits whose stricter and looser choices are not half and double.
CHOICES: dict[str, list[tuple[Any, str]]] = {
    "buy_box_min_pct": [(90, "Recommended"), (95, "Stricter: more alerts"), (80, "Looser: fewer alerts")],
    "rating_min": [(4.0, "Recommended"), (4.3, "Stricter: more alerts"), (3.7, "Looser: fewer alerts")],
    "rank_drop_positions": [(5, "Recommended"), (3, "Stricter: more alerts"), (10, "Looser: fewer alerts")],
}
GENERAL: list[tuple[str, str, Any, str]] = [
    ("max_alerts", "Most alerts to show each morning (biggest money first)", 15, "alerts"),
    ("snooze_days", "How long Snooze hides an alert", 7, "days"),
    ("wait_days", "Days to wait after a change before judging it or changing it again", 7, "days"),
]
ALL_LIMITS = {lid: (q, default, unit) for _, _, limits in TOPICS.values() for lid, q, default, unit in limits}
ALL_LIMITS.update({lid: (q, default, unit) for lid, q, default, unit in GENERAL})
TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def shown(value: Any, unit: str) -> str:
    return {"%": f"{value}%", "hour": f"{int(value):02d}:00", "money": f"{value}"}.get(unit, f"{value} {unit}")


def card(suggest: dict[str, Any], topics_on: set[str] | None = None) -> str:
    topics_on = topics_on if topics_on is not None else {t for t, (_, on, _) in TOPICS.items() if on}
    out = ["ALERT SETUP", "", "A. Goal (needed)",
           " 1. Goal metric: ACOS or ROAS",
           " 2. Target for that metric" + (f"  (suggested: {suggest['target']['value']}, {suggest['target'].get('why', '')})"
                                           if isinstance(suggest.get("target"), dict) else "  (no suggestion: please give a value)"),
           " 3. Use each campaign's own target where it has one: yes or no", "",
           "B. Topics: keep the ticked ones, or say which to add or drop"]
    n = 4
    for tid, (name, _, _) in TOPICS.items():
        out.append(f" {n}. [{'x' if tid in topics_on else ' '}] {name}")
        n += 1
    out += [f" {n}. [x] Late or missing data (always on, so you can trust the rest)", "",
            "C. Limits for the ticked topics: give a value, or say 'suggested'",
            "   (add another topic and its limits are asked next)"]
    n += 1
    for tid, (name, _, limits) in TOPICS.items():
        if tid not in topics_on or not limits:
            continue
        out.append(f"   {name}")
        for lid, question, default, unit in limits:
            s = suggest.get(lid) if isinstance(suggest.get(lid), dict) else None
            value = s["value"] if s else default
            why = f", {s['why']}" if s and s.get("why") else ""
            hint = "no suggestion: please give a value" if value is None else f"suggested: {shown(value, unit)}{why}"
            out.append(f" {n}. {question}  ({hint})")
            n += 1
    out += ["", "D. General"]
    for lid, question, default, unit in GENERAL:
        out.append(f" {n}. {question}  (suggested: {shown(default, unit)})")
        n += 1
    out += ["", "E. Delivery",
            f" {n}. Slack channel (name or ID) for the alert message, or 'none'",
            f" {n + 1}. Email addresses for the same message (up to {MAX_EMAILS}), or 'none'",
            f" {n + 2}. Run every morning at what time (account time)? A weekly full report too: yes or no, and which day"]
    return "\n".join(out)


# Clickable setup: one topic question that fits one screen. The question tool
# shows 4 options plus its own "Something else" box, so the topics are
# offered as the whole account or as three packs that together cover it.
PACKS: dict[str, tuple[str, str, list[str]]] = {
    "whole_account": ("Whole account (Recommended)",
                      "Everything below: budget, spend, total sales, campaigns, search terms, products, stock and automation rules",
                      list(TOPICS)),
    "budget_spend": ("Budget and spend",
                     "Campaigns that ran out of budget, sudden jumps or drops in ad spend and sales, total sales and TACOS, monthly pacing",
                     ["budget", "spend_sales", "total_sales", "pacing"]),
    "performance": ("Campaign performance",
                    "Campaigns over target, wasted search terms, cost-per-click jumps, winning search terms, placements, recommendations",
                    ["acos", "wasted_terms", "keyword_cpc", "winners", "placement", "recommendations"]),
    "stock_delivery": ("Products and delivery",
                       "Out-of-stock ads, lost Buy Box, price and rating changes, organic rank drops, ads not showing, automation rules",
                       ["stock", "buy_box", "price_rating", "organic_rank", "not_serving", "automation"]),
}


def topics_for(names: set[str]) -> set[str]:
    """Topic ids for a mix of pack ids, pack labels and topic ids."""
    by_label = {label.replace(" (Recommended)", "").lower(): pid for pid, (label, _, _) in PACKS.items()}
    out: set[str] = set()
    for name in names:
        key = by_label.get(name.replace(" (Recommended)", "").strip().lower(), name.strip())
        if key in PACKS:
            out |= set(PACKS[key][2])
        elif key in TOPICS:
            out.add(key)
        else:
            raise SystemExit(f"Unknown topic or pack {name!r}. Packs: {', '.join(PACKS)}. Topics: {', '.join(TOPICS)}")
    return out


TOPIC_HELP = {
    "budget": "Campaigns that ran out of budget before evening, with the hour",
    "spend_sales": "Yesterday's ad spend or sales far from a usual day",
    "pacing": "Month-to-date spend against a monthly budget you give",
    "acos": "Campaigns over target for the last 7 days, with a bid fix",
    "not_serving": "Switched-on campaigns Amazon is not showing",
    "keyword_cpc": "Keywords whose cost per click jumped",
    "wasted_terms": "Search terms with clicks and no orders, with a negative fix",
    "stock": "Ads still running on products out of stock or low on stock",
    "winners": "Search terms with orders worth adding as keywords",
    "automation": "What your rules changed yesterday, and rules that did nothing",
    "total_sales": "Total sales, TACOS, sessions and conversion against the week before",
    "buy_box": "Advertised products whose Buy Box share dropped",
    "price_rating": "Price moves, rating drops and deals on tracked products",
    "placement": "A placement of a campaign that is well over target",
    "organic_rank": "Tracked keywords where the organic rank fell",
    "recommendations": "New recommendation cards and suggested bids",
}
SHORT = {"budget": "Out of budget", "spend_sales": "Spend/sales jumps", "pacing": "Monthly pacing",
         "acos": "Over target", "not_serving": "Not showing ads", "keyword_cpc": "CPC jumps",
         "wasted_terms": "Wasted search terms", "stock": "Out of stock ads", "winners": "Winning search terms",
         "automation": "Automation", "total_sales": "Total sales and TACOS", "buy_box": "Buy Box",
         "price_rating": "Price and rating", "placement": "Placements", "organic_rank": "Organic rank",
         "recommendations": "Recommendations"}
HEADER = {"budget": "Budget", "spend_sales": "Spend moves", "pacing": "Pacing", "acos": "Over target",
          "not_serving": "Not serving", "keyword_cpc": "CPC jumps", "wasted_terms": "Search terms",
          "stock": "Stock", "winners": "Winners", "automation": "Automation", "total_sales": "Total sales",
          "buy_box": "Buy Box", "price_rating": "Price/rating", "placement": "Placements",
          "organic_rank": "Organic rank", "recommendations": "Recommended"}  # chip headers: 12 characters at most
STEPS = ("topics", "goal", "limits", "delivery", "schedule")


def _opt(label: str, description: str) -> dict[str, str]:
    return {"label": label, "description": description}


def _value_options(value: Any, unit: str, why: str, money_sign: str = "", limit: str = "") -> list[dict[str, str]]:
    """The suggestion first, then one lower and one higher choice."""
    if limit in CHOICES and value == CHOICES[limit][0][0]:
        steps = CHOICES[limit]
    elif unit == "money":
        steps = [(value, "Recommended"), (round(value / 2, 2), "Fewer alerts dropped"),
                 (round(value * 2, 2), "Only the bigger ones")]
    elif unit == "hour":
        steps = [(value, "Recommended"), (max(1, value - 4), "Earlier only"), (min(24, value + 3), "Later too")]
    else:
        lo = value / 2 if isinstance(value, float) else max(1, value // 2) if value > 1 else value
        steps = [(value, "Recommended"), (lo, "Stricter: more alerts"), (value * 2, "Looser: fewer alerts")]
        if unit in ("days",) and value <= 2:
            steps = [(value, "Recommended"), (value + 1, "Looser: fewer alerts"), (value + 3, "Much looser")]
    out, seen = [], set()
    for v, note in steps:
        text = f"{money_sign}{v:,.2f}" if unit == "money" else shown(v, unit)
        label = text + (" (Recommended)" if note == "Recommended" else "")
        if label.split(" (")[0] in seen:
            continue
        seen.add(label.split(" (")[0])
        out.append(_opt(label, why if note == "Recommended" and why else note))
    return out


EMAIL = re.compile(r"^[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+$")
MAX_EMAILS = 3


def email_list(value: Any) -> list[str]:
    """delivery.email as the user gave it: nothing, one address, a comma list or a JSON list."""
    if not value:
        return []
    parts = value if isinstance(value, list) else re.split(r"[,;\s]+", str(value))
    return [str(p).strip() for p in parts if str(p).strip()]


def scheduler_settings(profile: dict[str, Any]) -> str:
    """What to choose in the scheduler, in its own words. The scheduler is the only clock: a run
    happens when the scheduler says, never because of the time written in the profile."""
    sch = profile.get("schedule") or {}
    zone = (profile.get("account") or {}).get("timezone") or "the account's time zone"
    if sch.get("frequency") == "weekly":
        return f"Weekly, every {sch.get('weekly_day')}, at {sch.get('run_time')} ({zone})"
    if sch.get("frequency") == "daily":
        return f"Daily, at {sch.get('run_time')} ({zone})"
    return ""


def questions(step: str, suggest: dict[str, Any], topics_on: set[str] | None = None,
              only_missing: bool = False, frequency: str | None = None) -> list[list[dict[str, Any]]]:
    """Rounds of clickable questions for one setup step. Every answer is the user's own click or text."""
    topics_on = topics_on if topics_on is not None else {t for t, (_, on, _) in TOPICS.items() if on}
    rounds: list[list[dict[str, Any]]] = []
    if step == "topics":
        rounds.append([{"header": "Alerts", "multiSelect": True,
                        "question": "What should the alerts cover? Pick the whole account, or one or more parts. "
                                    "Use the last box to type anything specific you want watched.",
                        "options": [_opt(label, desc) for label, desc, _ in PACKS.values()]}])
    elif step == "goal":
        t = suggest.get("target") if isinstance(suggest.get("target"), dict) else None
        target_opts = []
        if t:
            target_opts.append(_opt(f"{t['value']} (Recommended)", t.get("why", "")))
        for alt in suggest.get("target_alternatives", []) if isinstance(suggest.get("target_alternatives"), list) else []:
            if isinstance(alt, dict) and alt.get("value"):
                target_opts.append(_opt(str(alt["value"]), alt.get("why", "")))
        if len(target_opts) < 2:
            target_opts.append(_opt("I'll type it", "Choose Other and type your target, for example 25% ACOS"))
        rounds.append([
            {"header": "Goal", "question": "Judge campaigns by ACOS or by ROAS?", "multiSelect": False,
             "options": [_opt("ACOS (Recommended)", "Ad spend ÷ ad sales; lower is better"),
                         _opt("ROAS", "Ad sales ÷ ad spend; higher is better")]},
            {"header": "Target", "question": "What is your target?", "multiSelect": False, "options": target_opts[:4]},
            {"header": "Own targets", "question": "Use each campaign's own target where it has one?", "multiSelect": False,
             "options": [_opt("Yes (Recommended)", "A campaign with its own target is judged by it"),
                         _opt("No", "Judge every campaign by the account target")]},
            {"header": "Limits", "question": "How do you want to set the alert limits (how big a problem must be before it alerts)?",
             "multiSelect": False,
             "options": [_opt("Use suggested (Recommended)", "Limits worked out from this account's own numbers; shown on the page, changeable any time"),
                         _opt("Set each one", "Go through every limit and pick or type a value")]},
        ])
    elif step == "limits":
        qs = []
        for tid, (name, _, limits) in TOPICS.items():
            if tid not in topics_on:
                continue
            for lid, question, default, unit in limits:
                s = suggest.get(lid) if isinstance(suggest.get(lid), dict) else None
                value = s["value"] if s else default
                if only_missing and value is not None:
                    continue
                if value is None:
                    opts = [_opt("I'll type it", "Choose Other and type the amount"),
                            _opt("Skip this alert", f"Switch off: {SHORT[tid]}")]
                else:
                    opts = _value_options(value, unit, s.get("why", "") if s else "",
                                          str(suggest.get("currency_symbol", "")), lid)
                qs.append({"header": HEADER[tid], "question": question + "?", "multiSelect": False,
                           "options": opts, "limit": lid})
        for lid, question, default, unit in ([] if only_missing else GENERAL):
            qs.append({"header": "General", "question": question + "?", "multiSelect": False,
                       "options": _value_options(default, unit, ""), "limit": lid})
        rounds = [qs[i:i + 4] for i in range(0, len(qs), 4)]
    elif step == "delivery":
        rounds.append([
            {"header": "Slack", "question": "Which Slack channel should get the alert message (the top priority alerts "
                                            "and the page link)?",
             "multiSelect": False, "options": [_opt("Enter your channel ID", "Click this, then type the channel name or ID"),
                                                _opt("No Slack message", "The page still updates on every run"),
                                                _opt("Add it later", "You can add a channel any time")]},
            {"header": "Email", "question": "Send the same message by email too? Up to three addresses.",
             "multiSelect": False, "options": [_opt("Enter your email ID", "Click this, then type one to three addresses"),
                                                _opt("No email", "Slack and the page are enough"),
                                                _opt("Add it later", "You can add addresses any time")]},
        ])
    elif step == "schedule":
        # One thing at a time: how often first, then only what that choice needs. A daily run has no
        # day to pick, so it is never asked for one.
        time_q = {"header": "Time", "multiSelect": False,
                  "question": "What time should it run (your account's time)? Atom11 data for yesterday is ready by about 8:30 am.",
                  "options": [_opt("08:30 (Recommended)", "Yesterday's data is usually complete"),
                              _opt("10:00", "Safer if data is often late"),
                              _opt("07:00", "Earlier; yesterday may still be loading")]}
        days = [_opt("Monday (Recommended)", "Covers the week just ended"), _opt("Friday", "End of the working week"),
                _opt("Sunday", "Before the week starts")]
        if frequency is None:
            rounds.append([
                {"header": "Schedule", "question": "Run these alerts on a schedule?", "multiSelect": False,
                 "options": [_opt("Daily (Recommended)", "A fresh page every morning on yesterday's data"),
                             _opt("Daily + weekly view", "Every morning, plus a last-7-days section once a week"),
                             _opt("Weekly", "Once a week, on the last 7 days"),
                             _opt("Not now", "Run it yourself whenever you like")]}])
        elif frequency == "daily":
            rounds.append([time_q])
        elif frequency == "daily_weekly":
            rounds.append([time_q, {"header": "Weekly view", "multiSelect": False, "options": days,
                                    "question": "The alerts run every day. On which day should the page also "
                                                "show the last-7-days view?"}])
        elif frequency == "weekly":
            rounds.append([{"header": "Week day", "multiSelect": False, "options": days,
                            "question": "Which day of the week should it run?"}, time_q])
    else:
        raise SystemExit(f"Unknown step {step!r}; use one of {', '.join(STEPS)}")
    return rounds


def check(profile: dict[str, Any]) -> tuple[list[str], list[str], dict[str, Any]]:
    problems: list[str] = []
    filled: list[str] = []
    account = profile.get("account") or {}
    for key in ("display_name", "marketplace", "timezone"):
        if not account.get(key):
            problems.append(f"account.{key} is required (exactly as the Atom11 connector shows it)")
    goal = profile.get("goal") or {}
    if goal.get("metric") not in ("acos", "roas"):
        problems.append("goal.metric must be acos or roas")
    target = goal.get("target")
    if not isinstance(target, (int, float)) or isinstance(target, bool) or target <= 0:
        problems.append("goal.target is required: the target the user gave or accepted. It is never filled in silently")
    elif goal.get("metric") == "acos" and target > 3:
        problems.append("goal.target for ACOS is a fraction: 0.25 means 25%")
    if not isinstance(goal.get("use_campaign_targets"), bool):
        problems.append("goal.use_campaign_targets must be true or false")

    topics = profile.get("topics")
    if not isinstance(topics, dict) or not topics:
        problems.append("topics is required: every topic set to true or false")
        topics = {}
    for tid in topics:
        if tid not in TOPICS:
            problems.append(f"topics.{tid} is not a known topic ({', '.join(TOPICS)})")
    for tid in TOPICS:
        if tid not in topics:
            continue  # a profile saved before this topic existed: the topic stays off
        if not isinstance(topics[tid], bool):
            problems.append(f"topics.{tid} must be true or false")
    if topics and not any(v is True for v in topics.values()):
        problems.append("topics: at least one topic must be switched on")

    limits = dict(profile.get("limits") or {})
    for lid in limits:
        if lid not in ALL_LIMITS:
            problems.append(f"limits.{lid} is not a known limit")
    needed = [lid for lid, *_ in GENERAL]
    for tid, (_, _, tl) in TOPICS.items():
        if topics.get(tid) is True:
            needed += [lid for lid, *_ in tl]
    for lid in needed:
        value = limits.get(lid)
        if value is None:
            default = ALL_LIMITS[lid][1]
            if profile.get("rest_as_suggested") is True and default is not None:
                limits[lid] = default
                filled.append(f"{lid} = {shown(default, ALL_LIMITS[lid][2])}")
            else:
                problems.append(f"limits.{lid} is missing ({ALL_LIMITS[lid][0]})"
                                + ("" if default is not None else "; it has no general suggestion, so ask the user"))
        elif not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
            problems.append(f"limits.{lid} must be a number, 0 or more")
    for lid, top in (("buy_box_min_pct", 100), ("rating_min", 5)):
        if isinstance(limits.get(lid), (int, float)) and limits[lid] > top:
            problems.append(f"limits.{lid} cannot be above {top}")
    hour = limits.get("budget_before_hour")
    if isinstance(hour, (int, float)) and not 1 <= hour <= 24:
        problems.append("limits.budget_before_hour must be between 1 and 24")

    delivery = profile.get("delivery") or {}
    if "slack_channel" not in delivery:
        problems.append("delivery.slack_channel is required: the channel name or ID, or null when the user said none")
    emails = email_list(delivery.get("email"))
    if len(emails) > MAX_EMAILS:
        problems.append(f"delivery.email takes at most {MAX_EMAILS} addresses")
    for address in emails:
        if not EMAIL.match(address):
            problems.append(f"delivery.email: {address!r} does not look like an email address")
    schedule = profile.get("schedule") or {}
    frequency = schedule.get("frequency")
    if frequency not in ("daily", "weekly", "none"):
        problems.append("schedule.frequency must be daily, weekly or none (none until the user chooses a schedule)")
    elif frequency != "none":
        if not TIME.match(str(schedule.get("run_time", ""))):
            problems.append("schedule.run_time must be a time like 08:30")
        if not isinstance(schedule.get("weekly_report"), bool):
            problems.append("schedule.weekly_report must be true or false")
        if (frequency == "weekly" or schedule.get("weekly_report")) and schedule.get("weekly_day") not in DAYS:
            problems.append("schedule.weekly_day must be a weekday name for a weekly run or weekly view")

    checked = {**profile, "limits": limits}
    if isinstance(profile.get("delivery"), dict):
        checked["delivery"] = {**profile["delivery"], "email": emails or None}
    return problems, filled, checked


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--questions", choices=STEPS, help="print the clickable questions for one setup step as JSON")
    ap.add_argument("--only-missing", action="store_true",
                    help="with --questions limits: ask only the limits that have no suggestion "
                         "(the user chose 'Use suggested' for the rest)")
    ap.add_argument("--card", action="store_true", help="print the numbered setup card (no clickable question tool)")
    ap.add_argument("--suggest", help="account-specific suggestions for the card")
    ap.add_argument("--topics", help="comma-separated topic ids, pack ids or pack labels the user picked (default: the suggested pack); "
                                     "use it to show the card again after the user adds or drops topics")
    ap.add_argument("--frequency", choices=("daily", "daily_weekly", "weekly"),
                    help="with --questions schedule: the answer to the first question, to get only the "
                         "follow-up questions that choice needs (daily: time; daily_weekly: time and the "
                         "weekly-view day; weekly: day and time)")
    ap.add_argument("--profile", help="profile JSON to check")
    ap.add_argument("--output", help="write the checked profile (limits filled where agreed) here")
    args = ap.parse_args(argv)
    try:
        if args.card or args.questions:
            on = None
            if args.topics:
                on = topics_for({t.strip() for t in args.topics.split(",") if t.strip()})
            sug = json.loads(Path(args.suggest).read_text()) if args.suggest else {}
            if args.questions:
                print(json.dumps({"step": args.questions,
                                  "rounds": questions(args.questions, sug, on, args.only_missing, args.frequency)},
                                 ensure_ascii=False, indent=1))
            else:
                print(card(sug, on))
            return 0
        if not args.profile:
            ap.error("give --questions, --card or --profile")
        profile = json.loads(Path(args.profile).read_text())
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Not checked: {exc}", file=sys.stderr)
        return 1
    problems, filled, checked = check(profile)
    if problems:
        print("Profile not ready. Fix these first:", file=sys.stderr)
        for p in problems:
            print(f"- {p}", file=sys.stderr)
        return 1
    if args.output:
        Path(args.output).write_text(json.dumps(checked, ensure_ascii=False, indent=1))
    on = [TOPICS[t][0] for t, v in checked["topics"].items() if v]
    print(f"Profile ready: {len(on)} topics on.")
    for name in on:
        print(f"- {name}")
    if filled:
        print("Filled with the suggested value because the user agreed: " + "; ".join(filled))
    if scheduler_settings(checked):
        print("Choose this in the scheduler (it is the only clock; the prompt carries no run time): "
              + scheduler_settings(checked))
    return 0


if __name__ == "__main__":
    sys.exit(main())
